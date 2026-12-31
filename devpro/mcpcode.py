"""Code of an MCP server: a tool argument that goes straight to the computer or the network. Nothing is run."""
import ast
import re

SERVER = re.compile(r"""FastMCP|McpServer|["']tools/call["']|\bfrom mcp\b|\bimport mcp\b|@modelcontextprotocol""")
CHECKED = re.compile(r"(?i)is_relative_to|relative_to\(|commonpath|allow|permitid|valid|safe|sanit|check|startswith\(")
ARGUMENTS = {"args", "arguments", "params", "arg"}
OPENS = {"open": "arquivo", "Path": "arquivo", "rmtree": "arquivo", "remove": "arquivo", "unlink": "arquivo",
         "urlopen": "endereço", "get": "endereço", "post": "endereço",
         "system": "comando", "popen": "comando", "Popen": "comando", "run": "comando", "check_output": "comando"}
OWNERS = {"get": {"requests", "httpx"}, "post": {"requests", "httpx"}, "run": {"subprocess"}, "Popen": {"subprocess"},
          "check_output": {"subprocess"}, "system": {"os"}, "popen": {"os"}, "remove": {"os"}, "unlink": {"os"}}
TEXT = {
    "arquivo": ("média", "Ferramenta abre o caminho que o assistente mandar", "Só aceite caminhos dentro da pasta combinada: path.resolve().is_relative_to(base)"),
    "endereço": ("média", "Ferramenta acessa o endereço que o assistente mandar", "Só aceite endereços de uma lista, e nunca os da rede de casa"),
    "comando": ("alta", "Ferramenta monta um comando com o que o assistente mandar", "Use uma lista fixa de comandos e passe o valor como um item separado, depois de conferir"),
}
JAVASCRIPT = [
    (re.compile(r"""\b(?:exec|execSync)\s*\(\s*(?:`[^`]*\$\{|(?:args|params|request)\b)"""), "comando"),
    (re.compile(r"""\b(?:readFile|readFileSync|writeFile|writeFileSync|unlink|rm)\s*\(\s*(?:args|params|request)\b"""), "arquivo"),
    (re.compile(r"""\bfetch\s*\(\s*(?:args|params|request)\b"""), "endereço"),
]
OPEN_DOOR = ("média", "Servidor MCP aceita ligação de qualquer computador da rede (0.0.0.0)", "Escute em 127.0.0.1, ou exija senha")


def _kind(call):
    func = call.func
    name = func.attr if isinstance(func, ast.Attribute) else getattr(func, "id", "")
    owner = getattr(getattr(func, "value", None), "id", "")
    if name not in OPENS or (name in OWNERS and owner not in OWNERS[name]):
        return None
    return OPENS[name]


def _from_outside(node, names):
    """True when the value comes from the caller: a parameter of the tool or args["x"]."""
    for piece in ast.walk(node):
        if isinstance(piece, ast.Name) and piece.id in names:
            return True
        if isinstance(piece, ast.Subscript) and getattr(piece.value, "id", "") in ARGUMENTS:
            return True
        if isinstance(piece, ast.Call) and isinstance(piece.func, ast.Attribute) and piece.func.attr == "get" \
                and getattr(piece.func.value, "id", "") in ARGUMENTS:
            return True
    return False


def _python(text):
    try:
        tree = ast.parse(text)
    except (SyntaxError, ValueError):
        return
    seen = set()
    for function in ast.walk(tree):
        if not isinstance(function, (ast.FunctionDef, ast.AsyncFunctionDef)):
            continue
        if CHECKED.search(ast.get_source_segment(text, function) or ""):
            continue
        tool = any("tool" in ast.dump(d) for d in function.decorator_list)
        names = {a.arg for a in function.args.args + function.args.kwonlyargs} - {"self"} if tool else set()
        for call in ast.walk(function):
            if not isinstance(call, ast.Call) or call.lineno in seen or not call.args:
                continue
            kind = _kind(call)
            if kind and _from_outside(call.args[0], names):
                seen.add(call.lineno)
                yield (call.lineno, *TEXT[kind])


def rules(text, path):
    suffix = path.suffix.lower()
    if suffix not in (".py", ".js", ".mjs", ".cjs", ".ts") or not SERVER.search(text):
        return
    if suffix == ".py":
        yield from _python(text)
    for number, line in enumerate(text.split("\n"), 1):
        if suffix != ".py":
            for pattern, kind in JAVASCRIPT:
                if pattern.search(line):
                    yield (number, *TEXT[kind])
        if re.search(r"""["']0\.0\.0\.0["']""", line):
            yield (number, *OPEN_DOOR)
