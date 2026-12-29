"""Fixed rules for PHP and WordPress. Line based or file based, nothing is run."""
import re


COMMENT = re.compile(r"""("(?:\\.|[^"\\])*"|'(?:\\.|[^'\\])*')|/\*.*?\*/|(?://|\#(?!\[))[^\n]*""", re.S)
RULES = []


def rule(function):
    RULES.append(function)
    return function


def clean(text):
    """The code without comments, with the same line numbers."""
    return COMMENT.sub(lambda m: m.group(1) or "\n" * m.group().count("\n"), text)


def _line(code, position):
    return code.count("\n", 0, position) + 1


def rules(text):
    """(line, severity, problem, fix) of a PHP file."""
    code = clean(text)
    for check in RULES:
        yield from check(code)


# a table name may be a variable; a value may not
SQL = re.compile(r"""(?i)["']\s*(?:select\s(?=[^;]{0,300}?\bfrom\b)|insert\s+into\b|replace\s+into\b|update\s+\S+\s+set\b|delete\s+from\b)""")
VALUE = re.compile(r"""(?i)(?:=|<|>|\blike\b|\bin\s*\(|\bvalues\s*\(|\blimit\b|\border\s+by\b)\s*['"%]{0,2}\s*"""
                   r"""(?:\.\s*\$(?!wpdb->)\w|\{?(?<!\\)\$(?!wpdb->)[\w{])""")


@rule
def sql(code):
    for found in SQL.finditer(code):
        if re.search(r"prepare\s*\(\s*$", code[:found.start()][-80:]):
            continue
        # up to the end of this argument, so later code is not read as part of the query
        statement = re.split(r""";|["']\s*,|["']\s*\)""", code[found.start():found.start() + 600], maxsplit=1)[0]
        if VALUE.search(statement):
            yield (_line(code, found.start()), "alta", "Consulta ao banco montada juntando texto (injeção de SQL)",
                   "Use $wpdb->prepare() ou consultas com parâmetros (PDO)")


OUTPUT = re.compile(r"(?:\becho\b|\bprint\b|<\?=)([^;\n]*?)(?=;|\?>|$)", re.M)
CLEANED = re.compile(r"\b(?:esc_\w+|htmlspecialchars|htmlentities|intval|absint|floatval|sanitize_url|wp_kses\w*|urlencode|rawurlencode|count|isset|empty)"
                     r"\s*\((?:[^()]|\((?:[^()]|\([^()]*\))*\))*\)|\(\s*(?:int|float|bool)\s*\)\s*\$_\w+(?:\[[^\]]*\])*")
OUTSIDE = re.compile(r"""\$_(?:GET|POST|REQUEST|COOKIE)\b|\$_SERVER\s*\[\s*["'](?:PHP_SELF|REQUEST_URI|QUERY_STRING|HTTP_\w+)""")


@rule
def xss(code):
    for found in OUTPUT.finditer(code):
        if OUTSIDE.search(CLEANED.sub("", found.group(1))):
            yield (_line(code, found.start()), "alta", "Dado de fora mostrado na página sem limpar (XSS)",
                   "Limpe na saída: esc_html(), esc_attr() ou htmlspecialchars()")


INPUT = re.compile(r"\$_(?:POST|REQUEST)\b")
WRITES = re.compile(r"(?i)\b(?:update_option|delete_option|update_post_meta|update_user_meta|wp_insert_post|wp_update_post|wp_delete_post)\s*\("
                    r"|\$wpdb->(?:insert|update|delete|replace)\s*\(|\binsert\s+into\b|\bdelete\s+from\b|\bupdate\s+\S+\s+set\b")
NONCE = re.compile(r"(?i)nonce|check_admin_referer|check_ajax_referer|csrf|register_rest_route|\w*(?:checar|guard)\w*\s*\(")


@rule
def csrf(code):
    found = INPUT.search(code)
    if found and WRITES.search(code) and not NONCE.search(code):
        yield (_line(code, found.start()), "média", "Grava dados do formulário e não achei conferência de origem neste arquivo (CSRF)",
               "Crie com wp_nonce_field() e confira com check_admin_referer()")
