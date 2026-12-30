import unittest
from pathlib import Path

from devpro import public


class Project(unittest.TestCase):
    def test_looks_at_a_copy(self):
        def get(slug, folder):
            Path(folder, "a.py").write_text("eval(x)\n", encoding="utf-8")

        text = public.look("https://github.com/owner/name.git", get, lambda slug: True, lambda *a: {"results": []})
        self.assertIn("owner/name/security/advisories/new", text)
        self.assertIn("a.py:1", text)

    def test_only_github_projects(self):
        for bad in ("https://example.com/a/b", "--upload-pack=x", "a/b/c", "-x/y"):
            with self.assertRaises(ValueError):
                public.look(bad, None, None)


if __name__ == "__main__":
    unittest.main()
