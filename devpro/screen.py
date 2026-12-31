"""Problems of the screen that a person with difficulty feels, in HTML and Vue files."""
from html.parser import HTMLParser


class _Screen(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.found = []
        self.open = []  # buttons and links still without a name: [tag, line, named, empty with an id]

    def add(self, line, severity, problem, fix):
        self.found.append((line, severity, problem, fix))

    def handle_starttag(self, tag, attrs):
        line = self.getpos()[0]
        values = {name: value or "" for name, value in attrs}
        # names set by a framework (:alt, v-bind, {{ }}) count as given
        has = lambda *keys: any(k in values or f":{k}" in values or f"v-bind:{k}" in values for k in keys)
        if "v-bind" in values:
            return
        if tag == "img":
            if not has("alt", "aria-hidden"):
                self.add(line, "média", "Imagem sem texto alternativo (alt)", 'Diga o que ela mostra; se for enfeite, alt=""')
            if self.open and (values.get("alt") or has("alt") and ":alt" in values):
                self.open[-1][2] = True
        if tag == "html" and not has("lang"):
            self.add(line, "baixa", "Página sem idioma", 'Use <html lang="pt-BR">')
        if values.get("tabindex", "").isdigit() and int(values["tabindex"]) > 0:
            self.add(line, "baixa", "tabindex maior que zero embaralha a ordem do teclado", "Use 0 ou tire")
        if tag == "meta" and values.get("name") == "viewport":
            content = values.get("content", "").replace(" ", "")
            if "user-scalable=no" in content or "maximum-scale=1," in content + ",":
                self.add(line, "média", "A tela não deixa dar zoom", "Tire user-scalable=no e maximum-scale")
        if self.open:
            self.open[-1][3] = False  # has something inside, so a script will not just write its text
        named = has("aria-label", "aria-labelledby", "title", "aria-hidden", "v-text", "v-html")
        if tag in ("button", "a"):
            self.open.append([tag, line, named or tag == "a" and not has("href"), "id" in values])
        elif self.open and (named or has("data-i18n")):
            self.open[-1][2] = True

    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)
        if tag not in ("button", "a"):
            return
        self.handle_endtag(tag)

    def handle_data(self, data):
        if self.open and data.strip():
            self.open[-1][2] = True

    def handle_endtag(self, tag):
        if self.open and self.open[-1][0] == tag:
            _, line, named, filled_later = self.open.pop()
            values = self.get_starttag_text() or ""
            if not named and not filled_later and "data-i18n" not in values:
                self.add(line, "média", "Botão ou link sem nome: quem usa leitor de tela não sabe o que faz",
                         "Escreva um texto ou use aria-label")


def rules(text):
    """(line, severity, problem, fix). An empty one with an id is left alone: a script writes it."""
    parser = _Screen()
    parser.feed(text)
    parser.close()
    return parser.found
