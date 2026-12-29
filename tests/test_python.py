import contextlib
import io
import tempfile
import unittest
from pathlib import Path

from devpro import cli, review


class Python(unittest.TestCase):
    def problems(self, code):
        return " | ".join(f[2] for f in review.check(code, ".py"))

    def test_sql_built_from_text(self):
        self.assertIn("SQL", self.problems('c.execute(f"select * from t where id={x}")'))
        self.assertIn("SQL", self.problems('c.execute("select " + x)'))
        self.assertFalse(self.problems('c.execute("select * from t where id=?", (x,))'))

    def test_dangerous_calls(self):
        for code in ("eval(x)", "subprocess.run(x, shell=True)", "os.system(x)", "pickle.loads(x)",
                     "yaml.load(x)", "requests.get(u, verify=False)", "def f(a=[]): pass",
                     "try:\n    f()\nexcept:\n    pass"):
            self.assertTrue(self.problems(code), code)

    def test_accepted_line_and_broken_file(self):
        self.assertFalse(self.problems("eval(x)  # devpro: ok"))
        self.assertIn("não conseguiu ler", self.problems("def ("))

if __name__ == "__main__":
    unittest.main()
