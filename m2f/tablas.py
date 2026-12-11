"""Tablas de dados (rumores, encuentros aleatorios, ofertas…) → tablas aleatorias de Foundry.
Dos formatos: tabla maquetada («1d8 Rumor» + filas numeradas, en una o varias columnas) y lista numerada tras un párrafo que menciona el dado."""
import re

CAB = re.compile(r"^(\d*)d(\d+)\b\s*(.*)$", re.I)
FILA = re.compile(r"^(\d{1,3})(?:\s*[-–]\s*(\d{1,3}))?(?:\s*[.):\-–]+)?(?:\s+(.*))?$")


def _limpia(t):
    return re.sub(r"\s+", " ", t).strip(" .;:-–")


def _region(l, ancho, dos_col):
    if not dos_col:
        return (0, ancho)
    return (0, ancho / 2 - 5) if l.col == 0 else (ancho / 2 - 12, ancho)


def detectar_maquetadas(doc):
    """Devuelve [{titulo?, dado, columnas, filas:[{rango, celdas}], lineas:set(id), pag, ancla}] y marca las líneas usadas."""
    L = doc.lineas
    por_pag = {}
    for l in L:
        por_pag.setdefault(l.pag, []).append(l)
    usadas, tablas = set(), []
    for i, h in enumerate(L):
        if id(h) in usadas:
            continue
        m = CAB.match(h.texto)
        if not m or len(h.texto) > 80 or int(m.group(2)) not in (2, 3, 4, 6, 8, 10, 12, 20, 100):
            continue
        if m.group(3) and re.match(r"^[a-záéíóúñ]", m.group(3)) and not h.negrita:
            continue   # «1d6 bandidos atacan…»: es texto, no una cabecera
        pag = por_pag[h.pag]
        dos_col = any(x.col == 1 for x in pag)
        x0r, x1r = _region(h, doc.ancho, dos_col)
        cand = sorted([x for x in pag if x is not h and id(x) not in usadas and x.y0 >= h.y0 - 3 and x0r - 2 <= x.x0 < x1r], key=lambda x: (round(x.y0), x.x0))
        cabeza = [x for x in cand if abs(x.y0 - h.y0) < 4]
        cuerpo = [x for x in cand if x.y0 > h.y0 + 3]
        # 1) extensión vertical de la tabla
        ext, ult_y, tam = [], h.y1, h.tam
        for x in cuerpo:
            if x.y0 - ult_y > max(2.4 * tam, 26):
                break
            if (x.decorativa or x.tam >= doc.cuerpo * 1.18) and not FILA.match(x.texto):
                break
            if x.x0 < h.x0 + 12 and not FILA.match(x.texto) and len(x.texto) > 25:
                break
            if x.x0 < h.x0 - 8 and not FILA.match(x.texto):
                break
            ext.append(x); ult_y = x.y1
        # 2) celdas de número (filas) a la izquierda
        filas = []
        for x in ext:
            mf = FILA.match(x.texto)
            if x.x0 < h.x0 + 12 and mf:
                a = int(mf.group(1)); b = int(mf.group(2) or a)
                if filas and a <= filas[-1]["rango"][1]:
                    break
                filas.append({"rango": [a, b], "yc": (x.y0 + x.y1) / 2, "lineas": [x], "resto": mf.group(3) or "", "x_resto": x})
        if filas:
            fin = filas[-1]["yc"] + 2.2 * tam
            ext = [x for x in ext if (x.y0 + x.y1) / 2 <= fin]
            # 3) el resto de líneas va a la fila con el centro vertical más próximo
            for x in ext:
                if any(x is f["x_resto"] for f in filas):
                    continue
                yc = (x.y0 + x.y1) / 2
                f = min(filas, key=lambda f: (abs(f["yc"] - yc), -f["yc"]))
                f["lineas"].append(x)
        if len(filas) < 2:
            continue
        caras = int(m.group(2))
        # columnas: agrupar por x0 el contenido de las filas (sin la celda del número)
        xs = []
        for f in filas:
            for x in f["lineas"]:
                if x is f["x_resto"] and not f["resto"]:
                    continue
                xs.append(x.x0 + (0 if x is not f["x_resto"] else 0))
        cols = []
        for x in sorted(set(round(v) for v in xs)):
            if not cols or x - cols[-1][-1] > 18:
                cols.append([x])
            else:
                cols[-1].append(x)
        bordes = [min(c) for c in cols] or [h.x0 + 20]
        # la primera columna de contenido puede empezar en la misma línea que el número
        if len(bordes) > 1 and bordes[0] < h.x0 + 12:
            bordes = bordes[1:] if all(f["resto"] for f in filas) else bordes
        ncol = max(1, len(bordes))
        for f in filas:
            celdas = [""] * ncol
            for x in sorted(f["lineas"], key=lambda x: (round(x.y0), x.x0)):
                t = f["resto"] if x is f["x_resto"] else x.texto
                if not t:
                    continue
                k = 0
                if x is not f["x_resto"]:
                    k = max([j for j, b in enumerate(bordes) if x.x0 >= b - 9] or [0])
                celdas[k] = (celdas[k] + " " + t).strip() if not celdas[k].endswith("-") else celdas[k][:-1] + t
            f["celdas"] = [_limpia(c) for c in celdas]
        nombres = [x.texto for x in sorted(cabeza, key=lambda x: x.x0)]
        resto = m.group(3).strip()
        if len(nombres) == ncol:
            cabs = nombres
        elif resto and ncol == 1:
            cabs = [resto]
        elif resto and len(resto.split()) == ncol:
            cabs = resto.split()
        else:
            cabs = (nombres if len(nombres) > ncol else [resto] if resto else []) + [f"Columna {k + 1}" for k in range(ncol)]
            cabs = cabs[:ncol]
        usadas.add(id(h))
        for x in cabeza:
            usadas.add(id(x))
        for f in filas:
            for x in f["lineas"]:
                usadas.add(id(x))
        tablas.append({"dado": f"{m.group(1) or 1}d{caras}", "columnas": cabs, "filas": [{"rango": f["rango"], "celdas": f["celdas"]} for f in filas],
                       "pag": h.pag, "ancla": h, "lineas": usadas.copy()})
    doc.lineas = [l for l in L if id(l) not in usadas or any(l is t["ancla"] for t in tablas)]
    return tablas


DADO_EN_TEXTO = re.compile(r"(?:\(|\b(?:tira|tirar|lanza|lanzar|tirada de|tira en)\s+)?\b(\d*)d(\d+)\)?\s*[:.]?\s*\)?\s*$", re.I)
ITEM = re.compile(r"^(\d{1,3})(?:\s*[-–]\s*(\d{1,3}))?\s*[.)\-–]+\s*(.+)$", re.S)


def detectar_listas(parrafos):
    """Párrafo que termina mencionando un dado + párrafos numerados a continuación. Devuelve índices para sustituir."""
    out = []
    i = 0
    while i < len(parrafos):
        p = parrafos[i]
        m = DADO_EN_TEXTO.search(p.texto[-60:]) if p.tipo in ("texto", "lista", "leer") else None
        if m and int(m.group(2)) in (3, 4, 6, 8, 10, 12, 20, 100):
            filas, j = [], i + 1
            while j < len(parrafos) and parrafos[j].tipo != "titulo":
                mi = ITEM.match(parrafos[j].texto)
                if not mi:
                    break
                a = int(mi.group(1)); b = int(mi.group(2) or a)
                if filas and a <= filas[-1]["rango"][1]:
                    break
                filas.append({"rango": [a, b], "celdas": [_limpia(mi.group(3))], "par": parrafos[j]})
                j += 1
            caras = int(m.group(2))
            if len(filas) >= 2 and filas[0]["rango"][0] == 1 and filas[-1]["rango"][1] <= caras:
                out.append({"inicio": i, "fin": j, "dado": f"{m.group(1) or 1}d{caras}", "columnas": ["Resultado"], "filas": filas, "pag": p.pag, "intro": p})
                i = j
                continue
        i += 1
    return out
