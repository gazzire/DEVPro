"""Read the log of a build that failed: equal failures together, with the line to read first."""
import re
from pathlib import Path

from devpro import redact

LIMIT = 20_000_000
BAD = re.compile(r"(?i)##\[error\]|\bnpm err!|\btraceback\b|\b\w*(?:error|exception)\b|\b(?:erro|failed|failure|failures|fatal|falhou)\b")
FINE = re.compile(r"(?i)\b(?:0|no|sem) (?:errors?|failed|failures?|erros?)\b|errors?=0\b|failed=0\b")
SKIPPED = re.compile(r"(?i)\b(?:skipped|skipping|pulado)\b")
AGAIN = re.compile(r"(?i)\b(?:retrying|retry \d|attempt \d+ of|re-running|tentando de novo)\b")
STAMP = re.compile(r"^\s*\[?\d{4}-\d\d-\d\d[T ]\d\d:\d\d:\d\d(?:[.,]\d+)?(?:Z|[+-]\d\d:?\d\d)?\]?\s*|^\s*\[?\d\d:\d\d:\d\d(?:[.,]\d+)?\]?\s*")


def key(text):
    """What two equal failures have in common: no time, number, address or folder."""
    text = STAMP.sub("", redact.ANSI.sub("", text)).strip()
    text = re.sub(r"0x[0-9a-fA-F]+|\b[0-9a-f]{7,64}\b", "#", text)
    text = re.sub(r"(?:[A-Za-z]:)?(?:[\\/][\w.@-]+)+[\\/]", "", text)
    return re.sub(r"\d+", "#", text).lower()


def read(text):
    """(groups of (times, first line number, first line), skipped lines, repeated attempts)."""
    groups, skipped, again = {}, [], []
    for number, line in enumerate(text.splitlines(), 1):
        if SKIPPED.search(line):
            skipped.append(number)
        if AGAIN.search(line):
            again.append(number)
        if BAD.search(FINE.sub("", line)):
            group = groups.setdefault(key(line), [0, number, redact.line(STAMP.sub("", line))])
            group[0] += 1
    return sorted(map(tuple, groups.values()), key=lambda g: g[1]), skipped, again


def check(path):
    path = Path(path)
    if path.stat().st_size > LIMIT:
        raise ValueError(f"log too big: {path}")
    data = path.read_bytes()
    text = data.decode("utf-16" if data[:2] in (b"\xff\xfe", b"\xfe\xff") else "utf-8-sig", errors="replace")
    groups, skipped, again = read(text)
    if not groups:
        out = [f"Nenhuma linha de falha em {len(text.splitlines())} linhas."]
    else:
        out = [f"Falhas: {sum(g[0] for g in groups)} linhas em {len(groups)} grupo(s). Comece pela linha {groups[0][1]}."]
        out += [f"\n  linha {number} ({times}x)\n    {line}" for times, number, line in groups[:20]]
        if len(groups) > 20:
            out.append(f"\n  e mais {len(groups) - 20} grupo(s).")
    if skipped:
        out.append(f"\nPulados: {len(skipped)} linha(s), a primeira é a {skipped[0]}.")
    if again:
        out.append(f"Tentou de novo: {len(again)} linha(s), a primeira é a {again[0]}.")
    return "\n".join(out)
