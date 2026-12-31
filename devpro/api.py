"""Compare the addresses in the code with the API description (OpenAPI in JSON)."""
import ast
import json
import re
from pathlib import Path

from devpro import review, routes

PARAM = re.compile(r"\{[^}]*\}|<[^>]*>|(?<=/):\w+")


def shape(path):
    """/item/{id}, /item/<int:id> and /item/:id are the same address."""
    return PARAM.sub("{}", path).rstrip("/") or "/"


def in_code(root):
    """{(method, address): file:line}."""
    found = {}
    for path in review.files(root):
        suffix = path.suffix.lower()
        if suffix not in (".py", ".js", ".mjs", ".cjs", ".ts") or re.search(r"(^|[\\/])tests?[\\/_]|\.test\.", str(path.relative_to(root))):
            continue
        try:
            if path.stat().st_size > review.LIMIT:
                continue
            text = path.read_text(encoding="utf-8-sig")
            listed = routes.python_routes(ast.parse(text), text) if suffix == ".py" else routes.express_routes(text)
            for line, methods, address, _ in listed:
                for method in methods:
                    found[method, shape(address)] = f"{path.relative_to(root).as_posix()}:{line}"
        except (OSError, UnicodeDecodeError, SyntaxError, ValueError, RecursionError):
            continue
    return found


def described(spec):
    try:
        data = json.loads(Path(spec).read_text(encoding="utf-8-sig"))
        return {(method.lower(), shape(path)) for path, item in data["paths"].items()
                for method in item if method.lower() in routes.VERBS}
    except (KeyError, AttributeError, TypeError, json.JSONDecodeError):
        raise ValueError(f"not an OpenAPI description in JSON: {spec}")


def same(code, spec):
    """The code may leave out a prefix set elsewhere (router, mount, servers)."""
    return code[0] == spec[0] and (code[1] == spec[1] or (code[1] != "/" and spec[1].endswith(code[1])))


def compare(target, spec):
    root = Path(target)
    if not root.is_dir():
        raise ValueError("give the project folder")
    code, wanted = in_code(root), described(spec)
    undocumented = [f"{m.upper()} {p}  ({where})" for (m, p), where in sorted(code.items())
                    if not any(same((m, p), w) for w in wanted)]
    absent = [f"{m.upper()} {p}" for m, p in sorted(wanted) if not any(same(c, (m, p)) for c in code)]
    out = [f"API: {len(code)} endereços no código, {len(wanted)} na descrição"]
    for title, items in (("No código e fora da descrição", undocumented), ("Na descrição e sem código", absent)):
        out.append(f"\n{title}: {len(items)}" + "".join(f"\n  {item}" for item in items))
    out.append("\nSó Flask, FastAPI e Express. Prefixo montado em outro arquivo é comparado pelo final.")
    return "\n".join(out)
