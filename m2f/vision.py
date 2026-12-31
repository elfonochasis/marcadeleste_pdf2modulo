"""Qué es cada imagen: ¿un plano o mapa?, ¿la figura de un personaje o una criatura?

SqueezeNet 1.1 (red ya entrenada, Apache 2.0; data/vision-LICENCIA.txt) saca los rasgos y dos clasificadores entrenados con las 2.043 imágenes de
135 aventuras del Códex deciden. Validado por aventuras enteras: mapas, 90 % de acierto y 91 % encontrados (las reglas de antes: 77 % y 66 %);
figuras, 80 % y 83 %. Solo numpy; unas décimas de segundo por imagen."""
import os

from PIL import Image

from .sistema import RAIZ

MODELO = os.path.join(RAIZ, "data", "vision.npz")
_m = None


def _modelo():
    global _m
    if _m is None:
        import numpy as np
        with np.load(MODELO) as d:
            _m = {k: d[k].astype("f4") for k in d.files}
    return _m


def _conv(x, w, b, paso=1, borde=0):
    import numpy as np
    n, c, k, _ = w.shape
    if borde:
        x = np.pad(x, ((0, 0), (borde, borde), (borde, borde)))
    h, a = (x.shape[1] - k) // paso + 1, (x.shape[2] - k) // paso + 1
    y = np.zeros((n, h * a), "f4")
    for i in range(k):
        for j in range(k):
            y += w[:, :, i, j] @ x[:, i:i + h * paso:paso, j:j + a * paso:paso].reshape(c, -1)
    return np.maximum(y + b[:, None], 0).reshape(n, h, a)


def _maximo(x):
    """Máximo de 3×3 con paso 2, sin relleno."""
    import numpy as np
    h, a = (x.shape[1] - 3) // 2 + 1, (x.shape[2] - 3) // 2 + 1
    return np.maximum.reduce([x[:, i:i + 2 * h:2, j:j + 2 * a:2] for i in range(3) for j in range(3)])


def rasgos(img):
    """512 números que resumen la imagen (sobre blanco si tiene transparencia)."""
    import numpy as np
    m = _modelo()
    g = img.convert("RGBA"); g.thumbnail((448, 448))
    b = Image.new("RGBA", g.size, (255, 255, 255, 255)); b.alpha_composite(g)
    x = np.asarray(b.convert("RGB").resize((224, 224), Image.BILINEAR), dtype="f4") / 255
    x = ((x - np.array([0.485, 0.456, 0.406], "f4")) / np.array([0.229, 0.224, 0.225], "f4")).transpose(2, 0, 1)
    capa = lambda k, x, paso=1, borde=0: _conv(x, m[f"w{k}"], m[f"b{k}"], paso, borde)  # noqa: E731
    x = _maximo(capa(0, x, 2))
    for k in range(8):                       # «fire»: se estrecha y se ensancha con 1×1 y con 3×3
        s = capa(3 * k + 1, x)
        x = np.concatenate([capa(3 * k + 2, s), capa(3 * k + 3, s, borde=1)])
        if k in (1, 3):
            x = _maximo(x)
    return x.mean((1, 2))


def clasificar(img, puntos, cobertura):
    """→ (mapa, figura): por encima de 0, sí; cuanto más lejos de 0, más seguro. `puntos` son los de las reglas de imagenes.py."""
    import numpy as np
    m = _modelo()
    v = np.concatenate([(rasgos(img) - m["media"]) / m["desv"] @ m["pca"].T, (np.array([min(max(puntos, -3), 8), cobertura], "f4") - m["media2"]) / m["desv2"] * 2])
    return tuple(float(np.exp(-m[q + "_g"] * ((m[q + "_v"] - v) ** 2).sum(1)) @ m[q + "_a"] + m[q + "_b"]) for q in ("mapa", "figura"))
