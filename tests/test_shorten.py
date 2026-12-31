import contextlib
import io
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from devpro import cli, shorten


class ShortenTest(unittest.TestCase):
    def test_repeats_become_one_line(self):
        text = "".join(f"Downloading package {n} of 50\n" for n in range(50))
        lines, total = shorten.shorten(text)
        self.assertEqual((total, lines), (50, ["Downloading package 0 of 50  (50x seguidas)"]))

    def test_scattered_warning_and_progress_bar(self):
        text = "".join(f"warning: old option used in file {n}\nstep {chr(97 + n)}\n" for n in range(5)) + "10%\r50%\r100% done\n"
        lines, _ = shorten.shorten(text)
        self.assertEqual(sum("old option" in line for line in lines), 1)
        self.assertIn("(5x no total)", lines[0])
        self.assertEqual(lines[-1], "100% done")

    def test_failures_survive_the_cut(self):
        words = [f"item {a}{b}" for a in "abcdefghij" for b in "abcdefghijklmnopqrstuvwxyzABCD"]
        words[150] = "AssertionError: expected 3"
        words[151] = "AssertionError: expected 4"
        lines, total = shorten.shorten("\n".join(words))
        self.assertEqual(total, 300)
        self.assertLess(len(lines), 100)
        self.assertIn("AssertionError: expected 3", lines)
        self.assertIn("AssertionError: expected 4", lines)
        self.assertTrue(any("omitidas" in line for line in lines))

    def test_hides_passwords(self):
        lines, _ = shorten.shorten("password=abc123xyz\n")
        self.assertNotIn("abc123xyz", lines[0])

    def test_command_reads_a_file_or_another_command(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder, "saida.txt")
            path.write_text("oi\n", encoding="utf-16")
            for target, piped in ((str(path), b""), ("-", b"oi\n")):
                out = io.StringIO()
                with mock.patch.object(shorten.sys, "stdin", mock.Mock(buffer=io.BytesIO(piped))), contextlib.redirect_stdout(out):
                    self.assertEqual(cli.main(["--short", target]), 0)
                self.assertIn("1 linhas viraram 1", out.getvalue())


if __name__ == "__main__":
    unittest.main()
