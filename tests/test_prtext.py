import shutil
import tempfile
import unittest

from devpro import prtext
from tests import repo


@unittest.skipUnless(shutil.which("git"), "git not installed")
class PullRequestText(unittest.TestCase):
    def test_from_a_branch(self):
        with tempfile.TemporaryDirectory() as folder:
            repo.start(folder, **{"a.py": "x = 1\n"})
            repo.git(folder, "switch", "-qc", "work")
            repo.write(folder, "a.py", "x = 2\n")
            repo.write(folder, "tests/test_a.py", "y = 1\n")
            repo.git(folder, "add", ".")
            repo.git(folder, "commit", "-qm", "Change the value")
            text = prtext.write(folder)
            self.assertIn("Título: Change the value\n", text)
            self.assertIn("`a.py` (alterado)", text)
            self.assertIn("alterados: `tests/test_a.py`", text)
            self.assertIn("## Risco: baixo", text)

    def test_nothing_changed(self):
        with tempfile.TemporaryDirectory() as folder:
            repo.start(folder, **{"a.py": "x = 1\n"})
            with self.assertRaises(ValueError):
                prtext.write(folder)


if __name__ == "__main__":
    unittest.main()
