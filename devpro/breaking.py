"""Public functions removed or changed since a git version, which breaks who uses them. Nothing is run."""
import ast
import re

from devpro import review

TESTS = re.compile(r"(^|/)(tests?|__tests__|fixtures|examples?)/|(^|/)test_|[._](test|spec)\.")
JS = {".js", ".mjs", ".cjs", ".ts", ".jsx", ".tsx"}
EXPORT = re.compile(r"^export\s+(?:default\s+)?(?:async\s+)?(?:function\s*\*?\s*|class\s+|const\s+|let\s+)([A-Za-z_$][\w$]*)\s*(?:=\s*(?:async\s*)?)?(\([^()]*\))?", re.M)
NAMED = re.compile(r"^export\s*(?:type\s*)?\{([^}]*)\}|^(?:module\.)?exports\.([A-Za-z_$][\w$]*)", re.M)


def _signature(node, method):
    args = node.args
    plain = [a.arg for a in args.posonlyargs + args.args]
    required = len(plain) - len(args.defaults)
    if method and plain and plain[0] in ("self", "cls"):
        plain, required = plain[1:], max(required - 1, 0)
    named = {a.arg: d is None for a, d in zip(args.kwonlyargs, args.kw_defaults)}
    return plain, required, named, bool(args.vararg), bool(args.kwarg)


def python_names(text):
    """{public name: signature or None}, plus the names the file only brings in."""
    tree = ast.parse(text)
    found = {}
    for node in tree.body:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            found[node.name] = _signature(node, False)
        elif isinstance(node, ast.ClassDef):
            found[node.name] = None
            for item in node.body:
                if isinstance(item, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    static = any(getattr(d, "id", "") == "staticmethod" for d in item.decorator_list)
                    found[f"{node.name}.{item.name}"] = _signature(item, not static)
        elif isinstance(node, (ast.Import, ast.ImportFrom)):
            found.update({(a.asname or a.name.split(".")[0]): None for a in node.names})
        elif isinstance(node, (ast.Assign, ast.AnnAssign)):
            targets = node.targets if isinstance(node, ast.Assign) else [node.target]
            found.update({t.id: None for t in targets if isinstance(t, ast.Name)})
    return found


def _public(name):
    return not any(part.startswith("_") for part in name.split("."))


def _imports(text):
    tree = ast.parse(text)
    return {(a.asname or a.name.split(".")[0]) for n in tree.body
            if isinstance(n, (ast.Import, ast.ImportFrom)) for a in n.names}


def _why(old, new):
    """What a caller written for `old` would trip on, or None."""
    plain, required, named, star, stars = old
    now, needed, now_named, now_star, now_stars = new
    if not now_star and now[:len(plain)] != plain[:len(now)]:
        return "mudou o nome ou a ordem dos parâmetros"
    gone = [p for p in plain[len(now):] if not (p in now_named or now_star)]
    gone += [p for p in named if p not in now_named and p not in now and not now_stars]
    if gone:
        return f"deixou de aceitar {', '.join(gone)}"
    added = now[len(plain):needed] if needed > len(plain) else []
    added += [p for p, must in now_named.items() if must and not named.get(p, False)]
    added += [p for p in plain[required:needed] if p not in added]
    if added:
        return f"passou a exigir {', '.join(added)}"
    return None


def python_changes(before, after):
    old, new, brought = python_names(before), python_names(after), _imports(before)
    for name, signature in old.items():
        if not _public(name) or name in brought:
            continue
        if name not in new:
            if "." not in name or name.split(".")[0] in new:
                yield f"{name} foi removido"
        elif signature and new[name]:
            why = _why(signature, new[name])
            if why:
                yield f"{name} {why}"


def js_names(text):
    found = {}
    for name, params in EXPORT.findall(text):
        found[name] = [p.strip() for p in params[1:-1].split(",") if p.strip()] if params else None
    for group, single in NAMED.findall(text):
        for item in (group.split(",") if group else [single]):
            if item.strip():
                found[item.split(" as ")[-1].strip()] = None
    return found


def js_changes(before, after):
    old, new = js_names(before), js_names(after)
    for name, params in old.items():
        if name not in new:
            yield f"{name} deixou de ser exportado"
        elif params is not None and new[name] is not None and not any("{" in p for p in params + new[name]):
            required = [p for p in new[name][len(params):] if not re.search(r"[=?]|^\.\.\.", p)]
            if len(new[name]) < len(params):
                yield f"{name} passou a receber menos parâmetros"
            elif required:
                yield f"{name} passou a exigir {', '.join(required)}"


def compare(root, base="HEAD"):
    """[(file, what changed)] of everything others may be using."""
    if base.startswith("-"):
        raise ValueError(f"not a git version: {base}")
    listed = review._git(root, "diff", "--no-ext-diff", "--no-textconv", "--relative", "--no-renames",
                         "--name-status", "-z", base, "--").split("\0")
    found = []
    for status, name in zip(listed[::2], listed[1::2]):
        suffix = "." + name.rsplit(".", 1)[-1].lower()
        if status not in ("M", "D") or TESTS.search(name) or not (suffix == ".py" or suffix in JS):
            continue
        before = review._git(root, "show", f"{base}:./{name}")
        try:
            after = "" if status == "D" else (root / name).read_text(encoding="utf-8-sig")
            changes = python_changes(before, after) if suffix == ".py" else js_changes(before, after)
            found += [(name, what) for what in changes]
        except (OSError, SyntaxError, ValueError, RecursionError):
            continue
    return found
