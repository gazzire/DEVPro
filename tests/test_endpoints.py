import tempfile
import unittest
from pathlib import Path

from devpro import endpoints

APP = '''@app.get("/items")
def items():
    return []


@app.post("/items")
@login_required
def add():
    """Adds one."""
    return 1


def helper(a):
    b = a
    c = b
    d = c
    e = d
    return e
'''


class Endpoints(unittest.TestCase):
    def test_list(self):
        with tempfile.TemporaryDirectory() as folder:
            Path(folder, "app.py").write_text(APP, encoding="utf-8")
            Path(folder, "server.js").write_text('app.delete("/x", (req, res) => res.end())\n', encoding="utf-8")
            addresses, bare = endpoints.find(folder)
            self.assertEqual([(a[0], a[1], a[3].startswith("SEM")) for a in addresses],
                             [("GET", "/items", True), ("DELETE", "/x", True), ("POST", "/items", False)])
            self.assertEqual(bare, [("app.py:13", "helper")])
            self.assertIn("Endereços: 3, 2 sem sinal de login.", endpoints.check(folder))


if __name__ == "__main__":
    unittest.main()
