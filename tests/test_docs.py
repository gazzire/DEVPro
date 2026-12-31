import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from devpro import docs


def problems(files):
    with tempfile.TemporaryDirectory() as folder:
        for name, text in files.items():
            path = Path(folder) / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text, encoding="utf-8")
        return [f[3] for f in docs.check(folder)[0]]


class Sections(unittest.TestCase):
    def test_repeated_and_empty(self):
        found = problems({"A.md": "# T\n## One\n### Added\nx\n## Two\n### Added\ny\n## Two\nz\n## Empty\n## Code\n```\n# x\n```\n## End\n"})
        self.assertEqual(found, ["Título repetido: Two (já na linha 5)", "Seção vazia: Empty", "Seção vazia: End"])


class Files(unittest.TestCase):
    def test_broken_link(self):
        found = problems({"README.md": "[a](docs/old.md) [b](docs/new.md#x) [c](https://x.dev) [d](#top)\n"
                                       "[e](../../issues)\n```\n[f](gone.md)\n```\n`[g](gone.md)`\n",
                          "docs/new.md": "# x\n[back](../README.md) [root](/README.md)\n"})
        self.assertEqual(found, ["Link quebrado: docs/old.md"])

    def test_missing_file(self):
        found = problems({"README.md": "`src/old.py` `src/new.py` `new.py` `old-folder/` `and/or` `dist/app.js` `C:/x/y.py` `<pasta>/a.py`\n",
                          "src/new.py": ""})
        self.assertEqual(found, ["Arquivo ou pasta citado que não existe: src/old.py",
                                 "Arquivo ou pasta citado que não existe: old-folder/"])

    def test_commands(self):
        found = problems({"README.md": "```\npython -m app\npython -m old\npython -m pip install x\npython run.py\npython gone.py\n"
                                       "node tool.mjs\nnode gone.mjs\nnpm run test\nnpm run deploy\npython C:\\\\x\\\\y.py\n```\n",
                          "app/__main__.py": "", "run.py": "", "tool.mjs": "", "package.json": '{"scripts": {"test": "x"}}'})
        self.assertEqual([f.split(": ", 1)[1] for f in found], ["-m old", "gone.py", "gone.mjs", "npm run deploy"])

    def test_unreadable_library_file(self):
        # a folder with the name of a library file cannot be read as a file
        found = problems({"README.md": "`python -m app`\n", "app/__main__.py": "", "requirements.txt/x": ""})
        self.assertEqual(found, [])

    def test_broken_package_json(self):
        page, good = "`npm run test` `npm run gone`\n", '{"scripts": {"test": "x"}}'
        found = problems({"README.md": page, "package.json": good, "samples/package.json": "{"})
        self.assertEqual([f.split(": ", 1)[1] for f in found], ["npm run gone"])
        self.assertEqual(problems({"README.md": page, "package.json": "{", "web/package.json": good}), [])
        self.assertEqual(problems({"README.md": page, "web/package.json": "{"}), [])

    def test_blocks_inside_blocks(self):
        page = ("````md\n```\n[a](in-block.md)\n```\n````\n~~~\n```\n[b](in-block.md)\n~~~\n"
                "```one line``` of text\n[c](gone.md)\n")
        self.assertEqual(problems({"README.md": page}), ["Link quebrado: gone.md"])

    def test_program_too_big_to_read(self):
        big = 'p.add_argument("--big")\n' + "#" * docs.review.LIMIT
        found = problems({"README.md": "`python run.py --slow`\n", "run.py": "", "big.py": big})
        self.assertEqual(found, [])

    def test_library_with_another_name(self):
        found = problems({"README.md": "```\npython -m bs4.diagnose\npython -m PIL\npython -m pip_audit\npython -m yaml\n```\n",
                          "requirements.txt": "beautifulsoup4\nPillow\npip-audit\n"})
        self.assertEqual([f.split(": ", 1)[1] for f in found], ["-m yaml"])

    def test_folder_that_does_not_open(self):
        real = os.scandir

        def locked(path):
            if Path(path).name == "secret":
                raise PermissionError(13, "no access", str(path))
            return real(path)

        with tempfile.TemporaryDirectory() as folder:
            (Path(folder) / "secret").mkdir()
            with mock.patch("os.scandir", locked):
                left = docs.check(folder)[2]
        self.assertEqual(left, ["secret (pasta que não abriu)"])

    def test_options(self):
        code = 'p.add_argument("--fast")\np.add_argument("--quiet")\np.add_argument("--x", help=argparse.SUPPRESS)\n'
        found = problems({"README.md": "`python run.py --fast --slow`\n```\npython run.py && git log --oneline\npython -m pip install --upgrade x\n```\n",
                          "run.py": code})
        self.assertEqual([f.split(": ", 1)[1] for f in found], ["--slow", "--quiet"])

    def test_missing_section(self):
        found = problems({"README.md": "# Use it\n## Use it\n[a](#use-it) [b](#use-it-1) [c](#gone) [d](b.md#configura\u00e7\u00e3o-r\u00e1pida) [e](b.md#old)\n",
                          "b.md": "## `Configura\u00e7\u00e3o` r\u00e1pida\nx\n"})
        self.assertEqual(found, ["Link para se\u00e7\u00e3o que n\u00e3o existe: #gone",
                                 "Link para se\u00e7\u00e3o que n\u00e3o existe: b.md#old"])
