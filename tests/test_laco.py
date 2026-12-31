import unittest

from devpro import review


def lines(code, suffix=".py"):
    return [f[0] for f in review.check(code, suffix) if "laço" in f[2]]


class Loops(unittest.TestCase):
    def test_query_inside_a_loop(self):
        self.assertEqual(lines('for i in ids:\n    for j in i:\n        c.execute("select * from t where id=?", (j,))\n'), [3])
        self.assertEqual(lines("x = [User.objects.get(pk=i) for i in ids]\n"), [1])
        self.assertEqual(lines("for (const id of ids) {\n  await db.users.findById(id)\n}\n", ".js"), [2])

    def test_query_outside_or_writing(self):
        self.assertFalse(lines('r = c.execute("select 1")\nfor i in r:\n    c.execute("insert into t values (?)", (i,))\n'))
        self.assertFalse(lines("for (const i of ids) {\n  total += i\n}\nawait db.users.findById(1)\n", ".js"))
