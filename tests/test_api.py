import json
import tempfile
import unittest
from pathlib import Path

from devpro import api


class Contract(unittest.TestCase):
    def test_both_directions(self):
        with tempfile.TemporaryDirectory() as folder:
            Path(folder, "app.py").write_text('@app.get("/item/<int:i>")\ndef a(i):\n    pass\n@router.post("/new")\ndef b():\n    pass\n', encoding="utf-8")
            Path(folder, "s.js").write_text("app.delete('/item/:id', remove)\n", encoding="utf-8")
            spec = Path(folder, "openapi.json")
            spec.write_text(json.dumps({"paths": {"/item/{id}": {"get": {}, "put": {}}, "/api/new": {"post": {}}}}), encoding="utf-8")
            text = api.compare(folder, spec)
        self.assertIn("fora da descrição: 1\n  DELETE /item/{}  (s.js:1)", text)
        self.assertIn("sem código: 1\n  PUT /item/{}", text)
        self.assertRaises(ValueError, api.described, __file__)
