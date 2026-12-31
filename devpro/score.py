"""One number from 0 to 100 for a review, and what takes most points."""
from devpro import review

WEIGHT = {"alta": 10, "média": 3, "baixa": 1}
CAP = {"alta": 40, "média": 15, "baixa": 5}  # one repeated problem cannot empty the score alone


def grade(findings):
    """(score, [(points lost, problem, times, first place)]), the heaviest first."""
    groups = {}
    for severity, name, line, problem, _ in findings:
        groups.setdefault((severity, problem.split(":")[0]), []).append(f"{name}:{line}")
    lost = sorted(((min(WEIGHT[severity] * len(places), CAP[severity]), problem, len(places), places[0])
                   for (severity, problem), places in groups.items()), key=lambda g: (-g[0], g[1]))
    return max(0, 100 - sum(g[0] for g in lost)), lost


def check(target):
    findings, read, left = review.review(target)
    if not read:
        raise ValueError(f"no code to grade in: {target}")
    score, lost = grade(findings)
    out = [f"Nota: {score} de 100 ({read} arquivos lidos, {len(findings)} apontamentos)"]
    if lost:
        out.append("\nO que mais tira ponto:")
        out += [f"  -{points}  {problem} ({times}x, primeiro em {place})" for points, problem, times, place in lost[:5]]
    if left:
        out.append(f"\n{len(left)} arquivo(s) não examinado(s) ficaram fora da nota.")
    out.append("\nA nota só conta o que as regras fixas acham: 100 não quer dizer sem erro.")
    return "\n".join(out)
