import contextlib
import io
import tempfile
import unittest
from pathlib import Path

from devpro import agents, cli, mcp


def problems(text, name="SKILL.md"):
    return [f[2] for f in agents.check(text, Path(name))]


class Invisible(unittest.TestCase):
    def test_hidden_characters(self):
        for char in ("\u200b", "\u202e", "\U000e0041"):
            self.assertTrue(problems(f"leia{char} isto"), hex(ord(char)))

    def test_plain_text_and_emoji(self):
        self.assertFalse(problems("Texto comum, com acentuação \U0001f468\u200d\U0001f4bb"))

    def test_command_and_assistant_tool(self):
        with tempfile.TemporaryDirectory() as folder:
            Path(folder, "SKILL.md").write_text("a\nb\u200bc\n", encoding="utf-8")
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                self.assertEqual(cli.main([folder, "--agents"]), 0)
            self.assertIn("SKILL.md:2", out.getvalue())
            self.assertIn("SKILL.md:2", mcp.call("agents", {"target": folder}))


if __name__ == "__main__":
    unittest.main()
