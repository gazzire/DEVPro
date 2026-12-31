"""Fixed copy of DEVPro for the MCP server: changing the branch of the project does not change the tool.

    python -m devpro.install          # copies to ~/.devpro/app and prints the command to connect
"""
import os
import shutil
from pathlib import Path


def folder():
    return Path(os.environ.get("DEVPRO_HOME") or Path.home() / ".devpro") / "app"


def copy(target=None):
    target = Path(target or folder())
    source = Path(__file__).resolve().parent
    if source == (target / "devpro").resolve():
        raise ValueError("run this from the project folder, not from the copy")
    shutil.rmtree(target / "devpro", ignore_errors=True)
    shutil.copytree(source, target / "devpro", ignore=shutil.ignore_patterns("__pycache__"))
    return target


if __name__ == "__main__":
    where = copy()
    print(f"Cópia pronta em {where}\nRode de novo depois de atualizar o DEVPro.\nPara ligar ao Claude Code:")
    print(f"claude mcp add devpro -s user -e 'PYTHONPATH={where}' -- python -P -m devpro.mcp")
