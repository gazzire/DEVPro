"""Licenses of the libraries a project uses, read from what is on disk. Nothing is run or downloaded."""
import json
import re
import sys
from pathlib import Path

from devpro import deps

LIMIT = 10_000_000
VENVS = (".venv", "venv", "env")
STRONG = "obriga a abrir o código"
WEAK = "obriga a abrir o que mudar na própria biblioteca"
FREE = "permite usar, mantendo o aviso"
UNKNOWN = "não identificada: confira"
FAMILIES = (
    (STRONG, r"(?<!L)(?<!Lesser )\bA?GPL|affero|(?<!Lesser )general public license|\bSSPL"),
    (WEAK, r"\bLGPL|lesser general public|\bMPL|mozilla|\bEPL|eclipse|\bCDDL"),
    (FREE, r"\bMIT\b|\bBSD|apache|\bISC\b|zlib|unlicense|\b0BSD\b|\bCC0|python software foundation|\bPSF|boost|\bBSL-1|BlueOak"),
)
ORDER = (STRONG, WEAK, UNKNOWN, FREE)


def classify(license_text):
    """The family of a license expression: with OR one may choose the lightest, with AND the heaviest counts."""
    text = (license_text or "").strip()
    if not text:
        return UNKNOWN
    def family(part):
        return next((name for name, pattern in FAMILIES if re.search(pattern, part, re.IGNORECASE)), UNKNOWN)
    choices = []
    for choice in re.split(r"\s+OR\s+", text):
        choices.append(min((family(p) for p in re.split(r"\s+AND\s+", choice)), key=ORDER.index))
    return max(choices, key=ORDER.index)


def _json(path):
    try:
        if path.stat().st_size <= LIMIT:
            return json.loads(path.read_text(encoding="utf-8-sig"))
    except (OSError, ValueError, RecursionError):
        pass
    return {}


def _name(value):
    """license fields come as text, {"type": ...} or a list."""
    if isinstance(value, list):
        return " OR ".join(filter(None, (_name(v) for v in value)))
    if isinstance(value, dict):
        return _name(value.get("type"))
    return value if isinstance(value, str) else ""


def _npm(lock, name, version):
    for path, item in _json(lock).get("packages", {}).items():
        if path.endswith("node_modules/" + name) and item.get("version") == version and item.get("license"):
            return _name(item["license"])
    info = _json(lock.parent / "node_modules" / name / "package.json")
    return _name(info.get("license") or info.get("licenses")) if info.get("version") == version else ""


def _composer(lock, name):
    data = _json(lock)
    return next((_name(i.get("license")) for i in data.get("packages", []) + data.get("packages-dev", [])
                 if i.get("name") == name), "")


def metadata_license(text):
    """License of a Python package, from its METADATA."""
    head = text.split("\n\n", 1)[0]
    found = re.search(r"(?m)^License-Expression:\s*(.+)$", head)
    if found:
        return found.group(1).strip()
    classes = [c.split("::")[-1].strip() for c in re.findall(r"(?m)^Classifier:\s*License ::(.+)$", head)]
    classes = [c for c in classes if c != "OSI Approved"]
    if classes:
        return " OR ".join(classes)
    found = re.search(r"(?m)^License:\s*(.+)$", head)
    return found.group(1).strip() if found and len(found.group(1)) < 80 else ""


def _python(root, name, version):
    wanted = re.sub(r"[-_.]+", "_", name).lower()
    folders = [p for venv in VENVS for pattern in ("Lib/site-packages", "lib/*/site-packages") for p in (root / venv).glob(pattern)]
    folders += [Path(p) for p in sys.path if p.endswith("site-packages")]
    for folder in folders:
        for info in folder.glob("*.dist-info"):
            found, _, its = info.name[:-len(".dist-info")].rpartition("-")
            if its == version and re.sub(r"[-_.]+", "_", found).lower() == wanted:
                try:
                    return metadata_license((info / "METADATA").read_text(encoding="utf-8", errors="replace"))
                except OSError:
                    return ""
    return ""


def licenses(target):
    """[(family, name, version, license)] and the files that could not be read."""
    root = Path(target)
    base = root if root.is_dir() else root.parent
    found, unreadable = deps.packages(target)
    out = []
    for ecosystem, name, version, file in found:
        lock = base / file
        text = _npm(lock, name, version) if ecosystem == "npm" else _composer(lock, name) if ecosystem == "Packagist" else _python(base, name, version)
        out.append((classify(text), name, version, text))
    return sorted(set(out), key=lambda i: (ORDER.index(i[0]), i[1].lower(), i[2])), unreadable


def check(target):
    found, unreadable = licenses(target)
    out = [f"Bibliotecas com versão exata: {len(found)}"]
    for family in ORDER:
        group = [i for i in found if i[0] == family]
        if group:
            out.append(f"\n{family.capitalize()} ({len(group)}):")
            shown = group[:15] if family == FREE else group[:60]
            out += [f"  {name} {version}: {text or 'sem licença no disco'}" for _, name, version, text in shown]
            if len(group) > len(shown):
                out.append(f"  ... e mais {len(group) - len(shown)}")
    if unreadable:
        out.append("\nNão deu para ler: " + ", ".join(unreadable))
    root = Path(target)
    if root.is_dir() and not any(re.match(r"(?i)(licen[cs]e|copying)", p.name) for p in root.iterdir() if p.is_file()):
        out.append("\nO projeto não tem arquivo LICENSE.")
    out.append("\nLê só o que está no disco (instale as bibliotecas para ver as do Python). Não é parecer jurídico.")
    return "\n".join(out)
