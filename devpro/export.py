"""The same findings as JSON, or as SARIF 2.1.0 for code platforms."""
import json

from . import __version__

LEVEL = {"alta": "error", "média": "warning", "baixa": "note"}


def to_json(findings, read, left):
    return json.dumps({"read": read, "left_out": left, "findings": [
        {"severity": s, "file": f, "line": n, "problem": p, "fix": x} for s, f, n, p, x in findings]},
        ensure_ascii=False, indent=2)


def to_sarif(findings, read, left):
    rules = list(dict.fromkeys(f[3].split(":")[0] for f in findings))
    return json.dumps({"version": "2.1.0", "$schema": "https://json.schemastore.org/sarif-2.1.0.json", "runs": [{
        "tool": {"driver": {"name": "DEVPro", "version": __version__,
                            "rules": [{"id": f"DP{i + 1:03}", "shortDescription": {"text": r}} for i, r in enumerate(rules)]}},
        "results": [{"ruleId": f"DP{rules.index(p.split(':')[0]) + 1:03}", "level": LEVEL[s],
                     "message": {"text": f"{p}. {x}"},
                     "locations": [{"physicalLocation": {"artifactLocation": {"uri": f.replace(" ", "%20")},
                                                        "region": {"startLine": n}}}]}
                    for s, f, n, p, x in findings]}]}, ensure_ascii=False, indent=2)
