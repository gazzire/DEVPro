import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

from devpro import hook
from tests import repo

KEY = "AKIA" + "ABCDEFGHIJKLMNOP"  # built here so the test file holds no key


@unittest.skipUnless(shutil.which("git"), "git not installed")
class Hook(unittest.TestCase):
    def test_reads_what_is_staged(self):
        with tempfile.TemporaryDirectory() as folder:
            repo.start(folder)
            repo.write(folder, "a.py", f'k = "{KEY}"\n')
            self.assertEqual(hook.staged(folder), [])
            repo.git(folder, "add", "a.py")
            repo.write(folder, "a.py", "k = 1\n")  # the disk changed, the staged text did not
            self.assertEqual([f[:2] for f in hook.staged(folder)], [("a.py", 1)])
            self.assertNotIn(KEY, hook.to_text(hook.staged(folder)))

    def test_installed_hook_stops_the_commit(self):
        with tempfile.TemporaryDirectory() as folder:
            repo.start(folder)
            hook.install(folder)
            with self.assertRaises(ValueError):
                hook.install(folder)
            repo.write(folder, "a.py", f'k = "{KEY}"\n')
            repo.git(folder, "add", "a.py")
            with self.assertRaises(subprocess.CalledProcessError):
                repo.git(folder, "commit", "-qm", "key")
            repo.write(folder, "a.py", "k = 1\n")
            repo.git(folder, "add", "a.py")
            repo.git(folder, "commit", "-qm", "clean")


if __name__ == "__main__":
    unittest.main()
