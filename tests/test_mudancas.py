import contextlib
import io
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

from devpro import cli, review


@unittest.skipUnless(shutil.which("git"), "git not installed")
class Changes(unittest.TestCase):
    def test_only_changed_and_new_lines(self):
        with tempfile.TemporaryDirectory() as folder:
            def git(*args):
                subprocess.run(["git", "-C", folder, "-c", "user.name=t", "-c", "user.email=t@t.test", *args],
                               check=True, capture_output=True)

            git("init", "-q")
            Path(folder, "old.py").write_text("eval(a)\n", encoding="utf-8")
            Path(folder, "same.py").write_text("eval(b)\n", encoding="utf-8")
            git("add", ".")
            git("commit", "-qm", "first")
            Path(folder, "old.py").write_text("eval(a)\neval(c)\n", encoding="utf-8")
            Path(folder, "new file.py").write_text("eval(d)\n", encoding="utf-8")
            findings = review.review(folder, "HEAD")[0]
            self.assertEqual({(f[1], f[2]) for f in findings}, {("old.py", 2), ("new file.py", 1)})
            with self.assertRaises(ValueError):
                review.review(folder, "--output=x")

if __name__ == "__main__":
    unittest.main()
