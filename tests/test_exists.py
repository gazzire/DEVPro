import json
import tempfile
import unittest
from pathlib import Path

from devpro import exists

PUBLISHED = {("PyPI", "requests"): {"2.0.0"}, ("npm", "left-pad"): {"1.3.0"}, ("npm", "@a/b"): {"1.0.0"}}


class ExistsTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)

    def write(self, name, text):
        (self.root / name).write_text(text, encoding="utf-8")

    def run_check(self, fetch=lambda e, n: PUBLISHED.get((e, n))):
        return exists.check(self.root, fetch)

    def test_invented_name_and_missing_version(self):
        self.write("requirements.txt", "# x\n-r base.txt\nrequests==9.9.9\nreqeusts-pro==1.0\n")
        text = self.run_check()
        self.assertIn("reqeusts-pro (requirements.txt): não existe", text)
        self.assertIn("a versão 9.9.9 não existe", text)
        self.assertIn("Com problema: 2", text)

    def test_version_not_fixed(self):
        self.write("requirements.txt", "requests>=2\n")
        self.write("package.json", json.dumps({"dependencies": {
            "left-pad": "^1.3.0", "@a/b": "1.0.0", "local": "file:../x"}}))
        text = self.run_check()
        self.assertIn("requests (requirements.txt): sem versão fixa", text)
        self.assertIn("left-pad (package.json): sem versão fixa", text)
        self.assertIn("Com problema: 2", text)

    def test_lock_file_fixes_the_version(self):
        self.write("package.json", json.dumps({"dependencies": {"left-pad": "^1.3.0"}}))
        self.write("package-lock.json", "{}")
        self.assertIn("Com problema: 0", self.run_check())

    def test_no_internet_is_not_a_missing_name(self):
        def down(ecosystem, name):
            raise OSError("offline")
        self.write("requirements.txt", "requests==2.0.0\n")
        text = self.run_check(down)
        self.assertIn("Com problema: 0", text)
        self.assertIn("Não deu para conferir: requests", text)


if __name__ == "__main__":
    unittest.main()
