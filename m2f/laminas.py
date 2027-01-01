"""Herramientas de imagen del editor: páginas del PDF, recortes, giros, ajustes, imágenes propias, cuadrícula y propuesta de muros.

Las imágenes que crea el usuario van a assets/propias/ (las del PDF no se tocan nunca, así que siempre se puede volver atrás)."""
import io, math, os, re, time

from PIL import Image, ImageEnhance, ImageOps

from .almacen import DatoInvalido
from .nitidez import a_tamano, suavizar

PROPIAS = "propias"
MAXIMO = 6000


def ruta_segura(assets, rel):
    """Ruta de una imagen dentro de assets/ (o ValueError)."""
    base = os.path.realpath(assets)
    r = os.path.realpath(os.path.join(base, rel or ""))
    if not r.startswith(base + os.sep) or not os.path.isfile(r):
        raise DatoInvalido("Esa imagen no está en el proyecto")
    return r


def _nueva(img, assets, nombre, maximo=MAXIMO):
    """Guarda una imagen propia y su miniatura. → {archivo, min, ancho, alto}"""
    d = os.path.join(assets, PROPIAS)
    os.makedirs(os.path.join(d, "min"), exist_ok=True)
    base = re.sub(r"[^a-z0-9]+", "-", os.path.splitext(os.path.basename(nombre or "imagen"))[0].lower()).strip("-")[:40] or "imagen"
    base = re.sub(r"-e\d{8,}$", "", base)
    f = f"{base}-e{time.time_ns() // 1000000}.webp"
    if max(img.size) > maximo:
        img.thumbnail((maximo, maximo), Image.LANCZOS)
    if img.mode not in ("RGB", "RGBA"):
        img = img.convert("RGBA" if "A" in img.mode or "transparency" in img.info else "RGB")
    img.save(os.path.join(d, f), "WEBP", quality=90, method=4)
    mini = img.copy(); mini.thumbnail((360, 360)); mini.save(os.path.join(d, "min", f), "WEBP", quality=75)
    return {"archivo": f"{PROPIAS}/{f}", "min": f"{PROPIAS}/min/{f}", "ancho": img.width, "alto": img.height}


def subir(assets, datos, nombre):
    try:
        img = Image.open(io.BytesIO(datos)); img.load()
    except Exception as e:  # noqa: BLE001
        raise DatoInvalido(f"«{nombre}» no es una imagen que se pueda leer") from e
    return _nueva(ImageOps.exif_transpose(img), assets, nombre)


def editar(assets, archivo, giro=0, recorte=None, brillo=1, contraste=1, gris=False, invertir=False, espejo=False, nitidez=1):
    """Gira (grados en el sentido de las agujas del reloj), recorta ([x, y, ancho, alto] de 0 a 1 sobre la imagen ya girada) y ajusta."""
    with Image.open(ruta_segura(assets, archivo)) as o:
        img = o.convert("RGBA" if o.mode in ("RGBA", "LA", "PA") else "RGB")
    if espejo:
        img = ImageOps.mirror(img)
    giro = float(giro or 0) % 360
    if giro % 90 == 0:
        if giro:
            img = img.transpose({90: Image.ROTATE_270, 180: Image.ROTATE_180, 270: Image.ROTATE_90}[int(giro)])
    else:
        img = img.rotate(-giro, resample=Image.BICUBIC, expand=True, fillcolor=(255, 255, 255, 0) if img.mode == "RGBA" else (255, 255, 255))
    if recorte:
        x, y, w, h = (max(0.0, min(1.0, float(v))) for v in recorte)
        W, H = img.size
        caja = (round(x * W), round(y * H), round(min(1, x + w) * W), round(min(1, y + h) * H))
        if caja[2] - caja[0] < 8 or caja[3] - caja[1] < 8:
            raise DatoInvalido("El recorte es demasiado pequeño")
        img = img.crop(caja)
    alfa = img.getchannel("A") if img.mode == "RGBA" else None
    rgb = img.convert("RGB")
    if gris:
        rgb = ImageOps.grayscale(rgb).convert("RGB")
    if invertir:
        rgb = ImageOps.invert(rgb)
    for f, v in ((ImageEnhance.Brightness, brillo), (ImageEnhance.Contrast, contraste), (ImageEnhance.Sharpness, nitidez)):
        if abs(float(v) - 1) > 0.01:
            rgb = f(rgb).enhance(max(0.0, min(4.0, float(v))))
    if alfa:
        rgb.putalpha(alfa)
    return _nueva(rgb, assets, archivo)


def nitida(assets, archivo):
    """La misma imagen al doble de tamaño (hasta 4096 px), ampliada con la red de nitidez."""
    with Image.open(ruta_segura(assets, archivo)) as o:
        img = o.convert("RGBA" if o.mode in ("RGBA", "LA", "PA") else "RGB")
    M = max(img.size)
    if M >= 3000:
        raise DatoInvalido("La imagen ya tiene mucha resolución: no hace falta ampliarla")
    return _nueva(a_tamano(img, min(4096, max(2 * M, 1024))), assets, archivo)


# ---------------------------------------------------------------- páginas del PDF
def pagina(pdf, n, cache, ancho=1100):
    """Página `n` (desde 1) del PDF como imagen, en caché. → ruta"""
    import pymupdf
    ancho = max(300, min(3000, int(ancho)))
    os.makedirs(cache, exist_ok=True)
    f = os.path.join(cache, f"{n:04d}-{ancho}.webp")
    if os.path.exists(f) and os.path.getmtime(f) >= os.path.getmtime(pdf):
        return f
    with pymupdf.open(pdf) as d:
        if not 1 <= n <= len(d):
            raise DatoInvalido(f"El PDF tiene {len(d)} páginas")
        p = d[n - 1]; k = ancho / p.rect.width
        pix = suavizar(p).get_pixmap(matrix=pymupdf.Matrix(k, k), alpha=False)
        img = Image.frombytes("RGB", (pix.width, pix.height), pix.samples)
    tmp = f"{f}.{os.getpid()}-{time.time_ns()}"
    img.save(tmp, "WEBP", quality=82, method=2); os.replace(tmp, f)
    return f


def recorte_pagina(pdf, n, recorte, assets, ppp=220):
    """Una zona de una página del PDF como imagen propia: para mapas vectoriales o que ocupan varias imágenes."""
    import pymupdf
    with pymupdf.open(pdf) as d:
        if not 1 <= n <= len(d):
            raise DatoInvalido(f"El PDF tiene {len(d)} páginas")
        p = d[n - 1]; R = p.rect
        x, y, w, h = (max(0.0, min(1.0, float(v))) for v in (recorte or [0, 0, 1, 1]))
        clip = pymupdf.Rect(R.x0 + x * R.width, R.y0 + y * R.height, R.x0 + min(1, x + w) * R.width, R.y0 + min(1, y + h) * R.height)
        if clip.width < 8 or clip.height < 8:
            raise DatoInvalido("El recorte es demasiado pequeño")
        k = min(max(72, min(400, float(ppp))) / 72, MAXIMO / max(clip.width, clip.height))
        pix = suavizar(p).get_pixmap(matrix=pymupdf.Matrix(k, k), clip=clip, alpha=False)
        img = Image.frombytes("RGB", (pix.width, pix.height), pix.samples)
    return _nueva(img, assets, f"pagina-{n:03d}")


# ---------------------------------------------------------------- cuadrícula
def encajar_cuadricula(img, casilla, margen=0.02):
    """Afina el tamaño de la casilla (±margen) y encuentra dónde caen las líneas. → (casilla, offset_x, offset_y, claridad 0–1)
    en píxeles de la imagen. Un error de medio píxel por casilla son dos casillas enteras al otro lado del mapa."""
    import numpy as np
    from scipy.ndimage import gaussian_filter1d
    im = img.convert("L"); f = min(1.0, 2000 / max(im.size))
    if f < 1:
        im = im.resize((round(im.width * f), round(im.height * f)), Image.BILINEAR)
    a = np.asarray(im, dtype=np.float32); c0 = casilla * f
    if c0 < 5:
        return round(casilla, 2), 0.0, 0.0, 0.0
    ejes = []
    for eje in (1, 0):
        g = np.abs(np.diff(a, axis=eje)).mean(axis=1 - eje)
        s = gaussian_filter1d(g, 1.1); s = s - gaussian_filter1d(g, max(4, c0 / 2))
        ejes.append(s / (s.std() + 1e-6))
    mejor = None
    fases = np.linspace(0, 1, max(12, int(c0 * 2)), endpoint=False)
    for c in np.linspace(c0 * (1 - margen), c0 * (1 + margen), 81):
        tot, off = 0.0, []
        for s in ejes:
            n = max(1, int((len(s) - c) // c))
            pos = (fases[:, None] + np.arange(n)[None, :]) * c
            v = np.interp(pos.ravel(), np.arange(len(s)), s).reshape(pos.shape).mean(axis=1)
            k = int(v.argmax()); tot += float(v[k]); off.append(fases[k] * c)
        if mejor is None or tot > mejor[0]:
            mejor = (tot, c, off)
    tot, c, off = mejor
    # la diferencia entre píxeles i e i+1 está en i+0,5
    return tuple(round(float(v), d) for v, d in ((c / f, 3), ((off[0] + 0.5) / f % (c / f), 2), ((off[1] + 0.5) / f % (c / f), 2), (max(0.0, min(1.0, tot / 4)), 2)))


def cuadricula(assets, archivo, casilla=None):
    from .imagenes import cuadricula as detectar
    with Image.open(ruta_segura(assets, archivo)) as o:
        img = o.convert("RGB")
    c = float(casilla or 0) or detectar(img)
    if not c:
        return {"detectada": False}
    c, ox, oy, claridad = encajar_cuadricula(img, c, 0.05 if casilla else 0.02)
    return {"detectada": True, "casilla_px": c, "offset_x": ox, "offset_y": oy, "claridad": claridad}


# ---------------------------------------------------------------- propuesta de muros
def _simplificar(pts, tol):
    """Douglas-Peucker."""
    import numpy as np
    p = np.asarray(pts, dtype=float); quedan = np.zeros(len(p), bool); quedan[0] = quedan[-1] = True
    pila = [(0, len(p) - 1)]
    while pila:
        a, b = pila.pop()
        if b <= a + 1:
            continue
        v = p[b] - p[a]; n = np.hypot(*v); q = p[a + 1:b] - p[a]
        d = np.abs(q[:, 0] * v[1] - q[:, 1] * v[0]) / n if n > 1e-9 else np.hypot(q[:, 0], q[:, 1])
        k = int(d.argmax())
        if d[k] > tol:
            k += a + 1; quedan[k] = True; pila += [(a, k), (k, b)]
    return p[quedan]


def _contornos(m):
    """Bordes de una máscara como polilíneas cerradas, siguiendo los lados de los píxeles."""
    import numpy as np
    m = np.pad(m, 1); sal = {}
    def anadir(ys, xs, a, b):
        for y, x in zip(ys.tolist(), xs.tolist()):
            sal.setdefault((x + a[0], y + a[1]), []).append((x + b[0], y + b[1]))
    ar, ab = m[1:-1, 1:-1] & ~m[:-2, 1:-1], m[1:-1, 1:-1] & ~m[2:, 1:-1]
    iz, de = m[1:-1, 1:-1] & ~m[1:-1, :-2], m[1:-1, 1:-1] & ~m[1:-1, 2:]
    anadir(*np.nonzero(ar), (0, 0), (1, 0)); anadir(*np.nonzero(de), (1, 0), (1, 1))
    anadir(*np.nonzero(ab), (1, 1), (0, 1)); anadir(*np.nonzero(iz), (0, 1), (0, 0))
    out = []
    while sal:
        ini = next(iter(sal)); p = ini; cam = [p]
        while p in sal:
            l = sal[p]; q = l.pop()
            if not l:
                del sal[p]
            cam.append(q); p = q
            if p == ini:
                break
        out.append(cam)
    return out


def _otsu(hist):
    """Nivel de gris que mejor separa oscuro y claro (en una meseta, el centro)."""
    import numpy as np
    t = np.arange(256); w0 = hist.cumsum(); m0 = (hist * t).cumsum(); w1 = w0[-1] - w0
    with np.errstate(all="ignore"):
        v = np.nan_to_num((m0[-1] * w0 / w0[-1] - m0) ** 2 / (w0 * w1), posinf=0, neginf=0)
    return int(np.flatnonzero(v >= v.max() * (1 - 1e-9)).mean()) + 1


def muros(assets, archivo, umbral=None, grosor=3, detalle=2.0, minimo=60, casilla=None, ox=0, oy=0):
    """Propone muros. Con cuadrícula: los lados de casilla que coinciden con una línea gruesa o que separan suelo y roca.
    Sin ella: el contorno de las zonas oscuras. → {umbral, muros: [[x1, y1, x2, y2]]} de 0 a 1."""
    import numpy as np
    from scipy import ndimage as nd
    with Image.open(ruta_segura(assets, archivo)) as o:
        im = o.convert("RGBA"); fondo = Image.new("RGBA", im.size, "white"); fondo.alpha_composite(im); im = fondo.convert("L")
    W, H = im.size; f = min(1.0, 1300 / max(W, H))
    if f < 1:
        im = im.resize((round(W * f), round(H * f)), Image.BOX)
    a = np.asarray(im, dtype=np.uint8); h, w = a.shape
    g = max(1, int(round(float(grosor))))
    lim = nd.grey_closing(a, size=(g + 1, g + 1)) if g > 1 else a      # quita líneas oscuras más finas que el grosor (cuadrícula, tramas)
    if umbral is None:
        hist = np.bincount(lim.ravel(), minlength=256).astype(float)
        umbral = _otsu(hist)
        if hist[:umbral].sum() < .12 * hist.sum():       # solo son las líneas negras: ¿hay además una roca gris y un suelo más claro?
            alto = hist.copy(); alto[:umbral + 8] = 0; u2, t = _otsu(alto), np.arange(256)
            bajo, sobre = alto[:u2].sum(), alto[u2:].sum()
            if min(bajo, sobre) > .1 * hist.sum() and (alto * t)[u2:].sum() / sobre - (alto * t)[:u2].sum() / bajo > 14:
                umbral = u2
    umbral = int(umbral); osc = lim < umbral
    seg = []
    if casilla:
        c = float(casilla) * f; ox, oy = float(ox) * f % c, float(oy) * f % c
        nx, ny = int((w - ox) // c), int((h - oy) // c)
        if c < 4 or nx < 1 or ny < 1:
            return {"umbral": umbral, "muros": []}
        ac = np.pad(osc.astype(np.float64).cumsum(0).cumsum(1), ((1, 0), (1, 0)))
        def media(x0, y0, x1, y1):
            x0, x1 = sorted((min(w, max(0, int(round(x0)))), min(w, max(0, int(round(x1)))))); y0, y1 = sorted((min(h, max(0, int(round(y0)))), min(h, max(0, int(round(y1))))))
            n = (x1 - x0) * (y1 - y0)
            return (ac[y1, x1] - ac[y0, x1] - ac[y1, x0] + ac[y0, x0]) / n if n else 0.0
        roca = np.array([[media(ox + (i + .22) * c, oy + (j + .22) * c, ox + (i + .78) * c, oy + (j + .78) * c) > .6 for i in range(-1, nx + 1)] for j in range(-1, ny + 1)])
        b = max(1.0, min(c * .16, g / 2 + 1))
        def linea(vals, fijo, vert):
            ini = None
            for k, v in enumerate(vals + [False]):
                if v and ini is None:
                    ini = k
                elif not v and ini is not None:
                    p, q = (oy if vert else ox) + ini * c, (oy if vert else ox) + k * c
                    seg.append([fijo, p, fijo, q] if vert else [p, fijo, q, fijo]); ini = None
        for i in range(nx + 1):
            x = ox + i * c
            linea([bool(roca[j + 1, i] != roca[j + 1, i + 1]) or (not (roca[j + 1, i] and roca[j + 1, i + 1]) and media(x - b, oy + (j + .12) * c, x + b, oy + (j + .88) * c) > .55) for j in range(ny)], x, True)
        for j in range(ny + 1):
            y = oy + j * c
            linea([bool(roca[j, i + 1] != roca[j + 1, i + 1]) or (not (roca[j, i + 1] and roca[j + 1, i + 1]) and media(ox + (i + .12) * c, y - b, ox + (i + .88) * c, y + b) > .55) for i in range(nx)], y, False)
    else:
        m = nd.gaussian_filter(osc.astype(np.float32), 1.0) > .5
        for inv in (False, True):           # fuera las motas oscuras y los números o adornos claros
            z = ~m if inv else m
            et, n = nd.label(z)
            if n:
                tam = nd.sum_labels(np.ones_like(et), et, np.arange(n + 1)); chicos = (tam < float(minimo) ** 2 / 4)[et] & z
                m = m | chicos if inv else m & ~chicos
        for cam in _contornos(m):
            if len(cam) < float(minimo) * f:
                continue
            k = len(cam) // 2
            pts = np.vstack([_simplificar(cam[:k + 1], float(detalle)), _simplificar(cam[k:], float(detalle))[1:]])
            for (x1, y1), (x2, y2) in zip(pts[:-1], pts[1:]):
                if not any(max(abs(p - lim), abs(q - lim)) <= 4 for p, q, lim in ((x1, x2, 0), (x1, x2, w), (y1, y2, 0), (y1, y2, h))):     # el borde de la lámina no es un muro
                    seg.append([x1, y1, x2, y2])
    return {"umbral": umbral, "muros": [[round(float(x1) / w, 5), round(float(y1) / h, 5), round(float(x2) / w, 5), round(float(y2) / h, 5)] for x1, y1, x2, y2 in seg[:6000]]}


MAX_UNION = 12000         # lado mayor de un mapa unido: más no lo cargan todas las tarjetas gráficas


def unir(assets, piezas, fondo="#ffffff"):
    """Junta varias imágenes en un solo mapa. Cada pieza: {archivo, x, y, ancho, alto, giro} en unidades cualesquiera; `ancho` y `alto` son los
    de la pieza ya girada. Se dibujan en orden y al tamaño en que ninguna pierde detalle. → {archivo, min, ancho, alto}"""
    if not 2 <= len(piezas) <= 40:
        raise DatoInvalido("Para unir hacen falta entre 2 y 40 imágenes")
    if not re.fullmatch(r"#[0-9a-fA-F]{6}", fondo or ""):
        raise DatoInvalido("El color de fondo no es válido")
    l = []
    for q in piezas:
        r = ruta_segura(assets, q["archivo"]); x, y, w, h = (float(q[k]) for k in ("x", "y", "ancho", "alto")); g = int(q.get("giro") or 0) % 360
        if g % 90 or not all(math.isfinite(v) for v in (x, y, w, h)) or w <= 0 or h <= 0:
            raise DatoInvalido("La colocación de una pieza no es válida")
        with Image.open(r) as im:
            real = im.height if g % 180 else im.width
        l.append((r, x, y, w, h, g, real))
    x0, y0 = min(p[1] for p in l), min(p[2] for p in l); W, H = max(p[1] + p[3] for p in l) - x0, max(p[2] + p[4] for p in l) - y0
    k = min(max(p[6] / p[3] for p in l), MAX_UNION / max(W, H))
    if min(W, H) * k < 1:
        raise DatoInvalido("Las piezas están demasiado lejos unas de otras")
    lienzo = Image.new("RGB", (max(1, round(W * k)), max(1, round(H * k))), fondo)
    for r, x, y, w, h, g, _ in l:
        with Image.open(r) as im:
            im = im.convert("RGBA")
            if g:
                im = im.transpose({90: Image.Transpose.ROTATE_270, 180: Image.Transpose.ROTATE_180, 270: Image.Transpose.ROTATE_90}[g])      # el giro es a la derecha
            a, b = round((x - x0) * k), round((y - y0) * k); c, d = round((x + w - x0) * k), round((y + h - y0) * k)      # bordes redondeados: sin rendijas
            im = im.resize((max(1, c - a), max(1, d - b)), Image.LANCZOS); lienzo.paste(im, (a, b), im)
    return _nueva(lienzo, assets, "mapa-unido", MAX_UNION)


# ---------------------------------------------------------------- ¿en qué punto de la página está este texto?
_sin_tildes = lambda t: re.findall(r"[a-z0-9]+", __import__("unicodedata").normalize("NFD", t or "").encode("ascii", "ignore").decode().lower())  # noqa: E731
_claves = {}


def _palabras(pdf, n, cache):
    """Palabras de la página `n` con su sitio: [(palabra, x0, y0, x1, y1, bloque)], y el tamaño de la página. Las de la capa de texto o,
    si la página se leyó por OCR, las líneas que guardó la extracción (cada palabra, en su parte proporcional de la línea)."""
    import pymupdf
    with pymupdf.open(pdf) as d:
        if not 1 <= n <= len(d):
            return [], (1, 1)
        p = d[n - 1]; tam = (p.rect.width, p.rect.height)
        pal = [(t, *w[:4], w[5]) for w in p.get_text("words") for t in _sin_tildes(w[4])]
    if len(pal) < 40 and cache and os.path.isdir(cache):
        import hashlib, json
        k = (pdf, os.path.getmtime(pdf))
        if k not in _claves:
            with open(pdf, "rb") as f:
                _claves[k] = hashlib.md5(f.read()).hexdigest()[:12]      # la misma clave con la que pdfdoc guarda el OCR
        try:
            with open(os.path.join(cache, f"{_claves[k]}-p{n}-2.json"), encoding="utf-8") as f:
                lineas = json.load(f)
        except (OSError, ValueError):
            lineas = []
        for i, l in enumerate(lineas):
            largo = max(1, len(l["texto"]))
            for m in re.finditer(r"\S+", l["texto"]):
                x0, x1 = (l["x0"] + (l["x1"] - l["x0"]) * c / largo for c in m.span())
                pal += [(t, x0, l["y0"], x1, l["y1"], ("ocr", l.get("col", 0), i // 400)) for t in _sin_tildes(m.group())]
    return pal, tam


def _alinear(tokens, pal):
    """Índices de `pal` que siguen, en orden y con algún salto, a `tokens` (palabras cortadas con guion, letras que el PDF trae de otra manera…)."""
    donde = {}
    for i, w in enumerate(pal):
        donde.setdefault(w[0], []).append(i)
    mejor = []
    for k in range(min(4, len(tokens))):          # puede que las primeras palabras no estén tal cual
        for i in donde.get(tokens[k], []):
            j, hechos = i, []
            for t in tokens[k:]:
                q = next((q for q in range(j, min(j + 8, len(pal))) if pal[q][0] == t), None)
                if q is not None:
                    hechos.append(q); j = q + 1
            if len(hechos) > len(mejor):
                mejor = hechos
    return mejor if len(mejor) >= max(2, 0.5 * len(tokens)) else []


def donde(pdf, n, texto, cache=None):
    """Dónde está `texto` en la página `n` (o, si no, en la siguiente o la anterior). → {"pag", "zonas": [[x, y, ancho, alto], …]} en
    fracciones de la página, una zona por bloque de texto; sin zonas si no se encuentra."""
    tokens = _sin_tildes(re.sub(r"^Citada en la pág\. \d+: ", "", texto or ""))[:220]
    if len(tokens) >= 2:
        for m in (n, n + 1, n - 1):
            pal, (ancho, alto) = _palabras(pdf, m, cache)
            hechos = _alinear(tokens, pal)
            if not hechos:
                continue
            cajas = {}
            for q in range(hechos[0], hechos[-1] + 1):      # con lo que queda entre medias: es un trozo seguido
                _, x0, y0, x1, y1, b = pal[q]
                c = cajas.setdefault(b, [x0, y0, x1, y1]); c[:] = [min(c[0], x0), min(c[1], y0), max(c[2], x1), max(c[3], y1)]
            zonas = []
            for c in sorted(cajas.values(), key=lambda c: (c[1], c[0])):      # renglones seguidos de una misma columna (hay PDF con un bloque por renglón) → una zona
                z = next((z for z in zonas if c[1] - z[3] < 0.8 * (c[3] - c[1]) and min(c[2], z[2]) - max(c[0], z[0]) > 0.3 * min(c[2] - c[0], z[2] - z[0])), None)
                if z:
                    z[:] = [min(z[0], c[0]), min(z[1], c[1]), max(z[2], c[2]), max(z[3], c[3])]
                else:
                    zonas.append(list(c))
            r = lambda v: round(max(0, min(1, v)), 4)  # noqa: E731
            return {"pag": m, "zonas": [[r(x0 / ancho), r(y0 / alto), r((x1 - x0) / ancho), r((y1 - y0) / alto)] for x0, y0, x1, y1 in zonas]}
    return {"pag": n, "zonas": []}
