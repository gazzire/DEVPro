import unittest

from devpro import review


def workflow(body, top="permissions:\n  contents: read\n", on="on: [push]"):
    return f"name: t\n{on}\n{top}jobs:\n  build:\n    runs-on: ubuntu-latest\n    timeout-minutes: 10\n{body}"


def problems(code):
    return [f[2] for f in review.check(code, ".yml")]


def step(line):
    return workflow(f"    steps:\n      - {line}\n")


class Actions(unittest.TestCase):
    def check(self, word, bad, good):
        for code in bad:
            self.assertTrue(any(word in p for p in problems(code)), code)
        for code in good:
            self.assertFalse(any(word in p for p in problems(code)), code)


class Permissions(Actions):
    def test_unpinned(self):
        self.check("etiqueta",
                   [step("uses: someone/deploy@v2"), step("uses: someone/deploy@main")],
                   [step("uses: actions/checkout@v5"), step("uses: ./local"),
                    step("uses: someone/deploy@" + "a" * 40 + " # v2"), step("run: echo uses: x/y@v1")])

    def test_permissions(self):
        self.check("write-all", [workflow("", top="permissions: write-all\n")], [workflow("")])
        self.check("Sem bloco", [workflow("", top="")], [workflow("")])
        self.check("senhas", [workflow("    secrets: inherit\n")], [workflow("")])

    def test_other_yaml_is_left_alone(self):
        self.assertEqual(problems("services:\n  web:\n    uses: someone/x@v1\n"), [])


if __name__ == "__main__":
    unittest.main()
