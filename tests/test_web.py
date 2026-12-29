import contextlib
import io
import tempfile
import unittest
from pathlib import Path

from devpro import cli, review


class Web(unittest.TestCase):
    def problems(self, code):
        return [f[2] for f in review.check(code, ".js")]

    def test_dangerous_lines(self):
        for code in ("el.innerHTML = name;", 'el.innerHTML = "<b>" + name;', "document.write(x)", "eval(x)",
                     "db.query(`select * from t where id=${id}`)", 'q = "delete from t where id=" + id',
                     "{ rejectUnauthorized: false }", "debugger;", "<div dangerouslySetInnerHTML={x}/>"):
            self.assertTrue(self.problems(code), code)

    def test_safe_lines(self):
        for code in ('el.innerHTML = "";', "el.innerHTML = '<br>';", "if (el.innerHTML == x) {}",
                     "model.eval()", "// eval(x)", 'db.query("select * from t where id=?", [id])'):
            self.assertFalse(self.problems(code), code)

if __name__ == "__main__":
    unittest.main()
