"""Make the output of a long command shorter before an assistant reads it. Error lines are never dropped."""
import re
import sys
from pathlib import Path

from devpro import buildlog, redact

LIMIT = 20_000_000
KEEP = 200  # lines; beyond this, only the start, the end and the failures
EDGE = 40
AROUND = 2
FAILURES = 100


def _bad(line):
    return bool(buildlog.BAD.search(buildlog.FINE.sub("", line)))


def _key(line):
    """Lines that differ only by numbers are the same, unless they report a failure."""
    return line.strip() if _bad(line) else buildlog.key(line)


def _clean(line):
    line = redact.ANSI.sub("", line.rstrip("\r\n")).split("\r")[-1].rstrip()  # "\r" redraws a progress bar
    indent = line[:len(line) - len(line.lstrip())]
    return indent[:16] + redact.line(line) if line else ""


def shorten(text, keep=KEEP):
    """The shorter lines and how many the text had."""
    original = text.split("\n")
    if original and not original[-1]:
        original.pop()
    merged = []  # [line, key, times in a row]
    for raw in original:
        line = _clean(raw)
        key = _key(line)
        if merged and merged[-1][1] == key:
            merged[-1][2] += 1
        else:
            merged.append([line, key, 1])
    # the same message spread over the output: the first stays, with the total
    totals = {}
    for _, key, times in merged:
        totals[key] = totals.get(key, 0) + times
    seen, out = set(), []
    for line, key, times in merged:
        if not line:
            if out and out[-1]:
                out.append("")
            continue
        if totals[key] >= 4 and len(key) > 12 and times < totals[key]:
            if key in seen:
                continue
            seen.add(key)
            out.append(f"{line}  ({totals[key]}x no total)")
        else:
            out.append(f"{line}  ({times}x seguidas)" if times > 1 else line)
    if len(out) > keep:
        out = _cut(out, min(EDGE, keep // 4))
    return out, len(original)


def _cut(lines, edge):
    wanted = set(range(edge)) | set(range(len(lines) - edge, len(lines)))
    failures = [n for n, line in enumerate(lines) if _bad(line)]
    for n in failures[:FAILURES]:
        wanted.update(range(max(0, n - AROUND), min(len(lines), n + AROUND + 1)))
    out, last = [], -1
    for n in sorted(wanted):
        if n > last + 1:
            out.append(f"[... {n - last - 1} linhas omitidas ...]")
        out.append(lines[n])
        last = n
    if len(failures) > FAILURES:
        out.append(f"[há mais {len(failures) - FAILURES} linhas de falha; veja o original]")
    return out


def check(path):
    """path is a file, or "-" for what comes from another command."""
    if path == "-":
        data = sys.stdin.buffer.read(LIMIT + 1)
    else:
        with open(Path(path), "rb") as file:
            data = file.read(LIMIT + 1)
    if len(data) > LIMIT:
        raise ValueError(f"output too big: {path}")
    text = data.decode("utf-16" if data[:2] in (b"\xff\xfe", b"\xfe\xff") else "utf-8-sig", errors="replace")
    lines, total = shorten(text)
    return "\n".join(lines + [f"\n[devpro: {total} linhas viraram {len(lines)}]"])
