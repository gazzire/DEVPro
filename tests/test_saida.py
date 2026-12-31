import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path

from devpro import cli


def run(*args):
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = cli.main(list(args))
    return code, out.getvalue()


class Save(unittest.TestCase):
    def test_saves_and_never_overwrites(self):
        with tempfile.TemporaryDirectory() as folder:
            Path(folder, "a.py").write_text("eval(x)\n", encoding="utf-8")
            goal = Path(folder, "report.txt")
            self.assertEqual(run(folder, "--out", str(goal))[0], 0)
            self.assertIn("a.py:1", goal.read_text(encoding="utf-8"))
            goal.write_text("keep", encoding="utf-8")
            self.assertEqual(run(folder, "--out", str(goal))[0], 1)
            self.assertEqual(goal.read_text(encoding="utf-8"), "keep")

    def test_docs_as_json(self):
        with tempfile.TemporaryDirectory() as folder:
            Path(folder, "README.md").write_text("[a](gone.md)\n", encoding="utf-8")
            report = json.loads(run(folder, "--docs", "--format", "json")[1])
            self.assertEqual((report["findings"][0]["file"], report["findings"][0]["line"]), ("README.md", 1))
            self.assertEqual(run(folder, "--deps", "--format", "json")[0], 1)
