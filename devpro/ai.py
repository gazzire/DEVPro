"""Risks of programs that use an AI model: what goes into it, what comes out and how it is loaded."""
import ast
import re

OUTSIDE = re.compile(r"(?i)^(request|req|user\w*|input\w*|query\w*|question\w*|body|form|params|comment\w*)$")


def _tree(text):
    try:
        return ast.parse(text)
    except SyntaxError:
        return None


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
    tree = _tree(text)
    for node in ast.walk(tree) if tree else ():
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
