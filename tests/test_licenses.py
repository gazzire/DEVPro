import json
import tempfile
import unittest
import zipfile
from pathlib import Path

from devpro import licenses


class LicensesTest(unittest.TestCase):
    def test_families(self):
        for text, family in (("GPL-3.0-only", licenses.STRONG), ("AGPL-3.0", licenses.STRONG), ("LGPL-2.1", licenses.WEAK),
                             ("GNU Lesser General Public License v3 (LGPLv3)", licenses.WEAK), ("GNU General Public License v3 (GPLv3)", licenses.STRONG),
                             ("MIT OR GPL-2.0", licenses.FREE), ("MIT AND GPL-2.0", licenses.STRONG), ("", licenses.UNKNOWN), ("Proprietary", licenses.UNKNOWN)):
            self.assertEqual(licenses.classify(text), family, text)

    def test_project(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root / "package-lock.json").write_text(json.dumps({"packages": {
                "node_modules/livre": {"version": "1.0.0", "license": "MIT"}, "node_modules/preso": {"version": "2.0.0"}}}), encoding="utf-8")
            (root / "node_modules/preso").mkdir(parents=True)
            (root / "node_modules/preso/package.json").write_text('{"version": "2.0.0", "license": {"type": "GPL-3.0"}}', encoding="utf-8")
            (root / "requirements.txt").write_text("minha-lib==3.0\n", encoding="utf-8")
            info = root / ".venv/Lib/site-packages/minha_lib-3.0.dist-info"
            info.mkdir(parents=True)
            (info / "METADATA").write_text("Name: minha-lib\nLicense: BSD\n\nGPL no texto\n", encoding="utf-8")
            found, _ = licenses.licenses(folder)
            report = licenses.check(folder)
        self.assertEqual([(i[1], i[0]) for i in found], [("preso", licenses.STRONG), ("livre", licenses.FREE), ("minha-lib", licenses.FREE)])
        self.assertIn("não tem arquivo LICENSE", report)


class PackageTest(unittest.TestCase):
    def test_missing_notices_in_a_release(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder, "app.zip")
            with zipfile.ZipFile(path, "w") as archive:
                for name in ("app/LICENSE", "app/main.js", "app/node_modules/a/index.js", "app/node_modules/a/LICENSE.md",
                             "app/node_modules/@x/b/index.js", "app/vendor/c/c.py", "app/pkg-1.0.dist-info/licenses/LICENSE"):
                    archive.writestr(name, "x")
            report = licenses.package(path)
        self.assertIn("próprio projeto: tem", report)
        self.assertIn("app/node_modules/@x/b\n", report)
        self.assertIn("app/vendor/c\n", report)
        self.assertNotIn("node_modules/a", report)
        self.assertNotIn("dist-info\n", report)


if __name__ == "__main__":
    unittest.main()
