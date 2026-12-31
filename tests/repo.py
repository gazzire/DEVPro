"""A throwaway git project for the tests."""
import subprocess
from pathlib import Path


def git(folder, *args):
    subprocess.run(["git", "-C", str(folder), "-c", "user.name=t", "-c", "user.email=t@t.test",
                    "-c", "commit.gpgsign=false", *args], check=True, capture_output=True)


def write(folder, name, text):
    path = Path(folder, name)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def start(folder, **files):
    git(folder, "init", "-q", "-b", "main")
    for name, text in files.items():
        write(folder, name, text)
    git(folder, "add", ".")
    git(folder, "commit", "-qm", "first", "--allow-empty")
