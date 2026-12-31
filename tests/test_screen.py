import unittest

from devpro import review, screen


class Screen(unittest.TestCase):
    def test_problems(self):
        page = """<html>
<meta name="viewport" content="width=device-width, user-scalable=no">
<img src="a.png">
<button><svg></svg></button>
<a href="/x"></a>
<div tabindex="3"></div>"""
        self.assertEqual([f[0] for f in screen.rules(page)], [1, 2, 3, 4, 5, 6])

    def test_named_elements_pass(self):
        page = """<html lang="pt-BR">
<img src="a.png" alt=""><img :alt="nome">
<button>Salvar</button><button aria-label="Fechar"><svg/></button>
<a href="/"><img src="l.png" alt="Início"></a><a name="ancora"></a>
<button id="mais"></button><button data-i18n="salvar"></button><button><span v-text="x"></span></button>"""
        self.assertEqual(screen.rules(page), [])

    def test_used_by_the_review(self):
        self.assertTrue(review.check("<img src=a>", ".html"))
        self.assertFalse(review.check("<img src=a> <!-- devpro: ok -->", ".html"))


if __name__ == "__main__":
    unittest.main()
