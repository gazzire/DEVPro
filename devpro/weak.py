"""Python tests that cannot fail: nothing is checked, or what is checked is always true."""
import ast
import re

from devpro.parsed import parse

CHECKS = re.compile(r"(?i)assert|expect|raises|warns|check|verify|validate|fail|should|confere")
EMPTY = ("baixa", "Teste sem conferência: só falha se o código quebrar",
         "Compare o resultado com o que se espera (assert)")
ALWAYS = ("média", "Conferência que é sempre verdadeira", "Compare o resultado do código, não um valor fixo")


def _name(call):
    return getattr(call.func, "attr", getattr(call.func, "id", ""))


def _constant_truth(node):
    return isinstance(node, ast.Constant) and bool(node.value)


def _same(a, b):
    """The same value written twice. A call may answer differently each time, so it does not count."""
    return not any(isinstance(n, ast.Call) for n in ast.walk(a)) and ast.dump(a) == ast.dump(b)


def _always(node):
    if isinstance(node, ast.Assert):
        test = node.test
        return _constant_truth(test) or (isinstance(test, ast.Compare) and isinstance(test.ops[0], ast.Eq)
                                         and _same(test.left, test.comparators[0]))
    if isinstance(node, ast.Call) and node.args:
        name = _name(node)
        if name in ("assertTrue", "assert_"):
            return _constant_truth(node.args[0])
        if name in ("assertEqual", "assertIs") and len(node.args) > 1:
            return _same(node.args[0], node.args[1])
    return False


def _checks(function, helpers):
    for node in ast.walk(function):
        if isinstance(node, ast.Assert):
            return True
        if isinstance(node, ast.Call) and (CHECKS.search(_name(node)) or _name(node) in helpers):
            return True
    return False


def python_rules(text):
    if "def test" not in text or not re.search(r"\b(unittest|pytest|TestCase)\b", text):
        return
    every = parse(text)[1]
    functions = [n for n in every if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))]
    helpers = {f.name for f in functions if not f.name.startswith("test") and _checks(f, ())}
    for function in functions:
        if not function.name.startswith("test"):
            continue
        for node in ast.walk(function):
            if _always(node):
                yield (node.lineno, *ALWAYS)
        if not _checks(function, helpers):
            yield (function.lineno, *EMPTY)
