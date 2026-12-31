"""Compare the documentation (.md) with the files of the project. Nothing is run and nothing is downloaded."""
import ast
import json
import os
import re
import subprocess
import sys
from functools import lru_cache
from pathlib import Path
from urllib.parse import unquote

from devpro import review

FENCE = re.compile(r"^\s*(`{3,}|~{3,})(.*)$")
INLINE = re.compile(r"`([^`\n]+)`")
LINK = re.compile(r"""\[[^\]]*\]\(\s*<?([^)\s>]+)>?(?:\s+"[^"]*")?\s*\)""")
PATH = re.compile(r"^(?:\./)?[\w.\-]+(?:/[\w.\-]+)*(?:/|\.(?:py|js|mjs|cjs|ts|json|md|toml|yml|yaml|html|css|php|ps1|bat|sh|java|txt))$")


def lines(text):
    """(number, line, inside a code block). A block ends only at a fence like the one that opened it."""
    opened = ""
    for number, line in enumerate(text.splitlines(), 1):
        if fence := FENCE.match(line):
            mark, rest = fence.groups()
            if not opened and not (mark[0] == "`" and "`" in rest):
                opened = mark
                continue
            if opened and mark.startswith(opened) and not rest.strip():
                opened = ""
                continue
        yield number, line, bool(opened)


def tree(root):
    """Every file and folder of the project, as paths from its root."""
    found = set()
    for folder, names, filenames in os.walk(root):
        names[:] = [n for n in names if n not in review.SKIP]
        base = Path(folder).relative_to(root)
        found.update((base / n).as_posix() for n in names + filenames)
    return found


@lru_cache(maxsize=1)
def endings(known):
    """Every name a page may use for a file: the whole path or any of its endings."""
    found = set()
    for name in known:
        parts = name.split("/")
        found.update("/".join(parts[i:]) for i in range(len(parts)))
    return found


def link_rules(root, page, text, known):
    for number, line, inside in lines(text):
        if inside or "devpro: ok" in line:
            continue
        for target in LINK.findall(INLINE.sub("", line)):
            path = unquote(target.split("#")[0].split("?")[0])
            if not path or ":" in path:
                continue
            if path.startswith("/") and not (root / path.strip("/").split("/")[0]).exists():
                continue  # an address of another computer, not of the project
            goal = os.path.normpath(root / path.lstrip("/") if path.startswith("/") else page.parent / path)
            # a link that leaves the project (../../issues) belongs to the site that shows it
            if os.path.commonpath([goal, os.path.abspath(root)]) == os.path.abspath(root) and not os.path.exists(goal):
                yield number, "média", f"Link quebrado: {path}", "Corrija o endereço ou tire o link"


HEADING = re.compile(r"^ {0,3}#{1,6}\s+(.*?)\s*#*\s*$")
MARKED = re.compile(r"""\b(?:id|name)\s*=\s*["']([^"']+)["']""")


def anchors(text):
    """Section addresses of a page, the way GitHub builds them."""
    found, seen = {"top"}, {}
    for _, line, inside in lines(text):
        if inside:
            continue
        found.update(a.lower() for a in MARKED.findall(line))
        if heading := HEADING.match(line):
            title = re.sub(r"!?\[([^\]]*)\]\([^)]*\)", r"\1", heading.group(1))
            title = re.sub(r"<[^>]+>|[`*]", "", title)
            slug = re.sub(r"[^\w\- ]", "", title.lower()).replace(" ", "-")
            count = seen.get(slug, 0)
            seen[slug] = count + 1
            found.add(f"{slug}-{count}" if count else slug)
    return found


def anchor_rules(root, page, text, known):
    for number, line, inside in lines(text):
        if inside or "devpro: ok" in line:
            continue
        for target in LINK.findall(INLINE.sub("", line)):
            path, _, part = target.partition("#")
            if not part or ":" in path or path.startswith("/"):
                continue
            goal = page.parent / unquote(path.split("?")[0]) if path else page
            if goal.suffix.lower() != ".md" or not goal.is_file() or goal.stat().st_size > review.LIMIT:
                continue
            content = goal.read_text(encoding="utf-8-sig", errors="replace")
            if unquote(part).lower() not in anchors(content):
                yield number, "baixa", f"Link para seção que não existe: {target}", "Use o nome atual da seção"


def name_rules(root, page, text, known):
    found = endings(known)
    for number, line, inside in lines(text):
        if inside or "devpro: ok" in line:
            continue
        for word in INLINE.findall(LINK.sub("", line)):
            if "/" not in word or not PATH.match(word) or set(word.split("/")) & review.SKIP:
                continue
            name = word.removeprefix("./").rstrip("/")
            if name not in found and not (page.parent / name).exists():
                yield number, "baixa", f"Arquivo ou pasta citado que não existe: {word}", "Atualize o nome ou tire a citação"


TOOLS = {"pip", "pytest", "pipx", "build", "twine", "black", "ruff", "mypy", "coverage", "streamlit", "flask", "uvicorn", "django"}
# modules installed under another name
PACKAGES = {"bs4": "beautifulsoup4", "cv2": "opencv", "dateutil": "python-dateutil", "docx": "python-docx",
            "dotenv": "python-dotenv", "fitz": "pymupdf", "PIL": "pillow", "pptx": "python-pptx",
            "serial": "pyserial", "sklearn": "scikit-learn", "yaml": "pyyaml"}


def declared_library(top, needed):
    names = {top, top.replace("_", "-"), PACKAGES.get(top, top)}
    return any(name.lower() in needed for name in names)


PYTHON = re.compile(r"(?:^|[\s;&|])(?:python3?|py)\s+(?:-m\s+([A-Za-z_][\w.]*)|([\w.\\/\-]+\.py)\b)")
NODE = re.compile(r"(?:^|[\s;&|])node\s+([\w.\\/\-]+\.[cm]?js)\b")
NPM = re.compile(r"(?:^|[\s;&|])npm\s+run\s+([\w:.\-]+)")


def commands(text):
    """(number, command line): lines of code blocks and pieces of inline code."""
    for number, line, inside in lines(text):
        if "devpro: ok" not in line:
            for part in [line] if inside else INLINE.findall(line):
                yield number, part


def exists(page, found, path):
    """A file named in a command: an absolute path belongs to the reader's computer and is not judged."""
    path = path.replace("\\", "/")
    if re.match(r"[A-Za-z]:|/|~", path):
        return True
    name = path.removeprefix("./")
    return name in found or (page.parent / name).exists()


@lru_cache(maxsize=1)
def scripts(known, root):
    """Script names of every package.json, or None when they cannot be known: then npm run is not judged."""
    found, read, broken = set(), 0, 0
    for name in known:
        if name == "package.json" or name.endswith("/package.json"):
            try:
                found.update(json.loads((root / name).read_text(encoding="utf-8-sig")).get("scripts", {}))
                read += 1
            except (OSError, ValueError, AttributeError, TypeError):
                if name == "package.json":
                    return None
                broken += 1  # a broken example in a subfolder does not hide the other files
    return None if broken and not read else found


@lru_cache(maxsize=1)
def libraries(known, root):
    """Text of the files that declare libraries, to accept python -m of a dependency."""
    text = ""
    for name in known:
        if re.search(r"(^|/)(requirements[^/]*\.txt|pyproject\.toml|Pipfile|setup\.py)$", name):
            try:
                text += (root / name).read_text(encoding="utf-8", errors="replace").lower()
            except OSError:
                continue
    return text


def command_rules(root, page, text, known):
    npm, needed, found = scripts(known, root), libraries(known, root), endings(known)
    for number, command in commands(text):
        missing = []
        for module, script in PYTHON.findall(command):
            if script and not exists(page, found, script):
                missing.append(script)
            top = module.split(".")[0]
            if module and top not in sys.stdlib_module_names and top not in TOOLS and not declared_library(top, needed):
                path = module.replace(".", "/")
                if not exists(page, found, path + ".py") and not exists(page, found, path):
                    missing.append("-m " + module)
        missing += [script for script in NODE.findall(command) if not exists(page, found, script)]
        if npm is not None:
            missing += ["npm run " + name for name in NPM.findall(command) if name not in npm]
        for item in missing:
            yield number, "média", f"Comando citado que não existe no projeto: {item}", "Atualize o comando"


OPTION = re.compile(r"(?<![\w-])--[A-Za-z][\w-]*")
QUOTED = re.compile(r"""["'`](--[A-Za-z][\w-]*)""")


@lru_cache(maxsize=1)
def programs(known, root):
    """({option written in the code}, {option declared with argparse: (file, line)}).

    The first is None when a program was too big to read: then no option can be called unknown."""
    written, declared, left = {"--help", "--version"}, {}, False
    for name in sorted(known):
        suffix = Path(name).suffix
        if suffix not in (".py", ".js", ".mjs", ".cjs", ".ts") or re.search(r"(^|/)tests?(/|_)|\.test\.", name):
            continue
        try:
            if (root / name).stat().st_size > review.LIMIT:
                left = True
                continue
            text = (root / name).read_text(encoding="utf-8-sig")
            written.update(QUOTED.findall(text))
            nodes = ast.walk(ast.parse(text)) if suffix == ".py" else []
            for node in nodes:
                if not (isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and node.func.attr == "add_argument"):
                    continue
                hidden = any(k.arg == "help" and isinstance(k.value, ast.Attribute) and k.value.attr == "SUPPRESS" for k in node.keywords)
                for arg in node.args:
                    if not hidden and isinstance(arg, ast.Constant) and str(arg.value).startswith("--") and arg.value != "--version":
                        declared.setdefault(arg.value, (name, node.lineno))
        except (OSError, ValueError, SyntaxError, RecursionError):
            continue
    return None if left else written, declared


def local(page, found, part):
    """True when this piece of a command runs a program of the project."""
    for module, script in PYTHON.findall(part):
        path = script or module.replace(".", "/")
        if exists(page, found, path) if script else exists(page, found, path + ".py") or exists(page, found, path):
            return True
    return any(exists(page, found, script) for script in NODE.findall(part))


def option_rules(root, page, text, known):
    written, _ = programs(known, root)
    if written is None:
        return
    found = endings(known)
    for number, command in commands(text):
        for part in re.split(r"&&|\|\||[;|]", command):
            start = PYTHON.search(part) or NODE.search(part)
            if start and local(page, found, part):
                for option in OPTION.findall(part[start.end():]):
                    if option not in written:
                        yield number, "média", f"Opção citada que o programa não aceita: {option}", "Corrija o exemplo"


def silent(root, known, texts):
    """Options of the program that no page explains."""
    cited = set(OPTION.findall(texts))
    for option, (name, line) in programs(known, root)[1].items():
        if option not in cited:
            yield "baixa", name, line, f"Opção do programa sem explicação na documentação: {option}", "Explique a opção no LEIA-ME"


def section_rules(root, page, text, known):
    """A title written twice under the same parent, and a title with nothing under it."""
    seen, path, open_title = {}, [], None
    for number, line, inside in lines(text):
        heading = None if inside else HEADING.match(line)
        if not heading:
            if line.strip():
                open_title = None
            continue
        level = len(line.lstrip()) - len(line.lstrip().lstrip("#"))
        if open_title and level <= open_title[1]:
            yield open_title[0], "baixa", f"Seção vazia: {open_title[2]}", "Escreva o texto ou tire o título"
        title = heading.group(1)
        path = [p for p in path if p[0] < level]
        key = (tuple(p[1] for p in path), level, title.lower())
        if key in seen:
            yield number, "baixa", f"Título repetido: {title} (já na linha {seen[key]})", "Junte as duas partes ou mude o nome"
        seen.setdefault(key, number)
        path.append((level, title.lower()))
        open_title = None if "devpro: ok" in line else (number, level, title)
    if open_title:
        yield open_title[0], "baixa", f"Seção vazia: {open_title[2]}", "Escreva o texto ou tire o título"


RULES = [link_rules, anchor_rules, name_rules, command_rules, option_rules, section_rules]


def pages(root, failed=None):
    if root.is_file():
        yield root
        return
    for folder, names, filenames in os.walk(root, onerror=failed):
        names[:] = sorted(n for n in names if n not in review.SKIP)
        for filename in sorted(filenames):
            path = Path(folder) / filename
            if path.suffix.lower() == ".md" and not path.is_symlink():
                yield path


def ignored(root, pages):
    """Pages git ignores: copies of other people's programs, generated files."""
    if not pages or not (root / ".git").exists():
        return set()
    command = ["git", "-C", str(root), "-c", "core.fsmonitor=false", "check-ignore", "-z", "--stdin"]
    try:
        done = subprocess.run(command, input="\0".join(pages), capture_output=True, encoding="utf-8", errors="replace", timeout=60)
    except (OSError, subprocess.TimeoutExpired):
        return set()
    return set(done.stdout.split("\0"))


def check(target):
    """(findings, pages read, pages left out), in the same shape as review.review."""
    root = Path(target).absolute()
    if not root.exists():
        raise ValueError(f"not found: {target}")
    base = root.parent if root.is_file() else root
    known = frozenset(tree(base))
    programs.cache_clear()
    for cached in (endings, scripts, libraries):
        cached.cache_clear()
    findings, read, left, texts = [], 0, [], []
    closed = []
    found = {page.relative_to(base).as_posix(): page for page in pages(root, closed.append)}
    left += [f"{Path(os.path.relpath(error.filename, base)).as_posix()} (pasta que não abriu)" for error in closed]
    skipped = ignored(base, list(found))
    for name, page in found.items():
        if name in skipped:
            continue
        try:
            if page.stat().st_size > review.LIMIT:
                left.append(f"{name} (grande demais)")
                continue
            text = page.read_text(encoding="utf-8-sig")
        except (OSError, UnicodeDecodeError):
            left.append(f"{name} (não deu para ler)")
            continue
        read += 1
        texts.append(text)
        for rule in RULES:
            findings += [(severity, name, line, problem, fix) for line, severity, problem, fix in rule(base, page, text, known)]
    if texts and root.is_dir():
        findings += silent(base, known, "\n".join(texts))
    findings.sort(key=lambda f: (review.ORDER.index(f[0]), f[1], f[2]))
    return findings, read, left


def to_text(findings, read, left):
    out = [f"Documentação: {read} arquivos .md lidos, {len(findings)} apontamentos"]
    for severity, name, line, problem, fix in findings:
        out.append(f"\n[{severity}] {name}:{line}\n  {problem}\n  Como corrigir: {fix}")
    if left:
        out.append("\nNão examinados:" + "".join(f"\n  {item}" for item in left))
    out.append("\nLinks da internet não são abertos.")
    return "\n".join(out)
