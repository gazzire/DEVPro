"""Draft of a private vulnerability report, in English. It is never sent: the person confirms and sends it."""
import re

from devpro import review

# piece of the finding text in Portuguese -> title in English
KINDS = [("injeção de SQL", "SQL injection"), ("XSS", "Cross-site scripting (XSS)"), ("CSRF", "Cross-site request forgery (CSRF)"),
         ("certificado", "TLS certificate verification disabled"), ("Chave exposta", "Hard-coded credential"),
         ("Senha ou chave", "Hard-coded credential"), ("shell=True", "Possible command injection"),
         ("Comando do sistema", "Possible command injection"), ("roda texto como código", "Possible code injection"),
         ("Texto rodado como código", "Possible code injection"), ("permiss", "Missing permission check"),
         ("envio de arquivo", "Unrestricted file upload"), ("Envio de arquivo", "Unrestricted file upload"),
         ("pickle", "Unsafe deserialization"), ("yaml.load", "Unsafe deserialization")]


def title(problem):
    return next((english for piece, english in KINDS if piece in problem), None)


def draft(target, place):
    """`place` is file:line, as shown by the review."""
    match = re.fullmatch(r"(.+):(\d+)", place)
    if not match:
        raise ValueError("diga o lugar como arquivo:linha")
    name, line = match.group(1).replace("\\", "/"), int(match.group(2))
    kinds = [title(problem) for _, file, number, problem, _ in review.review(target)[0] if (file, number) == (name, line)]
    kind = next((k for k in kinds if k), None)
    if not kind:
        raise ValueError(f"não há apontamento de segurança em {place}")
    return f"""Rascunho. Antes de enviar: leia o código, reproduza a falha e preencha o que está entre < >.
Envie só em particular (aba Security do projeto, "Report a vulnerability"), nunca em issue pública.

---

**Title:** {kind} in `{name}`

**Summary**
<One sentence: what an attacker can do.>

**Location**
`{name}`, line {line}, commit <commit id>.

**Steps to reproduce**
<Numbered steps, tested only on your own copy.>

**Impact**
<Who is affected and what they can lose.>

**Affected versions**
<Versions you checked.>

**Suggested fix**
<What to change.>

This was first flagged by an automated rule and then checked by hand.
"""
