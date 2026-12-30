import unittest

from devpro import advisories

ADVISORY = {"summary": "Command\nInjection", "affected": [{"package": {"ecosystem": "PyPI", "name": "Some_Lib"},
            "ranges": [{"type": "ECOSYSTEM", "events": [{"introduced": "0"}, {"fixed": "2.0.0"}]},
                       {"type": "ECOSYSTEM", "events": [{"introduced": "3.0"}, {"fixed": "3.1"}]}]}]}


def fake(path, body=None):
    if path == "querybatch":
        if "page_token" in body["queries"][0]:
            return {"results": [{}]}
        return {"results": [{"vulns": [{"id": "GHSA-x"}], "next_page_token": "p"}]}
    return ADVISORY


class Flaws(unittest.TestCase):
    def test_finds_and_says_where_to_go(self):
        flaws = advisories.search([("PyPI", "some-lib", "1.5", "requirements.txt")], fake)
        self.assertEqual(flaws, [("PyPI", "some-lib", "1.5", "requirements.txt", "GHSA-x", "Command Injection", "2.0.0")])
        self.assertIn("suba para 2.0.0", advisories.to_text(flaws, 1))

    def test_no_fix_published(self):
        self.assertIsNone(advisories.fixed_in(ADVISORY, "PyPI", "some-lib", "3.5"))
        self.assertLess(advisories._number("2.0.0rc1"), advisories._number("2.0.0"))


if __name__ == "__main__":
    unittest.main()
