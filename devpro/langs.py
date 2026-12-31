"""English and Portuguese side by side: what one has and the other lacks."""
import json
import re
from pathlib import Path

from devpro import review

PAIR = re.compile(r"(?i)^(.*?)(?:[._-](pt(?:[-_]br)?|en(?:[-_]us)?))?\.(md|json|arb)$")
MARK = re.compile(r"\{\{[^{}]*\}\}|\{[\w.]*[^{}\s]?\}|%(?:\d+\$)?[sd]|\$\{\w+\}")


def pairs(root):
    """(english file, portuguese file) of the same folder."""
    groups = {}
    for folder in [root] + [p for p in root.rglob("*") if p.is_dir()]:
        if set(folder.relative_to(root).parts) & review.SKIP:
            continue
        for path in sorted(folder.iterdir()):
            match = PAIR.match(path.name)
            if not match or not path.is_file():
                continue
            name, lang, kind = match.groups()
            if lang is None and name.lower() in ("en", "pt", "pt-br", "pt_br"):  # en.json and pt.json
                name, lang = "", name
            key = (folder, name.lower(), kind.lower())
            groups.setdefault(key, {})["pt" if (lang or "en").lower().startswith("pt") else "en"] = path
    return [(g["en"], g["pt"]) for g in groups.values() if len(g) == 2]


def _flat(value, prefix=""):
    if isinstance(value, dict):
        for key, inside in value.items():
            if not str(key).startswith("@"):  # notes of .arb files
                yield from _flat(inside, f"{prefix}{key}.")
    else:
        yield prefix[:-1], str(value)


def compare_texts(english, portuguese):
    a = dict(_flat(json.loads(english)))
    b = dict(_flat(json.loads(portuguese)))
    out = [f"falta em português: {k}" for k in a if k not in b]
    out += [f"falta em inglês: {k}" for k in b if k not in a]
    out += [f"marcadores diferentes em {k}: {sorted(MARK.findall(a[k]))} e {sorted(MARK.findall(b[k]))}"
            for k in a if k in b and sorted(MARK.findall(a[k])) != sorted(MARK.findall(b[k]))]
    out += [f"vazio em {k}" for k in a if k in b and a[k].strip() and not b[k].strip()]
    return out


def _shape(text):
    blocks = re.findall(r"(?ms)^```[^\n]*\n(.*?)^```", text)
    plain = re.sub(r"(?ms)^```.*?^```", "", text)
    # options like --score are the same in every language
    return len(re.findall(r"(?m)^#{1,3} ", plain)), len(blocks), set(re.findall(r"(?<![\w-])--[a-z][\w-]+", text))


def compare_pages(english, portuguese):
    sections, blocks, options = _shape(english)
    other_sections, other_blocks, other_options = _shape(portuguese)
    out = []
    if sections != other_sections:
        out.append(f"títulos: {sections} em inglês, {other_sections} em português")
    if blocks != other_blocks:
        out.append(f"blocos de código: {blocks} em inglês, {other_blocks} em português")
    out += [f"{o} só aparece em inglês" for o in sorted(options - other_options)]
    out += [f"{o} só aparece em português" for o in sorted(other_options - options)]
    return out


def check(target):
    root = Path(target)
    if not root.is_dir():
        raise ValueError(f"give the project folder: {target}")
    out, found = [], pairs(root)
    for english, portuguese in found:
        names = f"{english.relative_to(root).as_posix()} e {portuguese.name}"
        try:
            compare = compare_pages if english.suffix.lower() == ".md" else compare_texts
            problems = compare(english.read_text(encoding="utf-8-sig"), portuguese.read_text(encoding="utf-8-sig"))
        except (OSError, UnicodeDecodeError, ValueError, RecursionError):
            problems = ["não deu para ler"]
        if problems:
            out.append(f"\n{names}")
            out += [f"  {p}" for p in problems[:20]]
            if len(problems) > 20:
                out.append(f"  e mais {len(problems) - 20}")
    head = f"Pares em inglês e português: {len(found)}. " + ("Diferenças:" if out else "Nenhuma diferença.")
    return "\n".join([head] + out)
