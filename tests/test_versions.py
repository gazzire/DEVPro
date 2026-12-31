import tempfile
import unittest
from pathlib import Path

from devpro import versions


class VersionsTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)

    def write(self, name, text):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")

    def project(self, changelog):
        self.write("CHANGELOG.md", f"# Changelog\n\n## [Unreleased]\n\n## [{changelog}] - 2026-01-01\n## [0.1.0]\n")
        self.write("pyproject.toml", '[tool.x]\nversion = "9.9"\n[project]\nversion = "1.2.0"\n')
        self.write("app/__init__.py", '__version__ = "1.2.0"\n')
        self.write("README.md", "Version 1.2\nPython version 3.10 or newer\n")
        return versions.check(self.root)

    def test_all_agree(self):
        self.assertIn("4 arquivos concordam", self.project("1.2.0"))

    def test_changelog_ahead(self):
        text = self.project("1.3.0")
        self.assertIn("Versões diferentes", text)
        self.assertIn("1.3.0  CHANGELOG.md:5", text)

    def test_nothing_to_compare(self):
        self.write("package.json", '{"version": "1.0.0"}')
        self.assertIn("nada a comparar", versions.check(self.root))


if __name__ == "__main__":
    unittest.main()
