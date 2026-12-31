"""Files that grew too large and blocks of code written twice. Nothing is run or changed."""
import os
import re
from pathlib import Path

from devpro import docs, review

CODE = {".py", ".php", ".js", ".mjs", ".cjs", ".ts", ".jsx", ".tsx", ".vue", ".java", ".kt", ".ino", ".c", ".cpp", ".h", ".hpp", ".ps1", ".psm1", ".css"}
COPIES = re.compile(r"(?i)backup|copia|copias|site-packages|\.min\.")
IMPORT = re.compile(r"^(?:import|from|use|using|#include)\b")
LONG = 500    # lines
BLOCK = 12    # repeated lines that count


def sources(base):
    found = {}
    for folder, names, filenames in os.walk(base):
        if any(n.endswith(".dist-info") for n in names):  # libraries of others, copied in
            names[:] = []
            continue
        names[:] = sorted(n for n in names if n not in review.SKIP and not n.startswith(".") and not COPIES.search(n))
        for filename in sorted(filenames):
            path = Path(folder) / filename
            if path.suffix.lower() in CODE and not path.is_symlink() and not COPIES.search(filename):
                found[path.relative_to(base).as_posix()] = path
    for name in docs.ignored(base, list(found)):
        found.pop(name, None)
    return found


def meaningful(text):
    """[(number, line)] without blanks, comments, imports and lines of punctuation only."""
    out = []
    for number, line in enumerate(text.splitlines(), 1):
        line = " ".join(line.split())
        if len(line) > 3 and not line.startswith(("//", "#", "/*", "*")) and not IMPORT.match(line) \
                and any(c.isalnum() for c in line):
            out.append((number, line))
    return out


def repeated(files):
    """(file, line, how many, first file, first line) of each repeated block."""
    seen = {}
    for name, lines in files.items():
        i = 0
        while i + BLOCK <= len(lines):
            key = tuple(line for _, line in lines[i:i + BLOCK])
            if len(set(key)) < BLOCK // 2:  # a table of equal rows is not a copy
                i += 1
                continue
            other = seen.get(key)
            if other is None or (other[0] == name and i < other[1] + BLOCK):
                seen.setdefault(key, (name, i))
                i += 1
                continue
            first, j = other
            size = BLOCK
            while (i + size < len(lines) and j + size < len(files[first]) and lines[i + size][1] == files[first][j + size][1]
                   and (first != name or j + size < i)):
                size += 1
            yield name, lines[i][0], size, first, files[first][j][0]
            i += size


def check(target):
    """(findings, files read, files left out), in the same shape as review.review."""
    root = Path(target).absolute()
    if not root.is_dir():
        raise ValueError("give the project folder")
    findings, files, left = [], {}, []
    for name, path in sources(root).items():
        try:
            if path.stat().st_size > review.LIMIT:
                left.append(f"{name} (grande demais)")
                continue
            text = path.read_text(encoding="utf-8-sig")
        except (OSError, UnicodeDecodeError):
            left.append(f"{name} (não deu para ler)")
            continue
        total = len(text.splitlines())
        if total > LONG:
            findings.append(("média", name, 1, f"Arquivo grande: {total} linhas", "Separe por assunto em arquivos menores"))
        files[name] = meaningful(text)
    for name, line, size, first, start in repeated(files):
        findings.append(("baixa", name, line, f"{size} linhas iguais às de {first}:{start}", "Deixe em um lugar só e use nos dois"))
    findings.sort(key=lambda f: (review.ORDER.index(f[0]), f[1], f[2]))
    return findings, len(files), left


def to_text(findings, read, left):
    out = [f"Tamanho e repetição: {read} arquivos lidos, {len(findings)} apontamentos"]
    for severity, name, line, problem, fix in findings:
        out.append(f"\n[{severity}] {name}:{line}\n  {problem}\n  Como corrigir: {fix}")
    if left:
        out.append("\nNão examinados:" + "".join(f"\n  {item}" for item in left))
    out.append("\nPastas de cópia e backup ficam de fora. Nada é alterado.")
    return "\n".join(out)
