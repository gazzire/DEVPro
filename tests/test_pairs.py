import subprocess
import tempfile
import unittest
from pathlib import Path

from devpro import pairs


def git(folder, *args):
    subprocess.run(["git", "-C", str(folder), "-c", "user.name=t", "-c", "user.email=t@t", "-c", "core.autocrlf=false", *args],
                   check=True, capture_output=True)


class PairsTest(unittest.TestCase):
    def test_partner_left_behind(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            git(root, "init", "-q")
            for turn in range(5):
                (root / "README.md").write_text(f"{turn}\n")
                (root / "LEIAME.md").write_text(f"{turn}\n")
                (root / f"other{turn}.py").write_text("x = 1\n")
                git(root, "add", "-A")
                git(root, "commit", "-qm", "step")
            self.assertIn("README.md -> LEIAME.md  (5 de 5 vezes)", pairs.check(folder))
            (root / "README.md").write_text("new\n")
            text = pairs.check(folder)
            self.assertIn("Talvez faltem: 1", text)
            self.assertIn("LEIAME.md  (mudou em 5 das 5 vezes que README.md mudou)", text)
            (root / "LEIAME.md").write_text("new\n")
            self.assertIn("Talvez faltem: 0", pairs.check(folder))


if __name__ == "__main__":
    unittest.main()
