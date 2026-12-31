import json
import tempfile
import unittest
from pathlib import Path

from devpro import exists

def info(*versions, last="2999-01-01", abandoned=None):
    return {"versions": set(versions), "last": last, "abandoned": abandoned}


PUBLISHED = {("PyPI", "requests"): info("2.0.0"), ("npm", "left-pad"): info("1.3.0"), ("npm", "@a/b"): info("1.0.0")}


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

    def test_abandoned_and_old(self):
        self.write("requirements.txt", "gone==1.0\nquiet==1.0\n")
        known = {"gone": info("1.0", abandoned="marcado como inativo pelo autor"), "quiet": info("1.0", last="2019-05-01")}
        text = self.run_check(lambda e, n: known[n])
        self.assertIn("[média] gone (requirements.txt): marcado como inativo", text)
        self.assertIn("[baixa] quiet (requirements.txt): sem lançamento desde 2019-05-01", text)

    def test_reads_the_registry_answers(self):
        npm = exists.facts("npm", {"dist-tags": {"latest": "2.0.0"}, "modified": "2020-01-02T00:00:00Z",
                                   "versions": {"2.0.0": {"deprecated": "use other"}}})
        self.assertEqual((npm["last"], npm["abandoned"]), ("2020-01-02", "marcado como obsoleto: use other"))
        pypi = exists.facts("PyPI", {"releases": {"1.0": [{"upload_time_iso_8601": "2018-03-04T00:00:00Z"}]}})
        self.assertEqual((pypi["last"], pypi["abandoned"]), ("2018-03-04", None))

    def test_no_internet_is_not_a_missing_name(self):
        def down(ecosystem, name):
            raise OSError("offline")
        self.write("requirements.txt", "requests==2.0.0\n")
        text = self.run_check(down)
        self.assertIn("Com problema: 0", text)
        self.assertIn("Não deu para conferir: requests", text)


if __name__ == "__main__":
    unittest.main()
