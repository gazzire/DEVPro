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


ROUTE = re.compile(r"\bregister_rest_route\s*\(")
OPEN = re.compile(r"""["']permission_callback["']\s*=>\s*["']__return_true["']""")
WRITING = re.compile(r"\b(?:POST|PUT|PATCH|DELETE|CREATABLE|EDITABLE|DELETABLE|ALLMETHODS)\b")
AJAX = re.compile(r"""\badd_action\s*\(\s*["']wp_ajax_(?!nopriv_)""")
ALLOWED = re.compile(r"(?i)current_user_can|\w*(?:_can_|pode|checar|permiss|authori[sz]|autoriz)\w*\s*\(")


def _call_text(code, start):
    """From the opening parenthesis to the one that closes it."""
    depth = 0
    for position in range(start, len(code)):
        depth += {"(": 1, ")": -1}.get(code[position], 0)
        if depth == 0:
            return code[start:position + 1]
    return code[start:]


@rule
def permission(code):
    for found in ROUTE.finditer(code):
        call = _call_text(code, found.end() - 1)
        line = _line(code, found.start())
        if re.search(r"""["']callback["']""", call) and "permission_callback" not in call:
            yield line, "alta", "Rota REST sem permission_callback", "Defina quem pode chamar, com current_user_can()"
        elif OPEN.search(call) and WRITING.search(call):
            yield (line, "média", "Rota REST que grava está aberta a qualquer pessoa (__return_true)",
                   "Se não for pública de propósito, confira com current_user_can()")
    if not ALLOWED.search(code):
        for found in AJAX.finditer(code):
            yield (_line(code, found.start()), "média", "Ação AJAX: não achei conferência de permissão neste arquivo",
                   "Chame current_user_can() dentro da função")


MOVE = re.compile(r"(?<!function )(?<!->)(?<!::)\bmove_uploaded_file\s*\(")
TYPE_CHECK = re.compile(r"\b(?:wp_check_filetype\w*|finfo_\w+|mime_content_type|getimagesize|exif_imagetype|pathinfo)\s*\(|\bnew\s+finfo\b")


@rule
def upload(code):
    if not TYPE_CHECK.search(code):
        for found in MOVE.finditer(code):
            yield (_line(code, found.start()), "alta", "Arquivo enviado é salvo sem conferir o tipo",
                   "Use wp_handle_upload(), ou aceite só as extensões de uma lista")
