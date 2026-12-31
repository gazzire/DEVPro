"""Fixed rules for Java and the Android manifest. Nothing is compiled or run."""
import re


TOKEN = re.compile(r'''(?P<text>""".*?"""|"(?:\\.|[^"\\\n])*"|'(?:\\.|[^'\\\n])*')|(?P<note>/\*.*?\*/|//[^\n]*)''', re.S)
RULES = []


def rule(function):
    RULES.append(function)
    return function


def clean(text):
    """(code without comments, the same code with empty texts and "~" for comments), with the same line numbers."""
    code = TOKEN.sub(lambda m: m.group("text") or "\n" * m.group().count("\n"), text)
    bare = TOKEN.sub(lambda m: '""' + "\n" * m.group().count("\n") if m.group("text") else "~" + "\n" * m.group().count("\n"), text)
    return code, bare


def _line(code, position):
    return code.count("\n", 0, position) + 1


def rules(text):
    """(line, severity, problem, fix) of a Java file."""
    code, bare = clean(text)
    for check in RULES:
        yield from check(code, bare)


SQL_CALL = re.compile(r"\b(?:executeQuery|executeUpdate|execute|rawQuery|execSQL|prepareStatement|createQuery|createNativeQuery)\s*\(")
SQL_WORDS = re.compile(r'(?i)"\s*(?:select\s[^;]*?\bfrom\b|insert\s+into\b|update\s+\S+\s+set\b|delete\s+from\b)')
# a name in CAPITALS is a constant written by the programmer (table or column)
JOINED = re.compile(r'"\s*\+\s*(?!(?:\w+\.)*[A-Z][A-Z0-9_]*\b(?!\s*[.(]))[A-Za-z_(]')


@rule
def sql(code, bare):
    for found in SQL_WORDS.finditer(code):
        statement = code[found.start():found.start() + 600].split(";", 1)[0]
        if JOINED.search(statement):
            yield (_line(code, found.start()), "alta", "Consulta ao banco montada juntando texto (injeção de SQL)",
                   "Use '?' e passe os valores: PreparedStatement ou rawQuery(sql, args)")


ANY_CERTIFICATE = re.compile(r"""checkServerTrusted\s*\([^)]*\)\s*(?:throws\s+[\w.,\s]+)?\{[\s~]*\}"""
                             r"""|\bverify\s*\([^)]*\bSSLSession\b[^)]*\)\s*\{[\s~]*return\s+true\s*;"""
                             r"""|setHostnameVerifier\s*\(\s*\([^)]*\)\s*->\s*true"""
                             r"""|\bALLOW_ALL_HOSTNAME_VERIFIER\b|\bNoopHostnameVerifier\b"""
                             r"""|onReceivedSslError\s*\([^)]*\)\s*\{[^}]*\.proceed\s*\(""")


@rule
def certificate(code, bare):
    for found in ANY_CERTIFICATE.finditer(bare):
        yield _line(bare, found.start()), "alta", "Qualquer certificado é aceito (conexão pode ser interceptada)", "Tire esse código e use a conferência padrão"


SIMPLE = [
    (re.compile(r"\bsetAllow(?:UniversalAccess|FileAccess)FromFileURLs\s*\(\s*true"), "alta",
     "WebView deixa página local ler outros arquivos", "Deixe false"),
    (re.compile(r"\baddJavascriptInterface\s*\("), "média",
     "Página da WebView pode chamar código do aplicativo", "Carregue só páginas suas e exponha o mínimo"),
    (re.compile(r'MessageDigest\.getInstance\s*\(\s*"(?i:md5|sha-?1)"'), "média",
     "MD5 e SHA-1 são fracos para segurança", "Use SHA-256; para senha, PBKDF2 ou bcrypt"),
    (re.compile(r'Cipher\.getInstance\s*\(\s*"(?:DES(?:ede)?\b|AES"|AES/ECB)'), "média",
     "Criptografia fraca (DES ou modo ECB)", 'Use "AES/GCM/NoPadding"'),
]


@rule
def simple(code, bare):
    for pattern, severity, problem, fix in SIMPLE:
        for found in pattern.finditer(code):
            yield _line(code, found.start()), severity, problem, fix


COMMAND = re.compile(r'(?:\.exec\s*\(|new\s+ProcessBuilder\s*\()[^;]*?"\s*\+\s*[A-Za-z_]')


@rule
def command(code, bare):
    for found in COMMAND.finditer(code):
        if "Runtime" in code or "ProcessBuilder" in found.group():
            yield _line(code, found.start()), "alta", "Comando do sistema montado juntando texto", "Passe cada parte separada, sem montar um texto só"


EMPTY_CATCH = re.compile(r"\bcatch\s*\(\s*[\w.|\s]+?\s+(\w+)\s*\)\s*\{\s*\}")


@rule
def empty_catch(code, bare):
    for found in EMPTY_CATCH.finditer(bare):
        if not re.match(r"(?i)ignor|expected|unused", found.group(1)):
            yield _line(bare, found.start()), "baixa", "catch vazio esconde o erro", "Registre o erro, ou explique num comentário"


XML_NOTE = re.compile(r"<!--.*?-->", re.S)
COMPONENT = re.compile(r"<(?:service|receiver|provider)\b[^>]*>", re.S)


def manifest_rules(text):
    """(line, severity, problem, fix) of an AndroidManifest.xml; other XML files give nothing."""
    code = XML_NOTE.sub(lambda m: "\n" * m.group().count("\n"), text)
    if "<manifest" not in code or "schemas.android.com" not in code:
        return
    for pattern, severity, problem, fix in (
            (r'android:debuggable\s*=\s*"true"', "alta", "Aplicativo publicado aceitaria depuração (debuggable)", "Tire essa linha"),
            (r'android:usesCleartextTraffic\s*=\s*"true"', "média", "Permite conexão sem criptografia (HTTP)", "Use HTTPS, ou libere só o endereço necessário")):
        for found in re.finditer(pattern, code):
            yield _line(code, found.start()), severity, problem, fix
    for found in COMPONENT.finditer(code):
        tag = found.group()
        # system events need exported="true" and carry an intent-filter
        if re.search(r'exported\s*=\s*"true"', tag) and "permission" not in tag:
            end = code.find("</", found.end())
            if tag.endswith("/>") or "<intent-filter" not in code[found.end():end if end > 0 else len(code)]:
                yield (_line(code, found.start()), "média", "Parte do aplicativo aberta a outros aplicativos sem permissão",
                       'Use exported="false" ou exija uma permissão')
