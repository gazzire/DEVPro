"""The most frequent errors of a JSONL log, each with the first line where it shows up."""
import json
import re
from pathlib import Path

from devpro import redact

LIMIT = 50_000_000
TOP = 5
LEVELS = {"error", "err", "fatal", "critical", "crit", "panic"}
CODES = ("error_code", "errorCode", "err_code", "code")


def code_of(entry):
    """The error code of one entry, or None when the entry is not an error."""
    if not isinstance(entry, dict):
        return None
    error = entry.get("error") or entry.get("err") or entry.get("exception")
    level = str(entry.get("level") or entry.get("severity") or entry.get("levelname") or "").lower()
    number = entry.get("level") if isinstance(entry.get("level"), int) else 0
    status = entry.get("status") or entry.get("status_code") or entry.get("statusCode")
    broken = isinstance(status, int) and 500 <= status < 600
    named = next((entry[k] for k in ("error_code", "errorCode", "err_code") if entry.get(k) not in (None, "")), None)
    if not (error or named is not None or level in LEVELS or number >= 50 or broken):
        return None
    inside = error if isinstance(error, dict) else {}
    for value in (named, entry.get("code"), *(inside.get(k) for k in (*CODES, "type", "name"))):
        if value not in (None, ""):
            return str(value)
    if broken:
        return f"HTTP {status}"
    text = error if isinstance(error, str) else inside.get("message") or entry.get("message") or entry.get("msg")
    return re.sub(r"\d+", "#", str(text)) if text else "(sem código)"


def read(lines):
    """({code: [times, first line]}, lines read, lines that are not JSON)."""
    found, total, broken = {}, 0, []
    for number, line in enumerate(lines, 1):
        if not line.strip():
            continue
        total += 1
        try:
            code = code_of(json.loads(line))
        except (ValueError, RecursionError):
            broken.append(number)
            continue
        if code is not None:
            found.setdefault(redact.line(code), [0, number])[0] += 1
    return found, total, broken


def check(path):
    path = Path(path)
    if path.stat().st_size > LIMIT:
        raise ValueError(f"log too big: {path}")
    with open(path, encoding="utf-8-sig", errors="replace") as file:
        found, total, broken = read(file)
    top = sorted(found.items(), key=lambda f: (-f[1][0], f[1][1]))[:TOP]
    out = [f"{total} linhas, {sum(f[0] for f in found.values())} com erro, {len(found)} código(s) diferente(s)."]
    out += [f"  {times}x  {code}  (primeira na linha {number})" for code, (times, number) in top]
    if broken:
        out.append(f"\n{len(broken)} linha(s) não são JSON, a primeira é a {broken[0]}.")
    return "\n".join(out)
