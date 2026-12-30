"""Look at a public GitHub project: download a copy, review it, and say how to report in private.

Nothing from the project is run, and nothing is attacked or sent to it."""
import json
import re
import subprocess
import tempfile
import urllib.request

from devpro import advisories, review


def clone(slug, folder):
    command = ["git", "-c", "core.symlinks=false", "-c", "protocol.allow=never", "-c", "protocol.https.allow=always",
               "clone", "--quiet", "--depth", "1", "--", f"https://github.com/{slug}.git", folder]
    try:
        done = subprocess.run(command, capture_output=True, encoding="utf-8", errors="replace", timeout=300)
    except (OSError, subprocess.TimeoutExpired) as error:
        raise ValueError(f"git did not answer: {error}")
    if done.returncode:
        raise ValueError(done.stderr.strip() or "git failed")


def private_reports(slug):
    """True or False; None when GitHub did not answer."""
    request = urllib.request.Request(f"https://api.github.com/repos/{slug}/private-vulnerability-reporting",
                                     headers={"User-Agent": "devpro"})
    try:
        with urllib.request.urlopen(request, timeout=30) as answer:
            return bool(json.load(answer)["enabled"])
    except (OSError, ValueError, KeyError):
        return None


def look(address, get=clone, accepts=private_reports, fetch=advisories.ask):
    match = re.fullmatch(r"(?:https://github\.com/)?([A-Za-z0-9][A-Za-z0-9\-]*/[A-Za-z0-9._\-]+?)(?:\.git)?/?", address)
    if not match:
        raise ValueError("diga o projeto como dono/nome")
    slug = match.group(1)
    state = accepts(slug)
    out = [f"Projeto: https://github.com/{slug}"]
    if state:
        out.append(f"Aceita denúncia em particular: https://github.com/{slug}/security/advisories/new")
    elif state is False:
        out.append("Não aceita denúncia em particular pelo GitHub: procure o arquivo SECURITY.md do projeto.")
    else:
        out.append(f"Não deu para saber se aceita denúncia em particular: veja https://github.com/{slug}/security")
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as folder:
        get(slug, folder)
        out.append(review.to_text(*review.review(folder)))
        try:
            out.append(advisories.check(folder, fetch))
        except (OSError, ValueError, KeyError) as error:
            out.append(f"Não deu para conferir as bibliotecas: {error}")
    out.append("Apontamento é suspeita, não prova: leia o código antes de avisar alguém. Nunca teste em sistema que não é seu.")
    return "\n\n".join(out)
