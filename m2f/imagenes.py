"""Imágenes del PDF: ilustraciones y mapas. Los mapas se convierten en escenas; el resto, en un diario de ilustraciones.
También se renderizan como imagen las páginas con mapas vectoriales o escaneadas que contienen un plano."""
import collections, os, re, subprocess, tempfile
from .externos import binario, ejecutar
import pymupdf
from PIL import Image

Image.MAX_IMAGE_PIXELS = 400_000_000
PALABRAS_MAPA = re.compile(r"\b(mapa|plano|planta|nivel|mazmorra|guarida|leyenda|escala|cuadr[ií]cula|casilla|1\s*casilla)\b", re.I)
MAPA_FUERTE = re.compile(r"\b(mapas?|planos?|mazmorra|escala|cuadr[ií]cula|1\s*casilla)\b", re.I)


def _palabras(texto):
    """«Mapa», «plano», «escala»… cerca de la imagen. En una línea corta (pie, rótulo) cuentan más que dentro de un párrafo
    («…asentamientos no indicados en el mapa general» no dice que la imagen sea un mapa)."""
    cortas = [l for l in texto.splitlines() if len(l.strip()) < 80]
    if any(MAPA_FUERTE.search(l) for l in cortas):
        return 2
    if any(PALABRAS_MAPA.search(l) for l in cortas):
        return 1
    return 1 if MAPA_FUERTE.search(texto) else 0


def _nums_fiables(nums, pos, eje, lamina=False):
    """Números leídos con confianza; en una imagen que no parece un plano (pocas líneas rectas, en una página con texto)
    hacen falta más."""
    if eje >= 0.3 or lamina:
        return set(nums)
    return set(nums) if len(nums) >= 4 else set()


def _eje(img):
    """Proporción de bordes horizontales/verticales: alta en planos (muros, cuadrícula), baja en ilustraciones."""
    try:
        import numpy as np
    except ImportError:
        return 0.0
    im = img.convert("L")
    f = 700 / max(im.size)
    im = im.resize((max(1, int(im.width * f)), max(1, int(im.height * f))))
    a = np.asarray(im, dtype=float)
    gx = np.zeros_like(a); gy = np.zeros_like(a)
    gx[:, 1:-1] = a[:, 2:] - a[:, :-2]; gy[1:-1, :] = a[2:, :] - a[:-2, :]
    m = np.hypot(gx, gy) > 60
    if m.sum() < 500:
        return 0.0
    ang = np.degrees(np.arctan2(gy[m], gx[m])) % 180
    return float(((ang < 6) | (ang > 174) | ((ang > 84) & (ang < 96))).mean())


def _que_es(img, puntos, cobertura):
    """→ (¿es un mapa?, ¿lo es con dudas?, cuánto tiene de figura) según la red de vision.py; sin ella, solo las reglas."""
    try:
        from . import vision
        mapa, figura = vision.clasificar(img, puntos, cobertura)
        return mapa > 0, abs(mapa) < 0.35, round(figura, 2)
    except (ImportError, OSError):
        return puntos >= 3, puntos in (2, 3), None


def _es_hoja_de_texto(img, palabras, cobertura, ultima):
    """Una hoja de personaje, una contraportada o la miniatura de otra portada: tienen números y recuadros, pero sobre todo texto.
    Contrastado con 272 imágenes de 135 aventuras: descarta 16 de las 55 que no eran mapas y ninguno de los que sí."""
    if palabras >= 40 and cobertura < 0.2 or palabras >= 60 and ultima:
        return True
    if palabras < 100 or cobertura < 0.99:
        return False
    d = img.convert("L").resize((100, 100)).tobytes()      # los planos de línea blanca sobre negro llevan su leyenda escrita dentro
    return sum(1 for b in d if b < 60) < 0.5 * len(d)


def isometrico(img):
    """¿Es un plano isométrico (muros a 30° y a 150°)? No tiene ni cuadrícula ni muros rectos que lo delaten."""
    try:
        import numpy as np
    except ImportError:
        return False
    im = img.convert("L"); f = 900 / max(im.size)
    a = np.asarray(im.resize((max(3, int(im.width * f)), max(3, int(im.height * f)))), dtype=float)
    gx = (a[1:-1, 2:] - a[1:-1, :-2]) * 2 + a[:-2, 2:] - a[:-2, :-2] + a[2:, 2:] - a[2:, :-2]
    gy = (a[2:, 1:-1] - a[:-2, 1:-1]) * 2 + a[2:, 2:] - a[:-2, 2:] + a[2:, :-2] - a[:-2, :-2]
    m = np.hypot(gx, gy) > 120
    if m.sum() < 500:
        return False
    linea = (np.degrees(np.arctan2(gy[m], gx[m])) + 90) % 180
    # en 239 imágenes de 17 aventuras: los planos isométricos dan 0,083 o más y ninguna ilustración pasa de 0,058
    return bool(min(((linea >= 24) & (linea < 34)).mean(), ((linea >= 146) & (linea < 156)).mean()) >= 0.07)


def cuadricula(img):
    """Detecta la cuadrícula dibujada en un plano (periodo de los bordes en horizontal y en vertical).
    Devuelve el tamaño de la casilla en píxeles de la imagen, o None."""
    try:
        import numpy as np
    except ImportError:
        return None
    im = img.convert("L")
    f = min(1.0, 1600 / max(im.size))
    im = im.resize((max(1, int(im.width * f)), max(1, int(im.height * f))))
    a = np.asarray(im, dtype=float)
    res = []
    for eje in (0, 1):
        g = np.abs(np.diff(a, axis=1)) if eje == 0 else np.abs(np.diff(a, axis=0))
        sig = g.sum(axis=0) if eje == 0 else g.sum(axis=1)
        if len(sig) < 120:
            return None
        sig = sig - np.convolve(sig, np.ones(31) / 31, mode="same")
        sig = sig - sig.mean()
        ac = np.correlate(sig, sig, mode="full")[len(sig) - 1:]
        ac = ac / (ac[0] + 1e-9)
        lo, hi = 10, min(250, len(sig) // 4)
        if hi <= lo + 2:
            return None
        k = lo + int(np.argmax(ac[lo:hi]))
        fino = max([ac[j] for j in range(2, min(10, k - 1)) if ac[j - 1] <= ac[j] >= ac[j + 1]] or [0])      # la trama de impresión y los bloques del JPEG se repiten cada pocos píxeles: no son casillas
        res.append((k, float(ac[k]), float(fino)))
    (kx, cx, tx), (ky, cy, ty) = res
    if abs(kx - ky) <= max(1, 0.04 * kx) and min(cx, cy) >= 0.3 and max(im.size) / kx <= 100 and not (tx > 0.85 * cx and ty > 0.85 * cy):
        return round((kx + ky) / 2 / f, 2)
    return None


def _baldosa(img):
    """Ancho en píxeles de la baldosa (el rombo) de un plano isométrico: cada cuánto se repiten las líneas a 30° y a 150°. None si no está claro."""
    import numpy as np
    im = img.convert("L"); f = min(1.0, 1600 / max(im.size)); im = im.resize((max(3, int(im.width * f)), max(3, int(im.height * f))))
    a = np.asarray(im, dtype="f4"); gx, gy = np.zeros_like(a), np.zeros_like(a)
    gx[:, 1:-1] = a[:, 2:] - a[:, :-2]; gy[1:-1] = a[2:] - a[:-2]
    fuerza, linea, ds, suma = np.hypot(gx, gy), (np.degrees(np.arctan2(gy, gx)) + 90) % 180, np.arange(8, 90), 0
    if min(a.shape) < 200:
        return None
    for centro, sentido in ((29, 1), (151, -1)):
        e = np.where((abs(linea - centro) < 7) & (fuerza > 25), 1.0, 0.0); e -= e.mean()
        ac = np.fft.irfft2(np.abs(np.fft.rfft2(e, (2 * a.shape[0], 2 * a.shape[1]))) ** 2); ac /= ac[0, 0] + 1e-9
        suma = suma + np.array([max(ac[int(round(-sentido * d * 0.57735)) + j, d] for j in (-1, 0, 1)) for d in ds]) / 2
    q = suma - np.convolve(np.pad(suma, 7, "edge"), np.ones(15) / 15, "valid"); k = int(np.argmax(q))
    k = next((j for j in range(2, len(q) - 2) if q[j] >= 0.6 * q[k] and q[j] == q[j - 2:j + 3].max()), k)      # el primer periodo, no uno de sus múltiplos
    return 2 * ds[k] / f if q[k] >= 0.01 else None


def escala_estimada(img, cobertura=None):
    """Cuánto ampliar en Foundry un mapa sin cuadrícula detectada, para que fichas y pines (100 px por casilla) guarden proporción con las salas.
    En un isométrico se mide la baldosa; en los demás se supone lo normal en los 114 mapas del Códex con cuadrícula: unas 32 casillas de lado a
    página completa, y menos si el mapa ocupa menos página."""
    lado = max(img.size); casillas = max(14, min(36, 32 * (min(1, cobertura or 1) / 0.8) ** 0.5))
    try:
        baldosa = _baldosa(img) if isometrico(img) else None
        if baldosa and 7 <= lado / baldosa <= 60:
            casillas = lado / baldosa
    except Exception:  # noqa: BLE001  (sin numpy o con una imagen rara: la escala normal)
        pass
    return round(min(6, 100 * casillas / lado), 4)


SIN_CUADRICULA = {"tam": 100, "escala": 1, "opacidad": 0, "distancia": 1.5, "unidades": "m", "detectada": False}


def reescalar(assets, im):
    """Un mapa de un proyecto anterior que nadie ha ajustado (todo por defecto, escala 1): con la escala estimada."""
    if im.get("tipo") == "mapa" and im.get("cuadricula") == SIN_CUADRICULA and os.path.exists(os.path.join(assets, im["archivo"])):
        with Image.open(os.path.join(assets, im["archivo"])) as img:
            im["cuadricula"] = {**SIN_CUADRICULA, "escala": escala_estimada(img, im.get("cobertura")), "estimada": True}


def datos_cuadricula(img, cobertura=None):
    """Cuadrícula para la escena: la imagen se escala para que la casilla mida 100 px en Foundry."""
    if img.mode in ("RGBA", "LA", "P"):      # lo transparente guarda debajo cuadros negros del JPEG que parecen casillas
        img = img.convert("RGBA"); img = Image.alpha_composite(Image.new("RGBA", img.size, "white"), img).convert("RGB")
    c = cuadricula(img)
    if not c:
        return {**SIN_CUADRICULA, "escala": escala_estimada(img, cobertura), "estimada": True}
    from .laminas import encajar_cuadricula
    ox = oy = 0
    try:
        c, ox, oy, _ = encajar_cuadricula(img, c)     # dónde caen las líneas, para que coincidan con las de Foundry
    except Exception:  # noqa: BLE001
        pass
    return {"tam": 100, "escala": round(100 / c, 4), "opacidad": 0, "distancia": 1.5, "unidades": "m", "detectada": True, "casilla_px": c, "offset_x": ox, "offset_y": oy}


def _puntos_eje(img):
    e = _eje(img)
    return 2 if e > 0.6 else 1 if e > 0.35 else 0


def _a_rgb(pix):
    """Sin transparencia y en gris o RGB. Las tintas planas («DeviceN», «Separation») de un solo canal parecen grises, pero van al revés: 0 es el papel."""
    if pix.alpha:
        pix = pymupdf.Pixmap(pix, 0)
    if pix.colorspace and (pix.colorspace.n not in (1, 3) or re.match(r"DeviceN|Separation|Indexed", pix.colorspace.name or "")):
        pix = pymupdf.Pixmap(pymupdf.csRGB, pix)
    return pix


def _pix_a_pil(pix):
    pix = _a_rgb(pix)
    modo = "L" if pix.n == 1 else "RGB"
    return Image.frombytes(modo, (pix.width, pix.height), pix.samples)


_CACHE = {"dir": None}


def _ocr_numeros(img):
    """→ (números, palabras, posiciones). Las posiciones son [(número, confianza, x, y)] relativas (0–1) al tamaño de la imagen."""
    import hashlib, json
    clave = hashlib.md5(img.convert("L").resize((256, 256)).tobytes()).hexdigest()
    ruta = os.path.join(_CACHE["dir"], f"img2-{clave}.json") if _CACHE["dir"] else None
    if ruta and os.path.exists(ruta):
        try:
            d = json.load(open(ruta))
            return set(d["nums"]), d["palabras"], [tuple(x) for x in d["pos"]]
        except Exception:  # noqa: BLE001
            pass
    try:
        nums, pal, pos = _ocr_numeros_sin_cache(img)
    except Exception:  # noqa: BLE001  (un fallo del OCR en una imagen no debe dejar el módulo sin imágenes)
        return set(), 0, []
    if ruta:
        os.makedirs(_CACHE["dir"], exist_ok=True)
        json.dump({"nums": sorted(nums), "palabras": pal, "pos": pos}, open(ruta, "w"))
    return nums, pal, pos


def _ocr_numeros_sin_cache(img):
    """Números sueltos (claves de zonas: 1, 2, 12, 26a…) que lee el OCR en la imagen (dos pasadas: texto disperso y con orientación)."""
    if not binario("tesseract"):
        from . import ocr
        if not ocr.disponible():
            return set(), 0, []
        nums, pos, palabras, (W, H) = set(), [], 0, img.size      # sin Tesseract, con el OCR incluido: los rótulos que sean un número
        for r in ocr.leer(img):
            for x0, x1, t in r["palabras"]:
                if r["confianza"] > 0.6 and re.fullmatch(r"\d{1,2}[a-z]?", t):
                    nums.add(t); pos.append((t, round(r["confianza"] * 100, 1), round((x0 + x1) / 2 / W, 4), round((r["caja"][1] + r["caja"][3]) / 2 / H, 4)))
                elif r["confianza"] > 0.8 and re.search(r"[A-Za-z]{4,}", t):
                    palabras += 1
        return nums, palabras, pos
    im = img.convert("L")
    f = 1800 / max(im.size)
    if f < 1:
        im = im.resize((int(im.width * f), int(im.height * f)))
    W, H = im.size
    with tempfile.TemporaryDirectory() as td:
        p = os.path.join(td, "i.png"); im.save(p)
        salida = ""
        for psm in ("11", "12"):
            try:
                salida += ejecutar([binario("tesseract"), p, "-", "--psm", psm, "tsv"], timeout=60).stdout or ""
            except subprocess.TimeoutExpired:
                pass
    nums = set(); palabras = 0; pos = []
    for row in salida.splitlines():
        c = row.split("\t")
        if len(c) < 12:
            continue
        try:
            conf = float(c[10]); x, y, w, h = (int(v) for v in c[6:10])
        except ValueError:
            continue
        t = c[11].strip()
        if conf > 40 and re.fullmatch(r"\d{1,2}[a-z]?", t):
            nums.add(t)
            pos.append((t, round(conf, 1), round((x + w / 2) / W, 4), round((y + h / 2) / H, 4)))
        elif conf > 60 and re.search(r"[A-Za-z]{4,}", t):
            palabras += 1
    return nums, palabras, pos


def numeros_componentes(img):
    """Números de zona dibujados en un plano: se buscan manchas oscuras con tamaño y forma de cifra, aisladas (dentro de las salas,
    lejos de muros y tramas), y se leen una a una con varias pasadas de OCR que votan. Devuelve [(número, confianza, x, y)] relativas."""
    try:
        import numpy as np
        from scipy import ndimage
    except ImportError:
        return []
    if not binario("tesseract"):
        return []
    im = img.convert("L")
    f = 2000 / max(im.size)
    if f < 1:
        im = im.resize((int(im.width * f), int(im.height * f)))
    a = np.asarray(im); W, H = im.size
    b = a < 110
    lab, _ = ndimage.label(b, structure=np.ones((3, 3)))
    cands = []
    for i, sl in enumerate(ndimage.find_objects(lab)):
        if sl is None:
            continue
        h = sl[0].stop - sl[0].start; w = sl[1].stop - sl[1].start
        if not (0.010 * H <= h <= 0.07 * H and 0.12 * h <= w <= 1.1 * h):
            continue
        fill = (lab[sl] == i + 1).sum() / (h * w)
        if 0.08 <= fill <= 0.65:
            cands.append([sl[1].start, sl[0].start, sl[1].stop, sl[0].stop])
    cands.sort()
    grupos = []
    for c in cands:   # cifras de un mismo número, juntas en horizontal
        for g in grupos:
            h = g[3] - g[1]; ov = min(g[3], c[3]) - max(g[1], c[1])
            if 0 <= c[0] - g[2] < 0.6 * h and ov > 0.5 * min(h, c[3] - c[1]) and abs((c[3] - c[1]) - h) < 0.4 * h and (c[2] - g[0]) < 2.4 * h:
                g[:] = [min(g[0], c[0]), min(g[1], c[1]), max(g[2], c[2]), max(g[3], c[3])]; break
        else:
            grupos.append(list(c))
    sel = []
    for g in grupos:   # aislamiento: poco negro alrededor
        x0, y0, x1, y1 = g; m = int(0.7 * (y1 - y0))
        X0, Y0, X1, Y1 = max(0, x0 - m), max(0, y0 - m), min(W, x1 + m), min(H, y1 + m)
        area = (X1 - X0) * (Y1 - Y0) - (x1 - x0) * (y1 - y0)
        if (b[Y0:Y1, X0:X1].sum() - b[y0:y1, x0:x1].sum()) / max(area, 1) < 0.05:
            sel.append(g)
    if not sel or len(sel) > 400:
        return []
    votos = [dict() for _ in sel]
    with tempfile.TemporaryDirectory() as td:
        for v, (psm, dil, alto) in enumerate((("7", 0, 48), ("7", 1, 48), ("8", 0, 96), ("8", 0, 48))):
            lista = []
            for k, (x0, y0, x1, y1) in enumerate(sel):
                m = int(0.3 * (y1 - y0))
                sub = b[max(0, y0 - m):y1 + m, max(0, x0 - m):x1 + m]
                if dil:
                    sub = ndimage.binary_dilation(sub, iterations=dil)
                cr = Image.fromarray(np.where(sub, 0, 255).astype("uint8"))
                cr = cr.resize((max(1, int(cr.width * alto / cr.height)), alto), Image.LANCZOS)
                lz = Image.new("L", (cr.width + 40, alto + 40), 255); lz.paste(cr, (20, 20))
                ruta = os.path.join(td, f"{v}-{k:04d}.png"); lz.save(ruta); lista.append(ruta)
            with open(os.path.join(td, f"l{v}.txt"), "w") as fl:
                fl.write("\n".join(lista))
            try:
                out = ejecutar([binario("tesseract"), os.path.join(td, f"l{v}.txt"), "-", "--psm", psm, "-c", "tessedit_char_whitelist=0123456789", "tsv"], timeout=180).stdout or ""
            except subprocess.TimeoutExpired:
                continue
            for row in out.splitlines():
                c = row.split("\t")
                if len(c) < 12 or c[0] != "5":
                    continue
                try:
                    conf = float(c[10]); k = int(c[1]) - 1
                except ValueError:
                    continue
                t = c[11].strip()
                if re.fullmatch(r"\d{1,2}", t) and 0 <= k < len(sel):
                    n, c0 = votos[k].get(t, (0, 0))
                    votos[k][t] = (n + 1, c0 + max(conf, 0))
    res = []
    for g, vt in zip(sel, votos):
        if vt:
            t, (n, conf) = max(vt.items(), key=lambda kv: kv[1])
            # confianza: media de las pasadas, rebajada si no coinciden todas
            if n >= 2:
                acuerdo = n / 4 * (1 if len(vt) == 1 else 0.7)
                res.append((t, round(conf / n * acuerdo + 20 * acuerdo, 1), round((g[0] + g[2]) / 2 / W, 4), round((g[1] + g[3]) / 2 / H, 4)))
    return res


_pos_previas = {}


def _componentes_con_cache(img):
    import hashlib, json
    clave = hashlib.md5(img.convert("L").resize((256, 256)).tobytes()).hexdigest()
    ruta = os.path.join(_CACHE["dir"], f"comp3-{clave}.json") if _CACHE["dir"] else None
    if ruta and os.path.exists(ruta):
        try:
            return [tuple(x) for x in json.load(open(ruta))]
        except Exception:  # noqa: BLE001
            pass
    try:
        r = numeros_componentes(img)
    except Exception:  # noqa: BLE001
        return []
    if ruta:
        os.makedirs(_CACHE["dir"], exist_ok=True)
        json.dump(r, open(ruta, "w"))
    return r


def zonas_de(pos, claves):
    """Una posición por clave de zona (la de más confianza). Sin claves del texto, no se ponen pines."""
    if not claves:
        return []
    mejor = {}
    for t, conf, x, y in pos:
        if conf >= 35 and t in claves and (t not in mejor or conf > mejor[t][0]):
            mejor[t] = (conf, x, y)
    return [{"clave": t, "x": v[1], "y": v[2], "confianza": v[0], "dudosa": v[0] < 75} for t, v in sorted(mejor.items(), key=lambda kv: (len(kv[0]), kv[0]))]


def _puntos_numeros(nums, claves):
    """Coincidencias entre los números del dibujo y las claves de zona del texto («1. Entrada», «Vestíbulo (2)»)."""
    if claves:
        c = len(nums & claves)
        return 3 if c >= 5 else 2 if c >= 3 else 0
    return 2 if len(nums) >= 9 else 0


def _guardar(img, ruta, maximo=4096, calidad=85):
    if max(img.size) > maximo:
        f = maximo / max(img.size)
        img = img.resize((int(img.width * f), int(img.height * f)), Image.LANCZOS)
    if img.mode not in ("RGB", "L"):
        img = img.convert("RGB")
    img.save(ruta, "WEBP", quality=calidad, method=4)
    return img.size


def _texto_cerca(page, rect):
    zona = pymupdf.Rect(rect.x0 - 10, rect.y0 - 45, rect.x1 + 10, rect.y1 + 45)
    return page.get_textbox(zona) or ""


def norm_t(s):
    import unicodedata
    s = unicodedata.normalize("NFD", s or "").encode("ascii", "ignore").decode().lower()
    return re.sub(r"^(?:\d+[a-z]?\s*[.\-–)]+\s*)|^(?:la|el|los|las)\s+", "", re.sub(r"\s+", " ", s)).strip()


def _lineas_pagina(page):
    out = []
    try:
        for b in page.get_text("dict")["blocks"]:
            for l in b.get("lines", []):
                t = "".join(sp["text"] for sp in l["spans"]).strip()
                if t:
                    out.append((t, pymupdf.Rect(l["bbox"]), max(sp["size"] for sp in l["spans"])))
    except Exception:
        pass
    return out


NUM_ZONA = re.compile(r"\d{1,3}[a-z]?")


def zonas_texto(lineas, rect, claves):
    """Números de zona escritos como texto real encima del plano: posición exacta (confianza 100)."""
    mejor = {}
    for t, bb, tam in lineas:
        if not NUM_ZONA.fullmatch(t) or tam < 7 or (claves and t not in claves):
            continue
        c = pymupdf.Point((bb.x0 + bb.x1) / 2, (bb.y0 + bb.y1) / 2)
        if not rect.contains(c) or t in mejor:
            continue
        mejor[t] = ((c.x - rect.x0) / rect.width, (c.y - rect.y0) / rect.height)
    return [{"clave": t, "x": round(x, 4), "y": round(y, 4), "confianza": 100, "dudosa": False}
            for t, (x, y) in sorted(mejor.items(), key=lambda kv: (len(kv[0]), kv[0]))]


def _leyenda(lineas, bb, minimo=0):
    """Pie o título de la lámina: línea corta justo encima o debajo de la imagen («Aldea de hombres lagarto»)."""
    cands = []
    for t, r, tam in lineas:
        if tam < minimo or t[:1].islower() or NUM_ZONA.fullmatch(t) or len(t.split()) > 8 or t.endswith((".", ",", ";")) or not re.search(r"[A-Za-zÁÉÍÓÚáéíóúñ]{3}", t):
            continue
        solape = min(r.x1, bb.x1) - max(r.x0, bb.x0)
        if solape < 0.3 * min(r.width, bb.width):
            continue
        if r.y1 <= bb.y0 + 10 and -10 <= bb.y0 - r.y1 <= 45:
            cands.append((0, bb.y0 - r.y1, -tam, t))      # encima (lo habitual en las láminas)
        elif r.y0 >= bb.y1 - 10 and -10 <= r.y0 - bb.y1 <= 40:
            cands.append((1, r.y0 - bb.y1, -tam, t))      # debajo
    if not cands:
        return ""
    t = min(cands)[3]
    t = re.sub(r"\s+", " ", t).strip()
    return t[:1].upper() + t[1:].lower() if t.isupper() or (sum(ch.isupper() for ch in t) > len(t) / 2) else t


def extraer(doc, carpeta, prefijo, titulos_por_pagina, progreso=lambda *a, **k: None, ocr_mapas=True, claves=None, cache=None):
    """Guarda las imágenes relevantes en `carpeta` y devuelve [{archivo, pag, ancho, alto, tipo, nombre, puntos}]."""
    os.makedirs(carpeta, exist_ok=True)
    _CACHE["dir"] = cache
    pdf = doc.pdf
    usos = collections.Counter()
    for page in pdf:
        for x in {i[0] for i in page.get_images()}:
            usos[x] += 1
    out, vistos, firmas = [], set(), set()
    for pn, page in enumerate(pdf):
        area = page.rect.width * page.rect.height
        infos = [i for i in page.get_image_info(xrefs=True) if i.get("xref")]
        texto_pag = page.get_text()
        titulo = titulos_por_pagina.get(pn + 1, "")
        # página escaneada o mapa vectorial: se renderiza la página entera
        mosaico = len(infos) > 8 and sum((pymupdf.Rect(i["bbox"]) & page.rect).get_area() for i in infos) > 0.6 * area
        try:
            ndib = len(page.get_cdrawings()) if not infos or mosaico else 0
        except Exception:
            ndib = 0
        letras = len(texto_pag.strip())
        es_pag_ocr = (pn + 1) in doc.paginas_ocr
        lineas = _lineas_pagina(page)
        palabras_pag = sum(len(t.split()) for t, _, _ in lineas if not NUM_ZONA.fullmatch(t))
        zt = zonas_texto(lineas, page.rect, claves) if claves else []
        if len(zt) >= 4 and palabras_pag < 120 and not es_pag_ocr and doc.primera <= pn < len(pdf) - 1:
            # «La casa del mago»: plano (vectorial o imagen) con los números de las zonas como texto → página entera, pines exactos
            pix = page.get_pixmap(dpi=150)
            img = _pix_a_pil(pix)
            nombre = f"{prefijo}-p{pn + 1:02d}.webp"
            ancho, alto = _guardar(img, os.path.join(carpeta, nombre))
            grande = max((l for l in lineas if not NUM_ZONA.fullmatch(l[0])), key=lambda l: l[2], default=None)
            leyenda = grande[0] if grande and len(grande[0].split()) <= 8 else ""
            out.append({"archivo": nombre, "pag": pn + 1, "ancho": ancho, "alto": alto, "puntos": 6, "nums": len(zt), "tipo": "mapa",
                        "nombre": (leyenda[:1].upper() + leyenda[1:]) if leyenda else titulo or f"Mapa (pág. {pn + 1})", "pagina_completa": True,
                        "zonas": zt, "zonas_texto": True})
            continue
        if (mosaico and (letras < 300 or es_pag_ocr)) or (ndib > 400 and letras < 600):
            if pn + 1 in doc.paginas_ocr and not PALABRAS_MAPA.search(titulo + " " + texto_pag[:400]):
                continue   # página de texto escaneada: el texto ya sale por OCR
            pix = page.get_pixmap(dpi=200)
            img = _pix_a_pil(pix)
            nombre = f"{prefijo}-p{pn + 1:02d}.webp"
            ancho, alto = _guardar(img, os.path.join(carpeta, nombre))
            nums, pal, pos = _ocr_numeros(img) if ocr_mapas else (set(), 0, [])
            puntos = 1 + _puntos_numeros(nums, claves) + _palabras(titulo + " " + texto_pag[:500]) + _puntos_eje(img) - (2 if pn == doc.primera - 1 or pn == len(pdf) - 1 else 0)
            mapa, dudosa, figura = _que_es(img, puntos, 0)
            out.append({"archivo": nombre, "pag": pn + 1, "ancho": ancho, "alto": alto, "puntos": puntos, "nums": len(nums), "figura": figura, "dudosa": dudosa,
                        "tipo": "mapa" if mapa else "ilustracion", "nombre": titulo or f"Página {pn + 1}", "pagina_completa": True,
                        "zonas": zonas_de(pos, claves)})
            _pos_previas[nombre] = pos
            continue
        for info in infos:
            x = info["xref"]
            bb = pymupdf.Rect(info["bbox"]) & page.rect
            cob = bb.get_area() / area
            if x in vistos or cob < 0.08 or usos[x] >= 3:
                continue
            try:
                pix = pymupdf.Pixmap(pdf, x)
            except Exception:
                continue
            if pix.width < 250 or pix.height < 250:
                continue
            # máscaras (transparencia) de la imagen
            try:
                img = _pix_a_pil(pix)
                smask = pdf.xref_get_key(x, "SMask")
                if smask and smask[0] == "xref":
                    m = pymupdf.Pixmap(pdf, int(smask[1].split()[0]))
                    if (m.width, m.height) == img.size:
                        img = img.convert("RGB"); img.putalpha(Image.frombytes("L", (m.width, m.height), m.samples))
            except Exception:
                continue
            # fondo de página a sangre (decoración) → fuera
            if cob > 0.9 and letras > 1500:
                continue
            vistos.add(x)
            # imágenes vacías (rellenos de color) o repetidas con otro xref
            peq = img.convert("L").resize((32, 32))
            datos = peq.tobytes()
            media = sum(datos) / len(datos)
            if (sum((b - media) ** 2 for b in datos) / len(datos)) ** 0.5 < 6:
                continue
            firma = hash(bytes(b // 16 for b in datos))
            if firma in firmas:
                continue
            firmas.add(firma)
            nombre = f"{prefijo}-p{pn + 1:02d}-{len([o for o in out if o['pag'] == pn + 1]) + 1}.webp"
            ruta = os.path.join(carpeta, nombre)
            if img.mode == "RGBA":
                img.save(ruta, "WEBP", quality=85); ancho, alto = img.size
                if max(img.size) > 4096:
                    ancho, alto = _guardar(img, ruta)
            else:
                ancho, alto = _guardar(img, ruta)
            cerca = _texto_cerca(page, bb)
            eje = _eje(img) if cob > 0.12 else 0
            # en un dibujo pequeño y sin muros rectos (una chimenea rayada), los «números» son trazos
            nums, pal, pos = _ocr_numeros(img) if ocr_mapas and cob > (0.12 if eje >= 0.3 else 0.15) else (set(), 0, [])
            zt = zonas_texto(lineas, bb, claves) if claves else []
            pie = _leyenda(lineas, bb, (getattr(doc, "cuerpo", 10) or 10) * 1.25)
            # lámina: página casi sin texto (los planos del final del módulo), con la imagen grande
            lamina = palabras_pag - len((pie or "").split()) < 40 and cob >= 0.25 and doc.primera < pn < len(pdf) - 2
            titulos = {norm_t(t) for t in titulos_por_pagina.values() if t}
            pie_es_lugar = bool(pie) and any(norm_t(pie) in t or t in norm_t(pie) for t in titulos if len(t) > 4)
            # una cuadrícula dibujada es la mejor señal de que es un plano
            rejilla = 3 if cob > 0.2 and eje >= 0.3 and min(img.size) >= 300 and cuadricula(img) else 0
            if not rejilla and cob > 0.3 and isometrico(img):
                rejilla = 3
            puntos = (_puntos_numeros(_nums_fiables(nums, pos, eje, lamina), claves) + _palabras(cerca) + (1 if cob > 0.5 else 0) + (2 if eje > 0.6 else 1 if eje > 0.35 else 0) + rejilla
                      - (2 if pn == doc.primera - 1 or pn == len(pdf) - 1 else 0) + (3 if len(zt) >= 3 else 0) + (2 if lamina else 0) + (1 if lamina and pie else 0) + (1 if lamina and pie_es_lugar else 0))
            if _es_hoja_de_texto(img, pal, cob, pn == len(pdf) - 1):
                puntos = min(puntos, 0)
            leyenda = next((l.strip() for l in cerca.splitlines() if PALABRAS_MAPA.search(l) and len(l.strip()) < 60 and not l.strip()[0].islower()), "") or (pie if lamina or pie_es_lugar else "")
            mapa, dudosa, figura = _que_es(img, puntos, round(cob, 3))
            out.append({"archivo": nombre, "pag": pn + 1, "ancho": ancho, "alto": alto, "puntos": puntos, "nums": len(nums), "figura": figura, "dudosa": dudosa,
                        "tipo": "mapa" if mapa else "ilustracion", "nombre": leyenda or (f"Mapa (pág. {pn + 1})" if mapa else titulo or f"Ilustración (pág. {pn + 1})"), "pagina_completa": False,
                        "zonas": zt if len(zt) >= 3 else zonas_de(pos, claves), **({"zonas_texto": True} if len(zt) >= 3 else {}), "bbox": [round(v, 1) for v in bb], "cobertura": round(cob, 3), "transparente": img.mode == "RGBA",
                        "texto_cerca": re.sub(r"\s+", " ", cerca)[:300]})
            _pos_previas[nombre] = pos
        progreso(f"  imágenes: página {pn + 1}/{len(pdf)}", fin="\r")
    for im in out:
        if im["tipo"] == "mapa":
            try:
                with Image.open(os.path.join(carpeta, im["archivo"])) as i:
                    im["cuadricula"] = datos_cuadricula(i, im.get("cobertura"))
                    if claves and not im.get("zonas_texto"):
                        progreso(f"  buscando las zonas numeradas del mapa de la pág. {im['pag']}…", fin="\r")
                        im["zonas"] = zonas_de(_componentes_con_cache(i), claves)
            except Exception:  # noqa: BLE001
                pass
    progreso("", fin="\r")
    return out


# ---------------------------------------------------------------- galería
def galeria(ruta_pdf, carpeta_assets, progreso=lambda *a, **k: None, minimo=64):
    """Todas las imágenes del PDF (sin duplicados ni fondos de página repetidos) en assets/galeria/, con miniatura, para elegir
    retratos en el editor. → [{archivo, min, pag, ancho, alto}] (rutas relativas a assets)."""
    import hashlib
    dest = os.path.join(carpeta_assets, "galeria")
    os.makedirs(os.path.join(dest, "min"), exist_ok=True)
    with open(ruta_pdf, "rb") as f:
        pdf = pymupdf.open("pdf", f.read())      # sin dejar el archivo abierto (Windows)
    usos = collections.Counter()
    for page in pdf:
        for x in {i[0] for i in page.get_images()}:
            usos[x] += 1
    out, vistos, hechos = [], set(), set()
    for pn, page in enumerate(pdf):
        area = page.rect.width * page.rect.height
        for info in page.get_image_info(xrefs=True):
            x = info.get("xref")
            if not x or x in hechos:
                continue
            hechos.add(x)
            r = pymupdf.Rect(info["bbox"]) & page.rect
            if usos[x] >= 3 and r.get_area() > 0.8 * area:
                continue                      # fondo de página o marco repetido
            try:
                pix = pymupdf.Pixmap(pdf, x)
                if pix.width < minimo or pix.height < minimo:
                    continue
                smask = pdf.xref_get_key(x, "SMask")
                if smask[0] == "xref":
                    try:
                        mask = pymupdf.Pixmap(pdf, int(smask[1].split()[0]))
                        pix = pymupdf.Pixmap(_a_rgb(pix), mask)
                    except Exception:  # noqa: BLE001
                        pass
                if pix.alpha:
                    img = Image.frombytes("RGBA", (pix.width, pix.height), pix.samples)
                    if pix.colorspace and pix.colorspace.n == 1:
                        img = Image.frombytes("LA", (pix.width, pix.height), pix.samples).convert("RGBA")
                else:
                    img = _pix_a_pil(pix)
            except Exception:  # noqa: BLE001
                continue
            from PIL import ImageStat
            if ImageStat.Stat(img.convert("L")).stddev[0] < 4:
                continue                      # imagen casi de un solo color (máscaras, rellenos, papel)
            firma = hashlib.md5(img.convert("L").resize((32, 32)).tobytes()).hexdigest()
            if firma in vistos:
                continue
            vistos.add(firma)
            nombre = f"p{pn + 1:03d}-{x}.webp"
            if img.mode not in ("RGB", "RGBA", "L"):
                img = img.convert("RGBA" if "A" in img.mode else "RGB")
            if max(img.size) > 2048:
                f = 2048 / max(img.size)
                img = img.resize((int(img.width * f), int(img.height * f)), Image.LANCZOS)
            img.save(os.path.join(dest, nombre), "WEBP", quality=85, method=4)
            mini = img.copy(); mini.thumbnail((180, 180))
            mini.save(os.path.join(dest, "min", nombre), "WEBP", quality=70)
            out.append({"archivo": f"galeria/{nombre}", "min": f"galeria/min/{nombre}", "pag": pn + 1, "ancho": img.width, "alto": img.height})
    progreso(f"  galería: {len(out)} imágenes del PDF para elegir retratos")
    return out
