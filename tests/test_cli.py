import contextlib
import io
import tempfile
import unittest
from pathlib import Path

from devpro import cli


class CommandLine(unittest.TestCase):
    def test_api_option_runs(self):
        with tempfile.TemporaryDirectory() as folder:
            description = Path(folder, "openapi.json")
            description.write_text('{"paths": {}}', encoding="utf-8")
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(cli.main([folder, "--api", str(description)]), 0)


if __name__ == "__main__":
    unittest.main()
