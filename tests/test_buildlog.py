import tempfile
import unittest
from pathlib import Path

from devpro import buildlog, redact

LOG = """2026-12-01T10:00:00Z Collecting things
2026-12-01T10:00:01Z ERROR: test 12 failed in /home/a/x/app.py
2026-12-01T10:00:09Z ERROR: test 13 failed in /tmp/b/app.py
2 tests skipped
Retrying in 5 seconds
ValueError: bad value
Finished with 0 errors
"""


class BuildLog(unittest.TestCase):
    def test_groups(self):
        groups, skipped, again = buildlog.read(LOG)
        self.assertEqual([(g[0], g[1]) for g in groups], [(2, 2), (1, 6)])
        self.assertEqual((skipped, again), ([4], [5]))

    def test_report_hides_credentials(self):
        with tempfile.TemporaryDirectory() as folder:
            log = Path(folder, "build.log")
            log.write_text("error: password=hunter22 at https://a:s3cr3tpw@h.test\n", encoding="utf-8")
            report = buildlog.check(log)
        self.assertIn("linha 1", report)
        self.assertNotIn("hunter22", report)
        self.assertNotIn("s3cr3tpw", report)

    def test_nothing_failed(self):
        with tempfile.TemporaryDirectory() as folder:
            log = Path(folder, "ok.log")
            log.write_text("all good\n0 failed\n", encoding="utf-8")
            self.assertIn("Nenhuma linha", buildlog.check(log))

    def test_color_and_length_are_cut(self):
        self.assertEqual(redact.line("\x1b[31mboom\x1b[0m"), "boom")
        self.assertEqual(len(redact.line("x" * 500)), redact.SIZE + 1)


if __name__ == "__main__":
    unittest.main()
