"""Tests for check_terms.py --history. Run: python3 -m unittest discover -s guard -p 'test_*.py' -v"""
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parent / "check_terms.py"


class HistoryModeTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.repo = Path(self.tmp.name) / "repo"
        self.repo.mkdir()
        self.terms = Path(self.tmp.name) / "terms.txt"
        self.terms.write_text("Acme Health\nacmecorp*\n", encoding="utf-8")
        self.git("init", "-q", "-b", "main")

    def tearDown(self):
        self.tmp.cleanup()

    def git(self, *args, email="dev@example.com"):
        env = dict(
            os.environ,
            GIT_AUTHOR_NAME="Dev", GIT_AUTHOR_EMAIL=email,
            GIT_COMMITTER_NAME="Dev", GIT_COMMITTER_EMAIL=email,
        )
        subprocess.run(["git", *args], cwd=self.repo, env=env, check=True, capture_output=True)

    def commit_file(self, name, text, message="change", email="dev@example.com"):
        path = self.repo / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
        self.git("add", name, email=email)
        self.git("commit", "-q", "-m", message, email=email)

    def run_history(self):
        env = dict(os.environ, CLAUDE_KIT_TERMS=str(self.terms))
        return subprocess.run(
            [sys.executable, "-I", str(SCRIPT), "--history"],
            cwd=self.repo, env=env, capture_output=True, text=True,
        )

    def test_clean_history_passes(self):
        self.commit_file("notes.md", "Built for a customer\n")
        result = self.run_history()
        self.assertEqual(result.returncode, 0, result.stdout)

    def test_term_removed_later_is_still_caught(self):
        self.commit_file("notes.md", "Built for Acme Health\n")
        self.commit_file("notes.md", "Built for a customer\n")
        result = self.run_history()
        self.assertEqual(result.returncode, 1)
        self.assertIn("added notes.md", result.stdout)
        self.assertIn("Acme Health", result.stdout)

    def test_author_email_is_checked(self):
        self.commit_file("notes.md", "hello\n", email="kai@acmecorp.com")
        result = self.run_history()
        self.assertEqual(result.returncode, 1)
        self.assertIn("author", result.stdout)

    def test_commit_message_is_checked(self):
        self.commit_file("notes.md", "hello\n", message="Fix for Acme Health")
        result = self.run_history()
        self.assertEqual(result.returncode, 1)
        self.assertIn("message", result.stdout)

    def test_example_blocklist_is_skipped(self):
        self.commit_file("guard/blocked-terms.example.txt", "Acme Health\n")
        result = self.run_history()
        self.assertEqual(result.returncode, 0, result.stdout)


if __name__ == "__main__":
    unittest.main()
