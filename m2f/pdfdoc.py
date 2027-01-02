"""Lectura del PDF: líneas con posición, fuente y estilo, en orden de lectura (una o dos columnas).
Las páginas sin capa de texto (escaneadas o con el texto incrustado como imagen) se pasan por OCR (tesseract, español)."""
import collections, os, re, tempfile, unicodedata
from .externos import binario, ejecutar
from dataclasses import dataclass, field
import pymupdf

DECORATIVAS = re.compile(r"zial|uncial|calvera|forgotten|uighur|celtic|gothic|blackletter|morris|caslon.?antique|trajan|cinzel|augusta|ringbearer|breakaway", re.I)


@dataclass
class Linea:
    pag: int                 # 1-based
    x0: float
    y0: float
    x1: float
    y1: float
    texto: str
    tam: float               # tamaño de letra (pt)
    fuente: str
    negrita: bool = False
    cursiva: bool = False
    spans: list = field(default_factory=list)   # [(texto, negrita, cursiva)]
    caja: int = 0            # dentro de un recuadro sombreado (texto para leer en voz alta)
    ocr: bool = False
    col: int = 0             # 0 = izquierda / ancho completo, 1 = derecha
    celdas: list = field(default_factory=list)   # [(x0, x1, texto)] si la línea tiene huecos grandes (fila de una tabla)
    cuadro: int = None       # ancla de un cuadro: su número

    @property
    def decorativa(self):
        return bool(DECORATIVAS.search(self.fuente))


@dataclass
class Documento:
    ruta: str
    lineas: list
    paginas: int
    ancho: float
    alto: float
    cuerpo: float            # tamaño de letra del cuerpo de texto
    fuente_cuerpo: str
    paginas_ocr: list
    pdf: object = None
    primera: int = 1         # en un PDF recortado (aventuras.py), la primera página que no está en blanco


def _estilo(span):
    f = span["font"]; fl = span["flags"]
    negrita = bool(fl & 16) or bool(re.search(r"bold|black|heavy|smbd|semibold|demi", f, re.I))
    cursiva = bool(fl & 2) or bool(re.search(r"italic|oblique|-it\b|it$|smbdit", f, re.I))
    return negrita, cursiva


def _cajas_sombreadas(page):
    """Rectángulos rellenos de color claro (no blanco) que suelen enmarcar el texto para leer en voz alta."""
    out = []                                   # [(rectángulo, 1 = claro | 2 = oscuro translúcido)]
    if not page.get_text("text").strip():
        return out
    try:
        dibujos = page.get_cdrawings()   # versión rápida (sin objetos Python por cada trazo)
    except Exception:  # noqa: BLE001
        return out
    area = page.rect.width * page.rect.height
    for d in dibujos:
        fill = d.get("fill")
        if not fill or d.get("type") not in ("f", "fs"):
            continue
        r = pymupdf.Rect(d["rect"])
        if r.width < 120 or r.height < 25 or r.get_area() > 0.9 * area:
            continue
        lum = sum(fill[:3]) / 3 if len(fill) >= 3 else fill[0]
        if 0.55 < lum < 0.985:
            out.append((r, 1))
        elif lum <= 0.55 and r.width > 150 and len(d.get("items", [])) <= 8:       # fondo oscuro translúcido: con el texto encima en negro, se ve gris
            tx = [s for b in page.get_text("dict", clip=r)["blocks"] for l in b.get("lines", []) for s in l["spans"] if s["text"].strip()]
            n = sum(len(s["text"]) for s in tx)
            if n > 60 and sum(len(s["text"]) for s in tx if sum(pymupdf.sRGB_to_pdf(s["color"])) / 3 < 0.35) > 0.9 * n:
                out.append((r, 2))
    return out


_PRIVADO = re.compile("[\ue000-\uf8ff]")
_SIMBOLOS = {"\uf0b7": "•", "\uf0a7": "•", "\uf0d8": "•", "\uf0e0": "→", "\uf0fc": "✓", "\uf04a": "", "\uf020": " "}      # Symbol y Wingdings
_LIGADURAS = ("st", "ct", "sp", "et", "as", "at", "is", "us", "es", "os", "fi", "fl", "ff", "ffi", "ti", "tt", "th", "ch", "ck", "ll", "rr", "qu", "de", "en", "er", "an", "on", "ar", "or", "in", "un", "al", "el", "le", "la", "tr", "ta", "te", "sh", "ss", "ce", "ci", "it", "ra", "re") + tuple("vgbcdfjlmnpqrstzaeiou")


def _ligaduras(pdf):
    """Letras unidas de fuentes decorativas que el PDF guarda en códigos privados («e\ue25f a» por «esta»): se deduce qué letras son probando cuáles
    forman palabras conocidas. → {carácter: letras}"""
    txt = " ".join(p.get_text() for p in pdf)
    raros = collections.Counter(_PRIVADO.findall(txt))
    if not raros:
        return {}
    from . import sistema
    voc = set(re.findall(r"[a-záéíóúñü]{2,}", str(sistema.cargar_referencia().get("objetos", "")).lower())) | set(re.findall(r"[a-záéíóúñü]{2,}", str(sistema.cargar_referencia().get("actores", "")).lower()))
    with open(os.path.join(sistema.RAIZ, "data", "palabras.txt"), encoding="utf-8") as f:
        voc |= set(f.read().split())
    voc |= set(re.findall(r"(?<![\ue000-\uf8ff ] )\b[a-záéíóúñü]{3,}\b(?![\ue000-\uf8ff])", txt.lower()))
    mapa = {k: v for k, v in _SIMBOLOS.items() if k in raros}
    for _ in range(3):                                 # las palabras con dos ligaduras se resuelven cuando ya se conoce una
        t = _con_ligaduras(txt, mapa)
        for c, _n in raros.most_common(80):
            if c in mapa:
                continue
            pal = collections.Counter((a.lower(), b.lower()) for a, b in re.findall(rf"([A-Za-zÁÉÍÓÚÑáéíóúñü]*){c} ?([a-záéíóúñü]*)", t) if len(a + b) > 1)
            if not pal:
                continue
            nota = {l: sum(min(n, 3) for (a, b), n in pal.items() if len(a + l + b) > 3 and (a + l + b in voc or (l == "is" and not b and a[-1:] in "áé" and len(a) > 2))) for l in _LIGADURAS}
            l = max(nota, key=nota.get)
            if nota[l] >= max(1, 0.34 * sum(min(n, 3) for n in pal.values())):
                mapa[c] = l
    return mapa


def _con_ligaduras(t, mapa):
    """Sustituye cada ligadura por sus letras y quita el espacio que deja detrás."""
    return _PRIVADO.sub(lambda m: mapa.get(m.group()[0], m.group()), re.sub("([\ue000-\uf8ff]) ", lambda m: m.group(1) if m.group(1) in mapa else m.group(), t)) if mapa else t


def _lineas_texto(page, pn, lig=None):
    cajas = _cajas_sombreadas(page)
    out, palabras = [], None
    for b in page.get_text("dict", flags=pymupdf.TEXT_PRESERVE_WHITESPACE | pymupdf.TEXT_MEDIABOX_CLIP)["blocks"]:
        if b["type"] != 0:
            continue
        for l in b["lines"]:
            if abs(l["dir"][1]) > 0.2:      # texto girado (lomos, marcas de agua)
                continue
            spans = [s for s in l["spans"] if s["text"].strip()]
            if not spans:
                continue
            if lig or any("ﬀ" <= c <= "ﬄ" for s in l["spans"] for c in s["text"]):
                for s in l["spans"]:
                    s["text"] = re.sub("([\ufb00-\ufb04]) (?=[a-záéíóúñü])", r"\1", _con_ligaduras(s["text"], lig or {}))
                spans = [s for s in l["spans"] if s["text"].strip()]
            txt = "".join(s["text"] for s in l["spans"]).replace("\xad", "­")
            txt = re.sub(r"\s+", " ", txt).strip()
            if not txt:
                continue
            principal = max(spans, key=lambda s: len(s["text"]))
            neg = [(_estilo(s), len(s["text"])) for s in spans]
            total = sum(n for _, n in neg) or 1
            negrita = sum(n for (st, n) in neg if st[0]) / total > 0.6
            cursiva = sum(n for (st, n) in neg if st[1]) / total > 0.6
            bb = pymupdf.Rect(l["bbox"])
            caja = next((k for r, k in cajas if r.contains(pymupdf.Point((bb.x0 + bb.x1) / 2, (bb.y0 + bb.y1) / 2))), 0)
            out.append(Linea(pn + 1, bb.x0, bb.y0, bb.x1, bb.y1, txt, round(principal["size"], 1), principal["font"], negrita, cursiva,
                             [(re.sub(r"\s+", " ", s["text"]), *_estilo(s)) for s in l["spans"] if s["text"]], caja))
            if re.search(r"\S(?:\s{2,}|\t)\S", "".join(s["text"] for s in l["spans"])):
                if palabras is None:
                    palabras = page.get_text("words")
                out[-1].celdas = _celdas([w for w in palabras if bb.x0 - 1 <= w[0] and w[2] <= bb.x1 + 1 and bb.y0 - 1 <= (w[1] + w[3]) / 2 <= bb.y1 + 1], principal["size"], lig)
    return _con_vinetas(out)


def _con_vinetas(ls):
    """Junta cada viñeta suelta con la línea que tiene a su derecha."""
    fuera = set()
    for v in ls:
        if not re.fullmatch(r"[•●▪■◦·▶►✦❖]", v.texto):
            continue
        yc = (v.y0 + v.y1) / 2
        d = min((l for l in ls if l is not v and id(l) not in fuera and abs((l.y0 + l.y1) / 2 - yc) < 0.6 * max(l.tam, 6) and -2 < l.x0 - v.x1 < 45), key=lambda l: l.x0, default=None)
        if d and not re.match(r"[•●▪■◦]", d.texto):
            d.texto = "• " + d.texto; d.spans = [("• ", False, False)] + d.spans; d.celdas = []; fuera.add(id(v))
    return [l for l in ls if id(l) not in fuera]


def _celdas(ws, tam, lig):
    """Parte una línea por sus huecos grandes. → [(x0, x1, texto)] o [] si es texto corrido"""
    out = []
    for w in sorted(ws, key=lambda w: w[0]):
        t = _con_ligaduras(w[4], lig or {})
        if out and w[0] - out[-1][1] < 0.95 * tam:
            out[-1] = (out[-1][0], w[2], out[-1][2] + " " + t)
        else:
            out.append((w[0], w[2], t))
    return out if len(out) > 1 else []


def _texto_dibujado(page):
    """¿Tiene la página letras convertidas en trazos (el PDF las muestra pero no las guarda como texto)?"""
    try:
        n = sum(1 for d in page.get_cdrawings() if 2 < d["rect"][3] - d["rect"][1] < 16 and 0.5 < d["rect"][2] - d["rect"][0] < 16)
    except Exception:  # noqa: BLE001
        return False
    return n > 500


def motor_ocr():
    """Con qué se leen las páginas escaneadas: "tesseract" (más rápido) si está instalado; si no, "incluido" (m2f/ocr.py); None si no hay ninguno.
    M2F_OCR_MOTOR=incluido|tesseract obliga a uno."""
    from . import ocr
    quiere = os.environ.get("M2F_OCR_MOTOR", "auto")
    if quiere == "incluido" and ocr.disponible():
        return "incluido"
    if quiere != "incluido" and binario("tesseract"):
        return "tesseract"
    return "incluido" if quiere != "tesseract" and ocr.disponible() else None


def _ocr_incluido(page, pn, dpi=200, minimo=0.72):
    """Lo mismo que _ocr_pagina con el OCR incluido en el programa."""
    from PIL import Image
    from . import ocr
    pix = page.get_pixmap(dpi=dpi, alpha=False); k = 72.0 / dpi
    renglones = ocr.leer(Image.frombytes("RGB", (pix.width, pix.height), pix.samples))
    confs = [r["confianza"] for r in renglones for _ in re.findall(r"[A-Za-zÁÉÍÓÚáéíóúñÑ]{3,}", r["texto"])]
    if len(confs) < 25 or sum(confs) / len(confs) < minimo:
        return []
    out = []; altos = sorted((r["caja"][3] - r["caja"][1]) * k for r in renglones)
    def cuerpo(h):      # la caja de un renglón baila un punto arriba o abajo: el tamaño es el de los renglones de su altura
        v = [a for a in altos if 0.86 * h <= a <= 1.16 * h]
        return round(v[len(v) // 2] * 2) / 2
    for r in renglones:
        x0, y0, x1, y1 = (v * k for v in r["caja"]); txt = unicodedata.normalize("NFC", r["texto"])
        if r["confianza"] < 0.5 or not txt:
            continue
        out.append(Linea(pn + 1, x0, y0, x1, y1, txt, cuerpo(y1 - y0), "OCR", spans=[(txt, False, False)], ocr=True,
                         celdas=_celdas([(a * k, 0, b * k, 0, w) for a, b, w in r["palabras"]], (y1 - y0) * 1.2, None)))
    return out


def _ocr_pagina(page, pn, dpi=300, minimo=60):
    """OCR de una página con tesseract (TSV). Devuelve líneas con el alto de línea como «tamaño».
    Si la confianza media es baja (mapas, ilustraciones, portadas), devuelve [] para no meter basura."""
    motor = motor_ocr()
    if motor == "incluido":
        return _ocr_incluido(page, pn)
    if not motor:
        return []
    pix = page.get_pixmap(dpi=dpi)
    with tempfile.TemporaryDirectory() as td:
        img = os.path.join(td, "p.png"); pix.save(img)
        r = ejecutar([binario("tesseract"), img, "-", "-l", "spa", "--psm", "3", "tsv"])
    filas = collections.OrderedDict()
    k = 72.0 / dpi
    confs = []
    for row in (r.stdout or "").splitlines()[1:]:
        c = row.split("\t")
        if len(c) < 12 or c[0] != "5" or not c[11].strip():
            continue
        try:
            conf = float(c[10])
        except ValueError:
            conf = 0
        if re.search(r"[A-Za-zÁÉÍÓÚáéíóúñÑ]{3,}", c[11]):
            confs.append(conf)
        if conf < 20:
            continue
        key = (int(c[2]), int(c[3]), int(c[4]))
        x, y, w, h = (int(v) for v in c[6:10])
        filas.setdefault(key, []).append((x, y, w, h, c[11]))
    if len(confs) < 25 or sum(confs) / len(confs) < minimo:
        return []
    out = []
    for words in filas.values():
        x0 = min(w[0] for w in words) * k; y0 = min(w[1] for w in words) * k
        x1 = max(w[0] + w[2] for w in words) * k; y1 = max(w[1] + w[3] for w in words) * k
        alto = sorted(w[3] for w in words)[len(words) // 2] * k
        txt = unicodedata.normalize("NFC", re.sub(r"\s+", " ", " ".join(w[4] for w in words)).strip())
        if txt:
            out.append(Linea(pn + 1, x0, y0, x1, y1, txt, round(alto * 1.35, 1), "OCR", spans=[(txt, False, False)], ocr=True,
                             celdas=_celdas([(w[0] * k, 0, (w[0] + w[2]) * k, 0, w[4]) for w in words], alto * 1.6, None)))
    return out


def _orden_lectura(lineas, ancho):
    """Orden de lectura en dos columnas: las líneas de ancho completo separan franjas; en cada franja, primero la columna izquierda."""
    mid = ancho / 2
    def tipo(l):
        if l.x1 <= mid + 12:
            return 0
        if l.x0 >= mid - 12:
            return 1
        return 2
    lineas = sorted(lineas, key=lambda l: (l.y0, l.x0))
    # ¿hay realmente dos columnas en la página?
    t = [tipo(l) for l in lineas]
    if t.count(1) < 3 or t.count(0) < 3:
        for l in lineas:
            l.col = 0
        return lineas
    out, franja = [], []
    def lado(l):
        # una línea que cruza un poco el centro (p. ej. una celda de tabla larga) va a la columna donde tiene más ancho;
        # antes se perdía
        t = tipo(l)
        return t if t < 2 else (0 if (mid - l.x0) >= (l.x1 - mid) else 1)

    def volcar():
        izq = sorted([l for l in franja if lado(l) == 0], key=lambda l: (l.y0, l.x0))
        der = sorted([l for l in franja if lado(l) == 1], key=lambda l: (l.y0, l.x0))
        for l in izq: l.col = 0
        for l in der: l.col = 1
        out.extend(izq + der)
    for l in lineas:
        if tipo(l) == 2 and (l.x1 - l.x0) > ancho * 0.55:
            volcar(); franja = []
            l.col = 0; out.append(l)
        else:
            franja.append(l)
    volcar()
    return out


def _ocr_con_cache(page, pn, cache, clave):
    """El OCR es lo más lento: se guarda el resultado por página para no repetirlo al volver a extraer."""
    import json
    if cache:
        ruta = os.path.join(cache, f"{clave}-p{pn + 1}-2.json")
        if os.path.exists(ruta):
            try:
                return [Linea(**d) for d in json.load(open(ruta, encoding="utf-8"))]
            except Exception:  # noqa: BLE001
                pass
    o = _ocr_pagina(page, pn)
    if cache:
        os.makedirs(cache, exist_ok=True)
        with open(ruta, "w", encoding="utf-8") as f:
            json.dump([{**{k: v for k, v in l.__dict__.items() if k != "cuadro"}, "spans": [list(x) for x in l.spans]} for l in o], f, ensure_ascii=False)
    return o


def cargar(ruta, ocr="auto", progreso=lambda *a, **k: None, cache=None):
    import hashlib
    _p = progreso
    def progreso(*a, **k):   # admite funciones de progreso sin el argumento «fin»
        try:
            _p(*a, **k)
        except TypeError:
            _p(*a)
    with open(ruta, "rb") as f:
        datos = f.read()
    pdf = pymupdf.open("pdf", datos)      # desde la memoria: abierto por su ruta, Windows no deja borrar ni mover el archivo mientras tanto
    clave = hashlib.md5(datos).hexdigest()[:12]
    if ocr != "nunca" and not motor_ocr():
        progreso("  (no hay OCR: ni Tesseract ni el incluido, que necesita onnxruntime; las páginas sin texto no se podrán leer)")
        ocr = "nunca"
    elif ocr != "nunca" and motor_ocr() == "incluido":
        progreso("  (sin Tesseract: las páginas escaneadas se leen con el OCR incluido, más lento)")
    ancho, alto = pdf[0].rect.width, pdf[0].rect.height
    lineas, ocr_pags = [], []; lig = _ligaduras(pdf)
    if lig:
        progreso(f"  letras unidas reconstruidas: {len(lig)}")
    for pn, page in enumerate(pdf):
        ls = _lineas_texto(page, pn, lig)
        letras = sum(len(l.texto) for l in ls)
        area = page.rect.width * page.rect.height
        cob = sum((pymupdf.Rect(i["bbox"]) & page.rect).get_area() for i in page.get_image_info()) / area if page.get_images() else 0
        if ocr == "siempre" and page.get_contents() or (ocr == "auto" and letras < 1200 and _texto_dibujado(page)) or (ocr == "auto" and page.get_images() and (letras < 40 or (letras < 700 and cob > 0.35))):
            progreso(f"  OCR de la página {pn + 1}/{len(pdf)}…", fin="\r")
            o = _ocr_con_cache(page, pn, cache, clave)
            if o:
                # el texto real manda; del OCR solo se añade lo que no está en la capa de texto
                def solapa(q):
                    return any(q.x1 > l.x0 and q.x0 < l.x1 and min(q.y1, l.y1) - max(q.y0, l.y0) > 0.45 * min(q.y1 - q.y0, l.y1 - l.y0) for l in ls)
                ls = ls + [q for q in o if not solapa(q)]
                ocr_pags.append(pn + 1)
        lineas.extend(_orden_lectura(ls, page.rect.width))
    lineas = _quitar_cabeceras(lineas, len(pdf), alto)
    c = collections.Counter()
    for l in lineas:
        if not l.decorativa:
            c[(l.tam, l.fuente if not l.ocr else "OCR")] += len(l.texto)
    (cuerpo, fuente), _ = c.most_common(1)[0] if c else ((11, ""), 0)
    ocr_letras = sum(len(l.texto) for l in lineas if l.ocr)
    if ocr_letras > 0.5 * max(1, sum(len(l.texto) for l in lineas)):
        # mediana ponderada del alto de línea del OCR
        tams = sorted((l.tam, len(l.texto)) for l in lineas if l.ocr)
        tot, acc = sum(n for _, n in tams), 0
        for t, n in tams:
            acc += n
            if acc >= tot / 2:
                cuerpo, fuente = t, "OCR"; break
    from .aventuras import primera
    return Documento(ruta, lineas, len(pdf), ancho, alto, cuerpo, fuente, ocr_pags, pdf, primera(pdf))


def _quitar_cabeceras(lineas, npag, alto):
    """Números de página, cabeceras y pies repetidos en muchas páginas."""
    borde = [l for l in lineas if l.y0 < max(45, alto * 0.07) or l.y1 > alto - max(45, alto * 0.08)]
    rep = collections.Counter(re.sub(r"\d+", "#", l.texto.lower()) for l in borde)
    por_pag = collections.defaultdict(list)
    for l in lineas:
        por_pag[l.pag].append(l)

    def extremo(l):
        # un número de página está por encima (o por debajo) de todo el texto de su página; si no, es una celda de tabla
        otras = [x for x in por_pag[l.pag] if x is not l]
        return (l.y0 < alto / 2 and all(x.y0 >= l.y0 - 2 for x in otras)) or (l.y0 >= alto / 2 and all(x.y1 <= l.y1 + 2 for x in otras))

    fuera = set()
    for l in borde:
        k = re.sub(r"\d+", "#", l.texto.lower())
        if re.fullmatch(r"[\divxl]{1,4}|\d{1,3}\s*[-–]\s*\d{1,3}", l.texto.lower()):
            if extremo(l):
                fuera.add(id(l))
        elif npag > 4 and rep[k] >= max(3, npag * 0.3):
            fuera.add(id(l))
    return [l for l in lineas if id(l) not in fuera]
