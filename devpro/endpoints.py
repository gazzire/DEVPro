"""Every address of a web project and whether it asks for login, plus public functions with no explanation."""
import ast
from pathlib import Path

from devpro import review, routes
from devpro.parsed import parse

JS = {".js", ".mjs", ".cjs", ".ts"}
TESTS = ("tests", "testes", "test")
SHOWN = 30


def _login(path, body, guarded):
    rest = body.replace(repr(path), "").replace(f'"{path}"', "").replace(path or "\0", "")
    if guarded:
        return "login no arquivo todo"
    return "com sinal de login" if routes.AUTH.search(rest) else "SEM sinal de login"


def _bare(tree):
    """(line, name) of public functions and methods without a docstring."""
    for node in tree.body:
        inside = node.body if isinstance(node, ast.ClassDef) else [node]
        for item in inside:
            if isinstance(item, (ast.FunctionDef, ast.AsyncFunctionDef)) and not item.name.startswith(("_", "test", "do_")) \
                    and not ast.get_docstring(item) and item.end_lineno - item.lineno >= 5:  # short ones explain themselves
                yield item.lineno, item.name


def find(target):
    """([(methods, path, place, login)], [(place, function)])."""
    root = Path(target)
    if not root.exists():
        raise ValueError(f"not found: {target}")
    addresses, bare = [], []
    for path in review.files(root):
        suffix = path.suffix.lower()
        name = path.name if root.is_file() else path.relative_to(root).as_posix()
        if suffix not in JS | {".py"} or set(name.split("/")[:-1]) & set(TESTS):
            continue
        try:
            if path.stat().st_size > review.LIMIT:
                continue
            text = path.read_text(encoding="utf-8-sig")
            if suffix == ".py":
                tree = parse(text)[0]
                if not tree:
                    continue
                guarded = bool(routes.GUARD.search(text))
                found = list(routes.python_routes(tree, text))
                if not path.name.startswith("test"):
                    bare += [(f"{name}:{line}", function) for line, function in _bare(tree)]
            else:
                guarded = bool(routes.GLOBAL_JS.search(text))
                found = list(routes.express_routes(text))
        except (OSError, UnicodeDecodeError, ValueError, RecursionError):
            continue
        addresses += [(",".join(sorted(m.upper() for m in methods)), url, f"{name}:{line}", _login(url, body, guarded))
                      for line, methods, url, body in found]
    return sorted(addresses, key=lambda a: (not a[3].startswith("SEM"), a[1], a[0])), bare


def check(target):
    addresses, bare = find(target)
    open_ones = sum(a[3].startswith("SEM") for a in addresses)
    out = [f"Endereços: {len(addresses)}, {open_ones} sem sinal de login."]
    out += [f"  {methods:<7} {url or '/'}  {login}  ({place})" for methods, url, place, login in addresses]
    out.append(f"\nFunções públicas sem explicação: {len(bare)}.")
    out += [f"  {function}  ({place})" for place, function in bare[:SHOWN]]
    if len(bare) > SHOWN:
        out.append(f"  e mais {len(bare) - SHOWN}.")
    out.append("\nLê Flask, FastAPI e Express. Login conferido em outro arquivo pode não aparecer: confira antes de afirmar.")
    return "\n".join(out)
