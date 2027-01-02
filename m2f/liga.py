"""Aventuras de competición: convierte una aventura extraída en un borrador de Ficha de Liga («Liga de la Marca», reglamento v0.3 y guía de
conversión) y comprueba que cumpla las reglas. Es un flujo aparte: no toca los proyectos ni los módulos de Foundry.

La herramienta cuenta, reparte y calcula; lo que exige criterio (hitos, decisiones, respuestas) se propone marcado con `prop` para que una
persona lo revise. Nada se da por publicable mientras quede algo sin revisar."""
import html, json, math, os, random, re, shutil, time
from functools import lru_cache

from . import liga_lee as ll, liga_param as lp
from .almacen import DatoInvalido
from .fichas import norm

FORMATO = 1
REGLAMENTO = "0.3"
RAMAS = {"aventuras": ("AME", "Clásica (Aventuras en la Marca del Este)"), "cronicas": ("CRM", "Crónicas de la Marca")}
RANGOS = {1: (1, 3), 2: (4, 6), 3: (7, 9), 4: (10, 20)}
ESCALONES = [("debil", "Débil"), ("estandar", "Estándar"), ("fuerte", "Fuerte"), ("muy_fuerte", "Muy fuerte")]
SERIE = lp.completos({})      # todos los parámetros con su valor de serie
TESORO_CRONICAS = [250, 500, 800, 1100, 1500, 2000, 2500, 3000, 4000, 5500, 7000, 9000, 12000, 16000, 21000, 27000, 35000, 46000, 60000, 80000]


def redondeo(x):
    return math.floor(x + 0.5 + 1e-9)


@lru_cache(maxsize=1)
def clases():
    from .sistema import RAIZ
    with open(os.path.join(RAIZ, "data", "clases.json"), encoding="utf-8") as f:
        return json.load(f)


# ------------------------------------------------------------------ cuentas del reglamento
def presupuesto(rama, rango, P=SERIE):
    """5.5: PX de la aventura = héroes × ΔPX del guerrero ÷ aventuras por nivel; una parte (75 %) llega como tesoro. De R2 a R4, a la centena."""
    dis = RANGOS[rango][0] + P["diseno_mas"]
    px = clases()[rama]["Guerrero"]["px"]
    delta = px[dis] - px[dis - 1]
    total = P["heroes"] * delta / P["aventuras_por_nivel"]; pct = P["tesoro_pct"] / 100; m = P["margen"] / 100
    if rango == 1:
        total = math.floor(total); tesoro = redondeo(total * pct)
    else:
        total = redondeo(total / 100) * 100; tesoro = redondeo(total * pct / 100) * 100
    return {"delta": delta, "px": total, "tesoro": tesoro, "min": math.ceil(tesoro * (1 - m) - 1e-6), "max": math.floor(tesoro * (1 + m) + 1e-6), "nivel_diseno": dis}


def ajustar_lotes(valores, tesoro, siempre=False, P=SERIE):
    """4.3: si la suma se sale del margen, multiplica cada cantidad por el mismo factor y redondea (a 10 mo)."""
    total = sum(valores); r = P["redondeo"]
    if not total or (not siempre and abs(total - tesoro) <= tesoro * P["margen"] / 100):
        return list(valores)
    return [redondeo(v * tesoro / total / r) * r for v in valores]


def px_criatura(m, rama):
    """PX de una sola criatura. En Crónicas: base del bestiario + DG × PG (la base sola no los incluye)."""
    base = int(m.get("px") or 0)
    if rama == "cronicas" and not m.get("px_completo"):
        return base + int(max(0, m.get("dg") or 0)) * int(m.get("pg") or 0)
    return base


def dg_texto(dg, bono=0):
    return f"{dg}{f'+{bono}' if (bono or 0) > 0 else bono if bono else ''}"


def escalado(f, enc):
    """Las cuatro versiones de un encuentro (guía, 4.4). `enc["escalado"][escalón]`, si está escrito a mano, manda."""
    mons = {m["id"]: m for m in f["criaturas"]}; P = lp.de(f)
    out = {}
    for clave, _ in ESCALONES:
        k = P["x_" + clave]
        partes = []
        for q in enc.get("criaturas") or []:
            m = mons.get(q["id"])
            if not m:
                continue
            n = int(q.get("n") or 1); dg = m.get("dg") or 1; caras = m.get("caras") or 8; pg = m.get("pg") or 0
            if m.get("jefe") and n == 1 and P["jefes"]:
                extra = ""
                if clave == "debil" and dg > 1:
                    extra = f" con {dg_texto(dg - 1, m.get('dg_bonus'))} DG ({max(1, pg - math.ceil((caras + 1) / 2))} PG)"
                elif clave == "fuerte":
                    extra = f" con PG máximos ({dg * caras + max(0, m.get('dg_bonus') or 0)})"
                elif clave == "muy_fuerte":
                    extra = f" con {dg_texto(dg + 1, m.get('dg_bonus'))} DG y PG máximos ({(dg + 1) * caras + max(0, m.get('dg_bonus') or 0)})"
                partes.append(f"{m['nombre']}{extra}")
            else:
                partes.append(f"{max(1, redondeo(n * k))} × {m['nombre']}")
        out[clave] = ((enc.get("escalado") or {}).get(clave) or "").strip() or ", ".join(partes) or "Sin cambios"
    return out


def calcular(f):
    """Todo lo que se deduce de la Ficha: presupuesto, PX, escalado y comprobaciones. Lo usan el editor y el documento."""
    rama, rango = f["rama"], int(f["rango"])
    P = lp.de(f); pre = presupuesto(rama, rango, P)
    mons = {m["id"]: m for m in f["criaturas"]}
    enc = {}
    for e in f["encuentros"]:
        px = sum(px_criatura(mons[q["id"]], rama) * int(q.get("n") or 1) for q in e.get("criaturas") or [] if q["id"] in mons)
        enc[e["id"]] = {"px": px, "escalado": escalado(f, e), "fuerza": fuerza(e.get("criaturas") or [], mons, pre["nivel_diseno"], P)}
    px_enc = sum(v["px"] for v in enc.values())
    tesoro = sum(int(x.get("mo") or 0) for x in f["lotes"])
    falta = max(0, pre["px"] - px_enc - tesoro)
    mision = {h["id"]: math.floor(falta * int(h.get("pg") or 0) / max(1, P["pg_primarios"] + P["pg_secundarios"])) for h in f["hitos"]}
    total = px_enc + tesoro + sum(mision.values())
    c = {"presupuesto": pre, "encuentros": enc, "px_encuentros": px_enc, "tesoro": tesoro, "faltante": falta, "mision": mision, "px_total": total,
         "P": P, "px_heroe": total // P["heroes"], "heroes": P["heroes"], "codigo": codigo(f), "criaturas": {m["id"]: px_criatura(m, rama) for m in f["criaturas"]}}
    c["errores"], c["avisos"], c["pendientes"] = comprobar(f, c)
    c["pasos"] = pasos(f, c)
    return c


def codigo(f):
    return f"{RAMAS[f['rama']][0]}-R{f['rango']}-{int(f.get('numero') or 0):02d}{(f.get('capitulo') or '').strip().lower()}"


METODO = re.compile(r"^\s*(matar|derrotar|vencer|asesinar|robar|combatir|luchar|acabar con|eliminar|destruir a)\b", re.I)


def entre(a, b):
    return f"{a}" if a == b else f"de {a} a {b}"


def comprobar(f, c):
    """→ (errores, avisos, pendientes). Error: incumple el reglamento. Aviso: conviene mirarlo. Pendiente: propuesta automática sin revisar."""
    E, A, P = [], [], []
    def err(sec, t): E.append({"sec": sec, "t": t})
    def av(sec, t): A.append({"sec": sec, "t": t})
    pre = c["presupuesto"]; mons = {m["id"]: m for m in f["criaturas"]}; N = lp.de(f)
    for t in lp.problemas(N):
        err("parametros", t)
    fn = lp.fuera_de_norma(N)
    if fn:
        av("parametros", f"Se aparta del reglamento v{REGLAMENTO} en: " + "; ".join(fn) + ".")
    # datos
    if not int(f.get("numero") or 0):
        av("datos", "Falta el número de la aventura en la liga: el código sale con 00.")
    co = lambda x: f"{x:g}".replace(".", ",")  # noqa: E731
    if not N["duracion_min"] <= float(f.get("duracion") or 0) <= N["duracion_max"]:
        err("datos", f"La duración tiene que estar entre {co(N['duracion_min'])} y {co(N['duracion_max'])} horas. Si es más larga, se divide en capítulos.")
    if not N["factor_min"] <= float(f.get("factor") or 0) <= N["factor_max"]:
        err("datos", f"El factor va de {co(N['factor_min'])} a {co(N['factor_max'])}.")
    if not (f.get("original") or {}).get("paginas"):
        av("datos", "Falta decir qué páginas de la aventura original se usan.")
    nm = f.get("niveles_original") or []
    if nm and not (nm[0] <= pre["nivel_diseno"] <= nm[-1]):
        av("datos", f"La aventura original es para niveles {nm[0]} a {nm[-1]} y el nivel de diseño de R{f['rango']} es {pre['nivel_diseno']}: revisa la dificultad.")
    # hitos
    pr, se = [h for h in f["hitos"] if h["tipo"] == "primario"], [h for h in f["hitos"] if h["tipo"] == "secundario"]
    pg = lambda l: sum(int(h.get("pg") or 0) for h in l)  # noqa: E731
    if not N["primarios_min"] <= len(pr) <= N["primarios_max"]:
        err("hitos", f"Tiene que haber {entre(N['primarios_min'], N['primarios_max'])} hitos primarios (hay {len(pr)}).")
    if any(int(h.get("pg") or 0) % N["primarios_multiplo"] or int(h.get("pg") or 0) <= 0 for h in pr):
        err("hitos", f"Los hitos primarios pesan múltiplos de {N['primarios_multiplo']}.")
    if pg(pr) != N["pg_primarios"]:
        err("hitos", f"Los hitos primarios suman {pg(pr)} PG y tienen que sumar {N['pg_primarios']}.")
    if not N["secundarios_min"] <= len(se) <= N["secundarios_max"]:
        err("hitos", f"Tiene que haber {entre(N['secundarios_min'], N['secundarios_max'])} hitos secundarios (hay {len(se)}).")
    if any(int(h.get("pg") or 0) < N["peso_min"] for h in se):
        err("hitos", f"Cada hito secundario pesa al menos {N['peso_min']} PG.")
    if pg(se) != N["pg_secundarios"] and (se or N["secundarios_min"]):
        err("hitos", f"Los hitos secundarios suman {pg(se)} PG y tienen que sumar {N['pg_secundarios']}.")
    for h in f["hitos"]:
        t = (h.get("enunciado") or "").strip()
        if not t or "…" in t:
            err("hitos", f"{h['id']}: falta completar el enunciado.")
        elif METODO.search(t):
            err("hitos", f"{h['id']}: está escrito como un método. Descríbelo como un estado que se pueda comprobar («X deja de ser una amenaza»).")
    # encuentros
    en = f["encuentros"]
    if not N["encuentros_min"] <= len(en) <= N["encuentros_max"]:
        err("encuentros", f"Tiene que haber {entre(N['encuentros_min'], N['encuentros_max'])} encuentros clave (hay {len(en)}).")
    if any(int(e.get("pg") or 0) < N["peso_min"] for e in en):
        err("encuentros", f"Cada encuentro clave pesa al menos {N['peso_min']} PG.")
    if pg(en) != N["pg_encuentros"]:
        err("encuentros", f"Los encuentros suman {pg(en)} PG y tienen que sumar {N['pg_encuentros']}.")
    dis = pre["nivel_diseno"]
    for e in en:
        if not (e.get("nombre") or "").strip() or "…" in e.get("nombre", ""):
            err("encuentros", f"{e['id']}: falta el nombre.")
        if not [x for x in e.get("superado") or [] if x.strip()]:
            err("encuentros", f"{e['id']}: falta decir qué lo da por superado.")
        if e.get("bloquea") and len([x for x in (e.get("formas") or "").split("\n") if x.strip()]) < 2:
            err("encuentros", f"{e['id']} bloquea el avance: escribe al menos dos formas de superarlo.")
        for q in e.get("criaturas") or []:
            m = mons.get(q["id"])
            if m and int(q.get("n") or 1) == 1 and (m.get("dg") or 0) > dis + N["dg_exceso"] and e.get("obligatorio"):
                err("encuentros", f"{e['id']}: {m['nombre']} tiene {m['dg']} DG, más que el nivel de diseño + {N['dg_exceso']} ({dis + N['dg_exceso']}). No puede ser obligatorio para un hito primario.")
        fz = c["encuentros"][e["id"]]["fuerza"]
        if fz and fz["clave"] == "desmedida":
            av("encuentros", f"{e['id']} parece demasiado para un grupo de nivel {dis}: baja el número, pásalo a opcional o deja claro cómo se evita.")
    if en and all((c["encuentros"][e["id"]]["fuerza"] or {"clave": "facil"})["clave"] == "facil" for e in en) and any(e.get("criaturas") for e in en):
        av("encuentros", f"Todos los encuentros parecen fáciles para un grupo de nivel {dis}: mira si el rango es el adecuado.")
    sin = [m["nombre"] for m in f["criaturas"] if m.get("px") in (None, "") and any(q["id"] == m["id"] for e in en for q in e.get("criaturas") or [])]
    if sin:
        err("criaturas", "Sin PX: " + ", ".join(sin) + ".")
    pel = sorted({m["nombre"] for m in f["criaturas"] if m.get("peligros") and any(q["id"] == m["id"] for e in en for q in e.get("criaturas") or [])})
    if pel and f.get("letalidad") != "alta":
        err("datos", f"Con enemigos que drenan niveles, petrifican o matan con una salvación ({', '.join(pel)}), la letalidad declarada tiene que ser alta.")
    # lotes
    lo = f["lotes"]
    nl, nx = N["lotes"], N["lotes_excepcionales"]
    if len(lo) != nl:
        err("lotes", f"Tiene que haber exactamente {nl} lotes (hay {len(lo)}).")
    if [x["id"] for x in lo if x["tipo"] == "excepcional"] != [f"L{k + 1}" for k in range(nl - nx, nl)]:
        err("lotes", f"Los {nx} últimos lotes son los excepcionales, y solo ellos." if nx else "No tiene que haber lotes excepcionales.")
    if sum(1 for x in lo if x["tipo"] == "normal" and x.get("ruta")) < N["lotes_ruta"]:
        err("lotes", f"Al menos {N['lotes_ruta']} lotes normales tienen que estar en la ruta principal.")
    if not pre["min"] <= c["tesoro"] <= pre["max"]:
        err("lotes", f"Los lotes suman {mil(c['tesoro'])} mo y tienen que estar entre {mil(pre['min'])} y {mil(pre['max'])}.")
    for x in lo:
        if not int(x.get("mo") or 0):
            err("lotes", f"{x['id']}: no vale nada.")
        if not (x.get("ubicacion") or "").strip() or "…" in x.get("ubicacion", ""):
            err("lotes", f"{x['id']}: falta decir dónde está.")
    if c["px_encuentros"] + c["tesoro"] > pre["px"] * 1.1:
        av("encuentros", f"Los encuentros y el tesoro ya dan {mil(c['px_encuentros'] + c['tesoro'])} PX, más que el presupuesto ({mil(pre['px'])}): no quedan PX de misión y los héroes subirán antes.")
    # resto
    if len(f["objetivos"]) > N["objetivos_max"]:
        err("objetivos", f"Como mucho hay {N['objetivos_max']} objetivos personales.")
    if any(not 1 <= int(o.get("pg") or 0) <= N["objetivo_pg"] for o in f["objetivos"]):
        err("objetivos", f"Cada objetivo personal vale de 1 a {N['objetivo_pg']} PG.")
    cr = [x for x in f["criterios"] if (x.get("pregunta") or "").strip() and (x.get("respuesta") or "").strip() and "…" not in x["respuesta"]]
    if len(cr) < N["criterios_min"]:
        err("objetivos", f"Hacen falta al menos {N['criterios_min']} criterios fijados con respuesta (hay {len(cr)}).")
    np_ = len(N["clases_" + f["rama"]])
    if len(f["pregenerados"]) != np_:
        err("pregenerados", f"Tiene que haber {np_} pregenerados (hay {len(f['pregenerados'])}).")
    if any(int(x.get("nivel") or 0) != dis for x in f["pregenerados"]):
        err("pregenerados", f"Los pregenerados son del nivel de diseño ({dis}).")
    ab = [a for a in f["ambiguedades"] if not a.get("hecha")]
    if ab:
        P.append({"sec": "ambiguedades", "t": f"{len(ab)} {'ambigüedad' if len(ab) == 1 else 'ambigüedades'} sin decidir"})
    for sec, l, u, v in (("criaturas", f["criaturas"], "criatura", "criaturas"), ("encuentros", en, "encuentro", "encuentros"), ("lotes", lo, "lote", "lotes"), ("hitos", f["hitos"], "hito", "hitos"),
                         ("objetivos", f["criterios"] + f["objetivos"], "criterio", "criterios"), ("pregenerados", f["pregenerados"], "pregenerado", "pregenerados")):
        n = sum(1 for x in l if x.get("prop"))
        if n:
            P.append({"sec": sec, "t": f"{n} {u if n == 1 else v} {'propuesto' if n == 1 and u in ('encuentro', 'lote', 'hito', 'criterio', 'pregenerado') else 'propuesta' if n == 1 else 'propuestos' if v != 'criaturas' else 'propuestas'} sin revisar"})
    if not (f.get("prueba") or {}).get("hecha"):
        P.append({"sec": "datos", "t": "Falta la mesa de prueba con un máster distinto del adaptador"})
    return E, A, P


def pasos(f, c):
    """Los nueve pasos de la guía, con su estado: ok, mal (hay errores) o pend (falta revisar)."""
    def est(*s):
        return "mal" if any(x["sec"] in s for x in c["errores"]) else "pend" if any(x["sec"] in s for x in c["pendientes"]) else "ok"
    return [{"n": n, "t": t, "sec": s, "estado": e} for n, t, s, e in (
        (1, "Elegir la aventura y su rango", "datos", "mal" if any(x["sec"] == "datos" for x in c["errores"]) else "ok"), (2, "Inventariar criaturas y tesoros", "criaturas", est("criaturas")),
        (3, "Cerrar las ambigüedades", "ambiguedades", est("ambiguedades")), (4, "Escribir los hitos", "hitos", est("hitos")), (5, "Elegir los encuentros clave", "encuentros", est("encuentros")),
        (6, f"Repartir el tesoro en {lp.de(f)['lotes']} lotes", "lotes", est("lotes")), (7, "Cuadrar oro y PX", "lotes", "ok" if c["presupuesto"]["min"] <= c["tesoro"] <= c["presupuesto"]["max"] else "mal"),
        (8, "Escalar los encuentros", "encuentros", "ok" if f["encuentros"] else "mal"), (9, "Probar, corregir y publicar", "documento", "ok" if not (c["errores"] or c["pendientes"]) else "pend"))]


def mil(n):
    return f"{int(n):,}".replace(",", ".")


# ------------------------------------------------------------------ propuesta a partir de la aventura extraída
_NUM = {"un": 1, "una": 1, "uno": 1, "dos": 2, "tres": 3, "cuatro": 4, "cinco": 5, "seis": 6, "siete": 7, "ocho": 8, "nueve": 9, "diez": 10, "once": 11, "doce": 12, "quince": 15, "veinte": 20}
_PNUM = r"(\d{1,2}|" + "|".join(_NUM) + r")"
SALTAR = re.compile(r"licencia|cr[eé]ditos|depósito legal|reglas? de conversi[oó]n|conversi[oó]n de|open game", re.I)
APENDICE = re.compile(r"ap[eé]ndice|bestiario|anexo|dramatis|antagonistas|personajes (?:no jugadores|principales)|\bpnjs?\b|fichas", re.I)
PELIGROS = [(r"dren\w+ (?:\w+ )?(?:de )?(?:niveles?|energ[ií]a|vida)|pierde\w* (?:un|1|\d) nivel(?:es)?|p[eé]rdida de nivel|consun\w+ de nivel", "drena niveles"),
            (r"petrific\w+|convertir\w* en piedra", "petrifica"),
            (r"veneno mortal|muerte instant[aá]nea|(?:salvaci[oó]n|TS)[^.]{0,60}\bo (?:morir|muere|muerte|perecer|fallec)\w*|muere\w* (?:al instante|en el acto|instant[aá]neamente)", "mata con una salvación")]
LISTA_PELIGROS = {"espectro": "drena niveles", "tumulario": "drena niveles", "vampiro": "drena niveles", "incorporeo": "drena niveles", "medusa": "petrifica", "basilisco": "petrifica", "gorgona": "petrifica", "cocatriz": "petrifica"}


def _plano(b):
    if b.get("t") == "h" or b.get("t") == "ficha":
        return b.get("texto") or ""
    if b.get("t") == "cuadro":
        return " ".join(re.sub(r"<[^>]+>", " ", c) for r in b.get("filas") or [] for c in r)
    h = b.get("html") or ("; ".join(" ".join(f) for f in b.get("filas") or []) if b.get("t") == "cuadro" else "")
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", h))).strip()


def _capitulos(pr):
    """El diario con las subpáginas (las salas de un capítulo) otra vez dentro de su capítulo, como títulos."""
    out = []
    for pg in pr.get("diario", []):
        if (pg.get("nivel") or 1) > 1 and out:
            out[-1]["bloques"] += [{"t": "h", "nivel": 2, "texto": pg["nombre"], "pag": pg.get("pag")}] + list(pg.get("bloques", []))
        else:
            out.append({**pg, "bloques": list(pg.get("bloques", []))})
    return out


def secciones(pr):
    """El diario como lista de apartados: [{id, titulo, capitulo, cap, clave, pag, textos: [(pag, texto)], actores: [i], apendice, uso}]."""
    out = []
    nombres = {norm(re.sub(r"\s*\(.*$", "", a["datos"]["nombre"])) for a in pr.get("actores", [])} - {""}
    def de_ficha(t):                                       # el título de una ficha no abre un apartado: «Neila Halfling 2.º nivel»
        n = norm(re.sub(r"\s*\(.*$", "", ll.limpio(t)))
        return n in nombres or any(n.startswith(x + " ") and re.search(r"\bnivel\b|\bdg\b", n) for x in nombres)
    caps = _capitulos(pr); bloques = sum(len(p["bloques"]) for p in caps)
    for cap, pg in enumerate(caps):
        if SALTAR.search(pg["nombre"]) and not (re.match(r"(?i)cr[eé]ditos", pg["nombre"]) and len(pg["bloques"]) > bloques * 0.6):
            continue
        ap = bool(APENDICE.search(pg["nombre"]))
        act = {"titulo": pg["nombre"], "capitulo": pg["nombre"], "cap": cap, "clave": None, "pag": pg.get("pag"), "textos": [], "actores": [], "numeros": {}, "donde": {}, "apendice": ap}
        out.append(act); pag = pg.get("pag"); saltando = False
        for b in pg.get("bloques", []):
            pag = b.get("pag") or pag
            t = _plano(b)
            if b.get("t") == "h":
                if SALTAR.search(t):
                    saltando = True; continue
                if de_ficha(t) or re.match(r"(?i)\s*(?:re)?acciones(?: legendarias)?\s*:?\s*$", t):
                    continue
                saltando = False
                act = {"titulo": t.strip(), "capitulo": pg["nombre"], "cap": cap, "clave": ll.clave(t), "pag": pag, "textos": [], "actores": [], "numeros": {}, "donde": {}, "apendice": ap}
                out.append(act)
            elif saltando:
                continue
            elif b.get("t") == "ficha":
                act["actores"].append(b.get("actor")); act["donde"].setdefault(b.get("actor"), sum(len(t) for _, t in act["textos"]))
                n = re.match(r"\d+", str(b.get("numero") or ""))
                if n and int(n.group()) and "d" not in str(b["numero"]):
                    act["numeros"][b.get("actor")] = int(n.group())
            elif t:
                act["textos"].append((pag, t))
    # páginas aproximadas en proyectos antiguos: la de las fichas del apartado
    veces = {}
    for s in out:
        for i in s["actores"]:
            veces[i] = veces.get(i, 0) + 1
    vistos = {}
    for s in out:
        for i in s["actores"]:
            if isinstance(i, int) and veces[i] == 1 and i < len(pr["actores"]) and pr["actores"][i]["datos"].get("pag"):
                s["pag"] = pr["actores"][i]["datos"]["pag"]; break
        s["uso"] = ll.uso(s["titulo"], s["capitulo"], len(set(s["actores"])), bool(s["clave"]), sum(len(t) for _, t in s["textos"]))
        if s["uso"] in ("fichas", "pregen", "reglas"):
            s["apendice"] = True
        k = re.sub(r" ", "-", norm(s["titulo"]))[:40] or "apartado"; vistos[k] = vistos.get(k, 0) + 1
        s["id"] = k if vistos[k] == 1 else f"{k}~{vistos[k]}"
    return out


def en_alcance(secs, fuera):
    """Los apartados elegidos. Los de fichas y reglas se quedan siempre: ahí están los datos de las criaturas."""
    fuera = set(fuera or [])
    return [s for s in secs if s["id"] not in fuera or s["apendice"]]


sin_clave = ll.limpio


def _singular(n):
    n = norm(re.sub(r"\s*[(,].*$", "", n))
    return re.sub(r"(?<=[aeiou])s\b", "", re.sub(r"(?<=[rlndz])es\b", "", n))


def _numero_en_texto(nombre, texto):
    """«cuatro guerreros kobold» → 4 (None si no se dice)."""
    raiz = _singular(nombre).split(" ")[0]
    if len(raiz) < 4:
        return None
    m = re.search(rf"\b{_PNUM}\s+(?:\w+\s+){{0,2}}{re.escape(raiz)}\w*", norm(texto))
    if not m:
        return None
    return int(m.group(1)) if m.group(1).isdigit() else _NUM.get(m.group(1))


def _pgs(d):
    """PG de cada individuo si el bloque los da uno a uno: «2 (10 PG, 9 PG, 8 PG)»."""
    m = re.search(r"\(([^()]*\bPG\b[^()]*)\)", d.get("ficha") or "", re.I)
    l = [int(x) for x in re.findall(r"(\d+)\s*(?:PG|P\.?G)", m.group(1), re.I)] if m else []
    return l if len(l) > 1 else []


def citar(pr, secs, crs):
    """Criaturas del bestiario que el texto cita sin dar su ficha: se apuntan en el apartado que las nombra, para completar los encuentros."""
    out = []
    for c in crs:
        n = _singular(c["nombre"]); rx = re.compile(rf"\b{re.escape(n)}")
        l = [(len(rx.findall(norm(" ".join(t for _, t in s["textos"])))), s) for s in secs if n and s["uso"] == "juego" and not s["apendice"]]
        l = [(v + (2 if any(p == c["pag"] and rx.search(norm(t)) for p, t in s["textos"]) else 0), s) for v, s in l if v]
        if l:
            max(l, key=lambda x: x[0])[1]["actores"].append(c["actor"]); out.append(c)
    return out


def criaturas(pr, ref, rama, citadas=False):
    from . import cronicas
    origen = pr.get("juego") or "aventuras"
    out = []
    for i, a in enumerate(pr.get("actores", [])):
        if a.get("incluir") is False or a.get("sin_ficha") or bool(a.get("citada")) != citadas:      # las propuestas no son enemigos con sitio en la aventura
            continue
        a = {**a, "_origen": origen}
        d = cronicas.efectivos(a, rama)
        dg = int(d.get("dg") or 1)
        esp = " ".join([str(d.get("especial") or ""), str(d.get("ficha") or "")] + [str(x) for x in d.get("descripcion") or []])
        pel = [n for rx, n in PELIGROS if re.search(rx, esp, re.I)]
        for k, v in LISTA_PELIGROS.items():
            if re.search(rf"\b{k}", norm(d["nombre"])) and v not in pel:
                pel.append(v)
        px, nota, completo = d.get("px"), "", False
        if rama == "aventuras":
            if d.get("px_estimado") or origen != rama:
                nota = "PX estimados por los dados de golpe: comprueba el bestiario"
        else:
            doc = cronicas.doc_bestiario(ref, {**a, "en_sistema": a.get("en_sistema")}, "cronicas") if ref else None
            if not doc and ref:
                n = _singular(d["nombre"])
                doc = next((o["doc"] for o in ref.get("actores", []) if o["juego"] == "cronicas" and _singular(o["doc"]["name"]) == n), None)
            if doc:
                s = doc["system"]; px = s.get("xp") or 0
                if origen != rama:      # ya existe en Crónicas: se usa su ficha
                    dg = s["hd"]["count"] or dg; d.update(dg_bonus=s["hd"].get("bonus") or 0, caras=s["hd"].get("faces") or 8, pg=s["hp"]["max"] or d.get("pg"), ca_asc=s["ac"]["value"], ts_texto=s.get("saveText") or d.get("ts_texto"))
                    nota = "Valores de su ficha de Crónicas"
            elif origen != rama:
                px = {0: 1, 1: 5, 2: 10, 3: 20, 4: 40}.get(dg, round(dg * dg * 5, -1)); nota = "No está en el bestiario de Crónicas: PX base estimados por los DG"
            elif d.get("px_estimado"):
                nota = "PX estimados: comprueba el bestiario"
        num = d.get("numero"); m = re.search(r"\d+", str(num or ""))
        pgs = _pgs(d)
        ts = d.get("ts_texto") or (f"{d.get('ts_clase')} {d.get('ts_nivel')}" if d.get("ts_clase") else {"F": "Físicas", "M": "Mentales"}.get(d.get("ts_cat"), ""))
        out.append({"id": f"c{i}", "actor": i, "nombre": re.sub(r"\s*\(pág\. \d+\)$", "", d["nombre"]), "numero": int(m.group()) if m else None, "dg": dg, "dg_bonus": d.get("dg_bonus") or 0, "caras": d.get("caras") or 8,
                    "pg": int(d.get("pg") or 0), "pgs": pgs, "ca": d.get("ca") if rama == "aventuras" else d.get("ca_asc"), "ba": d.get("ba"), "ataques": "; ".join(f"{x[0]} ({x[1]})" if len(x) > 1 and x[1] else str(x[0]) for x in d.get("ataques") or []),
                    "mov": re.sub(r"(?i)\bmetros?\b", "m", re.sub(r"(?i)movimiento\s+", "", str(d.get("mov_texto") or (f"{d['mov']} m" if d.get("mov") else ""))))[:40], "ts": ts or "", "moral": d.get("moral"), "alineamiento": str(d.get("alineamiento") or "").split(".")[0][:40], "px": px, "px_completo": completo, "vt": str(d.get("tesoro") or ""),
                    "pag": d.get("pag"), "peligros": pel, "jefe": False, "pnj": a.get("carpeta") == "PNJ", "nota": nota or ("La aventura la cita sin dar su ficha: son los valores del bestiario" if citadas else ""), "prop": True})
    return out


AMBIGUEDADES = [   # tipo, título, patrón, regla de conversión, decisión propuesta
    ("azar", "Depende de una probabilidad", re.compile(r"\b\d{1,3}\s?% (?:de )?(?:probabilidad|posibilidad|que)|(?:probabilidad|posibilidad(?:es)?) de(?:l)? \d|\b(?:1|2|1 o 2|1-2|1 [óo] 2) (?:en|de) (?:un )?(?:1?d\d+|\d+)\b|\btira(?:r|d)? (?:en )?(?:1d\d+|la tabla)", re.I),
     "Se decide al escribir la Ficha: está o no está, para todos.", "No ocurre."),
    ("narrador", "Queda a criterio del Narrador", re.compile(r"(?:a (?:discreci[oó]n|criterio|gusto|elecci[oó]n) del? |(?:queda|depende)\w* (?:en manos |a juicio )?del? |\bel )(?:narrador|director(?: de juego)?|m[aá]ster|DJ)\b(?=.{0,80}(?:pued|deb|decid|quier|consider|estim|añad|elig|a su|\.))|a (?:discreci[oó]n|criterio) del? (?:narrador|director|m[aá]ster|DJ)|si (?:lo desea|le parece|el narrador)", re.I),
     "No se usa la libertad del Narrador: se fija aquí y vale para todas las mesas.", ""),
    ("errantes", "Encuentros errantes", re.compile(r"encuentros? (?:aleatorios?|errantes?|al azar)|monstruos? errantes?", re.I),
     "Se tiran al preparar la Ficha y se escriben como secuencia fija. No dan PG.", "No hay encuentros errantes."),
    ("salvacion", "Puede matar con una sola tirada", re.compile(PELIGROS[2][0], re.I), "Debe poder evitarse, y la letalidad declarada es alta.", "Se mantiene. El peligro se puede detectar o rodear."),
    ("recurso", "Recurso sin límite", re.compile(r"\b(?:mo|monedas de oro) (?:por|cada) (?:punto|kilo|libra|saco|unidad|pieza|carga)|sin l[ií]mite|ilimitad\w|tant[oa]s como (?:quieran|puedan)", re.I), "La Ficha le pone un tope y lo convierte en un lote.", "Tope: un lote."),
    ("pago", "Pago o recompensa", re.compile(r"(?:recompensa|honorarios|pagar[aá]n?|paga|ofrece(?:r[aá])?n?|abonar[aá]n?)\b[^.]{0,90}?\d[\d.]*\s?(?:mo|monedas|dinares|piezas)|\d[\d.]*\s?(?:mo|monedas de oro|dinares)[^.]{0,40}(?:de recompensa|por (?:sus|vuestros) servicios|por el trabajo|por su ayuda)", re.I),
     "No da PX ni entra en los lotes.", "Se paga como dice la aventura, sin PX y sin contar como lote."),
    ("px", "PX escritos en la aventura", re.compile(r"\b\d[\d.]*\s?(?:PX|puntos de experiencia)\b", re.I), "Solo valen los PX de las criaturas, los lotes y los hitos.", "No se aplican."),
    ("maldito", "Artefacto u objeto maldito", re.compile(r"\bartefacto\b|\bmaldit[oa]s?\b[^.]{0,40}\b(?:espada|anillo|arma|objeto|daga|amuleto|libro)|\b(?:espada|anillo|arma|objeto|daga|amuleto|corona|espad[oó]n)\b[^.]{0,30}\bmaldit[oa]", re.I), "No se reparte: queda en la historia.", "No se reparte."),
    ("revive", "Vuelta a la vida dentro de la aventura", re.compile(r"\bresucit\w+|devolver\w* (?:a )?la vida|revivi\w+ a", re.I), "En la liga solo se vuelve a la vida por las vías del reglamento.", "No resucita a ningún héroe."),
]


def _frase(t, m):
    a = max(t.rfind(". ", 0, m.start()), t.rfind("? ", 0, m.start()), t.rfind("! ", 0, m.start()))
    b = t.find(". ", m.end())
    s = t[a + 2 if a >= 0 else 0:b + 1 if b >= 0 else len(t)].strip()
    if len(s) > 330:
        i = max(0, m.start() - (a + 2 if a >= 0 else 0) - 140); s = ("…" if i else "") + s[i:i + 320].strip() + "…"
    return s


def ambiguedades(secs, crs, pr, diseno, P=SERIE):
    out, vistos, por = [], set(), {}
    def pon(tipo, titulo, pag, donde, texto, regla, decision, tope=14):
        k = (tipo, norm(texto)[:90])
        if k in vistos or por.get(tipo, 0) >= tope or P.get("b_" + tipo) is False:
            return
        vistos.add(k); por[tipo] = por.get(tipo, 0) + 1
        out.append({"id": f"a{len(out) + 1}", "tipo": tipo, "titulo": titulo, "pag": pag, "donde": donde, "texto": texto, "regla": regla, "decision": decision, "hecha": False})
    for s in secs:
        for pag, t in s["textos"]:
            for tipo, titulo, rx, regla, dec in AMBIGUEDADES:
                for m in list(rx.finditer(t))[:2]:
                    fr = _frase(t, m)
                    if tipo == "azar" and re.search(r"habilidad|esconderse|abrir cerraduras|escuchar ruidos|resistencia m[aá]gica", fr, re.I):
                        continue
                    if tipo == "px" and re.match(r"(?i)^\W*(?:CA|DG|clase de armadura)", t):
                        continue
                    if tipo == "azar" and re.search(r"caer|da[ñn]o|salvaci|sorpren|abrir|detect|encontrar[aá]n|trampa|impact|hallar|descubr", fr, re.I):
                        pon("tirada", "Tirada durante la partida", pag, s["titulo"], fr, "Se mantiene la tirada: es azar de juego, no de preparación.", "Se tira en la mesa, como dice la aventura.")
                        continue
                    pon(tipo, titulo, pag, s["titulo"], fr, regla, dec)
    porid = {c["actor"]: c for c in crs}
    for s in secs:                                    # el texto y el bloque no dan el mismo número
        txt = " ".join(t for _, t in s["textos"])
        for i in s["actores"]:
            c = porid.get(i)
            if not c:
                continue
            n = _numero_en_texto(c["nombre"], txt)
            if c["numero"] and n and n != c["numero"] and sum(1 for x in secs if i in x["actores"]) == 1:
                pon("numero", "El texto y el bloque no coinciden", c["pag"], s["titulo"], f"El texto habla de {n} y el bloque de «{c['nombre']}» pone {c['numero']}.", "Manda el bloque de estadísticas, salvo errata publicada.", f"Son {c['numero']}.")
    for c in crs:
        if c["peligros"]:
            pon("peligro", "Enemigo muy peligroso", c["pag"], c["nombre"], f"{c['nombre']}: {', '.join(c['peligros'])}.", "Debe poder evitarse, y la letalidad declarada es alta.", "Se puede evitar: queda como contenido opcional.")
        if (c["dg"] or 0) > diseno + P["dg_exceso"]:
            pon("poderoso", f"Más DG que el nivel de diseño + {P['dg_exceso']}", c["pag"], c["nombre"], f"{c['nombre']} tiene {c['dg']} DG y el nivel de diseño es {diseno}.", "Si es un enemigo único, no puede ser obligatorio para un hito primario.", "Ningún hito primario obliga a enfrentarse a él.")
    todo = " ".join([t for s in secs for _, t in s["textos"]] + [c["vt"] for c in crs])
    for mon, vale in lp.monedas(P).items():
        if re.search(rf"\d\s+(?:{_plural(mon)})\b", todo, re.I) or any(norm(mon) == norm(k) for t in pr.get("tesoros", []) for k in (t.get("monedas") or {})):
            pon("moneda", "Moneda distinta de las mo", None, "Toda la aventura", f"La aventura cuenta dinero en otra moneda: {mon}.", "La Ficha escribe todo el tesoro en mo.", f"1 {mon} vale {f'{vale:g}'.replace('.', ',')} mo.")
    orden = {"moneda": 0, "numero": 1, "poderoso": 2, "peligro": 3}
    out.sort(key=lambda a: (a["pag"] or 0, orden.get(a["tipo"], 9)))
    return out


def _plural(mon):
    return re.escape(mon) + ("(?:s)?" if mon[-1:] in "aeiouáéíóú" else "(?:es)?")


def _valor(t, rama, P=SERIE):
    """Valor en mo de un texto de tesoro (VT). En Crónicas, un número suelto de 1 a 20 es el índice de la tabla."""
    t = str(t or "").strip()
    if not t or re.fullmatch(r"(?i)(ninguno|nada|no|—|-|0|n/?a|especial)\.?\**", t):
        return 0
    if rama == "cronicas" and re.fullmatch(r"\d{1,2}", t) and 1 <= int(t) <= 20:
        return TESORO_CRONICAS[int(t) - 1]
    if re.fullmatch(r"[\d.]+\**", t):
        return int(re.sub(r"\D", "", t) or 0)
    return int(_en_mo(t, P)[0])


def _en_mo(t, P):
    """(valor en mo, monedas, objetos) de una frase, con el cambio de moneda de los parámetros."""
    from .enriquecer import tesoro_de_frase, valor_tesoro, OTRAS_MONEDAS
    mon, objs, _ = tesoro_de_frase(t); cambio = {norm(k): v for k, v in lp.monedas(P).items()}
    otras = {k: v for k, v in mon.items() if k in OTRAS_MONEDAS}
    v = valor_tesoro({k: x for k, x in mon.items() if k not in otras}, objs)
    return v + sum((x if isinstance(x, (int, float)) else 0) * cambio.get(norm(k), OTRAS_MONEDAS[k]) for k, x in otras.items()), mon, objs


PAGO = re.compile(r"recompensa|ofrece|pagar|paga\b|a cambio|cuesta|precio|en su tienda|se vende|vender|compra|o menos\b|negocia|regate", re.I)
OCULTO = re.compile(r"secret|ocult|escondid|cripta|trampa|falso fondo|tapiad|sellad|losa", re.I)


def paginas_de(usados, todas, ultima=None):
    """«4-9, 12»: las páginas que ocupan los apartados elegidos."""
    ps = set(); orden = [s for s in todas if s["pag"]]
    for s in usados:
        if s["pag"]:
            sig = next((x["pag"] for x in orden[orden.index(s) + 1:] if x["pag"] > s["pag"]), None) if s in orden else None
            fin = max([p for p, _ in s["textos"] if p] + [s["pag"]]); ps |= set(range(s["pag"], max(s["pag"], min(fin, sig or fin)) + 1))
    out = []
    for p in sorted(ps):
        if out and p == out[-1][1] + 1:
            out[-1][1] = p
        else:
            out.append([p, p])
    return ", ".join(f"{a}" if a == b else f"{a}-{b}" for a, b in out)


def no_se_juega(secs, quitadas=()):
    """→ función que dice si un sitio (título de apartado) queda fuera: reglas, personajes de ejemplo o apartados quitados del alcance."""
    dentro = {norm(s["titulo"]) for s in secs if s["uso"] not in ("reglas", "pregen")}
    mal = ({norm(s["titulo"]) for s in secs if s["uso"] in ("reglas", "pregen")} | {norm(s["titulo"]) for s in quitadas}) - dentro
    return lambda t: norm(t or "") in mal or bool(t and norm(t) not in dentro and (ll.REGLAS.search(ll.limpio(t)) or SALTAR.search(t) or re.fullmatch(r"(?i)sobre", ll.limpio(t))))


def tesoros(pr, secs, crs, rama, P=SERIE, quitadas=()):
    """Inventario: [{donde, pag, que, mo, vt, oculto, magico}] sin pagos ni precios."""
    out = []; fuera = no_se_juega(secs, quitadas)
    for t in pr.get("tesoros", []):
        if t.get("origen") == "ficha" or t.get("incluir") is False:
            continue
        fr = t.get("frase") or ""
        if fuera(t.get("seccion")):
            continue
        if PAGO.search(fr) or t.get("pago"):
            continue
        from .enriquecer import OTRAS_MONEDAS
        mo = int(_en_mo(fr, P)[0]) if set(t.get("monedas") or {}) & set(OTRAS_MONEDAS) else int(t.get("valor_mo") or 0)
        que = [f"{o['cantidad']} {o['que'][:1].lower()}{o['que'][1:]}" if (o.get("cantidad") or 1) != 1 else o["que"] for o in t.get("objetos") or [] if o.get("valor") or o.get("tipo") in ("gema", "joya", "arte")]
        if t.get("monedas"):
            que.append(", ".join(f"{v} monedas de {k}" if k in ("oro", "plata", "cobre", "electro", "platino") else f"{v} {k}{'' if v == 1 else 'es' if k[-1] not in 'aeiou' else 's'}" for k, v in t["monedas"].items()))
        if not (que or mo):
            continue
        out.append({"donde": sin_clave(t.get("seccion") or "") or "Sin lugar", "pag": t.get("pag"), "que": ", ".join(que)[:160] or "tesoro", "mo": mo, "vt": False, "oculto": bool(OCULTO.search(fr))})
    for c in crs:
        v = _valor(c["vt"], rama, P)
        if v:
            n = c["numero"] or 1; sec = next((s for s in secs if c["actor"] in s["actores"] and not s["apendice"]), None)
            sitio = sin_clave(sec["titulo"]) if sec else ""
            out.append({"donde": sitio if sitio and norm(sitio) != norm(c["nombre"]) else c["nombre"], "pag": c["pag"], "que": ("lo que hay en la guarida: " if sin_mente(c) else "lo que llevan encima " if n > 1 else "lo que lleva encima ") + c["nombre"] + (f" ({n} × {mil(v)} mo)" if n > 1 else ""), "mo": v * n, "vt": True, "oculto": False, "criatura": c["id"]})
    return sorted(out, key=lambda x: (x["pag"] or 0))


def piezas(pr, secs, inv):
    """Piezas que sirven de hito: una sola, con sitio conocido y que se reconoce al verla. De más a menos valiosa."""
    sitios = {(norm(x["donde"]), x["pag"]) for x in inv if not x["vt"]}; l = []
    for t in pr.get("tesoros", []):
        d = sin_clave(t.get("seccion") or "")
        if t.get("incluir") is False or (norm(d), t.get("pag")) not in sitios:
            continue
        for o in t.get("objetos") or []:
            q = (o.get("que") or "").strip()
            if (o.get("cantidad") or 1) == 1 and o.get("tipo") in ("joya", "arte", "magico") and 8 < len(q) < 60 and not re.search(r"(?i)\d|,|;|^(?:si|adem[aá]s|otr[oa]s?|que|una?|varios|algun\w*|cada|todo\w*)\b|poci[oó]n|pergamino|varita|personaje", q):
                art = "las" if re.match(r"(?i)\w+as\b", q) else "los" if re.match(r"(?i)\w+[oe]s\b", q) else "la" if ll._genero(q.split(" ")[0]) == "f" else "el"
                l.append({"que": f"{art} {q[0].lower()}{q[1:]}", "donde": d, "pag": t.get("pag"), "mo": o.get("valor") or 0})
    return sorted(l, key=lambda x: -x["mo"])[:2]


def errantes(pr, secs, P=SERIE, cuantos=3):
    """La guía pide tirar los encuentros errantes al preparar la ficha y dejarlos en una secuencia fija: se tiran aquí, siempre igual para la misma aventura."""
    r = random.Random(norm(pr.get("titulo") or "") + "errantes"); pags = {p for s in secs for p, _ in s["textos"]}
    for t in pr.get("tablas", []):
        if t.get("incluir") is False or not re.search(r"(?i)encuentros?\b.*\b(?:aleatori|errant|al azar)|(?:monstruos?|criaturas?) errantes|^encuentros\b", t.get("nombre") or "") or (pags and t.get("pag") and t["pag"] not in pags):
            continue
        filas = [f for f in t.get("filas") or [] if re.search(r"[a-záéíóúñ]{4}", f.get("texto") or "") and not re.match(r"(?i)\W*(?:nada|ning[uú]n|sin encuentro|no (?:hay|se produce|ocurre)|tira|[a-záéíóúñ)\d-]+[):]|[a-záéíóúñ]+ [a-záéíóúñ]+ [^(]*\))", f["texto"])]
        if len(filas) < 3 or len(filas) < 0.6 * len(t["filas"]):
            continue
        out = []
        for f in r.sample(filas, min(cuantos, len(filas))):
            x = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", f["texto"])).strip(" .")
            def tira(m):
                n, c, k = int(m.group(1) or 1), int(m.group(2)), int(m.group(3) or 0)
                return str(sum(r.randint(1, c) for _ in range(n)) + k) if 1 <= n <= 20 and 1 < c <= 100 else m.group(0)
            out.append(re.sub(r"(\d*)[dD](\d+)(?:\s*\+\s*(\d+))?(?![\w+])", tira, x)[:90])
        return "\n".join(f"{x} (tabla de la pág. {t['pag']})" if t.get("pag") else x for x in out)
    return ""


def _sueltas(que, n):
    """Reparte lo que hay en un sitio entre `n` lotes: cada pieza, a uno. Si no hay piezas para todos, None."""
    l = [y.strip() for x in que for y in (re.split(r",\s+(?=[a-záéíóúñ\d])(?![^(]*\))", x) if not x.startswith("lo que ") else [x]) if y.strip()]
    return [l[i * len(l) // n:(i + 1) * len(l) // n] for i in range(n)] if len(l) >= n else None


def lotes(inv, pre, P=SERIE):
    """Agrupa el inventario en lotes: por lugar, uniendo los pequeños vecinos o partiendo los grandes; los escondidos van a los excepcionales."""
    g = []; NL = P["lotes"]; NN = NL - min(P["lotes_excepcionales"], NL)
    for t in inv:
        if t["mo"] <= 0:
            continue
        if g and g[-1]["donde"] == t["donde"]:
            g[-1]["mo"] += t["mo"]; g[-1]["que"].append(t["que"]); g[-1]["oculto"] |= t["oculto"]; g[-1]["vt"] &= t["vt"]
        else:
            g.append({"donde": t["donde"], "pag": t["pag"], "que": [t["que"]], "mo": t["mo"], "oculto": t["oculto"], "vt": t["vt"]})
    total = sum(x["mo"] for x in g)
    while len(g) > max(1, NL // 2) and min(x["mo"] for x in g) < total * 0.01:      # las migajas se unen a su vecino
        k = min(range(len(g)), key=lambda i: g[i]["mo"]); j = k - 1 if k and (k == len(g) - 1 or g[k - 1]["mo"] < g[k + 1]["mo"]) else k + 1
        a, b = g[min(j, k)], g.pop(max(j, k))
        if norm(b["donde"]) not in norm(a["donde"]):
            a["donde"] += " y " + b["donde"]
        a["que"] += b["que"]; a["mo"] += b["mo"]; a["oculto"] |= b["oculto"]
    while len(g) > NL:
        k = min(range(len(g) - 1), key=lambda i: (g[i]["mo"] + g[i + 1]["mo"]) * (1 if g[i]["oculto"] == g[i + 1]["oculto"] else 3))
        a, b = g[k], g.pop(k + 1)
        if b["donde"] not in a["donde"]:
            a["donde"] += " y " + b["donde"]
        a["que"] += b["que"]; a["mo"] += b["mo"]; a["oculto"] |= b["oculto"]
    while len(g) < NL:                                # se parten los grandes, pero no en más de tres: el resto lo coloca una persona
        k = max((i for i in range(len(g)) if g[i].get("partes", 1) < 3 and g[i]["mo"] / (g[i].get("partes", 1) + 1) > max(1, total * 0.03)), key=lambda i: g[i]["mo"] / g[i].get("partes", 1), default=None)
        if k is None:
            break
        g[k]["partes"] = g[k].get("partes", 1) + 1
        if len(g) + sum(x.get("partes", 1) - 1 for x in g) >= NL:
            break
    for x in g:
        x["_que"] = _sueltas(x["que"], x["partes"]) if x.get("partes", 1) > 1 else None
    g = [{**x, "que": x["_que"][i] if x["_que"] else list(x["que"]), "mo": x["mo"] // x.get("partes", 1) + (x["mo"] % x.get("partes", 1) if i == 0 else 0)} for x in g for i in range(x.get("partes", 1))]
    media = sum(x["mo"] for x in g) // max(1, len(g)) or max(1, pre["tesoro"] // NL)
    while len(g) < NL:
        g.append({"donde": "…", "pag": None, "que": ["tesoro por colocar"], "mo": media, "oculto": False, "nuevo": True})
    for x in g:                                       # un lote que reúne muchos sitios: se nombran los primeros
        l = x["donde"].split(" y ")
        if len(l) > 4 and len(x["donde"]) > 90:
            x["donde"] = f"{', '.join(l[:3])} y otros {len(l) - 3} lugares"
    # partes iguales del mismo sitio: numeradas
    cuenta = {}
    for x in g:
        cuenta[x["donde"]] = cuenta.get(x["donde"], 0) + 1
    vis = {}
    for x in g:
        if cuenta[x["donde"]] > 1 and x["donde"] != "…":
            d = x["donde"]; vis[d] = vis.get(d, 0) + 1; x["donde"] = f"{d} ({vis[d]}.ª parte)"
    exc = sorted(range(NL), key=lambda i: (not g[i]["oculto"], not g[i].get("nuevo"), g[i].get("vt", False), -g[i]["mo"]))[:NL - NN]
    orden = [g[i] for i in range(NL) if i not in exc] + [g[i] for i in sorted(exc)]
    val = ajustar_lotes([x["mo"] for x in orden], pre["tesoro"], P=P)
    return [{"id": f"L{k + 1}", "tipo": "normal" if k < NN else "excepcional", "ubicacion": x["donde"], "contenido": "; ".join(dict.fromkeys(x["que"]))[:240], "mo": v, "mo_original": 0 if x.get("nuevo") else x["mo"], "pag": x["pag"],
             "condicion": "En poder de un héroe vivo o revivido al final de la aventura", "ruta": k < NN, "reubicable": "", "prop": True} for k, (x, v) in enumerate(zip(orden, val))]


def fuerza(enc, ids, nivel, P=SERIE):
    """Dificultad estimada de un encuentro frente al grupo de diseño (None si no tiene criaturas)."""
    l = [(int(q.get("n") or 1), ids[q["id"]].get("dg") or 0, bool(ids[q["id"]].get("peligros"))) for q in enc if q["id"] in ids]
    return ll.fuerza(l, nivel, P["heroes"]) if l else None


def candidatos(secs, crs):
    """Un encuentro posible por cada apartado con criaturas: [{s, q: [{id, n}]}]. Las fichas de un apéndice van al apartado que más las nombra."""
    por = {c["actor"]: c for c in crs if c.get("actor") is not None}
    veces = {i: sum(1 for s in secs if i in s["actores"]) for i in por}
    for s in secs:
        s["_n"] = norm(" ".join(t for _, t in s["textos"])); s["_t"] = norm(s["titulo"])
    def cuantos(c, txt):      # una ficha que sale en varios sitios no dice cuántos hay en cada uno: manda el texto. De alguien con nombre solo hay uno
        if c.get("pnj"):
            return c["numero"] or 1
        n = _numero_en_texto(c["nombre"], txt)
        return (n or c["numero"] or 1) if veces.get(c["actor"], 0) > 1 else (c["numero"] or n or 1)
    cand, usados = [], set()
    for s in secs:
        l = [por[i] for i in s["actores"] if i in por]
        if not l or s["apendice"] or s["uso"] != "juego":
            continue
        txt = " ".join(t for _, t in s["textos"]); q = []
        for c in l:
            if any(x["id"] == c["id"] for x in q):
                continue
            q.append({"id": c["id"], "n": s["numeros"].get(c["actor"]) or cuantos(c, txt), "_en": s["donde"].get(c["actor"], 0)}); usados.add(c["actor"])
        tandas = [[]]                                  # un apartado largo con muchas fichas cuenta varios encuentros seguidos
        for x in q:
            if len(q) > 3 and tandas[-1] and x["_en"] - tandas[-1][-1]["_en"] > 700:
                tandas.append([])
            tandas[-1].append(x)
        cand += [{"s": s, "q": [{k: v for k, v in x.items() if k != "_en"} for x in t]} for t in tandas]
    jug = [x for x in secs if not x["apendice"] and x["uso"] == "juego"]
    for s in secs:
        if not s["apendice"] and s["uso"] == "juego":
            continue
        for i in s["actores"]:
            c = por.get(i)
            if not c or i in usados:
                continue
            raiz = _singular(c["nombre"]); rx = re.compile(rf"\b{re.escape(raiz)}")
            def peso(x):
                n = len(rx.findall(x["_n"]))
                return n * (1000 / (1000 + len(x["_n"]))) ** 0.35 + 3 * bool(rx.search(x["_t"])) + (0.5 if x["clave"] and n else 0)
            mejor = max(jug, key=peso, default=None)
            if not mejor or not raiz or not peso(mejor):
                continue
            usados.add(i); n = cuantos(c, " ".join(t for _, t in mejor["textos"]))
            e = next((x for x in cand if x["s"] is mejor), None)
            if e:
                e["q"].append({"id": c["id"], "n": n})
            else:
                cand.append({"s": mejor, "q": [{"id": c["id"], "n": n}]})
    return cand


def encuentros(secs, crs, pre, P=SERIE):
    """→ (encuentros clave, opcionales). Entre los apartados con enemigos se eligen los que más pesan en la historia, repartidos por la aventura
    y a la medida del grupo; si no llegan al mínimo, se completa con trampas."""
    diseno = pre["nivel_diseno"]; mn, mx = P["encuentros_min"], max(P["encuentros_min"], P["encuentros_max"])
    cand = candidatos(secs, crs); ids = {c["id"]: c for c in crs}; orden = {id(s): k for k, s in enumerate(secs)}; ns = max(1, len(secs) - 1)
    todo = " ".join(s["_n"] for s in secs)
    host = {c["id"]: ll.hostil(c, todo) for c in crs}; men = {c["id"]: ll.menciones(c["nombre"], todo) for c in crs}; mxm = max(list(men.values()) + [1])
    for e in cand:
        e["f"] = fuerza(e["q"], ids, diseno, P)
        peor = [q for q in e["q"] if (ids[q["id"]]["dg"] or 0) > diseno + P["dg_imposible"] or (ids[q["id"]]["peligros"] and (ids[q["id"]]["dg"] or 0) > diseno)]
        e["motivo"] = "Demasiado peligroso para el nivel de diseño" if peor else "Son demasiados para el nivel de diseño" if e["f"]["clave"] == "desmedida" else None
        if not any(host[q["id"]] for q in e["q"]):
            e["motivo"] = e["motivo"] or "No parecen enemigos: comprueba si hay algo que superar"; e["amigos"] = True
        x = e["f"]["x"]
        e["nota"] = (min(1, x / 0.4) if x <= 1.5 else 1.5 / x) + (0.3 if e["s"]["clave"] else 0) + 0.5 * max(men[q["id"]] for q in e["q"]) / mxm + (0.4 if any(ids[q["id"]]["pnj"] or ll.con_cargo(ids[q["id"]]["nombre"]) for q in e["q"] if host[q["id"]]) else 0) + 0.25 * orden[id(e["s"])] / ns
    opc = [e for e in cand if e["motivo"]]; cand = [e for e in cand if not e["motivo"]]
    elegidos = []
    while cand and len(elegidos) < mx:                 # de uno en uno: repetir capítulo o las mismas criaturas resta
        def vale(e):
            cap = sum(1 for x in elegidos if x["s"]["cap"] == e["s"]["cap"]); rep = sum(1 for x in elegidos if {q["id"] for q in x["q"]} & {q["id"] for q in e["q"]})
            return e["nota"] * 0.93 ** cap * 0.75 ** rep
        m = max(cand, key=vale)
        if len(elegidos) >= max(mn, (mn + mx) // 2) and vale(m) < 0.45:
            break
        elegidos.append(m); cand.remove(m)
    for e in cand:
        e["motivo"] = f"No cabe entre los {mx} encuentros clave" if len(elegidos) >= mx else "Pesa poco en la aventura"
    opc += cand; cand = elegidos
    if len(cand) < (mn + mx) // 2:
        for s in secs:
            if len(cand) >= (mn + mx) // 2:
                break
            t = " ".join(x for _, x in s["textos"])
            if not s["apendice"] and s["uso"] == "juego" and (s["clave"] or ll.es_lugar(s["titulo"]) or re.search(r"(?i)trampa|acertijo", s["titulo"])) and re.search(r"\btrampa|acertijo|cerradura m[aá]gica|foso|dardos", t, re.I) and not any(e["s"] is s for e in cand + opc):
                cand.append({"s": s, "q": [], "trampa": True})
    if len(cand) < mn and opc:                         # sin alternativas: los menos malos vuelven a la lista
        opc.sort(key=lambda e: (bool(e.get("amigos")), e["f"]["x"]))
        while len(cand) < mn and opc and not opc[0].get("amigos"):
            cand.append(opc.pop(0))
    cand.sort(key=lambda e: orden[id(e["s"])])
    def nombre(e):
        nom = sin_clave(e["s"]["titulo"]); q = ", ".join(ids[x["id"]]["nombre"] for x in e["q"][:3])
        return (f"{nom}: {q}" if q and norm(q) != norm(nom) and nom else nom or q)[:110]
    out = []
    for k, e in enumerate(cand):
        t = bool(e.get("trampa"))
        out.append({"id": f"E{k + 1}", "nombre": nombre(e), "zona": e["s"]["clave"] or "", "pag": e["s"]["pag"], "pg": 0, "criaturas": e["q"], "superado": list(P["superado_trampa" if t else "superado"]),
                    "no_supera": list(P["no_supera_trampa" if t else "no_supera"]), "bloquea": False, "formas": "", "obligatorio": False, "escalado": {}, "notas": "", "prop": True})
    while len(out) < mn:
        out.append({"id": f"E{len(out) + 1}", "nombre": "…", "zona": "", "pag": None, "pg": 0, "criaturas": [], "superado": list(P["superado"]), "no_supera": list(P["no_supera"]), "bloquea": False, "formas": "", "obligatorio": False, "escalado": {}, "notas": "", "prop": True})
    pesos = repartir([math.pow(sum((ids[q["id"]]["px"] or 0) * q["n"] for q in e["criaturas"]), 1 / 3) for e in out], P["pg_encuentros"], P["peso_min"])
    for e, p in zip(out, pesos):
        e["pg"] = p
    return out, [{"nombre": nombre(e), "pag": e["s"]["pag"], "criaturas": e["q"], "motivo": e["motivo"]} for e in sorted(opc, key=lambda e: orden[id(e["s"])])]


def repartir(pesos, total, minimo):
    """Reparte `total` en enteros proporcionales a los pesos, con un mínimo para cada uno (restos mayores)."""
    n = len(pesos)
    if not n:
        return []
    libre = total - minimo * n; s = sum(pesos)
    if libre < 0:
        return [total // n + (1 if i < total % n else 0) for i in range(n)]
    cuota = [libre * (p / s if s else 1 / n) for p in pesos]
    r = [math.floor(c) for c in cuota]
    for i in sorted(range(n), key=lambda i: r[i] - cuota[i])[:libre - sum(r)]:
        r[i] += 1
    return [minimo + x for x in r]


def antagonista(encs, crs, secs, diseno, P=SERIE, objetivos=(), titulo=""):
    """El enemigo que mejor encaja como hito principal: nombrado a menudo, con cargo, hacia el final y al alcance del grupo. → (criatura, cuántos)"""
    ids = {c["id"]: c for c in crs}; todo = " ".join(norm(" ".join(t for _, t in s["textos"])) for s in secs); n = max(1, len(encs) - 1)
    met = norm(" ".join(m["enunciado"] for m in objetivos if m["tipo"] == "amenaza"))
    l = [(ids[q["id"]], q["n"], k / n) for k, e in enumerate(encs) for q in e["criaturas"] if q["id"] in ids]
    l = [x for x in l if not re.match(r"(?:localizacion|objetos?\b|encuentros?\b|trampas?\b|normales|negro$|nombres?\b|tabla)", norm(x[0]["nombre"]))]      # un título leído como ficha
    l = [x for x in l if not sin_mente(x[0]) and ll.hostil(x[0], todo)] or [x for x in l if ll.hostil(x[0], todo)] or l
    if not l:
        return None, 1
    mx = max([ll.menciones(c["nombre"], todo) for c, _, _ in l] + [1])
    tit = norm(titulo)
    def nota(x):
        c, cu, pos = x; dg = c["dg"] or 0; corto = norm(ll.nombre_corto(c["nombre"]))
        return min(1, dg / (diseno + 2)) + 1.1 * ll.menciones(c["nombre"], todo) / mx + 0.6 * pos + 0.7 * ll.con_cargo(c["nombre"]) + 0.5 * bool(c["pnj"]) + 0.8 * bool(corto and corto in met) + 1.2 * bool(len(corto) > 3 and corto.split(" ")[0] in tit.split(" ")) - 1.1 * (cu > 1 or ll.es_plural(c["nombre"])) - 1.5 * (cu == 1 and dg > diseno + P["dg_exceso"])
    c, cu, _ = max(l, key=nota)
    return c, cu


def hitos(encs, crs, secs, diseno, P=SERIE, objetivos=None, titulo="", piezas=()):
    ids = {c["id"]: c for c in crs}; objetivos = ll.metas(secs) if objetivos is None else objetivos
    fuerte = lambda c: (c["dg"] or 0, c["pg"])  # noqa: E731
    for e in encs:                                     # el jefe de cada encuentro es el que cambia con la dificultad
        l = [ids[q["id"]] for q in e["criaturas"] if q["n"] == 1]
        if l and max(l, key=fuerte)["dg"] >= diseno:
            max(l, key=fuerte)["jefe"] = True
    # el hito principal no puede obligar a enfrentarse a un enemigo único con más DG que el nivel de diseño + 2
    jefe, cu = antagonista(encs, crs, secs, diseno, P, objetivos, titulo)
    def h(i, tipo, pg, t, m, p="", z=False, pag=None): return {"id": i, "tipo": tipo, "pg": pg, "enunciado": t, "momento": m, "parcial": p, "zona_asegurada": z, "prop": True, **({"pag": pag} if pag else {})}
    np_ = min(max(3, P["primarios_min"]), P["primarios_max"]); ns = min(max(2, P["secundarios_min"]), P["secundarios_max"]) if P["pg_secundarios"] else 0; m = P["primarios_multiplo"]
    pp = [x * m for x in repartir([2] + [1] * (np_ - 1), P["pg_primarios"] // m, 1)]; ps = repartir([1] * ns, P["pg_secundarios"], P["peso_min"])
    if jefe:
        nj, plu = ll.sujeto(jefe, cu, ll.es_propio(jefe["nombre"], secs)); fem = nj.startswith(("La ", "Las ")) or (not nj.startswith(("El ", "Los ")) and ll._genero(nj.split(" ")[0]) == "f"); f_ = ("as" if fem else "os") if plu else ("a" if fem else "o")
        principal = (f"{nj} {'dejan' if plu else 'deja'} de ser una amenaza: muert{f_}, capturad{f_}, expulsad{f_} o con pacto vigente", "inmediato", jefe.get("pag"))
    else:
        principal = ("…", "inmediato", None)
    raiz = [w for w in norm(ll.nombre_corto(jefe["nombre"])).split(" ") if len(w) > 3] if jefe else []; nombres = {_singular(c["nombre"]) for c in crs}
    libres = [x for x in objetivos if not (x["tipo"] == "amenaza" and any(w in norm(x["enunciado"]) for w in raiz)) and not (x["tipo"] == "objeto" and _singular(x["enunciado"][14:-12]) in nombres)]
    def meta(x): return (x["enunciado"], "final" if x["tipo"] in ("objeto", "rescate", "proteger", "entrega") else "inmediato", x["pag"])
    salas = [s for s in secs if s["clave"] and ll.es_lugar(sin_clave(s["titulo"])) and not s["apendice"] and s["uso"] == "juego" and not re.search(r"secret|opcional|\bver\b", norm(s["titulo"]))]
    lugar = (f"El grupo ha llegado a «{sin_clave(salas[-1]['titulo'])}»", "inmediato", salas[-1]["pag"]) if salas else None
    claros = [x for x in libres if x["peso"] >= 2]
    segundo = meta(claros.pop(0)) if claros and (claros[0]["peso"] >= 2.5 or not lugar) else lugar or ("…", "inmediato", None)
    vuelta = ("Al menos un héroe vuelve al punto de partida e informa a quien les hizo el encargo", "final", None)
    prim = [principal, segundo, vuelta]
    if np_ > 3:
        prim.append(lugar if lugar and segundo is not lugar else meta(claros.pop(0)) if claros else ("…", "final", None))
    sec = [meta(x) for x in claros[:ns]]
    if len(sec) < ns and lugar and lugar not in prim:
        sec.append(lugar)
    for x in piezas:                                   # lo que se puede comprobar sin discusión: tener una pieza con nombre propio o de mucho valor
        if len(sec) < ns:
            sec.append((f"El grupo tiene en su poder {x['que']} («{x['donde']}»)", "final", x["pag"]))
    medio = [s for s in salas[:-1] if not any(e["pag"] == s["pag"] and e["zona"] == (s["clave"] or "") for e in encs)]
    if len(sec) < ns and len(medio) > 2:
        s = medio[len(medio) * 2 // 3]; sec.append((f"El grupo ha explorado «{sin_clave(s['titulo'])}»", "inmediato", s["pag"]))
    out = [h(f"P{k + 1}", "primario", v, *(prim[k][:2] if k < len(prim) else ("…", "final")), pag=prim[k][2] if k < len(prim) else None) for k, v in enumerate(pp)]
    return out + [h(f"S{k + 1}", "secundario", v, *(sec[k][:2] if k < len(sec) else ("…", "inmediato" if k % 2 == 0 else "final")), pag=sec[k][2] if k < len(sec) else None) for k, v in enumerate(ps)]


def magicos(pr, secs, solo=False):
    """Objetos mágicos con el sitio donde salen. `solo`: únicamente los que aparecen en los apartados dados."""
    out, vis = [], set()
    for o in pr.get("objetos", []):
        d = o.get("doc") or {}
        s = d.get("system") or {}
        txt = f"{d.get('name', '')} {re.sub('<[^>]+>', ' ', str(s.get('description') or ''))}"
        if o.get("incluir") is False or not re.search(r"\+\d|m[aá]gic|poci[oó]n|pergamino|varita|encantad|artefacto|maldit", txt, re.I):
            continue
        n = d.get("name") or ""
        if norm(n) in vis:
            continue
        vis.add(norm(n)); mal = bool(re.search(r"maldit|artefacto", txt, re.I)); r = _singular(n)
        s_ = next((x for x in secs if r and r in norm(" ".join(t for _, t in x["textos"]))), None)
        if solo and not s_:
            continue
        out.append({"nombre": n, "donde": sin_clave(s_["titulo"]) if s_ else "", "pag": o.get("pag") or (s_["pag"] if s_ else None), "consumible": bool(re.search(r"poci[oó]n|pergamino", n, re.I)), "reparto": not mal, "nota": "Maldito o artefacto: queda en la historia" if mal else ""})
    return out[:40]


# No hablan ni pactan: muertos sin voluntad, cosas animadas, plantas, limos y animales. Con palabra entera: «rata» no es «pirata» ni «oso», «ruidoso».
SIN_MENTE = re.compile(r"\b(?:zombi\w*|esquelet\w*|necrofag\w*|ghul\w*|gul(?:es)?|lodos?|cienos?|legamos?|jaleas?|limos?|pudin|gelatin\w+|golems?|automata\w*|animad[oa]s?|estatuas?|enjambre|bandada|banco de|"
                       r"osos?|lobos?|hienas?|ratas?|aranas?|viuda negra|tarantula|serpientes?|viboras?|cobras?|piton|gusanos?|larvas?|sanguijuelas?|babosas?|perros?|mastin\w*|gatos?|linces?|pumas?|panteras?|tigres?|leon(?:es)?|leopardos?|"
                       r"abejas?|avispas?|hormigas?|escarabajos?|insectos?|mosquitos?|estirges?|ciempies|escolopendras?|garrapatas?|escorpion(?:es)?|cangrejos?|pulpos?|calamar(?:es)?|tiburon(?:es)?|piranas?|anguilas?|cocodrilos?|lagartos?|sapos?|ranas?|tortugas?|murcielagos?|"
                       r"jabali(?:es)?|simios?|babuinos?|gorilas?|monos?|elefantes?|mamuts?|rinocerontes?|toros?|caballos?|gallos?|aguilas?|halcon(?:es)?|buitres?|cuervos?|moas?|\w+saurios?|\w+ceratops|velociraptor\w*|tiranosaurio|dinosaurios?|"
                       r"plantas?|hongos?|setas?|moho|liquen|enredaderas?|arbusto|broza|mimetos?|cocatri\w+|ankhegs?|bulette|monstruo corrosivo|trampas?|rastrillon\w*)\b")
HABLAN = re.compile(r"\bhombres?\b|licantrop|\bdios\b|\bsenor\b|\brey\b|\breina\b|lechuza sabia")


def sin_mente(c):
    """¿Es de las que no atienden a razones? Un PNJ solo si su nombre empieza por serlo («Zombi de Azgoz», no «Brok el Oso»)."""
    n = norm(c["nombre"]); m = SIN_MENTE.search(n)
    return bool(m) and not HABLAN.search(n) and (not c.get("pnj") or m.start() == 0)


def criterios(f, semilla, P=SERIE):
    """Diez o más preguntas previsibles, con las tiradas de preparación ya hechas."""
    r = random.Random(semilla); ids = {c["id"]: c for c in f["criaturas"]}; out = []
    def p(q, a): out.append({"pregunta": q, "respuesta": a, "prop": True})
    def reac(n): return "hostil" if n <= 5 else "desconfiada, espera a ver qué hace el grupo" if n <= 8 else "dispuesta a hablar"
    vistos = set()
    for e in f["encuentros"]:
        for q in e["criaturas"][:1]:
            c = ids.get(q["id"])
            if not c:
                continue
            if c["nombre"] in vistos:
                continue
            vistos.add(c["nombre"]); n = r.randint(1, 6) + r.randint(1, 6)
            if sin_mente(c):
                p(f"¿Se puede hablar con {c['nombre']} («{e['nombre']}»)?", "No. Reacciona por instinto o cumple órdenes: ataca si el grupo se acerca. Se puede evitar, distraer o encerrar."); continue
            if P["reacciones"]:
                p(f"¿Cómo reciben al grupo en «{e['nombre']}»?", f"La tirada de reacción ya está hecha: {n}, actitud {reac(n)}.")
    j = max((c for c in f["criaturas"] if c.get("jefe") and not sin_mente(c)), key=lambda c: (c["dg"], c["pg"]), default=None)
    if j:
        p(f"¿Se puede negociar con {j['nombre']}?", "Sí, si el grupo le ofrece algo que le interese. El pacto vale para el hito mientras siga vigente al acabar.")
    p("¿Qué tiempo hace y qué hora es al empezar?", r.choice(["Es por la mañana y está despejado.", "Es por la tarde y está nublado, sin lluvia.", "Es por la mañana y llovizna; no afecta a las tiradas."]))
    for x in P["criterios"]:
        a, _, b = x.partition("|")
        p(a.strip(), b.strip())
    return out


NOMBRES = {"Guerrero": "Aldara de Marvalar", "Clérigo": "Fray Tello", "Mago": "Isarn el Zurdo", "Ladrón": "Nuño Sombra", "Enano": "Brunda Yunquefirme", "Explorador": "Leire Vadolargo", "Asesino": "Velasco Nadie", "Bardo": "Oria la Cantora", "Bárbaro": "Garsea Ruinas",
           "Druida": "Munia de la Encina", "Elfo": "Ilvanel", "Elfo Oscuro": "Zhaerys", "Gnomo": "Pip Tuercarrota", "Halfling": "Colasín Buenpán", "Paladín": "Doña Sancha la Recta", "Semielfo": "Arén Doscaminos", "Semiorco": "Gorka Colmillo", "Caballero": "Froila de Robleda", "Ilusionista": "Mencía Espejos", "Místico": "Hermano Silo"}
_M, _C, _T = "cota de mallas", "armadura de cuero", "armadura de cuero tachonado"
EQUIPO = {"Guerrero": _M + ", escudo, espada larga, arco corto y 20 flechas", "Clérigo": _M + ", escudo, maza y símbolo sagrado", "Mago": "daga, bastón y libro de conjuros", "Ladrón": _C + ", espada corta, dagas y herramientas de ladrón", "Enano": _M + ", escudo y hacha de batalla",
          "Explorador": _T + ", espada larga, arco y 20 flechas", "Asesino": _C + ", espada corta y dagas", "Bardo": _C + ", espada corta y laúd", "Bárbaro": _C + ", escudo y hacha de batalla", "Druida": _C + ", bastón y hoz", "Elfo": _M + ", espada larga, arco largo, 20 flechas y libro de conjuros",
          "Elfo Oscuro": _M + ", espada corta y ballesta ligera con 20 virotes", "Gnomo": _C + ", maza y libro de conjuros", "Halfling": _C + ", escudo, espada corta y honda", "Paladín": _M + ", escudo, espada larga y símbolo sagrado", "Semielfo": _M + ", espada larga, arco y 20 flechas",
          "Semiorco": _T + ", escudo y espada larga", "Caballero": _M + ", escudo, espada larga y lanza", "Ilusionista": "daga, bastón y libro de conjuros", "Místico": "bastón y ropas de viaje"}
CARAC = ["fue", "des", "con", "int", "sab", "car"]
REPARTO = {"Guerrero": "fue con des sab car int", "Clérigo": "sab con fue car des int", "Mago": "int des con sab car fue", "Ladrón": "des con int car fue sab", "Enano": "fue con des sab int car", "Explorador": "fue des con sab int car"}


def reparto(rama, clase):
    """Orden en que recibe las características del arreglo fijo: primero la primaria de la clase."""
    if clase in REPARTO:
        return REPARTO[clase].split()
    pr = [c for c in re.findall(r"fue|des|con|int|sab|car", norm(str(clases()[rama][clase].get("primaria") or "")))]
    return list(dict.fromkeys(pr + ["con", "des", "fue", "sab", "int", "car"]))


def ca_heroe(rama, equipo, des):
    """CA sin magia, con las armaduras de cada manual. En la rama Clásica, cuanto más baja, mejor."""
    t = norm(equipo); a = 0
    for k, ame, crm in (("cota de mallas", 4, 5), ("cuero tachonado", 3, 3), ("armadura de cuero", 2, 2)):
        if k in t:
            a = ame if rama == "aventuras" else crm; break
    a += ("escudo" in t) + modificador(des)
    return 9 - a if rama == "aventuras" else 10 + a


def modificador(v):
    return 3 if v >= 18 else 2 if v >= 16 else 1 if v >= 13 else 0 if v >= 9 else -1


def pg_heroe(rama, clase, nivel, con):
    """4: máximo del dado a nivel 1; después, la mitad del dado más 1; más el modificador de CON por nivel."""
    c = clases()[rama].get(clase)
    if not c:
        return None
    mod, dado, tope = modificador(con), c["dado"], (c.get("fijo_desde") or 99) - 1
    dados = min(nivel, tope)
    return max(nivel, dado + (dados - 1) * (dado // 2 + 1) + mod * dados)


def pregenerados(rama, nivel, P=SERIE):
    out = []
    for cl in P["clases_" + rama]:
        d = clases()[rama].get(cl)
        if not d:
            continue
        car = dict(zip(reparto(rama, cl), [16, 14, 13, 12, 10, 9])); nv = min(nivel, len(d["ba"]) or nivel, d.get("max") or nivel); eq = EQUIPO.get(cl, "")
        sal = d["ts"][nv - 1] if d["ts"] and nv <= len(d["ts"]) else None
        con = [(k + 1, n) for k, n in enumerate(d["conjuros"][nv - 1]) if n] if d["conjuros"] and nv <= len(d["conjuros"]) else []
        out.append({"nombre": NOMBRES.get(cl, cl), "clase": cl, "nivel": nivel, "car": {k: car[k] for k in CARAC}, "pg": pg_heroe(rama, cl, nv, car["con"]), "ca": ca_heroe(rama, eq, car["des"]), "ba": d["ba"][nv - 1], "ts": " / ".join(map(str, sal)) if sal else f"Suma {nivel} a sus salvaciones; primaria: {str(d['primaria']).upper()}",
                    "conjuros": ", ".join(f"{n} de nivel {k}" for k, n in con), "equipo": eq, "prop": True})
    return out


def niveles_original(pr, codex=None):
    c = codex or {}
    if c.get("nivel_min"):
        return [int(c["nivel_min"]), int(c.get("nivel_max") or c["nivel_min"])]
    t = " ".join(_plano(b) for pg in pr.get("diario", [])[:3] for b in pg.get("bloques", [])[:60])
    m = re.search(r"nivel(?:es)?\s+(?:de\s+)?(\d{1,2})\s*(?:º|°|er)?\s*(?:a|al|-|–|y|o|hasta)\s*(?:nivel\s+)?(\d{1,2})|(\d{1,2})\s*(?:º|°)?\s*(?:a|al|-|–)\s*(\d{1,2})\s*(?:º|°)?\s*nivel", t, re.I)
    if m:
        a, b = sorted(int(x) for x in m.groups() if x); return [a, b] if 1 <= a and b <= 36 else []
    m = re.search(r"(?:personajes|aventureros|h[eé]roes|jugadores)[^.]{0,30}\bnivel(?:es)?\s+(\d{1,2})\b", t, re.I)
    if m and int(m.group(1)):
        return [int(m.group(1))] * 2
    # los personajes que trae la propia aventura dicen para qué nivel está pensada
    t = " ".join(_plano(b) for pg in _capitulos(pr) if ll.PREGEN.search(pg["nombre"]) for b in pg.get("bloques", []))
    l = [int(x) for x in re.findall(r"\bnivel\s+(\d{1,2})\b|\b(\d{1,2})\s*\.?[º°]\s*nivel", t) for x in x if x]
    return [max(set(l), key=l.count)] * 2 if len(l) >= 3 and max(set(l), key=l.count) else []


def rango_por_enemigos(cand, crs, P=SERIE):
    """Sin niveles publicados: el rango en el que más encuentros quedan ni regalados ni imposibles. None si no hay de dónde sacarlo."""
    ids = {c["id"]: c for c in crs}
    if len(cand) < 3:
        return None
    n = {r: sum(1 for e in cand if (fuerza(e["q"], ids, a + P["diseno_mas"], P) or {"x": 0})["clave"] in ("normal", "dura")) for r, (a, _) in RANGOS.items()}
    return max(n, key=lambda r: (n[r], -r)) if max(n.values()) else None


def rango_para(niv, P=SERIE):
    if not niv:
        return 1
    dis = {r: a + P["diseno_mas"] for r, (a, _) in RANGOS.items()}
    med = sum(niv) / 2
    return min(dis, key=lambda r: (not niv[0] <= dis[r] <= niv[1], abs(dis[r] - med)))


def crear(pr, ref=None, rama=None, rango=None, codex=None, parametros=None, crs=None, fuera=None):
    """Borrador completo de Ficha de Liga a partir de un proyecto extraído. `crs`: criaturas ya revisadas, para no volver a sacarlas del proyecto.
    `fuera`: identificadores de los apartados que no se juegan (el alcance)."""
    parametros = lp.solo_cambios(parametros); P = lp.completos(parametros)
    rama = rama or ("cronicas" if pr.get("juego") == "cronicas" else "aventuras")
    niv = niveles_original(pr, codex); todas = secciones(pr); fuera = [x for x in fuera or [] if any(s["id"] == x for s in todas)]
    if crs is None:                                    # los personajes de los jugadores que trae la aventura no son enemigos
        de_pj = {i for s in todas if s["uso"] == "pregen" for i in s["actores"]} - {i for s in todas if s["uso"] != "pregen" for i in s["actores"]}
        crs = [c for c in criaturas(pr, ref, rama) if c["actor"] not in de_pj]
    secs = en_alcance(todas, fuera)
    adivinado = not rango and not niv and rango_por_enemigos(candidatos(secs, crs), crs, P); rango = int(rango or adivinado or rango_para(niv, P)); pre = presupuesto(rama, rango, P)
    encs, opc = encuentros(secs, crs, pre, P)
    if any(e["nombre"] == "…" for e in encs):          # faltan encuentros: se buscan entre las criaturas que el texto cita sin ficha
        hay = {c["id"] for c in crs}; mas = [c for c in criaturas(pr, ref, rama, citadas=True) if c["id"] not in hay and _singular(c["nombre"]) not in {_singular(x["nombre"]) for x in crs}]
        mas = citar(pr, secs, mas)
        if mas:
            crs = crs + mas; encs, opc = encuentros(secs, crs, pre, P); usan = {q["id"] for e in encs + opc for q in e["criaturas"]}; crs = [c for c in crs if c not in mas or c["id"] in usan]
    for e in encs:                                     # el número con que sale en su encuentro
        for q in e["criaturas"]:
            c = next(x for x in crs if x["id"] == q["id"])
            if c["numero"] is None:
                c["numero"] = q["n"]; c["nota"] = "; ".join(x for x in (c["nota"], "la ficha no dice cuántos hay: comprueba el número") if x)
    met = ll.metas(secs, 10, pr.get("titulo") or ""); inv = tesoros(pr, secs, crs, rama, P, [s for s in todas if s not in secs])
    hs = hitos(encs, crs, secs, pre["nivel_diseno"], P, met, pr.get("titulo") or "", piezas(pr, secs, inv))
    en_clave = {q["id"] for e in encs for q in e["criaturas"]} | {q["id"] for e in opc for q in e["criaturas"]}
    inv = [t for t in inv if not t.get("criatura") or t["criatura"] in en_clave]
    cx = pr.get("codex") or {}
    f = {"formato": FORMATO, "reglamento": REGLAMENTO, "creada": time.strftime("%Y-%m-%d"), "titulo": pr.get("titulo") or "Aventura", "rama": rama, "rango": rango, "numero": 0, "capitulo": "", "version": "0.1", "duracion": P["duracion"], "factor": P["factor"], "parametros": {k: v for k, v in parametros.items() if k not in lp.INICIALES},
         "letalidad": P["letalidad"], "adaptador": P["adaptador"], "niveles_original": niv, "paginas_pdf": pr.get("paginas_pdf"),
         "original": {"titulo": pr.get("titulo") or "", "publicacion": pr.get("codigo") or "", "paginas": f"1-{pr['paginas_pdf']}" if pr.get("paginas_pdf") else "", "autores": ", ".join((codex or {}).get("autores") or []), "url": cx.get("url") or ""},
         "gancho": "", "resumen": "", "consideraciones": [], "criaturas": crs, "encuentros": encs, "opcionales": opc, "inventario": inv, "lotes": lotes(inv, pre, P), "magicos": magicos(pr, secs, bool(fuera)), "hitos": hs, "objetivos": [], "errantes": errantes(pr, secs, P),
         "final_por_tiempo": P["final_por_tiempo"], "relevos": P["relevos"], "favor": "", "pregenerados": pregenerados(rama, pre["nivel_diseno"], P), "prueba": {"hecha": False, "master": "", "notas": ""}, "metas": met, "alcance": {"fuera": fuera}, "versiones": []}
    f["ambiguedades"] = ambiguedades(secs, crs, pr, pre["nivel_diseno"], P)
    if any(c["peligros"] for c in crs if any(q["id"] == c["id"] for e in encs for q in e["criaturas"])):
        f["letalidad"] = "alta"
    if fuera:
        en_uso = {q["id"] for e in encs + opc for q in e["criaturas"]}; f["criaturas"] = [c for c in crs if c["id"] in en_uso or c.get("actor") is None]
        f["original"]["paginas"] = paginas_de([s for s in secs if s["uso"] == "juego"], todas, pr.get("paginas_pdf")) or f["original"]["paginas"]
    f["criterios"] = criterios(f, f["titulo"], P)
    f["consideraciones"] = consideraciones(f, pr, pre)
    return f


def cifra(x):
    """Dos cifras significativas: 2,7 · 0,0032"""
    return f"{float(f'{x:.2g}'):.6f}".rstrip("0").rstrip(".").replace(".", ",")


def consideraciones(f, pr, pre):
    """Lo que el adaptador tiene que saber de esta aventura en concreto."""
    out = []; niv = f["niveles_original"]; orig = sum(x["mo"] for x in f["inventario"])
    if niv and not niv[0] <= pre["nivel_diseno"] <= niv[1]:
        out.append(f"La aventura original es para niveles {niv[0]} a {niv[1]}; en R{f['rango']} se diseña para nivel {pre['nivel_diseno']}.")
    if not niv:
        out.append("La aventura no dice con claridad para qué nivel es: el rango es una suposición.")
    if (f.get("paginas_pdf") or 0) > 32:
        out.append(f"Tiene {f['paginas_pdf']} páginas: probablemente no cabe en una sesión de 4 horas y haya que dividirla en capítulos.")
    if orig and not pre["min"] <= orig <= pre["max"]:
        out.append(f"El tesoro encontrado en el texto suma {mil(orig)} mo y el presupuesto es de {mil(pre['tesoro'])} mo: las cantidades de los lotes están multiplicadas por " + cifra(pre["tesoro"] / orig) + ".")
    if not orig:
        out.append("No se ha encontrado tesoro en el texto: hay que decidir dónde se coloca cada lote.")
    partidos = sum(1 for x in f["lotes"] if ".ª parte)" in x["ubicacion"])
    if partidos and orig:
        out.append(f"No hay un tesoro distinto para cada lote: {partidos} lotes son partes de otro mayor. Hay que decidir en qué sitio está cada uno.")
    nuevos = sum(1 for x in f["lotes"] if x["ubicacion"] == "…")
    if nuevos and orig:
        out.append(f"El texto no da para {len(f['lotes'])} lotes: hay que inventar {'uno' if nuevos == 1 else nuevos} y decidir dónde {'está' if nuevos == 1 else 'están'}.")
    fuertes = [c["nombre"] for c in f["criaturas"] if (c["dg"] or 0) > pre["nivel_diseno"] + lp.de(f)["dg_exceso"]]
    if fuertes:
        out.append(f"Tienen más DG que el nivel de diseño + {lp.de(f)['dg_exceso']}: " + ", ".join(dict.fromkeys(fuertes[:8])) + ".")
    if f["rama"] != ("cronicas" if pr.get("juego") == "cronicas" else "aventuras"):
        out.append("Los valores de las criaturas están convertidos desde el otro reglamento: el poder puede cambiar mucho.")
    if not pr.get("actores"):
        out.append("No se han reconocido fichas de criaturas: hay que añadirlas a mano.")
    return out


# ------------------------------------------------------------------ Ficha para la web (reglamento, 14.2)
def exportar(f, c=None):
    c = c or calcular(f)
    return {"code": c["codigo"], "version": f["version"], "branch": f["rama"], "rank": int(f["rango"]), "minLevel": RANGOS[int(f["rango"])][0], "title": f["titulo"], "durationMinutes": round(float(f["duracion"]) * 60), "lethality": f["letalidad"], "factor": float(f["factor"]),
            "hitos": [{"id": h["id"], "tipo": h["tipo"], "pg": int(h["pg"]), "enunciado": h["enunciado"], "momento": h["momento"], **({"parcial": h["parcial"]} if h.get("parcial") else {}), "zonaAsegurada": bool(h.get("zona_asegurada")), "pxMision": c["mision"][h["id"]]} for h in f["hitos"]],
            "encuentros": [{"id": e["id"], "nombre": e["nombre"], "pg": int(e["pg"]), "superado": [x for x in e["superado"] if x.strip()], "noSupera": [x for x in e["no_supera"] if x.strip()], "escalado": c["encuentros"][e["id"]]["escalado"],
                            "px": {"aventuras": c["encuentros"][e["id"]]["px"] if f["rama"] == "aventuras" else 0, "cronicas": c["encuentros"][e["id"]]["px"] if f["rama"] == "cronicas" else 0}} for e in f["encuentros"]],
            "lotes": [{"id": x["id"], "tipo": x["tipo"], "ubicacion": x["ubicacion"], "contenido": x["contenido"], "mo": int(x["mo"] or 0), "itemIds": [], "rutaPrincipal": bool(x.get("ruta")), **({"reubicable": x["reubicable"]} if x.get("reubicable") else {}), "condicion": x["condicion"]} for x in f["lotes"]],
            "objetivosPersonales": [{"id": f"OP{k + 1}", "pg": int(o["pg"]), "condicion": o["condicion"]} for k, o in enumerate(f["objetivos"])],
            "criterios": [{"pregunta": x["pregunta"], "respuesta": x["respuesta"]} for x in f["criterios"] if x["pregunta"].strip()] + [{"pregunta": a["titulo"] + (f" (pág. {a['pag']})" if a.get("pag") else ""), "respuesta": a["decision"]} for a in f["ambiguedades"] if a.get("hecha") and a.get("decision")],
            "finalPorTiempo": f["final_por_tiempo"], "entradaRelevos": f["relevos"], "favorEspecial": bool((f.get("favor") or "").strip())}


def cambiar(f, pr, ref, rama=None, rango=None):
    """Cambia de rama o de rango rehaciendo solo lo que depende de ello: valores de las criaturas, tesoro y pregenerados."""
    P = lp.de(f); rama, rango = rama or f["rama"], int(rango or f["rango"]); pre = presupuesto(rama, rango, P)
    if rama != f["rama"]:
        nuevas = {c["id"]: c for c in criaturas(pr, ref, rama)}
        for c in f["criaturas"]:
            n = nuevas.get(c["id"])
            if n:
                c.update({k: n[k] for k in ("dg", "dg_bonus", "caras", "pg", "ca", "ba", "ts", "mov", "px", "nota", "alineamiento")}, prop=True)
    if (rama, rango) != (f["rama"], f["rango"]):
        for x, n in zip(f["lotes"], ajustar_lotes([int(x["mo"] or 0) for x in f["lotes"]], pre["tesoro"], P=P)):
            x["mo"] = n
        f["pregenerados"] = pregenerados(rama, pre["nivel_diseno"], P)
    f["rama"], f["rango"] = rama, rango
    return f


PARTES = {"criaturas": ["criaturas"], "ambiguedades": ["ambiguedades"], "encuentros": ["encuentros", "opcionales"], "lotes": ["inventario", "lotes", "magicos"], "hitos": ["hitos"], "criterios": ["criterios"], "pregenerados": ["pregenerados"], "textos": ["final_por_tiempo", "relevos"]}


def rehacer(f, pr, ref, partes):
    """Vuelve a proponer solo las partes elegidas, con los parámetros y el alcance actuales de la ficha. Lo demás queda como estaba."""
    propias = json.loads(json.dumps(f["criaturas"])); fuera = (f.get("alcance") or {}).get("fuera") or []
    hechas = {(a["tipo"], norm(a.get("texto") or "")[:90]): a for a in f["ambiguedades"] if a.get("hecha")}
    if "criaturas" not in partes:                      # las que se quedaron fuera del alcance anterior pueden hacer falta ahora
        hay = {c["id"] for c in propias}; propias += [c for c in crear(pr, ref, f["rama"], f["rango"], parametros=f.get("parametros"))["criaturas"] if c["id"] not in hay and c["id"] not in (f.get("quitadas") or [])] if "encuentros" in partes else []
    n = crear(pr, ref, f["rama"], f["rango"], parametros=f.get("parametros"), crs=None if "criaturas" in partes else propias, fuera=fuera)
    if "criaturas" in partes:                          # las añadidas a mano no salen del PDF: se conservan
        n["criaturas"] += [c for c in propias if c.get("actor") is None]
    elif "encuentros" in partes:
        f["criaturas"] = n["criaturas"]
    if "encuentros" in partes:
        f["original"]["paginas"] = n["original"]["paginas"]
    for x in partes:
        for k in PARTES.get(x, []):
            f[k] = n[k]
    if "ambiguedades" in partes:                       # lo ya decidido no se vuelve a preguntar
        for a in f["ambiguedades"]:
            v = hechas.pop((a["tipo"], norm(a.get("texto") or "")[:90]), None)
            if v:
                a.update({k: v[k] for k in ("decision", "hecha", "descartada") if k in v})
        f["ambiguedades"] += [{**a, "id": f"p{k + 1}"} for k, a in enumerate(a for a in hechas.values() if a["tipo"] == "propia")]
    if "hitos" in partes:
        f["metas"] = n["metas"]
    vivas = {c["id"] for c in f["criaturas"]}
    for e in f["encuentros"] + f["opcionales"]:
        e["criaturas"] = [q for q in e.get("criaturas") or [] if q["id"] in vivas]
    return f


# ------------------------------------------------------------------ alcance: qué parte de la aventura se juega, y capítulos
def alcance(f, pr):
    """Los apartados de la aventura con lo que se tarda en cada uno: [{id, titulo, capitulo, pag, uso, min, criaturas, fuerza, dentro}] y el reparto en capítulos."""
    P = lp.de(f); pre = presupuesto(f["rama"], int(f["rango"]), P); todas = secciones(pr); fuera = set((f.get("alcance") or {}).get("fuera") or [])
    crs = [c for c in f["criaturas"] if c.get("actor") is not None]; hay = {c["actor"] for c in crs}
    crs += [c for c in criaturas(pr, None, f["rama"]) if c["actor"] not in hay]; ids = {c["id"]: c for c in crs}
    enc = {}; out = []
    for e in candidatos(todas, crs):
        x = enc.setdefault(id(e["s"]), {"q": [], "fs": []}); x["q"] += e["q"]; x["fs"].append(fuerza(e["q"], ids, pre["nivel_diseno"], P))
    for s in todas:
        e = enc.get(id(s)); fs = [x for x in (e or {"fs": []})["fs"] if x]; fz = max(fs, key=lambda x: x["x"], default=None)
        letras = sum(len(t) for _, t in s["textos"])
        if s["uso"] not in ("juego", "fondo") or not (letras or e or s["clave"]):
            continue
        out.append({"id": s["id"], "titulo": sin_clave(s["titulo"]) or s["titulo"], "clave": s["clave"] or "", "capitulo": sin_clave(s["capitulo"]) or s["capitulo"], "cap": s["cap"], "pag": s["pag"], "uso": s["uso"], "min": ll.minutos(s) + sum(ll.minutos({"textos": [], "uso": s["uso"]}, x) - 1 for x in fs),
                    "criaturas": ", ".join(f"{q['n']} × {ids[q['id']]['nombre']}" if q["n"] > 1 else ids[q["id"]]["nombre"] for q in e["q"][:4]) if e else "", "fuerza": fz, "dentro": s["id"] not in fuera})
    tope = float(f.get("duracion") or P["duracion"]) * 60
    # la presentación, las reglas de la liga y el recuento también se llevan su rato
    return {"secciones": out, "capitulos": ll.capitulos([{"id": s["id"], "min": s["min"], "cap": s["cap"]} for s in out], tope * 0.85), "tope": round(tope), "fijo": round(tope * 0.15)}


def fuera_de(todas, dentro):
    """Los apartados jugables que hay que quitar para quedarse solo con `dentro`."""
    dentro = set(dentro)
    return [s["id"] for s in todas if s["uso"] == "juego" and s["id"] not in dentro]


# ------------------------------------------------------------------ versiones publicadas
def novedades(a, b):
    """Qué ha cambiado entre dos versiones de una ficha, en frases que entienda un máster."""
    out = []; ca, cb = calcular(a), calcular(b)
    def uno(t, x, y):
        if x != y:
            out.append(f"{t}: {x} → {y}")
    uno("Código", ca["codigo"], cb["codigo"]); uno("Duración (horas)", f"{float(a['duracion']):g}".replace(".", ","), f"{float(b['duracion']):g}".replace(".", ",")); uno("Factor", f"{float(a['factor']):g}".replace(".", ","), f"{float(b['factor']):g}".replace(".", ","))
    for k, n, tx in (("hitos", "Hito", lambda x: (x["enunciado"], x["pg"])), ("encuentros", "Encuentro", lambda x: (x["nombre"], x["pg"], [(q["id"], q.get("n")) for q in x.get("criaturas") or []])), ("lotes", "Lote", lambda x: (x["ubicacion"], x["contenido"], x["mo"]))):
        va, vb = {x["id"]: x for x in a[k]}, {x["id"]: x for x in b[k]}
        for i in vb:
            if i not in va:
                out.append(f"{n} {i} nuevo")
            elif tx(va[i]) != tx(vb[i]):
                out.append(f"{n} {i} cambiado" + (f" (de {va[i]['pg']} a {vb[i]['pg']} PG)" if va[i].get("pg") != vb[i].get("pg") else f" (de {mil(va[i]['mo'])} a {mil(vb[i]['mo'])} mo)" if va[i].get("mo") != vb[i].get("mo") else ""))
        out += [f"{n} {i} retirado" for i in va if i not in vb]
    da = {(x["titulo"], x.get("pag")): x["decision"] for x in a["ambiguedades"] if x.get("hecha")}
    c = sum(1 for x in b["ambiguedades"] if x.get("hecha") and da.get((x["titulo"], x.get("pag"))) != x["decision"])
    if c:
        out.append(f"{c} {'decisión nueva o cambiada' if c == 1 else 'decisiones nuevas o cambiadas'}")
    k = lambda f: [(x["pregunta"], x["respuesta"]) for x in f["criterios"]]  # noqa: E731
    if k(a) != k(b):
        out.append("Criterios fijados revisados")
    m = {x["id"]: (x["dg"], x["pg"], x["px"], x.get("numero")) for x in a["criaturas"]}; d = [x["nombre"] for x in b["criaturas"] if m.get(x["id"], ()) != (x["dg"], x["pg"], x["px"], x.get("numero"))]
    if d:
        out.append("Valores corregidos: " + ", ".join(d[:6]) + (f" y {len(d) - 6} más" if len(d) > 6 else ""))
    return out


# ------------------------------------------------------------------ en disco
def carpeta_base(base):
    return os.path.join(base, ".competicion")


def leer(c):
    with open(os.path.join(c, "ficha.json"), encoding="utf-8") as g:
        f = json.load(g)
    f["parametros"] = lp.solo_cambios(lp.de(f)); f.pop("aventuras_por_nivel", None)      # fichas de la 2.3
    f.setdefault("alcance", {"fuera": []}); f.setdefault("metas", []); f.setdefault("versiones", []); f.pop("secciones", None)
    for x in f.get("pregenerados", []):
        if "ca" not in x:
            x["ca"] = ca_heroe(f["rama"], x.get("equipo") or "", int(x["car"].get("des") or 10))
    return f


def guardar(c, f):
    from .almacen import escribir, CANDADO
    r = os.path.join(c, "ficha.json")
    with CANDADO:
        if os.path.exists(r):
            shutil.copy2(r, r + ".bak")
        escribir(r, f, indent=1)


def validar_estructura(f):
    if not isinstance(f, dict) or f.get("rama") not in RAMAS or int(f.get("rango") or 0) not in RANGOS:
        raise DatoInvalido("Los datos recibidos no son una Ficha de Liga")
    for k in ("criaturas", "encuentros", "lotes", "hitos", "criterios", "objetivos", "ambiguedades", "pregenerados"):
        if not isinstance(f.get(k), list):
            raise DatoInvalido(f"A la Ficha le falta «{k}»")
    f["parametros"] = lp.solo_cambios(f.get("parametros"))
    return f
