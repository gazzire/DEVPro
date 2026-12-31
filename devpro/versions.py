"""Compare the version number written in the changelog, the package files and the README. Nothing is run."""
import json
import re
from pathlib import Path

from devpro import review

NUMBER = r"v?(\d+\.\d+(?:\.\d+)?(?:-[0-9A-Za-z.]+)?)"
CHANGELOG = re.compile(r"^#{1,3}\s*\[?" + NUMBER)
README = re.compile(r"(?i)(?:^\W*(?:vers[aã]o|version)\s*:?\s*\**\s*|badge/(?:vers[aã]o|version)-)" + NUMBER)
DUNDER = re.compile(r"""^__version__\s*=\s*["']""" + NUMBER)
TOML = re.compile(r"""^version\s*=\s*["']""" + NUMBER)


def _first(text, pattern):
    for number, line in enumerate(text.splitlines(), 1):
        if found := pattern.search(line):
            return found.group(1), number
    return None


def _toml(text):
    """version of [project] or [tool.poetry]."""
    section = ""
    for number, line in enumerate(text.splitlines(), 1):
        if line.startswith("["):
            section = line.strip()
        elif section in ("[project]", "[tool.poetry]") and (found := TOML.match(line)):
            return found.group(1), number
    return None


def _manifest(text):
    try:
        version = json.loads(text).get("version")
    except (ValueError, AttributeError):
        return None
    if not isinstance(version, str):
        return None
    line = next((n for n, row in enumerate(text.splitlines(), 1) if '"version"' in row), 1)
    return version.removeprefix("v"), line


def found_in(root):
    """[(file, version, line)] of the files at the top of the project and of its packages."""
    plan = []
    for path in sorted(root.iterdir()):
        name = path.name.lower()
        if not path.is_file():
            if path.name not in review.SKIP and name not in ("tests", "test"):
                plan.append((path / "__init__.py", lambda text: _first(text, DUNDER)))
        elif name == "pyproject.toml":
            plan.append((path, _toml))
        elif name == "package.json":
            plan.append((path, _manifest))
        elif name == "__init__.py":
            plan.append((path, lambda text: _first(text, DUNDER)))
        elif name.startswith("changelog") and path.suffix.lower() in (".md", ".txt", ""):
            plan.append((path, lambda text: _first(text, CHANGELOG)))
        elif name.startswith("readme") and path.suffix.lower() in (".md", ".txt", ""):
            plan.append((path, lambda text: _first(text, README)))
    found = []
    for path, read in plan:
        if path.is_symlink() or not path.is_file() or path.stat().st_size > review.LIMIT:
            continue
        hit = read(path.read_text(encoding="utf-8-sig", errors="replace"))
        if hit:
            found.append((path.relative_to(root).as_posix(), *hit))
    return found


def _key(version):
    """1.2 and 1.2.0 are the same release."""
    main, dash, pre = version.partition("-")
    parts = main.split(".")
    return tuple(int(p) for p in parts + ["0"] * (3 - len(parts))), dash + pre


def check(target):
    root = Path(target)
    if not root.is_dir():
        raise ValueError("give the project folder")
    found = found_in(root)
    if len(found) < 2:
        out = ["Versões: menos de dois arquivos dizem a versão, nada a comparar."]
    elif len({_key(v) for _, v, _ in found}) == 1:
        out = [f"Versões: {len(found)} arquivos concordam em {found[0][1]}."]
    else:
        out = ["Versões diferentes:"]
    out += [f"  {version}  {file}:{line}" for file, version, line in found]
    out.append("\nLê CHANGELOG, pyproject.toml, package.json, __version__ e a linha de versão do README.")
    return "\n".join(out)
