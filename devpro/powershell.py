"""Fixed rules for PowerShell. The script is never run: the syntax check only asks PowerShell to read it."""
import base64
import re
import shutil
import subprocess


TOKEN = re.compile(r"""(?P<text>@"[ \t]*\r?\n.*?\r?\n"@|@'[ \t]*\r?\n.*?\r?\n'@|"(?:`.|""|[^"`])*"|'(?:''|[^'])*')|(?P<note><\#.*?\#>|(?<![^\s;(){}|])\#[^\n]*)""", re.S)
RULES = []


def rule(function):
    RULES.append(function)
    return function


def _blank(text):
    return "\n" * text.count("\n")


def clean(text):
    """(code without comments, the same code with empty texts and "#" for comments), with the same line numbers."""
    code = TOKEN.sub(lambda m: m.group("text") or _blank(m.group()), text)
    bare = TOKEN.sub(lambda m: '"' + _blank(m.group()) + '"' if m.group("text") else "#" + _blank(m.group()), text)
    return code, bare


def _line(code, position):
    return code.count("\n", 0, position) + 1


def rules(text):
    """(line, severity, problem, fix) of a PowerShell file."""
    code, bare = clean(text)
    for check in RULES:
        yield from check(code, bare)
    yield from syntax(text)


RUN_TEXT = re.compile(r"(?i)(?<![\w.$-])(?:invoke-expression|iex)(?![\w-])")
DOWNLOAD = re.compile(r"(?i)\b(?:irm|iwr|invoke-webrequest|invoke-restmethod|curl|wget)\b|\.download(?:string|data)\s*\(")


@rule
def run_text(code, bare):
    lines = code.splitlines()
    for found in RUN_TEXT.finditer(bare):
        line = _line(bare, found.start())
        if DOWNLOAD.search(lines[line - 1]):
            yield line, "alta", "Baixa da internet e executa na hora", "Salve o arquivo, confira o conteúdo e só então rode"
        else:
            yield line, "alta", "Invoke-Expression roda texto como código", "Chame o comando direto, ou use & com a lista de argumentos"


CERTIFICATE = re.compile(r"(?i)ServerCertificateValidationCallback[^\n]*\$true|(?<![\w-])-SkipCertificateCheck\b")


@rule
def certificate(code, bare):
    for found in CERTIFICATE.finditer(code):
        yield _line(code, found.start()), "alta", "Conferência do certificado desligada", "Tire essa opção"


DELETE = re.compile(r"(?i)(?<![\w-])(?:remove-item|rm|rmdir|del|ri|rd)(?![\w-])[^\n|;]*")
FROM_VARIABLE = re.compile(r"""(?:^|\s)["']?\$(?:\{)?(?!env:|PSScriptRoot\b|HOME\b)([A-Za-z_]\w*)\}?["']?(?:[\\/]|\s*\+\s*["'][\\/])""")


@rule
def delete(code, bare):
    for found in DELETE.finditer(code):
        command = found.group()
        if not re.search(r"(?i)(?<![\w-])-r(?:ecurse)?\b", command):
            continue
        target = FROM_VARIABLE.search(command)
        if not target:
            continue
        name = re.escape(target.group(1))
        # an empty variable turns "$dir\*" into "\*": the whole drive
        guard = rf"(?i)(?:IsNullOrEmpty|IsNullOrWhiteSpace)\(\s*\${name}\b|if\s*\(\s*(?:-not\s+|!\s*)?\${name}\b|\[Parameter\([^\]]*Mandatory[^\]]*\][^$]{{0,80}}\${name}\b"
        if not re.search(guard, code):
            yield (_line(code, found.start()), "alta", "Apaga pastas a partir de uma variável sem conferir se está vazia",
                   "Antes, confira: if (-not $pasta) { return }")


ENDLESS = re.compile(r"(?i)\bwhile\s*\(\s*(?:\$true|1)\s*\)\s*\{|\bfor\s*\(\s*;\s*;\s*\)\s*\{")


def _block(bare, start):
    depth = 0
    for position in range(start, len(bare)):
        depth += {"{": 1, "}": -1}.get(bare[position], 0)
        if depth == 0:
            return bare[start:position + 1]
    return bare[start:]


@rule
def endless(code, bare):
    for found in ENDLESS.finditer(bare):
        if not re.search(r"(?i)\b(?:break|return|exit|throw)\b", _block(bare, found.end() - 1)):
            yield (_line(bare, found.start()), "média", "Laço sem saída: pode travar o computador",
                   "Defina quando parar (break, return) ou um número máximo de voltas")


RELAUNCH = re.compile(r"(?i)(?<![\w-])(?:start-process|saps)(?![\w-])[^\n]*(?:\$PSCommandPath|\$MyInvocation\.MyCommand)")
GUARD = re.compile(r"(?i)IsInRole|\$(?:elevado|elevated|relancado|relaunched|norelaunch)\b")


@rule
def relaunch(code, bare):
    if not GUARD.search(code):
        for found in RELAUNCH.finditer(code):
            yield (_line(code, found.start()), "alta", "O script reabre a si mesmo sem trava: pode abrir sem parar",
                   "Só reabra depois de conferir (IsInRole) e passe um sinal para não reabrir de novo")


EMPTY_CATCH = re.compile(r"(?i)\bcatch\b(?:\s*\[[^\]]+\])*\s*\{\s*\}")


@rule
def empty_catch(code, bare):
    # in `bare` a comment is left as '#': a catch that explains itself is not empty
    for found in EMPTY_CATCH.finditer(bare):
        yield _line(bare, found.start()), "baixa", "catch vazio esconde o erro", "Mostre ou registre o erro, ou explique num comentário"


# ParseInput only reads; "using module", "using assembly" and DSC would load other files
LOADS = re.compile(r"(?im)^\s*(?:using\s+(?:module|assembly)\b|configuration\s+\w)")
# a template: a line that is only __NAME__ is filled in later
TEMPLATE = re.compile(r"(?m)^\s*__[A-Z_]+__\s*$")
PARSE = ("$s=[Text.Encoding]::UTF8.GetString([Convert]::FromBase64String([Console]::In.ReadToEnd()));$t=$null;$e=$null;"
         "[void][System.Management.Automation.Language.Parser]::ParseInput($s,[ref]$t,[ref]$e);"
         "if($e){$e[0].Extent.StartLineNumber}")


def shell():
    return shutil.which("pwsh") or shutil.which("powershell")


def syntax(text):
    program = shell()
    if not program or LOADS.search(text) or TEMPLATE.search(text):
        return
    try:
        done = subprocess.run([program, "-NoProfile", "-NonInteractive", "-Command", PARSE],
                              input=base64.b64encode(text.encode("utf-8")).decode("ascii"),
                              capture_output=True, encoding="utf-8", errors="replace", timeout=60)
    except (OSError, subprocess.TimeoutExpired):
        return
    line = done.stdout.strip()
    if line.isdigit():
        yield int(line), "média", "O PowerShell não conseguiu ler o arquivo (erro de escrita ou versão mais nova)", "Rode o arquivo e corrija a linha"
