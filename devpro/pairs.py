"""Files that history shows changing together, and the one that was left behind this time."""
from collections import Counter
from itertools import combinations
from pathlib import Path

from devpro import review

HISTORY, TOO_MANY = 500, 30  # commits read; a commit with more files says little about pairs
TOGETHER, SHARE = 4, 0.8


def history(root):
    """(times each file changed, times each pair changed in the same commit)."""
    log = review._git(root, "log", f"-{HISTORY}", "--no-merges", "--relative", "--name-only", "--format=%x01")
    alone, both = Counter(), Counter()
    for block in log.split("\x01"):
        names = sorted({n for n in block.splitlines() if n})
        if names and len(names) <= TOO_MANY:
            alone.update(names)
            both.update(combinations(names, 2))
    return alone, both


def usual(alone, both, exists):
    """{file: [(partner, times together, times the file changed)]} of the strong pairs."""
    found = {}
    for (a, b), times in both.items():
        for name, partner in ((a, b), (b, a)):
            if times >= TOGETHER and times / alone[name] >= SHARE and exists(partner):
                found.setdefault(name, []).append((partner, times, alone[name]))
    return found


def check(target, base="HEAD"):
    root = Path(target)
    if not root.is_dir():
        raise ValueError("give the project folder")
    changed = set(review.changed(root, base))
    alone, both = history(root)
    pairs = usual(alone, both, lambda name: (root / name).is_file())
    if not changed:
        lines = sorted(((name, partner, times, total) for name, partners in pairs.items()
                        for partner, times, total in partners), key=lambda p: (-p[2], p[0], p[1]))
        out = [f"Sem mudança agora. Arquivos que costumam mudar juntos: {len(lines)}"]
        out += [f"  {name} -> {partner}  ({times} de {total} vezes)" for name, partner, times, total in lines[:15]]
    else:
        missing = {}
        for name in sorted(changed):
            for partner, times, total in pairs.get(name, []):
                if partner not in changed:
                    missing.setdefault(partner, (times / total, times, total, name))
        out = [f"Arquivos mudados: {len(changed)}. Talvez faltem: {len(missing)}"]
        out += [f"  {partner}  (mudou em {times} das {total} vezes que {name} mudou)"
                for partner, (_, times, total, name) in sorted(missing.items(), key=lambda m: (-m[1][0], -m[1][1], m[0]))]
    out.append("\nÉ um costume do histórico, não uma regra: confira antes de mexer.")
    return "\n".join(out)
