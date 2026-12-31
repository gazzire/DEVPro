"""Check that each declared library exists on PyPI or npm and has a fixed version.

Only library names are sent, never source code, and only when asked for."""
import json
import os
import re
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

from devpro import deps
from devpro.newdeps import SECTIONS
from devpro.review import SKIP

try:
    import tomllib
except ImportError:  # Python 3.10
    tomllib = None

LINE = re.compile(r"\s*([A-Za-z0-9][A-Za-z0-9._\-]*)\s*(?:\[[^\]]*\])?\s*([^#;]*)")
PINNED = re.compile(r"===?\s*([0-9][A-Za-z0-9._+!\-]*)\s*$")
EXACT = re.compile(r"[=v]?\d+\.\d+\.\d+(?:[-+][\w.\-]+)?$")


def _python(spec):
    """(name, exact version or None) of one requirement, or None."""
    spec = re.split(r"\s+(?:#|--)", spec.rstrip("\\ "))[0]
    if spec.lstrip().startswith(("#", "-")) or "://" in spec or " @ " in spec:
        return None
    found = LINE.match(spec)
    if not found:
        return None
    rest = found.group(2).strip()
    if rest.startswith(("/", "\\")):  # a folder, not a name
        return None
    pinned = PINNED.match(rest)
    return found.group(1), pinned.group(1) if pinned else None


def requirements(text):
    for line in text.splitlines():
        found = _python(line)
        if found:
            yield "PyPI", *found, False


def pyproject(text):
    data = tomllib.loads(text)
    project = data.get("project", {})
    specs = list(project.get("dependencies", []))
    for group in project.get("optional-dependencies", {}).values():
        specs += group
    for spec in specs:
        found = _python(spec)
        if found:  # ranges are normal in a package others install
            yield "PyPI", *found, True


def manifest(text):
    data = json.loads(text)
    for section in SECTIONS:
        for name, spec in (data.get(section) or {}).items():
            spec = str(spec)
            if spec.startswith("npm:"):
                name, _, spec = spec[4:].rpartition("@")
            elif ":" in spec or "/" in spec:  # folder, git or address
                continue
            exact = spec.lstrip("=v") if EXACT.match(spec) else None
            yield "npm", name, exact, section == "peerDependencies"


def reader(filename):
    if filename.startswith("requirements") and filename.endswith(".txt"):
        return requirements
    if filename == "pyproject.toml":
        return pyproject if tomllib else None
    return manifest if filename == "package.json" else None


def declared(target):
    """([(ecosystem, name, version or None, range allowed, file)], unreadable)."""
    root = Path(target)
    if not root.exists():
        raise ValueError(f"not found: {target}")
    if root.is_file():
        paths = [root]
    else:
        paths = []
        for folder, names, filenames in os.walk(root):
            names[:] = sorted(n for n in names if n not in SKIP)
            paths += [Path(folder) / f for f in sorted(filenames)]
    found, unreadable = [], []
    for path in paths:
        read = reader(path.name)
        name = path.name if root.is_file() else path.relative_to(root).as_posix()
        if read is None:
            if path.name == "pyproject.toml":
                unreadable.append(name + " (precisa do Python 3.11)")
            continue
        try:
            if path.is_symlink() or path.stat().st_size > deps.LIMIT:
                raise ValueError("not read")
            items = list(read(path.read_text(encoding="utf-8-sig")))
        except (OSError, ValueError, AttributeError, TypeError, RecursionError):
            unreadable.append(name)
            continue
        locked = path.name == "package.json" and (path.parent / "package-lock.json").is_file()
        found += [(e, n, v, loose or locked, name) for e, n, v, loose in items]
    return found, unreadable


def ask(ecosystem, name):
    """Published versions, or None when the name does not exist."""
    if ecosystem == "PyPI":
        url, headers = f"https://pypi.org/pypi/{urllib.parse.quote(name, safe='')}/json", {}
    else:
        url = "https://registry.npmjs.org/" + urllib.parse.quote(name, safe="@")
        headers = {"Accept": "application/vnd.npm.install-v1+json"}
    request = urllib.request.Request(url, headers={"User-Agent": "devpro", **headers})
    try:
        with urllib.request.urlopen(request, timeout=30) as answer:
            data = json.load(answer)
    except urllib.error.HTTPError as error:
        if error.code == 404:
            return None
        raise
    return set(data.get("releases" if ecosystem == "PyPI" else "versions", {}))


def search(found, fetch=ask):
    """(problems, names not checked)."""
    seen, problems, failed = {}, [], []
    for ecosystem, name, version, loose, file in found:
        key = (ecosystem, name.lower())
        if key not in seen:
            try:
                seen[key] = fetch(ecosystem, name)
            except (OSError, ValueError):
                seen[key] = False
                failed.append(name)
        versions = seen[key]
        if versions is False:
            continue
        if versions is None:
            problems.append(("alta", file, name, f"não existe no {ecosystem}: nome errado, inventado ou privado"))
        elif version and version not in versions:
            problems.append(("alta", file, name, f"a versão {version} não existe no {ecosystem}"))
        elif not version and not loose:
            problems.append(("baixa", file, name, "sem versão fixa"))
    return problems, failed


def check(target, fetch=ask):
    found, unreadable = declared(target)
    problems, failed = search(found, fetch)
    problems.sort(key=lambda p: (p[0] != "alta", p[1], p[2]))
    out = [f"Bibliotecas declaradas: {len(found)}. Com problema: {len(problems)}"]
    out += [f"  [{severity}] {name} ({file}): {problem}" for severity, file, name, problem in problems]
    if failed:
        out.append("Não deu para conferir: " + ", ".join(sorted(failed)))
    if unreadable:
        out.append("Não deu para ler: " + ", ".join(unreadable))
    out.append("\nSó os nomes foram enviados para pypi.org e registry.npmjs.org. Existir não quer dizer que é seguro.")
    return "\n".join(out)
