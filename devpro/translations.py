"""Broken translations: missing texts, lost placeholders and files that do not load. Nothing is run."""
import ast
import json
import os
import re
import xml.etree.ElementTree as ElementTree
from pathlib import Path

from devpro import review

HOLDER = re.compile(r"\{\{\s*[\w.]+\s*\}\}|\{[A-Za-z_0-9]*(?::[^{}]*)?\}|%(?:\d+\$)?[sdf]|%\([\w]+\)[sdf]")
CODE = re.compile(r"(?m)^(en|pt|es|fr|de|it)([-_](r)?[A-Za-z]{2})?$")
FOLDERS = {"locales", "locale", "i18n", "lang", "langs", "translations"}


def _holders(text):
    return sorted(re.sub(r"\s", "", h) for h in HOLDER.findall(text))


def _pair(base_name, base, other_name, other):
    """Findings of one translation against its original: {key: text} each."""
    for key, text in base.items():
        if key not in other:
            yield "média", other_name, f"Falta o texto '{key}' (existe em {base_name})", "Traduza e acrescente"
        elif text.strip() and not other[key].strip():
            yield "média", other_name, f"Texto vazio em '{key}'", "Traduza ou apague a chave"
        elif _holders(text) != _holders(other[key]):
            yield ("alta", other_name, f"'{key}': os códigos não batem ({', '.join(_holders(text)) or 'nenhum'} x "
                   f"{', '.join(_holders(other[key])) or 'nenhum'})", "Use os mesmos códigos do original")
    for key in other:
        if key not in base:
            yield "baixa", other_name, f"'{key}' sobra: não existe em {base_name}", "Apague ou acrescente no original"


def _flat(value, prefix=""):
    if isinstance(value, dict):
        out = {}
        for key, item in value.items():
            out.update(_flat(item, f"{prefix}{key}."))
        return out
    return {prefix[:-1]: str(value)}


def _android(path):
    out = {}
    for node in ElementTree.fromstring(path.read_bytes()):
        if node.tag == "string" and node.get("translatable") != "false":
            out[node.get("name", "")] = "".join(node.itertext())
    return out


def _dicts(path):
    """{"en": {...}, "pt": {...}} tables written inside a Python file."""
    for node in ast.walk(ast.parse(path.read_text(encoding="utf-8-sig"))):
        if not isinstance(node, ast.Dict):
            continue
        tables = {}
        for key, value in zip(node.keys, node.values):
            if isinstance(key, ast.Constant) and isinstance(value, ast.Dict) and CODE.match(str(key.value)):
                tables[key.value] = {k.value: v.value for k, v in zip(value.keys, value.values)
                                     if isinstance(k, ast.Constant) and isinstance(v, ast.Constant)
                                     and isinstance(v.value, str)}
        if len(tables) > 1 and all(tables.values()):
            yield tables


def _readme(text):
    return len(re.findall(r"(?m)^## ", text)), set(re.findall(r"(?<![\w-])--[a-z][\w-]+", text))


def check(target):
    """(findings, files read, files left out), in the same shape as review.review."""
    root = Path(target)
    if not root.is_dir():
        raise ValueError("to check translations, give the project folder")
    android, locales, readmes, tables, arb = {}, {}, {}, [], {}
    findings, read, left = [], 0, []

    def add(items):
        findings.extend((severity, name, 1, problem, fix) for severity, name, problem, fix in items)

    for folder, names, filenames in os.walk(root):
        names[:] = sorted(n for n in names if n not in review.SKIP and n not in ("tests", "test"))
        here = Path(folder)
        for filename in sorted(filenames):
            path = here / filename
            name = path.relative_to(root).as_posix()
            lower = filename.lower()
            try:
                if path.is_symlink() or path.stat().st_size > review.LIMIT:
                    continue
                if lower == "strings.xml" and here.name.startswith("values"):
                    android.setdefault(here.parent, {})[here.name] = (name, _android(path))
                elif lower.endswith(".json") and CODE.match(path.stem) and here.name.lower() in FOLDERS:
                    locales.setdefault(here, {})[path.stem] = (name, _flat(json.loads(path.read_text("utf-8-sig"))))
                elif lower.endswith(".json") and CODE.match(here.name) and here.parent.name.lower() in FOLDERS:
                    key = (here.parent, filename)
                    locales.setdefault(key, {})[here.name] = (name, _flat(json.loads(path.read_text("utf-8-sig"))))
                elif lower.endswith(".arb") and (found := re.match(r"(.*?)(?:^|_)([a-z]{2}(?:_[A-Za-z]{2})?)\.arb$", filename)):
                    texts = json.loads(path.read_text("utf-8-sig"))  # keys starting with @ are notes
                    arb.setdefault((here, found[1]), {})[found[2]] = (
                        name, _flat({k: v for k, v in texts.items() if not k.startswith("@")}))
                elif re.match(r"(?i)readme(\.[a-z]{2}(-[a-z]{2})?)?\.md$", filename):
                    readmes.setdefault(here, {})[lower] = (name, path.read_text("utf-8-sig"))
                elif lower.endswith(".py"):
                    tables += [(name, t) for t in _dicts(path)]
                else:
                    continue
                read += 1
            except (ValueError, SyntaxError, ElementTree.ParseError) as error:
                if lower.endswith(".py"):
                    left.append(f"{name} (não deu para ler)")
                else:
                    findings.append(("alta", name, getattr(error, "lineno", 1), "O arquivo não abre: quebra a construção",
                                     "Corrija o erro de escrita"))
            except OSError:
                left.append(f"{name} (não deu para ler)")
    for group, base_key in [(g, "values") for g in android.values()] + [(g, "en") for g in [*locales.values(), *arb.values()]]:
        first = base_key if base_key in group else sorted(group)[0]
        for key, (name, texts) in sorted(group.items()):
            if key != first and (base_key == "en" or re.match(r"values-[a-z]{2}(-r[A-Z]{2})?$", key)):
                add(_pair(group[first][0], group[first][1], name, texts))
    for name, table in tables:
        first = "en" if "en" in table else sorted(table)[0]
        for code, texts in table.items():
            if code != first:
                add(_pair(f"{name} [{first}]", table[first], f"{name} [{code}]", texts))
    for group in readmes.values():
        if "readme.md" not in group:
            continue
        main_name, main = group["readme.md"]
        sections, flags = _readme(main)
        for key, (name, text) in sorted(group.items()):
            if key == "readme.md":
                continue
            other_sections, other_flags = _readme(text)
            if other_sections != sections:
                add([("média", name, f"{other_sections} seções, o {main_name} tem {sections}", "Iguale os dois")])
            for where, missing in ((name, flags - other_flags), (main_name, other_flags - flags)):
                if missing:
                    add([("média", where, f"Falta falar de {', '.join(sorted(missing))}", "Acrescente")])
    findings.sort(key=lambda f: (review.ORDER.index(f[0]), f[1], f[3]))
    return findings, read, left


def to_text(findings, read, left):
    out = [f"Traduções: {read} arquivos lidos, {len(findings)} apontamentos"]
    for severity, name, _, problem, fix in findings:
        out.append(f"\n[{severity}] {name}\n  {problem}\n  Como corrigir: {fix}")
    if left:
        out.append("\nNão examinados:" + "".join(f"\n  {item}" for item in left))
    out.append("\nConfere strings.xml, JSON em pastas de idioma, tabelas en/pt em Python e os READMEs.")
    return "\n".join(out)
