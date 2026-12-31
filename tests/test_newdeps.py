import shutil
import tempfile
import unittest

from devpro import newdeps
from tests import repo


@unittest.skipUnless(shutil.which("git"), "git not installed")
class NewDependencies(unittest.TestCase):
    def test_new_and_moved_versions(self):
        with tempfile.TemporaryDirectory() as folder:
            repo.start(folder)
            repo.write(folder, "requirements.txt", "flask==1.0\nrequests==2.0\n")
            repo.git(folder, "add", ".")
            repo.git(folder, "commit", "-qm", "libs")
            repo.write(folder, "requirements.txt", "flask==1.1\nrequests==2.0\n")
            repo.write(folder, "web/package.json", '{"dependencies": {"leftpad": "^1.0"}}')
            found = [(name, before, now) for _, name, before, now, _ in newdeps.compare(folder)]
            self.assertEqual(found, [("flask", "1.0", "1.1"), ("leftpad", None, "^1.0")])
            self.assertIn("nova, ^1.0", newdeps.to_text(newdeps.compare(folder)))


if __name__ == "__main__":
    unittest.main()
