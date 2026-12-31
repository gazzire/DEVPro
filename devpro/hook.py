"""Stop a commit that carries a serious problem. Reads what is staged, not the file on disk."""
import re
import sys
from pathlib import Path

from devpro import review


def staged(root="."):
    """Serious findings on the lines about to be committed."""
    names = review._git(root, "diff", "--cached", "--no-ext-diff", "--relative", "--name-only",
                        "--diff-filter=ACMR", "-z").split("\0")
    found = []
    for name in filter(None, names):
        suffix = Path(name).suffix.lower() or Path(name).name
        if suffix not in review.CODE and suffix not in (".env", ".pem", ".key"):
            continue
        diff = review._git(root, "diff", "--cached", "--no-ext-diff", "--no-textconv", "--relative",
                           "--unified=0", "--", name)
        added = set()
        for start, count in re.findall(r"(?m)^@@ \S+ \+(\d+)(?:,(\d+))?", diff):
            added.update(range(int(start), int(start) + int(count or 1)))
        try:
            text = review._git(root, "show", f":./{name}")
            found += [(name, line, problem) for line, severity, problem, _ in review.check(text, suffix)
                      if severity == "alta" and line in added]
        except (ValueError, RecursionError):
            continue
    return found


def to_text(found):
    if not found:
        return "DEVPro: nada grave no que vai ser salvo."
    out = ["DEVPro: commit parado."] + [f"  {name}:{line} {problem}" for name, line, problem in found]
    out.append("Corrija, ou marque a linha com 'devpro: ok' se for engano.")
    return "\n".join(out)


def install(root="."):
    """Write .git/hooks/pre-commit. A hook that is already there is never replaced."""
    folder = Path(root)
    hooks = folder / review._git(folder, "rev-parse", "--git-path", "hooks").strip()
    target = hooks / "pre-commit"
    if target.exists():
        raise ValueError(f"já existe um gancho em {target}: nada foi mudado")
    package = Path(__file__).resolve().parent.parent.as_posix()
    python = Path(sys.executable).as_posix()
    # -I keeps the project's own folder out of the import path, so it cannot stand in for DEVPro
    script = ("#!/bin/sh\n"
              f'exec "{python}" -I -c "import sys; sys.path.insert(0, \'{package}\'); '
              'from devpro.cli import main; sys.exit(main([\'--staged\']))"\n')
    hooks.mkdir(parents=True, exist_ok=True)
    target.write_text(script, encoding="utf-8", newline="\n")
    target.chmod(0o755)
    return f"Gancho instalado em {target}. Para tirar, apague o arquivo."
