"""Quita del HTML de un proyecto lo que podría ejecutarse (guiones, eventos, marcos): el texto puede venir de un PDF, de algo pegado
desde una web o de un proyecto que ha pasado otra persona, y acaba en el editor y en los diarios de Foundry."""
import html, re
from html.parser import HTMLParser

SOSPECHOSO = re.compile(r"<\s*/?\s*(?:script|iframe|frame|object|embed|style|link|meta|base|form|input|button|textarea|select|svg|math|template|video|audio|source|noscript)\b"
                        r"|<[^>]*[\s\"'/]on[a-z]+\s*=|(?:javascript|vbscript|data\s*:\s*text)\s*:?|<[^>]*\sstyle\s*=|<[^>]*&#", re.I)
FUERA = {"script", "style", "iframe", "frame", "object", "embed", "noscript", "template", "svg", "math", "video", "audio", "textarea", "select"}      # con todo su contenido
VALE = set("p br hr b strong i em u s sub sup small a span div section aside blockquote ul ol li dl dt dd table thead tbody tfoot tr th td caption colgroup col "
           "h1 h2 h3 h4 h5 h6 img figure figcaption pre code mark".split())
SOLAS = {"br", "hr", "img", "col"}
ATRIB = {"class", "title", "alt", "colspan", "rowspan", "width", "height", "href", "src", "target", "rel", "id"}


def _url_vale(v):
    v = re.sub(r"[\x00-\x20]+", "", v or "").lower()
    return not re.match(r"[a-z][a-z0-9+.\-]*:", v) or re.match(r"(?:https?|mailto):|data:image/(?:png|jpe?g|webp|gif)[;,]", v) is not None


class _Limpia(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=False); self.out = []; self.dentro = []

    def _abre(self, t, at, cierra=""):
        if self.dentro or t not in VALE:
            return
        a = "".join(f' {k}="{html.escape(v or "", quote=True)}"' for k, v in at
                    if (k in ATRIB or re.fullmatch(r"data-[a-z\-]+", k)) and (k not in ("href", "src") or _url_vale(v)))
        self.out.append(f"<{t}{a}{cierra}>")

    def handle_starttag(self, t, at):
        if t in FUERA:
            self.dentro.append(t)
        self._abre(t, at)

    def handle_startendtag(self, t, at):
        self._abre(t, at, "" if t in SOLAS else "></" + t)

    def handle_endtag(self, t):
        if self.dentro:
            if t in self.dentro:
                del self.dentro[self.dentro.index(t):]
            return
        if t in VALE and t not in SOLAS:
            self.out.append(f"</{t}>")

    def handle_data(self, d):
        if not self.dentro:
            self.out.append(d.replace("<", "&lt;"))

    def handle_entityref(self, n):
        if not self.dentro:
            self.out.append(f"&{n};")

    def handle_charref(self, n):
        if not self.dentro:
            self.out.append(f"&#{n};")


def limpiar(t):
    """El mismo HTML sin nada ejecutable. El texto que no tiene nada sospechoso se devuelve tal cual."""
    if "<" not in t or not SOSPECHOSO.search(t):
        return t
    p = _Limpia(); p.feed(t); p.close()
    return "".join(p.out)


def proyecto(x):
    """Limpia todos los textos de un proyecto (o de una ficha de liga), en el sitio."""
    if isinstance(x, str):
        return limpiar(x)
    if isinstance(x, dict):
        for k, v in x.items():
            if isinstance(v, (str, dict, list)):
                x[k] = proyecto(v)
    elif isinstance(x, list):
        for k, v in enumerate(x):
            if isinstance(v, (str, dict, list)):
                x[k] = proyecto(v)
    return x
