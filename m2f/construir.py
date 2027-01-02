"""Proyecto (proyecto.json + assets/) → módulo de Foundry con compendios: diarios, PNJ y criaturas, objetos, tablas, escenas y una Aventura para importarlo todo."""
import html, json, os, re
from . import efectos
from PIL import Image
from .foundry import Modulo, compilar, empaquetar, esc, mkid, nombre_zip, visibilidad
from .fichas import norm, partir_relato

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _variantes(nombre):
    n = re.sub(r"\s*\(.*?\)\s*", " ", nombre).split(",")[0].strip()
    vs = {n}
    pal = n.split()
    if pal:
        w = pal[0]
        if w.lower().endswith("es") and len(w) > 4:
            vs.add(" ".join([w[:-2]] + pal[1:])); vs.add(" ".join([w[:-1]] + pal[1:]))
        elif w.lower().endswith("s") and len(w) > 3:
            vs.add(" ".join([w[:-1]] + pal[1:]))
        else:
            vs.add(" ".join([w + ("es" if re.search(r"[lrndzj]$", w) else "s")] + pal[1:]))
    return {v for v in vs if len(v) >= 4}


class Enlazador:
    """Enlaza la primera mención de cada PNJ, criatura u objeto en cada página del diario."""
    def __init__(self):
        self.entradas = []   # (regex, uuid, etiqueta)

    def anadir(self, nombre, uuid):
        for v in sorted(_variantes(nombre), key=len, reverse=True):
            rx = re.compile(r"(?<![\wÁÉÍÓÚáéíóúñÑ@\[{])(" + re.escape(v) + r")(?![\wÁÉÍÓÚáéíóúñÑ}\]])", re.I)
            self.entradas.append((rx, uuid))

    def alias(self, nombre, uuid):
        """El nombre de pila de un PNJ («Yassir», de «Yassir ibn Madani»), solo con mayúscula."""
        self.entradas.append((re.compile(r"(?<![\w@\[{])(" + re.escape(nombre) + r")(?![\w}\]])"), uuid))

    def aplicar(self, html_txt, hechos):
        # los impares son etiquetas y enlaces: no se tocan, y un enlace nuevo pasa a ser uno de ellos (su dirección lleva el nombre del módulo)
        trozos = re.split(r"(<[^>]+>|@UUID\[[^\]]+\]\{[^}]*\}|@@PAG.*?@@)", html_txt)
        for rx, uuid in self.entradas:
            if uuid in hechos:
                continue
            for k in range(0, len(trozos), 2):
                m = rx.search(trozos[k]) if trozos[k] else None
                if m:
                    t = trozos[k]; trozos[k:k + 1] = [t[:m.start()], f"@UUID[{uuid}]{{{m.group(1)}}}", t[m.end():]]
                    hechos.add(uuid)
                    break
        return "".join(trozos)


DADOS = re.compile(r"(?<![\w/\[+\-])(\d{0,2}d(?:2|3|4|6|8|10|12|20|100))(?:\s?([+\-−])\s?(\d{1,3}))?(?![\w/])", re.I)


def tirables(h):
    """Los dados del texto se tiran con un clic: «1d6 + 1» → [[/r 1d6+1]]."""
    def uno(m):
        t = m.group(1).lower(); f = ("1" + t if t[0] == "d" else t) + (("-" if m.group(2) in "-−" else "+") + m.group(3) if m.group(3) else "")
        return f"[[/r {f}]]{{{f}}}"
    trozos = re.split(r"(<[^>]+>|@UUID\[[^\]]+\]\{[^}]*\}|@@PAG.*?@@|\[\[.*?\]\](?:\{[^}]*\})?)", h)
    return "".join(t if k % 2 else DADOS.sub(uno, t) for k, t in enumerate(trozos))


def _ficha_html(a, texto, numero):
    """Ficha de una criatura en el diario: nombre con enlace, valores en una tabla y ataques que se tiran. Debajo, lo que decía el módulo."""
    n = f" × {esc(str(numero))}" if numero and str(numero) != "1" else ""
    cab = f"<p class=\"marca-nombre\">@UUID[{a['uuid']}]{{{esc(a['name'])}}}{n}</p>"; doc = a.get("doc")
    if not doc:
        return f"<section class=\"marca-ficha\">{cab}<p class=\"marca-original\"><em>{esc(texto)}</em></p></section>"
    s = doc["system"]; ac, hd = s.get("ac") or {}, s.get("hd") or {}; dg = str(hd.get("count") or "½")
    dg += (f"d{hd['faces']}" if hd.get("faces") not in (None, 8) else "") + (f"{hd['bonus']:+d}" if hd.get("bonus") else "")
    ba = s.get("ba")
    val = [("CA", f"{ac.get('value')}" + (f" [{ac['alt']}]" if ac.get("alt") not in (None, "") else "")), ("DG", dg), ("PG", (s.get("hp") or {}).get("max")), ("BA", f"{ba:+d}" if isinstance(ba, int) else ba),
           ("Mov.", s.get("movementText") or s.get("movement")), ("TS", s.get("saveText")), ("Moral", s.get("morale")), ("PX", s.get("xp"))]
    val = [(k, re.sub(r"\s*metros?\b", " m", str(v))[:22]) for k, v in val if v not in (None, "")]
    tabla = "<table><thead><tr>" + "".join(f"<th>{k}</th>" for k, _ in val) + "</tr></thead><tbody><tr>" + "".join(f"<td>{esc(v)}</td>" for _, v in val) + "</tr></tbody></table>"
    at = [f"{esc(i['name'])} {tirables(esc(i['system'].get('damage') or ''))}".strip() + (f" + {esc(efectos.texto(i['system']['extras']))}" if i["system"].get("extras") else "") for i in doc.get("items") or [] if i.get("type") == "weapon" and (i.get("flags") or {}) == {}]
    ataques = f"<p><strong>Ataques:</strong> {', '.join(at)}.</p>" if at else ""
    otros = "".join(f"<p><strong>{k}:</strong> {tirables(esc(str(v)))}.</p>" for k, v in (("Tesoro", s.get("treasure")), ("Alineamiento", s.get("alignment"))) if v and not re.fullmatch(r"(?i)\s*(?:ningun[oa]|nada|[—-]+)\s*", str(v)))
    return f"<section class=\"marca-ficha\">{cab}{tabla}{ataques}{otros}" + (f"<p class=\"marca-original\"><em>{esc(texto)}</em></p>" if texto else "") + "</section>"


def _miniaturas(assets, imgs):
    d = os.path.join(assets, "thumbs")
    os.makedirs(d, exist_ok=True)
    for im in imgs:
        src = os.path.join(assets, im["archivo"])
        if not os.path.exists(src):
            continue
        mini = os.path.join(d, im["archivo"])
        if os.path.exists(mini) and os.path.getmtime(mini) >= os.path.getmtime(src):
            continue
        with Image.open(src) as i:
            i.thumbnail((400, 400))
            os.makedirs(os.path.dirname(os.path.join(d, im["archivo"])), exist_ok=True)   # imágenes añadidas desde galeria/
            i.save(os.path.join(d, im["archivo"]), "WEBP", quality=75)


def _tabla_html(t):
    cab = "".join(f"<th>{esc(c)}</th>" for c in t["columnas"])
    filas = "".join("<tr><td>" + (f"{f['rango'][0]}" if f["rango"][0] == f["rango"][1] else f"{f['rango'][0]}–{f['rango'][1]}") + "</td>" +
                    "".join(f"<td>{tirables(esc(c))}</td>" for c in f["celdas"]) + "</tr>" for f in t["filas"])
    return f"<table class=\"marca-tabla marca-dado\"><thead><tr><th>{esc(t['dado'])}</th>{cab}</tr></thead><tbody>{filas}</tbody></table>"


def construir(carpeta_proyecto, salida=None, compilar_packs=True, zip_final=True, autor="", progreso=print, instalar=None, para=None,
              crear=None, biblioteca=None):
    """`para`: «aventuras» o «cronicas» (por defecto, el que se eligió en el editor o al extraer)."""
    from .validar import validar, ProyectoInvalido
    ruta_pr = os.path.join(carpeta_proyecto, "proyecto.json")
    if not os.path.exists(ruta_pr):
        raise ProyectoInvalido(f"No hay proyecto.json en {carpeta_proyecto}. Ejecuta antes «extraer».")
    try:
        with open(ruta_pr, encoding="utf-8") as f:
            pr = json.load(f)
    except json.JSONDecodeError as e:
        raise ProyectoInvalido(f"proyecto.json no es un JSON válido (línea {e.lineno}, columna {e.colno}: {e.msg}). "
                               f"Si lo editaste a mano, revisa comas y comillas; hay una copia en proyecto.json.bak si volviste a extraer.")
    from . import cronicas
    if cronicas.objetivo(pr, para) == "ambos":
        # un módulo para cada reglamento y un .zip que los reúne
        hechos = []
        for j in ("aventuras", "cronicas"):
            progreso(f"— Módulo para {cronicas.nombre_juego(j)} —")
            hechos.append(construir(carpeta_proyecto, salida, compilar_packs, zip_final, autor, progreso, instalar, para=j, crear=crear, biblioteca=biblioteca))
        zips = [z for _, z in hechos if z]
        for d, _ in hechos:      # y los mundos, si se han creado
            zm = nombre_zip(os.path.join(os.path.dirname(os.path.abspath(d)), "mundo", os.path.basename(os.path.abspath(d))))
            if os.path.exists(zm) and zm not in zips and (crear or pr.get("crear")) in ("mundo", "ambos"):
                zips.append(zm)
        conjunto = None
        if len(zips) >= 2:
            import zipfile
            conjunto = os.path.join(os.path.dirname(zips[0]), re.sub(r"-(?:cronicas|aventuras)?-?(?:modulo|mundo)\.zip$", "", os.path.basename(zips[0])) + "-ambos.zip")
            with zipfile.ZipFile(conjunto + ".tmp", "w", zipfile.ZIP_STORED) as z:
                for x in zips:
                    z.write(x, ("mundo-" if os.sep + "mundo" + os.sep in x else "") + os.path.basename(x))
            os.replace(conjunto + ".tmp", conjunto)
        _apuntar(carpeta_proyecto, [d for d, _ in hechos], conjunto)
        return [d for d, _ in hechos], conjunto
    from .sanear import proyecto as sanear
    validacion = validar(sanear(pr), carpeta_proyecto)
    for aviso in validacion:
        progreso(f"  ⚠ {aviso}")
    from .sistema import cargar_referencia
    ref = cargar_referencia()
    pr["_carpeta"] = os.path.basename(os.path.abspath(carpeta_proyecto))
    juego = cronicas.objetivo(pr, para)
    if juego != (pr.get("juego") or "aventuras") or juego == "cronicas":
        progreso(f"  construyendo para {cronicas.nombre_juego(juego)}")
    pr = cronicas.preparar(pr, ref, juego)
    from .biblioteca import ajustes
    pr["visibilidad"] = {**(ajustes().get("visibilidad") or {}), **(pr.get("visibilidad") or {})}
    M = Modulo(pr, ref)
    assets_src = os.path.join(carpeta_proyecto, "assets")
    ruta_assets = f"modules/{M.id}/assets"
    imgs = [im for im in pr.get("imagenes", []) if im.get("incluir", True)]
    if os.path.isdir(assets_src):
        _miniaturas(assets_src, imgs)
    enl = Enlazador()

    # Retratos elegidos o cambiados en el editor: se recorta su token
    from .enriquecer import recortar_token
    for a in pr.get("actores", []):
        if a.get("token_hecho") and a.get("token") and os.path.exists(os.path.join(assets_src, a["token"])):      # hecho en el editor: tal cual
            continue
        a.pop("token_hecho", None)
        if a.get("retrato") and (a.get("retrato_cambiado") or not a.get("token") or not os.path.exists(os.path.join(assets_src, a["token"]))):
            try:
                a["token"] = recortar_token(os.path.join(assets_src, a["retrato"]), assets_src, a["datos"]["nombre"], a.get("recorte"))
            except Exception as e:  # noqa: BLE001
                progreso(f"  ⚠ no se ha podido recortar el token de {a['datos']['nombre']}: {e}"); a["token"] = None
        elif not a.get("retrato"):
            a["token"] = None
    # Actores
    actores = {}
    for k, a in enumerate(pr.get("actores", [])):
        if not a.get("incluir", True):
            continue
        try:
            del_sistema = a.get("usar_sistema") and a.get("en_sistema")
            if del_sistema and not a.get("token_hecho"):
                # se usa la ficha del compendio del sistema: los enlaces apuntan a ella y no se crea copia
                actores[k] = {"name": a["datos"]["nombre"], "uuid": a["en_sistema"]["uuid"], "_id": None, "doc": None, "a": a}
                enl.anadir(a["datos"]["nombre"], a["en_sistema"]["uuid"])
                continue
            doc = M.actor(a, ref.get("clases", {}), f"modules/{M.id}/assets")
            if del_sistema:                                # con su propio token: una copia de la ficha del compendio
                M.como_en_sistema(doc, a["en_sistema"]["uuid"])
        except Exception as e:  # noqa: BLE001
            progreso(f"  ⚠ actor «{a.get('datos', {}).get('nombre')}» omitido: {e}"); continue
        actores[k] = {"name": doc["name"], "uuid": M.uuid("actores", "Actor", doc["_id"]), "_id": doc["_id"], "doc": doc, "a": a}
        enl.anadir(doc["name"], actores[k]["uuid"])
    pilas = {}
    for x in actores.values():
        ws = x["name"].split()
        if x["a"].get("carpeta") == "PNJ" and len(ws) > 1 and len(ws[0]) > 3 and ws[0][0].isupper() and ws[1].split("-")[0].lower() not in ("de", "del", "la") and (x["a"].get("sin_ficha") or re.match(r"(?:bin|ibn|bent|al-?\w*|von|[A-ZÁÉÍÓÚÑ])", ws[1])):
            pilas.setdefault(ws[0], set()).add(x["uuid"])
    for n, us in pilas.items():
        if len(us) == 1 and not any(n in x["name"].split() and x["uuid"] not in us for x in actores.values()):
            enl.alias(n, next(iter(us)))
    # Objetos
    for o in pr.get("objetos", []):
        if not o.get("incluir", True):
            continue
        try:
            doc = M.objeto(o)
        except Exception as e:  # noqa: BLE001
            progreso(f"  ⚠ objeto «{o.get('doc', {}).get('name')}» omitido: {e}"); continue
        enl.anadir(doc["name"], M.uuid("objetos", "Item", doc["_id"]))
    # Escenas (mapas)
    escenas = {}
    from .imagenes import datos_cuadricula, reescalar
    for k, im in enumerate(pr.get("imagenes", [])):
        if im.get("incluir", True) and im.get("tipo") == "mapa":
            if "cuadricula" not in im and os.path.exists(os.path.join(assets_src, im["archivo"])):
                with Image.open(os.path.join(assets_src, im["archivo"])) as i:
                    im["cuadricula"] = datos_cuadricula(i, im.get("cobertura"))
            reescalar(assets_src, im)
            cu = im.get("cuadricula") or {}
            if cu.get("detectada") and cu.get("casilla_px") and "offset_x" not in cu and not cu.get("manual"):      # proyectos anteriores: faltaba dónde caen las líneas
                try:
                    from .laminas import cuadricula as encajar
                    n = encajar(assets_src, im["archivo"], cu["casilla_px"])
                    cu.update({x: n[x] for x in ("casilla_px", "offset_x", "offset_y")}); cu["escala"] = round(100 / n["casilla_px"], 5)
                except Exception:  # noqa: BLE001
                    pass
            escenas[k] = M.escena(im, ruta_assets)
    # Tablas: los resultados que nombran una criatura del módulo o del bestiario del sistema se enlazan
    bestiario = {}
    for e in ref.get("indice", []):
        if e["type"] == "npc" and e["juego"] == M.juego:
            for v in _variantes(e["name"]):
                bestiario.setdefault(norm(v), e["uuid"])
    propios = {}
    for ac in actores.values():
        for v in _variantes(ac["name"]):
            propios[norm(v)] = ac["uuid"]

    def enlazar(texto):
        t = re.sub(r"\*", "", texto)
        t = re.sub(r"^(?:banda|grupo|manada|bandada|jaur[ií]a|patrulla|enjambre)\s+de\s+", "", t.strip(), flags=re.I)
        t = re.sub(r"^\d*d\d+(?:\s*[+x×]\s*\d+)?\s+|^\d+\s+", "", t)
        t = re.sub(r"^(?:banda|grupo|manada)\s+de\s+\d*d?\d*\s*", "", t, flags=re.I)
        t = re.split(r"[.,:;]", t)[0]                       # «Sagas cetrinas. En guarida: …» → «Sagas cetrinas»
        t = re.sub(r"\s*\(.*?\)|\s+con\s.*$", "", t).strip(" .")
        k = norm(t)
        if k in propios:
            return propios[k], t
        if k in bestiario:
            return bestiario[k], t
        return None, None
    tablas_por_grupo, tablas_idx = {}, {}
    obj_por_clave = {}
    for o in pr.get("objetos", []):
        if o.get("incluir", True) and o.get("_id"):
            obj_por_clave[o.get("clave") or norm(o["doc"]["name"])] = M.uuid("objetos", "Item", o["_id"])
    for i_t, t in enumerate(pr.get("tablas", [])):
        if not t.get("incluir", True):
            continue
        for f in t.get("filas", []):
            # vínculo elegido en el editor: «a:3» (ficha 3), «o:clave» (objeto), «-» (ninguno)
            v = f.get("vinculo") or ""
            f.pop("enlace", None)
            if v.startswith("a:") and v[2:].isdigit() and int(v[2:]) in actores:
                f["enlace"] = actores[int(v[2:])]["uuid"]
            elif v.startswith("o:") and v[2:] in obj_por_clave:
                f["enlace"] = obj_por_clave[v[2:]]
            elif v == "-":
                f["enlace"] = None
        doc = tablas_idx[i_t] = M.tabla(t, enlazar)
        tablas_por_grupo.setdefault(t.get("grupo"), []).append(doc)

    # Diario principal (se apunta en qué página empieza cada zona numerada y qué criaturas hay en ella)
    paginas = []
    portada = None
    claves = set(pr.get("claves_zona") or [])
    zonas_pag = {}        # clave → [(índice de página, pág. del PDF, título)]
    M.numeros = {}        # (clave, actor) → cuántos hay en esa zona, si el texto lo dice allí
    encuentros = {}       # clave → [índices de actor]
    zona_actual = None
    # «Rastilones (4)» es el número de criaturas de una ficha, no la zona 4
    nombres_fichas = {norm(re.sub(r"\s*\(.*$", "", a["datos"]["nombre"])) for a in pr.get("actores", [])}
    # enlaces puestos a mano en el editor: <a data-ref="tipo:id">texto</a>
    def refs(h):
        def uno(m):
            tipo, _, ident = html.unescape(m.group(1)).partition(":")
            texto = re.sub(r"<[^>]+>", "", m.group(2)).replace("}", ")") or "enlace"
            u = None
            if tipo == "p":
                return f"@@PAG[{ident}]{{{texto}}}@@"      # se resuelve cuando se conocen todas las páginas
            if tipo == "o":
                o = next((o for o in pr.get("objetos", []) if str(o.get("clave")) == ident and o.get("incluir", True) and o.get("_id")), None)
                u = o and M.uuid("objetos", "Item", o["_id"])
            elif ident.isdigit():
                k = int(ident)
                u = actores[k]["uuid"] if tipo == "a" and k in actores else M.uuid("tablas", "RollTable", tablas_idx[k]["_id"]) if tipo == "t" and k in tablas_idx \
                    else M.uuid("escenas", "Scene", escenas[k]["_id"]) if tipo == "m" and k in escenas else None
            return f"@UUID[{u}]{{{texto}}}" if u else m.group(2)
        return re.sub(r'<a data-ref="([^"]*)">(.*?)</a>', uno, h or "", flags=re.S)
    uid_pagina = {}       # identificador de página del editor → índice de página del diario de Foundry
    idx_diario = {}       # índice en pr["diario"] → índice de página del diario de Foundry
    for i_pg, pg in enumerate(pr.get("diario", [])):
        hechos = set()
        partes = []
        for b in pg["bloques"]:
            t = b["t"]
            if t in ("p", "leer", "li", "nota"):
                b = {**b, "html": refs(b.get("html"))}
            if t in ("h", "p"):
                plano = re.sub(r"<[^>]+>", "", b.get("texto") or b.get("html") or "").strip()
                m1 = re.match(r"^(\d{1,2}[a-z]?)\s*[.\-–)]+\s*[-–.]?\s*(\S.{0,60})", plano)
                m2 = None if m1 else re.search(r"^(.{2,60}?)\s*\((\d{1,2}[a-z]?)\)\s*$", plano)
                if m2 and norm(m2.group(1)) in nombres_fichas:
                    m2 = None
                clave, tit = (m1.group(1), m1.group(2)) if m1 else (m2.group(2), m2.group(1)) if m2 else (None, None)
                if clave and (t == "h" or len(plano) > 20):
                    if clave in claves:
                        zona_actual = clave
                        zonas_pag.setdefault(clave, []).append((len(paginas) + 1, pg.get("pag"), re.split(r"[.:;]", tit)[0][:50]))
                elif t == "h" and b.get("nivel", 9) <= 2:
                    zona_actual = None
            if t in ("p", "leer", "li", "nota") and not re.sub(r"<[^>]+>|&nbsp;|\s", "", b.get("html") or ""):
                continue      # párrafo vacío (borrado en el editor)
            if t == "p":
                partes.append(f"<p>{tirables(enl.aplicar(b['html'], hechos))}</p>")
            elif t == "leer":
                if partes and partes[-1].endswith("</blockquote>"):
                    partes[-1] = partes[-1][:-len("</blockquote>")] + f"<p>{b['html']}</p></blockquote>"
                else:
                    partes.append(f"<blockquote class=\"marca-leer\"><p>{b['html']}</p></blockquote>")
            elif t == "li":
                h = re.sub(r"^\s*(?:[•●▪■◦\-–—]\s*)", "", b["html"])
                if partes and partes[-1].endswith("</ul>"):
                    partes[-1] = partes[-1][:-5] + f"<li>{tirables(enl.aplicar(h, hechos))}</li></ul>"
                else:
                    partes.append(f"<ul><li>{tirables(enl.aplicar(h, hechos))}</li></ul>")
            elif t == "nota":        # solo la ve el director de juego: sección secreta de Foundry
                partes.append(f"<section class=\"secret\" id=\"secret-{mkid(M.id, 'nota', i_pg, len(partes))}\"><p>{enl.aplicar(b['html'], hechos)}</p></section>")
            elif t == "hr":
                partes.append("<hr>")
            elif t == "cuadro":
                filas = [[tirables(enl.aplicar(refs(c), hechos)) for c in f] for f in b.get("filas") or []]
                if filas:
                    cab = "<thead><tr>" + "".join(f"<th>{c}</th>" for c in filas[0]) + "</tr></thead>" if b.get("cabecera", True) else ""
                    partes.append(f"<table class=\"marca-tabla\">{cab}<tbody>" + "".join("<tr>" + "".join(f"<td>{c}</td>" for c in f) + "</tr>" for f in filas[1 if cab else 0:]) + "</tbody></table>")
            elif t == "h":
                partes.append(f"<h{b['nivel']}>{esc(b['texto'])}</h{b['nivel']}>")
            elif t == "ficha":
                a = actores.get(b["actor"])
                if a:
                    hechos.add(a["uuid"])
                    if zona_actual:
                        encuentros.setdefault(zona_actual, []).append(b["actor"])
                        if b.get("numero"):
                            M.numeros[(zona_actual, b["actor"])] = b["numero"]
                    texto, relato = partir_relato(b["texto"])
                    ori = a.get("a") or {}
                    if pr.get("juego_origen", "aventuras") != M.juego:
                        sy = a["doc"]["system"] if a.get("doc") else None
                        if M.juego == "cronicas":
                            if ori.get("_conversion") == "bestiario" and sy:
                                texto = cronicas.texto_ficha(texto, {"ts_cat": sy.get("saveCat") or "F", "dg": (sy.get("hd") or {}).get("count") or 1},
                                                             sy["ac"]["value"], "valores del bestiario de Crónicas en la ficha")
                            elif ori.get("datos"):
                                texto = cronicas.texto_ficha(texto, cronicas.efectivos(ori, "cronicas"))
                        elif ori.get("datos"):
                            texto = cronicas.texto_ficha_aventuras(texto, cronicas.efectivos(ori, "aventuras"))
                            if ori.get("_conversion") == "bestiario":
                                texto += " [valores del bestiario de Aventuras en la ficha]"
                    partes.append(_ficha_html(a, texto, b.get("numero")) + (f"<p>{esc(relato)}</p>" if relato else ""))
                else:
                    partes.append(f"<p><em>{esc(b['texto'])}</em></p>")
            elif t == "tabla":
                th = pr.get("tablas_html", {}).get(str(b["grupo"]))
                if th:
                    partes.append(_tabla_html(th))
                docs = tablas_por_grupo.get(b["grupo"], [])
                if docs:
                    partes.append("<p class=\"marca-tirar\">Tirar en: " + ", ".join(f"@UUID[{M.uuid('tablas', 'RollTable', d['_id'])}]{{{esc(d['name'])}}}" for d in docs) + "</p>")
            elif t == "img":
                im = pr["imagenes"][b["imagen"]]
                if not im.get("incluir", True):
                    continue
                src = f"{ruta_assets}/{im['archivo']}"
                portada = portada or src
                if b["imagen"] in escenas:
                    partes.append(f"<p><strong>Mapa:</strong> @UUID[{M.uuid('escenas', 'Scene', escenas[b['imagen']]['_id'])}]{{{esc(im['nombre'])}}}</p>")
                pie = f"<figcaption>{esc(b['pie'])}</figcaption>" if b.get("pie") else ""
                ancho = max(10, min(100, int(b.get("ancho") or 100))); lado = b.get("lado")
                if ancho == 100 and not pie:
                    partes.append(f"<figure class=\"marca-lamina\"><img src=\"{src}\" alt=\"{esc(im['nombre'])}\"></figure>")
                else:
                    pos = {"izquierda": "float:left;margin:0 1em .5em 0", "derecha": "float:right;margin:0 0 .5em 1em"}.get(lado, "margin:.5em auto")
                    partes.append(f"<figure style=\"width:{ancho}%;{pos}\"><img src=\"{src}\" alt=\"{esc(im['nombre'])}\" style=\"width:100%\">{pie}</figure>")
        if pg["nombre"].startswith("Licencia"):
            for c in list(zonas_pag):
                zonas_pag[c] = [z for z in zonas_pag[c] if z[0] != len(paginas) + 1]
            zona_actual = None
        if partes:
            idx_diario[i_pg] = len(paginas) + 1
            if pg.get("uid"):
                uid_pagina[str(pg["uid"])] = len(paginas) + 1
            paginas.append({"nombre": pg["nombre"], "html": "".join(partes), "nivel": pg.get("nivel"), "sin_titulo": pg.get("sin_titulo"), "ver": pg.get("ver")})
        else:
            for c in list(zonas_pag):
                zonas_pag[c] = [z for z in zonas_pag[c] if z[0] != len(paginas) + 1]
    # Tesoros
    tesoros = [t for t in pr.get("tesoros", []) if t.get("incluir", True)]
    from .enriquecer import valor_tesoro
    for t in tesoros:          # el valor se recalcula con lo cambiado en el editor
        t.setdefault("objetos", []); t.setdefault("monedas", {})
        t["valor_mo"] = valor_tesoro(t["monedas"], t["objetos"])
    if tesoros:
        obj_uuid = {}
        for o in pr.get("objetos", []):
            if o.get("incluir", True) and o.get("_id"):
                obj_uuid[o.get("clave") or norm(o["doc"]["name"])] = (M.uuid("objetos", "Item", o["_id"]), o["doc"]["name"])
        paginas.append({"nombre": "Tesoros", "html": _pagina_tesoros(tesoros, M, obj_uuid), "ver": "oculto" if visibilidad(pr, "diario") != "oculto" else None})      # aunque el diario se vea, los tesoros no
        # gemas, joyas y objetos de arte como objetos (con su valor), en la carpeta «Tesoros» del compendio de objetos
        for t in tesoros:
            for o in t["objetos"]:
                if o.get("unidad") != "mo" or not o.get("valor_unidad"):
                    continue
                nombre = f"{o['que'][:1].upper()}{o['que'][1:]} ({o['valor_unidad']:g} mo)"
                try:
                    M.objeto({"doc": {"name": nombre, "type": "equipment", "img": ICONO_TESORO.get(o.get("tipo"), ICONO_TESORO["gema"]),
                                      "system": {"description": f"<p>{esc(t['frase'])}</p><p><em>{esc(t['seccion'])}, pág. {t.get('pag')}.</em></p>",
                                                 "quantity": o["cantidad"], "cost": o["valor_unidad"], "weight": 0}},
                              "pag": t.get("pag"), "carpeta": "Tesoros"})
                except Exception as e:  # noqa: BLE001
                    progreso(f"  ⚠ tesoro «{nombre}» omitido: {e}")
    # Página de índice al principio
    def lista(titulo, docs, pack, tipo):
        if not docs:
            return ""
        return f"<h2>{titulo}</h2><ul>" + "".join(f"<li>@UUID[{M.uuid(pack, tipo, d['_id'])}]{{{esc(d['name'])}}}</li>" for d in sorted(docs, key=lambda d: d["name"])) + "</ul>"
    del_sistema = sorted({(x["name"], x["uuid"]) for x in actores.values() if not x["doc"]})
    pnj = [d for d in M.docs["actores"] if d["prototypeToken"]["actorLink"]]
    cri = [d for d in M.docs["actores"] if not d["prototypeToken"]["actorLink"]]
    indice = (f"<p><strong>{esc(pr['titulo'])}</strong>{(' (' + esc(pr['codigo']) + ')') if pr.get('codigo') else ''}. "
              f"Compendio generado a partir del PDF para {'Crónicas de la Marca' if M.juego == 'cronicas' else 'Aventuras en la Marca del Este'}. "
              "Revisa las fichas: los datos se han leído automáticamente del texto del módulo.</p>"
              + lista("PNJ", pnj, "actores", "Actor") + lista("Criaturas", cri, "actores", "Actor")
              + ("<h2>Criaturas de los compendios del sistema</h2><ul>" + "".join(f"<li>@UUID[{u}]{{{esc(n)}}}</li>" for n, u in del_sistema) + "</ul>" if del_sistema else "") + lista("Objetos", M.docs["objetos"], "objetos", "Item")
              + lista("Tablas aleatorias", M.docs["tablas"], "tablas", "RollTable") + lista("Mapas", M.docs["escenas"], "escenas", "Scene"))
    indice = f"<div class=\"marca-indice\">{indice}</div>"
    paginas.insert(0, {"nombre": "Contenido", "html": indice})
    principal = M.diario(pr["titulo"], paginas, orden=0, ver=visibilidad(pr, "diario"))
    idx_diario.update(uid_pagina)      # los pines y las escenas nombran las páginas por su identificador (o por su índice, en proyectos antiguos)
    def a_pagina(m):
        k = uid_pagina.get(m.group(1))
        return f"@UUID[{M.uuid('diarios', 'JournalEntry', principal['_id'])}.JournalEntryPage.{principal['pages'][k]['_id']}]{{{m.group(2)}}}" if k is not None else m.group(2)
    for x in principal["pages"]:
        if x["type"] == "text":
            x["text"]["content"] = re.sub(r"@@PAG\[([^\]]*)\]\{([^}]*)\}@@", a_pagina, x["text"]["content"])
    # Pines de zona y encuentros preparados en las escenas
    colocados, sin_pin = _pines_y_encuentros(M, pr, escenas, principal, zonas_pag, encuentros, actores, idx_diario)
    for k, sc in escenas.items():      # página del diario de la escena (botón de diario en la barra de escenas)
        j = idx_diario.get((pr["imagenes"][k].get("escena") or {}).get("diario"))
        if j is not None and j < len(principal["pages"]):
            sc["journal"] = principal["_id"]; sc["journalEntryPage"] = principal["pages"][j]["_id"]
    # Para el narrador: lo que hay que revisar a mano
    pag_narr = _paginas_narrador(M, pr, actores, escenas, zonas_pag, encuentros, colocados, sin_pin, validacion)
    if pr.get("juego_origen", "aventuras") != M.juego:
        pag_narr.insert(0, {"nombre": "Conversión a Crónicas" if M.juego == "cronicas" else "Conversión a Aventuras",
                            "html": cronicas.pagina_notas([v["a"] for v in actores.values()], pr["juego_origen"], M.juego)})
    M.diario("Para el narrador", pag_narr, orden=500)
    # Diario de ilustraciones y mapas (para enseñar a los jugadores)
    pi = [{"nombre": im["nombre"] if im["nombre"] else f"Imagen {k + 1}", "tipo": "image", "src": f"{ruta_assets}/{im['archivo']}", "leyenda": f"Pág. {im['pag']}" if im.get("pag") else "", "ver": visibilidad(pr, "escenas", im) if im.get("tipo") == "mapa" else im.get("ver")}
          for k, im in enumerate(pr.get("imagenes", [])) if im.get("incluir", True)]
    if pi:
        M.diario(f"{pr['titulo']}: ilustraciones y mapas", pi, orden=1000, ver=visibilidad(pr, "laminas"))
    from . import mundo
    rel = mundo.portada(carpeta_proyecto, pr, assets_src, progreso) if os.path.isdir(assets_src) else None
    if rel:
        portada = f"{ruta_assets}/{rel}"
        if pr.get("escena_portada", True):
            with Image.open(os.path.join(assets_src, rel)) as i:
                M.escena_portada(portada, i.width, i.height, mundo.color_borde(i))
    pr["_portada_url"] = portada
    pr["_descripcion_html"] = mundo.html_descripcion(mundo.descripcion(pr), pr)
    M.aventura(portada or "icons/svg/book.svg", pr["_descripcion_html"] or "<p></p>")

    destino = salida or os.path.join(carpeta_proyecto, M.id)
    M.escribir(destino, assets_src if os.path.isdir(assets_src) else None, autor)
    progreso(f"Módulo «{M.id}»: {len(M.docs['diarios'])} diarios ({len(paginas)} páginas), {len(M.docs['actores'])} actores, "
             f"{len(M.docs['objetos'])} objetos, {len(M.docs['tablas'])} tablas, {len(M.docs['escenas'])} escenas.")
    zip_ruta = None
    crear = crear or pr.get("crear") or "modulo"         # «modulo», «mundo» o «ambos»
    if compilar_packs:
        compilar(destino, RAIZ)
        if zip_final:
            zip_ruta = empaquetar(destino, nombre_zip(destino))
        if instalar and crear != "mundo":
            progreso(f"Instalado en {instalar_modulo(destino, instalar)}")
        manifest = json.load(open(os.path.join(destino, "module.json"), encoding="utf-8"))
        if crear in ("mundo", "ambos"):
            dm, zm = mundo.crear(destino, manifest, pr, ref, progreso=progreso, zip_final=zip_final, raiz=RAIZ)
            if instalar:
                progreso(f"Mundo instalado en {mundo.instalar(dm, instalar)}")
            if crear == "mundo":
                zip_ruta = zm or zip_ruta
            if crear == "ambos" and zip_ruta and zm:
                import zipfile
                junto = re.sub(r"-modulo\.zip$", "", zip_ruta) + "-modulo-y-mundo.zip"
                with zipfile.ZipFile(junto + ".tmp", "w", zipfile.ZIP_STORED) as z:
                    z.write(zip_ruta, os.path.basename(zip_ruta)); z.write(zm, os.path.basename(zm))
                os.replace(junto + ".tmp", junto)
                zip_ruta = junto
        aviso = mundo.aviso_sistema(instalar) if instalar else ""
        if aviso:
            progreso("  ⚠ " + aviso)
        from . import biblioteca as bib
        if biblioteca if biblioteca is not None else bib.automatica():
            try:
                bib.anadir(destino, manifest, pr, progreso=progreso)
            except Exception as e:  # noqa: BLE001  (la biblioteca nunca impide tener el módulo)
                progreso(f"  ⚠ no se ha podido añadir a la biblioteca: {e}")
        if not para or para != "ambos":
            _apuntar(carpeta_proyecto, [destino], zip_ruta, crear)
    return destino, zip_ruta


def _apuntar(carpeta, modulos, zip_ruta, crear=None):
    """Qué produjo la última construcción (para la interfaz: qué descargar e instalar)."""
    mundos = [m for m in (os.path.join(os.path.dirname(os.path.abspath(d)), "mundo", os.path.basename(os.path.abspath(d))) for d in modulos)
              if os.path.exists(os.path.join(m, "world.json"))] if (crear or "ambos") != "modulo" else []
    try:
        with open(os.path.join(carpeta, "ultima_construccion.json"), "w", encoding="utf-8") as f:
            json.dump({"modulos": [os.path.abspath(d) for d in modulos], "mundos": mundos, "zip": zip_ruta,
                       "solo_mundo": crear == "mundo" and bool(mundos), "fecha": __import__("time").strftime("%Y-%m-%d %H:%M")}, f, ensure_ascii=False, indent=1)
    except OSError:
        pass


def carpeta_foundry():
    """Carpeta de datos de Foundry por defecto en cada sistema operativo."""
    import platform
    casa = os.path.expanduser("~")
    s = platform.system()
    cands = {"Windows": [os.path.join(os.environ.get("LOCALAPPDATA", ""), "FoundryVTT", "Data")],
             "Darwin": [os.path.join(casa, "Library", "Application Support", "FoundryVTT", "Data")]}.get(s, [os.path.join(casa, ".local", "share", "FoundryVTT", "Data"), os.path.join(casa, "foundrydata", "Data")])
    return next((c for c in cands if os.path.isdir(c)), None)


def instalar_modulo(destino, data):
    """Copia el módulo (sin las fuentes) a Data/modules/<id>. `data`: carpeta Data de Foundry, su carpeta modules o «auto»."""
    if data == "auto":
        data = carpeta_foundry()
        if not data:
            raise RuntimeError("No encuentro la carpeta de datos de Foundry; indícala con --instalar RUTA (la carpeta Data).")
    mods = data if os.path.basename(os.path.normpath(data)) == "modules" else os.path.join(data, "modules")
    if not os.path.isdir(mods):
        raise RuntimeError(f"{mods} no existe. Indica la carpeta Data de Foundry (la que contiene «modules»).")
    final = os.path.join(mods, os.path.basename(os.path.normpath(destino)))
    from .almacen import reemplazar_carpeta
    return reemplazar_carpeta(destino, final)


def _num_criaturas(n):
    """«3», «1d6», «2d4», «3-5» → cuántos tokens colocar (media, de 1 a 8)."""
    n = str(n or "").strip()
    m = re.fullmatch(r"(\d*)d(\d+)(?:\s*\+\s*(\d+))?", n)
    if m:
        v = int(m.group(1) or 1) * (int(m.group(2)) + 1) / 2 + int(m.group(3) or 0)
    else:
        m = re.fullmatch(r"(\d+)\s*[-–]\s*(\d+)", n)
        v = (int(m.group(1)) + int(m.group(2))) / 2 if m else (int(n) if n.isdigit() else 1)
    return max(1, min(8, round(v)))


ICONOS_PIN = {"libro": "icons/svg/book.svg", "puerta": "icons/svg/door-closed.svg", "cofre": "icons/svg/chest.svg", "calavera": "icons/svg/skull.svg",
              "combate": "icons/svg/combat.svg", "trampa": "icons/svg/trap.svg", "escaleras": "icons/svg/ladder.svg", "estrella": "icons/svg/sun.svg",
              "casa": "icons/svg/house.svg", "ojo": "icons/svg/eye.svg", "fuego": "icons/svg/fire.svg", "agua": "icons/svg/waterfall.svg",
              "ciudad": "icons/svg/city.svg", "cueva": "icons/svg/cave.svg", "tienda": "icons/svg/coins.svg", "templo": "icons/svg/temple.svg"}


def _token(sc, doc, tid, x, y, oculto=True):
    from .foundry import NIVEL0, STATS
    pt = doc["prototypeToken"]
    sc["tokens"].append({"_id": tid, "name": doc["name"], "actorId": doc["_id"], "actorLink": pt["actorLink"], "level": NIVEL0, "x": x, "y": y, "width": pt.get("width") or 1, "height": pt.get("height") or 1,
                         "texture": {"src": pt["texture"]["src"]}, "hidden": oculto, "disposition": pt["disposition"], "displayName": 20, "displayBars": 20,
                         "bar1": {"attribute": "hp"}, "flags": {}, "_stats": STATS, "_key": f"!scenes.tokens!{sc['_id']}.{tid}"})


def _fichas_a_mano(sc, im, actores, padx, pady, ocupadas, oculto=True):
    """Criaturas colocadas en el editor de mapas, centradas donde se pusieron. → índices de actor"""
    from .foundry import mkid
    g, puestos = sc["grid"]["size"], set()
    for k, f in enumerate(im.get("fichas") or []):
        ac = actores.get(f.get("actor"))
        if not ac:
            continue
        puestos.add(f["actor"])
        if not ac.get("doc"):
            continue          # se usa la ficha del compendio del sistema: no hay actor propio al que enlazar el token
        x, y = padx + f["x"] * sc["width"] - g / 2, pady + f["y"] * sc["height"] - g / 2
        if (im.get("cuadricula") or {}).get("detectada"):
            x, y = round(x / g) * g, round(y / g) * g
        ocupadas.add((int(x // g), int(y // g)))
        _token(sc, ac["doc"], mkid(sc["_id"], "ficha", k), round(x), round(y), oculto if f.get("oculto") is None else f["oculto"] is not False)
    return puestos


def _pines_y_encuentros(M, pr, escenas, diario, zonas_pag, encuentros, actores, idx_diario=None):
    """Pone en cada escena una nota por zona numerada (enlazada a su página del diario) y, si en esa zona hay criaturas con ficha,
    sus tokens (ocultos) junto al pin."""
    from .foundry import mkid, STATS, origen_mapa
    colocados, sin_pin = {}, {}; ocultas = visibilidad(pr, "fichas") == "oculto"
    pags = diario["pages"]
    for k, sc in escenas.items():
        im = pr["imagenes"][k]
        g = sc["grid"]["size"]
        W, H = sc["width"], sc["height"]
        padx, pady = origen_mapa(sc, im.get("cuadricula"))
        ocupadas = set()
        a_mano = _fichas_a_mano(sc, im, actores, padx, pady, ocupadas, ocultas)      # criaturas colocadas en el editor de mapas
        vistas = set()
        # páginas del diario que se llaman como el plano («Base rastilona»)
        nombre_mapa = set(re.findall(r"[a-z]{5,}", norm(sc["name"]))) - {"mapa", "plano", "nivel", "planta"}
        seccion_mapa = {i for i, pg in enumerate(pags) if nombre_mapa & set(re.findall(r"[a-z]{5,}", norm(pg["name"])))}
        for z in im.get("zonas") or []:
            if z["clave"] in vistas:
                continue
            vistas.add(z["clave"])
            cands = zonas_pag.get(z["clave"])
            # página del diario elegida en el editor
            if z.get("pagina") is not None and idx_diario and z["pagina"] in idx_diario:
                cands = [(idx_diario[z["pagina"]], im.get("pag"), pags[idx_diario[z["pagina"]]]["name"])]
            if not cands and z.get("texto"):
                cands = [(None, im.get("pag"), z["texto"])]     # pin sin página: solo el texto
            if not cands:
                continue
            # el plano se llama como una sección («Base rastilona»): las zonas de esa sección; si no, las más cercanas en el PDF
            propias = [c for c in cands if c[0] in seccion_mapa]
            if seccion_mapa and not propias and not z.get("manual"):
                continue      # el plano es de otra sección: ese número no es una de sus zonas (ruido del OCR)
            idx, _, tit = min(propias or cands, key=lambda c: abs((c[1] or 0) - (im.get("pag") or 0)))
            if idx is not None and idx >= len(pags):
                continue
            x, y = padx + z["x"] * W, pady + z["y"] * H
            nid = mkid(sc["_id"], "nota", z["clave"])
            texto = z.get("texto") or f"{z['clave']}{'?' if z.get('dudosa') and not z.get('manual') else ''}. {tit}"
            sc["notes"].append({"_id": nid, "entryId": diario["_id"],      # sin página también se enlaza al diario: Foundry enseña a todos los pines sin enlace
                                 "pageId": pags[idx]["_id"] if idx is not None else None,
                                "x": round(x), "y": round(y), "elevation": 0, "sort": 0,
                                "texture": {"src": ICONOS_PIN.get(z.get("icono") or "libro", "icons/svg/book.svg"), "tint": z.get("color") or "#ffffff"},
                                "iconSize": int(z.get("tam") or 40), "text": texto,
                                "fontFamily": "Signika", "fontSize": int(z.get("letra") or 24), "textAnchor": 1, "textColor": "#ffffff", "global": bool(z.get("global")),
                                "flags": {"marca2foundry": {"clave": z["clave"], "apartado": tit}} if idx is not None and tit else {}, "_stats": STATS, "_key": f"!scenes.notes!{sc['_id']}.{nid}"})
            # encuentro: tokens alrededor del pin
            celdas = [(1, 0), (1, 1), (0, 1), (-1, 1), (-1, 0), (-1, -1), (0, -1), (1, -1), (2, 0), (2, 1), (0, 2), (-2, 0)]
            cx, cy = int(x // g), int(y // g)
            n = 0
            for ai in dict.fromkeys(encuentros.get(z["clave"], []) if (im.get("escena") or {}).get("encuentros", True) else []):
                ac = actores.get(ai)
                if ai in a_mano:
                    colocados.setdefault(z["clave"], []).append(ac["name"]); continue
                if not ac or not ac["_id"]:
                    continue
                doc = ac["doc"]
                for j in range(_num_criaturas(getattr(M, "numeros", {}).get((z["clave"], ai)) or ac["a"]["datos"].get("numero"))):
                    while n < len(celdas) and (cx + celdas[n][0], cy + celdas[n][1]) in ocupadas:
                        n += 1
                    if n >= len(celdas):
                        break
                    dx, dy = celdas[n]; n += 1
                    ocupadas.add((cx + dx, cy + dy))
                    _token(sc, doc, mkid(sc["_id"], "token", z["clave"], ai, j, len(sc["tokens"])), (cx + dx) * g, (cy + dy) * g, ocultas)
                colocados.setdefault(z["clave"], []).append(doc["name"])
    for clave, lista in encuentros.items():
        if clave not in colocados:
            sin_pin[clave] = [actores[i]["name"] for i in lista if i in actores]
    return colocados, sin_pin


ABREV_MONEDA = {"oro": "mo", "plata": "mp", "cobre": "mc", "electro": "me", "platino": "mpt"}
# comprobados uno a uno en los iconos de Foundry 14.371: uno que no exista sale como imagen rota
ICONO_TESORO = {"gema": "icons/commodities/gems/gem-faceted-round-white.webp", "joya": "icons/commodities/treasure/brooch-gold-ruby.webp",
                "arte": "icons/commodities/treasure/statue-gold-laurel-wreath.webp", "objeto": "icons/containers/chest/chest-oak-steel-brown.webp",
                "magico": "icons/commodities/treasure/token-runed-fehu-gold.webp"}


def texto_monedas(mon):
    return ", ".join(f"{(f'{c:,}'.replace(',', '.') if isinstance(c, (int, float)) else c)} "
                     f"{ABREV_MONEDA.get(k, k + ('es' if k.endswith(('r', 'l', 'n')) else 's'))}" for k, c in mon.items())


def _pagina_tesoros(tesoros, M, objetos_uuid=None):
    objetos_uuid = objetos_uuid or {}
    filas, total = [], 0
    for t in tesoros:
        partes = [texto_monedas(t["monedas"])] if t["monedas"] else []
        for o in t["objetos"]:
            v = f" ({o['valor_unidad']:g} mo{' c/u' if o['cantidad'] > 1 else ''})" if o.get("valor_unidad") else ""
            partes.append(("" if o["cantidad"] == 1 else f"{o['cantidad']} × ") + f"{o['que']}{v}")
        enl = [f"@UUID[{objetos_uuid[k][0]}]{{{esc(objetos_uuid[k][1])}}}" for k in t.get("magicos", []) if k in objetos_uuid]
        total += t["valor_mo"]
        notas = "".join(f"<br><em>{esc(n)}</em>" for n in t.get("notas") or [])
        valor = f"{t['valor_mo']:,.2f}".replace(",", " ").replace(".", ",").replace(" ", ".").replace(",00", "")
        que = esc(", ".join(p for p in partes if p)); num = lambda s: re.sub(r"\W", "", s).lower()  # noqa: E731
        frase = "" if num(t["frase"]) == num(que) else f"<tr><td colspan=\"4\"><small>{esc(t['frase'][:300])}</small></td></tr>"      # «250 mo» no hace falta repetirlo
        filas.append(f"<tbody><tr><td>{esc(t['seccion'])}{' (ficha)' if t['origen'] == 'ficha' else ''}</td><td>{que}"
                     f"{('<br>' + ', '.join(enl)) if enl else ''}{notas}</td>"
                     f"<td>{valor}</td><td>{t.get('pag') or ''}</td></tr>{frase}</tbody>")
    return ("<p>Tesoros que cita el módulo: monedas (las cantidades en dados se tiran al repartir), gemas, joyas, objetos de arte y objetos mágicos "
            "(enlazados). El valor en mo es orientativo: las monedas en dados cuentan por su media y no incluye los objetos mágicos.</p>"
            "<table class=\"marca-tabla marca-tesoros\"><thead><tr><th>Dónde</th><th>Tesoro</th><th>Valor (mo)</th><th>Pág.</th></tr></thead>"
            + "".join(filas) + f"</table><p><strong>Total aproximado:</strong> {round(total):,} mo.</p>".replace(",", "."))


def _paginas_narrador(M, pr, actores, escenas, zonas_pag, encuentros, colocados, sin_pin, validacion):
    """Diario «Para el narrador»: qué revisar, qué es nuevo frente al sistema y cómo quedan los encuentros."""
    def ul(items):
        return "<ul>" + "".join(f"<li>{x}</li>" for x in items) + "</ul>" if items else "<p>Nada.</p>"
    rev = []
    if pr.get("paginas_ocr"):
        rev.append(f"Páginas leídas por OCR (pueden tener erratas): {', '.join(map(str, pr['paginas_ocr']))}.")
    for a in pr.get("avisos", []):
        rev.append(f"<strong>{esc(a['etapa'])}</strong>: {esc(a['mensaje'])}")
    for v in validacion:
        rev.append(f"<strong>validación</strong>: {esc(v)}")
    for k, a in actores.items():
        d = a["a"]["datos"]
        if d.get("px_estimado"):
            rev.append(f"@UUID[{a['uuid']}]{{{esc(a['name'])}}}: PX estimados por los DG ({d.get('px')}).")
    for t in pr.get("tablas", []):
        if not t.get("incluir", True):
            continue
        m = re.match(r"(\d*)d(\d+)", t["dado"])
        if m:
            maxi = int(m.group(1) or 1) * int(m.group(2)); mini = int(m.group(1) or 1)
            cubiertos = set()
            for f in t["filas"]:
                cubiertos |= set(range(f["rango"][0], f["rango"][1] + 1))
            falta = sorted(set(range(mini, maxi + 1)) - cubiertos)
            if falta:
                rev.append(f"Tabla «{esc(t['nombre'])}» ({t['dado']}): sin resultado para {', '.join(map(str, falta[:12]))}{'…' if len(falta) > 12 else ''}.")
    for im in pr.get("imagenes", []):
        if im.get("incluir", True) and im.get("dudosa", 2 <= im.get("puntos", 0) <= 3):
            rev.append(f"Imagen dudosa (pág. {im['pag']}, «{esc(im['nombre'])}»): se ha tratado como {'mapa' if im['tipo'] == 'mapa' else 'ilustración'}.")
    # mapas y pines
    mapas = []
    claves = pr.get("claves_zona") or []
    for k, sc in escenas.items():
        im = pr["imagenes"][k]
        con = {z["clave"] for z in im.get("zonas") or []}
        dud = [z["clave"] for z in im.get("zonas") or [] if z.get("dudosa")]
        faltan = [c for c in claves if c not in con and c in zonas_pag]
        mapas.append(f"@UUID[{M.uuid('escenas', 'Scene', sc['_id'])}]{{{esc(sc['name'])}}}: {len(sc['notes'])} pines, {len(sc['tokens'])} tokens."
                     + (f" Comprueba los pines dudosos (marcados con «?»): {', '.join(dud)}." if dud else "")
                     + (f" Zonas sin pin (colócalas arrastrando su página del diario a la escena): {', '.join(faltan[:30])}." if faltan and len(faltan) < len(claves) else "")
                     + (" No se ha reconocido ningún número de zona: coloca los pines a mano." if not con else ""))
    # nuevo frente al sistema
    nuevos = [f"@UUID[{a['uuid']}]{{{esc(a['name'])}}}" for a in actores.values() if not a["a"].get("en_sistema")]
    existen = [f"@UUID[{a['uuid']}]{{{esc(a['name'])}}} → en el sistema: @UUID[{a['a']['en_sistema']['uuid']}]{{{esc(a['a']['en_sistema']['name'])}}}"
               + (" (se usa la del sistema)" if a["a"].get("usar_sistema") else "") for a in actores.values() if a["a"].get("en_sistema")]
    obj_nuevos = [f"@UUID[{M.uuid('objetos', 'Item', o['_id'])}]{{{esc(o['doc']['name'])}}}" for o in pr.get("objetos", [])
                  if o.get("incluir", True) and o.get("_id") and not o.get("en_sistema")]
    conj_nuevos = sorted({f"{esc(c['nombre'])} ({esc(a['name'])})" for a in actores.values() for c in a["a"].get("conjuros") or [] if not c.get("uuid_ref")})
    sistema = ("<p>Comparado con los compendios del sistema La Marca del Este"
               + (f" (versión {esc(str(M.ref.get('sistema', {}).get('version')))})" if M.ref.get("sistema") else "") + ".</p>"
               + f"<h2>Criaturas y PNJ nuevos ({len(nuevos)})</h2>{ul(nuevos)}"
               + f"<h2>Criaturas que ya están en el sistema ({len(existen)})</h2><p>El módulo lleva su propia ficha (con los datos de la aventura); "
               "en el editor puedes marcar «usar la del sistema» para enlazar la oficial en su lugar.</p>" + ul(existen)
               + f"<h2>Objetos nuevos ({len(obj_nuevos)})</h2>{ul(obj_nuevos)}"
               + f"<h2>Conjuros que no están en el sistema ({len(conj_nuevos)})</h2>{ul(conj_nuevos)}")
    if M.avisos_formato:
        sistema += "<h2>Cambios de formato del sistema</h2>" + ul(sorted(esc(x) for x in M.avisos_formato))
    # encuentros
    enc = []
    for clave in sorted(set(encuentros) | set(colocados), key=lambda c: (len(c), c)):
        links = ", ".join(f"@UUID[{a['uuid']}]{{{esc(a['name'])}}}" for a in {actores[i]["name"]: actores[i] for i in encuentros.get(clave, []) if i in actores}.values())
        estado = "tokens colocados (ocultos) en la escena" if clave in colocados else "sin pin en el mapa: arrastra las fichas a la escena"
        enc.append(f"<strong>Zona {esc(clave)}</strong>: {links} — {estado}.")
    encuentros_html = ("<p>Criaturas con ficha en cada zona numerada. Cuando la zona tiene pin en el mapa, sus tokens ya están en la escena, "
                       "ocultos para los jugadores (revélalos con clic derecho → «Mostrar»).</p>" + ul(enc))
    return [{"nombre": "Qué revisar", "html": "<p>Lo que la conversión automática no ha podido resolver con seguridad.</p>" + ul(rev)},
            {"nombre": "Mapas y pines", "html": ul(mapas)},
            {"nombre": "Encuentros", "html": encuentros_html},
            {"nombre": "Nuevo frente al sistema", "html": sistema}]
