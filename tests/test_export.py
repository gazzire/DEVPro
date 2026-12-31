import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path

from devpro import cli


def run(*args):
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        cli.main(list(args))
    return json.loads(out.getvalue())


class Export(unittest.TestCase):
    def test_json_and_sarif(self):
        with tempfile.TemporaryDirectory() as folder:
            Path(folder, "a.py").write_text("eval(x)\n", encoding="utf-8")
            Path(folder, "run.sh").write_text("rm -rf /\n", encoding="utf-8")
            self.assertEqual(run(folder, "--format", "json")["findings"][0]["line"], 1)
            result = run(folder, "--agents", "--format", "sarif")["runs"][0]["results"]
            self.assertIn("run.sh", [r["locations"][0]["physicalLocation"]["artifactLocation"]["uri"] for r in result])


if __name__ == "__main__":
    unittest.main()
