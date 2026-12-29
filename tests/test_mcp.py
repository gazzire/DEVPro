import contextlib
import io
import tempfile
import unittest
from pathlib import Path

from devpro import mcp


class Assistant(unittest.TestCase):
    def test_review_tool(self):
        with tempfile.TemporaryDirectory() as folder:
            Path(folder, "a.py").write_text("eval(x)\n", encoding="utf-8")
            reply = mcp.handle({"id": 1, "method": "tools/call",
                                "params": {"name": "review", "arguments": {"target": folder}}})
        self.assertFalse(reply["result"]["isError"])
        self.assertIn("a.py:1", reply["result"]["content"][0]["text"])

if __name__ == "__main__":
    unittest.main()
