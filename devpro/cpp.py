"""Passwords written in Arduino, ESP32 and C++ code, in the forms the general rule does not see."""
import re

SECRET_NAME = r"\w*(?:PASS|PWD|PSK|SENHA|SECRET|TOKEN|API_?KEY)\w*"
TEXT = r"""(?!YOUR|SEU|<|\*)[^"]{6,}"""
RULES = [
    re.compile(r"""\bWiFi(?:Multi)?\.(?:begin|addAP|softAP)\s*\(\s*[^,()]+,\s*\"""" + TEXT + '"'),
    re.compile(r"(?i)^\s*#\s*define\s+" + SECRET_NAME + r'\s+"' + TEXT + '"'),
    re.compile(r"(?i)\bchar\b[\s*]*" + SECRET_NAME + r"""\s*(?:\[[^\]]*\])?\s*=\s*\"""" + TEXT + '"'),
]


def rules(text):
    for number, line in enumerate(text.splitlines(), 1):
        if not line.lstrip().startswith(("//", "*", "/*")) and any(rule.search(line) for rule in RULES):
            yield number, "média", "Senha ou chave escrita no código", "Mova para um arquivo como segredos.h, fora do git"
