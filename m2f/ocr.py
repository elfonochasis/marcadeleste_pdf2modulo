"""OCR incluido: lee el texto de una página escaneada sin Tesseract.

Dos redes de PP-OCR (PaddleOCR, Apache 2.0; data/ocr-LICENCIA.txt): una encuentra los renglones (data/ocr-det.onnx) y otra los lee
(data/ocr-rec.onnx, alfabeto latino con tildes y eñes). Se ejecutan con onnxruntime; sin él, o sin los modelos, `disponible()` es falso y
el programa sigue con Tesseract si lo hay. En páginas de prueba lee igual de bien que Tesseract, unas cuatro veces más despacio."""
import os

from .sistema import RAIZ

_S = {}


def _ruta(n):
    return os.path.join(RAIZ, "data", n)


def disponible():
    if "ok" not in _S:
        try:
            import numpy, onnxruntime, scipy.ndimage  # noqa: F401
            _S["ok"] = all(os.path.exists(_ruta(n)) for n in ("ocr-det.onnx", "ocr-rec.onnx", "ocr-dic.txt"))
        except Exception:  # noqa: BLE001  (onnxruntime puede fallar al cargar su biblioteca: entonces, sin OCR incluido)
            _S["ok"] = False
    return _S["ok"]


def _redes():
    if "det" not in _S:
        import onnxruntime as ort
        op = ort.SessionOptions(); op.log_severity_level = 3
        _S["det"] = ort.InferenceSession(_ruta("ocr-det.onnx"), op, providers=["CPUExecutionProvider"])
        _S["rec"] = ort.InferenceSession(_ruta("ocr-rec.onnx"), op, providers=["CPUExecutionProvider"])
        with open(_ruta("ocr-dic.txt"), encoding="utf-8") as f:
            letras = f.read().split("\n")
        while letras and letras[-1] == "":
            letras.pop()
        _S["dic"] = [""] + letras + [" "]       # 0 = nada (CTC); el último, el espacio
    return _S["det"], _S["rec"], _S["dic"]


def _renglones(img, lado=1280, umbral=0.3):
    """Cajas (x0, y0, x1, y1) de los renglones de texto de la imagen."""
    import numpy as np
    from PIL import Image
    from scipy import ndimage
    det = _redes()[0]
    w, h = img.size; e = min(1, lado / max(w, h)); W, H = max(32, round(w * e / 32) * 32), max(32, round(h * e / 32) * 32)
    x = np.asarray(img.resize((W, H), Image.BILINEAR), dtype="f4") / 255
    x = ((x - np.array([0.485, 0.456, 0.406], "f4")) / np.array([0.229, 0.224, 0.225], "f4")).transpose(2, 0, 1)[None]
    p = det.run(None, {det.get_inputs()[0].name: x})[0][0, 0]
    etiquetas, _ = ndimage.label(p > umbral); out = []
    for i, s in enumerate(ndimage.find_objects(etiquetas)):
        y0, y1, x0, x1 = s[0].start, s[0].stop, s[1].start, s[1].stop
        if y1 - y0 < 3 or x1 - x0 < 3 or p[s][etiquetas[s] == i + 1].mean() < 0.5:
            continue
        d = (y1 - y0) * 0.4 + 1               # la red marca el corazón del renglón: se ensancha hasta cubrir las letras
        out.append((max(0, (x0 - d) * w / W), max(0, (y0 - d) * h / H), min(w, (x1 + d) * w / W), min(h, (y1 + d) * h / H)))
    return out


def leer(img, lote=16):
    """Renglones de la imagen: [{"caja": (x0, y0, x1, y1), "texto", "confianza" (0–1), "palabras": [(x0, x1, palabra)]}], en píxeles."""
    import numpy as np
    from PIL import Image
    _, rec, dic = _redes()
    img = img.convert("RGB"); cajas = _renglones(img); out = [None] * len(cajas)
    orden = sorted(range(len(cajas)), key=lambda i: (cajas[i][2] - cajas[i][0]) / max(1, cajas[i][3] - cajas[i][1]))      # por lotes de anchura parecida
    for a in range(0, len(orden), lote):
        ids = orden[a:a + lote]
        tiras = []
        for i in ids:
            c = img.crop(tuple(int(v) for v in cajas[i]))
            tiras.append(np.asarray(c.resize((max(8, round(c.width * 48 / max(1, c.height))), 48), Image.BILINEAR), dtype="f4"))
        ancho = max(t.shape[1] for t in tiras); x = np.zeros((len(tiras), 3, 48, ancho), "f4")
        for k, t in enumerate(tiras):
            x[k, :, :, :t.shape[1]] = ((t / 255 - 0.5) / 0.5).transpose(2, 0, 1)
        y = rec.run(None, {rec.get_inputs()[0].name: x})[0]; cual, prob = y.argmax(2), y.max(2); pasos = y.shape[1]
        for k, i in enumerate(ids):
            x0, y0, x1, y1 = cajas[i]; por_paso = ancho / pasos * (x1 - x0) / tiras[k].shape[1]      # píxeles de la página por paso de la red
            letras, ps, palabras, antes = [], [], [], 0
            for t, c in enumerate(cual[k]):
                if c and c != antes and c < len(dic):
                    letras.append(dic[c]); ps.append(float(prob[k, t]))
                    if dic[c] != " ":
                        if not palabras or letras[-2:-1] == [" "] or len(letras) == 1:
                            palabras.append([x0 + t * por_paso, 0, ""])
                        palabras[-1][1] = min(x1, x0 + (t + 1.5) * por_paso); palabras[-1][2] += dic[c]
                antes = c
            out[i] = {"caja": cajas[i], "texto": " ".join("".join(letras).split()), "confianza": sum(ps) / len(ps) if ps else 0.0, "palabras": [tuple(p) for p in palabras]}
    return [o for o in out if o and o["texto"]]
