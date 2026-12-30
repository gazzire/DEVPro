import json
import tempfile
import unittest
from pathlib import Path

from devpro import cli, deps


class Libraries(unittest.TestCase):
    def test_reads_every_kind_of_file(self):
        with tempfile.TemporaryDirectory() as folder:
            Path(folder, "requirements.txt").write_text("Django==3.2.0  # web\nrequests>=2\n-r other.txt\n", encoding="utf-8")
            Path(folder, "uv.lock").write_text('[[package]]\nname = "flask"\nversion = "2.0.0"\n', encoding="utf-8")
            Path(folder, "package-lock.json").write_text(json.dumps({"packages": {"": {"version": "1.0.0"},
                "node_modules/a/node_modules/@b/c": {"version": "4.0.0"}}}), encoding="utf-8")
            Path(folder, "composer.lock").write_text(json.dumps({"packages": [{"name": "x/y", "version": "v1.2.3"}]}), encoding="utf-8")
            found, unreadable = deps.packages(folder)
        self.assertEqual({f[:3] for f in found}, {("PyPI", "Django", "3.2.0"), ("PyPI", "flask", "2.0.0"),
                                                  ("npm", "@b/c", "4.0.0"), ("Packagist", "x/y", "1.2.3")})
        self.assertEqual(unreadable, [])

    def test_broken_file_is_reported(self):
        with tempfile.TemporaryDirectory() as folder:
            Path(folder, "package-lock.json").write_text("{", encoding="utf-8")
            self.assertEqual(deps.packages(folder), ([], ["package-lock.json"]))
            self.assertEqual(cli.main([folder, "--deps"]), 0)


if __name__ == "__main__":
    unittest.main()
