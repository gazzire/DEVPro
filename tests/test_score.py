import tempfile
import unittest
from pathlib import Path

from devpro import score


class Score(unittest.TestCase):
    def test_weights_and_cap(self):
        high = [("alta", "a.py", n, "Problema: x", "") for n in range(1, 11)]
        self.assertEqual(score.grade([])[0], 100)
        self.assertEqual(score.grade(high[:1])[0], 90)
        self.assertEqual(score.grade(high)[0], 60)
        self.assertEqual(score.grade(high)[1][0][2:], (10, "a.py:1"))

    def test_report_of_a_folder(self):
        with tempfile.TemporaryDirectory() as folder:
            Path(folder, "a.py").write_text("eval(x)\n", encoding="utf-8")
            self.assertIn("Nota: 90 de 100", score.check(folder))

    def test_nothing_to_grade(self):
        with tempfile.TemporaryDirectory() as folder, self.assertRaises(ValueError):
            score.check(folder)


if __name__ == "__main__":
    unittest.main()
