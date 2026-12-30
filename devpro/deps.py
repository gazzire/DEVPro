"""Libraries a project uses, with the exact version, read from its lock files. Nothing is run."""
import json
import os
import re
from pathlib import Path

from devpro.review import SKIP

LIMIT = 10_000_000


def requirements(text):
    for line in text.splitlines():
        found = re.match(r"\s*([A-Za-z0-9][A-Za-z0-9._\-]*)(?:\[[^\]]*\])?\s*===?\s*([0-9][A-Za-z0-9._+!\-]*)\s*(?:[#;\\]|--|$)", line)
        if found:
            yield "PyPI", found.group(1), found.group(2)


def toml_lock(text):
    """poetry.lock and uv.lock."""
    for block in text.split("[[package]]")[1:]:
        name = re.search(r'(?m)^name\s*=\s*"([^"]+)"', block)
        version = re.search(r'(?m)^version\s*=\s*"([^"]+)"', block)
        if name and version:
            yield "PyPI", name.group(1), version.group(1)


def package_lock(text):
    data = json.loads(text)
    for path, item in data.get("packages", {}).items():
        if "node_modules/" in path and item.get("version") and not item.get("link"):
            yield "npm", item.get("name") or path.rsplit("node_modules/", 1)[1], item["version"]
    if "packages" not in data:  # old format, one inside the other
        pending = [data.get("dependencies", {})]
        while pending:
            for name, item in pending.pop().items():
                if item.get("version"):
                    yield "npm", name, item["version"]
                pending.append(item.get("dependencies", {}))


def composer_lock(text):
    data = json.loads(text)
    for item in data.get("packages", []) + data.get("packages-dev", []):
        version = str(item.get("version", "")).removeprefix("v")
        if item.get("name") and version[:1].isdigit():
            yield "Packagist", item["name"], version


LOCKS = {"poetry.lock": toml_lock, "uv.lock": toml_lock, "package-lock.json": package_lock, "composer.lock": composer_lock}


def reader(filename):
    if filename.startswith("requirements") and filename.endswith(".txt"):
        return requirements
    return LOCKS.get(filename)


def packages(target):
    """(found, unreadable). found is a sorted list of (ecosystem, name, version, file)."""
    root = Path(target)
    if not root.exists():
        raise ValueError(f"not found: {target}")
    if root.is_file():
        paths = [root]
    else:
        paths = []
        for folder, names, filenames in os.walk(root):
            names[:] = sorted(n for n in names if n not in SKIP)
            paths += [Path(folder) / f for f in sorted(filenames) if reader(f)]
    found, unreadable = set(), []
    for path in paths:
        name = path.name if root.is_file() else path.relative_to(root).as_posix()
        read = reader(path.name)
        if read is None:
            continue
        try:
            if path.is_symlink() or path.stat().st_size > LIMIT:
                raise ValueError("not read")
            found.update((*item, name) for item in read(path.read_text(encoding="utf-8-sig")))
        except (OSError, ValueError, AttributeError, TypeError, RecursionError):
            unreadable.append(name)
    return sorted(found), unreadable


def to_text(found, unreadable):
    out = [f"Bibliotecas com versão exata: {len(found)}"]
    out += [f"  {name} {version} ({ecosystem}, {file})" for ecosystem, name, version, file in found]
    if unreadable:
        out.append("Não deu para ler: " + ", ".join(unreadable))
    out.append("\nLê requirements*.txt, poetry.lock, uv.lock, package-lock.json e composer.lock.")
    return "\n".join(out)
