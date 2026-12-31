import unittest

from devpro import review


class BrowserSecretTest(unittest.TestCase):
    def test_public_prefix_with_secret_name(self):
        code = "const a = import.meta.env.VITE_STRIPE_SECRET\nconst b = process.env.NEXT_PUBLIC_SERVICE_ROLE_KEY"  # devpro: ok
        found = review.check(code, ".ts")
        self.assertEqual([(f[0], f[1]) for f in found], [(1, "alta"), (2, "alta")])
        self.assertIn("VITE_STRIPE_SECRET", found[0][2])  # devpro: ok

    def test_public_keys_and_server_names_are_fine(self):
        code = "VITE_API_URL\nNEXT_PUBLIC_SUPABASE_ANON_KEY\nSTRIPE_SECRET_KEY\nNEXT_PUBLIC_STRIPE_PUBLISHABLE_KEY"  # devpro: ok
        self.assertEqual(list(review.browser_rules(code)), [])


if __name__ == "__main__":
    unittest.main()
