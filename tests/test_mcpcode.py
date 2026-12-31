import unittest
from pathlib import Path

from devpro import mcpcode

SERVER = '''from mcp.server.fastmcp import FastMCP
mcp = FastMCP("x")

@mcp.tool()
def read(path):
    return open(path).read()

@mcp.tool()
def safe_read(path):
    full = (BASE / path).resolve()
    assert full.is_relative_to(BASE)
    return open(full).read()

def call(arguments):
    subprocess.run(arguments["command"], shell=True)
    requests.get(arguments.get("url"))
    options.get(arguments["key"])

HOST = "0.0.0.0"  # devpro: ok
'''


class McpCodeTest(unittest.TestCase):
    def test_python_server(self):
        found = sorted(f[0] for f in mcpcode.rules(SERVER, Path("server.py")))
        self.assertEqual(found, [6, 15, 16, 19])

    def test_javascript_server(self):
        code = 'const s = new McpServer()\nexecSync(`ls ${dir}`)\nawait readFile(args.path)\nawait fetch("https://x.dev")\n'
        self.assertEqual([f[0] for f in mcpcode.rules(code, Path("server.ts"))], [2, 3])

    def test_other_programs_are_left_alone(self):
        self.assertEqual(list(mcpcode.rules('def f(args):\n    open(args["p"])\n', Path("app.py"))), [])


if __name__ == "__main__":
    unittest.main()
