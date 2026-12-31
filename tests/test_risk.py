import shutil
import tempfile
import unittest

from devpro import risk
from tests import repo


@unittest.skipUnless(shutil.which("git"), "git not installed")
class Risk(unittest.TestCase):
    def test_levels(self):
        with tempfile.TemporaryDirectory() as folder:
            repo.start(folder, **{"a.py": "x = 1\n"})
            repo.write(folder, "a.py", "x = 2\n")
            self.assertEqual(risk.assess(folder)[0], "baixo")
            repo.write(folder, "login.py", "y = 1\n")
            level, reasons, _ = risk.assess(folder)
            self.assertEqual(level, "médio")
            self.assertIn("login.py", reasons[0])
            repo.write(folder, "a.py", "eval(x)\n")
            self.assertEqual(risk.assess(folder)[0], "alto")
            self.assertIn("NÃO pode juntar", risk.to_text(*risk.assess(folder)))


if __name__ == "__main__":
    unittest.main()
