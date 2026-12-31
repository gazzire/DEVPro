import unittest

from devpro import review, weak

HEAD = "import unittest\n"


def found(body):
    return [(f[0], f[1]) for f in weak.python_rules(HEAD + body)]


class Weak(unittest.TestCase):
    def test_no_check(self):
        self.assertEqual(found("def test_a():\n    run()\n"), [(2, "baixa")])

    def test_always_true(self):
        self.assertEqual(found("def test_a():\n    assert True\n"), [(3, "média")])
        self.assertEqual(found("def test_a(self):\n    self.assertEqual(x, x)\n"), [(3, "média")])

    def test_real_checks(self):
        for body in ("def test_a():\n    assert run() == 1\n",
                     "def test_a(self):\n    with self.assertRaises(ValueError):\n        run()\n",
                     "def look(x):\n    assert x\ndef test_a():\n    look(run())\n",
                     "def test_a():\n    assert next(i) == next(i)\n",
                     "def test_a():\n    check_call(['x'])\n"):
            self.assertEqual(found(body), [], body)

    def test_not_a_test_module(self):
        self.assertEqual(list(weak.python_rules("def test_connection():\n    connect()\n")), [])

    def test_part_of_the_review(self):
        self.assertTrue(review.check(HEAD + "def test_a():\n    assert True\n", ".py"))


if __name__ == "__main__":
    unittest.main()
