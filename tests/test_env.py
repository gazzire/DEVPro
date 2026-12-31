import tempfile
import unittest
from pathlib import Path

from devpro import env


class EnvTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)

    def write(self, name, text):
        (self.root / name).write_text(text, encoding="utf-8")

    def test_missing_names_only(self):
        self.write("a.py", 'import os\nos.environ["DB_URL"]\nos.getenv("API_KEY")\nos.environ.get("HOME")\nos.getenv("GITHUB_TOKEN")\n')
        self.write("b.js", "process.env.PORT; import.meta.env.VITE_URL; import.meta.env.DEV\n")
        self.write(".env.example", "DB_URL=\n# PORT=3000\n")
        self.write(".env", "OTHER=secret-value\n")
        text = env.check(self.root)
        self.assertIn("lidas no código: 4. Fora do exemplo: 2", text)
        self.assertIn("API_KEY  (a.py:3)", text)
        self.assertIn("VITE_URL", text)
        self.assertNotIn("secret-value", text)

    def test_no_example_file(self):
        self.write("a.py", 'import os\nos.getenv("TOKEN_X")\n')
        self.assertIn("Não há .env.example", env.check(self.root))

    def test_nothing_read(self):
        self.write("a.py", "x = 1\n")
        self.assertIn("não lê nenhuma", env.check(self.root))


if __name__ == "__main__":
    unittest.main()
