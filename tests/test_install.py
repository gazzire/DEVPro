import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from devpro import install


class InstallTest(unittest.TestCase):
    def test_copy_runs_alone_and_can_be_redone(self):
        with tempfile.TemporaryDirectory() as folder:
            install.copy(folder)
            where = install.copy(folder)
            done = subprocess.run([sys.executable, "-P", "-c", "import devpro.mcp, sys; print(devpro.mcp.__file__)"],
                                  cwd=folder, env={"PYTHONPATH": str(where), "SYSTEMROOT": "C:\\Windows"},
                                  capture_output=True, text=True, check=True)
            self.assertIn(str(where), done.stdout)


if __name__ == "__main__":
    unittest.main()
