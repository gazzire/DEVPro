import unittest

from devpro import stubs


def lines(text, suffix=".py"):
    return [f[0] for f in stubs.check(text, suffix)]


class StubsTest(unittest.TestCase):
    def test_empty_and_missing_functions(self):
        text = 'def a():\n    pass\n\ndef b():\n    """Doc."""\n    ...\n\ndef c():\n    raise NotImplementedError\n'
        self.assertEqual(lines(text), [1, 4, 8])

    def test_design_choices_are_quiet(self):
        text = ("class Base:\n    def run(self):\n        raise NotImplementedError\n\n"
                "class Quiet(Base):\n    def log_message(self, *a):\n        pass\n\n"
                "class P(Protocol):\n    def go(self): ...\n\n"
                "class K:\n    def __init__(self):\n        pass\n\n"
                "try:\n    x()\nexcept OSError:\n    pass\n")
        self.assertEqual(lines(text), [])

    def test_other_languages_and_cut_code(self):
        text = ("throw new Error('Not implemented');\n// ... rest of the code\n"
                "/* implementar depois */\nthrow new NotImplementedException();\n"
                "throw new Error('file not found');\n// rest of the day\n")
        self.assertEqual(lines(text, ".js"), [1, 2, 3, 4])
        self.assertEqual(lines("# ... existing code ...\n", ".py"), [1])
        self.assertEqual(lines("# ... rest of code  # devpro: ok\n"), [])


if __name__ == "__main__":
    unittest.main()
