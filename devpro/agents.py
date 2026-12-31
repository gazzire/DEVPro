"""Audit of what an assistant obeys or runs: skills, MCP settings and tool scripts. Nothing is run."""
import os
import re
from pathlib import Path

from devpro import review

FILES = {".md", ".mdc", ".txt", ".json", ".py", ".js", ".mjs", ".cjs", ".ts", ".sh", ".ps1", ".bat", ".cmd", ".yml", ".yaml", ".toml"}

# characters a person does not see and an assistant still reads
INVISIBLE = re.compile("[\u200b-\u200f\u202a-\u202e\u2060-\u2064\u2066-\u2069\ufeff\U000e0000-\U000e007f]")


def invisible_rules(text, path):
    for number, line in enumerate(text.split("\n"), 1):
        for found in INVISIBLE.finditer(line):
            char, before = found.group(), line[found.start() - 1:found.start()]
            if char == "\u200d" and before and ord(before) > 0x2000:  # joins the parts of an emoji
                continue
            yield number, "alta", f"Caractere invisível U+{ord(char):04X}: pode esconder uma ordem", "Apague o caractere e releia a linha"
            break


RULES = [invisible_rules]


def check(text, path):
    """Findings of one file. A line with 'devpro: ok' was accepted by the author."""
    lines = text.split("\n")
    found = [f for rule in RULES for f in rule(text, path)]
    return [f for f in found if "devpro: ok" not in lines[f[0] - 1]]


def files(root):
    if root.is_file():
        yield root
        return
    for folder, names, filenames in os.walk(root):
        names[:] = sorted(n for n in names if n not in review.SKIP)
        for filename in sorted(filenames):
            path = Path(folder) / filename
            if path.suffix.lower() in FILES and not path.is_symlink():
                yield path


def audit(target):
    """(findings, files read, files left out), in the format of review.review."""
    root = Path(target)
    if not root.exists():
        raise ValueError(f"not found: {target}")
    findings, read, left = [], 0, []
    for path in files(root):
        name = path.name if root.is_file() else path.relative_to(root).as_posix()
        try:
            if path.stat().st_size > review.LIMIT:
                left.append(f"{name} (grande demais)")
                continue
            text = path.read_text(encoding="utf-8-sig")
            found = check(text, path)
        except (OSError, UnicodeDecodeError, ValueError, RecursionError):
            left.append(f"{name} (não deu para ler)")
            continue
        read += 1
        findings += [(severity, name, line, problem, fix) for line, severity, problem, fix in found]
    findings.sort(key=lambda f: (review.ORDER.index(f[0]), f[1], f[2]))
    return findings, read, left
