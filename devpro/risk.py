"""How risky a change is to merge, with the reasons."""
import re
from pathlib import Path

from devpro import breaking, newdeps, review

BIG = 600
SENSITIVE = [
    (re.compile(r"(^|/)\.github/(workflows|actions)/"), "automação do GitHub"),
    (re.compile(r"(?i)(auth|login|session|permission|password|senha|token|crypt|payment|pagamento)"), "login, permissão ou pagamento"),
    (re.compile(r"(^|/)(\.env[^/]*|Dockerfile|docker-compose[^/]*)$"), "configuração do servidor"),
    (re.compile(r"(?i)(^|/)(migrations?)/|\.sql$"), "banco de dados"),
]
VERDICT = {"alto": "NÃO pode juntar: corrija os apontamentos graves.",
           "médio": "Leia os pontos abaixo antes de juntar.",
           "baixo": "Pode juntar, depois de ler o que mudou."}


def files(root, base):
    """Every file touched since `base`, deleted ones included."""
    changed = review._git(root, "diff", "--no-ext-diff", "--no-textconv", "--relative", "--name-only", "-z", base, "--")
    new = review._git(root, "ls-files", "--others", "--exclude-standard", "-z")
    return sorted({name for name in (changed + new).split("\0") if name})


def assess(root, base="HEAD"):
    """(level, reasons, review result)."""
    result = review.review(root, base)  # also refuses a base that is not a git version
    findings = result[0]
    names = files(root, base)
    high = sum(f[0] == "alta" for f in findings)
    medium = sum(f[0] == "média" for f in findings)
    reasons = []
    if high:
        reasons.append(f"{high} apontamento(s) grave(s) nas linhas alteradas")
    if medium:
        reasons.append(f"{medium} apontamento(s) de atenção")
    for pattern, what in SENSITIVE:
        touched = [n for n in names if pattern.search(n)]
        if touched:
            reasons.append(f"mexe em {what}: {', '.join(touched[:3])}")
    broken = breaking.compare(Path(root), base)
    if broken:
        shown = "; ".join(f"{name}: {what}" for name, what in broken[:5])
        more = f" (e mais {len(broken) - 5})" if len(broken) > 5 else ""
        reasons.append(f"muda o que outros usam: {shown}{more}")
    libraries = newdeps.compare(root, base)
    if libraries:
        reasons.append(f"{len(libraries)} biblioteca(s) nova(s) ou com versão trocada")
    size = sum(len(lines) for lines in review.changed(root, base).values() if lines)
    if size > BIG or len(names) > 30:
        reasons.append(f"mudança grande ({len(names)} arquivos): difícil de conferir")
    level = "alto" if high else "médio" if reasons else "baixo"
    return level, reasons, result


def to_text(level, reasons, result):
    out = [f"Risco: {level}. {VERDICT[level]}"]
    out += [f"  - {reason}" for reason in reasons]
    out.append("\n" + review.to_text(*result))
    return "\n".join(out)
