"""Remember the files of a skill or server and say what changed later (a tool that changes after you trusted it)."""
import hashlib
import json
import os
from pathlib import Path

from devpro import agents


def _store(root):
    """Kept in the user's folder, never inside the audited one: it could be rewritten together with the files."""
    home = Path(os.environ.get("DEVPRO_HOME") or Path.home() / ".devpro")
    key = os.path.normcase(str(root.resolve()))
    return home / "pins" / (hashlib.sha256(key.encode("utf-8")).hexdigest()[:24] + ".json")


def _hashes(root):
    return {(path.name if root.is_file() else path.relative_to(root).as_posix()):
            hashlib.sha256(path.read_bytes()).hexdigest() for path in agents.files(root)}


def pin(target):
    root = Path(target)
    if not root.exists():
        raise ValueError(f"not found: {target}")
    now, store = _hashes(root), _store(root)
    store.parent.mkdir(parents=True, exist_ok=True)
    store.write_text(json.dumps(now), encoding="utf-8")
    return f"Guardado como está agora: {len(now)} arquivos. O --agents avisa o que mudar."


def changes(target):
    """Lines to add to the audit; empty when the target was never pinned."""
    root = Path(target)
    store = _store(root)
    if not store.is_file():
        return ""
    before, now = json.loads(store.read_text(encoding="utf-8")), _hashes(root)
    lines = [f"  mudou: {n}" for n in sorted(now) if n in before and before[n] != now[n]]
    lines += [f"  novo: {n}" for n in sorted(now) if n not in before]
    lines += [f"  sumiu: {n}" for n in sorted(before) if n not in now]
    if not lines:
        return "\n\nNada mudou desde que você guardou."
    return "\n\nMudou desde que você guardou (leia antes de confiar; para aceitar, use --pin):\n" + "\n".join(lines)
