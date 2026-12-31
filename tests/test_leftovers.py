import tempfile
import unittest
from pathlib import Path

from devpro import leftovers


class LeftoversTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)

    def write(self, name, text):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")

    def test_finds_each_kind(self):
        self.write("app.py", "# TODO: fix\nURL = 'https://example.com/a'\nKEY = 'YOUR_KEY_HERE'\n")
        self.write("index.html", "<p>Lorem ipsum dolor</p>\n<p>[insira o telefone]</p>\n")
        findings, read, left = leftovers.check(self.root)
        self.assertEqual((len(findings), read, left), (5, 2, []))

    def test_quiet_on_normal_text_tests_and_accepted_lines(self):
        self.write("app.py", "todo = []  # todo o conteúdo\nA = 'http://example.com'  # devpro: ok\n")
        self.write("tests/test_a.py", "# TODO\n")
        self.write(".env.example", "KEY=CHANGEME\n")
        self.write("testes.py", "# TODO\n")
        self.assertEqual(leftovers.check(self.root)[0], [])


if __name__ == "__main__":
    unittest.main()
