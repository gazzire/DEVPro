import unittest

from devpro import logic, review


def lines(text):
    return [f[0] for f in logic.python_rules(text)]


class Endless(unittest.TestCase):
    def test_found(self):
        self.assertEqual(lines("while True:\n    print(1)\n"), [1])
        self.assertEqual(lines("while 1:\n    for x in a:\n        break\n"), [1])
        self.assertEqual(lines("def f():\n    i = 0\n    while i < 10:\n        print('x')\n"), [3])

    def test_not_found(self):
        for text in ("while True:\n    if x:\n        break\n",
                     "def f():\n    while True:\n        return 1\n",
                     "import sys\nwhile True:\n    sys.exit(0)\n",
                     "def f():\n    while True:\n        yield 1\n",
                     "async def f(q):\n    while True:\n        await q.get()\n",
                     "def f():\n    i = 0\n    while i < 10:\n        i += 1\n",
                     "def f(a):\n    while a:\n        a.pop()\n",
                     "def f(a):\n    while a:\n        drain(a)\n",
                     "running = True\nwhile running:\n    step()\n"):
            self.assertEqual(lines(text), [], text)


class Missing(unittest.TestCase):
    def test_return_of_an_inner_function_is_not_counted(self):
        self.assertEqual(lines("def f(x):\n    def g():\n        return x\n    print(g())\n"), [])
        self.assertEqual(lines("class A:\n    def f(self):\n        def g():\n            return 1\n        g()\n"), [])

    def test_found(self):
        found = list(logic.python_rules("def f(x) -> int:\n    if x:\n        return 1\n"))
        self.assertEqual([(f[0], f[1]) for f in found], [(1, "média")])
        self.assertEqual(lines("def f(x):\n    for a in x:\n        return a\n"), [1])
        self.assertEqual(lines("def f(x):\n    try:\n        return x.value\n    except OSError:\n        pass\n"), [1])

    def test_not_found(self):
        for text in ("def do_GET(self):\n    if x:\n        return self.reply(403)\n    self.reply(200)\n",
                     "def f(x):\n    if x:\n        return 1\n    else:\n        return 2\n",
                     "def f(x):\n    if x:\n        return 1\n    raise ValueError(x)\n",
                     "def f(x):\n    if x:\n        return\n    print(x)\n",
                     "def f():\n    while True:\n        return 1\n",
                     "def f(x, p):\n    if x:\n        return 1\n    p.error('no')\n",
                     "def f(x):\n    with x:\n        return 1\n",
                     "def f(x):\n    if x:\n        yield 1\n        return 2\n"):
            self.assertEqual(lines(text), [], text)

    def test_part_of_the_review(self):
        self.assertTrue(review.check("while True:\n    pass\n", ".py"))


if __name__ == "__main__":
    unittest.main()
