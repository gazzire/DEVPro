import contextlib
import io
import tempfile
import unittest
from pathlib import Path

from devpro import cli, review


class Secrets(unittest.TestCase):
    def problems(self, code):
        return " | ".join(f[2] for f in review.check(code, ".py"))

    def test_accepted_line(self):
        self.assertFalse(self.problems('senha = "abc12345"  # devpro: ok'))

    def test_placeholder_is_not_a_secret(self):
        self.assertFalse(self.problems("h = {'X-Token': '__TOKEN__'}"))

    def test_secret_is_never_shown(self):
        key = "AKIA" + "B" * 16
        with tempfile.TemporaryDirectory() as folder:
            Path(folder, "a.py").write_text(f'k = "{key}"\nsenha = "abc12345"\n', encoding="utf-8")  # devpro: ok
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                self.assertEqual(cli.main([folder]), 0)
        self.assertIn("a.py:1", out.getvalue())
        self.assertIn("a.py:2", out.getvalue())
        self.assertNotIn(key, out.getvalue())
        self.assertNotIn("abc12345", out.getvalue())

if __name__ == "__main__":
    unittest.main()
