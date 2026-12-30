import tempfile
import unittest
from pathlib import Path

from devpro import draft


class Draft(unittest.TestCase):
    def test_draft_of_one_finding(self):
        with tempfile.TemporaryDirectory() as folder:
            Path(folder, "a.py").write_text("x = 1\neval(x + y)\n", encoding="utf-8")
            text = draft.draft(folder, "a.py:2")
            self.assertIn("Possible code injection in `a.py`", text)
            self.assertIn("line 2", text)
            with self.assertRaises(ValueError):
                draft.draft(folder, "a.py:1")
            with self.assertRaises(ValueError):
                draft.draft(folder, "a.py")


if __name__ == "__main__":
    unittest.main()
