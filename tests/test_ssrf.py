import unittest

from devpro import review


def found(code, suffix):
    return any("SSRF" in f[2] for f in review.check(code, suffix))


class Ssrf(unittest.TestCase):
    def test_address_from_the_visitor(self):
        self.assertTrue(found("requests.get(request.args['url'])", ".py"))
        self.assertTrue(found("urlopen(request.args.get('u'))", ".py"))
        self.assertTrue(found("await fetch(req.query.url)", ".js"))

    def test_fixed_address(self):
        self.assertFalse(found("requests.get('https://x.test', params=request.args)", ".py"))
        self.assertFalse(found("fetch('/api?q=' + encodeURIComponent(req.query.q))", ".js"))


if __name__ == "__main__":
    unittest.main()
