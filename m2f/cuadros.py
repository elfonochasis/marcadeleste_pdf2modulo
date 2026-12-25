"""Tablas que no se tiran: características, tiradas de salvación, precios, horarios… Se reconocen por sus líneas (tablas con bordes) o porque las
celdas de varias filas seguidas empiezan a la misma altura. Las que tienen una columna 1, 2, 3… y un dado cerca pasan a ser tablas aleatorias."""
import re

from .tablas import CARAS, FILA, _limpia, _rango

VIÑETA = re.compile(r"^\s*[•●▪■◦\-–—·*]\s")
CLAVE_FICHA = re.compile(r"^\s*(?:Clase de armadura|CA|Dados de golpe|DG|TS|Salvaci[oó]n|Moral|Ataques?|Daño|Movimiento|Mov|Alineamiento|Tesoro|Valor (?:en )?P\.?\s?X|PX|BA)\b\s*[:.]?\s*\S", re.I)
CAB_NUM = re.compile(r"^\s*(?:n[ºo°.]*|n[úu]m(?:ero)?\.?|tirada|dado|(\d*)d(\d+)|d(\d+)|resultado)\s*$", re.I)
DADO = re.compile(r"\b(\d*)d(\d+)\b", re.I)


def _filas_visuales(ls):
    """Agrupa líneas de una columna en filas (mismo centro vertical). → [[(x0, x1, texto, línea)]]"""
    out = []
    for l in sorted(ls, key=lambda l: ((l.y0 + l.y1) / 2, l.x0)):
        if VIÑETA.match(l.texto) or re.fullmatch(r"\W", l.texto.strip()) and l.texto.strip() not in "-–—+":       # una lista no es una tabla
            out.append({"yc": (l.y0 + l.y1) / 2, "cs": [(l.x0, l.x1, l.texto, l)], "lista": True}); continue
        yc = (l.y0 + l.y1) / 2; cs = [(a, b, t, l) for a, b, t in (l.celdas or [(l.x0, l.x1, l.texto)])]
        if out and abs(yc - out[-1]["yc"]) < 0.42 * l.tam:
            if not out[-1].get("lista"):
                out[-1]["cs"] += cs
        else:
            out.append({"yc": yc, "cs": cs})
    for f in out:
        f["cs"].sort(key=lambda c: c[0])
    return out


def _alineadas(doc, usadas):
    """Tablas sin bordes."""
    grupos = {}
    for l in doc.lineas:
        if id(l) not in usadas and not l.texto.startswith("⟦"):
            grupos.setdefault((l.pag, l.col), []).append(l)
    out = []
    for (pag, _col), ls in grupos.items():
        fs = _filas_visuales(ls); i = 0
        while i < len(fs):
            if len(fs[i]["cs"]) < 2 or any(c[3].decorativa for c in fs[i]["cs"]):
                i += 1; continue
            tam = fs[i]["cs"][0][3].tam; cols = [c[0] for c in fs[i]["cs"]]; filas = [fs[i]]; j = i + 1; huecos = 0
            while j < len(fs):
                f = fs[j]; cs = f["cs"]
                if f["yc"] - fs[j - 1]["yc"] > 2.0 * tam or any(c[3].decorativa or abs(c[3].tam - tam) > 1.5 for c in cs):
                    break
                if any(c[0] < cols[0] - 8 for c in cs):
                    break
                if len(cs) >= 2:
                    # alguna celda, además de la primera, tiene que empezar donde otra de las filas anteriores
                    if abs(cs[0][0] - cols[0]) > 10 or not any(abs(c[0] - x) < 9 for c in cs[1:] for x in cols[1:]):
                        break
                    huecos = 0
                    for c in cs:
                        if all(abs(c[0] - x) > 22 for x in cols):
                            cols.append(c[0])
                    cols.sort()
                else:                                   # una sola celda: sigue la de arriba (o es una fila sin datos)
                    huecos += 1
                    if huecos > 2 or len(cs[0][2]) > 70 or (abs(cs[0][0] - cols[0]) < 9 and cs[0][1] > cols[1] - 2):
                        break
                filas.append(f); j += 1
            while filas and len(filas[-1]["cs"]) < 2 and abs(filas[-1]["cs"][0][0] - cols[0]) < 9:
                filas.pop()
            llenas = [f for f in filas if len(f["cs"]) >= 2]
            if len(llenas) < 3 or len(llenas) < 0.6 * len(filas) or len(cols) > 9:
                i += 1; continue
            tabla, lineas = [], []
            for f in filas:
                celdas = [""] * len(cols)
                for c in f["cs"]:
                    k = max([n for n, x in enumerate(cols) if c[0] >= x - 9] or [0]); celdas[k] = (celdas[k] + " " + c[2]).strip()
                    if c[3] not in lineas:
                        lineas.append(c[3])
                if len(f["cs"]) == 1 and not celdas[0] and tabla:
                    tabla[-1] = [(a + " " + b).strip() for a, b in zip(tabla[-1], celdas)]
                else:
                    tabla.append(celdas)
            for f in tabla:                             # «Carisma 18 | +3»: el número se ha pegado al nombre
                m = re.fullmatch(r"(\D{3,}?)\s+(\d{1,3})", f[0])
                if m and len(cols) > 2 and not f[-1] and sum(bool(re.fullmatch(r"\d{1,3}", g[1])) for g in tabla) >= 0.6 * len(tabla):
                    f[:] = [m.group(1), m.group(2)] + f[1:-1]
            con = [k for k in range(len(cols)) if any(f[k] for f in tabla)]; tabla = [[f[k] for k in con] for f in tabla]
            todas = [c for f in tabla for c in f if c]
            fichas = sum(bool(CLAVE_FICHA.match(c)) for c in todas)
            media = sum(len(f[0]) for f in tabla) / len(tabla)
            if fichas >= 2 or media > 46 or sum(len(c) for c in todas) / len(todas) > 70:
                i += 1; continue
            out.append({"filas": tabla, "lineas": lineas, "pag": pag, "negrita": all(c[3].negrita for c in filas[0]["cs"])}); i = max(j, i + 1)
    return out


def _con_bordes(doc, usadas):
    """Tablas dibujadas con líneas."""
    import pymupdf
    out, por_pag = [], {}
    for l in doc.lineas:
        if id(l) not in usadas:
            por_pag.setdefault(l.pag, []).append(l)
    for pag, ls in por_pag.items():
        page = doc.pdf[pag - 1]
        try:
            rayas = [d["rect"] for d in page.get_cdrawings() if min(d["rect"][2] - d["rect"][0], d["rect"][3] - d["rect"][1]) < 2.5 or any(i[0] == "re" for i in d.get("items", []))]
            if len(rayas) < 4 or len(rayas) > 2500:
                continue
            encontradas = page.find_tables(strategy="lines_strict").tables
        except Exception:  # noqa: BLE001  (dibujos raros: se queda con lo que se reconozca por la posición)
            continue
        area = abs(page.rect)
        for t in encontradas:
            if t.row_count < 2 or t.col_count < 2 or t.col_count > 12 or abs(pymupdf.Rect(t.bbox)) > 0.75 * area:
                continue
            tabla, mias, apiladas = [], [], 0
            for r in t.rows:
                fila = []
                for c in r.cells:
                    if not c:
                        fila.append(""); continue
                    trozos = [(l, tx) for l in ls if c[1] - 2 <= (l.y0 + l.y1) / 2 <= c[3] + 2 for a, b, tx in (l.celdas or [(l.x0, l.x1, l.texto)]) if c[0] - 2 <= (a + b) / 2 <= c[2] + 2]
                    en = [l for l, _ in trozos]
                    mias += en; txt = ""; apiladas += len({round(l.y0) for l in en if FILA.match(l.texto)}) >= 2      # varias filas del libro en una celda: faltan rayas
                    for l, tx in sorted(trozos, key=lambda x: (round(x[0].y0), x[0].x0)):
                        txt = txt[:-1] + tx if re.search(r"[a-záéíóúñ]-$", txt) and tx[:1].islower() else (txt + " " + tx).strip()
                    fila.append(txt)
                if any(fila):
                    tabla.append(fila)
            n = sum(bool(c) for f in tabla for c in f)
            viejas = [k for k in range(len(tabla[0])) if any(f[k] for f in tabla)] if tabla else []; tabla = [[f[k] for k in viejas] for f in tabla]
            if apiladas or len(tabla) < 2 or len(viejas) < 2 or n < 0.5 * sum(len(f) for f in tabla) or sum(bool(CLAVE_FICHA.match(c)) for f in tabla for c in f if c) >= 3:
                continue
            for l in mias:
                usadas.add(id(l))
            out.append({"filas": tabla, "lineas": mias, "pag": pag, "negrita": all(l.negrita for l in mias if l.texto in tabla[0])})
    return out


def _tirable(c, doc):
    """¿Es una tabla para tirar? Primera columna de números o rangos seguidos y un dado en la cabecera o justo encima. → tabla aleatoria o None"""
    fs = c["filas"]; cab = CAB_NUM.match(fs[0][0]) if fs else None; cuerpo = fs[1:] if cab or not FILA.match(fs[0][0]) else fs
    if len(cuerpo) < 2 or any(not FILA.match(f[0]) or FILA.match(f[0]).group(4) for f in cuerpo):
        return None
    rangos = [_rango(FILA.match(f[0])) for f in cuerpo]
    if any(b < a for a, b in rangos) or any(rangos[k][0] != rangos[k - 1][1] + 1 for k in range(1, len(rangos))) or rangos[0][0] > 4:
        return None
    y = min(l.y0 for l in c["lineas"]); x = c["lineas"][0]
    encima = " ".join(l.texto for l in doc.lineas if l.pag == c["pag"] and l.col == x.col and 0 < y - l.y1 < 60)
    m = DADO.search(fs[0][0]) or next(iter(reversed(list(DADO.finditer(encima)))), None); top = rangos[-1][1]
    if not m and not cab:
        return None
    if m and int(m.group(2)) in CARAS and int(m.group(1) or 1) * int(m.group(2)) >= top:
        dado = f"{m.group(1) or 1}d{m.group(2)}"
    else:
        dado = f"1d{next((k for k in CARAS if k >= top), 100)}"
    cols = [k for k in range(1, len(fs[0])) if any(f[k] for f in cuerpo)]
    if not cols:
        return None
    nombres = [_limpia(fs[0][k]) or f"Columna {k}" for k in cols] if len(cuerpo) < len(fs) else ["Resultado"] if len(cols) == 1 else [f"Columna {k}" for k in cols]
    return {"dado": dado, "columnas": nombres, "filas": [{"rango": list(r), "celdas": [_limpia(f[k]) for k in cols]} for r, f in zip(rangos, cuerpo)], "pag": c["pag"]}


def detectar(doc):
    """Saca del documento las líneas de las tablas. → (tablas para tirar, cuadros), con una línea «ancla» en su sitio."""
    usadas, tirar, cuadros = set(), [], []
    todos = _con_bordes(doc, usadas) + _alineadas(doc, usadas)
    fuera = set()
    for c in todos:
        ls = c["lineas"]; ancla = min(ls, key=lambda l: doc.lineas.index(l))
        t = _tirable(c, doc); texto = " ".join(" ".join(x for x in f if x) for f in c["filas"])
        for l in ls:
            if l is not ancla:
                fuera.add(id(l))
        if t:
            t["ancla"], t["lineas"] = ancla, set(); tirar.append(t)
        else:
            cab = len(c["filas"]) > 2 and (c["negrita"] or (all(f and not re.search(r"\d", f) for f in c["filas"][0]) and any(re.search(r"\d", x) for f in c["filas"][1:] for x in f[1:])))
            ancla.cuadro = len(cuadros); ancla.texto = texto; ancla.spans = [(texto, False, False)]
            cuadros.append({"filas": c["filas"], "cabecera": bool(cab), "pag": c["pag"]})
    doc.lineas = [l for l in doc.lineas if id(l) not in fuera]
    return tirar, cuadros
