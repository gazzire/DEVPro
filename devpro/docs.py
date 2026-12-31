"""Compare the documentation (.md) with the files of the project. Nothing is run and nothing is downloaded."""
import os
import re
import subprocess
from functools import lru_cache
from pathlib import Path
from urllib.parse import unquote

from devpro import review

FENCE = re.compile(r"^\s*(```|~~~)")
INLINE = re.compile(r"`([^`\n]+)`")
LINK = re.compile(r"""\[[^\]]*\]\(\s*<?([^)\s>]+)>?(?:\s+"[^"]*")?\s*\)""")
PATH = re.compile(r"^(?:\./)?[\w.\-]+(?:/[\w.\-]+)*(?:/|\.(?:py|js|mjs|cjs|ts|json|md|toml|yml|yaml|html|css|php|ps1|bat|sh|java|txt))$")


def lines(text):
    """(number, line, inside a code block)."""
    inside = False
    for number, line in enumerate(text.splitlines(), 1):
        if FENCE.match(line):
            inside = not inside
            continue
        yield number, line, inside


def tree(root):
    """Every file and folder of the project, as paths from its root."""
    found = set()
    for folder, names, filenames in os.walk(root):
        names[:] = [n for n in names if n not in review.SKIP]
        base = Path(folder).relative_to(root)
        found.update((base / n).as_posix() for n in names + filenames)
    return found


@lru_cache(maxsize=1)
def endings(known):
    """Every name a page may use for a file: the whole path or any of its endings."""
    found = set()
    for name in known:
        parts = name.split("/")
        found.update("/".join(parts[i:]) for i in range(len(parts)))
    return found


def link_rules(root, page, text, known):
    for number, line, inside in lines(text):
        if inside or "devpro: ok" in line:
            continue
        for target in LINK.findall(INLINE.sub("", line)):
            path = unquote(target.split("#")[0].split("?")[0])
            if not path or ":" in path:
                continue
            if path.startswith("/") and not (root / path.strip("/").split("/")[0]).exists():
                continue  # an address of another computer, not of the project
            goal = os.path.normpath(root / path.lstrip("/") if path.startswith("/") else page.parent / path)
            # a link that leaves the project (../../issues) belongs to the site that shows it
            if os.path.commonpath([goal, os.path.abspath(root)]) == os.path.abspath(root) and not os.path.exists(goal):
                yield number, "média", f"Link quebrado: {path}", "Corrija o endereço ou tire o link"


def name_rules(root, page, text, known):
    found = endings(known)
    for number, line, inside in lines(text):
        if inside or "devpro: ok" in line:
            continue
        for word in INLINE.findall(LINK.sub("", line)):
            if "/" not in word or not PATH.match(word) or set(word.split("/")) & review.SKIP:
                continue
            name = word.removeprefix("./").rstrip("/")
            if name not in found and not (page.parent / name).exists():
                yield number, "baixa", f"Arquivo ou pasta citado que não existe: {word}", "Atualize o nome ou tire a citação"


RULES = [link_rules, name_rules]


def pages(root):
    if root.is_file():
        yield root
        return
    for folder, names, filenames in os.walk(root):
        names[:] = sorted(n for n in names if n not in review.SKIP)
        for filename in sorted(filenames):
            path = Path(folder) / filename
            if path.suffix.lower() == ".md" and not path.is_symlink():
                yield path


def ignored(root, pages):
    """Pages git ignores: copies of other people's programs, generated files."""
    if not pages or not (root / ".git").exists():
        return set()
    command = ["git", "-C", str(root), "-c", "core.fsmonitor=false", "check-ignore", "-z", "--stdin"]
    try:
        done = subprocess.run(command, input="\0".join(pages), capture_output=True, encoding="utf-8", errors="replace", timeout=60)
    except (OSError, subprocess.TimeoutExpired):
        return set()
    return set(done.stdout.split("\0"))


def check(target):
    """(findings, pages read, pages left out), in the same shape as review.review."""
    root = Path(target).absolute()
    if not root.exists():
        raise ValueError(f"not found: {target}")
    base = root.parent if root.is_file() else root
    known = frozenset(tree(base))
    endings.cache_clear()
    findings, read, left = [], 0, []
    found = {page.relative_to(base).as_posix(): page for page in pages(root)}
    skipped = ignored(base, list(found))
    for name, page in found.items():
        if name in skipped:
            continue
        try:
            if page.stat().st_size > review.LIMIT:
                left.append(f"{name} (grande demais)")
                continue
            text = page.read_text(encoding="utf-8-sig")
        except (OSError, UnicodeDecodeError):
            left.append(f"{name} (não deu para ler)")
            continue
        read += 1
        for rule in RULES:
            findings += [(severity, name, line, problem, fix) for line, severity, problem, fix in rule(base, page, text, known)]
    findings.sort(key=lambda f: (review.ORDER.index(f[0]), f[1], f[2]))
    return findings, read, left


def to_text(findings, read, left):
    out = [f"Documentação: {read} arquivos .md lidos, {len(findings)} apontamentos"]
    for severity, name, line, problem, fix in findings:
        out.append(f"\n[{severity}] {name}:{line}\n  {problem}\n  Como corrigir: {fix}")
    if left:
        out.append("\nNão examinados:" + "".join(f"\n  {item}" for item in left))
    out.append("\nLinks da internet não são abertos.")
    return "\n".join(out)
