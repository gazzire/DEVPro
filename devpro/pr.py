"""Review a pull request of a public GitHub project. A copy is downloaded; nothing from it is run."""
import json
import re
import subprocess
import tempfile
import urllib.error
import urllib.request

from devpro import review, risk

MOST = 20
RANK = {"alto": 0, "médio": 1, "não revisado": 2, "baixo": 3}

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


def open_requests(slug):
    """Open pull requests, newest first. No token is used."""
    address = f"https://api.github.com/repos/{slug}/pulls?state=open&per_page={MOST}"
    try:
        try:
            with urllib.request.urlopen(urllib.request.Request(address, headers={"User-Agent": "devpro"}), timeout=30) as answer:
                data = json.load(answer)
        except urllib.error.HTTPError:
            raise
        except OSError:  # some computers have old certificates in Python; curl uses the system ones and still checks them
            done = subprocess.run(["curl", "-fsS", "-A", "devpro", "--max-time", "30", address],
                                  capture_output=True, encoding="utf-8", errors="replace", check=True)
            data = json.loads(done.stdout)
        return [(item["number"], item["base"]["ref"], item["title"]) for item in data]
    except (OSError, ValueError, KeyError, TypeError, subprocess.CalledProcessError) as error:
        raise ValueError(f"o GitHub não respondeu: {error}")


def queue(slug, get=clone, listing=open_requests):
    """All open pull requests of a project, the riskiest first."""
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9\-]*/[A-Za-z0-9._\-]+", slug):
        raise ValueError("diga o projeto como dono/nome")
    requests = listing(slug)
    if not requests:
        return f"{slug}: nenhum pedido aberto."
    rows = []
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as folder:
        get(slug, folder)
        for number, branch, title in requests:
            title = " ".join(title.split())[:100]  # written by whoever opened it: one short line
            try:
                level, reasons, (findings, _, _) = assess(folder, number, branch)
            except ValueError as error:
                rows.append(("não revisado", number, title, [str(error)], []))
                continue
            rows.append((level, number, title, reasons, findings))
    rows.sort(key=lambda row: (RANK[row[0]], row[1]))
    out = [f"# Pedidos abertos de {slug}: {len(rows)}"]
    for level, number, title, reasons, findings in rows:
        out.append(f"\n## {number}: {title}\nRisco: {level}. https://github.com/{slug}/pull/{number}")
        out += [f"- {reason}" for reason in reasons]
        out += [f"- [{severity}] {name}:{line} {problem}" for severity, name, line, problem, _ in findings]
    if len(requests) == MOST:
        out.append(f"\nSó os {MOST} mais novos foram olhados.")
    return "\n".join(out)
