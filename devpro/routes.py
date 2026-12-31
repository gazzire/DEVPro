"""Addresses (routes) a web project answers, found by reading the code."""
import ast
import re

WRITES = {"post", "put", "patch", "delete"}
VERBS = WRITES | {"get"}
AUTH = re.compile(r"(?i)login_required|auth|jwt|permission|current_user|session\s*[\[.]|token|api_?key|require|protect|verify|signature|\.user\b")
OPEN = re.compile(r"(?i)log-?in|sign-?in|sign-?up|register|log-?out|webhook|callback|contact|health|password|reset")
GUARD = re.compile(r"before_request|APIRouter\([^)]*dependencies|FastAPI\([^)]*dependencies|AuthenticationMiddleware")


def python_routes(tree, text):
    """(line, methods, path, source of the whole function) of Flask and FastAPI routes."""
    for node in ast.walk(tree):
        if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            continue
        for mark in node.decorator_list:
            if not (isinstance(mark, ast.Call) and isinstance(mark.func, ast.Attribute) and mark.args):
                continue
            path = getattr(mark.args[0], "value", None)
            verb = mark.func.attr
            if not isinstance(path, str) or not (path.startswith("/") or path == "") or verb not in VERBS | {"route"}:
                continue
            if verb == "route":
                listed = next((k.value for k in mark.keywords if k.arg == "methods"), None)
                methods = {str(getattr(e, "value", "")).lower() for e in getattr(listed, "elts", [])} or {"get"}
            else:
                methods = {verb}
            first = min([d.lineno for d in node.decorator_list])
            yield mark.lineno, methods, path, "\n".join(text.splitlines()[first - 1:node.end_lineno])
