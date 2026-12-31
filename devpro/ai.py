"""Risks of programs that use an AI model: what goes into it, what comes out and how it is loaded."""
import ast
import re

from devpro.parsed import parse

OUTSIDE = re.compile(r"(?i)^(request|req|user\w*|input\w*|query\w*|question\w*|body|form|params|comment\w*)$")


def _name(node):
    if isinstance(node, ast.Attribute):
        return f"{_name(node.value)}.{node.attr}"
    return node.id if isinstance(node, ast.Name) else ""


def _from_outside(node):
    """A text assembled with something that came from the person using the program."""
    if not isinstance(node, (ast.JoinedStr, ast.BinOp)) and not (
            isinstance(node, ast.Call) and _name(node.func).endswith(".format")):
        return False
    return any(isinstance(part, ast.Name) and OUTSIDE.match(part.id) for part in ast.walk(node))


PROMPT = ("média", "Texto do usuário entra nas instruções do modelo (injeção de comando na IA)",
          "Deixe as instruções fixas e mande o texto do usuário só na mensagem dele")
JS_PROMPT = re.compile(r"""(?:\bsystem(?:Prompt|Instruction)?\s*[:=]|role\s*:\s*["']system["']\s*,\s*content\s*:)[^\n]*"""
                       r"""(?:\$\{|["'`]\s*\+\s*)\s*(?:req\b|request\b|user\w*|input\w*|question\w*|query\w*|body\b)""")


def prompt_python(text):
    if not re.search(r"(?i)system|instructions", text):
        return
    for node in parse(text)[1]:
        values = []
        if isinstance(node, ast.keyword) and node.arg in ("system", "system_instruction", "system_prompt", "instructions"):
            values = [node.value]
        elif isinstance(node, ast.Assign) and any(re.search(r"(?i)system.?(prompt|message|instruction)", _name(t)) for t in node.targets):
            values = [node.value]
        elif isinstance(node, ast.Dict):
            pairs = {getattr(k, "value", None): v for k, v in zip(node.keys, node.values)}
            if getattr(pairs.get("role"), "value", None) == "system":
                values = [pairs.get("content")]
        for value in values:
            if value is not None and _from_outside(value):
                yield (value.lineno, *PROMPT)


def prompt_js(text):
    for number, line in enumerate(text.splitlines(), 1):
        if len(line) <= 2000 and JS_PROMPT.search(line):
            yield (number, *PROMPT)


MODEL = re.compile(r"(?i)(messages\.(create|stream)|completions\.create|responses\.create|generate_content"
                   r"|\b\w*(llm|model|chain)\w*\.(invoke|run|predict|generate|complete))$")
OUTPUT = "Resposta da IA usada sem conferência"
OUTPUT_FIX = "Trate a resposta como texto de fora: não rode, use parâmetros no banco e mostre como texto"


def _sink(call):
    name = _name(call.func)
    last = name.rsplit(".", 1)[-1]
    if name in ("eval", "exec", "os.system") or name.startswith("subprocess."):
        return "rodada como comando ou código"
    if last in ("execute", "executescript"):
        return "usada na consulta ao banco"
    if last in ("Markup", "render_template_string", "mark_safe", "HTMLResponse"):
        return "mostrada como HTML"
    return None


def _walk_own(function):
    """Nodes of one function, without the functions written inside it."""
    stack = list(function.body)
    while stack:
        node = stack.pop()
        if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            yield node
            stack += ast.iter_child_nodes(node)


def output_python(text):
    if not re.search(r"(?i)messages|completions|responses|generate_content|llm|model|chain", text):
        return
    tree, every = parse(text)
    if not tree:
        return
    scopes = [tree] + [n for n in every if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))]
    for scope in scopes:
        nodes = sorted((n for n in _walk_own(scope) if isinstance(n, (ast.Assign, ast.Call))),
                       key=lambda n: (n.lineno, n.col_offset))
        answers = set()
        for node in nodes:
            if isinstance(node, ast.Assign):
                used = {p.id for p in ast.walk(node.value) if isinstance(p, ast.Name)}
                asked = any(isinstance(p, ast.Call) and MODEL.search(_name(p.func)) for p in ast.walk(node.value))
                if asked or used & answers:
                    answers.update(t.id for t in node.targets if isinstance(t, ast.Name))
            elif (where := _sink(node)) and node.args:
                if any(isinstance(p, ast.Name) and p.id in answers for p in ast.walk(node.args[0])):
                    yield node.lineno, "alta", f"{OUTPUT}: {where}", OUTPUT_FIX


JS_ASK = re.compile(r"(?:const|let|var)\s+(\w+)\s*=\s*(?:await\s+)?[\w.]*(?:messages\.create|completions\.create"
                    r"|responses\.create|generateContent|generateText)\s*\(")
JS_COPY = re.compile(r"(?:const|let|var)\s+(\w+)\s*=\s*([\w.?\[\]]+)")
JS_SINK = re.compile(r"(?:\.(?:inner|outer)HTML\s*\+?=|\beval\s*\(|\bnew Function\s*\(|\.(?:query|exec|execSync)\s*\(|dangerouslySetInnerHTML)(.*)")


def output_js(text):
    answers = set()
    for number, line in enumerate(text.splitlines(), 1):
        if len(line) > 2000:
            continue
        if asked := JS_ASK.search(line):
            answers.add(asked.group(1))
        elif (copy := JS_COPY.search(line)) and re.split(r"[.?\[]", copy.group(2))[0] in answers:
            answers.add(copy.group(1))
        sink = JS_SINK.search(line)
        if sink and any(re.search(rf"\b{name}\b", sink.group(1)) for name in answers):
            yield number, "alta", OUTPUT, OUTPUT_FIX


def load_python(text):
    if "load" not in text and "trust_remote_code" not in text:
        return
    for node in parse(text)[1]:
        if not isinstance(node, ast.Call):
            continue
        name = _name(node.func)
        keys = {k.arg: getattr(k.value, "value", k.value) for k in node.keywords}
        if keys.get("trust_remote_code") is True:
            yield node.lineno, "alta", "Modelo baixado pode rodar código próprio (trust_remote_code=True)", "Tire a opção, ou fixe a versão e leia o código do modelo"
        if name == "torch.load" and keys.get("weights_only") is not True:
            yield node.lineno, "média", "torch.load pode rodar código escondido no arquivo do modelo", "Use weights_only=True ou o formato safetensors"
        if name == "joblib.load":
            yield node.lineno, "média", "joblib.load pode rodar código escondido no arquivo", "Só carregue arquivo que você mesmo gravou"
        if name in ("np.load", "numpy.load") and keys.get("allow_pickle") is True:
            yield node.lineno, "média", "numpy.load com allow_pickle=True pode rodar código", "Tire o allow_pickle=True"
        if name.endswith("load_model") and keys.get("safe_mode") is False:
            yield node.lineno, "alta", "Modelo carregado com safe_mode=False", "Tire essa opção"
