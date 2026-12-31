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


def _scripts(lines):
    """(line, text) of every line that runs as a script: run: and the github-script script:."""
    block = None
    for number, indent, content in lines:
        if block is not None and indent > block:
            yield number, content
            continue
        block = None
        found = re.match(r"(-\s*)?(?:run|script)\s*:\s*(.*)", content)
        if found:
            value = found.group(2)
            if re.fullmatch(r"[|>][+-]?\d*", value):
                block = indent + len(found.group(1) or "")
            elif value:
                yield number, value


# text that anyone opening an issue or pull request can choose
OUTSIDE = re.compile(r"\$\{\{[^}]*(?:github\.head_ref|github\.event\.[\w.*\[\]]*"
                     r"(?:title|body|head\.ref|head\.label|message|email|author\.name|page_name))\b")


@rule
def injection(lines):
    for number, text in _scripts(lines):
        if OUTSIDE.search(text):
            yield (number, "alta", "Texto escrito por qualquer pessoa entra no comando (injeção)",
                   "Passe por env: e use a variável entre aspas no comando")


@rule
def privileged_checkout(lines):
    if not any(re.search(r"\bpull_request_target\b", content) for _, _, content in lines):
        return
    for number, _, content in lines:
        if re.match(r"(?:ref|repository)\s*:.*(?:pull_request\.head\.|github\.head_ref|refs/pull/)", content):
            yield (number, "alta", "pull_request_target baixa o código de quem mandou o pedido, com as senhas à mão",
                   "Use pull_request, ou não baixe o código de fora nesta automação")


@rule
def download_and_run(lines):
    for number, text in _scripts(lines):
        if re.search(r"(?:curl|wget)\b[^|]*\|\s*(?:sudo\s+)?(?:ba|z)?sh\b|\b(?:iwr|irm|Invoke-WebRequest|Invoke-RestMethod)\b[^|]*\|\s*(?:iex|Invoke-Expression)\b", text, re.I):
            yield (number, "média", "Baixa da internet e roda sem conferir",
                   "Baixe uma versão fixa, confira o hash e só depois rode")


@rule
def own_machine(lines):
    if not any(re.search(r"\bpull_request(?:_target)?\b", content) for _, _, content in lines):
        return
    for number, _, content in lines:
        if re.match(r"runs-on\s*:.*\bself-hosted\b", content):
            yield (number, "média", "Pedido de fora pode rodar código na sua própria máquina (self-hosted)",
                   "Use máquina do GitHub para pedidos, ou exija aprovação antes")


@rule
def time_limit(lines):
    inside, child, job = False, None, None
    jobs = []
    for number, indent, content in lines:
        if indent == 0:
            inside = re.match(r"jobs\s*:", content) is not None
        elif inside:
            child = child or indent
            if indent == child:
                job = {"line": number, "keys": set(), "indent": None}
                jobs.append(job)
            elif job:
                job["indent"] = job["indent"] or indent
                if indent == job["indent"]:
                    job["keys"].add(content.partition(":")[0].strip())
    for job in jobs:
        if "runs-on" in job["keys"] and "timeout-minutes" not in job["keys"]:
            yield (job["line"], "baixa", "Tarefa sem limite de tempo: travada, roda até 6 horas",
                   "Acrescente timeout-minutes: 15 (ou o que ela precisa)")


@rule
def old_commands(lines):
    for number, _, content in lines:
        if re.search(r"ACTIONS_ALLOW_UNSECURE_COMMANDS\s*:\s*['\"]?true", content):
            yield number, "média", "Comandos antigos e inseguros foram religados", "Tire a linha e use $GITHUB_ENV"
    for number, text in _scripts(lines):
        if re.search(r"::(?:set-output|save-state)\b", text):
            yield number, "baixa", "Comando aposentado pelo GitHub (set-output ou save-state)", 'Use >> "$GITHUB_OUTPUT" ou "$GITHUB_STATE"'
