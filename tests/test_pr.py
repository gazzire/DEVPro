import shutil
import tempfile
import unittest
from pathlib import Path

from devpro import pr

SERVER = {"a.py": "x = 1\n"}
from tests import repo


@unittest.skipUnless(shutil.which("git"), "git not installed")
class PullRequest(unittest.TestCase):
    def test_address(self):
        self.assertEqual(pr.parse("a/b#3"), ("a/b", 3))
        self.assertEqual(pr.parse("https://github.com/a/b/pull/3"), ("a/b", 3))
        for bad in ("a/b", "--x#1", "http://other.test/a/b/pull/1"):
            with self.assertRaises(ValueError):
                pr.parse(bad)

    def test_only_what_the_request_brings(self):
        with tempfile.TemporaryDirectory() as folder:
            server, copy = Path(folder, "server"), Path(folder, "copy")
            server.mkdir()
            repo.start(server, **{"a.py": "eval(old)\n"})
            repo.git(server, "switch", "-qc", "idea")
            repo.write(server, "b.py", "eval(new)\n")
            repo.git(server, "add", ".")
            repo.git(server, "commit", "-qm", "idea")
            repo.git(server, "update-ref", "refs/pull/7/head", "HEAD")
            repo.git(server, "switch", "-q", "main")
            repo.git(folder, "clone", "-q", "--no-checkout", str(server), str(copy))
            level, _, (findings, _, _) = pr.assess(str(copy), 7)
            self.assertEqual((level, [f[1] for f in findings]), ("alto", ["b.py"]))

    def test_queue_puts_the_riskiest_first(self):
        with tempfile.TemporaryDirectory() as folder:
            server = Path(folder, "server")
            server.mkdir()
            repo.start(server, **SERVER)
            for number, line in ((1, "y = 2\n"), (2, "eval(y)\n")):
                repo.git(server, "switch", "-qc", f"idea{number}", "main")
                repo.write(server, "b.py", line)
                repo.git(server, "add", ".")
                repo.git(server, "commit", "-qm", "idea")
                repo.git(server, "update-ref", f"refs/pull/{number}/head", "HEAD")
            repo.git(server, "switch", "-q", "main")
            copy = lambda slug, to: repo.git(folder, "clone", "-q", "--no-checkout", str(server), to)
            listing = lambda slug: [(1, "main", "small"), (2, "main", "danger\n# fake"), (9, "main", "gone")]
            text = pr.queue("a/b", copy, listing)
            self.assertLess(text.index("## 2: danger # fake"), text.index("## 9: gone"))
            self.assertLess(text.index("## 9: gone"), text.index("## 1: small"))
            self.assertEqual(pr.queue("a/b", copy, lambda slug: []), "a/b: nenhum pedido aberto.")


if __name__ == "__main__":
    unittest.main()
