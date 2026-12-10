#!/usr/bin/env python3
"""claude-kit apply engine: phase 2 of consolidation.

Applies an approved change plan mechanically and reversibly. Claude writes the
plan from the user's decisions; this script does the file work, so every change
is exact, previewed, backed up and undoable.

    claude-kit-apply PLAN.json [--items P2,P6]          dry run: show every diff
    claude-kit-apply PLAN.json --apply [--items ...]    back up, then apply
    claude-kit-apply --undo BACKUP_DIR [--force]        put everything back
    claude-kit-apply --list-backups
    claude-kit-apply PLAN.json --decide P3 --as skipped --reason "keep it"
    claude-kit-apply --decisions                         what was decided before

Decisions (applied / modified / skipped / deferred / undone) are kept in
~/.config/claude-kit/consolidate-decisions.json, keyed on each item's "key"
(a stable name like "move:reference_forhealth_weekly_reporting"), so a later
placement review doesn't re-propose something the user already turned down.

Plan format:
{
  "title": "Placement review 2026-12-10",
  "report": "<path to the placement report>",
  "allow": ["<extra root the user owns>", ...],
  "items": [
    {"id": "P6", "key": "refile:project_x", "summary": "Re-file note as feedback",
     "modified": false,
     "ops": [
       {"op": "rename", "from": "<memdir>/project_x.md", "to": "<memdir>/feedback_x.md", "update_links": true},
       {"op": "replace", "file": "...", "old": "<exact text, must occur once>", "new": "..."},
       {"op": "append", "file": "...", "text": "..."},
       {"op": "create", "file": "...", "content": "..."},
       {"op": "move", "from": "...", "to": "..."},
       {"op": "trash", "path": "..."}
     ]}
  ]
}

Rules the engine enforces (Claude can't talk its way past them):
- Every selected item is validated against a simulated file state first. If
  ANY op fails (text not found exactly once, target exists, path not allowed),
  nothing is written at all.
- Paths must sit under an allowed root (~/.claude, the kit, the configured work
  folder, or a root listed in the plan's "allow") and never inside: installed
  plugins, the Cowork/claude.ai skill cache, transcripts, or a git repo whose
  remote owner isn't one of OWN_GIT_OWNERS (a team repo).
- trash never deletes: the item goes into the backup folder and comes back on undo.
- rename with update_links rewrites [[old]] links, (old.md) index lines and the
  name: field across the memory folder the file lives in.
"""
import argparse
import datetime as dt
import difflib
import glob
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys

HOME = os.path.expanduser("~")
KIT_DIR = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
DECISIONS = os.environ.get("CLAUDE_KIT_DECISIONS", os.path.join(HOME, ".config", "claude-kit", "consolidate-decisions.json"))
BACKUP_ROOT = os.path.join(os.environ.get("CLAUDE_KIT_BACKUP_DIR", os.path.join(HOME, "claude-transcript-backups")), "consolidate")
LINT = os.path.join(KIT_DIR, "upkeep", "claude-kit-check-memory-index.sh")
GUARD = os.path.join(KIT_DIR, "guard", "check_terms.py")
DENY = [
    os.path.join(HOME, ".claude", "plugins"),
    os.path.join(HOME, ".claude", "skills", "synced"),
    os.path.join(HOME, "Library", "Application Support", "Claude"),
]


class PlanError(Exception):
    pass


def cfg():
    out = {}
    p = os.path.join(HOME, ".config", "claude-kit", "config")
    if os.path.isfile(p):
        for line in open(p):
            if "=" in line:
                k, v = line.split("=", 1)
                out[k.strip()] = v.strip().strip('"')
    return out


def run(cmd):
    try:
        return subprocess.run(cmd, capture_output=True, text=True, timeout=20).stdout
    except Exception:
        return ""


def norm(p):
    return os.path.abspath(os.path.expanduser(p))


class Guard:
    def __init__(self, plan):
        c = cfg()
        self.roots = [norm(r) for r in [os.path.join(HOME, ".claude"), KIT_DIR, c.get("WORK_FOLDER", "")] + plan.get("allow", []) if r]
        self.own = {o.strip().lower() for o in c.get("OWN_GIT_OWNERS", "").split(",") if o.strip()}
        self.own |= {o.lower() for o in plan.get("own_git_owners", [])}
        self._repo = {}

    def repo_owner(self, path):
        d = path
        while d and not os.path.exists(d):
            d = os.path.dirname(d)
        d = d if os.path.isdir(d) else os.path.dirname(d)
        if d in self._repo:
            return self._repo[d]
        root = run(["git", "-C", d, "rev-parse", "--show-toplevel"]).strip()
        owner = None
        if root:
            url = run(["git", "-C", root, "remote", "get-url", "origin"]).strip()
            m = re.search(r"[:/]([^/:]+)/[^/]+?(?:\.git)?$", url)
            owner = (m.group(1).lower() if m else "(no remote)", root)
        self._repo[d] = owner
        return owner

    def check(self, path):
        p = norm(path)
        if not any(p == r or p.startswith(r + os.sep) for r in self.roots):
            raise PlanError(f"not under an allowed root: {p}")
        for d in DENY:
            if p == d or p.startswith(d + os.sep):
                raise PlanError(f"inside a cache/plugin area that isn't yours to edit: {p}")
        if p.endswith(".jsonl") and "/.claude/projects/" in p:
            raise PlanError(f"transcripts are never edited: {p}")
        info = self.repo_owner(p)
        if info and info[0] not in self.own and info[0] != "(no remote)" and not norm(info[1]) == KIT_DIR:
            raise PlanError(f"inside a repo owned by '{info[0]}' (not one of yours: add it to OWN_GIT_OWNERS if it is): {p}")
        return p


class State:
    """Simulated file state: validates a whole run before anything is written."""

    def __init__(self):
        self.files = {}      # path -> content (str) or None (absent)
        self.dirs = {}       # path -> bool exists (for moved/trashed directories)
        self.touched = []    # ordered unique paths that will change
        self.renamed = {}    # dst -> src, for a readable preview

    def touch(self, p):
        if p not in self.touched:
            self.touched.append(p)

    def exists(self, p):
        if p in self.files:
            return self.files[p] is not None
        if p in self.dirs:
            return self.dirs[p]
        return os.path.exists(p)

    def read(self, p):
        if p in self.files:
            if self.files[p] is None:
                raise PlanError(f"file no longer exists at this point in the plan: {p}")
            return self.files[p]
        if not os.path.isfile(p):
            raise PlanError(f"file not found: {p}")
        with open(p, encoding="utf-8") as fh:
            return fh.read()

    def write(self, p, text):
        self.touch(p)
        self.files[p] = text

    def remove(self, p):
        self.touch(p)
        if os.path.isdir(p) and p not in self.files:
            self.dirs[p] = False
        else:
            self.files[p] = None


def memory_dir(p):
    d = os.path.dirname(p)
    return d if os.path.basename(d) == "memory" and os.path.isfile(os.path.join(d, "MEMORY.md")) else None


def simulate(items, guard):
    st = State()
    moves = []   # (src, dst) for directories / binary files, executed for real later
    for item in items:
        for i, op in enumerate(item["ops"]):
            where = f"{item['id']} op {i + 1} ({op.get('op')})"
            try:
                kind = op["op"]
                if kind == "replace":
                    f = guard.check(op["file"])
                    text = st.read(f)
                    n = text.count(op["old"])
                    if n != 1:
                        raise PlanError(f"old text occurs {n} times in {f} (must be exactly 1)")
                    st.write(f, text.replace(op["old"], op["new"]))
                elif kind == "append":
                    f = guard.check(op["file"])
                    text = st.read(f) if st.exists(f) else ""
                    if op["text"].strip() not in text:
                        sep = "" if not text or text.endswith("\n") else "\n"
                        st.write(f, text + sep + op["text"] + ("" if op["text"].endswith("\n") else "\n"))
                elif kind == "create":
                    f = guard.check(op["file"])
                    if st.exists(f):
                        raise PlanError(f"already exists: {f}")
                    st.write(f, op["content"])
                elif kind in ("rename", "move"):
                    src, dst = guard.check(op["from"]), guard.check(op["to"])
                    if not st.exists(src):
                        raise PlanError(f"source missing: {src}")
                    if st.exists(dst):
                        raise PlanError(f"destination already exists: {dst}")
                    if os.path.isdir(src) and src not in st.files:
                        st.dirs[src] = False
                        st.dirs[dst] = True
                        st.touch(src)
                        st.touch(dst)
                        moves.append((src, dst))
                    else:
                        text = st.read(src)
                        st.remove(src)
                        st.write(dst, text)
                        st.renamed[dst] = st.renamed.pop(src, src)
                    if kind == "rename" and op.get("update_links") and src.endswith(".md"):
                        mdir = memory_dir(src)
                        if not mdir:
                            raise PlanError(f"update_links only works inside a memory folder: {src}")
                        old, new = os.path.basename(src)[:-3], os.path.basename(dst)[:-3]
                        t = st.read(dst)
                        t = re.sub(r"(?m)^name:\s*" + re.escape(old) + r"\s*$", "name: " + new, t, count=1)
                        st.write(dst, t)
                        for f in sorted(glob.glob(os.path.join(mdir, "*.md"))) + [x for x in st.files if x.startswith(mdir + os.sep)]:
                            if f == src or not st.exists(f):
                                continue
                            t = st.read(f)
                            t2 = t.replace(f"[[{old}]]", f"[[{new}]]").replace(f"({old}.md)", f"({new}.md)")
                            if t2 != t:
                                st.write(f, t2)
                elif kind == "trash":
                    p = guard.check(op["path"])
                    if not st.exists(p):
                        raise PlanError(f"nothing to trash at {p}")
                    st.remove(p)
                else:
                    raise PlanError(f"unknown op '{kind}'")
            except KeyError as e:
                raise PlanError(f"{where}: missing field {e}")
            except PlanError as e:
                raise PlanError(f"{where}: {e}")
    return st, moves


def preview(st):
    out = []
    sources = set(st.renamed.values())
    for p in st.touched:
        if p in sources and st.files.get(p) is None:
            continue  # shown with its new name below
        origin = st.renamed.get(p, p)
        before = open(origin, encoding="utf-8", errors="replace").read() if os.path.isfile(origin) else None
        if origin != p:
            out.append(f"~ renamed: {origin}\n       -> {p}")
        after = st.files.get(p, "<dir>" if st.dirs.get(p) else None)
        if p in st.dirs:
            out.append(f"{'+ directory' if st.dirs[p] else '- directory (moved/trashed)'}: {p}")
            continue
        if after is None:
            out.append(f"- removed (kept in backup): {p}")
            continue
        if before is None:
            out.append(f"+ new file: {p}  ({after.count(chr(10))} lines)")
        diff = difflib.unified_diff((before or "").splitlines(True), after.splitlines(True),
                                    fromfile=origin if before is not None else "/dev/null", tofile=p, n=1)
        out.append("".join(diff).rstrip())
    return "\n".join(x for x in out if x)


def sha(p):
    if not os.path.isfile(p):
        return None
    return hashlib.sha256(open(p, "rb").read()).hexdigest()


def do_apply(plan, items, st, moves, plan_path):
    stamp = dt.datetime.now().strftime("%Y-%m-%d_%H%M%S")
    bdir = os.path.join(BACKUP_ROOT, stamp)
    os.makedirs(os.path.join(bdir, "files"))
    manifest = {"plan": os.path.abspath(plan_path), "title": plan.get("title"), "items": [i["id"] for i in items],
                "created": stamp, "entries": []}
    # 1. back up every original
    for n, p in enumerate(st.touched):
        entry = {"path": p, "existed": os.path.exists(p), "backup": None, "is_dir": os.path.isdir(p)}
        if entry["existed"]:
            dst = os.path.join(bdir, "files", f"{n:03d}_" + os.path.basename(p))
            (shutil.copytree if entry["is_dir"] else shutil.copy2)(p, dst, **({"symlinks": True} if entry["is_dir"] else {"follow_symlinks": False}))
            entry["backup"] = dst
        manifest["entries"].append(entry)
    # 2. directory moves first, then file writes/removals
    for src, dst in moves:
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        shutil.move(src, dst)
    for p in st.touched:
        if p in st.dirs:
            continue
        content = st.files.get(p)
        if content is None:
            if os.path.lexists(p):
                os.remove(p)
        else:
            os.makedirs(os.path.dirname(p), exist_ok=True)
            with open(p, "w", encoding="utf-8") as fh:
                fh.write(content)
    for e in manifest["entries"]:
        e["after_sha"] = sha(e["path"])
    json.dump(manifest, open(os.path.join(bdir, "manifest.json"), "w"), indent=1)
    return bdir


def checks(st, items):
    notes = []
    mdirs = {memory_dir(p) for p in st.touched} - {None}
    for m in sorted(mdirs):
        out = run([LINT, "--plain", m]) if os.path.exists(LINT) else ""
        notes.append(f"memory lint {m}: " + ("clean" if not out.strip() else "\n" + out))
    if any(p.startswith(KIT_DIR + os.sep) for p in st.touched) and os.path.exists(GUARD):
        r = subprocess.run([sys.executable, "-I", GUARD, "--all"], cwd=KIT_DIR, capture_output=True, text=True)
        notes.append("kit guard: " + ("clean" if r.returncode == 0 else "\n" + r.stdout))
    repos = set()
    for p in st.touched:
        d = p if os.path.isdir(p) else os.path.dirname(p)
        while d and not os.path.isdir(d):
            d = os.path.dirname(d)
        root = run(["git", "-C", d, "rev-parse", "--show-toplevel"]).strip()
        if root:
            repos.add(root)
    for r in sorted(repos):
        status = run(["git", "-C", r, "status", "--short"]).strip()
        if status:
            notes.append(f"uncommitted changes in {r} (commit only with the user's go-ahead):\n{status}")
    return "\n".join(notes)


def undo(bdir, force):
    m = json.load(open(os.path.join(bdir, "manifest.json")))
    problems = []
    for e in m["entries"]:
        if not e.get("is_dir") and sha(e["path"]) != e.get("after_sha"):
            problems.append(e["path"])
    if problems and not force:
        print("These files changed after the apply; undo would overwrite those later edits:")
        print("\n".join("  " + p for p in problems))
        print("Re-run with --force to undo anyway.")
        return 1
    for e in reversed(m["entries"]):
        p = e["path"]
        if os.path.isdir(p) and not os.path.islink(p):
            shutil.rmtree(p)
        elif os.path.lexists(p):
            os.remove(p)
        if e["existed"]:
            os.makedirs(os.path.dirname(p), exist_ok=True)
            if e.get("is_dir"):
                shutil.copytree(e["backup"], p, symlinks=True)
            else:
                shutil.copy2(e["backup"], p, follow_symlinks=False)
    open(os.path.join(bdir, "UNDONE"), "w").write(dt.datetime.now().isoformat() + "\n")
    print(f"Undone: {len(m['entries'])} path(s) restored from {bdir}")
    return 0


def record(items, decision, reason="", backup=None):
    data = json.load(open(DECISIONS)) if os.path.isfile(DECISIONS) else {}
    today = dt.date.today().isoformat()
    for i in items:
        key = i.get("key") or i["id"]
        d = decision
        if decision == "applied" and i.get("modified"):
            d = "modified"
        data.setdefault(key, []).append({"date": today, "id": i["id"], "summary": i.get("summary", ""),
                                         "decision": d, "reason": reason, "backup": backup})
    os.makedirs(os.path.dirname(DECISIONS), exist_ok=True)
    json.dump(data, open(DECISIONS, "w"), indent=1)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("plan", nargs="?")
    ap.add_argument("--items")
    ap.add_argument("--apply", action="store_true")
    ap.add_argument("--undo")
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--list-backups", action="store_true")
    ap.add_argument("--decide")
    ap.add_argument("--as", dest="decision", choices=["skipped", "deferred"])
    ap.add_argument("--reason", default="")
    ap.add_argument("--decisions", action="store_true")
    a = ap.parse_args()

    if a.list_backups:
        for d in sorted(glob.glob(os.path.join(BACKUP_ROOT, "*"))):
            mf = os.path.join(d, "manifest.json")
            if os.path.isfile(mf):
                m = json.load(open(mf))
                flag = " (undone)" if os.path.exists(os.path.join(d, "UNDONE")) else ""
                print(f"{d}  {m.get('title')}  items {','.join(m['items'])}{flag}")
        return 0
    if a.decisions:
        data = json.load(open(DECISIONS)) if os.path.isfile(DECISIONS) else {}
        for key, hist in sorted(data.items()):
            last = hist[-1]
            print(f"{last['decision']:<9} {last['date']}  {key}  {last['summary']}" + (f"  ({last['reason']})" if last["reason"] else ""))
        return 0
    if a.undo:
        rc = undo(a.undo, a.force)
        if rc == 0:
            m = json.load(open(os.path.join(a.undo, "manifest.json")))
            try:
                plan = json.load(open(m["plan"]))
                record([i for i in plan["items"] if i["id"] in m["items"]], "undone", backup=a.undo)
            except (OSError, KeyError, json.JSONDecodeError):
                pass
        return rc
    if not a.plan:
        ap.print_help()
        return 2

    plan = json.load(open(a.plan))
    if a.decide:
        if not a.decision:
            print("--decide needs --as skipped|deferred")
            return 2
        hit = [i for i in plan["items"] if i["id"] in a.decide.split(",")]
        record(hit, a.decision, a.reason)
        print(f"Recorded {a.decision}: " + ", ".join(i["id"] for i in hit))
        return 0
    want = set(a.items.split(",")) if a.items else None
    items = [i for i in plan["items"] if want is None or i["id"] in want]
    if want and len(items) != len(want):
        missing = want - {i["id"] for i in items}
        print(f"Unknown item id(s): {', '.join(sorted(missing))}")
        return 2
    try:
        st, moves = simulate(items, Guard(plan))
    except PlanError as e:
        print(f"Plan refused, nothing written: {e}")
        return 1
    print(f"{'Applying' if a.apply else 'Dry run'}: {len(items)} item(s): " + ", ".join(f"{i['id']} {i['summary']}" for i in items))
    print(preview(st) or "(no changes: everything is already in place)")
    if not a.apply:
        print("\nDry run only. Nothing written.")
        return 0
    if not st.touched:
        return 0
    bdir = do_apply(plan, items, st, moves, a.plan)
    record(items, "applied", backup=bdir)
    print(f"\nApplied. Backup and undo: claude-kit-apply --undo {bdir}")
    print(checks(st, items))
    return 0


if __name__ == "__main__":
    sys.exit(main())
