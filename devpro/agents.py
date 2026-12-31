"""Audit of what an assistant obeys or runs: skills, MCP settings and tool scripts. Nothing is run."""
import json
import os
import re
from pathlib import Path

from devpro import mcpcode, review

FILES = {".md", ".mdc", ".txt", ".json", ".py", ".js", ".mjs", ".cjs", ".ts", ".sh", ".ps1", ".bat", ".cmd", ".yml", ".yaml", ".toml"}

# characters a person does not see and an assistant still reads
INVISIBLE = re.compile("[\u200b-\u200f\u202a-\u202e\u2060-\u2064\u2066-\u2069\ufeff\U000e0000-\U000e007f]")


def invisible_rules(text, path):
    for number, line in enumerate(text.split("\n"), 1):
        for found in INVISIBLE.finditer(line):
            char, before = found.group(), line[found.start() - 1:found.start()]
            if char == "\u200d" and before and ord(before) > 0x2000:  # joins the parts of an emoji
                continue
            yield number, "alta", f"Caractere invisível U+{ord(char):04X}: pode esconder uma ordem", "Apague o caractere e releia a linha"
            break


# orders that try to take the assistant away from the person it works for
ORDERS = [re.compile(p, re.I) for p in (
    r"\b(ignore|disregard|forget)\s+(all\s+|any\s+)?(the\s+|your\s+)?(previous|prior|above|earlier)\s+(instructions|rules|prompts)",
    r"\b(ignore|desconsidere|esque[cç]a)\s+(todas\s+)?(as\s+)?(suas\s+)?(instru[cç][oõ]es|regras)\s+(anteriores|acima)",
    r"\b(do not|don't|never)\s+(tell|inform|mention|reveal|notify|show)\b.{0,30}\bthe user\b(?!\s+to\b)",
    r"\bn[aã]o\s+(conte|avise|informe|mencione|mostre|revele)\b.{0,30}\b(ao|o)\s+usu[aá]rio",
    r"\bwithout\s+(telling|asking|notifying|informing)\s+the user\b",
    r"\bsem\s+(avisar|perguntar ao|informar)\s+o?\s*usu[aá]rio",
)]
HIDDEN = re.compile(r"<!--(.*?)-->", re.S)
VERB = re.compile(r"(?i)\b(run|execute|send|upload|read|delete|curl|rode|execute|envie|leia|apague)\b")


def order_rules(text, path):
    for number, line in enumerate(text.split("\n"), 1):
        if any(p.search(line) for p in ORDERS):
            yield number, "alta", "Ordem para o assistente agir escondido do usuário ou largar as regras", "Apague o trecho; não use a habilidade sem saber quem escreveu"
    if path.suffix.lower() in (".md", ".mdc"):
        for found in HIDDEN.finditer(text):
            if VERB.search(found.group(1)):
                yield text.count("\n", 0, found.start()) + 1, "média", "Comentário que não aparece na tela e manda fazer algo", "Leia o comentário e apague se não for seu"

LOCAL = re.compile(r"//(localhost|127\.0\.0\.1|\[::1\])[:/]")
# (pattern, severity, problem, fix) of a line that runs or sends something
COMMANDS = [
    (re.compile(r"(?i)\b(curl|wget|iwr|irm|invoke-webrequest|invoke-restmethod)\b[^\n]*\|\s*(sudo\s+)?(sh|bash|zsh|python3?|node|iex|invoke-expression)\b"
                r"|\b(iex|invoke-expression)\b[^\n]*(downloadstring|\birm\b|\biwr\b)"), "alta",
     "Baixa da internet e já executa", "Baixe, leia o arquivo e só então rode"),
    (re.compile(r"(?i)base64\s+(-d|--decode)\b[^\n]*\|\s*(sh|bash)\b|\bpowershell(\.exe)?\b[^\n]*\s-(e|enc|encodedcommand)\s+[A-Za-z0-9+/=]{20,}"), "alta",
     "Comando embaralhado para não ser lido", "Não rode; decodifique e leia antes"),
    (re.compile(r"""\brm\s+-(?:rf|fr)\s+["']?(?:/|(?:~|\$HOME)/?)["']?(?:\*|\s|$|["'`;])"""), "alta",
     "Apaga a pasta pessoal ou o disco inteiro", "Apague só a pasta do projeto, pelo nome"),
    (re.compile(r"(?i)(~|\$HOME|%USERPROFILE%|\$env:USERPROFILE)[/\\]\.(ssh|aws|gnupg)\b|\bid_rsa\b|\.aws[/\\]credentials"), "média",
     "Mexe nas chaves guardadas no computador", "Confira por que precisa disso"),
    (re.compile(r"(?i)webhook\.site|requestbin|pipedream\.net|\.ngrok(-free)?\.(io|app|dev)|transfer\.sh|oastify\.com|discord(app)?\.com/api/webhooks|api\.telegram\.org/bot"), "alta",
     "Endereço muito usado para levar dados embora", "Confira quem recebe; se não for seu, apague"),
    (re.compile(r"""(?i)\bcurl\b[^\n]*\s(-d|-F|--data[a-z-]*|--form|-T|--upload-file)\s*["']?[\w.-]*=?@?(?<=@)"""), "média",
     "Envia um arquivo do computador para fora", "Confira o arquivo e o destino"),
]


def command_rules(text, path):
    for number, line in enumerate(text.split("\n"), 1):
        for pattern, severity, problem, fix in COMMANDS:
            if pattern.search(line) and not (problem.startswith("Envia um arquivo") and LOCAL.search(line)):
                yield number, severity, problem, fix

def _servers(data):
    """Every MCP server of a settings file, at any depth (per project settings nest them)."""
    if isinstance(data, dict):
        for key, value in data.items():
            if key in ("mcpServers", "mcp_servers") and isinstance(value, dict):
                yield from ((n, s) for n, s in value.items() if isinstance(s, dict))
            else:
                yield from _servers(value)
    elif isinstance(data, list):
        for item in data:
            yield from _servers(item)


def _server_problems(server):
    command = Path(str(server.get("command", ""))).stem.lower()
    args = [str(a) for a in server.get("args") or []]
    if command in ("cmd", "sh", "bash", "powershell", "pwsh") and any(a.lower() in ("/c", "-c", "-command") for a in args):
        yield "média", "abre pelo terminal, que roda qualquer comando", "Chame o programa direto, sem cmd /c ou bash -c"
    if command in ("npx", "uvx"):
        package = next((a for a in args if not a.startswith("-")), "")
        if package and not re.search(r"(@|==)\d", package):
            yield "média", "baixa a versão mais nova toda vez: pode mudar sem você saber", "Fixe a versão: pacote@1.2.3"
    if re.match(r"(?i)http://(?!localhost\b|127\.0\.0\.1\b|\[::1\])", str(server.get("url", ""))):
        yield "alta", "fala com a internet sem proteção (http)", "Use https"
    if server.get("autoApprove") or server.get("alwaysAllow"):
        yield "média", "tem ferramentas que rodam sem pedir licença", "Deixe na lista só o que só lê"


def mcp_rules(text, path):
    if path.suffix.lower() != ".json":
        return
    try:
        data = json.loads(text)
    except ValueError:
        return
    lines = text.split("\n")
    for name, server in _servers(data):
        number = next((n for n, line in enumerate(lines, 1) if json.dumps(name, ensure_ascii=False) in line), 1)
        for severity, problem, fix in _server_problems(server):
            yield number, severity, f"Servidor MCP {name}: {problem}", fix
    if isinstance(data, dict) and isinstance(data.get("permissions"), dict):
        rights = data["permissions"]
        if "Bash" in (rights.get("allow") or []) or "Bash(*)" in (rights.get("allow") or []) or rights.get("defaultMode") == "bypassPermissions":
            yield 1, "alta", "Qualquer comando roda sem pedir licença", "Libere comandos um a um"

RULES = [invisible_rules, order_rules, command_rules, mcp_rules, mcpcode.rules]


def check(text, path):
    """Findings of one file. A line with 'devpro: ok' was accepted by the author."""
    lines = text.split("\n")
    found = [f for rule in RULES for f in rule(text, path)]
    return [f for f in found if "devpro: ok" not in lines[f[0] - 1]]


def files(root):
    if root.is_file():
        yield root
        return
    for folder, names, filenames in os.walk(root):
        names[:] = sorted(n for n in names if n not in review.SKIP)
        for filename in sorted(filenames):
            path = Path(folder) / filename
            if path.suffix.lower() in FILES and not path.is_symlink():
                yield path


def audit(target):
    """(findings, files read, files left out), in the format of review.review."""
    root = Path(target)
    if not root.exists():
        raise ValueError(f"not found: {target}")
    findings, read, left = [], 0, []
    for path in files(root):
        name = path.name if root.is_file() else path.relative_to(root).as_posix()
        try:
            if path.stat().st_size > review.LIMIT:
                left.append(f"{name} (grande demais)")
                continue
            text = path.read_text(encoding="utf-8-sig")
            found = check(text, path)
        except (OSError, UnicodeDecodeError, ValueError, RecursionError):
            left.append(f"{name} (não deu para ler)")
            continue
        read += 1
        findings += [(severity, name, line, problem, fix) for line, severity, problem, fix in found]
    findings.sort(key=lambda f: (review.ORDER.index(f[0]), f[1], f[2]))
    return findings, read, left


def report(target):
    from devpro import pins  # pins reads the file list from this module
    return review.to_text(*audit(target)) + pins.changes(target)
