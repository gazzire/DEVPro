"""Review a pull request of a public GitHub project. A copy is downloaded; nothing from it is run."""
import re
import subprocess
import tempfile

from devpro import review, risk

HTTPS_ONLY = ["-c", "protocol.allow=never", "-c", "protocol.https.allow=always"]


def parse(address):
    """(owner/name, number) from 'owner/name#3' or the address of the pull request."""
    found = re.fullmatch(r"(?:https://github\.com/)?([A-Za-z0-9][A-Za-z0-9\-]*/[A-Za-z0-9._\-]+?)(?:#|/pull/)(\d+)/?", address)
    if not found:
        raise ValueError("diga o pedido como dono/nome#numero")
    return found.group(1), int(found.group(2))


def git(folder, *args):
    try:
        done = subprocess.run(["git", "-C", folder, "-c", "core.symlinks=false", *args], capture_output=True, encoding="utf-8",
                              errors="replace", timeout=300)
    except (OSError, subprocess.TimeoutExpired) as error:
        raise ValueError(f"git did not answer: {error}")
    if done.returncode:
        raise ValueError(done.stderr.strip() or "git failed")
    return done.stdout.strip()


def clone(slug, folder):
    git(".", *HTTPS_ONLY, "clone", "--quiet", "--no-checkout", "--", f"https://github.com/{slug}.git", folder)


def assess(folder, number, branch=None):
    """(level, reasons, review result) of one pull request in an existing copy."""
    git(folder, "fetch", "--quiet", "origin", f"pull/{number}/head")
    head = git(folder, "rev-parse", "FETCH_HEAD")
    target = f"origin/{branch}" if branch else "origin/HEAD"
    base = git(folder, "merge-base", target, head)
    if base == head:
        raise ValueError(f"o pedido {number} já está no ramo principal: não há o que comparar")
    git(folder, "checkout", "--quiet", "--force", "--detach", head)
    return risk.assess(folder, base)


def look(address, get=clone):
    slug, number = parse(address)
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as folder:
        get(slug, folder)
        level, reasons, result = assess(folder, number)
    return f"Pedido: https://github.com/{slug}/pull/{number}\n" + risk.to_text(level, reasons, result)
