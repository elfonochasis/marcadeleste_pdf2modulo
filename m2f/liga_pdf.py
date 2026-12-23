"""Maquetador de los documentos de competición. Imita la maqueta de las aventuras de la Marca: portada a sangre con banda en la esquina, titulares
unciales, texto en Garamond justificado a dos columnas, recuadros grises en cursiva, fichas de criatura compactas y número de página en un adorno al pie.
Además coloca campos de formulario (texto, casillas y listas), para rellenar el PDF en el ordenador."""
import functools, io, math, os, random, re

NEGRO, GRIS, ROJO, TINTA_CAMPO = (.09, .08, .08), (.38, .37, .36), (.74, .12, .06), (.08, .16, .42)
FONDO_CAMPO, CAJA, CABECERA, RAYA = (.925, .945, .975), (.9, .9, .89), (.87, .865, .85), (.55, .54, .52)
COLORES = {"hielo": (44, 138, 142), "purpura": (58, 28, 96), "sangre": (112, 24, 26), "bosque": (38, 88, 52), "noche": (24, 52, 98), "arena": (156, 112, 46), "carbon": (38, 38, 42)}
POR_RANGO = {1: "hielo", 2: "purpura", 3: "sangre", 4: "carbon"}


def _dir():
    from .sistema import RAIZ
    return os.path.join(RAIZ, "data", "fuentes")


ARCHIVOS = {"r": "garamond.ttf", "i": "garamond-cursiva.ttf", "b": "garamond-negrita.ttf", "bi": "garamond-negrita-cursiva.ttf", "u": "uncial.ttf"}


# ------------------------------------------------------------------ división de palabras
_V = "aeiouáéíóúüAEIOUÁÉÍÓÚÜ"; _FUERTE = "aeoáéíóúAEOÁÉÍÓÚ"
_PAR = {"br", "bl", "cr", "cl", "dr", "fr", "fl", "gr", "gl", "pr", "pl", "tr", "ch", "ll", "rr", "qu", "gu"}


@functools.lru_cache(maxsize=20000)
def cortes(pal):
    """Posiciones por las que se puede partir una palabra española con un guion (nunca deja menos de 2 letras delante ni 3 detrás)."""
    m = re.fullmatch(r"([^\wáéíóúüñ]*)([a-záéíóúüñA-ZÁÉÍÓÚÑ]?[a-záéíóúüñ]+)([^\w]*)", pal)
    if not m or len(m.group(2)) < 6:
        return ()
    w = m.group(2); ini = len(m.group(1)); out = []; i = 0; n = len(w)
    nuc = []                                     # núcleos vocálicos
    while i < n:
        if w[i] in _V and not (w[i] in "uü" and i and w[i - 1] in "qg" and i + 1 < n and w[i + 1] in "eiéí"):
            j = i + 1
            while j < n and w[j] in _V and not (w[j] in _FUERTE and w[j - 1] in _FUERTE):
                j += 1
            nuc.append((i, j)); i = j
        else:
            i += 1
    for (a, b), (c, _) in zip(nuc, nuc[1:]):
        cons = w[b:c].lower()
        if not cons:
            continue                             # el hiato no se parte
        k = b if len(cons) == 1 or cons in _PAR else c - 2 if cons[-2:] in _PAR else c - 1
        if k >= 2 and n - k >= 3:
            out.append(ini + k)
    return tuple(out)


# ------------------------------------------------------------------ motor
class Motor:
    IZQ, ARR, ABA, CALLE = 46, 46, 62, 17

    def __init__(self, tam=10.5, rellenable=True, titulo=""):
        import pymupdf
        self.mu = pymupdf; self.doc = pymupdf.open(); self.tam = tam; self.rellenable = rellenable; self.titulo = titulo
        self.f = {k: pymupdf.Font(fontfile=os.path.join(_dir(), v)) for k, v in ARCHIVOS.items()}
        self.hoja = pymupdf.paper_rect("a4"); self.ancho = self.hoja.width - 2 * self.IZQ; self.fin = self.hoja.height - self.ABA
        self.col = (self.ancho - self.CALLE) / 2; self.p = None; self.tw = {}; self.y = self.ARR; self.w = {}; self.atomos = []; self.indice = []; self.nombres = set(); self.sin_pie = set(); self.guiones = {}; self.js = {}

    # ---- páginas
    def cierra(self):
        for color, tw in self.tw.items():
            tw.write_text(self.p, color=color)
        self.tw = {}

    def pagina(self, pie=True):
        self.cierra(); self.p = self.doc.new_page(width=self.hoja.width, height=self.hoja.height); self.y = self.ARR
        if not pie:
            self.sin_pie.add(self.p.number)
        return self.p

    def largo(self, t, est, tam):
        if est == "u":
            t = t.replace("H", "h")
        k = (t, est); w = self.w.get(k)
        if w is None:
            w = self.w[k] = self.f[est].text_length(t, fontsize=1)
        return w * tam

    def escribe(self, x, y, t, est="r", tam=None, color=NEGRO):
        tam = tam or self.tam
        if est == "u":
            t = t.replace("H", "h")          # la H mayúscula de la uncial se confunde con una D
        if t:
            if color not in self.tw:
                self.tw[color] = self.mu.TextWriter(self.hoja)
            self.tw[color].append((x, y), t, font=self.f[est], fontsize=tam)
        return x + self.largo(t, est, tam)

    def rect(self, x0, y0, x1, y1, borde=None, fondo=None, grosor=.6):
        self.p.draw_rect(self.mu.Rect(x0, y0, x1, y1), color=borde, fill=fondo, width=grosor if borde else 0)

    # ---- texto con formato: **negrita**, *cursiva*
    @staticmethod
    def trozos(t, base="r"):
        """[(palabra, estilo, va pegada a la anterior)]; None marca un salto de línea."""
        out = []
        for n, parr in enumerate(str(t if t is not None else "").replace("\t", " ").split("\n")):
            if n:
                out.append(None)
            pega = True
            for m in re.finditer(r"\*\*(.+?)\*\*|\*(?=\S)(.+?)(?<=\S)\*|([^*]+|\*)", parr):
                neg, cur, nor = m.groups(); txt = neg or cur or nor
                est = base if nor else {"r": "b", "i": "bi"}.get(base, base) if neg else {"r": "i", "i": "r", "b": "bi"}.get(base, base)
                for pal in re.findall(r"\s+|\S+", txt):
                    if pal.isspace():
                        pega = False
                    else:
                        out.append((pal, est, pega)); pega = True
        return out

    def lineas(self, t, tam, ancho, base="r", guiones=True):
        """→ [([(texto, estilo, espacio delante)], ancho natural, es la última del párrafo)]"""
        out, lin, w = [], [], 0
        esp = self.largo(" ", "r" if base != "u" else "u", tam)
        def suelta(ultima):
            nonlocal lin, w
            out.append((lin, w, ultima)); lin, w = [], 0
        for tr in self.trozos(t, base):
            if tr is None:
                suelta(True); continue
            pal, est, pega = tr
            while True:
                e = 0 if pega or not lin else esp; lp = self.largo(pal, est, tam)
                if w + e + lp <= ancho + .01:
                    lin.append((pal, est, e)); w += e + lp; break
                queda = ancho - w - e; corte = 0
                if guiones and base != "u" and queda > tam * 1.5:
                    corte = next((k for k in reversed(cortes(pal)) if self.largo(pal[:k] + "-", est, tam) <= queda), 0)
                if corte:
                    lin.append((pal[:corte] + "-", est, e)); w += e + self.largo(pal[:corte] + "-", est, tam); suelta(False); pal = pal[corte:]; pega = True
                elif lin:
                    if pega and len(lin) > 1 and lin[-1][2]:      # «(**palabra**»: los trozos pegados pasan juntos
                        ult = lin.pop(); w -= ult[2] + self.largo(ult[0], ult[1], tam); suelta(False); lin = [(ult[0], ult[1], 0)]; w = self.largo(ult[0], ult[1], tam)
                        if w + lp > ancho:
                            suelta(False)
                    else:
                        suelta(False); pega = True
                else:                                              # más larga que la columna
                    n = max(1, next((k for k in range(min(len(pal), int(ancho / tam * 5) + 2), 0, -1) if self.largo(pal[:k], est, tam) <= ancho), 1))
                    lin.append((pal[:n], est, 0)); suelta(False); pal = pal[n:]
                    if not pal:
                        break
        out.append((lin, w, True))
        return out

    def linea(self, l, x, y, ancho, tam, color=NEGRO, alinea="j"):
        lin, w, ult = l; huecos = sum(1 for _, _, e in lin if e); extra = 0
        if alinea == "j" and not ult and huecos and (ancho - w) / huecos < tam * .75:
            extra = (ancho - w) / huecos
        elif alinea == "c":
            x += (ancho - w) / 2
        elif alinea == "d":
            x += ancho - w
        for t, est, e in lin:
            x += e + (extra if e else 0)
            for tr in re.split("([☐■])", t):
                if tr == "☐":
                    self.rect(x, y - tam * .68, x + tam * .7, y + tam * .02, NEGRO, None, .7); x += tam * .95
                elif tr == "■":
                    self.rect(x, y - tam * .5, x + tam * .42, y - tam * .08, None, NEGRO); x += tam * .6
                else:
                    x = self.escribe(x, y, tr, est, tam, color)

    # ---- campos de formulario
    def nombre(self, n):
        base, k = n, 2
        while n in self.nombres:
            n = f"{base}_{k}"; k += 1
        self.nombres.add(n); return n

    def campo(self, tipo, nombre, r, valor="", ops=None, tam=None, varias=False, ayuda="", calc=None, alinea=0, fondo=True):
        """tipo: "texto", "casilla" o "lista". Si el documento no es rellenable se dibuja el hueco para escribir a mano."""
        x0, y0, x1, y1 = r
        if tipo == "casilla":
            l = min(x1 - x0, y1 - y0, 12); cx, cy = (x0 + x1) / 2, (y0 + y1) / 2; x0, y0, x1, y1 = cx - l / 2, cy - l / 2, cx + l / 2, cy + l / 2
        if not self.rellenable:
            if tipo == "casilla":
                self.rect(x0, y0, x1, y1, NEGRO, None, .7)
            elif valor and not calc:
                t = min(tam or self.tam, (y1 - y0) * .8)
                for k, l in enumerate(self.lineas(valor, t, x1 - x0 - 4)):
                    self.linea(l, x0 + 2, y0 + t * (1 + 1.15 * k), x1 - x0 - 4, t, alinea="i")
            return
        w = self.mu.Widget(); w.field_name = self.nombre(nombre); w.rect = self.mu.Rect(x0, y0, x1, y1); w.field_label = ayuda or nombre
        w.text_color = TINTA_CAMPO; w.border_width = 0
        if tipo == "casilla":
            w.field_type = self.mu.PDF_WIDGET_TYPE_CHECKBOX; w.border_color = NEGRO; w.border_width = .8; w.fill_color = (1, 1, 1); w.field_value = bool(valor)
        else:
            w.fill_color = FONDO_CAMPO if fondo else None; w.text_font = "TiRo"; w.text_fontsize = tam or max(6, min(self.tam, (y1 - y0) * .68))
            if tipo == "lista":
                w.field_type = self.mu.PDF_WIDGET_TYPE_COMBOBOX; w.choice_values = ops; w.field_value = valor or ops[0]
            else:
                w.field_type = self.mu.PDF_WIDGET_TYPE_TEXT; w.field_value = str(valor or "")
                if varias:
                    w.field_flags = self.mu.PDF_TX_FIELD_IS_MULTILINE
        if calc:
            w.script_calc = calc
        self.p.add_widget(w)
        if alinea and tipo == "texto":
            self.doc.xref_set_key(w.xref, "Q", str(alinea))
            if valor:
                w.update()                         # el aspecto se vuelve a dibujar ya centrado

    # ---- piezas que fluyen por las dos columnas: cada una es (alto, pinta(x, y), va con la siguiente, es un hueco)
    def a_lo_ancho(self, t, titular=0):
        """Titular o entradilla que ocupa toda la caja, para acompañar a una tabla ancha."""
        self.vuelca(); tam = {0: self.tam, 1: 20, 2: 14, 3: 11.5}[titular]; ls = self.lineas(t, tam, self.ancho, "u" if titular else "r"); alto = tam * (1.12 if titular else 1.18)
        if self.y + alto * len(ls) + (150 if titular else 0) > self.fin:
            self.pagina()
        if titular and self.y > self.ARR:
            self.y += 4
        if titular and titular < 3:
            self.indice.append((titular, t, self.p.number, self.y))
        for l in ls:
            self.linea(l, self.IZQ, self.y + tam * .88, self.ancho, tam, alinea="i" if titular else "j"); self.y += alto
        self.y += 3 if titular else 7

    def hueco(self, h):
        if self.atomos and self.atomos[-1][3]:
            h = max(h, self.atomos.pop()[0])
        self.atomos.append((h, None, False, True))

    def parrafo(self, t, base="r", tam=None, alinea="j", sangria=0, vineta=None, despues=None, color=NEGRO, junto=False, casilla=None):
        tam = tam or self.tam; alto = tam * 1.18; an = self.col - sangria; ls = self.lineas(t, tam, an, base); n = len(ls)
        for k, l in enumerate(ls):
            def pinta(x, y, l=l, k=k):
                if not k and vineta:
                    self.linea(([(vineta, "r", 0)], 0, True), x + 1, y + tam * .86, 20, tam, alinea="i")
                if not k and casilla:
                    self.campo("casilla", casilla, (x, y + 1, x + 11, y + 12), ayuda=re.sub(r"\*", "", str(t))[:80])
                self.linea(l, x + sangria, y + tam * .86, an, tam, color, alinea)
            self.atomos.append((alto, pinta, junto or (n > 1 and (k == 0 or k == n - 2)), False))
        self.hueco(tam * .55 if despues is None else despues)

    def titular(self, t, nivel=1):
        tam = {1: 20, 2: 14, 3: 11.5}[nivel]; ls = self.lineas(t, tam, self.col, "u"); self.hueco({1: 13, 2: 9, 3: 6}[nivel])
        for k, l in enumerate(ls):
            def pinta(x, y, l=l, k=k):
                if not k and nivel < 3:
                    self.indice.append((nivel, t, self.p.number, y))
                self.linea(l, x, y + tam * .9, self.col, tam, alinea="i")
            self.atomos.append((tam * 1.12, pinta, True, False))
        self.atomos.append(({1: 5, 2: 3, 3: 1}[nivel], lambda x, y: None, True, False))

    def recuadro(self, t):
        """Texto en cursiva sobre gris con filete, como los textos para leer en voz alta."""
        tam = self.tam; alto = tam * 1.18; ls = self.lineas(t, tam, self.col - 16, "i"); tope = int((self.fin - self.ARR - 40) // alto)
        for a in range(0, len(ls), tope):
            parte = ls[a:a + tope]; h = alto * len(parte) + 13
            def pinta(x, y, parte=parte, h=h):
                self.rect(x + 1, y, x + self.col - 1, y + h - 2, NEGRO, CAJA, 1.3)
                for k, l in enumerate(parte):
                    self.linea(l, x + 8, y + 5 + tam * .86 + k * alto, self.col - 16, tam)
            self.atomos.append((h, pinta, False, False))
        self.hueco(tam * .6)

    def fila_campo(self, etiqueta, nombre, alto=16, valor="", tipo="texto", ops=None, varias=False):
        def pinta(x, y):
            a = self.linea_etiqueta(x, y + 11, etiqueta)
            self.campo(tipo, nombre, (a + 4, y + 1, x + self.col, y + alto - 2), valor, ops, varias=varias, ayuda=etiqueta)
        self.atomos.append((alto + 1, pinta, False, False))

    def linea_etiqueta(self, x, y, t):
        return self.escribe(x, y, t, "b", self.tam) if t else x - 4

    # ---- tablas; una celda es texto o {"campo": tipo, "n": nombre, "v": valor, "ops": […], "calc": …}
    def _mide(self, r, xs, tam, cab=False, alto_min=0):
        c = []
        for k, t in enumerate(r):
            an = xs[k + 1] - xs[k] - 7
            c.append(t if isinstance(t, dict) else self.lineas(t, tam, an, "b" if cab else "r"))
        return c, max([alto_min, 15] + [len(l) * tam * 1.14 + 6 for l in c if not isinstance(l, dict)] + [l.get("alto", 15) for l in c if isinstance(l, dict)])

    def _fila(self, c, h, xs, dx, y, tam, fondo=None, alinea=None):
        for k, l in enumerate(c):
            a, b = xs[k] + dx, xs[k + 1] + dx
            self.rect(a, y, b, y + h, RAYA, fondo, .5)
            if isinstance(l, dict):
                if l.get("campo"):
                    self.campo(l["campo"], l["n"], (a + 1, y + 1, b - 1, y + h - 1), l.get("v", ""), l.get("ops"), l.get("tam") or min(tam + .5, 10), l.get("varias", False), l.get("ayuda", ""), l.get("calc"), l.get("alinea", 0), l.get("fondo", True))
            else:
                for j, x in enumerate(l):
                    self.linea(x, a + 3.5, y + 3 + tam * .86 + j * tam * 1.14, b - a - 7, tam, alinea=(alinea or {}).get(k, "i"))

    def tabla(self, cab, filas, anchos, tam=None, ancha=False, alinea=None, alto_min=0):
        """Estrecha: fluye en su columna. Ancha: cierra las columnas y ocupa toda la caja."""
        tam = tam or self.tam - 1.3; W = self.ancho if ancha else self.col; xs = [0]
        for a in anchos:
            xs.append(xs[-1] + W * a / sum(anchos))
        cb = self._mide(cab, xs, tam, True) if cab else None; med = [self._mide(r, xs, tam, alto_min=alto_min) for r in filas]
        if not ancha:
            if cb:
                self.atomos.append((cb[1], lambda x, y: self._fila(cb[0], cb[1], xs, x, y, tam, CABECERA, alinea), True, False))
            corta = sum(h for _, h in med) < 170        # las tablas pequeñas no se parten entre columnas
            for k, (c, h) in enumerate(med):
                if h > self.fin - self.ARR - 30:                 # fila más alta que la página: se recorta el texto que no cabe
                    n = int((self.fin - self.ARR - 40) // (tam * 1.14)); c = [l if isinstance(l, dict) else l[:n] for l in c]; h = n * tam * 1.14 + 6
                self.atomos.append((h, lambda x, y, c=c, h=h: self._fila(c, h, xs, x, y, tam, None, alinea), corta and k < len(med) - 1, False))
            self.hueco(8); return
        self.vuelca()
        def cabecera():
            if cb:
                self._fila(cb[0], cb[1], xs, self.IZQ, self.y, tam, CABECERA, alinea); self.y += cb[1]
        if self.y + (cb[1] if cb else 0) + (med[0][1] if med else 0) > self.fin:
            self.pagina()
        cabecera(); util = self.fin - self.ARR - (cb[1] if cb else 0)
        for c, h in med:
            while h > util:
                n = int((util - 6) // (tam * 1.14))
                if self.y > self.ARR + (cb[1] if cb else 0) + 1:
                    self.pagina(); cabecera()
                self._fila([l if isinstance(l, dict) else l[:n] for l in c], util, xs, self.IZQ, self.y, tam, None, alinea)
                c = [{} if isinstance(l, dict) else l[n:] or [([], 0, True)] for l in c]; h = max(len(l) for l in c if not isinstance(l, dict)) * tam * 1.14 + 6; self.pagina(); cabecera()
            if self.y + h > self.fin:
                self.pagina(); cabecera()
            self._fila(c, h, xs, self.IZQ, self.y, tam, None, alinea); self.y += h
        self.y += 10

    def _llena(self, i, H):
        """Cuántas piezas desde `i` caben en una columna de alto H, sin dejar un titular suelto al final."""
        a = self.atomos
        while i < len(a) and a[i][3]:
            i += 1                                        # los huecos no abren columna
        ini, y, k, bueno = i, 0, i, i
        while k < len(a) and (y + a[k][0] <= H + .01 or a[k][3]):
            y += a[k][0]; k += 1
            if not a[k - 1][2]:
                bueno = k
        if k >= len(a):
            bueno = k
        self.forzado = bueno <= ini < k
        return ini, bueno if bueno > ini else k

    def _pinta(self, i, j, x):
        y = self.y
        for h, f, _, _ in self.atomos[i:j]:
            if f:
                f(x, y)
            y += h
        return y

    def vuelca(self):
        """Reparte lo acumulado en dos columnas; en la última página quedan igualadas."""
        a = self.atomos
        while a and a[-1][3]:
            a.pop()
        i = 0
        while i < len(a):
            disp = self.fin - self.y
            if disp < 80:
                self.pagina(); disp = self.fin - self.y
            total = sum(x[0] for x in a[i:])
            H = None
            if total / 2 <= disp:
                h = total / 2
                while h <= disp:
                    _, j = self._llena(i, h); roto = self.forzado; _, k = self._llena(j, h)
                    if k >= len(a) and not roto:
                        H = h; break
                    h += 5
            if H is None:
                H = disp
            i0, j = self._llena(i, H)
            if j == i0:                                    # una pieza más alta que lo que queda
                if self.y > self.ARR + 1:
                    self.pagina(); continue
                j = i0 + 1
            y1 = self._pinta(i0, j, self.IZQ); k0, k = self._llena(j, H); y2 = self._pinta(k0, k, self.IZQ + self.col + self.CALLE)
            i = k
            if i < len(a):
                self.pagina()
            else:
                self.y = max(y1, y2) + 10
        self.atomos = []

    # ---- acabado
    def adorno(self, p, n):
        """Número de página en una placa entre dos espadas."""
        cx, cy = self.hoja.width / 2, self.hoja.height - 35; s = p.new_shape(); P = self.mu.Point
        for d in (-1, 1):
            g = cx + d * 25
            s.draw_polyline([P(g + d * 3, cy - 1.9), P(g + d * 58, cy - 1.2), P(g + d * 66, cy), P(g + d * 58, cy + 1.2), P(g + d * 3, cy + 1.9)]); s.finish(fill=GRIS, color=GRIS, width=.3, closePath=True)
            s.draw_line(P(g + d * 6, cy), P(g + d * 56, cy)); s.finish(color=(1, 1, 1), width=.4)
            s.draw_polyline([P(g + d * 1, cy - 7), P(g + d * 3.4, cy - 6), P(g + d * 3.4, cy + 6), P(g + d * 1, cy + 7)]); s.finish(fill=NEGRO, color=NEGRO, width=.3, closePath=True)
        s.draw_polyline([P(cx - 24, cy - 6), P(cx - 17, cy - 10), P(cx + 17, cy - 10), P(cx + 24, cy - 6), P(cx + 24, cy + 6), P(cx + 17, cy + 10), P(cx - 17, cy + 10), P(cx - 24, cy + 6)])
        s.finish(fill=(1, 1, 1), color=NEGRO, width=1.4, closePath=True)
        s.draw_polyline([P(cx - 21, cy - 4.6), P(cx - 16, cy - 7.6), P(cx + 16, cy - 7.6), P(cx + 21, cy - 4.6), P(cx + 21, cy + 4.6), P(cx + 16, cy + 7.6), P(cx - 16, cy + 7.6), P(cx - 21, cy + 4.6)]); s.finish(color=GRIS, width=.4, closePath=True)
        s.commit()
        tw = self.mu.TextWriter(self.hoja); t = str(n); tw.append((cx - self.largo(t, "u", 11) / 2, cy + 3.9), t, font=self.f["u"], fontsize=11); tw.write_text(p, color=NEGRO)

    def bytes(self, pie, guion=None):
        self.vuelca(); self.cierra(); n = 0
        for p in self.doc:
            n += 1
            if p.number in self.sin_pie:
                continue
            self.adorno(p, n); tw = self.mu.TextWriter(self.hoja); t = pie[:80]
            tw.append((self.hoja.width - self.IZQ - self.largo(t, "i", 7.5), self.hoja.height - 14), t, font=self.f["i"], fontsize=7.5); tw.write_text(p, color=GRIS)
        toc = []
        for niv, t, pg, _ in sorted(self.indice, key=lambda x: (x[2],)):
            toc.append([niv if toc else 1, re.sub(r"\*", "", t), pg + 1])
        if toc:
            self.doc.set_toc(toc)
        if guion and self.rellenable:                      # funciones comunes de los campos calculados
            x = self.doc.get_new_xref(); self.doc.update_object(x, "<<>>"); self.doc.update_stream(x, guion.encode("latin-1", "replace")); a = self.doc.get_new_xref(); self.doc.update_object(a, f"<</S/JavaScript/JS {x} 0 R>>")
            self.doc.xref_set_key(self.doc.pdf_catalog(), "Names", f"<</JavaScript<</Names[(marca2foundry) {a} 0 R]>>>>")
        self.doc.set_metadata({"title": self.titulo, "creator": "marca2foundry", "author": ""}); self.doc.xref_set_key(self.doc.pdf_catalog(), "Lang", "(es-ES)")
        try:
            self.doc.subset_fonts()
        except Exception:      # sin fontTools: pesa algo más, nada más
            pass
        return self.doc.tobytes(garbage=3, deflate=True)


# ------------------------------------------------------------------ portada
def _textura(rgb, semilla):
    """Fondo con aspecto de papel teñido: ruido suave y viñeta."""
    import numpy as np
    from PIL import Image
    r = np.random.default_rng(semilla); W, H = 620, 877; ac = np.zeros((H, W), "float32")
    for n, peso in ((5, 1), (11, .6), (26, .35), (70, .2), (200, .1)):
        g = Image.fromarray((r.random((int(n * 1.41) + 2, n + 2)) * 255).astype("uint8")).resize((W, H), Image.BICUBIC); ac += np.asarray(g, "float32") / 255 * peso
    ac = (ac - ac.min()) / (ac.max() - ac.min()); y, x = np.mgrid[0:H, 0:W]; v = 1 - .42 * (((x / W - .5) * 1.5) ** 2 + ((y / H - .5) * 1.5) ** 2)
    m = (.62 + .62 * ac) * v; im = np.clip(np.array(rgb, "float32")[None, None] * m[..., None] + 16 * (ac[..., None] > .72), 0, 255).astype("uint8")
    b = io.BytesIO(); Image.fromarray(im).save(b, "JPEG", quality=82); return b.getvalue()


def _mapa(g, r, semilla):
    """Ilustración propia: plano de mazmorra generado con el título, para que cada aventura tenga el suyo."""
    rnd = random.Random(semilla); mu = g.mu; p = g.p; c = 11.5; nx, ny = int(r.width // c), int(r.height // c); ox, oy = r.x0 + (r.width - nx * c) / 2, r.y0 + (r.height - ny * c) / 2
    roca, luz, tr = (.09, .24, .38), (.93, .95, .94), (.62, .74, .82); libre = set(); salas = []
    for _ in range(900):
        w, h = rnd.choice([4, 5, 5, 6, 7, 9]), rnd.choice([3, 4, 5, 5, 6]); x, y = rnd.randint(1, nx - w - 1), rnd.randint(1, ny - h - 1)
        if (x + w <= nx - 6 or y + h <= ny - 6) and all(x + w + 2 <= a or a + b + 2 <= x or y + h + 2 <= q or q + d + 2 <= y for a, q, b, d in salas):
            salas.append((x, y, w, h))
        if len(salas) >= 11:
            break
    for x, y, w, h in salas:
        redonda = w == h or (w >= 5 and h >= 5 and rnd.random() < .35)
        for i in range(w):
            for j in range(h):
                if not redonda or ((i + .5 - w / 2) / (w / 2)) ** 2 + ((j + .5 - h / 2) / (h / 2)) ** 2 <= 1.12:
                    libre.add((x + i, y + j))
    cen = [(x + w // 2, y + h // 2) for x, y, w, h in salas]; unidas = [0]; resto = list(range(1, len(salas)))
    def pasillo(a, b):
        x, y = a
        while x != b[0]:
            libre.add((x, y)); x += 1 if b[0] > x else -1
        while y != b[1]:
            libre.add((x, y)); y += 1 if b[1] > y else -1
    while resto:
        i, j = min(((i, j) for i in unidas for j in resto), key=lambda k: abs(cen[k[0]][0] - cen[k[1]][0]) + abs(cen[k[0]][1] - cen[k[1]][1])); pasillo(cen[i], cen[j]); unidas.append(j); resto.remove(j)
    if len(cen) > 4:
        pasillo(cen[0], cen[-1])
    p.draw_rect(r, color=None, fill=roca); s = p.new_shape()
    for k in range(int((r.width + r.height) // 5)):                    # rayado de la roca
        d = k * 5; a = mu.Point(r.x0 + min(d, r.width), r.y0 + max(0, d - r.width)); b = mu.Point(r.x0 + max(0, d - r.height), r.y0 + min(d, r.height)); s.draw_line(a, b)
    s.finish(color=(.16, .33, .49), width=.5)
    for i, j in libre:
        s.draw_rect(mu.Rect(ox + i * c, oy + j * c, ox + (i + 1) * c, oy + (j + 1) * c))
    s.finish(color=tr, fill=luz, width=.45)
    for i, j in libre:
        x0, y0, x1, y1 = ox + i * c, oy + j * c, ox + (i + 1) * c, oy + (j + 1) * c
        for v, a, b in (((i - 1, j), (x0, y0), (x0, y1)), ((i + 1, j), (x1, y0), (x1, y1)), ((i, j - 1), (x0, y0), (x1, y0)), ((i, j + 1), (x0, y1), (x1, y1))):
            if v not in libre:
                s.draw_line(mu.Point(a), mu.Point(b))
    s.finish(color=(.03, .1, .18), width=1.7, lineCap=1)
    s.commit()
    for k, (x, y) in enumerate(cen):
        t = str(k + 1); g.escribe(ox + (x + .5) * c - g.largo(t, "u", 13) / 2, oy + (y + .5) * c + 4.5, t, "u", 13, (.05, .16, .27))
    rx, ry = r.x1 - 34, r.y1 - 34; s = p.new_shape()                   # rosa de los vientos
    s.draw_circle(mu.Point(rx, ry), 21); s.finish(color=luz, fill=roca, width=1)
    for k in range(8):
        a = k * math.pi / 4; l = 18 if k % 2 == 0 else 10; q = [mu.Point(rx + math.sin(a) * l, ry - math.cos(a) * l), mu.Point(rx + math.sin(a + .4) * 4.2, ry - math.cos(a + .4) * 4.2), mu.Point(rx, ry), mu.Point(rx + math.sin(a - .4) * 4.2, ry - math.cos(a - .4) * 4.2)]
        s.draw_polyline(q); s.finish(color=luz, fill=luz if k % 2 == 0 else None, width=.5, closePath=True)
    s.commit()


def portada(g, titulo, liga, codigo, subtitulo, banda, gancho, color="hielo", imagen=None):
    mu = g.mu; p = g.pagina(pie=False); W, H = g.hoja.width, g.hoja.height; sem = sum(ord(c) * (k + 7) for k, c in enumerate(titulo)); rgb = COLORES[color]
    p.insert_image(g.hoja, stream=_textura(rgb, sem)); blanco, amar = (1, 1, 1), (1, .86, .2)
    def centro(t, y, est, tam, col, sombra=True):
        x = (W - g.largo(t, est, tam)) / 2
        if sombra:
            g.escribe(x + tam * .045, y + tam * .045, t, est, tam, (0.02, .02, .03))
            tw = g.tw.pop((0.02, .02, .03)); tw.write_text(p, color=(0.02, .02, .03), opacity=.55)
        g.escribe(x, y, t, est, tam, col)
    # banda roja de la esquina
    s = p.new_shape(); s.draw_polyline([mu.Point(W - 188, 0), mu.Point(W - 104, 0), mu.Point(W, 104), mu.Point(W, 188)]); s.finish(fill=ROJO, color=(.35, .04, .02), width=1, closePath=True); s.commit()
    medio = mu.Point(W - 73, 73)
    for k, t in enumerate(banda):
        tw = mu.TextWriter(g.hoja); tam = min(10.5, 175 / max(1, g.largo(t, "b", 1))); tw.append((medio.x - g.largo(t, "b", tam) / 2, medio.y - 2 + (k - (len(banda) - 1) / 2) * 13 + 5), t, font=g.f["b"], fontsize=tam); tw.write_text(p, color=amar, morph=(medio, mu.Matrix(-45)))
    x = W - 22 - g.largo(codigo, "b", 13); g.escribe(x + 12, 20, codigo, "b", 13, amar)
    # cabecera: nombre de la liga entre dos filetes
    tam = min(27, 330 / g.largo(liga, "u", 1)); centro(liga, 92, "u", tam, amar); an = g.largo(liga, "u", tam)
    for d in (-1, 1):
        cx = W / 2 + d * (an / 2 + 32); s = p.new_shape(); s.draw_line(mu.Point(cx - 18, 84), mu.Point(cx + 18, 84)); s.finish(color=amar, width=1.2); s.draw_polyline([mu.Point(cx, 79.5), mu.Point(cx + 4.5, 84), mu.Point(cx, 88.5), mu.Point(cx - 4.5, 84)]); s.finish(fill=amar, color=amar, closePath=True); s.commit()
    tam = 45
    while tam > 20 and (len(ls := g.lineas(titulo, tam, W - 120, "u")) > 2 or max(l[1] for l in ls) > W - 116 or any(len(t) > 3 and g.largo(t, "u", tam) > W - 118 for t in titulo.split())):
        tam -= 2
    ls = g.lineas(titulo, tam, W - 116, "u"); y = 172 if len(ls) == 1 else 152
    for lin, w, _ in ls:
        centro(" ".join(t for t, _, _ in lin), y, "u", tam, blanco); y += tam * 1.06
    y += 1 - tam * .55
    for k in range(60):                                          # filete que se desvanece hacia los lados
        a = 1 - abs(k - 29.5) / 30; p.draw_line(mu.Point(W / 2 - 180 + k * 6, y), mu.Point(W / 2 - 174 + k * 6, y), color=blanco, width=.6 + 2 * a, stroke_opacity=a)
    centro(subtitulo, y + 20, "b", 14.5, blanco); arriba = y + 36
    lt = g.lineas(gancho, 12.5, W - 76, "b"); alto = len(lt) * 16; abajo = H - 92 - alto; m = mu.Rect(36, arriba, W - 36, abajo - 24)
    if imagen:
        from PIL import Image, ImageOps
        im = ImageOps.exif_transpose(Image.open(imagen)).convert("RGB"); im = ImageOps.fit(im, (int(m.width * 2.4), int(m.height * 2.4)), Image.LANCZOS); b = io.BytesIO(); im.save(b, "JPEG", quality=86); p.insert_image(m, stream=b.getvalue())
    else:
        _mapa(g, m, sem)
    p.draw_rect(m, color=(0, 0, 0), width=4); p.draw_rect(m + (2.5, 2.5, -2.5, -2.5), color=blanco, width=1)
    for k, l in enumerate(lt):
        g.linea(l, 38, abajo + k * 16, W - 76, 12.5, blanco)
    cx, cy = W / 2, H - 46; s = p.new_shape(); q = [mu.Point(cx, cy - 26), mu.Point(cx + 20, cy - 20), mu.Point(cx + 18, cy + 6), mu.Point(cx, cy + 25), mu.Point(cx - 18, cy + 6), mu.Point(cx - 20, cy - 20)]      # escudo con dos espadas
    s.draw_polyline(q); s.finish(fill=blanco, color=(.05, .05, .06), width=2, closePath=True)
    for d in (-1, 1):
        a, b = mu.Point(cx - d * 10, cy + 9), mu.Point(cx + d * 11, cy - 15); s.draw_line(a, b); s.finish(color=(.05, .05, .06), width=2.4, lineCap=1); s.draw_line(mu.Point(cx - d * 11.5, cy + 1.5), mu.Point(cx - d * 3.5, cy + 8.5)); s.finish(color=(.05, .05, .06), width=2, lineCap=1)
    s.commit()
