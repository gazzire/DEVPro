"""Known flaws of the libraries, from the public OSV base (it includes GitHub advisories).

Only library names and versions are sent, never source code, and only when asked for."""
import json
import re
import urllib.parse
import urllib.request

from devpro import deps

API = "https://api.osv.dev/v1/"
BATCH = 500


def ask(path, body=None):
    data = None if body is None else json.dumps(body).encode("utf-8")
    request = urllib.request.Request(API + path, data, {"Content-Type": "application/json", "User-Agent": "devpro"})
    with urllib.request.urlopen(request, timeout=30) as answer:
        return json.load(answer)


def _number(version):
    """Good enough to order releases; a pre-release comes before its final version."""
    main = re.match(r"v?(\d+(?:\.\d+)*)(.*)", version)
    if not main:
        return (), 0
    parts = [int(p) for p in main.group(1).split(".")][:6]
    pre = re.match(r"[-._]?(a|b|rc|alpha|beta|dev|pre)", main.group(2), re.I)
    return tuple(parts + [0] * (6 - len(parts))), 0 if pre else 1


def _same(ecosystem, first, second):
    if ecosystem == "PyPI":
        first, second = (re.sub(r"[-_.]+", "-", n) for n in (first, second))
    return first.lower() == second.lower()


def fixed_in(advisory, ecosystem, name, version):
    """Smallest published fix above the version in use, or None."""
    fixes = [event["fixed"]
             for affected in advisory.get("affected", [])
             if affected.get("package", {}).get("ecosystem") == ecosystem
             and _same(ecosystem, affected["package"].get("name", ""), name)
             for span in affected.get("ranges", []) if span.get("type") != "GIT"
             for event in span.get("events", []) if "fixed" in event]
    above = [f for f in fixes if _number(f) > _number(version)]
    return min(above, key=_number) if above else None


def search(found, fetch=ask):
    """[(ecosystem, name, version, file, id, summary, fix)] for the libraries of deps.packages."""
    keys = sorted({item[:3] for item in found})
    hits = {}
    pending = [(key, None) for key in keys]
    while pending:
        batch, pending = pending[:BATCH], pending[BATCH:]
        queries = [{"package": {"ecosystem": e, "name": n}, "version": v, **({"page_token": token} if token else {})}
                   for (e, n, v), token in batch]
        for (key, _), result in zip(batch, fetch("querybatch", {"queries": queries})["results"]):
            hits.setdefault(key, []).extend(v["id"] for v in result.get("vulns", []))
            if result.get("next_page_token"):
                pending.append((key, result["next_page_token"]))
    details, flaws, seen = {}, [], set()
    for ecosystem, name, version, file in found:
        for ident in sorted(hits.get((ecosystem, name, version), [])):  # GHSA before PYSEC
            if ident not in details:
                details[ident] = fetch("vulns/" + urllib.parse.quote(ident))
            advisory = details[ident]
            # the same flaw can be published twice, under another name
            names = {(ecosystem, name, version, file, n) for n in [ident, *advisory.get("aliases", [])]}
            if advisory.get("withdrawn") or names & seen:
                continue
            seen |= names
            summary = " ".join(str(advisory.get("summary") or "sem resumo").split())[:200]
            flaws.append((ecosystem, name, version, file, ident, summary, fixed_in(advisory, ecosystem, name, version)))
    return flaws


def to_text(flaws, total, shown=5):
    groups = {}
    for _, name, version, file, ident, summary, fix in flaws:
        groups.setdefault((name, version, file), []).append((ident, summary, fix))
    out = [f"Bibliotecas conferidas: {total}. Com falha conhecida: {len(groups)}"]
    for (name, version, file), items in groups.items():
        fixes = [fix for _, _, fix in items if fix]
        advice = f"suba para {max(fixes, key=_number)} ou mais nova" if fixes else "sem versão corrigida"
        out.append(f"\n{name} {version} ({file}): {len(items)} falhas, {advice}")
        items.sort(key=lambda item: bool(item[2]))  # the ones without a fix come first
        for ident, summary, fix in items[:shown]:
            note = "" if fix else " [sem versão corrigida: confira, pode ser aviso incompleto]"
            out.append(f"  {ident}: {summary}{note}\n    https://osv.dev/vulnerability/{ident}")
        if len(items) > shown:
            out.append(f"  e mais {len(items) - shown}")
    out.append("\nA base só conhece falhas já publicadas. Só nomes e versões foram enviados para osv.dev.")
    return "\n".join(out)


def check(target, fetch=ask):
    found, unreadable = deps.packages(target)
    text = to_text(search(found, fetch), len({item[:3] for item in found}))
    if unreadable:
        text += "\nNão deu para ler: " + ", ".join(unreadable)
    return text
