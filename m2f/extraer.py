"""PDF → proyecto (JSON editable + imágenes). El proyecto se revisa (opcional) y luego se construye el módulo."""
import collections, json, os, re
from . import pdfdoc, estructura, tablas, fichas, objetos, imagenes, enriquecer
from .fichas import norm
from .foundry import slug

LICENCIA = re.compile(r"open game license|following text is the property of wizards|designation (?:of|and) product identity|this license is approved|product identity|open game content", re.I)
CAPITULO = re.compile(r"^(?:\d{1,2}\s*[.\-–)]|[IVX]{1,4}\s*[.\-–)]|cap[ií]tulo|parte|ap[eé]ndice|acto|ep[ií]logo|pr[oó]logo|anexo)", re.I)


def _limpiar_titulo(t):
    """Quita restos del logotipo («… Aventuras», «el.») y arregla las mayúsculas («El Ojo De SANNA» → «El ojo de Sanna»)."""
    t = re.sub(r"\s+", " ", t).strip()
    t = re.sub(r"\s+(?:aventuras|cl[aá]sicos|cr[oó]nicas)\b.*$", "", t, flags=re.I)
    t = re.sub(r"\s+\w{1,3}\.$", "", t).strip(" .")
    pal = t.split()
    if pal and (t.isupper() or any(w.isupper() and len(w) > 2 for w in pal) or sum(w[:1].isupper() for w in pal[1:]) >= max(2, len(pal) - 2)):
        menores = {"de", "del", "la", "las", "el", "los", "y", "en", "a", "con", "por"}
        pal = [w.lower() if i and w.lower() in menores else (w[:1].upper() + w[1:].lower()) for i, w in enumerate(pal)]
        t = " ".join(pal)
    return t[:1].upper() + t[1:]


def titulo_del_pdf(doc, ruta):
    # 1) Los módulos de la Marca ponen el título, en grande, justo encima de «Créditos» (la portada suele ser una imagen
    #    y su OCR no es fiable: «Duesos De IxAMBEL»).
    from . import aventuras
    suyo = aventuras.titulo_elegido(doc.pdf) if doc.pdf else ""
    if suyo:
        return suyo
    lineas = [l for l in doc.lineas if l.pag <= doc.primera + 3]
    for i, l in enumerate(lineas):
        if re.fullmatch(r"\s*cr[ée]ditos\s*:?\s*", l.texto, re.I) and i:
            bloque = []
            j = i - 1
            while j >= 0 and lineas[j].pag == l.pag and lineas[j].tam >= max(l.tam, doc.cuerpo) * 1.5:
                bloque.insert(0, lineas[j])
                j -= 1
            if bloque:
                mayor = max(x.tam for x in bloque)
                t = _limpiar_titulo(" ".join(x.texto for x in bloque if abs(x.tam - mayor) < 0.6))
                if 3 < len(t) < 90:
                    return t
    cand = [l for l in doc.lineas if l.pag <= doc.primera + 2 and re.search(r"[A-Za-zÁÉÍÓÚáéíóú]{3}", l.texto) and not re.search(r"m[oó]dulo para|para su uso|compatible|nivel", l.texto, re.I)]
    if cand:
        mayor = max(l.tam for l in cand)
        if mayor >= doc.cuerpo * 1.6:
            partes = [l for l in cand if abs(l.tam - mayor) < 0.6]
            pag = partes[0].pag
            t = _limpiar_titulo(" ".join(l.texto for l in partes if l.pag == pag))
            if 3 < len(t) < 90 and not re.fullmatch(r"(?i)(?:[ií]ndice|cr[eé]ditos|pr[oó]logo|introducci[oó]n|presentaci[oó]n|cr[oó]nicas|contenidos?|sumario|aventuras?)\W*", t):      # mejor el nombre del archivo que «Índice»
                return t
    base = os.path.splitext(os.path.basename(ruta))[0]
    base = re.sub(r"^[0-9a-f]{8}-", "", base)
    base = re.sub(r"^[a-z]{1,3}\d{1,3}[-_ ]", "", base, flags=re.I)
    base = re.sub(r"[_\-]+(\d)?$", "", base)
    return base.replace("-", " ").replace("_", " ").strip().capitalize() or "Aventura"


def codigo_del_pdf(ruta):
    m = re.search(r"(?:^|[-_ ])([A-Z]{1,3}\d{1,3})(?:[-_ ]|$)", os.path.basename(ruta), re.I)
    return m.group(1).upper() if m else ""


class ErrorPDF(Exception):
    pass


def huella(ruta):
    import hashlib
    with open(ruta, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def proteger_ediciones(salida, forzar=False):
    """Si proyecto.json se ha editado a mano desde la última extracción, no se sobrescribe sin --forzar (y siempre se guarda copia)."""
    ruta = os.path.join(salida, "proyecto.json")
    marca = os.path.join(salida, ".huella")
    if not os.path.exists(ruta):
        return
    editado = not os.path.exists(marca) or open(marca).read().strip() != huella(ruta)
    if editado and not forzar:
        raise ErrorPDF(f"{ruta} tiene cambios hechos a mano. Usa --forzar para volver a extraer (se guardará una copia en proyecto.json.bak), "
                       "o ejecuta «construir» para usar tus cambios.")
    import shutil
    shutil.copy2(ruta, ruta + ".bak")


def abrir_pdf(ruta):
    import pymupdf
    if not os.path.exists(ruta):
        raise ErrorPDF(f"No existe el archivo: {ruta}")
    try:
        pdf = pymupdf.open(ruta)
    except Exception as e:  # noqa: BLE001
        raise ErrorPDF(f"No se puede abrir como PDF ({e}). ¿Está dañado o incompleto?")
    with pdf:
        if pdf.needs_pass and not pdf.authenticate(""):
            raise ErrorPDF("El PDF está protegido con contraseña.")
        if len(pdf) == 0:
            raise ErrorPDF("El PDF no tiene páginas.")


def extraer(ruta_pdf, salida, juego="aventuras", ocr="auto", imagenes_on=True, ref=None, progreso=None, forzar=False, propio=True):
    from .registro import Registro
    os.makedirs(salida, exist_ok=True)
    reg = progreso if isinstance(progreso, Registro) else Registro(os.path.join(salida, "registro.txt"))
    progreso = reg
    abrir_pdf(ruta_pdf)
    proteger_ediciones(salida, forzar)
    progreso(f"Leyendo {os.path.basename(ruta_pdf)}…")
    doc = pdfdoc.cargar(ruta_pdf, ocr=ocr, progreso=progreso, cache=_dir_cache(salida))
    if doc.paginas_ocr:
        progreso(f"  páginas leídas por OCR: {', '.join(map(str, doc.paginas_ocr))}")
    if sum(len(l.texto) for l in doc.lineas) < 200:
        reg.aviso("lectura", "casi no hay texto legible (¿PDF escaneado sin Tesseract instalado o con --ocr nunca?)")
    titulo = titulo_del_pdf(doc, ruta_pdf)
    codigo = codigo_del_pdf(ruta_pdf)
    progreso(f"  título: {titulo}")

    # 1) tablas maquetadas (antes de formar párrafos: se quedan sus líneas)
    tabs, cuadros = [], []
    with reg.etapa("tablas maquetadas"):
        tabs = tablas.detectar_maquetadas(doc)
        from . import cuadros as mod_cuadros
        mas, cuadros = mod_cuadros.detectar(doc)
        tabs += mas
        for k, t in enumerate(tabs):
            a = t["ancla"]; a.texto = f"⟦TABLA:{k}⟧"; a.spans = [(a.texto, False, False)]
    # 2) párrafos y títulos (imprescindible)
    pars = estructura.Analizador(doc).parrafos()
    seccion_de, cur = [], ""
    for p in pars:
        if p.tipo == "titulo":
            cur = p.texto
        seccion_de.append(cur)
    # 3) tablas en forma de lista numerada
    tablas_out, tablas_html, lista_idx = [], {}, {}
    with reg.etapa("tablas aleatorias"):
        listas = tablas.detectar_listas(pars)
        for k, t in enumerate(tabs):
            nombre_base = _limpia_titulo(t["titulo"]) if t.get("titulo") else _nombre_tabla(pars, f"⟦TABLA:{k}⟧", seccion_de)
            cols = t["columnas"]
            largas = [sum(len(f["celdas"][c]) for f in t["filas"] if c < len(f["celdas"])) / max(1, len(t["filas"])) for c in range(len(cols))]
            if len(cols) == 2 and largas[1] > 30 and largas[0] < 30:
                # «Resultado | Efecto»: una sola tabla con las dos celdas
                tablas_out.append({"incluir": True, "nombre": nombre_base, "dado": t["dado"], "pag": t["pag"], "grupo": k, "columna": " / ".join(cols),
                                   "filas": [{"rango": f["rango"], "texto": (f"{f['celdas'][0]}: {f['celdas'][1]}" if f["celdas"][0] else f["celdas"][1])}
                                             for f in t["filas"]]})
            else:
                for c, col in enumerate(cols):
                    nombre = nombre_base if len(cols) == 1 else f"{nombre_base}: {col}"
                    tablas_out.append({"incluir": True, "nombre": nombre, "dado": t["dado"], "pag": t["pag"], "grupo": k, "columna": col,
                                       "filas": [{"rango": f["rango"], "texto": f["celdas"][c] if c < len(f["celdas"]) else ""} for f in t["filas"]]})
            tablas_html[k] = {x: v for x, v in t.items() if x not in ("ancla", "lineas")}
        for t in listas:
            k = len(tabs) + len(lista_idx)
            nombre = _limpia_titulo(seccion_de[t["inicio"]]) or "Tabla"
            intro = t["intro"].texto
            mt = re.search(r"([A-ZÁÉÍÓÚ][^.:()]{3,60}?)\s*(?:\(|:|\s+\(?\d*d\d+)", intro)
            if mt and len(mt.group(1)) < 60 and re.search(r"tabla|encuentro|rumor|resultado|evento|tesoro", mt.group(1), re.I):
                nombre = mt.group(1).strip()
            tablas_out.append({"incluir": True, "nombre": nombre, "dado": t["dado"], "pag": t["pag"], "grupo": k, "columna": "Resultado",
                               "filas": [{"rango": f["rango"], "texto": f["celdas"][0]} for f in t["filas"]]})
            tablas_html[k] = {"dado": t["dado"], "columnas": ["Resultado"], "filas": [{"rango": f["rango"], "celdas": f["celdas"]} for f in t["filas"]]}
            lista_idx[t["inicio"]] = (k, t["fin"])
        for t in tablas_out:
            h = tablas_html[t["grupo"]]; t["frase"] = (". ".join(filter(None, [h.get("titulo"), " | ".join([h["dado"], *(c for c in h["columnas"] if not re.match(r"Columna \d", c))])])) + ". " + "; ".join(("{}" if f["rango"][0] == f["rango"][1] else "{}-{}").format(*f["rango"]) + " " + " | ".join(f["celdas"]) for f in h["filas"]))[:2000]
        for t in tablas_out:                              # «Equipo» (el apartado) + «Rumores» (la columna): manda lo que dice la tabla
            col = re.sub(r"(?i)^(?:n[º.o]*|tirada|resultado del?|tipo de)\s+", "", t["columna"]).strip()
            m_ = re.match(r"(?i)(rumor|encuentro|suceso|evento|clima|tesoro|objeto|complicaci|reacci|criatura|monstruo|nombre)", col)
            if m_ and norm(m_.group(1)) not in norm(t["nombre"]) and len(col) < 40 and not re.match(r"(?i)tabla\b", t["nombre"]):
                t["nombre"] = f"{col[:1].upper()}{col[1:]}: {t['nombre']}"
        for t in tablas_out:
            t["nombre"] = re.sub(r"(?i)\s*:?\s*⟦[^⟧]*⟧", "", t["nombre"]).strip() or "Tabla"
        # nombres repetidos → numerados
        vistos_t = collections.Counter(t["nombre"] for t in tablas_out)
        n_t = collections.Counter()
        for t in tablas_out:
            if vistos_t[t["nombre"]] > 1:
                n_t[t["nombre"]] += 1
                t["nombre"] = f"{t['nombre']} ({n_t[t['nombre']]})"
    progreso(f"  tablas aleatorias: {len(tablas_out)}; otras tablas: {len(cuadros)}")

    from .aprender import Aprendido
    sabe = Aprendido(titulo, propio)                       # lo corregido en el editor en otras conversiones
    # 4) fichas de criaturas y PNJ
    ref = ref or {}
    cat = objetos.Catalogo(ref, juego) if ref else None
    actores, par_ficha = [], {}
    with reg.etapa("fichas"):
        conocidos = {}
        for e in ref.get("indice", []):
            if e["type"] == "npc" and e["juego"] in ("aventuras", juego):
                n = re.sub(r"\s*\(.*?\)", "", e["name"]).split(",")[0].strip()
                if 3 < len(n) < 30:
                    conocidos.setdefault(norm(n), n)
        vistos = {}; cuantos = {}      # párrafo → cuántos hay en ese sitio
        for d, idx in fichas.extraer(pars, lambda i: _limpia_titulo(seccion_de[i]), conocidos):
            if juego == "cronicas":
                _ca_cronicas(d)
            try:
                notas = _notas_actor(d, pars, titulo, ref, juego)
                equipo = []
                if d.get("equipo") and cat:
                    for doc_o, uuid, magico in objetos.equipo_pnj(d["equipo"], cat, titulo, d["pag"]):
                        equipo.append({"doc": doc_o, "uuid_ref": uuid, "magico": magico})
            except Exception as e:  # noqa: BLE001
                reg.aviso("fichas", f"«{d.get('nombre')}» (pág. {d.get('pag')}): {e}"); notas, equipo = "", []
            for aviso in _revisar_ficha(d):
                reg.aviso("fichas", aviso)
            a = {"incluir": True, "carpeta": "PNJ" if d["pnj"] else "Criaturas", "datos": d, "notas_html": notas, "equipo": equipo}
            if d.get("numero"):
                cuantos.update({i: d["numero"] for i in idx})
            k = norm(d["nombre"])
            if k not in vistos and k.endswith("s") and k[:-1] in vistos and _misma_ficha(d, actores[vistos[k[:-1]]]["datos"]):
                k = k[:-1]                             # «Zombie» y «(6) Zombies»: la misma criatura
            if k in vistos:   # misma criatura repetida: se queda la ficha más completa
                prev = vistos[k]
                if _misma_ficha(d, actores[prev]["datos"]):
                    if len(d["ficha"]) > len(actores[prev]["datos"]["ficha"]):
                        actores[prev] = a
                    for i in idx:
                        par_ficha[i] = prev
                    continue
                d["nombre"] = f"{d['nombre']} (pág. {d['pag']})"   # mismo nombre, datos distintos: se conservan las dos
            vistos[norm(d["nombre"])] = len(actores)
            for i in idx:
                par_ficha[i] = len(actores)
            actores.append(a)
    progreso(f"  fichas: {len(actores)} ({sum(1 for a in actores if a['carpeta'] == 'PNJ')} PNJ)")
    # 4b) quien sale en la aventura sin ficha: criaturas del bestiario citadas con su número y personajes con nombre
    if ref:
        with reg.etapa("criaturas y personajes sin ficha"):
            from . import citados
            filas = [(f["texto"], t["pag"]) for t in tablas_out for f in t["filas"]] + [(" ".join(map(str, f)), c.get("pag")) for c in cuadros for f in c["filas"]]
            cri = citados.criaturas(pars, actores, ref, juego, set(par_ficha), filas); per = citados.personajes(pars, seccion_de, actores, titulo, ref, juego)
            actores += cri + per
            if cri or per:
                progreso(f"  sin ficha en el módulo: {len(cri)} criaturas del bestiario y {len(per)} personajes")

    with reg.etapa("lo aprendido"):
        sabe.buscar("actores", pars, sabe.aplicar("actores", actores)); sabe.aplicar("tablas", tablas_out)

    # 5) objetos
    objs = []
    with reg.etapa("objetos"):
        if cat:
            for e in objetos.detectar(pars, cat, titulo):
                if e.get("cantidad", 1) > 1:
                    e["doc"]["system"]["quantity"] = e["cantidad"]
                objs.append({"incluir": True, **e})
            nombres = {norm(o["doc"]["name"]) for o in objs}
            for a in actores:
                for e in a["equipo"]:
                    if e["magico"] and norm(e["doc"]["name"]) not in nombres:
                        nombres.add(norm(e["doc"]["name"]))
                        objs.append({"incluir": True, "clave": norm(e["doc"]["name"]), "doc": e["doc"], "uuid_ref": e["uuid_ref"], "pag": a["datos"]["pag"],
                                     "frase": f"Equipo de {a['datos']['nombre']}: {a['datos']['equipo'][:360]}", "puntos": 3})
        else:
            reg.aviso("objetos", "no hay datos de referencia del sistema (data/referencia.json): no se buscan objetos")
            sabe.buscar("objetos", pars, sabe.aplicar("objetos", objs))
    progreso(f"  objetos: {len(objs)}")

    # 6) imágenes y mapas
    imgs = []
    claves_zona = set()
    for p in pars:
        m = re.match(r"^(\d{1,2}[a-z]?)\s*[.\-–)]+\s*[-–.]?\s*[A-ZÁÉÍÓÚ]", p.texto) or re.search(r"\((\d{1,2}[a-z]?)\)\s*$", p.texto[:80] if p.tipo == "titulo" else "")
        if m and (p.tipo == "titulo" or len(p.texto) > 20):
            claves_zona.add(m.group(1))
    if imagenes_on:
        with reg.etapa("imágenes"):
            titulos_pag = {}
            for p, s in zip(pars, seccion_de):
                titulos_pag.setdefault(p.pag, _limpia_titulo(s))
            claves = set()
            for p in pars:
                m = re.match(r"^(\d{1,2}[a-z]?)\s*[.\-–)]+\s*[-–.]?\s*[A-ZÁÉÍÓÚ]", p.texto) or re.search(r"\((\d{1,2}[a-z]?)\)\s*$", p.texto[:80] if p.tipo == "titulo" else "")
                if m and (p.tipo == "titulo" or len(p.texto) > 20):
                    claves.add(m.group(1))
            imgs = imagenes.extraer(doc, os.path.join(salida, "assets"), slug(titulo, 30), titulos_pag, progreso=progreso, claves=claves if len(claves) >= 4 else None,
                                    cache=_dir_cache(salida))
            for im in imgs:
                im["incluir"] = True
        progreso(f"  imágenes: {len(imgs)} ({sum(1 for i in imgs if i['tipo'] == 'mapa')} mapas)")
    galeria = []
    if imagenes_on:
        with reg.etapa("galería"):
            galeria = imagenes.galeria(ruta_pdf, os.path.join(salida, "assets"), progreso=progreso)
    # 6b) comparación con el sistema, conjuros, retratos y tesoros
    with reg.etapa("comparación con el sistema"):
        if ref:
            enriquecer.comparar_con_sistema(actores, objs, ref, juego)
            for a in actores:
                if a.get("sin_ficha"):
                    a["en_sistema"] = None
            for a in actores:
                if a.get("citada") and not a["en_sistema"]:      # no debería pasar: el nombre sale del propio compendio
                    a["usar_sistema"] = False
            nuevos = [a["datos"]["nombre"] for a in actores if not a.get("en_sistema")]
            progreso(f"  criaturas y PNJ que no están en el sistema: {len(nuevos)} de {len(actores)}")
    with reg.etapa("conjuros"):
        n = 0
        for a in actores:
            a["conjuros"] = enriquecer.conjuros_de(a["datos"].get("conjuros"), cat, a["datos"].get("ts_clase"))
            n += len(a["conjuros"])
            for c in a["conjuros"]:
                if not c["uuid_ref"]:
                    reg.aviso("conjuros", f"«{c['nombre']}» ({a['datos']['nombre']}) no está en el compendio del sistema: se crea con su nombre")
        if n:
            progreso(f"  conjuros de PNJ: {n}")
    if imgs:
        with reg.etapa("retratos"):
            enriquecer.retratos([a for a in actores if not a.get("citada") and not a.get("sin_ficha")], imgs, os.path.join(salida, "assets"), progreso)
            n = sum(1 for a in actores if a.get("retrato"))
            if n:
                progreso(f"  retratos y tokens: {n}")
    tesoros_out = []
    with reg.etapa("tesoros"):
        tesoros_out = enriquecer.tesoros(pars, seccion_de, actores, excluir=set(par_ficha))
        sabe.aplicar("tesoros", tesoros_out)
        # los objetos mágicos que nombra cada tesoro (para enlazarlos)
        for t in tesoros_out:
            fn = norm(t["frase"])
            t["magicos"] = [o["clave"] for o in objs if len(o["clave"]) > 5 and re.sub(r"\s*\+\d", "", o["clave"]) in fn]
        progreso(f"  tesoros: {len(tesoros_out)} (≈ {round(sum(t['valor_mo'] for t in tesoros_out)):,} mo)".replace(",", "."))

    if sabe.n:
        progreso(f"  aprendido de tus correcciones: {sabe.n} {'cambio' if sabe.n == 1 else 'cambios'}")

    # el texto que el OCR leyó dentro de un plano (rótulos sueltos) no va al diario
    pags_plano = {im["pag"] for im in imgs if im.get("pagina_completa") and im["tipo"] == "mapa"}
    if pags_plano:
        antes = len(pars)
        quitar = {i for i, p in enumerate(pars) if p.pag in pags_plano and all(l.ocr for l in p.lineas) and i not in par_ficha}
        if quitar:
            progreso(f"  rótulos de planos leídos por OCR que no pasan al diario: {len(quitar)}")
            pars = [p for i, p in enumerate(pars) if i not in quitar]
            seccion_de = [s for i, s in enumerate(seccion_de) if i not in quitar]
            remap = {}
            j = 0
            for i in range(antes):
                if i not in quitar:
                    remap[i] = j; j += 1
            par_ficha = {remap[i]: v for i, v in par_ficha.items() if i in remap}
            lista_idx = {remap[i]: (k, remap.get(fin, fin - sum(1 for q in quitar if q < fin))) for i, (k, fin) in lista_idx.items() if i in remap}

    # 7) diario: páginas con bloques (texto, fichas, tablas, imágenes)
    paginas = _paginas(pars, seccion_de, par_ficha, lista_idx, tablas_html, imgs, titulo, cuantos, cuadros, [a["datos"]["nombre"] for a in actores], doc.primera)
    proyecto = {"version_formato": 1, "version": "1.0.0", "titulo": titulo, "codigo": codigo, "id_modulo": "marca-" + slug((codigo + " " if codigo else "") + titulo),
                "juego": juego, "fuente": os.path.abspath(ruta_pdf), "paginas_pdf": doc.paginas, "paginas_ocr": doc.paginas_ocr,
                "diario": paginas, "tablas_html": {str(k): {"dado": v["dado"], "columnas": v["columnas"], "titulo": v.get("titulo"), "pag": v.get("pag"),
                                                     "filas": [{"rango": f["rango"], "celdas": f["celdas"]} for f in v["filas"]]} for k, v in tablas_html.items()},
                "actores": actores, "objetos": objs, "tablas": tablas_out, "imagenes": imgs, "galeria": galeria, "tesoros": tesoros_out,
                "claves_zona": sorted(claves_zona, key=lambda x: (len(x), x)), "avisos": reg.avisos}
    previo = os.path.join(salida, "proyecto.json.bak")
    if os.path.exists(previo):   # se mantiene la versión del módulo para que Foundry vea la actualización
        try:
            proyecto["version"] = json.load(open(previo, encoding="utf-8")).get("version", "1.0.0")
        except Exception:  # noqa: BLE001
            pass
    registros_con_mayuscula(proyecto)
    ruta = os.path.join(salida, "proyecto.json")
    from .almacen import escribir
    escribir(ruta, proyecto, indent=1)
    with open(os.path.join(salida, ".huella"), "w") as f:
        f.write(huella(ruta))
    from . import reproceso
    reproceso.anotar(salida, proyecto, **reproceso.firma(ref), ocr=ocr, imagenes=imagenes_on, pierde=None)
    reg.guardar()
    return proyecto


def mayuscula(t):
    """«joya pectoral representando un águila» → «Joya pectoral…». Ni los dados («d6», «1d4 lobos») ni las monedas («mo») se tocan."""
    if not isinstance(t, str) or re.fullmatch(r"(?i)\s*(?:[mp][opec]|pp|px|pg|dg|ca|n/a)\.?\s*", t):
        return t
    m = re.match(r"((?:<[^>]+>|[\s«\"'“‘(\[¡¿*•·–—-])*)([a-záéíóúüñ])(?!\d)", t)
    return t[:m.start(2)] + m.group(2).upper() + t[m.end(2):] if m else t


def registros_con_mayuscula(pr):
    """Cada registro de tesoros, objetos de valor, objetos y tablas empieza por mayúscula (al final: por dentro se comparan en minúsculas).
    También al abrir el editor y al construir: los proyectos de versiones anteriores los tienen en minúscula."""
    dic = lambda l: [x for x in l or [] if isinstance(x, dict)]  # noqa: E731
    for t in dic(pr.get("tesoros")):
        t["seccion"] = mayuscula(t.get("seccion"))
        for o in dic(t.get("objetos")):
            o["que"] = mayuscula(o.get("que"))
        if isinstance(t.get("notas"), list):
            t["notas"] = [mayuscula(x) for x in t["notas"]]      # «magicos» no: son las claves de sus objetos
    for t in dic(pr.get("tablas")):
        t["nombre"], t["columna"] = mayuscula(t.get("nombre")), mayuscula(t.get("columna"))
        for f in dic(t.get("filas")):
            f["texto"] = mayuscula(f.get("texto"))
    for o in dic(pr.get("objetos")):
        if isinstance(o.get("doc"), dict):
            o["doc"]["name"] = mayuscula(o["doc"].get("name"))
    for a in dic(pr.get("actores")):
        for x in (a.get("datos") or {}).get("ataques") or [] if isinstance(a.get("datos"), dict) else []:
            if isinstance(x, list) and x:
                x[0] = mayuscula(x[0])
    return pr


def _misma_ficha(a, b):
    return (a["ca"], a["dg"], a["pg"]) == (b["ca"], b["dg"], b["pg"]) or a["ficha"][:60] == b["ficha"][:60] or a["ficha"] in b["ficha"] or b["ficha"] in a["ficha"]


def _revisar_ficha(d):
    """Valores fuera de lo razonable: se avisan para revisarlos a mano."""
    out, n = [], d["nombre"]
    if not -10 <= d["ca"] <= 12:
        out.append(f"«{n}» (pág. {d['pag']}): CA {d['ca']} fuera de lo normal")
    if d["dg"] > 30 or d["pg"] > 400:
        out.append(f"«{n}» (pág. {d['pag']}): DG {d['dg']} / PG {d['pg']} muy altos")
    if not d["ataques"]:
        out.append(f"«{n}» (pág. {d['pag']}): no se ha reconocido ningún ataque")
    if re.search(r"[<>{}|\\]|\d{3,}", n) or len(n) < 3:
        out.append(f"«{n}» (pág. {d['pag']}): el nombre parece mal leído")
    return out


def _ca_cronicas(d):
    """En las fichas de Crónicas la CA es ascendente aunque sea menor que 11 («CA 10»): la descendente se calcula (19 − CA)."""
    m = re.search(r"(?:\bCA|Clase de armadura)\s*:?\s*(-?\d+)(\s*[\[(]\s*-?\d+)?", d.get("ficha") or "", re.I)
    if m and not m.group(2):
        d["ca_asc"] = int(m.group(1)); d["ca"] = 19 - d["ca_asc"]


def _dir_cache(salida):
    """Caché del OCR compartida por todos los proyectos (las claves son resúmenes del contenido, así que volver a extraer el mismo PDF
    en otra carpeta no repite el OCR). MARCA2FOUNDRY_CACHE la cambia; si no se puede escribir, la del proyecto."""
    d = os.environ.get("MARCA2FOUNDRY_CACHE") or os.path.join(os.path.expanduser("~"), ".marca2foundry", "cache_ocr")
    try:
        os.makedirs(d, exist_ok=True)
        # lo que ya hubiera en la caché del proyecto (versiones anteriores) se aprovecha
        vieja = os.path.join(salida, ".cache_ocr")
        if os.path.isdir(vieja):
            import shutil
            for f in os.listdir(vieja):
                if not os.path.exists(os.path.join(d, f)):
                    shutil.copy2(os.path.join(vieja, f), os.path.join(d, f))
        return d
    except OSError:
        return os.path.join(salida, ".cache_ocr")


def _limpia_titulo(t):
    t = re.sub(r"\s+", " ", t or "").strip(" :.")
    t = re.sub(r"^[-–—]\s*(.+?)\s*[-–—]$", r"\1", t)
    letras = [c for c in t if c.isalpha()]
    if letras and sum(c.isupper() for c in letras) / len(letras) > 0.6 and len(letras) > 3:
        t = t.lower(); t = t[:1].upper() + t[1:]
    return t


def _nombre_tabla(pars, marca, seccion_de):
    for i, p in enumerate(pars):
        if p.texto == marca:
            # título corto justo antes («Tabla de serpientes», «Ofertas de Viuda…»)
            if i and pars[i - 1].tipo == "titulo":
                return _limpia_titulo(pars[i - 1].texto)
            if i and len(pars[i - 1].texto) < 70 and not pars[i - 1].texto.endswith((".", ":")):
                return _limpia_titulo(pars[i - 1].texto)
            return _limpia_titulo(seccion_de[i]) or "Tabla"
    return "Tabla"


def _notas_actor(d, pars, fuente, ref, juego):
    from .foundry import esc
    out = []
    if d.get("descripcion"):
        out += [f"<p>{esc(t)}</p>" for t in d["descripcion"]]
    if d.get("caracteristicas"):
        c = d["caracteristicas"]
        out.append("<table><tr>" + "".join(f"<th>{k.upper()}</th>" for k in c) + "</tr><tr>" + "".join(f"<td>{v}</td>" for v in c.values()) + "</tr></table>")
    if d.get("conjuros"):
        hechizos = {norm(e["name"]): e for e in (ref or {}).get("indice", []) if e["type"] == "spell" and e["juego"] == juego}
        txt = esc(d["conjuros"])
        def enlazar(m):
            n = m.group(0).strip()
            e = hechizos.get(norm(n))
            return f"@UUID[{e['uuid']}]{{{n}}}" if e else m.group(0)
        txt = re.sub(r"(?<=[:;,(]\s)[^,;:()]+?(?=\s*(?:\(\d+\))?\s*[,;.)]|$)", enlazar, txt)
        out.append(f"<p><strong>Conjuros:</strong> {txt}</p>")
    if d.get("equipo"):
        out.append(f"<p><strong>Equipo:</strong> {esc(d['equipo'])}</p>")
    out.append(f"<p><strong>Ficha del módulo:</strong> {esc(d['ficha'])}</p>")
    nota = f"<p><em>Fuente: {esc(fuente)}, pág. {d.get('pag')}."
    if d.get("px_estimado"):
        nota += " El módulo no indica los PX: se han estimado según los dados de golpe."
    nota += f" Salvaciones como {esc(d['ts_clase'])} de nivel {d['ts_nivel']}.</em></p>"
    out.append(nota)
    return "".join(out)


def _vocabulario():
    from .sistema import RAIZ
    with open(os.path.join(RAIZ, "data", "palabras.txt"), encoding="utf-8") as f:
        return set(f.read().split())


def _basura(p, voc):
    """Lo que el OCR «lee» en dibujos, planos y logotipos: «MARE 2 97 RA», «Ye m yz a]: . y Y»."""
    if not all(l.ocr for l in p.lineas) and len(re.sub(r"\W", "", p.texto)) > 2:
        return False
    if re.search(r"\b(?:CA|DG|PG)\s*:?\s*\d|\d*d\d|^\s*\d{1,2}(?:\s*[-–]\s*\d+)?\s+[A-ZÁÉÍÓÚ][a-záéíóú]{2}|(?i:^\s*(?:autor|texto|maquetaci[oó]n|ilustraci[oó]n|portada|cartograf[ií]a|correcci[oó]n|edici[oó]n)(?:e?s)?(?: \w+){0,2}\s*:)", p.texto):      # fichas, filas de tablas y créditos (nombres propios que no están en el vocabulario)
        return False
    ws = re.findall(r"\S+", p.texto); pal = [w.lower().strip(".,;:()«»“”\"'¿?¡!") for w in ws]; buenas = [w for w in pal if len(w) > 2 and (w in voc or w.rstrip("s") in voc or re.sub("es$", "", w) in voc)]
    letras = sum(len(w) for w in pal if re.fullmatch(r"[a-záéíóúñü-]+", w))
    if len(pal) <= 6:
        return not buenas and not (p.tipo == "titulo" and len(pal) <= 5 and all(re.fullmatch(r"[a-záéíóúñü]{3,}|de|la|el|del|y", w) for w in pal)) or len(buenas) < len(pal) / 3 and p.tipo != "titulo"
    return len(buenas) < 0.3 * len(pal) or letras < 0.6 * len(p.texto.replace(" ", ""))


def _paginas(pars, seccion_de, par_ficha, lista_idx, tablas_html, imgs, titulo, cuantos=None, cuadros=(), nombres=(), primera=1):
    """Agrupa los párrafos en páginas de diario. Si hay muchos títulos del nivel superior y algunos son capítulos numerados,
    solo los capítulos abren página; el resto pasa a subtítulo."""
    grandes = [p for p in pars if p.tipo == "titulo" and p.nivel == 0 and p.pag > 1 and norm(p.texto) != norm(titulo) and not LICENCIA.search(p.texto)]
    if len({p.pag for p in grandes}) >= 3:             # los capítulos van en letra tan grande como el título de la portada
        for p in grandes:
            p.nivel = 1
    tits = [p for p in pars if p.tipo == "titulo" and p.nivel > 0 and not LICENCIA.search(p.texto)]
    niveles = collections.Counter(p.nivel for p in tits)
    top = min(niveles) if niveles else 1
    de_top = [p for p in tits if p.nivel == top]
    capitulos = len(de_top) > 18 and sum(1 for p in de_top if CAPITULO.match(p.texto)) >= 3
    def abre_pagina(p):
        if LICENCIA.search(p.texto):
            return True
        if p.nivel != top:
            return False
        return bool(CAPITULO.match(p.texto)) if capitulos else True
    paginas = [{"nombre": "Créditos y presentación", "bloques": [], "pag": 1}]
    voc = _vocabulario(); portada = {norm(p.texto)[:60] for p in pars if p.pag <= primera + 1 and len(p.texto) > 90}; ultima = max((p.pag for p in pars), default=1)
    imgs_pend = sorted([(im["pag"], k) for k, im in enumerate(imgs)], reverse=True)
    licencia = False
    saltar_hasta = -1
    for i, p in enumerate(pars):
        while imgs_pend and imgs_pend[-1][0] <= p.pag:
            paginas[-1]["bloques"].append({"t": "img", "imagen": imgs_pend.pop()[1]})
        if i < saltar_hasta or i not in par_ficha and _basura(p, voc):
            continue
        # la contraportada repite el resumen de la portada, y de la portada solo interesa el resumen
        if p.pag > 4 and p.pag >= ultima - 1 and (norm(p.texto)[:60] in portada or any(x[20:50] in norm(p.texto) for x in portada) or (licencia and p.pag == ultima and p.pag != paginas[-1]["pag"] and not LICENCIA.search(p.texto) and re.search(r"(?i)m[oó]dulo para|nivel(?:es)? \d|\bISBN\b", p.texto) and len(p.texto) < 120)):
            continue
        if p.pag == primera and p.tipo != "tabla" and len(p.texto) < 60 and not re.search(r"(?i)personajes|nivel|jugadores", p.texto):
            continue
        if p.tipo == "cuadro" and i not in par_ficha:
            c = cuadros[p.cuadro]; paginas[-1]["bloques"].append({"t": "cuadro", "filas": [[_esc(x) for x in f] for f in c["filas"]], "cabecera": c["cabecera"], "pag": p.pag}); continue
        if p.tipo == "titulo":
            if norm(p.texto) == norm(titulo) and p.pag <= primera + 2 or (p.nivel == 0 and not licencia):
                paginas[-1]["bloques"].append({"t": "p", "html": f"<strong>{p.html()}</strong>", "pag": p.pag}) if norm(p.texto) != norm(titulo) and p.pag > 1 else None
                continue
            if LICENCIA.search(p.texto) and not licencia:
                licencia = True
                paginas.append({"nombre": "Licencia (OGL)", "bloques": [], "pag": p.pag})
                continue
            if licencia:
                paginas[-1]["bloques"].append({"t": "h", "nivel": 3, "texto": _limpia_titulo(p.texto), "pag": p.pag})
                continue
            if abre_pagina(p):
                paginas.append({"nombre": _limpia_titulo(p.texto), "bloques": [], "pag": p.pag})
            else:
                rel = max(2, min(4, p.nivel - top + (1 if capitulos and p.nivel == top else 1) + (0 if capitulos else 0)))
                if capitulos and p.nivel == top:
                    rel = 2
                paginas[-1]["bloques"].append({"t": "h", "nivel": rel, "texto": _limpia_titulo(p.texto), "pag": p.pag})
            continue
        if not licencia and LICENCIA.search(p.texto[:200]) and len(p.texto) > 150:
            licencia = True
            paginas.append({"nombre": "Licencia (OGL)", "bloques": [], "pag": p.pag})
        if i in lista_idx:
            k, fin = lista_idx[i]
            paginas[-1]["bloques"].append({"t": "p", "html": p.html(), "pag": p.pag})
            paginas[-1]["bloques"].append({"t": "tabla", "grupo": k, "pag": p.pag})
            saltar_hasta = fin
            continue
        if p.tipo == "tabla":
            k = int(re.search(r"\d+", p.texto).group())
            paginas[-1]["bloques"].append({"t": "tabla", "grupo": k, "pag": p.pag})
            continue
        if i in par_ficha:
            b = paginas[-1]["bloques"]
            if b and b[-1]["t"] == "ficha" and b[-1]["actor"] == par_ficha[i]:
                b[-1]["texto"] += " " + p.texto
            else:
                # el título con el nombre de la criatura sobra: la ficha ya lo lleva
                n = par_ficha[i]
                if b and b[-1]["t"] == "h" and n < len(nombres) and _mismo_nombre(b[-1]["texto"], nombres[n]):
                    b.pop()
                elif b and b[-1]["t"] == "p" and re.fullmatch(r"\(\s*[\dd +\-–]+\)", re.sub("<[^>]+>", "", b[-1]["html"]).strip()):
                    b.pop()
                    if b and b[-1]["t"] == "h" and n < len(nombres) and _mismo_nombre(b[-1]["texto"], nombres[n]):
                        b.pop()
                b.append({"t": "ficha", "actor": par_ficha[i], "texto": p.texto, "pag": p.pag, **({"numero": cuantos[i]} if (cuantos or {}).get(i) else {})})
            continue
        t = {"leer": "leer", "lista": "li"}.get(p.tipo, "p")
        paginas[-1]["bloques"].append({"t": t, "html": p.html(), "pag": p.pag})
    while imgs_pend:
        paginas[-1]["bloques"].append({"t": "img", "imagen": imgs_pend.pop()[1]})
    # la licencia, al final y sin imágenes
    for pg in paginas:
        if pg["nombre"].startswith("Licencia"):
            pg["bloques"] = [b for b in pg["bloques"] if b["t"] != "img"]
    return _salas(_repartir_paginas([pg for pg in paginas if pg["bloques"]]))


def _esc(t):
    import html
    from .estructura import espacios
    return html.escape(espacios(t))


def _mismo_nombre(a, b):
    a, b = (re.sub(r"\W+", " ", norm(re.sub(r"\(.*?\)", "", x))).strip() for x in (a, b))
    return bool(a and b) and (a == b or a.rstrip("s") == b.rstrip("s") or len(a) > 5 and (a in b or b in a) and abs(len(a) - len(b)) < 14)


def _salas(paginas):
    """Un capítulo largo con apartados (las salas de una mazmorra, los lugares de una ciudad) se abre en páginas, una por apartado y colgando de él:
    en la partida se va directo a la sala, y los pines del mapa abren justo lo suyo."""
    out = []
    for pg in paginas:
        tit = [b for b in pg["bloques"] if b["t"] == "h"]; niv = min((b["nivel"] for b in tit), default=0)
        n = sum(1 for b in tit if b["nivel"] == niv); largo = sum(len(b.get("html") or b.get("texto") or "") for b in pg["bloques"])
        pdfs = sorted({b["pag"] for b in pg["bloques"] if b.get("pag")})
        if len(tit) * 2 < len(pdfs) and len(pg["bloques"]) > 60 and len(pdfs) > 5 and not pg["nombre"].startswith("Licencia"):      # un libro sin títulos, o casi: de tres en tres páginas del PDF
            for k in range(0, len(pdfs), 3):
                g = pdfs[k:k + 3]; act = {**pg, "bloques": []} if not k else {"nombre": f"Páginas {g[0]} a {g[-1]}" if len(g) > 1 else f"Página {g[0]}", "bloques": [], "pag": g[0]}
                out.append(act); g_ini, g_fin = (0 if not k else g[0]), (10 ** 6 if k + 3 >= len(pdfs) else pdfs[k + 3])
                ult = 0
                for b in pg["bloques"]:
                    ult = b.get("pag") or ult
                    if g_ini <= ult < g_fin:
                        act["bloques"].append(b)
            continue
        if pg["nombre"].startswith("Licencia") or pg["nombre"].startswith("Créditos") and len(pg["bloques"]) < 60 or n < 3 or largo < 5000 and len(pg["bloques"]) < 24:
            out.append(pg); continue
        act = {**pg, "bloques": []}; out.append(act); primero = True
        for b in pg["bloques"]:
            if b["t"] == "h" and b["nivel"] == niv and not (primero and not act["bloques"]):
                act = {"nombre": b["texto"], "bloques": [], "pag": b.get("pag"), "nivel": 2}; out.append(act); primero = False
            elif b["t"] == "h" and b["nivel"] == niv:           # sin introducción: el primer apartado se queda en la página del capítulo
                act["bloques"].append({**b, "nivel": 2}); primero = False
            else:
                act["bloques"].append({**b, "nivel": max(2, b["nivel"] - niv + 1)} if b["t"] == "h" else b)
    return [pg for pg in out if pg["bloques"] or pg.get("nivel") == 2]


def _repartir_paginas(paginas):
    """Si el único título grande es «Índice» o los créditos, toda la aventura cae en esa página: sus apartados pasan a ser páginas."""
    out = []
    for pg in paginas:
        tit = [b for b in pg["bloques"] if b["t"] == "h"]; cab = re.match(r"(?i)(?:[ií]ndice|contenidos?|cr[eé]ditos)\b", pg["nombre"])
        niv = min((b["nivel"] for b in tit), default=0); n = sum(1 for b in tit if b["nivel"] == niv)
        if n == 2 and cab and len(tit) > 6:              # dos títulos sueltos de portada: manda el nivel siguiente
            sig = min((b["nivel"] for b in tit if b["nivel"] > niv), default=niv); niv, n = sig, sum(1 for b in tit if b["nivel"] <= sig)
        claves = sum(1 for b in tit if b["nivel"] == niv and re.match(r"\d", b["texto"]))
        if not tit or pg["nombre"].startswith("Licencia") or not (cab and n >= 3 and len(pg["bloques"]) > 40 or len(pg["bloques"]) > 300 and 3 <= n <= 25 and claves < n / 3):
            out.append(pg); continue
        act = {**pg, "bloques": []}; out.append(act)
        for b in pg["bloques"]:
            if b["t"] == "h" and b["nivel"] <= niv:
                act = {"nombre": b["texto"], "bloques": [], "pag": b.get("pag")}; out.append(act)
            else:
                act["bloques"].append({**b, "nivel": max(2, b["nivel"] - niv + 1)} if b["t"] == "h" else b)
    return [pg for pg in out if pg["bloques"]]
