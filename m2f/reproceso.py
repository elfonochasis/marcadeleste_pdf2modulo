"""Reprocesar una aventura con la versión actual de la herramienta y de los compendios sin perder lo cambiado en el editor.

Se comparan tres proyectos: el que salió de la extracción anterior (`base`), el de ahora con los cambios del usuario (`mio`) y el que sale hoy
(`nuevo`). Lo que se tocó se queda como está; lo demás se renueva. Si con eso se pierde algo, no se aplica solo."""
import copy, gzip, json, os, re, shutil, time

from . import almacen, codex, extraer as ex, informe, sistema
from .fichas import norm

FIRMA, BASE = ".extraccion.json", ".extraccion-base.json.gz"
DEL_NUEVO = {"version_formato", "paginas_pdf", "paginas_ocr", "claves_zona", "avisos", "tablas_html"}      # salen del PDF: no se editan
LISTAS = {"actores", "objetos", "tablas", "tesoros", "imagenes", "galeria", "diario"}


# ---------------------------------------------------------------- con qué se extrajo
def firma(ref=None):
    from .aplicacion import version_actual
    s = (ref if ref is not None else sistema.cargar_referencia()).get("sistema") or {}
    return {"app": version_actual(), "sistema": f"{s.get('version') or ''} {(s.get('commit') or '')[:7]}".strip()}


def anotar(c, base=None, **mas):
    """Apunta con qué se ha extraído el proyecto y, si se da, guarda la extracción tal cual para comparar la próxima vez."""
    if base is not None:
        almacen.escribir(os.path.join(c, BASE), gzip.compress(json.dumps(base, ensure_ascii=False).encode("utf-8", "replace"), 5))
    almacen.escribir(os.path.join(c, FIRMA), {**anotado(c), **mas})


def anotado(c):
    try:
        return almacen.leer(os.path.join(c, FIRMA))
    except (OSError, ValueError):
        return {}


def atrasado(c, actual):
    a = anotado(c)
    return any(a.get(k) != v for k, v in actual.items())


def _base(c, mio):
    """Lo que salió de la extracción anterior. En proyectos de antes de la 2.10 no se guardaba: si no se han tocado en el editor, son ellos mismos;
    si se han tocado, vale la copia anterior al primer cambio, y si tampoco está, None (entonces todo lo que hay cuenta como del usuario)."""
    try:
        with gzip.open(os.path.join(c, BASE), "rb") as f:
            return json.loads(f.read().decode("utf-8"))
    except (OSError, ValueError, EOFError):
        pass
    if not mio.get("_guardado"):
        return copy.deepcopy(mio)
    for x in reversed(almacen.historial(c)):
        pr = almacen.leer_copia(c, x["id"])
        if not pr.get("_guardado"):
            return pr
    return None


# ---------------------------------------------------------------- comparar y fundir
def _lim(x):
    """Para comparar: sin lo que el editor añade solo (identificadores, claves internas, campos vacíos)."""
    if isinstance(x, dict):
        d = {k: _lim(v) for k, v in x.items() if k != "uid" and not k.startswith("_") and not (k == "incluir" and v is True)}
        return {k: v for k, v in d.items() if v not in (None, "", [], {})}
    return [_lim(v) for v in x] if isinstance(x, list) else x


def _igual(a, b):
    return _lim({"x": a}) == _lim({"x": b})      # dentro de un diccionario, para que dé igual vacío que ausente


def _tres(b, m, n):
    if _igual(m, b):
        return n
    if isinstance(m, dict) and isinstance(n, dict):
        b = b if isinstance(b, dict) else {}
        return {k: _tres(b.get(k), m.get(k), n.get(k)) for k in [*n, *(k for k in m if k not in n)] if k in n or not _igual(m[k], b.get(k))}
    return m


def _emparejar(a, b, claves):
    """Índice en `a` → índice en `b` de los elementos que son el mismo, probando cada clave por orden (los repetidos, por orden de aparición)."""
    out, usados = {}, set()
    for clave in claves:
        libres = {}
        for j, y in enumerate(b):
            if j not in usados and clave(y):
                libres.setdefault(clave(y), []).append(j)
        for i, x in enumerate(a):
            if i not in out and libres.get(clave(x)):
                out[i] = libres[clave(x)].pop(0); usados.add(out[i])
    return out


_original = lambda x: (x.get("original") or {}).get("archivo") or x.get("archivo")  # noqa: E731
CLAVES = {
    "actores": [lambda a: (a["datos"].get("pag"), (a["datos"].get("ficha") or "")[:80]) if a["datos"].get("ficha") else None, lambda a: norm(a["datos"].get("nombre") or "")],
    "objetos": [lambda o: str(o.get("clave") or "")],
    "tablas": [lambda t: (t.get("pag"), t.get("columna"), norm((t.get("filas") or [{}])[0].get("texto") or "")[:60]) if t.get("columna") else None, lambda t: (t.get("pag"), t.get("columna"), t.get("nombre")) if t.get("columna") else None],
    "tesoros": [lambda t: (t.get("pag"), t["frase"][:80]) if t.get("frase") else None],
    "imagenes": [lambda x: None if x.get("manual") else _original(x)],
}


def _lista(tipo, base, mio, nuevo):
    """→ (lista fundida, índice en `mio` → índice en la fundida, función que añade uno de `mio` que ya no sale pero hace falta)."""
    cl = CLAVES[tipo]; b = base[tipo] if base else []; m, n = mio.get(tipo) or [], nuevo.get(tipo) or []
    mb = {i: i for i in range(min(len(m), len(b)))} if tipo in ("actores", "imagenes") else _emparejar(m, b, cl)      # esas dos listas solo crecen por el final
    bn = _emparejar(b, n, cl); mn = {k: bn[i] for k, i in mb.items() if i in bn}
    if not base:
        mn = _emparejar(m, n, cl)
    out, idx = list(n), {}
    def poner(k):
        if k not in idx and 0 <= k < len(m):
            out.append(copy.deepcopy(m[k])); idx[k] = len(out) - 1
        return idx.get(k)
    for k, x in enumerate(m):
        i = mb.get(k)
        if k in mn:
            idx[k] = mn[k]; y = _tres(b[i] if i is not None else {}, x, n[mn[k]])
            if tipo == "tablas":
                y = {**y, "grupo": n[mn[k]].get("grupo")}
            if tipo == "actores" and not base and not x.get("retrato_cambiado"):      # sin la extracción de partida todo parece del usuario, pero este lo puso el programa
                y = {**y, **{q: n[mn[k]].get(q) for q in ("retrato", "token", "recorte") if q in x or q in n[mn[k]]}}
            if tipo == "imagenes" and x.get("tipo") == "mapa" and i is not None and _lim(x) != _lim(b[i]):
                y = {**y, "tipo": "mapa"}                   # ha trabajado en él (pines, muros, cuadrícula…): sigue siendo un mapa
            if tipo == "imagenes" and re.match(r"(?:Ilustración|Página|Mapa) \(?(?:pág\. )?\d+\)?$", x.get("nombre") or ""):
                y = {**y, "nombre": n[mn[k]].get("nombre")}
            if tipo == "actores" and not base and n[mn[k]]["datos"].get("ataques") and [a[:2] for a in x["datos"].get("ataques") or []] == [a[:2] for a in n[mn[k]]["datos"].get("ataques") or []] and not any(len(a) > 3 for a in x["datos"].get("ataques") or []):
                y = {**y, "datos": {**y["datos"], "ataques": copy.deepcopy(n[mn[k]]["datos"]["ataques"])}}      # los mismos ataques, ahora con sus efectos
            if tipo == "actores" and x.get("retrato_cambiado"):
                y = {**y, **{q: x.get(q) for q in ("retrato", "token", "recorte", "token_hecho") if q in x}}
            out[mn[k]] = y
        elif tipo == "tesoros" and not base and x.get("frase") and any(x["frase"][:80] in (y.get("frase") or "") for y in n):
            continue                                       # ahora forma parte de un tesoro mayor
        elif i is None or _lim(x) != _lim(b[i]):
            poner(k)
    for i in set(range(len(b))) - set(mb.values()):
        if i in bn:                                        # lo quitó el usuario: vuelve a salir, pero excluido
            out[bn[i]] = {**out[bn[i]], "incluir": False}
    return out, idx, poner


def _texto(b):
    return " ".join(norm(re.sub(r"<[^>]+>", "", b.get("html") or b.get("texto") or "")).split())


def _diario(base, mio, nuevo, ref):
    """Páginas: las que no se tocaron, las nuevas; las tocadas, como las dejó el usuario (`ref` pone al día sus enlaces)."""
    m, n = mio.get("diario") or [], nuevo.get("diario") or []
    if not base:
        return [ref(p) for p in m]
    b = base["diario"]; cl = [lambda p: (p.get("pag"), p.get("nombre")), lambda p: next(((p.get("pag"), t) for t in map(_texto, p["bloques"]) if len(t) > 40), None), lambda p: p.get("nombre")]
    mb, bn = _emparejar(m, b, cl), _emparejar(b, n, cl); tocada = {k for k in range(len(m)) if k not in mb or _lim(m[k]) != _lim(b[mb[k]])}
    guardado = {t for k in tocada if k in mb for t in map(_texto, b[mb[k]]["bloques"]) if len(t) > 30}
    de_mia = {bn[i]: k for k, i in mb.items() if i in bn}; sin_mia = {bn[i] for i in set(range(len(b))) - set(mb.values()) if i in bn}      # borradas por el usuario
    paginas = []                                           # (posición entre las del usuario, página)
    ultima = -1
    for j, p in enumerate(n):
        if j in sin_mia:
            continue
        k = de_mia.get(j)
        if k is None:
            ts = [t for t in map(_texto, p["bloques"]) if len(t) > 30]
            if ts and sum(t in guardado for t in ts) * 2 >= len(ts):      # el texto ya está en una página que el usuario dejó a su manera
                continue
            paginas.append((ultima, p)); continue
        ultima = k; paginas.append((k, ref(m[k]) if k in tocada else {**p, "uid": m[k]["uid"]}))
    puestas = set(de_mia.values()); paginas += [(k, ref(m[k])) for k in sorted(tocada - puestas)]
    return [p for _, p in sorted(paginas, key=lambda x: x[0])]


def fundir(base, mio, nuevo):
    mio, nuevo = copy.deepcopy(mio), copy.deepcopy(nuevo)
    for i, p in enumerate(mio.get("diario") or []):
        p.setdefault("uid", f"p{i}-{time.time_ns():x}")
    codex.arreglar_titulo(nuevo, (mio.get("codex") or {}).get("titulo"))
    out = {k: v for k, v in nuevo.items() if k in DEL_NUEVO}
    for k, v in mio.items():
        if k not in DEL_NUEVO | LISTAS:
            out[k] = v
    if base and _lim(mio.get("titulo")) == _lim(base.get("titulo")):      # el id y la versión son siempre los del usuario: con ellos lo reconoce Foundry
        out["titulo"] = nuevo["titulo"]
    idx, poner = {}, {}
    for t in CLAVES:
        out[t], idx[t], poner[t] = _lista(t, base, mio, nuevo)
    vistos = {g["archivo"] for g in nuevo.get("galeria") or []}; out["galeria"] = (nuevo.get("galeria") or []) + [g for g in mio.get("galeria") or [] if g["archivo"] not in vistos]
    grupos = {}
    def grupo(g):
        """Grupo de tablas de `mio` → el que le toca ahora."""
        if g is None:
            return None
        if g not in grupos:
            suyas = [k for k, t in enumerate(mio["tablas"]) if t.get("grupo") == g]
            ya = next((out["tablas"][mn]["grupo"] for k in suyas for mn in [idx["tablas"].get(k)] if mn is not None and mn < len(nuevo["tablas"])), None)
            if ya is None:
                ya = max([int(x) for x in out["tablas_html"]] + [t["grupo"] for t in out["tablas"] if isinstance(t.get("grupo"), int)] + [-1]) + 1
                if str(g) in (mio.get("tablas_html") or {}):
                    out["tablas_html"][str(ya)] = mio["tablas_html"][str(g)]
                for k in suyas:
                    out["tablas"][poner["tablas"](k)]["grupo"] = ya
            grupos[g] = ya
        return grupos[g]
    for k, t in enumerate(mio.get("tablas") or []):
        if idx["tablas"].get(k, -1) >= len(nuevo["tablas"]):
            grupo(t.get("grupo"))
    ini = {"a": "actores", "t": "tablas", "m": "imagenes"}
    enlace = lambda x: re.sub(r'(<a data-ref=")([atm]):(\d+)(")', lambda q: f"{q[1]}{q[2]}:{lleva(ini[q[2]], int(q[3]))}{q[4]}", x) if isinstance(x, str) else [enlace(y) for y in x] if isinstance(x, list) else x  # noqa: E731
    def lleva(tipo, k):
        j = idx[tipo].get(k); j = poner[tipo](k) if j is None else j
        return k if j is None else j
    def ref(p):
        bs = []
        for b in p["bloques"]:
            b = {q: enlace(v) for q, v in b.items()}
            for q, f in (("actor", lambda v: lleva("actores", v)), ("imagen", lambda v: lleva("imagenes", v)), ("grupo", grupo)):
                if q in b:
                    b[q] = f(b[q])
            bs.append(b)
        return {**p, "bloques": bs}
    out["diario"] = _diario(base, mio, nuevo, ref); uids = [p.get("uid") for p in mio.get("diario") or []]
    uid = lambda v: uids[v] if isinstance(v, int) and v < len(uids) else v  # noqa: E731
    for k in list(idx["imagenes"]):
        x = out["imagenes"][idx["imagenes"][k]]
        if mio["imagenes"][k].get("fichas"):
            x["fichas"] = [{**f, "actor": lleva("actores", f["actor"])} if isinstance(f.get("actor"), int) else f for f in x.get("fichas") or []]
        for z in x.get("zonas") or []:
            if "pagina" in z:
                z["pagina"] = uid(z["pagina"])
        if (x.get("escena") or {}).get("diario") is not None:
            x["escena"]["diario"] = uid(x["escena"]["diario"])
    return out


# ---------------------------------------------------------------- ¿es mejor?
MEDIDAS = [("fichas", "ficha", "fichas"), ("conjuros", "conjuro enlazado", "conjuros enlazados"), ("objetos", "objeto", "objetos"), ("tablas", "tabla", "tablas"), ("completas", "tabla sin huecos", "tablas sin huecos"), ("tesoros", "tesoro", "tesoros"),
           ("mapas", "mapa", "mapas"), ("pines", "pin", "pines"), ("retratos", "retrato", "retratos"), ("imagenes", "imagen", "imágenes"),
           ("efectos", "ataque con efecto añadido (veneno, parálisis…)", "ataques con efecto añadido (veneno, parálisis…)")]


def _sin_huecos(t):
    m = re.match(r"^(\d*)d(\d+)$", str(t.get("dado") or "").strip()); n = int(m[1] or 1) if m else 0
    return bool(m) and sorted(v for f in t.get("filas") or [] for v in range(f["rango"][0], f["rango"][1] + 1)) == list(range(n, n * int(m[2]) + 1))


def _cuenta(x):
    return x.get("incluir") is not False or bool((x.get("aprendido") or {}).get("fuera"))      # lo que sobra por una corrección del usuario no es una pérdida


def medir(pr):
    si = lambda k: [x for x in pr.get(k) or [] if _cuenta(x)]  # noqa: E731
    act = si("actores"); mapas = [x for x in si("imagenes") if x.get("tipo") == "mapa"]
    return {"fichas": len(act), "conjuros": sum(1 for a in act for c in a.get("conjuros") or [] if c.get("uuid_ref")), "objetos": len(si("objetos")), "tablas": len(si("tablas")), "completas": sum(map(_sin_huecos, si("tablas"))), "tesoros": len(si("tesoros")),
            "mapas": len(mapas), "pines": sum(len(x.get("zonas") or []) for x in mapas), "retratos": sum(1 for a in act if a.get("retrato")), "imagenes": len(si("imagenes")),
            "efectos": sum(1 for a in act for x in a["datos"].get("ataques") or [] if len(x) > 3 and x[3])}


def _parrafos_que_faltan(antes, despues):
    """Párrafos que ya no están en ninguna parte (ni en el diario, ni en una tabla, ni en una ficha). Hasta un 2 % del texto no cuenta: suelen ser
    pies de página o rótulos que antes se colaban."""
    def textos(pr):
        for p in pr.get("diario") or []:
            for b in p["bloques"]:
                yield _texto(b); yield from (_texto({"html": c}) for f in b.get("filas") or [] for c in f)
        yield from (norm(f.get("texto") or "") for t in pr.get("tablas") or [] for f in t.get("filas") or []); yield from (norm(a["datos"].get("ficha") or "") for a in pr.get("actores") or [])
    hay = " ".join(textos(despues)); viejos = [t for t in textos(antes) if len(t) > 40]
    faltan = [t for t in viejos if not any(t[c - 15:c + 15] in hay for c in (len(t) // 2, len(t) // 3, len(t) * 2 // 3))]      # trozos de dentro: los bordes cambian al cortar mejor los párrafos y el OCR baila alguna letra
    return len(faltan) if sum(map(len, faltan)) > 0.02 * sum(map(len, viejos)) else 0


def comparar(antes, despues):
    """→ (qué gana, qué pierde), en palabras."""
    gana, pierde = [], []
    no_son = {_original(x) for x in despues.get("imagenes") or [] if x.get("tipo") != "mapa" and x.get("dudosa") is False}      # la red ve claro que no son mapas: dejar de tomarlas por tales no es una pérdida
    falsos = [x for x in antes.get("imagenes") or [] if _cuenta(x) and x.get("tipo") == "mapa" and _original(x) in no_son]
    if falsos:
        gana.append(f"{len(falsos)} mapa{'s' if len(falsos) > 1 else ''} fals{'os' if len(falsos) > 1 else 'o'} menos")
        antes = {**antes, "imagenes": [{**x, "tipo": "ilustracion"} if any(x is f for f in falsos) else x for x in antes["imagenes"]]}
    a, d = medir(antes), medir(despues)
    va, vd = ([x for x in p.get("actores") or [] if _cuenta(x)] for p in (antes, despues)); quedan = _emparejar(va, vd, CLAVES["actores"])
    palabras = lambda x: set(re.findall(r"\w{3,}", norm(x["datos"].get("nombre") or "")))  # noqa: E731
    otra = lambda x: (x.get("citada") or x.get("sin_ficha")) and any(palabras(x) <= palabras(y) or palabras(y) and palabras(y) <= palabras(x) for y in vd)  # noqa: E731 – «Rusticci» es ahora «Delmar Rusticci»
    fuera = [x["datos"]["nombre"] for i, x in enumerate(va) if i not in quedan and not otra(x)]      # una a una: tres de más no tapan una que falta
    if fuera:
        pierde.append(("la ficha de " if len(fuera) == 1 else "las fichas de ") + ", ".join(fuera[:6]) + (f" y {len(fuera) - 6} más" if len(fuera) > 6 else ""))
    for k, uno, varios in MEDIDAS:
        n = d[k] - a[k]
        if k == "fichas":
            n = len(vd) - len(quedan)
        if n and (n > 0 or k not in ("retratos", "efectos")):          # los que puso el usuario se conservan siempre; de los automáticos, los que ya no salen estaban mal
            (gana if n > 0 else pierde).append(f"{abs(n)} {uno if abs(n) == 1 else varios}")
    faltan = _parrafos_que_faltan(antes, despues)
    if faltan:
        pierde.append(f"{faltan} párrafo{'s' if faltan > 1 else ''} del texto")
    return gana, pierde


def reprocesar(c, progreso=lambda *a, **k: None, forzar=False):
    """Vuelve a extraer el PDF aparte y funde el resultado con lo que hay. → {"cambia", "gana", "pierde"}; solo se guarda si cambia algo y no pierde nada
    (o con `forzar`)."""
    from .registro import Registro
    pr = almacen.leer(os.path.join(c, "proyecto.json")); pdf = informe.pdf_de(c, pr)
    if not pdf:
        raise ex.ErrorPDF("No se encuentra el PDF de la aventura")
    a = anotado(c); ref = sistema.cargar_referencia(); tmp = os.path.join(c, ".reproceso")
    shutil.rmtree(tmp, ignore_errors=True)
    try:
        reg = Registro(os.path.join(tmp, "registro.txt"), salida=progreso); reg.tty = True      # para poder cancelar en cualquier página
        ex.extraer(pdf, tmp, juego=pr.get("juego") or "aventuras", ocr=a.get("ocr") or "auto", imagenes_on=a.get("imagenes", bool(pr.get("imagenes") or pr.get("galeria"))),
                   ref=ref, progreso=reg, propio=False)
        nuevo = almacen.leer(os.path.join(tmp, "proyecto.json"))
        with almacen.CANDADO:
            mio = almacen.leer(os.path.join(c, "proyecto.json"))      # otra vez: puede haberse guardado en el editor mientras tanto
            junto = fundir(_base(c, mio), mio, nuevo); gana, pierde = comparar(mio, junto); cambia = _lim(junto) != _lim(mio)
            if cambia and pierde and not forzar:
                anotar(c, **firma(ref), pierde=pierde)      # no se vuelve a intentar hasta la próxima versión
                return {"cambia": True, "gana": gana, "pierde": pierde, "aplicado": False}
            if cambia:
                # shortcut: las imágenes del PDF se reconocen por su nombre (página y orden); si una versión cambiara ese orden, compararlas por su contenido
                if os.path.isdir(os.path.join(tmp, "assets")):
                    shutil.copytree(os.path.join(tmp, "assets"), os.path.join(c, "assets"), dirs_exist_ok=True)
                s = ref.get("sistema") or {}; junto["referencia"] = {"version": s.get("version"), "commit": (s.get("commit") or "")[:7]}
                almacen.guardar_proyecto(c, junto, "reprocesar"); informe.generar(c)
            anotar(c, nuevo, **firma(ref), pierde=None)
        return {"cambia": cambia, "gana": gana, "pierde": pierde, "aplicado": cambia}
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
