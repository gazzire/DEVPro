"""Command line: python -m devpro [pasta]."""
import argparse
import sys

from . import __version__, advisories, agents, api, big, buildlog, deps, docs, draft, endpoints, env, exists, export, hook, jsonl, leftovers, licenses, newdeps, pairs, pins, pr, prtext, public, review, risk, score, shorten, testruns, translations, versions


SHAPES = {"json": export.to_json, "sarif": export.to_sarif}


def _report(args):
    if args.format and (args.github or args.draft or args.advisories or args.deps or args.compare_tests or args.api or args.pin or args.new_deps or args.risk or args.pr or args.prs or args.pairs or args.exists or args.versions or args.env or args.routes or args.pr_text or args.jsonl or args.log or args.score or args.short or args.licenses):
        raise ValueError("--format vale para a revisão, --agents, --docs, --leftovers, --big e --translations")
    if args.compare_tests:
        return testruns.compare(*args.compare_tests)
    if args.api:
        return api.compare(args.target, args.api)
    if args.pr:
        return pr.look(args.pr)
    if args.prs:
        return pr.queue(args.prs)
    if args.github:
        return public.look(args.github)
    if args.pin:
        return pins.pin(args.target)
    if args.agents:
        return SHAPES[args.format](*agents.audit(args.target)) if args.format else agents.report(args.target)
    if args.draft:
        return draft.draft(args.target, args.draft)
    if args.advisories:
        return advisories.check(args.target)
    if args.docs:
        return SHAPES.get(args.format, docs.to_text)(*docs.check(args.target))
    if args.big:
        return SHAPES.get(args.format, big.to_text)(*big.check(args.target))
    if args.leftovers:
        return SHAPES.get(args.format, leftovers.to_text)(*leftovers.check(args.target))
    if args.translations:
        return SHAPES.get(args.format, translations.to_text)(*translations.check(args.target))
    if args.new_deps:
        return newdeps.to_text(newdeps.compare(args.target, args.new_deps))
    if args.risk:
        return risk.to_text(*risk.assess(args.target, args.risk))
    if args.pairs:
        return pairs.check(args.target, args.pairs)
    if args.exists:
        return exists.check(args.target)
    if args.versions:
        return versions.check(args.target)
    if args.env:
        return env.check(args.target)
    if args.score:
        return score.check(args.target)
    if args.log:
        return buildlog.check(args.log)
    if args.short:
        return shorten.check(args.short)
    if args.licenses:
        is_package = args.target.lower().endswith(licenses.ARCHIVES)
        return licenses.package(args.target) if is_package else licenses.check(args.target)
    if args.jsonl:
        return jsonl.check(args.jsonl)
    if args.pr_text:
        return prtext.write(args.target, args.pr_text)
    if args.routes:
        return endpoints.check(args.target)
    if args.deps:
        return deps.to_text(*deps.packages(args.target))
    return SHAPES.get(args.format, review.to_text)(*review.review(args.target, args.changes))


def main(argv=None):
    parser = argparse.ArgumentParser(prog="devpro", description="Revisa código-fonte por regras fixas.")
    parser.add_argument("target", nargs="?", default=".", help="pasta do projeto ou arquivo")
    parser.add_argument("--changes", nargs="?", const="HEAD", metavar="BASE",
                        help="só as linhas alteradas desde BASE (padrão: último commit)")
    parser.add_argument("--deps", action="store_true", help="lista as bibliotecas e versões do projeto")
    parser.add_argument("--advisories", action="store_true",
                        help="procura falhas conhecidas nas bibliotecas (envia só nomes e versões para osv.dev)")
    parser.add_argument("--pairs", nargs="?", const="HEAD", metavar="BASE",
                        help="arquivos que costumam mudar juntos e ficaram de fora da mudança desde BASE")
    parser.add_argument("--exists", action="store_true",
                        help="confere no PyPI/npm se cada biblioteca existe e tem versão fixa (envia só os nomes)")
    parser.add_argument("--versions", action="store_true",
                        help="compara o número da versão no CHANGELOG, nos arquivos do pacote e no README")
    parser.add_argument("--env", action="store_true", help="variáveis de ambiente lidas no código e ausentes do .env.example")
    parser.add_argument("--draft", metavar="ARQUIVO:LINHA", help="rascunho de denúncia particular de um apontamento")
    parser.add_argument("--github", metavar="DONO/NOME", help="baixa uma cópia de um projeto público e revisa")
    parser.add_argument("--docs", action="store_true", help="confere os arquivos .md contra o projeto")
    parser.add_argument("--big", action="store_true", help="arquivos grandes demais e trechos repetidos")
    parser.add_argument("--leftovers", action="store_true",
                        help="sobras antes de entregar: TODO, endereço de exemplo, texto de enchimento")
    parser.add_argument("--translations", action="store_true",
                        help="traduções quebradas: texto faltando, código {nome} perdido e arquivo que não abre")
    parser.add_argument("--agents", action="store_true",
                        help="audita skills, configurações MCP e scripts de um assistente")
    parser.add_argument("--pin", action="store_true",
                        help="guarda como os arquivos estão, para o --agents avisar o que mudar")
    parser.add_argument("--new-deps", nargs="?", const="HEAD", metavar="BASE",
                        help="bibliotecas novas ou com versão trocada desde BASE")
    parser.add_argument("--risk", nargs="?", const="HEAD", metavar="BASE",
                        help="risco da mudança desde BASE: alto, médio ou baixo, com os motivos")
    parser.add_argument("--staged", action="store_true", help="confere o que vai no próximo commit; para se for grave")
    parser.add_argument("--hook", action="store_true", help="instala essa conferência antes de cada commit")
    parser.add_argument("--pr", metavar="DONO/NOME#N", help="baixa e revisa um pedido (pull request) de um projeto público")
    parser.add_argument("--prs", metavar="DONO/NOME", help="revisa todos os pedidos abertos, do mais arriscado ao menos")
    parser.add_argument("--format", choices=("json", "sarif"), help="relatório em JSON ou SARIF (revisão, --agents e --docs)")
    parser.add_argument("--out", metavar="ARQUIVO", help="salva o relatório em um arquivo novo")
    parser.add_argument("--compare-tests", nargs=2, metavar=("ANTES", "AGORA"), help="compara dois relatórios de teste (JUnit XML)")
    parser.add_argument("--api", metavar="OPENAPI.json", help="compara os endereços do código com a descrição da API")
    parser.add_argument("--score", action="store_true", help="nota de 0 a 100 e o que mais tira ponto")
    parser.add_argument("--log", metavar="ARQUIVO", help="registro de um build que falhou: falhas iguais juntas e a linha a ler")
    parser.add_argument("--short", metavar="ARQUIVO", help="encurta a saída longa de um comando (use - para receber de outro comando)")
    parser.add_argument("--licenses", action="store_true", help="licenças das bibliotecas e quais obrigam a abrir o código")
    parser.add_argument("--jsonl", metavar="ARQUIVO", help="os cinco erros mais repetidos de um registro JSONL, com a primeira linha")
    parser.add_argument("--pr-text", nargs="?", const="main", metavar="BASE",
                        help="título e descrição do pedido a partir da mudança desde BASE (padrão: main)")
    parser.add_argument("--routes", action="store_true", help="lista os endereços, os sem login e as funções sem explicação")
    parser.add_argument("--version", action="version", version=__version__)
    args = parser.parse_args(argv)
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    try:
        if args.hook:
            print(hook.install(args.target))
            return 0
        if args.staged:
            found = hook.staged(args.target)
            print(hook.to_text(found))
            return 1 if found else 0
        report = _report(args)
        if args.out:
            with open(args.out, "x", encoding="utf-8") as file:  # never writes over an existing file
                file.write(report + "\n")
            print(f"Relatório salvo em {args.out}")
        else:
            print(report)
    except (OSError, ValueError) as error:
        print(f"devpro: {error}", file=sys.stderr)
        return 1
    return 0
