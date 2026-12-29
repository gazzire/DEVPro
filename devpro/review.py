"""Review of source code by fixed rules. Nothing is run and no source text is copied into the result."""
import os
import re
from pathlib import Path


SKIP = {".git", "node_modules", "dist", "build", "venv", ".venv", "vendor", "__pycache__", "target", "bin", "obj"}
CODE = {".py", ".js", ".mjs", ".cjs", ".ts", ".jsx", ".tsx", ".html", ".vue", ".json", ".env", ".yml", ".yaml", ".toml", ".ini"}
LIMIT = 1_000_000
ORDER = ("alta", "média", "baixa")
PASSWORD = re.compile(r"""(?i)\b\w*(?:password|passwd|senha|secret|api_?key|token)\w*["']?\s*[:=]\s*["'](?!__\w+__["'])([^"'\s{}$<>]{6,})["']""")
SECRET = re.compile(r"(AKIA[0-9A-Z]{16}|AIza[0-9A-Za-z_\-]{35}|\bsk-(?:ant|proj)-[A-Za-z0-9_\-]{20,}|\bsk-[A-Za-z0-9]{32,}|gh[pousr]_[A-Za-z0-9]{30,}|-----BEGIN [A-Z ]*PRIVATE KEY-----(?:\\[rn]|\s)+[A-Za-z0-9+/]{40,}|eyJ[A-Za-z0-9_\-]{10,}\.eyJ[A-Za-z0-9_\-]{10,}\.[A-Za-z0-9_\-]{10,})")


def mask(secret):
    """Never copy a credential into a report."""
    return secret[:4] + "…" + f"({len(secret)} chars, hidden)"


def secret_rules(text):
    for number, line in enumerate(text.splitlines(), 1):
        key = SECRET.search(line)
        if key:
            yield number, "alta", f"Chave exposta no código: {mask(key.group())}", "Tire do código, troque a chave e guarde em variável de ambiente"
        elif PASSWORD.search(line):
            yield number, "média", "Senha ou chave escrita no código", "Guarde em variável de ambiente ou arquivo fora do git"


def check(text, suffix):
    """Findings of one file. A line with 'devpro: ok' was accepted by the author."""
    found = list(secret_rules(text))
    lines = text.splitlines()
    return [f for f in found if "devpro: ok" not in "".join(lines[f[0] - 1:f[0]])]


def files(root):
    if root.is_file():
        yield root
        return
    for folder, names, filenames in os.walk(root):
        names[:] = sorted(n for n in names if n not in SKIP)
        for filename in sorted(filenames):
            path = Path(folder) / filename
            if (path.suffix.lower() in CODE or filename == ".env") and not path.is_symlink():
                yield path


def review(target):
    """(findings, files read, files left out). A finding is (severity, file, line, problem, fix)."""
    root = Path(target)
    if not root.exists():
        raise ValueError(f"not found: {target}")
    findings, read, left = [], 0, []
    for path in files(root):
        name = path.name if root.is_file() else path.relative_to(root).as_posix()
        try:
            if path.stat().st_size > LIMIT:
                left.append(f"{name} (grande demais)")
                continue
            text = path.read_text(encoding="utf-8-sig")
            found = check(text, path.suffix.lower())
        except (OSError, UnicodeDecodeError, ValueError, RecursionError):
            left.append(f"{name} (não deu para ler)")
            continue
        read += 1
        findings += [(severity, name, line, problem, fix) for line, severity, problem, fix in found]
    findings.sort(key=lambda f: (ORDER.index(f[0]), f[1], f[2]))
    return findings, read, left


def to_text(findings, read, left):
    out = [f"Revisão: {read} arquivos lidos, {len(findings)} apontamentos"]
    for severity, name, line, problem, fix in findings:
        out.append(f"\n[{severity}] {name}:{line}\n  {problem}\n  Como corrigir: {fix}")
    if left:
        out.append("\nNão examinados:" + "".join(f"\n  {item}" for item in left))
    out.append("\nSão regras fixas: erro de lógica só aparece lendo o código.")
    return "\n".join(out)
