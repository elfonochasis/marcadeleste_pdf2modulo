"""Lo que se aprende de las correcciones del editor para las conversiones siguientes.

Al guardar un proyecto se compara lo que salió del PDF con lo que ha dejado el usuario y se apuntan las diferencias (se rehacen enteras cada vez: si
una corrección se deshace, se olvida). Con las de todos los proyectos se sacan reglas, que se aplican al extraer otro PDF:
- un nombre que se quitó, se cambió, se pasó a otra carpeta o se añadió;
- una pista: una palabra que sale en muchos fragmentos quitados y en ninguno de los que se dejaron.
Nada se borra por una regla: lo que se quitó antes sale sin marcar y dice por qué."""
import copy, os, re
from html import escape

from . import almacen
from .fichas import norm

ARCHIVO = os.path.join(almacen.USUARIO, "aprendido.json")
NOMBRE = {"ficha": "la ficha", "criatura": "la criatura", "personaje": "el personaje", "objeto": "el objeto", "tabla": "la tabla", "tesoro": "el tesoro"}
SIN_NOMBRE = re.compile(r"^(?:ficha nueva|objeto nuevo|tabla nueva|tesoro nuevo)|\(copia\)", re.I)      # como salen del botón «nuevo» del editor
VACIAS = set("para como pero este esta estos estas entre sobre desde hasta cuando donde tiene tienen cada todo toda todos todas otro otra otros otras unos unas muy mas ellos ellas sera puede pueden".split())
DE_OTRO = ("retrato", "token", "recorte", "token_hecho", "retrato_cambiado", "imagen", "_id", "uid", "clave_foundry", "revisada", "aprendido", "ver")      # no sirve en otra aventura


def _clase(tipo, x):
    return ("criatura" if x.get("citada") else "personaje" if x.get("sin_ficha") else "ficha") if tipo == "actores" else tipo[:-1]


def nombre(tipo, x):
    return (x["datos"].get("nombre") if tipo == "actores" else x["doc"].get("name") if tipo == "objetos" else x.get("nombre") if tipo == "tablas" else x.get("frase")) or ""


def _poner_nombre(tipo, x, n):
    (x["datos"] if tipo == "actores" else x["doc"] if tipo == "objetos" else x)["name" if tipo == "objetos" else "nombre"] = n


def _grupo(tipo, x):
    """La carpeta de una ficha o el tipo de un objeto."""
    return x.get("carpeta") if tipo == "actores" else x["doc"].get("type") if tipo == "objetos" else None


def _fragmento(tipo, x):
    return " ".join(filter(None, [x.get("seccion") if tipo == "tesoros" else "", x.get("frase") or (x["datos"].get("ficha") if tipo == "actores" else "")]))[:300]


def _conocido(tipo, x):
    """Está en el compendio o tiene su ficha en el módulo: quitarlo una vez no significa que sobre siempre."""
    return tipo == "tablas" or bool(x.get("uuid_ref")) if tipo != "actores" else not x.get("sin_ficha")


def _sin_reglas(tipo, x):
    """El elemento como habría salido sin aplicar lo aprendido."""
    a = x.get("aprendido")
    if not a:
        return x
    x = copy.deepcopy(x)
    if a.get("fuera"):
        x["incluir"] = True
    if a.get("de"):
        _poner_nombre(tipo, x, a["de"])
    if a.get("grupo"):
        (x if tipo == "actores" else x["doc"])["carpeta" if tipo == "actores" else "type"] = a["grupo"]
    return x


# ---------------------------------------------------------------- de las correcciones, apuntes
def apuntes(base, mio, previos=()):
    """→ [{t: clase, n: nombre, si: se deja, f: fragmento, c: conocido, a: nombre nuevo, g: carpeta o tipo nuevo, nuevo: elemento añadido}], solo de
    las clases en las que se ha corregido algo: lo que nadie ha mirado no dice nada. Lo que ya venía cambiado por una regla solo cuenta si la corrección
    fue de esta misma aventura (`previos`): si no, cada conversión parecería una prueba más."""
    from .reproceso import CLAVES, _emparejar
    out, tocadas = [], set(); prev = {(p["t"], norm(p["n"])): p for p in previos}
    claves = {**CLAVES, "tesoros": CLAVES["tesoros"] + [lambda t: (t.get("frase") or "")[:80]], "tablas": CLAVES["tablas"] + [lambda t: (t.get("pag"), t.get("nombre")), lambda t: t.get("columna")]}
    for tipo in ("actores", "objetos", "tablas", "tesoros"):
        b, m = base.get(tipo) or [], mio.get(tipo) or []
        par = {i: i for i in range(min(len(b), len(m)))} if tipo == "actores" else _emparejar(b, m, claves[tipo])      # las fichas no se quitan de la lista
        for i, x in enumerate(b):
            y = m[par[i]] if i in par else None; si = y is not None and y.get("incluir") is not False; a = x.get("aprendido") or {}; t = _clase(tipo, x)
            if not si and y is not None and (y.get("aprendido") or {}).get("ia"):      # lo dejó sin marcar el modelo, no el usuario
                continue
            antes = _sin_reglas(tipo, x); de = nombre(tipo, antes)
            if a.get("nuevo") or a and si == (x.get("incluir") is not False) and (not si or nombre(tipo, y) == nombre(tipo, x) and _grupo(tipo, y) == _grupo(tipo, x)):
                q = prev.get((t, norm(de)))
                if q and (si or not a.get("nuevo")):
                    out.append(q); tocadas.add(t)
                continue
            p = {"t": t, "n": de, "si": si, "f": _fragmento(tipo, antes), "c": _conocido(tipo, x)}
            if si and tipo != "tesoros":
                if nombre(tipo, y).strip() not in ("", de, nombre(tipo, x)):
                    p["a"] = nombre(tipo, y).strip()
                if _grupo(tipo, y) not in (_grupo(tipo, antes), _grupo(tipo, x)):
                    p["g"] = _grupo(tipo, y)
            if not si or len(p) > 5 or a.get("fuera"):
                tocadas.add(t)
            out.append(p)
        if tipo in ("actores", "objetos"):
            usados = set(par.values())
            for j, y in enumerate(m):
                n = nombre(tipo, y).strip()
                if j not in usados and not (y.get("aprendido") or {}).get("ia") and y.get("incluir") is not False and len(n) > 3 and not SIN_NOMBRE.search(n):
                    t = _clase(tipo, y); out.append({"t": t, "n": n, "nuevo": _limpio(y)}); tocadas.add(t)
    return [p for p in out if p["t"] in tocadas]


def _limpio(x):
    x = {k: copy.deepcopy(v) for k, v in x.items() if k not in DE_OTRO}
    if "doc" in x:
        x["doc"].pop("_id", None)
    return x


def _leer():
    try:
        d = almacen.leer(ARCHIVO)
        return d if isinstance(d.get("proyectos"), dict) else {"proyectos": {}, "sin_usar": []}
    except (OSError, ValueError, AttributeError):
        return {"proyectos": {}, "sin_usar": []}


def apuntar(c, mio):
    """Al guardar en el editor. Nunca impide guardar."""
    from .reproceso import _base
    try:
        base = _base(c, mio)
        if not base:
            return
        k = norm(base.get("titulo") or "")
        with almacen.CANDADO:
            d = _leer(); ps = apuntes(base, mio, d["proyectos"].pop(k, {}).get("apuntes") or ())
            if ps:
                d["proyectos"][k] = {"titulo": mio.get("titulo") or base.get("titulo"), "apuntes": ps}      # al final: lo último que se corrige es lo que manda
            os.makedirs(os.path.dirname(ARCHIVO), exist_ok=True); almacen.escribir(ARCHIVO, d)
    except Exception:  # noqa: BLE001
        almacen.anotar_error("aprender de las correcciones")


def repasar(carpeta):
    """La primera vez: lo que ya se había corregido en los proyectos que hay."""
    if os.path.exists(ARCHIVO):
        return
    for n in sorted(os.listdir(carpeta)):
        c = os.path.join(carpeta, n)
        if n.startswith(".") or not os.path.exists(os.path.join(c, "proyecto.json")):
            continue
        try:
            apuntar(c, almacen.leer(os.path.join(c, "proyecto.json")))
        except (OSError, ValueError):
            continue


# ---------------------------------------------------------------- de los apuntes, reglas
def _palabras(f, quitar=""):
    return {re.sub(r"s$", "", w) for w in set(re.findall(r"[a-zñ]{4,}", norm(f))) - VACIAS - set(norm(quitar).split())}


def reglas(sin=None, propio=None):
    """→ [{id, t, que, n, …, de: [títulos]}]. `sin`: proyecto (título normalizado) que no se cuenta; `propio`: el que se vuelve a extraer, cuyas correcciones valen
    a la primera. Lo que ya conoce el compendio hay que corregirlo en dos aventuras."""
    ps = {k: v for k, v in _leer()["proyectos"].items() if k != sin}; por = {}; clases = {}
    for k, v in ps.items():
        for p in v["apuntes"]:
            if p["t"] != "tesoro" or k == propio:          # el texto de un tesoro no se repite en otra aventura
                por.setdefault((p["t"], norm(p["n"])), []).append((k, p))
            if "si" in p:
                clases.setdefault(p["t"], []).append((k, p))
    out = []
    def pon(t, que, n, ks, **mas):
        out.append({"id": f"{t}|{que}|{norm(n)}", "t": t, "que": que, "n": n, "de": [ps[k]["titulo"] for k in dict.fromkeys(ks)], **mas})
    for (t, _), l in por.items():
        n = l[-1][1]["n"]; no = [k for k, p in l if p.get("si") is False]; si = [k for k, p in l if p.get("si") or p.get("nuevo")]; hacen = 2 if any(p.get("c") for _, p in l) else 1
        vale = lambda ks, contra=(): propio not in contra and (propio in ks or len(set(ks)) >= hacen and len(set(ks)) > len(set(contra)))  # noqa: B023, E731
        if no and vale(no, si):
            pon(t, "fuera", n, no); continue
        for campo, que in (("a", "nombre"), ("g", "grupo")):
            con = [(k, p[campo]) for k, p in l if p.get(campo)]
            if con:
                v = next((v for k, v in con if k == propio), con[-1][1]); ks = [k for k, x in con if x == v]
                if vale(ks):
                    pon(t, que, n, ks, v=v)
        nuevo = [(k, p["nuevo"]) for k, p in l if p.get("nuevo")]
        if nuevo:
            pon(t, "nuevo", n, [k for k, _ in nuevo], x=nuevo[-1][1])
    # pistas: hacen falta tantas veces como para que no sea casualidad, dado lo que se suele quitar
    for t, l in clases.items():
        if t not in ("criatura", "personaje", "objeto", "tesoro"):
            continue
        vistos = {}                                        # un fragmento cuenta una vez, y si algo suyo se dejó, cuenta como bueno
        for k, p in l:
            if p["f"]:
                q = vistos.setdefault(p["f"], [k, p, False]); q[2] = q[2] or p["si"]
        no = [(k, _palabras(p["f"], p["n"] if t != "tesoro" else "")) for k, p, s in vistos.values() if not s]; si = [_palabras(p["f"]) for _, p, s in vistos.values() if s]
        if len(no) < 4 or len(si) < 5:
            continue
        dejadas = set().union(*si); base = len(no) / (len(no) + len(si)); voc = len(dejadas.union(*(w for _, w in no)))
        for w in sorted(set().union(*(w for _, w in no)) - dejadas):
            ks = [k for k, x in no if w in x]
            if len(ks) >= 4 and base ** len(ks) * voc < 0.05:
                pon(t, "pista", w, ks, veces=len(ks))
    return out


def texto(r):
    """La regla, como se lee en Ajustes."""
    q = f"{NOMBRE[r['t']]} «{r['n']}»"; pl = {"tesoro": "tesoros", "objeto": "objetos", "criatura": "criaturas", "personaje": "personajes"}
    return {"fuera": f"No incluir {q}", "nombre": f"Llamar «{r.get('v')}» a {q}", "grupo": f"Poner en «{GRUPOS.get(r.get('v'), r.get('v'))}» {q}", "nuevo": f"Buscar {q}, que añadiste tú",
            "pista": f"No incluir {pl.get(r['t'], r['t'])} si el texto dice «{r['n']}»" + (f" (quitaste {r['veces']})" if r.get("veces") else "")}[r["que"]].replace(" a el ", " al ")


GRUPOS = {"weapon": "armas", "armor": "armaduras", "consumable": "consumibles", "equipment": "equipo"}


def estado():
    d = _leer(); no = set(d.get("sin_usar") or [])
    return {"activo": activo(), "reglas": [{"id": r["id"], "texto": texto(r), "de": r["de"], "activa": r["id"] not in no} for r in reglas()]}


def usar(id_, si):
    with almacen.CANDADO:
        d = _leer(); no = set(d.get("sin_usar") or []); (no.discard if si else no.add)(id_); d["sin_usar"] = sorted(no)
        os.makedirs(os.path.dirname(ARCHIVO), exist_ok=True); almacen.escribir(ARCHIVO, d)


def activo():
    from .biblioteca import ajustes
    return ajustes().get("aprender", True)


# ---------------------------------------------------------------- de las reglas, la extracción siguiente
class Aprendido:
    """Las reglas que tocan al extraer un PDF. `propio=False`: al reprocesar, las correcciones de esa aventura ya las conserva `reproceso`."""
    def __init__(self, titulo, propio=True):
        self.n = 0; self.nombres, self.pistas, self.nuevos = {}, {}, []
        if not activo():
            return
        no = set(_leer().get("sin_usar") or []); k = norm(titulo)
        for r in reglas(sin=None if propio else k, propio=k if propio else None):
            if r["id"] in no:
                continue
            if r["que"] == "pista":
                self.pistas.setdefault(r["t"], {})[r["n"]] = r
            elif r["que"] == "nuevo":
                self.nuevos.append(r)
            else:
                self.nombres.setdefault((r["t"], norm(r["n"])), {})[r["que"]] = r

    def aplicar(self, tipo, lista):
        for x in lista:
            t = _clase(tipo, x); a = {}; rs = self.nombres.get((t, norm(nombre(tipo, x))), {}); por = []
            if "fuera" in rs:
                por.append(f"Lo quitaste en {_titulos(rs['fuera'])}")
            elif not rs and t in self.pistas:
                w = next((w for w in _palabras(_fragmento(tipo, x)) if w in self.pistas[t]), None)
                if w:
                    por.append(f"Has quitado otros {self.pistas[t][w]['veces']} con «{w}» en el texto")
            if por:
                a["fuera"] = True; x["incluir"] = False
            if "nombre" in rs:
                a["de"] = nombre(tipo, x); _poner_nombre(tipo, x, rs["nombre"]["v"]); por.append(f"Le cambiaste el nombre («{a['de']}») en {_titulos(rs['nombre'])}")
            if "grupo" in rs:
                a["grupo"] = _grupo(tipo, x); (x if tipo == "actores" else x["doc"])["carpeta" if tipo == "actores" else "type"] = rs["grupo"]["v"]; por.append(f"Lo cambiaste de sitio en {_titulos(rs['grupo'])}")
            if a:
                x["aprendido"] = {**a, "por": ". ".join(por)}; self.n += 1
        return lista

    def buscar(self, tipo, pars, lista):
        """Lo que el usuario añadió a mano en otra aventura y sale en esta."""
        from .citados import LEGAL
        from .objetos import _frase
        hay = {norm(nombre(tipo, x)) for x in lista}
        for r in self.nuevos:
            if (r["t"] == "objeto") != (tipo == "objetos") or norm(r["n"]) in hay:
                continue
            rx = re.compile(rf"(?<!\w){re.escape(r['n'])}(?:e?s)?(?!\w)", 0 if r["t"] == "personaje" or tipo == "actores" and " " not in r["n"] else re.I)
            p, m = next(((p, m) for p in pars if p.tipo not in ("titulo", "cuadro") and not LEGAL.search(p.texto) for m in [rx.search(p.texto)] if m), (None, None))
            if not m:
                continue
            x = copy.deepcopy(r["x"]); x.update(incluir=True, frase=_frase(p.texto, m.start(), m.end())[:400], aprendido={"nuevo": True, "por": f"Lo añadiste en {_titulos(r)}"}); (x["datos"] if tipo == "actores" else x)["pag"] = p.pag
            if tipo == "actores":
                x["datos"]["ficha"] = ""; x["notas_html"] = x.get("notas_html") or f"<p>{escape(x['frase'])}</p>"
            lista.append(x); hay.add(norm(r["n"])); self.n += 1
        return lista


def _titulos(r):
    return " y ".join(f"«{t}»" for t in r["de"][:2]) + (f" y {len(r['de']) - 2} más" if len(r["de"]) > 2 else "")
