"""De líneas a párrafos y secciones: títulos (con nivel), texto para leer en voz alta, listas y párrafos normales."""
import collections, html, re
from dataclasses import dataclass, field

FIN_FRASE = re.compile(r"[.:!?»”\"…)]$")
VIÑETA = re.compile(r"^(?:[•●▪■◦\-–—]\s+|\(?[a-z]\)\s+)")
NUMERADO = re.compile(r"^\d{1,2}(?:\s*[-–]\s*\d{1,2})?\s*[.)\-–]+\s*\S")


@dataclass
class Parrafo:
    tipo: str                    # titulo | texto | leer | lista
    texto: str
    spans: list
    pag: int
    nivel: int = 0
    lineas: list = field(default_factory=list)

    def html(self):
        return spans_a_html(self.spans)


def unir(a, b):
    """Une dos trozos de texto de líneas consecutivas resolviendo los guiones de corte."""
    if not a:
        return b
    if a.endswith("­"):
        return a[:-1] + b
    if re.search(r"[a-záéíóúñü]-$", a) and b[:1].islower():
        return a[:-1] + b
    if re.search(r"[a-záéíóúñü]-$", a) and b[:1].isupper():      # «Akram al-» + «Fayiz»
        return a + b
    return a + " " + b


def spans_a_html(spans):
    out = []
    for t, b, i in spans:
        t = html.escape(t)
        if not t.strip():
            out.append(t); continue
        if b and i:
            t = f"<strong><em>{t}</em></strong>"
        elif b:
            t = f"<strong>{t}</strong>"
        elif i:
            t = f"<em>{t}</em>"
        out.append(t)
    s = "".join(out)
    s = re.sub(r"</strong>(\s*)<strong>", r"\1", s)
    s = re.sub(r"</em>(\s*)<em>", r"\1", s)
    return espacios(s)


def espacios(s):
    """Un solo espacio entre palabras, y el que falta detrás de un signo («en su capital,la viva»)."""
    s = re.sub(r"([a-záéíóúñü])- (?=[A-ZÁÉÍÓÚÑ][a-záéíóúñü])", r"\1-", re.sub(r"\s+", " ", s).strip())
    s = re.sub(r"([a-záéíóúñü)»”])([,;])(?=[A-Za-záéíóúñüÁÉÍÓÚÑ«“])", r"\1\2 ", s)
    s = re.sub(r"([a-záéíóúñü][.:,;])(?=[¡¿])", r"\1 ", s)
    s = re.sub(r"([a-záéíóúñü]{3}[.:])(?=[A-ZÁÉÍÓÚÑ¿¡][a-záéíóúñü ])", r"\1 ", s)
    return re.sub(r"([a-záéíóúñü][!?])(?=[A-Za-zÁÉÍÓÚÑ¿¡])", r"\1 ", re.sub(r" +([,;.])(?=[\s<]|$)", r"\1", s))


# ---------------------------------------------------------------- texto para leer a los jugadores
VOSOTROS = re.compile(r"\b(?:vosotros|vosotras|vuestr[oa]s?|os|[a-záéíóúñü]{2,}(?:áis|éis|steis|ís))\b", re.I)
A_TI = re.compile(r"\b(?:te|tu|tus|ti|contigo|has|estás|ves|eres|llegas|sientes|oyes|puedes|hiciste|crees|escuchas|encuentras)\b", re.I)
NO_OS = re.compile(r"\b(?:pa[ií]s|anís|París|gris|crisis|seis|después|través|revés|interés|francés|inglés|portugués|marqués|cortés|estrés|ciprés|tesis|oasis)\b", re.I)
AL_NARRADOR = re.compile(r"\b(?:aventureros|personajes?|jugador(?:es|as)?|PJs?|AJs?|PNJs?|Narrador|Director|DJ|máster|master|tiradas?|\d*d\d+|puntos? de golpe|asaltos?|CA \d|bonificador|penalizador|módulo|reglamento|\d+ ?(?:mo|mp|PX|pg))\b", re.I)
PIE_LECTURA = re.compile(r"\b(?:le(?:er|e|a|ed|ér?sel[oa]s?|eles?)|l[ée]el[eo]s?|parafrase\w+|lectura|en voz alta)\b[^.]{0,160}:\s*$|\b(?:dir[áa]n?|dice|contar[áa]|explicar[áa]|leer[áa]n|lo siguiente|estas palabras)\b[^.]{0,40}:\s*$", re.I)


def _marcar_lectura(ps):
    """Lo que se lee o se dice en voz alta: habla a los jugadores de vosotros (o de tú), es un diálogo o viene detrás de «puedes leer lo siguiente:»."""
    # los recuadros grises llevan lo que se lee en voz alta en unos módulos y notas para el director en otros: manda lo que se vea en la mayoría
    def voz(t):
        return len([x for x in VOSOTROS.findall(t) if not NO_OS.fullmatch(x)]) + len(A_TI.findall(t)) >= 2 or re.match(r"[―—–«“]", t.strip())
    grises = [p for p in ps if p.tipo == "leer" and p.lineas and p.lineas[0].caja == 2]
    if grises and sum(bool(voz(p.texto)) for p in grises) < 0.4 * len(grises):
        for p in grises:
            if not voz(p.texto):
                p.tipo = "texto"
    sigue = False
    for p in ps:
        if p.tipo == "titulo":
            sigue = False; continue
        t = p.texto.strip(); n = len(t); narr = len(AL_NARRADOR.findall(t)); pie = bool(PIE_LECTURA.search(t))
        if p.tipo == "texto" and n >= 60 and not _es_ficha(t):
            vos = len([x for x in VOSOTROS.findall(t) if not NO_OS.fullmatch(x)]); tu = len(A_TI.findall(t))
            dialogo = bool(re.match(r"[―—–]\s?[¿¡A-ZÁÉÍÓÚÑ]|[«“\"][¿¡]?[A-ZÁÉÍÓÚÑ]", t)) and (t[0] in "―—–" or t.rstrip(" .")[-1:] in "»”\"")
            if (dialogo and narr <= 1) or (narr == 0 and ((vos >= 2 and n / vos < 330) or (tu >= 3 and n / tu < 200 and not re.search(r"\b[Pp]uedes\b", t)))) or (sigue and narr <= 1):
                p.tipo = "leer"
        sigue = pie


CAMPO_FICHA = re.compile(r"\b(?:Clase de armadura|CA|Dados de golpe|DG|PG|TS|Tiradas? de salvaci[oó]n|Salvaci[oó]n|Moral|Ataques?|ATQ|Daño|Movimiento|Mov|Alineamiento|AL|Tesoro|Valor (?:en )?P\.?\s?X|PX|BA|FUE|DES|CON|INT|SAB|CAR)\b\s*(?::|\d|\+)")


def _es_ficha(t):
    return bool(re.match(r"^(CA|Clase de armadura)\b\s*:?\s*-?\d", t))


class Analizador:
    def __init__(self, doc):
        self.doc = doc
        self.B = doc.cuerpo

    # ---------- títulos ----------
    def _candidato_titulo(self, l, ant, sig):
        t = l.texto
        if t.startswith("⟦") or l.cuadro is not None or len(t) > 90 or len(t) < 2 or _es_ficha(t) or re.fullmatch(r"[\d\W]+", t):
            return False
        if re.match(r"(?i)^\d+\s*(?:m|metros?|casillas?|hex[aá]gonos?)\b", t):      # la escala de un mapa: «1 casilla - 2 metros»
            return False
        if re.match(r"^\d*d\d+\b", t):          # cabecera de tabla de dados
            return False
        if l.ocr:
            sola = ant is None or ant.pag != l.pag or (l.y0 - ant.y1) > 0.5 * self.B
            mayus = t.isupper() and 4 <= len(t) <= 40 and re.fullmatch(r"[A-ZÁÉÍÓÚÑÜ \-,']+", t)
            return sola and ((l.tam >= self.B * 1.25 and len(t) < 70 and not t.endswith((",", ";")) and not t[:1].islower()) or bool(mayus))
        grande = l.tam >= self.B * 1.18
        if l.decorativa and l.tam >= self.B * 0.95:
            return True
        if grande and not FIN_FRASE.search(t[-1:] or "") or (grande and len(t) < 50):
            return True
        # negrita del tamaño del cuerpo, sola en su línea y separada del texto: subtítulo menor
        if l.negrita and len(t) < 60 and not t.endswith((",", ";")) and not re.search(r":\s*\S", t):
            sep_ant = ant is None or ant.pag != l.pag or (l.y0 - ant.y1) > 0.35 * l.tam or ant.col != l.col
            sig_no_neg = sig is None or not sig.negrita or sig.tam != l.tam
            return sep_ant and sig_no_neg and (sig is None or sig.pag != l.pag or sig.x0 <= l.x0 + 3)
        return False

    def _niveles(self, titulos):
        """Niveles por tamaño de letra. Los estilos que solo aparecen en portada/créditos (primeras 3 páginas o las 2 últimas) son nivel 0."""
        npag = self.doc.paginas
        estilos, pags = collections.Counter(), collections.defaultdict(set)
        for l in titulos:
            k = self._clave(l); estilos[k] += 1; pags[k].add(l.pag)
        niveles = {}
        resto = []
        for k in estilos:
            if all(pg <= 3 or pg > npag - 2 for pg in pags[k]) and k[0] >= self.B * 1.5:
                niveles[k] = 0
            else:
                resto.append(k)
        resto.sort(key=lambda k: (k[1], -k[0]))   # primero decorativos/grandes por tamaño, luego negritas de cuerpo
        n = 1
        for k in resto:
            niveles[k] = min(n, 4); n += 1
        return niveles

    def _clave(self, l):
        if l.ocr:
            return (30, 1) if l.tam >= self.B * 1.8 else (20, 1) if l.tam >= self.B * 1.25 else (round(self.B), 2)
        if l.decorativa or l.tam >= self.B * 1.18:
            return (round(l.tam), 1)
        return (round(l.tam), 2)

    # ---------- párrafos ----------
    def parrafos(self):
        L = self.doc.lineas
        es_tit = [self._candidato_titulo(l, L[i - 1] if i else None, L[i + 1] if i + 1 < len(L) else None) for i, l in enumerate(L)]
        titulos = [l for l, t in zip(L, es_tit) if t]
        niveles = self._niveles(titulos)
        # márgenes izquierdos por página y columna (para detectar sangrías)
        margen = {}
        for l in L:
            k = (l.pag, l.col)
            margen[k] = min(margen.get(k, 1e9), l.x0)
        derecha = {}
        for l in L:
            derecha.setdefault((l.pag, l.col), []).append(l.x1)
        derecha = {k: sorted(v)[int(len(v) * 0.85)] for k, v in derecha.items()}
        out, cur = [], None

        def cerrar():
            nonlocal cur
            if cur and cur.texto.strip():
                out.append(cur)
            cur = None

        for i, l in enumerate(L):
            ant = L[i - 1] if i else None
            if l.texto.startswith("⟦TABLA:"):
                cerrar()
                out.append(Parrafo("tabla", l.texto, [(l.texto, False, False)], l.pag, 0, [l]))
                continue
            if l.cuadro is not None:                      # un cuadro: conserva su texto, que las fichas de personaje necesitan
                cerrar(); q = Parrafo("cuadro", l.texto, [(l.texto, False, False)], l.pag, 0, [l]); q.cuadro = l.cuadro; out.append(q)
                continue
            if es_tit[i]:
                # títulos de varias líneas
                if cur and cur.tipo == "titulo" and ant is not None and es_tit[i - 1] and ant.pag == l.pag and self._clave(ant) == self._clave(l) and (l.y0 - ant.y1) < l.tam * 0.9:
                    cur.texto = unir(cur.texto, l.texto); cur.spans.append((" ", False, False)); cur.spans += [(l.texto, False, False)]; cur.lineas.append(l)
                    continue
                cerrar()
                cur = Parrafo("titulo", l.texto, [(l.texto, False, False)], l.pag, niveles.get(self._clave(l), 4), [l])
                continue
            tipo = "leer" if l.caja else "texto"
            nuevo = cur is None or cur.tipo == "titulo" or ant.cuadro is not None
            if not nuevo:
                gap = l.y0 - ant.y1 if ant.pag == l.pag and ant.col == l.col else 0
                cambio_col = ant.pag != l.pag or ant.col != l.col
                sangria = l.x0 > margen[(l.pag, l.col)] + 7 and (l.x0 - ant.x0) > 5 and not cambio_col
                if (cur.tipo == "leer") != (tipo == "leer"):
                    nuevo = True
                elif gap > max(3.5, 0.55 * l.tam):
                    nuevo = True
                elif cambio_col and FIN_FRASE.search(cur.texto) and (l.x0 > margen[(l.pag, l.col)] + 7 or l.texto[:1].isupper()):
                    nuevo = True
                elif sangria and FIN_FRASE.search(cur.texto):
                    nuevo = True
                elif VIÑETA.match(l.texto) or (NUMERADO.match(l.texto) and FIN_FRASE.search(cur.texto)):
                    nuevo = True
                elif _es_ficha(l.texto) or (re.match(r"^\d*d\d+\b", l.texto) and FIN_FRASE.search(cur.texto) and not cur.texto.endswith(":")):
                    nuevo = True
                elif abs(l.tam - ant.tam) > 1.2 and not l.ocr:
                    nuevo = True
                elif not cambio_col and l.texto[:1].isupper() and ant.x1 < derecha[(l.pag, l.col)] - (0.12 if max(len(ant.texto), len(l.texto)) < 45 else 0.3) * (derecha[(l.pag, l.col)] - margen[(l.pag, l.col)]) and not re.search(r"(?:[,;(-]|\b(?:de|del|la|el|los|las|y|o|a|en|con|un|una|por|para|que|su|al))$", ant.texto) \
                        and not l.ocr and not CAMPO_FICHA.search(cur.texto) and not CAMPO_FICHA.match(l.texto):
                    nuevo = True                          # la línea anterior se quedó corta: aquello acababa ahí (una lista sin viñetas, el final de un párrafo)
                if nuevo and l.ocr and not cambio_col and gap < 1.3 * l.tam and l.texto[:1].islower() and (cur.texto.endswith("-") or not FIN_FRASE.search(cur.texto)):
                    nuevo = False                          # el alto de las letras del OCR varía de una línea a otra
            if nuevo:
                cerrar()
                cur = Parrafo("lista" if VIÑETA.match(l.texto) else tipo, l.texto, list(l.spans), l.pag, 0, [l])
            else:
                cur.texto = unir(cur.texto, l.texto)
                if cur.spans and cur.spans[-1][0].endswith("­"):
                    t, b, it = cur.spans[-1]; cur.spans[-1] = (t[:-1], b, it)
                elif cur.spans and re.search(r"[a-záéíóúñü]-$", cur.spans[-1][0].rstrip()) and l.texto[:1].islower():
                    t, b, it = cur.spans[-1]; cur.spans[-1] = (t.rstrip()[:-1], b, it)
                elif not (cur.spans and re.search(r"[a-záéíóúñü]-$", cur.spans[-1][0].rstrip()) and l.texto[:1].isupper()):
                    cur.spans.append((" ", False, False))
                cur.spans += list(l.spans)
                cur.lineas.append(l)
        cerrar()
        # «títulos» larguísimos (contraportadas a cuerpo grande): son texto
        for p in out:
            if p.tipo == "titulo" and len(p.texto) > 120:
                p.tipo = "texto"
        # recuadros cortos (características, celdas sueltas): no son texto para leer
        for p in out:
            if p.tipo == "leer" and (len(p.texto) < 90 or re.search(r"\b(FUE|DES|CON)\s*:?\s*\d", p.texto) or _es_ficha(p.texto)):
                p.tipo = "texto"
        # tres o más líneas cortas seguidas son una lista
        k = 0
        while k < len(out):
            j = k
            while j < len(out) and out[j].tipo == "texto" and len(out[j].lineas) == 1 and len(out[j].texto) < 64 and not re.search(r"[.:]$", out[j].texto) and not CAMPO_FICHA.search(out[j].texto) and not re.match(r"^\W*\d+\W*$", out[j].texto) \
                    and out[j].pag == out[k].pag and not out[j].lineas[0].ocr and out[j].pag > 1:
                j += 1
            if j - k >= 3:
                for q in out[k:j]:
                    q.tipo = "lista"
            k = max(j, k + 1)
        # texto en cursiva (o negrita) de un párrafo entero y largo: para leer en voz alta
        for p in out:
            if p.tipo != "texto" or len(p.texto) < 120 or _es_ficha(p.texto):
                continue
            n = sum(len(t) for t, _, _ in p.spans) or 1
            cur_ = sum(len(t) for t, b, i in p.spans if i) / n
            neg = sum(len(t) for t, b, i in p.spans if b) / n
            if cur_ > 0.85 or (neg > 0.9 and len(p.texto) > 160):
                p.tipo = "leer"
        for p in out:
            p.texto = espacios(p.texto.replace("­", "")) if p.tipo not in ("tabla", "cuadro") else p.texto
            p.spans = [(t.replace("­", ""), b, i) for t, b, i in p.spans]
        _marcar_lectura(out)
        return out


def secciones(parrafos, titulo_doc=None):
    """Agrupa los párrafos bajo el título más reciente. Devuelve [{titulo, nivel, pag, parrafos}]."""
    out = [{"titulo": titulo_doc or "Introducción", "nivel": 1, "pag": 1, "parrafos": []}]
    for p in parrafos:
        if p.tipo == "titulo":
            out.append({"titulo": p.texto, "nivel": p.nivel, "pag": p.pag, "parrafos": [], "par": p})
        else:
            out[-1]["parrafos"].append(p)
    return [s for s in out if s["parrafos"] or s.get("par")]
