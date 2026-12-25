"""Imágenes nítidas: amplía ilustraciones pequeñas sin que se vean píxeles ni quede todo borroso.

Las portadas suelen ir dentro del PDF a poco más de 1.000 px de ancho, y a pantalla completa se quedan cortas. La ampliación ×4 la hace una red
neuronal pequeña, ejecutada solo con numpy: «realesr-animevideov3» de Real-ESRGAN (© 2021 Xintao Wang, licencia BSD de 3 cláusulas), guardada en
data/nitidez.npz. Limpia además las manchas del JPEG. Tarda alrededor de un minuto por portada, así que el resultado se guarda y no se repite."""
import hashlib, os, threading

from .sistema import RAIZ

MODELO = os.path.join(RAIZ, "data", "nitidez.npz")
CACHE = os.path.join(os.path.expanduser("~"), ".marca2foundry", "cache_nitidez")
TESELA, GUARDAR = 224, 60
_red, _candado = None, threading.Lock()


def _capas():
    global _red
    if _red is None:
        import numpy as np
        with np.load(MODELO) as d:
            _red = [(d[f"body.{i}.weight"].astype("f4"), d[f"body.{i}.bias"].astype("f4") if f"body.{i}.bias" in d.files else None)
                    for i in sorted({int(n.split(".")[1]) for n in d.files})]
    return _red


def _convolucion(x, w, b):
    """Convolución 3×3 sin relleno: nueve productos de matrices."""
    import numpy as np
    n, h, a = w.shape[0], x.shape[1] - 2, x.shape[2] - 2
    y = None
    for i in range(3):
        for j in range(3):
            t = w[:, :, i, j] @ x[:, i:i + h, j:j + a].reshape(x.shape[0], -1)
            y = t if y is None else np.add(y, t, out=y)
    y += b[:, None]
    return y.reshape(n, h, a)


def _tesela(x, red):
    import numpy as np
    y = x
    for w, b in red:
        if w.ndim == 4:
            y = _convolucion(y, w, b)
        else:                                       # PReLU
            y = np.where(y > 0, y, y * w[:, None, None])
    h, a = y.shape[1:]; m = (x.shape[1] - h) // 2
    y = y.reshape(3, 4, 4, h, a).transpose(0, 3, 1, 4, 2).reshape(3, h * 4, a * 4)
    return y + x[:, m:m + h, m:m + a].repeat(4, 1).repeat(4, 2)


def ampliar(im, progreso=None):
    """La imagen a cuatro veces su tamaño. La transparencia se amplía aparte."""
    import numpy as np
    from PIL import Image
    alfa = im.getchannel("A") if im.mode in ("RGBA", "LA") else None
    rgb = np.asarray(im.convert("RGB"), "f4").transpose(2, 0, 1) / 255
    with _candado:
        red = _capas()
    m = sum(1 for w, _ in red if w.ndim == 4); H, W = rgb.shape[1:]
    x = np.pad(rgb, ((0, 0), (m, m), (m, m)), "edge"); out = np.empty((H * 4, W * 4, 3), "u1")
    ts = [(i, j) for i in range(0, H, TESELA) for j in range(0, W, TESELA)]
    for n, (i, j) in enumerate(ts):
        h, a = min(TESELA, H - i), min(TESELA, W - j); t = x[:, i:i + h + 2 * m, j:j + a + 2 * m]
        y = _tesela(t, red) if float(np.ptp(t, axis=(1, 2)).max()) > 0.02 else rgb[:, i:i + h, j:j + a].repeat(4, 1).repeat(4, 2)      # un fondo liso no hace falta
        out[i * 4:(i + h) * 4, j * 4:(j + a) * 4] = (y.clip(0, 1) * 255 + 0.5).astype("u1").transpose(1, 2, 0)
        if progreso:
            progreso(n + 1, len(ts))
    r = Image.fromarray(out)
    if alfa:
        r.putalpha(alfa.resize(r.size, Image.LANCZOS))
    return r


def a_tamano(im, lado, progreso=None):
    """La imagen con su lado mayor a `lado` px. Si es pequeña se amplía con la red (como mucho ×4); si es grande, se reduce. Con caché."""
    from PIL import Image
    M = max(im.size)
    if M >= lado * 0.8:                              # ampliar menos de un 25 % no se nota: basta el filtro de siempre
        k = min(1.0, lado / M)
        return im if k == 1 else im.resize((max(1, round(im.width * k)), max(1, round(im.height * k))), Image.LANCZOS)
    k = min(4.0, lado / M); tam = (round(im.width * k), round(im.height * k))
    f = os.path.join(CACHE, hashlib.sha1(repr((1, im.mode, im.size, tam)).encode() + im.tobytes()).hexdigest() + ".webp")
    try:
        with Image.open(f) as g:
            g.load(); os.utime(f); return g.convert(im.mode if im.mode == "RGBA" else "RGB")
    except (OSError, ValueError):
        pass
    try:
        r = ampliar(im, progreso)
    except (OSError, MemoryError, ValueError, ImportError):   # sin el modelo o sin memoria: ampliación suave corriente
        return im.resize(tam, Image.LANCZOS)
    if r.size != tam:
        r = r.resize(tam, Image.LANCZOS)
    try:
        os.makedirs(CACHE, exist_ok=True); t = f"{f}.{os.getpid()}-{threading.get_ident()}"; r.save(t, "WEBP", quality=95, method=2); os.replace(t, f)
        viejos = sorted((os.path.join(CACHE, x) for x in os.listdir(CACHE)), key=os.path.getmtime)
        for v in viejos[:-GUARDAR]:
            os.remove(v)
    except OSError:
        pass
    return r


# ---------------------------------------------------------------- páginas del PDF
def suavizar(pagina):
    """MuPDF repite píxeles al ampliar una imagen más del doble, salvo que el PDF pida suavizarla: se pide (solo en memoria)."""
    d = pagina.parent
    for i in pagina.get_images(full=True):
        try:
            d.xref_set_key(i[0], "Interpolate", "true")
        except Exception:  # noqa: BLE001
            pass
    return pagina


def escala_natural(pagina):
    """Píxeles por punto de la imagen más detallada de entre las que ocupan buena parte de la página. None si no hay ninguna."""
    R = abs(pagina.rect); ks = []
    for i in pagina.get_image_info():
        import pymupdf
        b = pymupdf.Rect(i["bbox"]); v = b & pagina.rect
        if b.width > 1 and b.height > 1 and not v.is_empty and abs(v) > 0.12 * R:
            ks.append(max(i["width"] / b.width, i["height"] / b.height))
    return max(ks) if ks else None


def pagina_natural(pagina, lado):
    """La página tal como está guardada: a la resolución de su imagen principal y, como mucho, con `lado` px. Ni inventa píxeles ni los pierde."""
    from PIL import Image
    import pymupdf
    k = escala_natural(pagina); tope = lado / max(pagina.rect.width, pagina.rect.height)
    z = tope if k is None else min(tope, max(k, 1.5))
    pix = suavizar(pagina).get_pixmap(matrix=pymupdf.Matrix(z, z), alpha=False)
    return Image.frombytes("RGB", (pix.width, pix.height), pix.samples)
