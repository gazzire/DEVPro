"""Libraries that a change brought in or moved to another version. Nothing is installed or run."""
import json
from pathlib import Path

from devpro import deps
from devpro.review import _git, changed

SECTIONS = ("dependencies", "devDependencies", "optionalDependencies", "peerDependencies")


def manifest(text):
    """package.json: names with the version range that was asked for."""
    data = json.loads(text)
    for section in SECTIONS:
        for name, version in (data.get(section) or {}).items():
            yield "npm", name, str(version)


def _read(name, text):
    filename = name.rsplit("/", 1)[-1]
    reader = manifest if filename == "package.json" else deps.reader(filename)
    try:
        return set(reader(text)) if reader and text else set()
    except (ValueError, AttributeError, TypeError, RecursionError):
        return set()


def compare(root, base="HEAD"):
    """Sorted (ecosystem, name, version before or None, version now, file)."""
    root = Path(root)
    if not root.is_dir():
        raise ValueError("give the project folder")
    found = []
    for name in sorted(changed(root, base)):
        filename = name.rsplit("/", 1)[-1]
        path = root / name
        if (filename != "package.json" and not deps.reader(filename)) or "node_modules/" in name:
            continue
        if path.is_symlink() or not path.is_file() or path.stat().st_size > deps.LIMIT:
            continue
        try:
            old = _git(root, "show", f"{base}:./{name}")
        except ValueError:  # the file did not exist yet
            old = ""
        before = {(e, n): v for e, n, v in _read(name, old)}
        for ecosystem, library, version in _read(name, path.read_text(encoding="utf-8-sig", errors="replace")):
            if before.get((ecosystem, library)) != version:
                found.append((ecosystem, library, before.get((ecosystem, library)), version, name))
    return sorted(found, key=lambda f: (f[1], f[4]))


def to_text(found):
    if not found:
        return "Nenhuma biblioteca nova ou com versão trocada."
    out = [f"Bibliotecas novas ou com versão trocada: {len(found)}"]
    for ecosystem, name, before, version, file in found:
        how = f"nova, {version}" if before is None else f"{before} -> {version}"
        out.append(f"  {name}: {how} ({ecosystem}, {file})")
    out.append("\nConfira se o nome é o certo (nome parecido é um golpe comum) e rode --advisories.")
    return "\n".join(out)
