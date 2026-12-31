import tempfile
import unittest
from pathlib import Path

from devpro import jsonl

LINES = ['{"level":"info","code":"OK"}', '{"level":"error","code":"E42"}', '{"error":{"type":"Timeout"}}',
         'not json', '{"status":503}', '{"level":50,"msg":"user 7 missing"}', '{"level":"error","msg":"user 9 missing"}',
         '{"error_code":"E42"}', '[1]', '']


class Jsonl(unittest.TestCase):
    def test_counts_and_first_line(self):
        found, total, broken = jsonl.read(LINES)
        self.assertEqual(found, {"E42": [2, 2], "Timeout": [1, 3], "HTTP 503": [1, 5], "user # missing": [2, 6]})
        self.assertEqual((total, broken), (9, [4]))

    def test_only_five_in_the_report(self):
        with tempfile.TemporaryDirectory() as folder:
            log = Path(folder, "a.jsonl")
            log.write_text("".join(f'{{"error_code":"C{n}"}}\n' * (9 - n) for n in range(7)), encoding="utf-8")
            report = jsonl.check(log)
        self.assertIn("9x  C0  (primeira na linha 1)", report)
        self.assertIn("C4", report)
        self.assertNotIn("C5", report)


if __name__ == "__main__":
    unittest.main()
