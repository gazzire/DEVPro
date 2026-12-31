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

class Attacks(Actions):
    def test_injection(self):
        bad = "${{ github.event.issue.title }}"
        self.check("injeção",
                   [step(f"run: echo {bad}"), workflow(f"    steps:\n      - run: |\n          echo ok\n          echo {bad}\n"),
                    step("run: git checkout ${{ github.head_ref }}")],
                   [workflow(f"    steps:\n      - env:\n          T: {bad}\n        run: echo \"$T\"\n"),
                    step("run: echo ${{ github.event.number }} ${{ matrix.os }}"),
                    workflow(f"    steps:\n      - run: |\n          echo ok\n        name: {bad}\n")])

    def test_pull_request_target(self):
        ref = "    steps:\n      - uses: actions/checkout@v5\n        with:\n          ref: ${{ github.event.pull_request.head.sha }}\n"
        self.check("pull_request_target",
                   [workflow(ref, on="on: pull_request_target")], [workflow(ref, on="on: pull_request")])

    def test_download_and_run(self):
        self.check("sem conferir", [step("run: curl -s https://x.sh | sh"), step("run: irm https://x.ps1 | iex")],
                   [step("run: curl -s https://x/y.json | jq ."), step("run: curl -o a.sh https://x.sh")])

    def test_own_machine(self):
        own = workflow("", on="on: pull_request").replace("ubuntu-latest", "self-hosted")
        self.check("self-hosted", [own], [own.replace("on: pull_request", "on: push")])

class Reliability(Actions):
    def test_time_limit(self):
        missing = workflow("").replace("    timeout-minutes: 10\n", "")
        reused = "on: [push]\npermissions: {}\njobs:\n  call:\n    uses: ./.github/workflows/a.yml\n"
        self.check("limite de tempo", [missing], [workflow(""), reused])

    def test_old_commands(self):
        self.check("aposentado", [step('run: echo "::set-output name=a::1"')],
                   [step('run: echo "a=1" >> "$GITHUB_OUTPUT"')])
        self.check("religados", [workflow("    env:\n      ACTIONS_ALLOW_UNSECURE_COMMANDS: true\n")], [workflow("")])


if __name__ == "__main__":
    unittest.main()
