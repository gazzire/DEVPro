"""Fixed rules for GitHub Actions workflows. Line based, nothing is run."""
import re


RULES = []


def rule(function):
    RULES.append(function)
    return function


def is_workflow(text):
    return bool(re.search(r"(?m)^jobs\s*:", text) and re.search(r"""(?m)^["']?on["']?\s*:""", text))


def _lines(text):
    """(number, indent, content) of each line that is not empty or a comment."""
    for number, line in enumerate(text.splitlines(), 1):
        content = re.sub(r"\s+#.*$", "", line.strip())
        if content and not content.startswith("#"):
            yield number, len(line) - len(line.lstrip()), content


def rules(text):
    """(line, severity, problem, fix) of a workflow file."""
    lines = list(_lines(text))
    for check in RULES:
        yield from check(lines)


USES = re.compile(r"""^(?:-\s*)?uses\s*:\s*["']?([^"'\s]+)""")


@rule
def unpinned(lines):
    for number, _, content in lines:
        found = USES.match(content)
        if not found or found.group(1).startswith(("./", "docker://", "actions/", "github/")):
            continue
        version = found.group(1).partition("@")[2]
        if not re.fullmatch(r"[0-9a-f]{40}", version):
            yield (number, "média", "Ação de terceiro presa a uma etiqueta ou ramo, que o dono pode trocar",
                   "Use o código completo do commit: uses: dono/acao@<40 caracteres> # v1")


@rule
def permissions(lines):
    for number, _, content in lines:
        if re.match(r"permissions\s*:\s*write-all\b", content):
            yield number, "alta", "A automação pode gravar em tudo (write-all)", "Dê só o que precisa: contents: read"
    if not any(re.match(r"permissions\s*:", content) for _, _, content in lines):
        number = next(n for n, indent, content in lines if indent == 0 and content.startswith("jobs"))
        yield (number, "baixa", "Sem bloco permissions: vale o padrão do repositório, que pode permitir gravar",
               "Acrescente no topo: permissions: e, abaixo, contents: read")


@rule
def secrets(lines):
    for number, _, content in lines:
        if re.match(r"secrets\s*:\s*inherit\b", content):
            yield number, "média", "Todas as senhas do repositório vão para outra automação", "Passe só as que ela usa"
