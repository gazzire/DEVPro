import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from devpro import install


class InstallTest(unittest.TestCase):
    def test_copy_runs_alone_and_can_be_redone(self):
        with tempfile.TemporaryDirectory() as folder, tempfile.TemporaryDirectory() as other:
            install.copy(folder)
            where = install.copy(folder)
            done = subprocess.run([sys.executable, "-c", "import devpro.mcp; print(devpro.mcp.__file__)"],
                                  cwd=other, env={**os.environ, "PYTHONPATH": str(where)},
                                  capture_output=True, text=True, check=True)
            self.assertEqual(Path(done.stdout.strip()).resolve(), (where / "devpro" / "mcp.py").resolve())
            self.assertIn(str(where), install.command(where))


if __name__ == "__main__":
    unittest.main()
