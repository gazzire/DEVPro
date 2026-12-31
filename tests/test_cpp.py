import tempfile
import unittest
from pathlib import Path

from devpro import review


class CppTest(unittest.TestCase):
    def test_passwords_of_a_board_program(self):
        for line in ('WiFi.begin("casa", "abc12345");', '#define WIFI_PASS "abc12345"',  # devpro: ok
                     'const char* pwd = "abc12345";', 'const char *password = "abc12345";'):  # devpro: ok
            with self.subTest(line=line):
                found = review.check(line, ".ino")
                self.assertEqual(len(found), 1)
                self.assertNotIn("abc12345", str(found))

    def test_quiet_on_variables_buttons_and_blanks(self):
        for line in ("WiFi.begin(ssid, password);", '#define KEY_UP "cima123"',
                     '#define WIFI_PASS "YOUR_PASSWORD"', '// WiFi.begin("a", "abc12345");'):  # devpro: ok
            with self.subTest(line=line):
                self.assertEqual(review.check(line, ".ino"), [])

    def test_board_and_kotlin_files_are_read(self):
        with tempfile.TemporaryDirectory() as folder:
            Path(folder, "a.ino").write_text('char senha[] = "abc12345";\n', encoding="utf-8")  # devpro: ok
            Path(folder, "B.kt").write_text('val token = "abc12345"\n', encoding="utf-8")  # devpro: ok
            findings, read, _ = review.review(folder)
        self.assertEqual((len(findings), read), (2, 2))


if __name__ == "__main__":
    unittest.main()
