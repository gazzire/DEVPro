"""Code left half done: empty functions and "not implemented". Nothing is run."""
import ast
import re

EMPTY = ("média", "Função vazia: o código não foi escrito", "Escreva o corpo ou apague a função")
MISSING = ("alta", "Trecho ainda não implementado", "Implemente antes de entregar")
CUT = ("alta", "Código cortado: ficou um comentário no lugar do resto", "Traga o trecho que falta")
LINES = [
    (MISSING, re.compile(r"""\bthrow\s+new\s+(?:\w*Error|\w*Exception)\s*\(\s*["'`](?:[\w ]{0,20}\b)?(?i:not\s+(?:yet\s+)?implemented|não implementado)"""
                         r"""|\bthrow\s+new\s+(?:NotImplementedException|NotImplementedError)\b|\bTODO\(\s*["']""")),
    (CUT, re.compile(r"(?i)(?:^\s*|\s)(?:#|//|/\*|<!--)\s*(?:\.\.\.|…)\s*(?:the\s+)?"
                     r"(?:rest of|remaining|existing|resto|restante|demais|c[oó]digo existente|previous code)\b")),
    (CUT, re.compile(r"(?i)(?:^\s*|\s)(?:#|//|/\*|<!--)\s*(?:implement(?:ar)?\s+(?:later|here|depois|aqui)"
                     r"|your code here|seu c[oó]digo aqui|add (?:your )?(?:logic|implementation) here)\b")),
]


def _called(node):
    node = node.func if isinstance(node, ast.Call) else node
    return getattr(node, "id", getattr(node, "attr", ""))


def _python(text):
    try:
        tree = ast.parse(text)
    except (SyntaxError, ValueError, RecursionError):
        return
    classes = [n for n in ast.walk(tree) if isinstance(n, ast.ClassDef)]
    extended = {_called(base) for c in classes for base in c.bases}
    owner = {id(item): c for c in classes for item in c.body}
    for node in ast.walk(tree):
        if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) or node.name.startswith("__"):
            continue
        if any(_called(d) in ("abstractmethod", "overload") for d in node.decorator_list):
            continue
        body = node.body
        if isinstance(body[0], ast.Expr) and isinstance(getattr(body[0], "value", None), ast.Constant) \
                and isinstance(body[0].value.value, str):
            body = body[1:]
        if len(body) != 1:
            continue
        only, parent = body[0], owner.get(id(node))
        if isinstance(only, ast.Raise) and only.exc is not None and _called(only.exc) == "NotImplementedError":
            # a base class that others fill in is a design, not a leftover
            if parent is None or (parent.name not in extended and not parent.bases):
                yield node.lineno, MISSING
        elif isinstance(only, ast.Pass) or (isinstance(only, ast.Expr) and getattr(only.value, "value", 0) is Ellipsis):
            # an empty method of a subclass or protocol usually silences the parent on purpose
            if parent is None or (not parent.bases and parent.name not in extended):
                yield node.lineno, EMPTY


def check(text, suffix):
    """(line, severity, problem, fix) of code that was not finished."""
    if suffix in (".md", ".txt"):
        return []
    found = {}
    if suffix == ".py":
        for number, rule in _python(text):
            found[number] = rule
    for number, line in enumerate(text.splitlines(), 1):
        for rule, pattern in LINES:
            if number not in found and pattern.search(line):
                found[number] = rule
    lines = text.splitlines()
    return [(n, *rule) for n, rule in sorted(found.items()) if "devpro: ok" not in lines[n - 1]]
