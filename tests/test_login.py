import unittest

from devpro import review


def lines(code, suffix=".py"):
    return [f[0] for f in review.check(code, suffix) if "login" in f[2]]


class Python(unittest.TestCase):
    def test_route_that_writes_without_login(self):
        self.assertEqual(lines('@app.route("/item", methods=["POST"])\ndef add():\n    save()\n'), [1])
        self.assertEqual(lines('@router.delete("/item/{i}")\nasync def remove(i):\n    drop(i)\n'), [1])

    def test_protected_open_or_read_only(self):
        for code in ('@app.post("/item")\n@login_required\ndef add():\n    save()\n',
                     '@router.put("/item")\ndef add(u=Depends(get_current_user)):\n    save()\n',
                     '@app.post("/login")\ndef enter():\n    check()\n',
                     '@app.get("/item")\ndef show():\n    return 1\n',
                     '@app.before_request\ndef guard():\n    pass\n@app.post("/i")\ndef add():\n    save()\n'):
            self.assertEqual(lines(code), [], code)


class Node(unittest.TestCase):
    HEAD = "const express = require('express')\n"

    def test_route_that_writes_without_login(self):
        self.assertEqual(lines(self.HEAD + "app.post('/item', (req, res) => {\n  save(req.body)\n})\n", ".js"), [2])

    def test_protected(self):
        for code in ("router.delete('/i/:id', requireAuth, remove)\n",
                     "app.put('/i', (req, res) => {\n  if (!req.user) return\n})\n",
                     "app.use(authMiddleware)\napp.post('/i', add)\n",
                     "app.post('/login', enter)\n"):
            self.assertEqual(lines(self.HEAD + code, ".js"), [], code)
