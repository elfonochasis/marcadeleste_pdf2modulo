"""Tablas de dados (rumores, encuentros aleatorios, ofertas…) → tablas aleatorias de Foundry.
Dos formatos: tabla maquetada («1d8 Rumor» + filas numeradas, en una o varias columnas) y lista numerada tras un párrafo que menciona el dado."""
import re

CAB = re.compile(r"^(\d*)d(\d+)\b\s*(.*)$", re.I)
TITULO_TABLA = re.compile(r"^(?:Tabla|Tablas)\b[^.]{3,80}$", re.I)
# «1», «01 - 02», «2-5», «20+», «00» (= 100), con o sin texto detrás
FILA = re.compile(r"^(\d{1,3})(?:\s*(?:[-–]|a)\s*(\d{1,3})|(\+))?(?:\s*[.):\-–]+)?(?:\s+(.*))?$")
CARAS = (2, 3, 4, 6, 8, 10, 12, 20, 100)


def _limpia(t):
    return re.sub(r"\s+", " ", t).strip(" .;:-–")


def _rango(mf, maximo=100):
    a = int(mf.group(1))
    b = maximo if mf.group(3) else int(mf.group(2) or a)
    if mf.group(1) in ("00", "000"):
        a = b = 100
    if mf.group(2) in ("00",):
        b = 100
    return a, b


def _es_celda_numero(x):
    """Línea que es solo el número o rango de una fila («3», «2-5», «20+»)."""
    m = FILA.match(x.texto)
    return bool(m and not m.group(4))


def _region(doc, pag, h, cabeza):
    """Franja horizontal de la tabla: su columna o, si la cabecera cruza el centro, la página entera."""
    mid = doc.ancho / 2
    dos_col = any(x.col == 1 for x in pag)
    otro_lado = [c for c in cabeza if (c.x0 > mid - 12) != (h.x0 > mid - 12)]
    if not dos_col or (h.x0 < mid - 12 < h.x1 - 24) or (otro_lado and all(len(c.texto) < 25 for c in otro_lado)):
        return 0, doc.ancho
    return (0, mid - 5) if h.x0 < mid - 12 else (mid - 12, doc.ancho)


def _filas(doc, cand, h, xnum, tam, maximo):
    """Filas de una tabla a partir de las líneas `cand` (debajo de la cabecera): una fila por número de la columna de la
    izquierda; el resto de líneas va a la fila con el centro vertical más próximo. → (filas, líneas, ¿hasta el final?)"""
    ext, ult_y = [], h.y1
    hasta_final = True
    for x in cand:
        if getattr(h, "fin_titulo", None) and x.y0 < h.fin_titulo - 2:
            continue                      # segunda línea del título
        if x.y0 - ult_y > max(2.4 * tam, 26):
            hasta_final = False
            break
        grande = x.decorativa or x.tam >= doc.cuerpo * 1.18
        if grande or TITULO_TABLA.match(x.texto) or CAB.match(x.texto) and x.x0 < xnum + 12 and not _es_celda_numero(x):
            hasta_final = False
            break
        if x.x0 < xnum - 15 or (x.x0 < xnum + 12 and not FILA.match(x.texto) and len(x.texto) > 25):
            hasta_final = False
            break
        ext.append(x); ult_y = x.y1
    filas = []
    for x in ext:
        mf = FILA.match(x.texto)
        if mf and xnum - 15 <= x.x0 < xnum + 12:
            a, b = _rango(mf, maximo)
            if filas and b < a and filas[-1]["rango"][1] + 1 <= b:
                a = filas[-1]["rango"][1] + 1     # errata del libro («97 - 91» entre 85-86 y 92-93)
            if (filas and a <= filas[-1]["rango"][1]) or a > maximo or b < a:
                hasta_final = False
                ext = ext[:ext.index(x)]
                break
            filas.append({"rango": [a, b], "yc": (x.y0 + x.y1) / 2, "lineas": [x], "resto": mf.group(4) or "", "x_resto": x})
    if filas:
        fin = filas[-1]["yc"] + 2.2 * tam
        ult = filas[-1]
        # por debajo de la última fila solo siguen las líneas que continúan una de sus celdas (misma x)
        xs_ult = [x.x0 for x in ext if abs((x.y0 + x.y1) / 2 - ult["yc"]) < 0.6 * tam]
        dentro = [x for x in ext if (x.y0 + x.y1) / 2 <= ult["yc"] + 0.6 * tam
                  or ((x.y0 + x.y1) / 2 <= fin and any(abs(x.x0 - v) < 10 for v in xs_ult))]
        hasta_final = hasta_final and len(dentro) == len(ext)
        for x in dentro:
            if any(x is f["x_resto"] for f in filas):
                continue
            yc = (x.y0 + x.y1) / 2
            min(filas, key=lambda f: (abs(f["yc"] - yc), -f["yc"]))["lineas"].append(x)
        ext = dentro
    return filas, ext, hasta_final


def _celdas(filas, xnum):
    xs = [x.x0 for f in filas for x in f["lineas"] if not (x is f["x_resto"] and not f["resto"])]
    cols = []
    for x in sorted(set(round(v) for v in xs)):
        if not cols or x - cols[-1][-1] > 18:
            cols.append([x])
        else:
            cols[-1].append(x)
    bordes = [min(c) for c in cols] or [xnum + 20]
    if len(bordes) > 1 and bordes[0] < xnum + 12:
        bordes = bordes[1:] if all(f["resto"] for f in filas) else bordes
    ncol = max(1, len(bordes))
    for f in filas:
        celdas = [""] * ncol
        for x in sorted(f["lineas"], key=lambda x: (round(x.y0), x.x0)):
            t = f["resto"] if x is f["x_resto"] else x.texto
            if not t:
                continue
            k = 0 if x is f["x_resto"] else max([j for j, b in enumerate(bordes) if x.x0 >= b - 9] or [0])
            celdas[k] = (celdas[k] + " " + t).strip() if not celdas[k].endswith(("-", "­")) else celdas[k].rstrip("-­") + t
        f["celdas"] = [_limpia(c) for c in celdas]
    return bordes, ncol


def detectar_maquetadas(doc):
    """Tablas con cabecera de dado («1d8 Rumor», «d20») o con título («Tabla de encuentros…») y filas numeradas a la izquierda,
    en una o varias columnas; siguen en la columna o página siguiente si allí continúa la numeración.
    Devuelve [{titulo?, dado, columnas, filas:[{rango, celdas}], pag, ancla}] y quita del documento las líneas usadas."""
    L = doc.lineas
    por_pag = {}
    for l in L:
        por_pag.setdefault(l.pag, []).append(l)
    usadas, tablas = set(), []
    for i, h in enumerate(L):
        if id(h) in usadas or len(h.texto) > 90:
            continue
        pag = por_pag[h.pag]
        m = CAB.match(h.texto)
        titulo = None
        if m:
            if int(m.group(2)) not in CARAS:
                continue
            if m.group(3) and re.match(r"^[a-záéíóúñ]", m.group(3)) and not h.negrita:
                continue   # «1d6 bandidos atacan…»: es texto, no una cabecera
            if any(_es_celda_numero(x) and x.x1 < h.x0 and abs(x.y0 - h.y0) < 6 for x in pag if x is not h):
                continue   # «1d12 Cocodrilos» con «13 - 22» a su izquierda: es una celda, no la cabecera
        elif TITULO_TABLA.match(h.texto) and not h.texto.rstrip().endswith((".", ",", ";")):
            titulo = h.texto.strip()
        else:
            continue
        cand0 = sorted([x for x in pag if x is not h and id(x) not in usadas and x.y0 >= h.y0 - 3], key=lambda x: (round(x.y0), x.x0))
        cabeza = [x for x in cand0 if abs(x.y0 - h.y0) < 4]
        x0r, x1r = _region(doc, pag, h, cabeza)
        cabeza = [x for x in cabeza if x0r - 2 <= x.x0 < x1r]
        cand = [x for x in cand0 if x.y0 > h.y0 + 3 and x0r - 2 <= x.x0 < x1r]
        if titulo:
            # la columna de números es la de la primera fila numerada que haya justo debajo del título
            prim = next((x for x in cand[:6] if FILA.match(x.texto) and x.y0 - h.y1 < 3 * h.tam), None)
            if not prim:
                continue
            xnum = prim.x0
            # título en varias líneas: las que hay entre el título y la primera fila, fuera de la columna de números
            sigue = [x for x in cand if x.y0 < prim.y0 - 2 and x.x0 > xnum + 30 and abs(x.tam - h.tam) < 1.5
                     and x.y0 - h.y1 < 1.6 * h.tam and not FILA.match(x.texto)]
            sigue = [x for x in sigue if all(abs(x.y0 - z.y0) > 3 for z in cand if z is not x and z.x0 < x.x0 - 30)]
            # no son título las líneas alineadas con las celdas (texto de la primera fila que empieza más arriba que su número)
            x_celdas = [z.x0 for z in cand if abs(z.y0 - prim.y0) < 1.2 * h.tam and z.x0 > prim.x1]
            sigue = [x for x in sigue if all(abs(x.x0 - v) > 10 for v in x_celdas)]
            if sigue:
                titulo += " " + " ".join(x.texto for x in sigue)
                for x in sigue:
                    usadas.add(id(x))
                h.fin_titulo = max(x.y0 for x in sigue) + 3
        else:
            xnum = h.x0
        maximo = 100 if titulo else int(m.group(2)) * int(m.group(1) or 1)
        filas, ext, hasta_final = _filas(doc, cand, h, xnum, h.tam, maximo)
        if len(filas) < 2 and not (titulo and filas):
            continue
        partes = [(filas, ext)]
        # continuación en la otra columna o en la página siguiente
        fin_pag, col = h.pag, h.col
        while hasta_final and filas:
            ultimo = partes[-1][0][-1]["rango"][1]
            if ultimo >= maximo:
                break
            if col == 0 and x1r < doc.ancho and any(x.col == 1 for x in por_pag[fin_pag]):
                sig_pag, sig_col = fin_pag, 1
            else:
                sig_pag, sig_col = fin_pag + 1, 0
            lineas_sig = [x for x in por_pag.get(sig_pag, []) if id(x) not in usadas and (x.col == sig_col or x1r == doc.ancho)]
            lineas_sig.sort(key=lambda x: (round(x.y0), x.x0))
            prim = next((x for x in lineas_sig[:10] if FILA.match(x.texto) and abs(x.x0 - partes[-1][0][-1]["x_resto"].x0) < 15), None)
            if not prim:
                break
            a, _ = _rango(FILA.match(prim.texto), maximo)
            if a != ultimo + 1:
                break
            class _Cab:      # cabecera ficticia justo encima de la continuación
                y0 = min(x.y0 for x in lineas_sig[:4]) - 4; y1 = y0 + 1; x0 = prim.x0; tam = h.tam
            mas, ext2, hasta_final = _filas(doc, [x for x in lineas_sig if x.y0 >= _Cab.y0], _Cab, prim.x0, h.tam, maximo)
            if not mas:
                break
            partes.append((mas, ext2))
            fin_pag, col = sig_pag, sig_col
        todas = [f for p_, _ in partes for f in p_]
        if titulo:
            top = max(f["rango"][1] for f in todas)
            caras = next((c for c in CARAS if c >= top), 100)
            dado = f"1d{caras}"
        else:
            dado = f"{m.group(1) or 1}d{m.group(2)}"
        bordes, ncol = _celdas(todas, xnum)
        nombres = [x.texto for x in sorted(cabeza, key=lambda x: x.x0)]
        resto = (m.group(3).strip() if m else "")
        if len(nombres) == ncol:
            cabs = nombres
        elif resto and ncol == 1:
            cabs = [resto]
        elif resto and len(resto.split()) == ncol:
            cabs = resto.split()
        elif titulo and ncol == 1:
            cabs = ["Resultado"]
        else:
            cabs = ((nombres if len(nombres) > ncol else [resto] if resto else []) + [f"Columna {k + 1}" for k in range(ncol)])[:ncol]
        usadas.add(id(h))
        for x in cabeza:
            usadas.add(id(x))
        for p_, ext_ in partes:
            for f in p_:
                for x in f["lineas"]:
                    usadas.add(id(x))
        t = {"dado": dado, "columnas": cabs, "filas": [{"rango": f["rango"], "celdas": f["celdas"]} for f in todas],
             "pag": h.pag, "ancla": h, "lineas": usadas.copy()}
        if not titulo and m:
            # título justo encima de la cabecera del dado («Tabla de estado del edificio» / «2d6 Resultado»)
            enc = [x for x in pag if x is not h and 0 <= h.y0 - x.y1 < 1.6 * h.tam + 4 and x.x0 < h.x1 + 150 and x.x1 > h.x0 - 20
                   and len(x.texto) < 80 and not x.texto.rstrip().endswith((".", ",", ";", ":")) and not FILA.match(x.texto)]
            enc = [x for x in enc if TITULO_TABLA.match(x.texto) or x.negrita or x.decorativa]
            # o al lado («Tirada 2d6 | Tabla de estado del edificio»)
            enc += [x for x in pag if x is not h and TITULO_TABLA.match(x.texto) and abs((x.y0 + x.y1) / 2 - (h.y0 + h.y1) / 2) < 1.5 * h.tam]
            if enc:
                u = max(enc, key=lambda x: x.y0); titulo = u.texto.strip()
                for _ in range(2):                         # el título ocupa varias líneas («Tabla de encuentros / en el Gran Pantano»)
                    a = next((x for x in pag if x is not u and -0.45 * u.tam < u.y0 - x.y1 < 0.9 * u.tam and x.y0 < u.y0 - 0.5 * u.tam and abs(x.tam - u.tam) < 0.6 and x.fuente == u.fuente and x.col == u.col and abs(x.x0 - u.x0) < 90 and not x.texto.rstrip().endswith((".", ":"))), None)
                    if not a or not (u.decorativa or u.negrita) or len(a.texto) > 70:
                        break
                    titulo = f"{a.texto.strip()} {titulo}"; u = a
        if titulo:
            t["titulo"] = titulo
        tablas.append(t)
    doc.lineas = [l for l in L if id(l) not in usadas or any(l is t["ancla"] for t in tablas)]
    return tablas


DADO_EN_TEXTO = re.compile(r"(?:\(|\b(?:tira|tirar|lanza|lanzar|tirada de|tira en)\s+)?\b(\d*)d(\d+)\)?\s*[:.]?\s*\)?\s*$", re.I)
ITEM = re.compile(r"^(\d{1,3})(?:\s*[-–]\s*(\d{1,3}))?\s*[.)\-–]+\s*(.+)$", re.S)


ITEM_SUELTO = re.compile(r"^(\d{1,3})(?:\s*[-–]\s*(\d{1,3}))?\s+([A-ZÁÉÍÓÚ¡¿].{2,140})$", re.S)      # «2 Ogro malherido»: vale si la numeración es seguida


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
                    mi = ITEM_SUELTO.match(parrafos[j].texto)
                    if mi and int(mi.group(1)) != (filas[-1]["rango"][1] + 1 if filas else 1):
                        mi = None
                if not mi and not filas and j == i + 1 and len(parrafos[j].texto) < 40 and re.match(r"(?i)(?:n[ºo°.]|d\d+|tirada|resultado|\d*d\d+)\b", parrafos[j].texto):
                    j += 1; continue                       # la cabecera: «Nº Encuentro»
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
