"""Command line: python -m devpro [pasta]."""
import argparse
import sys

from . import __version__, review


def main(argv=None):
    parser = argparse.ArgumentParser(prog="devpro", description="Revisa código-fonte por regras fixas.")
    parser.add_argument("target", nargs="?", default=".", help="pasta do projeto ou arquivo")
    parser.add_argument("--changes", nargs="?", const="HEAD", metavar="BASE",
                        help="só as linhas alteradas desde BASE (padrão: último commit)")
    parser.add_argument("--version", action="version", version=__version__)
    args = parser.parse_args(argv)
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    try:
        print(review.to_text(*review.review(args.target, args.changes)))
    except (OSError, ValueError) as error:
        print(f"devpro: {error}", file=sys.stderr)
        return 1
    return 0
