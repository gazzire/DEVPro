"""Environment variables the code reads and the .env.example does not declare. The .env itself is never read."""
import os
import re
from pathlib import Path

from devpro import docs, review

CODE = {".py", ".js", ".mjs", ".cjs", ".ts", ".jsx", ".tsx", ".vue", ".php"}
EXAMPLES = (".env.example", ".env.sample", ".env.template", ".env.dist", "env.example")
NAME = r"([A-Z][A-Z0-9_]+)"
READS = [re.compile(pattern) for pattern in (
    r"""\b(?:os\.environ(?:\.get|\.pop|\.setdefault)?\s*[\[(]|os\.getenv\s*\(|getenv\s*\(|\$_ENV\s*\[)\s*["']""" + NAME + """["']""",
    r"\b(?:process|import\.meta)\.env\.(?!MODE\b|DEV\b|PROD\b|SSR\b|BASE_URL\b)" + NAME,
    r"""\bprocess\.env\[\s*["']""" + NAME + """["']""",
)]
SYSTEM = {"PATH", "HOME", "USER", "USERNAME", "USERPROFILE", "APPDATA", "LOCALAPPDATA", "PROGRAMDATA", "PROGRAMFILES",
          "TEMP", "TMP", "TMPDIR", "SHELL", "LANG", "TERM", "PWD", "OS", "COMSPEC", "SYSTEMROOT", "WINDIR", "COMPUTERNAME",
          "NODE_ENV", "CI", "PYTHONPATH", "GITHUB_ACTIONS", "GITHUB_OUTPUT", "GITHUB_ENV", "GITHUB_WORKSPACE"}
# given by the service that runs the program
PLATFORM = ("GITHUB_", "RUNNER_", "RENDER_")
DECLARED = re.compile(r"(?m)^\s*#?\s*(?:export\s+)?" + NAME + r"\s*=")


def used(base):
    """{variable: (file, line) of the first read}."""
    found, paths = {}, {}
    for folder, names, filenames in os.walk(base):
        if any(n.endswith(".dist-info") for n in names):  # libraries of others, copied in
            names[:] = []
            continue
        names[:] = sorted(n for n in names if n not in review.SKIP and n not in ("tests", "test"))
        for filename in sorted(filenames):
            path = Path(folder) / filename
            if path.suffix.lower() in CODE and not path.is_symlink() and not filename.startswith("test_"):
                paths[path.relative_to(base).as_posix()] = path
    skipped = docs.ignored(base, list(paths))
    for name, path in paths.items():
        if name in skipped or path.stat().st_size > review.LIMIT:
            continue
        for number, line in enumerate(path.read_text(encoding="utf-8-sig", errors="replace").splitlines(), 1):
            if "devpro: ok" in line:
                continue
            for pattern in READS:
                for variable in pattern.findall(line):
                    if variable not in SYSTEM and not variable.startswith(PLATFORM):
                        found.setdefault(variable, (name, number))
    return found


def check(target):
    root = Path(target).absolute()
    if not root.is_dir():
        raise ValueError("give the project folder")
    examples = [p for p in sorted(root.rglob("*")) if p.name in EXAMPLES and p.is_file()
                and not set(p.relative_to(root).parts) & review.SKIP]
    declared = set()
    for path in examples:
        declared.update(DECLARED.findall(path.read_text(encoding="utf-8-sig", errors="replace")))
    found = used(root)
    missing = sorted(set(found) - declared)
    if not found:
        return "Variáveis de ambiente: o código não lê nenhuma própria."
    out = [f"Variáveis de ambiente lidas no código: {len(found)}. Fora do exemplo: {len(missing)}"]
    out += [f"  {name}  ({found[name][0]}:{found[name][1]})" for name in missing]
    if not examples:
        out.append("\nNão há .env.example: crie um com esses nomes, sem os valores.")
    out.append("\nSó os nomes são lidos. O .env de verdade nunca é aberto.")
    return "\n".join(out)
