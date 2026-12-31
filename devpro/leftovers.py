"""Leftovers that should not ship: pending notes, example addresses, filler and half-done code. Nothing is run."""
import os
import re
from pathlib import Path

from devpro import docs, review, stubs

TEXT = {".py", ".js", ".mjs", ".cjs", ".ts", ".jsx", ".tsx", ".vue", ".html", ".htm", ".css", ".php",
        ".java", ".kt", ".ps1", ".bat", ".sh", ".md", ".txt", ".json", ".toml", ".yml", ".yaml", ".xml"}
SAMPLE = re.compile(r"(^|/)(tests?|__tests__|fixtures|examples?)/|(^|/)(test_|testes?[._])|[._](test|spec)\.|example|sample|(^|/)package-lock\.json$")
RULES = [
    ("média", re.compile(r"(?:#|//|/\*|<!--|^\s*\*|^\s*(?:rem|::))\s*(?:TODO|FIXME|XXX|HACK)\b"),
     "Pendência anotada no código", "Resolva ou registre como tarefa"),
    ("média", re.compile(r"(?i)\blorem ipsum\b"), "Texto de enchimento", "Troque pelo texto de verdade"),
    ("média", re.compile(r"(?i)(?:https?://|@)(?:www\.|api\.)?(?:example\.(?:com|org|net)|exemplo\.com(?:\.br)?|seusite\.com|yoursite\.com)\b"),
     "Endereço de exemplo", "Troque pelo endereço de verdade"),
    ("alta", re.compile(r"\b(?:CHANGEME|CHANGE_ME|YOUR_[A-Z0-9_]+_HERE|SEU_[A-Z0-9_]+_AQUI)\b|(?i:<your[ _-][\w -]+>|\[(?:insira|insert)\b[^\]]*\])"),  # devpro: ok
     "Espaço reservado não preenchido", "Preencha ou tire"),
]


def check(target):
    """(findings, files read, files left out), in the same shape as review.review."""
    root = Path(target).absolute()
    if not root.exists():
        raise ValueError(f"not found: {target}")
    base = root.parent if root.is_file() else root
    if root.is_file():
        found = {root.name: root}
    else:
        found = {}
        for folder, names, filenames in os.walk(root):
            names[:] = sorted(n for n in names if n not in review.SKIP)
            for filename in sorted(filenames):
                path = Path(folder) / filename
                name = path.relative_to(root).as_posix()
                if path.suffix.lower() in TEXT and not path.is_symlink() and not SAMPLE.search(name):
                    found[name] = path
    skipped = docs.ignored(base, list(found))
    findings, read, left = [], 0, []
    for name, path in found.items():
        if name in skipped:
            continue
        try:
            if path.stat().st_size > review.LIMIT:
                left.append(f"{name} (grande demais)")
                continue
            text = path.read_text(encoding="utf-8-sig")
        except (OSError, UnicodeDecodeError):
            left.append(f"{name} (não deu para ler)")
            continue
        read += 1
        for number, line in enumerate(text.splitlines(), 1):
            if "devpro: ok" not in line:
                findings += [(severity, name, number, problem, fix)
                             for severity, pattern, problem, fix in RULES if pattern.search(line)]
        findings += [(severity, name, number, problem, fix)
                     for number, severity, problem, fix in stubs.check(text, Path(name).suffix.lower())]
    findings.sort(key=lambda f: (review.ORDER.index(f[0]), f[1], f[2]))
    return findings, read, left


def to_text(findings, read, left):
    out = [f"Sobras: {read} arquivos lidos, {len(findings)} apontamentos"]
    for severity, name, line, problem, fix in findings:
        out.append(f"\n[{severity}] {name}:{line}\n  {problem}\n  Como corrigir: {fix}")
    if left:
        out.append("\nNão examinados:" + "".join(f"\n  {item}" for item in left))
    out.append("\nPastas de teste e de exemplo não são conferidas. Linha com `devpro: ok` é aceita.")
    return "\n".join(out)
