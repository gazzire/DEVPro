import tempfile
import unittest
from pathlib import Path

from devpro import testruns


def report(folder, name, body):
    path = Path(folder, name)
    path.write_text(f"<testsuites><testsuite>{body}</testsuite></testsuites>", encoding="utf-8")
    return path


def case(name, inside=""):
    return f'<testcase classname="t" name="{name}">{inside}</testcase>'


class Compare(unittest.TestCase):
    def test_new_failure_skipped_and_missing(self):
        with tempfile.TemporaryDirectory() as folder:
            old = report(folder, "a.xml", case("a") + case("b") + case("c") + case("d", "<failure/>"))
            new = report(folder, "b.xml", case("a", "<failure/>") + case("b", "<skipped/>") + case("d"))
            text = testruns.compare(old, new)
        for part in ("Falhas novas: 1\n  t::a", "Pulados agora: 1\n  t::b", "Sumiram: 1\n  t::c", "Voltaram a passar: 1\n  t::d"):
            self.assertIn(part, text)

    def test_refuses_entities(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder, "x.xml")
            path.write_text('<!DOCTYPE a [<!ENTITY x "y">]><a>&x;</a>', encoding="utf-8")
            self.assertRaises(ValueError, testruns.cases, path)
