"""A database query repeated inside a loop: one trip per item instead of one for all."""
import ast
import re

from devpro.parsed import parse

FOUND = ("média", "Consulta ao banco repetida dentro de laço",
         "Busque todos de uma vez antes do laço (IN, JOIN) e use o resultado dentro dele")
SELECT = re.compile(r"(?i)^\s*(select|with)\b")


def _starts(node):
    """First piece of a text, also of an f-string or of text joined with +."""
    while isinstance(node, ast.BinOp):
        node = node.left
    if isinstance(node, ast.JoinedStr) and node.values:
        node = node.values[0]
    value = getattr(node, "value", None)
    return value if isinstance(value, str) else ""


def _query(call):
    if not isinstance(call.func, ast.Attribute):
        return False
    if call.func.attr == "execute":
        return bool(call.args and SELECT.match(_starts(call.args[0])))
    return call.func.attr in ("get", "filter") and getattr(call.func.value, "attr", "") == "objects"  # Django


def python_rules(text):
    if "execute" not in text and "objects" not in text:
        return
    lines = set()
    for loop in parse(text)[1]:
        if isinstance(loop, (ast.For, ast.AsyncFor, ast.While)):
            inside = loop.body
        elif isinstance(loop, (ast.ListComp, ast.SetComp, ast.GeneratorExp)):
            inside = [loop.elt]
        else:
            continue
        lines |= {n.lineno for part in inside for n in ast.walk(part) if isinstance(n, ast.Call) and _query(n)}
    for line in sorted(lines):
        yield (line, *FOUND)


JS_LOOP = re.compile(r"(?:^|[\s;{}])(?:for|while)\s*(?:await\s*)?\(|\.(?:forEach|map)\s*\(\s*async\b")
JS_QUERY = re.compile(r"""(?i)\.(?:query|execute)\s*\(\s*["'`]\s*select\b|\.(?:findOne|findById|findUnique|findFirst|findByPk)\s*\(""")


def js_rules(text):
    depth, loops = 0, []  # depth of braces where each open loop started
    for number, line in enumerate(text.splitlines(), 1):
        if len(line) > 2000 or line.lstrip().startswith("//"):
            continue
        loop = JS_LOOP.search(line)
        if (loops or loop) and JS_QUERY.search(line):
            yield (number, *FOUND)
        if loop and line.count("{") > line.count("}"):
            loops.append(depth)
        depth += line.count("{") - line.count("}")
        while loops and depth <= loops[-1]:
            loops.pop()
