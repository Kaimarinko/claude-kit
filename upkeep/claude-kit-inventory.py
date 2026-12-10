#!/usr/bin/env python3
"""claude-kit inventory: a read-only map of every piece of Claude Code
structure on this machine, who owns it, and what's wrong with it.

Phase 1 of consolidation (skills/claude-consolidate). It changes nothing.

    python3 -I claude-kit-inventory.py [--out report.md] [--json out.json]
                                       [--own-git-owner NAME ...]

Owner classes:
  yours    memory, your global CLAUDE.md/settings, skills in a git repo whose
           remote owner you named with --own-git-owner (or OWN_GIT_OWNERS in
           ~/.config/claude-kit/config), unversioned local skills
  kit      linked from the claude-kit repo
  shared   a team repo's skills, a project's checked-in CLAUDE.md/settings
  plugin   installed plugins (versioned by their marketplace)
  cache    synced copies (Cowork / claude.ai skills): read-only
Only "yours" (and "kit") items are candidates for consolidation.
"""
import argparse
import datetime as dt
import glob
import json
import os
import re
import subprocess
import sys

HOME = os.path.expanduser("~")
CLAUDE = os.path.join(HOME, ".claude")
KIT_DIR = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
LINT = os.path.join(KIT_DIR, "upkeep", "claude-kit-check-memory-index.sh")
COWORK = os.path.join(HOME, "Library", "Application Support", "Claude",
                      "local-agent-mode-sessions", "skills-plugin")
MEMORY_LINE_CAP, MEMORY_BYTE_CAP = 200, 25_000   # what Claude Code reads of MEMORY.md
CLAUDE_MD_SOFT_CAP = 200                          # lines; past this, rules get skimmed
PATH_RE = re.compile(r"(?<![\w/])(~/|/Users/[^/\s]+/)[^\s`'\"<>()\[\]|,;*]+")


def run(cmd, cwd=None):
    try:
        return subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, timeout=20).stdout
    except Exception:
        return ""


def size(path):
    try:
        with open(path, encoding="utf-8", errors="replace") as fh:
            text = fh.read()
        return text, text.count("\n") + (0 if text.endswith("\n") or not text else 1), len(text.encode())
    except OSError:
        return "", 0, 0


def mtime(path):
    try:
        return dt.datetime.fromtimestamp(os.path.getmtime(path)).strftime("%Y-%m-%d")
    except OSError:
        return "?"


def _alive(p, rest):
    """True if p exists, or p plus some of the following words (a path with
    spaces, e.g. 'Key Accounts/...') exists, or p is a prefix pattern ('-' end)."""
    if os.path.exists(os.path.expanduser(p)) or p.endswith(("-", "_")):
        return True
    tail = re.split(r"[`'\")\]|,;\n]", rest, maxsplit=1)[0]
    cand = p
    for word in tail.split(" ")[1:6]:
        cand = cand + " " + word
        trimmed = cand.rstrip(".:!?")
        if os.path.exists(os.path.expanduser(trimmed)):
            return True
        parts = trimmed.split("/")
        for i in range(len(parts), 1, -1):
            if os.path.exists(os.path.expanduser("/".join(parts[:i]))) and i >= len(p.split("/")):
                return True
    return False


def dead_paths(text):
    dead = set()
    for m in PATH_RE.finditer(text):
        p = m.group(0).rstrip(".:!?")
        if any(c in p for c in "{}$<>") or "..." in p:
            continue
        if not _alive(p, text[m.end():m.end() + 200]):
            dead.add(p)
    return sorted(dead)


def git_info(path):
    """(repo_root, remote_owner, tracked?) for a path, or (None, None, None)."""
    d = path if os.path.isdir(path) else os.path.dirname(path)
    root = run(["git", "-C", d, "rev-parse", "--show-toplevel"]).strip()
    if not root:
        return None, None, None
    url = run(["git", "-C", root, "remote", "get-url", "origin"]).strip()
    m = re.search(r"[:/]([^/:]+)/[^/]+?(?:\.git)?$", url)
    owner = m.group(1) if m else None
    rel = os.path.relpath(os.path.realpath(path), root)
    tracked = bool(run(["git", "-C", root, "ls-files", "--", rel]).strip())
    return root, owner, tracked


def load_cfg():
    cfg = {}
    p = os.path.join(HOME, ".config", "claude-kit", "config")
    if os.path.isfile(p):
        for line in open(p):
            if "=" in line:
                k, v = line.split("=", 1)
                cfg[k.strip()] = v.strip().strip('"')
    return cfg


def frontmatter(text):
    if not text.startswith("---"):
        return {}
    end = text.find("\n---", 3)
    fm = {}
    for line in text[3:end].splitlines():
        m = re.match(r"\s*(name|description|type):\s*(.*)", line)
        if m and m.group(1) not in fm:
            fm[m.group(1)] = m.group(2).strip().strip('"')
    return fm


def project_cwd(project_dir):
    """Recover the real folder a project key belongs to from its newest transcript."""
    files = sorted(glob.glob(os.path.join(project_dir, "*.jsonl")), key=os.path.getmtime, reverse=True)
    for f in files[:3]:
        try:
            with open(f, encoding="utf-8", errors="replace") as fh:
                for i, line in enumerate(fh):
                    if i > 200:
                        break
                    if '"cwd"' in line:
                        try:
                            cwd = json.loads(line).get("cwd")
                        except json.JSONDecodeError:
                            continue
                        if cwd:
                            return cwd
        except OSError:
            continue
    return None


def classify_skill(link_path, own_owners):
    real = os.path.realpath(link_path)
    if real.startswith(KIT_DIR + os.sep):
        return "kit", real
    if "/.claude/plugins/" in real:
        return "plugin", real
    if real.startswith(COWORK):
        return "cache", real
    root, owner, _ = git_info(real)
    if root:
        if owner and owner.lower() in own_owners:
            return "yours", real
        # a skill you wrote inside a shared repo: most commits to it are yours
        me = run(["git", "-C", root, "config", "user.name"]).strip()
        authors = run(["git", "-C", root, "log", "--format=%an", "--", os.path.relpath(real, root)]).split("\n")
        authors = [x for x in authors if x]
        if me and authors and sum(x == me for x in authors) * 2 > len(authors):
            return "yours (in a shared repo)", real
        return "shared", real + (f"  (repo owner: {owner})" if owner else "")
    return "yours (unversioned)", real


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out")
    ap.add_argument("--json")
    ap.add_argument("--own-git-owner", action="append", default=[])
    a = ap.parse_args()
    cfg = load_cfg()
    own = {o.lower() for o in a.own_git_owner + cfg.get("OWN_GIT_OWNERS", "").split(",") if o}

    inv = {"generated": dt.datetime.now().strftime("%Y-%m-%d %H:%M"), "kit_dir": KIT_DIR,
           "rules": [], "memory": [], "skills": [], "hooks": [], "settings": [],
           "automation": [], "plugins": [], "loose": [], "findings": []}
    F = inv["findings"]

    def finding(level, area, text):
        F.append({"level": level, "area": area, "text": text})

    # ---------------------------------------------------------- rules layer
    rule_files = [os.path.join(CLAUDE, "CLAUDE.md")] + sorted(glob.glob(os.path.join(CLAUDE, "rules", "*.md")))
    projects = {}
    for pdir in sorted(glob.glob(os.path.join(CLAUDE, "projects", "*"))):
        cwd = project_cwd(pdir)
        projects[pdir] = cwd
        if cwd and os.path.isdir(cwd):
            for rel in ("CLAUDE.md", "CLAUDE.local.md", ".claude/CLAUDE.md"):
                rule_files.append(os.path.join(cwd, rel))
            rule_files += sorted(glob.glob(os.path.join(cwd, ".claude", "rules", "*.md")))
    seen = set()
    for f in rule_files:
        if not os.path.isfile(f) or os.path.realpath(f) in seen:
            continue
        seen.add(os.path.realpath(f))
        text, lines, nbytes = size(f)
        imports = re.findall(r"(?m)(?:^|\s)@((?:~|/|\.)[^\s]+)", text)
        if f.startswith(CLAUDE):
            owner = "yours (global, loads every session)"
        else:
            _, _, tracked = git_info(f)
            owner = "shared (checked into the repo)" if tracked else "yours (project, local)"
        entry = {"path": f, "owner": owner, "lines": lines, "bytes": nbytes, "modified": mtime(f),
                 "imports": imports, "dead_paths": dead_paths(text),
                 "sections": re.findall(r"(?m)^#{1,3} (.+)$", text)}
        inv["rules"].append(entry)
        if lines > CLAUDE_MD_SOFT_CAP:
            finding("warn", "rules", f"{f} is {lines} lines (soft cap {CLAUDE_MD_SOFT_CAP}); long rule files get skimmed")
        for p in entry["dead_paths"]:
            finding("warn", "rules", f"{f} mentions a path that doesn't exist: {p}")

    # ---------------------------------------------------------- memory layer
    for pdir, cwd in projects.items():
        mdir = os.path.join(pdir, "memory")
        if not os.path.isdir(mdir):
            continue
        files = sorted(x for x in glob.glob(os.path.join(mdir, "*.md")) if not x.endswith("/MEMORY.md"))
        index = os.path.join(mdir, "MEMORY.md")
        _, ilines, ibytes = size(index)
        types, dead, notes = {}, {}, []
        for f in files:
            text, lines, nbytes = size(f)
            fm = frontmatter(text)
            t = fm.get("type") or "?"
            types[t] = types.get(t, 0) + 1
            prefix = os.path.basename(f).split("_", 1)[0]
            if prefix in ("user", "feedback", "project", "reference") and t != "?" and prefix != t:
                finding("warn", "memory", f"{os.path.basename(f)} is filed as {prefix}_ but its type is {t}")
            dp = dead_paths(text)
            if dp:
                dead[os.path.basename(f)] = dp
            notes.append({"file": os.path.basename(f), "type": t, "lines": lines, "bytes": nbytes,
                          "modified": mtime(f), "description": fm.get("description", "")[:200]})
        lint = run([LINT, "--plain", mdir]) if os.path.exists(LINT) else ""
        lint_problems = [l.strip() for l in lint.splitlines()[1:] if l.strip()]
        exists = bool(cwd and os.path.isdir(cwd))
        scratch = bool(cwd and re.search(r"/(tmp|private/tmp|var/folders)/", cwd + "/"))
        entry = {"dir": mdir, "folder": cwd or "(unknown: no transcript left)", "folder_exists": exists,
                 "scratch": scratch, "files": len(files), "types": types,
                 "index_lines": ilines, "index_bytes": ibytes, "lint": lint_problems,
                 "dead_paths": dead, "notes": notes, "newest": max((n["modified"] for n in notes), default="-")}
        inv["memory"].append(entry)
        if ilines > MEMORY_LINE_CAP or ibytes > MEMORY_BYTE_CAP:
            finding("error", "memory", f"{mdir}/MEMORY.md is {ilines} lines / {ibytes} bytes; Claude reads only the first {MEMORY_LINE_CAP} lines or {MEMORY_BYTE_CAP} bytes")
        elif ibytes > 0.8 * MEMORY_BYTE_CAP or ilines > 0.8 * MEMORY_LINE_CAP:
            finding("warn", "memory", f"{mdir}/MEMORY.md is at {ilines} lines / {ibytes} bytes, over 80% of the cap")
        if lint_problems:
            finding("warn", "memory", f"{len(lint_problems)} index problem(s) in {mdir}")
        if scratch or not exists:
            finding("info", "memory", f"memory folder for a scratch or missing folder ({entry['folder']}): {len(files)} file(s), probably safe to archive")
        for fname, dp in dead.items():
            for p in dp:
                finding("info", "memory", f"{fname} mentions a path that doesn't exist: {p}")

    # ---------------------------------------------------------- skills layer
    sdir = os.path.join(CLAUDE, "skills")
    names = {}
    skill_text = ""
    for f in glob.glob(os.path.join(sdir, "*", "**", "*.md"), recursive=True):
        if "/synced/" not in f:
            skill_text += size(f)[0]
    for p in sorted(glob.glob(os.path.join(sdir, "*"))):
        base = os.path.basename(p)
        if base == "synced":
            continue  # Cowork cache, handled below
        if not os.path.isdir(p):
            inv["loose"].append(p)
            finding("info", "skills", f"loose file in the skills folder: {base}")
            continue
        if not os.path.isfile(os.path.join(p, "SKILL.md")):
            users = len(re.findall(re.escape(base) + "/", skill_text))
            if users:
                inv["loose"].append(p + f" (support folder, referenced {users}x by skills)")
            else:
                inv["loose"].append(p)
                finding("info", "skills", f"folder in the skills folder with no SKILL.md and no references: {base}")
            continue
        owner, real = classify_skill(p, own)
        text, lines, _ = size(os.path.join(p, "SKILL.md"))
        fm = frontmatter(text)
        name = fm.get("name") or base
        inv["skills"].append({"dir": base, "name": name, "owner": owner, "target": real,
                              "lines": lines, "description": fm.get("description", "")[:160]})
        names.setdefault(name, []).append(base)
        if not os.path.exists(os.path.realpath(p)):
            finding("error", "skills", f"broken skill link: {base}")
        if lines > 500:
            finding("warn", "skills", f"{base}/SKILL.md is {lines} lines (guideline: under 500)")
        if name != base:
            finding("info", "skills", f"skill folder '{base}' declares name '{name}'")
        if owner == "yours (unversioned)":
            finding("warn", "skills", f"{base} is not in any git repo: edits have no history or backup")
    cached = set()
    for pattern in (os.path.join(sdir, "synced", "*", "*", "SKILL.md"),
                    os.path.join(COWORK, "*", "*", "skills", "*", "SKILL.md")):
        cached |= {os.path.basename(os.path.dirname(x)) for x in glob.glob(pattern)}
    for c in sorted(cached):
        inv["skills"].append({"dir": c, "name": c, "owner": "cache", "target": "Cowork / claude.ai sync", "lines": 0, "description": ""})
        if c in names:
            finding("warn", "skills", f"'{c}' exists locally AND as a Cowork copy; the copies can drift")
    # skills sitting in your own repos that aren't linked, or are linked from somewhere else
    linked_targets = {os.path.realpath(os.path.join(sdir, s["dir"])) for s in inv["skills"] if s["owner"] != "cache"}
    roots = {s["target"].split("/skills/")[0] for s in inv["skills"] if s["owner"].startswith("yours") and "/skills/" in s["target"]}
    for root in sorted(roots):
        for sk in sorted(glob.glob(os.path.join(root, "skills", "*", "SKILL.md"))):
            d = os.path.dirname(sk)
            if os.path.realpath(d) in linked_targets:
                continue
            b = os.path.basename(d)
            other = [s for s in inv["skills"] if s["dir"] == b and s["owner"] != "cache"]
            if other:
                finding("warn", "skills", f"'{b}' has a copy in {root} but the active skill is linked from {other[0]['target'].split('/skills/')[0]}; check which one is current")
            else:
                finding("info", "skills", f"'{b}' is in {root} but not linked into ~/.claude/skills (draft, retired or forgotten?)")
            inv["skills"].append({"dir": b, "name": b, "owner": "yours (not linked)", "target": d, "lines": size(sk)[1], "description": ""})

    # ---------------------------------------------------------- plugins
    ip = os.path.join(CLAUDE, "plugins", "installed_plugins.json")
    if os.path.isfile(ip):
        try:
            data = json.load(open(ip))
            inv["plugins"] = sorted((data.get("plugins") or data).keys())
        except (json.JSONDecodeError, AttributeError):
            pass

    # ---------------------------------------------------------- settings + hooks
    setting_files = [os.path.join(CLAUDE, "settings.json"), os.path.join(CLAUDE, "settings.local.json")]
    for cwd in filter(None, projects.values()):
        setting_files += [os.path.join(cwd, ".claude", "settings.json"), os.path.join(cwd, ".claude", "settings.local.json")]
    for f in dict.fromkeys(setting_files):
        if not os.path.isfile(f):
            continue
        try:
            s = json.load(open(f))
        except json.JSONDecodeError as e:
            finding("error", "settings", f"{f} is not valid JSON: {e}")
            continue
        inv["settings"].append({"path": f, "keys": sorted(s.keys()),
                                "cleanupPeriodDays": s.get("cleanupPeriodDays")})
        for event, groups in (s.get("hooks") or {}).items():
            for g in groups:
                for h in g.get("hooks", []):
                    cmd = h.get("command", "")
                    exe = os.path.expanduser(cmd.split()[0]) if cmd else ""
                    ok = bool(exe) and (os.path.exists(exe) or not exe.startswith(("/", "~")))
                    inv["hooks"].append({"file": f, "event": event, "matcher": g.get("matcher", ""), "command": cmd, "exists": ok})
                    if not ok:
                        finding("error", "hooks", f"{event} hook points at a missing script: {cmd}")
    retention = next((x["cleanupPeriodDays"] for x in inv["settings"] if x["cleanupPeriodDays"]), None)
    if not retention:
        finding("warn", "retention", "cleanupPeriodDays not set: transcripts are deleted after 30 days")

    # ---------------------------------------------------------- automation
    cron = run(["crontab", "-l"])
    for line in cron.splitlines():
        if line.strip() and not line.startswith("#"):
            inv["automation"].append({"kind": "cron", "entry": line})
    st = os.path.join(CLAUDE, "scheduled-tasks")
    for t in sorted(glob.glob(os.path.join(st, "*"))):
        if not os.path.isdir(t):
            continue
        inv["automation"].append({"kind": "scheduled-task", "entry": os.path.basename(t)})
    backup_logs = glob.glob(os.path.join(HOME, "Library", "Logs", "*transcript-backup*.log"))
    last_ok = None
    for lg in backup_logs:
        for line in open(lg, errors="replace"):
            if "OK:" in line:
                last_ok = max(last_ok or "", line[1:20])
    inv["backup_last_ok"] = last_ok
    if not backup_logs:
        finding("warn", "backup", "no transcript/memory backup log found: memory is machine-local and unbacked")
    elif not last_ok or last_ok[:10] < (dt.date.today() - dt.timedelta(days=3)).isoformat():
        finding("error", "backup", f"last successful backup: {last_ok or 'never'}")

    # empty extension points
    for d in ("agents", "commands"):
        p = os.path.join(CLAUDE, d)
        if os.path.isdir(p) and not os.listdir(p):
            inv["loose"].append(p + " (empty)")

    if a.json:
        json.dump(inv, open(a.json, "w"), indent=1)
    report = render(inv)
    if a.out:
        open(a.out, "w").write(report)
        print(f"wrote {a.out}")
    else:
        sys.stdout.write(report)


def render(inv):
    o = []
    w = o.append
    F = inv["findings"]
    n = {lvl: sum(1 for f in F if f["level"] == lvl) for lvl in ("error", "warn", "info")}
    w(f"# Claude setup inventory, {inv['generated']}\n")
    w("Read-only. Nothing was changed. Phase 1 of claude-kit consolidation.\n")
    w("## Health\n")
    w("| Check | Result |\n|---|---|")
    for m in inv["memory"]:
        if not m["scratch"]:
            w(f"| MEMORY.md size ({os.path.basename(os.path.dirname(m['dir']))}) | {m['index_lines']} lines / {m['index_bytes']:,} bytes (cap 200 / 25,000) |")
            w(f"| Memory index lint | {'clean' if not m['lint'] else str(len(m['lint'])) + ' problem(s)'} |")
    g = next((r for r in inv["rules"] if r["path"].endswith(".claude/CLAUDE.md")), None)
    if g:
        w(f"| Global CLAUDE.md | {g['lines']} lines / {g['bytes']:,} bytes |")
    w(f"| Last successful backup | {inv.get('backup_last_ok') or 'none found'} |")
    ret = next((s['cleanupPeriodDays'] for s in inv['settings'] if s['cleanupPeriodDays']), None)
    w(f"| Transcript retention | {str(ret) + ' days' if ret else 'default (30 days)'} |")
    w(f"| Hooks | {len(inv['hooks'])} ({sum(1 for h in inv['hooks'] if not h['exists'])} broken) |")
    w(f"| Findings | {n['error']} error, {n['warn']} warning, {n['info']} info |\n")

    w("## Findings\n")
    for lvl in ("error", "warn", "info"):
        for f in F:
            if f["level"] == lvl:
                w(f"- **{lvl}** [{f['area']}] {f['text']}")
    if not F:
        w("None.")
    w("")

    w("## Rules layer (CLAUDE.md and rules files)\n")
    w("| File | Owner | Lines | Modified | Sections |\n|---|---|---|---|---|")
    for r in inv["rules"]:
        w(f"| `{r['path']}` | {r['owner']} | {r['lines']} | {r['modified']} | {'; '.join(r['sections'][:8])} |")
    w("")

    w("## Memory layer\n")
    for m in inv["memory"]:
        tag = " (scratch/missing folder)" if m["scratch"] or not m["folder_exists"] else ""
        types = ", ".join(f"{k} {v}" for k, v in sorted(m["types"].items()))
        w(f"### `{m['folder']}`{tag}\n")
        w(f"{m['files']} notes ({types or 'none'}); index {m['index_lines']} lines / {m['index_bytes']:,} bytes; newest {m['newest']}.\n")
        if m["lint"]:
            w("Lint: " + "; ".join(m["lint"][:10]) + "\n")
    w("")

    w("## Skills layer\n")
    by = {}
    for s in inv["skills"]:
        by.setdefault(s["owner"].split(" (")[0] if s["owner"].startswith("shared") else s["owner"], []).append(s)
    for owner in sorted(by):
        items = by[owner]
        w(f"### {owner} ({len(items)})\n")
        if owner in ("shared", "cache"):
            roots = {}
            for s in items:
                key = s["target"].split("/skills/")[0] if "/skills/" in s["target"] else s["target"]
                roots.setdefault(key, []).append(s["dir"])
            for k, v in roots.items():
                w(f"- `{k}`: {', '.join(sorted(v))}")
        else:
            for s in sorted(items, key=lambda x: x["dir"]):
                w(f"- `{s['dir']}` ({s['lines']} lines) → `{s['target']}`")
        w("")
    if inv["plugins"]:
        w("### plugins\n\n" + ", ".join(inv["plugins"]) + "\n")

    w("## Hooks\n")
    w("| Event | Matcher | Command | OK | Defined in |\n|---|---|---|---|---|")
    for h in inv["hooks"]:
        w(f"| {h['event']} | {h['matcher']} | `{h['command']}` | {'yes' if h['exists'] else '**missing**'} | `{h['file']}` |")
    w("")
    w("## Automation\n")
    for x in inv["automation"]:
        w(f"- {x['kind']}: `{x['entry']}`")
    if inv["loose"]:
        w("\n## Loose or empty items\n")
        for x in inv["loose"]:
            w(f"- `{x}`")
    w("")
    return "\n".join(o)


if __name__ == "__main__":
    main()
