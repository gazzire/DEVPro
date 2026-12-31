import tempfile
import unittest
from pathlib import Path

from devpro import translations


class TranslationsTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)

    def write(self, name, text):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")

    def problems(self):
        return [(f[0], f[1], f[3]) for f in translations.check(self.root)[0]]

    def test_json_and_broken_file(self):
        self.write("locales/en.json", '{"a": "Hi {name}", "b": {"c": "x"}}')
        self.write("locales/pt-BR.json", '{"a": "Oi {nome}"}')
        self.write("locales/es.json", '{"a": "Hola {name}",}')
        found = self.problems()
        self.assertEqual([f[:2] for f in found],
                         [("alta", "locales/es.json"), ("alta", "locales/pt-BR.json"), ("média", "locales/pt-BR.json")])
        self.assertIn("b.c", found[2][2])

    def test_android_python_and_readme(self):
        self.write("res/values/strings.xml", '<resources><string name="a">%1$s ok</string>'
                                             '<string name="n" translatable="false">X</string></resources>')
        self.write("res/values-pt/strings.xml", '<resources><string name="a">ok</string></resources>')
        self.write("labels.py", 'T = {"en": {"a": "{n} files", "b": "x"}, "pt": {"a": "{n} arquivos"}}\n')
        self.write("README.md", "## One\n`--fast`\n")
        self.write("README.pt-BR.md", "## Um\n")
        self.assertEqual(sorted(f[1] for f in self.problems()),
                         ["README.pt-BR.md", "labels.py [pt]", "res/values-pt/strings.xml"])

    def test_arb_and_empty_text(self):
        self.write("lib/app_en.arb", '{"@@locale": "en", "a": "Hi {name}", "@a": {}, "b": "x"}')
        self.write("lib/app_pt_BR.arb", '{"@@locale": "pt", "a": "Oi {name}", "b": " "}')
        self.assertEqual([f[1:] for f in self.problems()], [("lib/app_pt_BR.arb", "Texto vazio em 'b'")])

    def test_quiet_when_equal(self):
        self.write("i18n/en/app.json", '{"a": "{n}"}')
        self.write("i18n/pt/app.json", '{"a": "{n}"}')
        self.assertEqual(self.problems(), [])


if __name__ == "__main__":
    unittest.main()
