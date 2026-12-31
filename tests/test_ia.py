import unittest

from devpro import review


def lines(code, word, suffix=".py"):
    return [f[0] for f in review.check(code, suffix) if word in f[2]]


class Prompt(unittest.TestCase):
    def test_user_text_in_the_instructions(self):
        self.assertEqual(lines('client.messages.create(system=f"Help {user_name}", messages=m)', "instruções"), [1])
        self.assertEqual(lines('m = [{"role": "system", "content": "Rules: " + question}]', "instruções"), [1])
        self.assertEqual(lines("const m = { role: 'system', content: `Help ${req.body.name}` }", "instruções", ".js"), [1])

    def test_user_text_in_its_own_message(self):
        self.assertFalse(lines('m = [{"role": "system", "content": "Fixed"}, {"role": "user", "content": question}]', "instruções"))
        self.assertFalse(lines('system = f"Today is {date}"\nf(system=system)', "instruções"))


class Output(unittest.TestCase):
    def test_answer_reaches_a_dangerous_place(self):
        code = "def f():\n    r = client.messages.create(x=1)\n    t = r.content[0].text\n    eval(t)\n    db.execute(t)\n"
        self.assertEqual(sorted(lines(code, "Resposta da IA")), [4, 5])
        code = "const r = await openai.chat.completions.create(o)\nconst t = r.choices[0]\nel.innerHTML = t.text\n"
        self.assertEqual(lines(code, "Resposta da IA", ".js"), [3])

    def test_answer_only_shown_as_text(self):
        self.assertFalse(lines("r = llm.invoke(q)\nprint(r)\n", "Resposta da IA"))
        self.assertFalse(lines("r = sum(a)\neval(r)\n", "Resposta da IA"))


class Load(unittest.TestCase):
    def test_unsafe_load(self):
        for code in ('AutoModel.from_pretrained("x", trust_remote_code=True)', "torch.load(p)", "joblib.load(p)",
                     "np.load(p, allow_pickle=True)", "keras.models.load_model(p, safe_mode=False)"):
            self.assertEqual(len(review.check(code, ".py")), 1, code)

    def test_safe_load(self):
        for code in ("torch.load(p, weights_only=True)", "np.load(p)", "load_model(p)"):
            self.assertFalse(review.check(code, ".py"), code)
