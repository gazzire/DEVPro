"""Compare two test reports (JUnit XML) case by case. The tests are not run."""
import xml.etree.ElementTree as ET
from pathlib import Path

from devpro import review


def cases(path):
    """{class::name: passed, failed or skipped}."""
    data = Path(path).read_bytes()
    if len(data) > 20 * review.LIMIT:
        raise ValueError(f"report too big: {path}")
    if b"<!DOCTYPE" in data or b"<!ENTITY" in data or data[:2] in (b"\xff\xfe", b"\xfe\xff"):
        raise ValueError(f"report not accepted (DOCTYPE or UTF-16): {path}")
    try:
        root = ET.fromstring(data)
    except ET.ParseError as error:
        raise ValueError(f"not a test report: {path}: {error}")
    found = {}
    for case in root.iter("testcase"):
        name = f'{case.get("classname", "")}::{case.get("name", "")}'
        tags = {child.tag for child in case}
        state = "failed" if tags & {"failure", "error"} else "skipped" if "skipped" in tags else "passed"
        if found.get(name) != "failed":  # a repeated case that failed once counts as failed
            found[name] = state
    if not found:
        raise ValueError(f"no test case in: {path}")
    return found


def compare(before, after):
    old, new = cases(before), cases(after)
    groups = [
        ("Falhas novas", sorted(n for n, s in new.items() if s == "failed" and old.get(n) != "failed")),
        ("Pulados agora", sorted(n for n, s in new.items() if s == "skipped" and old.get(n) not in (None, "skipped"))),
        ("Sumiram", sorted(set(old) - set(new))),
        ("Voltaram a passar", sorted(n for n, s in new.items() if s == "passed" and old.get(n) == "failed")),
    ]
    out = [f"Testes: {len(old)} antes, {len(new)} agora"]
    for title, names in groups:
        out.append(f"\n{title}: {len(names)}" + "".join(f"\n  {n}" for n in names))
    return "\n".join(out)
