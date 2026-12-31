"""Title and description of a pull request, written from the change itself."""
import re

from devpro import review, risk

STATE = {"A": "novo", "D": "apagado", "M": "alterado", "R": "renomeado"}
TEST = re.compile(r"(?i)(^|/)(tests?|testes|__tests__)/|(^|/)test(ar)?_|[._](test|spec)\.")


def facts(root, base="main"):
    """(commit subjects, [(state, file)]) from where the branch left `base`."""
    if base.startswith("-"):
        raise ValueError(f"not a git version: {base}")
    start = review._git(root, "merge-base", base, "HEAD").strip()
    subjects = review._git(root, "log", "--no-merges", "--reverse", "--format=%s", f"{start}..HEAD", "--").splitlines()
    parts = review._git(root, "diff", "--no-ext-diff", "--no-textconv", "--relative", "--name-status", "-z", start, "--").split("\0")
    files = []
    while len(parts) > 1:
        state = parts.pop(0)[0]
        name = parts.pop(0)
        if state in "RC":
            name = parts.pop(0)
        files.append((STATE.get(state, "alterado"), name))
    new = review._git(root, "ls-files", "--others", "--exclude-standard", "-z").split("\0")
    files += [("novo", name) for name in new if name]
    return start, subjects, sorted(files, key=lambda f: f[1])


def write(root, base="main"):
    start, subjects, files = facts(root, base)
    if not files:
        raise ValueError(f"nothing changed since {base}")
    title = subjects[0] if subjects else "Altera " + ", ".join(name for _, name in files[:3])
    if len(subjects) > 1:
        title += f" (e mais {len(subjects) - 1})"
    level, reasons, _ = risk.assess(root, start)
    tests = [name for state, name in files if TEST.search(name) and state != "apagado"]
    out = [f"Título: {title}", "", "## O que muda"]
    out += [f"- {subject}" for subject in subjects] or ["- (mudança ainda sem commit: descreva aqui)"]
    out += ["", "## Arquivos"] + [f"- `{name}` ({state})" for state, name in files[:30]]
    if len(files) > 30:
        out.append(f"- e mais {len(files) - 30}")
    out += ["", f"## Risco: {level}"] + ([f"- {reason}" for reason in reasons] or ["- nada apontado pelas regras"])
    out += ["", "## Testes",
            "- alterados: " + ", ".join(f"`{n}`" for n in tests[:10]) if tests else "- nenhum teste novo ou alterado"]
    return "\n".join(out)
