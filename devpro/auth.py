"""Addresses that change data and show no sign of checking who is asking."""
import re

from devpro import routes
from devpro.parsed import parse

PROBLEM = "Endereço que grava ou apaga sem sinal de conferir login"
FIX = "Confira quem está logado antes de gravar (ou marque a linha com devpro: ok se for aberto de propósito)"


def python_rules(text):
    if not re.search(r"\.(route|post|put|patch|delete)\(", text) or routes.GUARD.search(text):
        return  # no address that writes, or one check for the whole file
    tree = parse(text)[0]
    if not tree:
        return
    for line, methods, path, body in routes.python_routes(tree, text):
        # the address itself must not count as a sign of login ("/tokens")
        rest = body.replace(repr(path), "").replace(f'"{path}"', "")
        if methods & routes.WRITES and not routes.OPEN.search(path) and not routes.AUTH.search(rest):
            yield line, "média", PROBLEM, FIX


def node_rules(text):
    if "express" not in text.lower() and "router." not in text:
        return
    if routes.GLOBAL_JS.search(text):
        return
    for line, methods, path, body in routes.express_routes(text):
        if methods & routes.WRITES and not routes.OPEN.search(path) and not routes.AUTH.search(body.replace(path, "")):
            yield line, "média", PROBLEM, FIX
