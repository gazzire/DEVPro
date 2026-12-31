"""A line copied from a log, without credentials."""
import re

from devpro import review

ANSI = re.compile(r"\x1b\[[0-9;]*[A-Za-z]")
SIZE = 160


def line(text):
    text = ANSI.sub("", text).strip()
    text = review.SECRET.sub(lambda m: review.mask(m.group()), text)
    text = re.sub(r"(?i)(password|passwd|senha|secret|api_?key|token|authorization)(\w*[\"']?\s*[:=]\s*)(bearer\s+)?\S+", r"\1\2(oculto)", text)
    text = re.sub(r"(\w+://[^/\s:@]+:)[^/\s@]+@", r"\1(oculto)@", text)
    return text[:SIZE] + ("…" if len(text) > SIZE else "")
