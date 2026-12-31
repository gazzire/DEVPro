import tempfile
import unittest
from pathlib import Path

from devpro import langs


class Langs(unittest.TestCase):
    def test_translation_files(self):
        out = langs.compare_texts('{"a": "Hi {name}", "b": {"c": "x"}, "d": "y", "@a": {}}',
                                  '{"a": "Oi {nome}", "d": ""}')
        self.assertEqual(out[0], "falta em português: b.c")
        self.assertIn("marcadores diferentes em a", out[1])
        self.assertEqual(out[2], "vazio em d")

    def test_folder(self):
        with tempfile.TemporaryDirectory() as folder:
            Path(folder, "README.md").write_text("# T\n\n## Use\n\n```\nx --fast\n```\n", encoding="utf-8")
            Path(folder, "README.pt-BR.md").write_text("# T\n", encoding="utf-8")
            Path(folder, "en.json").write_text('{"a": "1"}', encoding="utf-8")
            Path(folder, "pt.json").write_text('{"a": "1"}', encoding="utf-8")
            Path(folder, "other.json").write_text("{}", encoding="utf-8")
            report = langs.check(folder)
        self.assertIn("Pares em inglês e português: 2.", report)
        self.assertIn("--fast só aparece em inglês", report)
        self.assertNotIn("en.json e", report)


if __name__ == "__main__":
    unittest.main()
