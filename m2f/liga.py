"""Aventuras de competición: convierte una aventura extraída en un borrador de Ficha de Liga («Liga de la Marca», reglamento v0.3 y guía de
conversión) y comprueba que cumpla las reglas. Es un flujo aparte: no toca los proyectos ni los módulos de Foundry.

La herramienta cuenta, reparte y calcula; lo que exige criterio (hitos, decisiones, respuestas) se propone marcado con `prop` para que una
persona lo revise. Nada se da por publicable mientras quede algo sin revisar."""
import html, json, math, os, random, re, time
from functools import lru_cache

from .fichas import norm

FORMATO = 1
REGLAMENTO = "0.3"
RAMAS = {"aventuras": ("AME", "Clásica (Aventuras en la Marca del Este)"), "cronicas": ("CRM", "Crónicas de la Marca")}
RANGOS = {1: (1, 3), 2: (4, 6), 3: (7, 9), 4: (10, 20)}
ESCALONES = [("debil", "Débil", 0.75), ("estandar", "Estándar", 1), ("fuerte", "Fuerte", 1.25), ("muy_fuerte", "Muy fuerte", 1.5)]
TESORO_CRONICAS = [250, 500, 800, 1100, 1500, 2000, 2500, 3000, 4000, 5500, 7000, 9000, 12000, 16000, 21000, 27000, 35000, 46000, 60000, 80000]
SUPERADO = ["Vencido", "Evitado sin que vuelva a amenazar al grupo", "Pactado", "Engañado", "Ahuyentado"]
SUPERADO_TRAMPA = ["Desactivado", "Evitado por otra ruta"]
NO_SUPERA = ["Huir con el enemigo intacto y todavía entre el grupo y su objetivo"]
NO_SUPERA_TRAMPA = ["Que alguien la active sin que el grupo la haya detectado"]
FINAL_TIEMPO = ("Los héroes vivos salen con lo que llevan. Los hitos de comprobación final se evalúan tal como está la mesa en ese momento. "
                "Los encuentros y los hitos pendientes no cuentan.")
RELEVOS = "El relevo entra al comenzar la siguiente escena, como un aventurero que el grupo encuentra en el camino."


def redondeo(x):
    return math.floor(x + 0.5 + 1e-9)


@lru_cache(maxsize=1)
def clases():
    from .sistema import RAIZ
    with open(os.path.join(RAIZ, "data", "clases.json"), encoding="utf-8") as f:
        return json.load(f)


# ------------------------------------------------------------------ cuentas del reglamento
def presupuesto(rama, rango, aventuras=3, heroes=5):
    """5.5: PX de la aventura = héroes × ΔPX del guerrero ÷ aventuras por nivel; el 75 % llega como tesoro. De R2 a R4, a la centena."""
    dis = RANGOS[rango][0] + 1
    px = clases()[rama]["Guerrero"]["px"]
    delta = px[dis] - px[dis - 1]
    total = heroes * delta / aventuras
    if rango == 1:
        total = math.floor(total); tesoro = redondeo(total * 0.75)
    else:
        total = redondeo(total / 100) * 100; tesoro = redondeo(total * 0.75 / 100) * 100
    return {"delta": delta, "px": total, "tesoro": tesoro, "min": math.ceil(tesoro * 0.9), "max": math.floor(tesoro * 1.1), "nivel_diseno": dis}


def ajustar_lotes(valores, tesoro, siempre=False):
    """4.3: si la suma se sale del ±10 %, multiplica cada cantidad por el mismo factor y redondea a 10 mo."""
    total = sum(valores)
    if not total or (not siempre and abs(total - tesoro) <= tesoro * 0.1):
        return list(valores)
    return [redondeo(v * tesoro / total / 10) * 10 for v in valores]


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
    mons = {m["id"]: m for m in f["criaturas"]}
    out = {}
    for clave, _, k in ESCALONES:
        partes = []
        for q in enc.get("criaturas") or []:
            m = mons.get(q["id"])
            if not m:
                continue
            n = int(q.get("n") or 1); dg = m.get("dg") or 1; caras = m.get("caras") or 8; pg = m.get("pg") or 0
            if m.get("jefe") and n == 1:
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
    pre = presupuesto(rama, rango, int(f.get("aventuras_por_nivel") or 3))
    mons = {m["id"]: m for m in f["criaturas"]}
    enc = {}
    for e in f["encuentros"]:
        px = sum(px_criatura(mons[q["id"]], rama) * int(q.get("n") or 1) for q in e.get("criaturas") or [] if q["id"] in mons)
        enc[e["id"]] = {"px": px, "escalado": escalado(f, e)}
    px_enc = sum(v["px"] for v in enc.values())
    tesoro = sum(int(x.get("mo") or 0) for x in f["lotes"])
    falta = max(0, pre["px"] - px_enc - tesoro)
    mision = {h["id"]: math.floor(falta * int(h.get("pg") or 0) / 50) for h in f["hitos"]}
    total = px_enc + tesoro + sum(mision.values())
    c = {"presupuesto": pre, "encuentros": enc, "px_encuentros": px_enc, "tesoro": tesoro, "faltante": falta, "mision": mision, "px_total": total,
         "px_heroe": total // 5, "codigo": codigo(f), "criaturas": {m["id"]: px_criatura(m, rama) for m in f["criaturas"]}}
    c["errores"], c["avisos"], c["pendientes"] = comprobar(f, c)
    c["pasos"] = pasos(f, c)
    return c


def codigo(f):
    return f"{RAMAS[f['rama']][0]}-R{f['rango']}-{int(f.get('numero') or 0):02d}{(f.get('capitulo') or '').strip().lower()}"


METODO = re.compile(r"^\s*(matar|derrotar|vencer|asesinar|robar|combatir|luchar|acabar con|eliminar|destruir a)\b", re.I)


def comprobar(f, c):
    """→ (errores, avisos, pendientes). Error: incumple el reglamento. Aviso: conviene mirarlo. Pendiente: propuesta automática sin revisar."""
    E, A, P = [], [], []
    def err(sec, t): E.append({"sec": sec, "t": t})
    def av(sec, t): A.append({"sec": sec, "t": t})
    pre = c["presupuesto"]; mons = {m["id"]: m for m in f["criaturas"]}
    # datos
    if not int(f.get("numero") or 0):
        av("datos", "Falta el número de la aventura en la liga: el código sale con 00.")
    if not 3 <= float(f.get("duracion") or 0) <= 5:
        err("datos", "La duración tiene que estar entre 3 y 5 horas. Si es más larga, se divide en capítulos.")
    if not 0.5 <= float(f.get("factor") or 0) <= 2:
        err("datos", "El factor va de 0,5 a 2.")
    if not (f.get("original") or {}).get("paginas"):
        av("datos", "Falta decir qué páginas de la aventura original se usan.")
    nm = f.get("niveles_original") or []
    if nm and not (nm[0] <= pre["nivel_diseno"] <= nm[-1]):
        av("datos", f"La aventura original es para niveles {nm[0]} a {nm[-1]} y el nivel de diseño de R{f['rango']} es {pre['nivel_diseno']}: revisa la dificultad.")
    # hitos
    pr, se = [h for h in f["hitos"] if h["tipo"] == "primario"], [h for h in f["hitos"] if h["tipo"] == "secundario"]
    pg = lambda l: sum(int(h.get("pg") or 0) for h in l)  # noqa: E731
    if not 2 <= len(pr) <= 4:
        err("hitos", f"Tiene que haber de 2 a 4 hitos primarios (hay {len(pr)}).")
    if any(int(h.get("pg") or 0) % 5 or int(h.get("pg") or 0) <= 0 for h in pr):
        err("hitos", "Los hitos primarios pesan múltiplos de 5.")
    if pg(pr) != 40:
        err("hitos", f"Los hitos primarios suman {pg(pr)} PG y tienen que sumar 40.")
    if not 1 <= len(se) <= 3:
        err("hitos", f"Tiene que haber de 1 a 3 hitos secundarios (hay {len(se)}).")
    if any(int(h.get("pg") or 0) < 2 for h in se):
        err("hitos", "Cada hito secundario pesa al menos 2 PG.")
    if pg(se) != 10:
        err("hitos", f"Los hitos secundarios suman {pg(se)} PG y tienen que sumar 10.")
    for h in f["hitos"]:
        t = (h.get("enunciado") or "").strip()
        if not t or "…" in t:
            err("hitos", f"{h['id']}: falta completar el enunciado.")
        elif METODO.search(t):
            err("hitos", f"{h['id']}: está escrito como un método. Descríbelo como un estado que se pueda comprobar («X deja de ser una amenaza»).")
    # encuentros
    en = f["encuentros"]
    if not 4 <= len(en) <= 8:
        err("encuentros", f"Tiene que haber de 4 a 8 encuentros clave (hay {len(en)}).")
    if any(int(e.get("pg") or 0) < 2 for e in en):
        err("encuentros", "Cada encuentro clave pesa al menos 2 PG.")
    if pg(en) != 20:
        err("encuentros", f"Los encuentros suman {pg(en)} PG y tienen que sumar 20.")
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
            if m and int(q.get("n") or 1) == 1 and (m.get("dg") or 0) > dis + 2 and e.get("obligatorio"):
                err("encuentros", f"{e['id']}: {m['nombre']} tiene {m['dg']} DG, más que el nivel de diseño + 2 ({dis + 2}). No puede ser obligatorio para un hito primario.")
    sin = [m["nombre"] for m in f["criaturas"] if m.get("px") in (None, "") and any(q["id"] == m["id"] for e in en for q in e.get("criaturas") or [])]
    if sin:
        err("criaturas", "Sin PX: " + ", ".join(sin) + ".")
    pel = sorted({m["nombre"] for m in f["criaturas"] if m.get("peligros") and any(q["id"] == m["id"] for e in en for q in e.get("criaturas") or [])})
    if pel and f.get("letalidad") != "alta":
        err("datos", f"Con enemigos que drenan niveles, petrifican o matan con una salvación ({', '.join(pel)}), la letalidad declarada tiene que ser alta.")
    # lotes
    lo = f["lotes"]
    if len(lo) != 10:
        err("lotes", f"Tiene que haber exactamente 10 lotes (hay {len(lo)}).")
    if [x["id"] for x in lo if x["tipo"] == "excepcional"] != ["L9", "L10"]:
        err("lotes", "L9 y L10 son los excepcionales, y solo ellos.")
    if sum(1 for x in lo if x["tipo"] == "normal" and x.get("ruta")) < 4:
        err("lotes", "Al menos 4 lotes normales tienen que estar en la ruta principal.")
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
    if len(f["objetivos"]) > 3:
        err("objetivos", "Como mucho hay 3 objetivos personales.")
    if any(not 1 <= int(o.get("pg") or 0) <= 5 for o in f["objetivos"]):
        err("objetivos", "Cada objetivo personal vale de 1 a 5 PG.")
    cr = [x for x in f["criterios"] if (x.get("pregunta") or "").strip() and (x.get("respuesta") or "").strip() and "…" not in x["respuesta"]]
    if len(cr) < 10:
        err("objetivos", f"Hacen falta al menos 10 criterios fijados con respuesta (hay {len(cr)}).")
    if len(f["pregenerados"]) != 5:
        err("pregenerados", f"Tiene que haber 5 pregenerados (hay {len(f['pregenerados'])}).")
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
        (6, "Repartir el tesoro en 10 lotes", "lotes", est("lotes")), (7, "Cuadrar oro y PX", "lotes", "ok" if c["presupuesto"]["min"] <= c["tesoro"] <= c["presupuesto"]["max"] else "mal"),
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
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", b.get("html") or ""))).strip()


def secciones(pr):
    """El diario como lista de apartados: [{titulo, capitulo, clave, pag, textos: [(pag, texto)], actores: [i], apendice}]."""
    out = []
    nombres = {norm(re.sub(r"\s*\(.*$", "", a["datos"]["nombre"])) for a in pr.get("actores", [])}
    for pg in pr.get("diario", []):
        if SALTAR.search(pg["nombre"]):
            continue
        ap = bool(APENDICE.search(pg["nombre"]))
        act = {"titulo": pg["nombre"], "capitulo": pg["nombre"], "clave": None, "pag": pg.get("pag"), "textos": [], "actores": [], "apendice": ap}
        out.append(act); pag = pg.get("pag"); saltando = False
        for b in pg.get("bloques", []):
            pag = b.get("pag") or pag
            t = _plano(b)
            if b.get("t") == "h":
                if SALTAR.search(t):
                    saltando = True; continue
                if norm(re.sub(r"\s*\(.*$", "", t)) in nombres:
                    continue                                   # el título de una ficha no abre un apartado
                saltando = False
                m = re.match(r"\s*(\d{1,3}[a-z]?)\s*[.\-–:)]", t)
                act = {"titulo": t.strip(), "capitulo": pg["nombre"], "clave": m.group(1) if m else None, "pag": pag, "textos": [], "actores": [], "apendice": ap}
                out.append(act)
            elif saltando:
                continue
            elif b.get("t") == "ficha":
                act["actores"].append(b.get("actor"))
            elif t:
                act["textos"].append((pag, t))
    # páginas aproximadas en proyectos antiguos: la de las fichas del apartado
    veces = {}
    for s in out:
        for i in s["actores"]:
            veces[i] = veces.get(i, 0) + 1
    for s in out:
        for i in s["actores"]:
            if isinstance(i, int) and veces[i] == 1 and i < len(pr["actores"]) and pr["actores"][i]["datos"].get("pag"):
                s["pag"] = pr["actores"][i]["datos"]["pag"]; break
    return out


def sin_clave(t):
    """«5. La cocina» → «La cocina»"""
    return re.sub(r"^\s*\d{1,3}[a-z]?\s*[.\-–:)]+\s*", "", t)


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


def criaturas(pr, ref, rama):
    from . import cronicas
    origen = pr.get("juego") or "aventuras"
    out = []
    for i, a in enumerate(pr.get("actores", [])):
        if a.get("incluir") is False:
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
                    "pag": d.get("pag"), "peligros": pel, "jefe": False, "pnj": a.get("carpeta") == "PNJ", "nota": nota, "prop": True})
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


def ambiguedades(secs, crs, pr, diseno):
    out, vistos, por = [], set(), {}
    def pon(tipo, titulo, pag, donde, texto, regla, decision, tope=14):
        k = (tipo, norm(texto)[:90])
        if k in vistos or por.get(tipo, 0) >= tope:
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
        if (c["dg"] or 0) > diseno + 2:
            pon("poderoso", "Más DG que el nivel de diseño + 2", c["pag"], c["nombre"], f"{c['nombre']} tiene {c['dg']} DG y el nivel de diseño es {diseno}.", "Si es un enemigo único, no puede ser obligatorio para un hito primario.", "Ningún hito primario obliga a enfrentarse a él.")
    if any(re.search(r"\bdinares?\b", t, re.I) for s in secs for _, t in s["textos"]) or any("dinar" in c["vt"] for c in crs) or any("dinar" in (t.get("monedas") or {}) for t in pr.get("tesoros", [])):
        pon("moneda", "Moneda distinta de las mo", None, "Toda la aventura", "La aventura cuenta el dinero en dinares.", "La Ficha escribe todo el tesoro en mo.", "1 dinar vale 1 mo.")
    orden = {"moneda": 0, "numero": 1, "poderoso": 2, "peligro": 3}
    out.sort(key=lambda a: (a["pag"] or 0, orden.get(a["tipo"], 9)))
    return out


def _valor(t, rama):
    """Valor en mo de un texto de tesoro (VT). En Crónicas, un número suelto de 1 a 20 es el índice de la tabla."""
    from .enriquecer import tesoro_de_frase, valor_tesoro
    t = str(t or "").strip()
    if not t or re.fullmatch(r"(?i)(ninguno|nada|no|—|-|0|n/?a|especial)\.?\**", t):
        return 0
    if rama == "cronicas" and re.fullmatch(r"\d{1,2}", t) and 1 <= int(t) <= 20:
        return TESORO_CRONICAS[int(t) - 1]
    if re.fullmatch(r"[\d.]+\**", t):
        return int(re.sub(r"\D", "", t) or 0)
    t = re.sub(r"\bdinares?(?: de oro)?\b", "mo", t, flags=re.I)
    mon, objs, _ = tesoro_de_frase(t)
    return int(valor_tesoro(mon, objs))


PAGO = re.compile(r"recompensa|ofrece|pagar|paga\b|a cambio|cuesta|precio|en su tienda|se vende|vender|compra|o menos\b|negocia|regate", re.I)
OCULTO = re.compile(r"secret|ocult|escondid|cripta|trampa|falso fondo|tapiad|sellad|losa", re.I)


def tesoros(pr, secs, crs, rama):
    """Inventario: [{donde, pag, que, mo, vt, oculto, magico}] sin pagos ni precios."""
    out = []
    for t in pr.get("tesoros", []):
        if t.get("origen") == "ficha" or t.get("incluir") is False:
            continue
        fr = t.get("frase") or ""
        if PAGO.search(fr) or t.get("pago"):
            continue
        mo = _valor(fr, rama) if re.search(r"dinar", fr, re.I) else int(t.get("valor_mo") or 0)
        que = [f"{o['cantidad']} {o['que']}" if (o.get("cantidad") or 1) != 1 else o["que"] for o in t.get("objetos") or [] if o.get("valor") or o.get("tipo") in ("gema", "joya", "arte")]
        if t.get("monedas"):
            que.append(", ".join(f"{v} monedas de {k}" if k in ("oro", "plata", "cobre", "electro", "platino") else f"{v} {k}{'' if v == 1 else 'es' if k[-1] not in 'aeiou' else 's'}" for k, v in t["monedas"].items()))
        if not (que or mo):
            continue
        out.append({"donde": sin_clave(t.get("seccion") or "") or "Sin lugar", "pag": t.get("pag"), "que": ", ".join(que)[:160] or "tesoro", "mo": mo, "vt": False, "oculto": bool(OCULTO.search(fr))})
    for c in crs:
        v = _valor(c["vt"], rama)
        if v:
            n = c["numero"] or 1; sec = next((s for s in secs if c["actor"] in s["actores"] and not s["apendice"]), None)
            sitio = sin_clave(sec["titulo"]) if sec else ""
            out.append({"donde": sitio if sitio and norm(sitio) != norm(c["nombre"]) else c["nombre"], "pag": c["pag"], "que": f"lo que llevan encima {c['nombre']} ({n} × {mil(v)} mo)" if n > 1 else f"lo que lleva encima {c['nombre']}", "mo": v * n, "vt": True, "oculto": False, "criatura": c["id"]})
    return sorted(out, key=lambda x: (x["pag"] or 0))


def lotes(inv, pre):
    """Agrupa el inventario en 10 lotes: por lugar, uniendo los pequeños vecinos o partiendo los grandes; los escondidos van a L9 y L10."""
    g = []
    for t in inv:
        if t["mo"] <= 0:
            continue
        if g and g[-1]["donde"] == t["donde"]:
            g[-1]["mo"] += t["mo"]; g[-1]["que"].append(t["que"]); g[-1]["oculto"] |= t["oculto"]; g[-1]["vt"] &= t["vt"]
        else:
            g.append({"donde": t["donde"], "pag": t["pag"], "que": [t["que"]], "mo": t["mo"], "oculto": t["oculto"], "vt": t["vt"]})
    total = sum(x["mo"] for x in g)
    while len(g) > 5 and min(x["mo"] for x in g) < total * 0.01:      # las migajas se unen a su vecino
        k = min(range(len(g)), key=lambda i: g[i]["mo"]); j = k - 1 if k and (k == len(g) - 1 or g[k - 1]["mo"] < g[k + 1]["mo"]) else k + 1
        a, b = g[min(j, k)], g.pop(max(j, k))
        if norm(b["donde"]) not in norm(a["donde"]):
            a["donde"] += " y " + b["donde"]
        a["que"] += b["que"]; a["mo"] += b["mo"]; a["oculto"] |= b["oculto"]
    while len(g) > 10:
        k = min(range(len(g) - 1), key=lambda i: (g[i]["mo"] + g[i + 1]["mo"]) * (1 if g[i]["oculto"] == g[i + 1]["oculto"] else 3))
        a, b = g[k], g.pop(k + 1)
        if b["donde"] not in a["donde"]:
            a["donde"] += " y " + b["donde"]
        a["que"] += b["que"]; a["mo"] += b["mo"]; a["oculto"] |= b["oculto"]
    while len(g) < 10:                                # se parten los grandes, pero no en más de tres: el resto lo coloca una persona
        k = max((i for i in range(len(g)) if g[i].get("partes", 1) < 3 and g[i]["mo"] / (g[i].get("partes", 1) + 1) > max(1, total * 0.03)), key=lambda i: g[i]["mo"] / g[i].get("partes", 1), default=None)
        if k is None:
            break
        g[k]["partes"] = g[k].get("partes", 1) + 1
        if len(g) + sum(x.get("partes", 1) - 1 for x in g) >= 10:
            break
    g = [{**x, "que": list(x["que"]), "mo": x["mo"] // x.get("partes", 1) + (x["mo"] % x.get("partes", 1) if i == 0 else 0)} for x in g for i in range(x.get("partes", 1))]
    media = sum(x["mo"] for x in g) // max(1, len(g)) or pre["tesoro"] // 10
    while len(g) < 10:
        g.append({"donde": "…", "pag": None, "que": ["tesoro por colocar"], "mo": media, "oculto": False, "nuevo": True})
    # partes iguales del mismo sitio: numeradas
    cuenta = {}
    for x in g:
        cuenta[x["donde"]] = cuenta.get(x["donde"], 0) + 1
    vis = {}
    for x in g:
        if cuenta[x["donde"]] > 1 and x["donde"] != "…":
            d = x["donde"]; vis[d] = vis.get(d, 0) + 1; x["donde"] = f"{d} ({vis[d]}.ª parte)"
    exc = sorted(range(10), key=lambda i: (not g[i]["oculto"], not g[i].get("nuevo"), g[i].get("vt", False), -g[i]["mo"]))[:2]
    orden = [g[i] for i in range(10) if i not in exc] + [g[i] for i in sorted(exc)]
    val = ajustar_lotes([x["mo"] for x in orden], pre["tesoro"])
    return [{"id": f"L{k + 1}", "tipo": "normal" if k < 8 else "excepcional", "ubicacion": x["donde"], "contenido": "; ".join(dict.fromkeys(x["que"]))[:240], "mo": v, "mo_original": 0 if x.get("nuevo") else x["mo"], "pag": x["pag"],
             "condicion": "En poder de un héroe vivo o revivido al final de la aventura", "ruta": k < 8, "reubicable": "", "prop": True} for k, (x, v) in enumerate(zip(orden, val))]


def encuentros(secs, crs, pre):
    """→ (encuentros clave, opcionales). Un encuentro por apartado con criaturas; si no llegan a 4, los apartados con trampas."""
    por = {c["actor"]: c for c in crs}; diseno = pre["nivel_diseno"]
    veces = {i: sum(1 for s in secs if i in s["actores"]) for i in por}
    def cuantos(c, txt):      # una ficha que sale en varios sitios no dice cuántos hay en cada uno: manda el texto
        n = _numero_en_texto(c["nombre"], txt)
        return (n or c["numero"] or 1) if veces.get(c["actor"], 0) > 1 else (c["numero"] or n or 1)
    cand, usados = [], set()
    for s in secs:
        l = [por[i] for i in s["actores"] if i in por]
        if not l or s["apendice"]:
            continue
        txt = " ".join(t for _, t in s["textos"]); q = []
        for c in l:
            if any(x["id"] == c["id"] for x in q):
                continue
            q.append({"id": c["id"], "n": cuantos(c, txt)}); usados.add(c["actor"])
        cand.append({"s": s, "q": q})
    for s in secs:                                    # fichas agrupadas en un apéndice: el apartado que más las nombra
        if not s["apendice"]:
            continue
        for i in s["actores"]:
            c = por.get(i)
            if not c or i in usados:
                continue
            raiz = _singular(c["nombre"])
            mejor = max((x for x in secs if not x["apendice"]), key=lambda x: (norm(" ".join(t for _, t in x["textos"])).count(raiz) + 3 * (raiz in norm(x["titulo"])), x["clave"] is not None), default=None)
            if not mejor or raiz not in norm(mejor["titulo"] + " " + " ".join(t for _, t in mejor["textos"])):
                continue
            usados.add(i); n = c["numero"] or _numero_en_texto(c["nombre"], " ".join(t for _, t in mejor["textos"])) or 1
            e = next((x for x in cand if x["s"] is mejor), None)
            if e:
                e["q"].append({"id": c["id"], "n": n})
            else:
                cand.append({"s": mejor, "q": [{"id": c["id"], "n": n}]})
    orden = {id(s): k for k, s in enumerate(secs)}
    ids = {c["id"]: c for c in crs}
    def px(e): return sum((ids[q["id"]]["px"] or 0) * q["n"] for q in e["q"])
    def imposible(e): return any((ids[q["id"]]["dg"] or 0) > diseno + 4 or (ids[q["id"]]["peligros"] and (ids[q["id"]]["dg"] or 0) > diseno) for q in e["q"])
    opc = [e for e in cand if imposible(e)]
    cand = [e for e in cand if not imposible(e)]
    if len(cand) > 8:
        cand.sort(key=px); opc += cand[:-8]; cand = cand[-8:]
    if len(cand) < 6:
        for s in secs:
            if len(cand) >= 6:
                break
            t = " ".join(x for _, x in s["textos"])
            if not s["apendice"] and s["clave"] and re.search(r"\btrampa|acertijo|cerradura m[aá]gica|foso|dardos", t, re.I) and not any(e["s"] is s for e in cand):
                cand.append({"s": s, "q": [], "trampa": True})
    if len(cand) < 4 and opc:                         # sin alternativas: los menos malos vuelven a la lista
        opc.sort(key=lambda e: max(ids[q["id"]]["dg"] or 0 for q in e["q"]))
        while len(cand) < 4 and opc:
            cand.append(opc.pop(0))
    cand.sort(key=lambda e: orden[id(e["s"])])
    out = []
    for k, e in enumerate(cand):
        t = bool(e.get("trampa"))
        nom = sin_clave(e["s"]["titulo"]); q = ", ".join(ids[x["id"]]["nombre"] for x in e["q"][:3])
        out.append({"id": f"E{k + 1}", "nombre": (f"{nom}: {q}" if q and norm(q) != norm(nom) else nom)[:110], "zona": e["s"]["clave"] or "", "pag": e["s"]["pag"], "pg": 0, "criaturas": e["q"], "superado": list(SUPERADO_TRAMPA if t else SUPERADO),
                    "no_supera": list(NO_SUPERA_TRAMPA if t else NO_SUPERA), "bloquea": False, "formas": "", "obligatorio": False, "escalado": {}, "notas": "", "prop": True})
    while len(out) < 4:
        out.append({"id": f"E{len(out) + 1}", "nombre": "…", "zona": "", "pag": None, "pg": 0, "criaturas": [], "superado": list(SUPERADO), "no_supera": list(NO_SUPERA), "bloquea": False, "formas": "", "obligatorio": False, "escalado": {}, "notas": "", "prop": True})
    pesos = repartir([math.pow(sum((ids[q["id"]]["px"] or 0) * q["n"] for q in e["criaturas"]), 1 / 3) for e in out], 20, 2)
    for e, p in zip(out, pesos):
        e["pg"] = p
    return out, [{"nombre": f"{e['s']['titulo']}: " + ", ".join(ids[q["id"]]["nombre"] for q in e["q"]), "pag": e["s"]["pag"], "criaturas": e["q"],
                  "motivo": "Demasiado peligroso para el nivel de diseño" if imposible(e) else "No cabe entre los 8 encuentros clave"} for e in sorted(opc, key=lambda e: orden[id(e["s"])])]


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


def hitos(encs, crs, secs, diseno):
    ids = {c["id"]: c for c in crs}
    solos = [ids[q["id"]] for e in encs for q in e["criaturas"] if q["n"] == 1]
    fuerza = lambda c: (c["dg"] or 0, c["pg"])  # noqa: E731
    for e in encs:                                     # el jefe de cada encuentro es el que cambia con la dificultad
        l = [ids[q["id"]] for q in e["criaturas"] if q["n"] == 1]
        if l and max(l, key=fuerza)["dg"] >= diseno:
            max(l, key=fuerza)["jefe"] = True
    # el hito principal no puede obligar a enfrentarse a un enemigo único con más DG que el nivel de diseño + 2
    listos = [c for c in solos if not SIN_MENTE.search(norm(c["nombre"]))] or solos
    jefe = max([c for c in listos if (c["dg"] or 0) <= diseno + 2] or listos, key=fuerza, default=None)
    fin = next((s for s in reversed(secs) if s["clave"] and not s["apendice"]), None)
    nj = jefe["nombre"] if jefe else "…"
    nf = "«" + sin_clave(fin["titulo"]) + "»" if fin else "…"
    def h(i, tipo, pg, t, m, p="", z=False): return {"id": i, "tipo": tipo, "pg": pg, "enunciado": t, "momento": m, "parcial": p, "zona_asegurada": z, "prop": True}
    return [h("P1", "primario", 20, f"{nj} deja de ser una amenaza: muerto, capturado, expulsado o con pacto vigente", "inmediato"),
            h("P2", "primario", 10, f"El grupo ha llegado a {nf}", "inmediato"),
            h("P3", "primario", 10, "Al menos un héroe vuelve al punto de partida e informa a quien les hizo el encargo", "final"),
            h("S1", "secundario", 5, "…", "inmediato"), h("S2", "secundario", 5, "…", "final")]


def magicos(pr, secs):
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
        out.append({"nombre": n, "donde": s_["titulo"] if s_ else "", "pag": o.get("pag") or (s_["pag"] if s_ else None), "consumible": bool(re.search(r"poci[oó]n|pergamino", n, re.I)), "reparto": not mal, "nota": "Maldito o artefacto: queda en la historia" if mal else ""})
    return out[:40]


SIN_MENTE = re.compile(r"zombi|esquelet|lodo|legamo|gelatina|golem|autom|animad|estatu|oso\b|lobo|rata|ara[nñ]a|serpiente|gusano|perro|abeja|avispa|escorpion|tiburon|cocodrilo|murcielago|hormiga|escarabajo|planta|hongo|broza|cobra|vibora")


def criterios(f, semilla):
    """Diez o más preguntas previsibles, con las tiradas de preparación ya hechas."""
    r = random.Random(semilla); ids = {c["id"]: c for c in f["criaturas"]}; out = []
    def p(q, a): out.append({"pregunta": q, "respuesta": a, "prop": True})
    def reac(n): return "hostil" if n <= 5 else "desconfiada, espera a ver qué hace el grupo" if n <= 8 else "dispuesta a hablar"
    vistos = set()
    for e in f["encuentros"]:
        for q in e["criaturas"][:1]:
            c = ids[q["id"]]
            if c["nombre"] in vistos:
                continue
            vistos.add(c["nombre"]); n = r.randint(1, 6) + r.randint(1, 6)
            if SIN_MENTE.search(norm(c["nombre"])):
                p(f"¿Se puede hablar con {c['nombre']} («{e['nombre']}»)?", "No. Reacciona por instinto o cumple órdenes: ataca si el grupo se acerca. Se puede evitar, distraer o encerrar."); continue
            p(f"¿Cómo reciben al grupo en «{e['nombre']}»?", f"La tirada de reacción ya está hecha: {n}, actitud {reac(n)}.")
    j = max((c for c in f["criaturas"] if c.get("jefe") and not SIN_MENTE.search(norm(c["nombre"]))), key=lambda c: (c["dg"], c["pg"]), default=None)
    if j:
        p(f"¿Se puede negociar con {j['nombre']}?", "Sí, si el grupo le ofrece algo que le interese. El pacto vale para el hito mientras siga vigente al acabar.")
    p("¿Cuándo huyen los enemigos?", "Se tira moral con el valor del bestiario, sin ajustes, al caer el primero y al quedar la mitad.")
    p("¿Puede el grupo salir a descansar y volver?", "Sí, una vez. Los enemigos vencidos no se reponen, pero el tiempo de la sesión sigue corriendo.")
    p("¿Qué responden los conjuros de adivinación?", "Solo confirman o niegan lo que ya se puede averiguar en la aventura. No señalan los lotes excepcionales.")
    p("¿Qué pasa si el grupo se separa?", "Cada parte juega por turnos cortos. Un encuentro superado por una parte cuenta para todos los que estén en juego.")
    p("¿Y si un encuentro se junta con otro por el ruido?", "Pasa solo si la aventura lo dice. Se juegan juntos y cada uno puntúa por separado.")
    p("¿Qué tiempo hace y qué hora es al empezar?", r.choice(["Es por la mañana y está despejado.", "Es por la tarde y está nublado, sin lluvia.", "Es por la mañana y llovizna; no afecta a las tiradas."]))
    p("¿Qué rumores conoce el grupo?", "Todos los que la aventura da antes de empezar y que sean ciertos. Se leen a la vez a toda la mesa.")
    p("¿Se puede registrar a los enemigos vencidos o rendidos?", "Sí. Lo que llevan forma parte del lote de ese lugar.")
    p("¿Qué pasa con los prisioneros y aliados que encuentre el grupo?", "Pueden acompañar al grupo, pero no combaten, no cobran PX y no llevan lotes.")
    return out


NOMBRES = {"Guerrero": "Aldara de Marvalar", "Clérigo": "Fray Tello", "Mago": "Isarn el Zurdo", "Ladrón": "Nuño Sombra", "Enano": "Brunda Yunquefirme", "Explorador": "Leire Vadolargo"}
EQUIPO = {"Guerrero": "cota de mallas, escudo, espada larga, arco corto y 20 flechas", "Clérigo": "cota de mallas, escudo, maza y símbolo sagrado", "Mago": "daga, bastón y libro de conjuros", "Ladrón": "armadura de cuero, espada corta, dagas y herramientas de ladrón",
          "Enano": "cota de mallas, escudo y hacha de batalla", "Explorador": "armadura de cuero tachonado, espada larga, arco y 20 flechas"}
CARAC = ["fue", "des", "con", "int", "sab", "car"]
REPARTO = {"Guerrero": "fue con des sab car int", "Clérigo": "sab con fue car des int", "Mago": "int des con sab car fue", "Ladrón": "des con int car fue sab", "Enano": "fue con des sab int car", "Explorador": "fue des con sab int car"}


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


def pregenerados(rama, nivel):
    out = []
    for cl in ["Guerrero", "Clérigo", "Mago", "Ladrón", "Enano" if rama == "aventuras" else "Explorador"]:
        car = dict(zip(REPARTO[cl].split(), [16, 14, 13, 12, 10, 9])); d = clases()[rama][cl]
        sal = d["ts"][nivel - 1] if d["ts"] and nivel <= len(d["ts"]) else None
        con = [(k + 1, n) for k, n in enumerate(d["conjuros"][nivel - 1]) if n] if d["conjuros"] else []
        out.append({"nombre": NOMBRES[cl], "clase": cl, "nivel": nivel, "car": {k: car[k] for k in CARAC}, "pg": pg_heroe(rama, cl, nivel, car["con"]), "ba": d["ba"][nivel - 1], "ts": " / ".join(map(str, sal)) if sal else f"Suma {nivel} a sus salvaciones; primaria: {d['primaria'].upper()}",
                    "conjuros": ", ".join(f"{n} de nivel {k}" for k, n in con), "equipo": EQUIPO[cl], "prop": True})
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
    return [int(m.group(1))] * 2 if m and int(m.group(1)) else []


def rango_para(niv):
    if not niv:
        return 1
    dis = {r: a + 1 for r, (a, _) in RANGOS.items()}
    med = sum(niv) / 2
    return min(dis, key=lambda r: (not niv[0] <= dis[r] <= niv[1], abs(dis[r] - med)))


def crear(pr, ref=None, rama=None, rango=None, codex=None):
    """Borrador completo de Ficha de Liga a partir de un proyecto extraído."""
    rama = rama or ("cronicas" if pr.get("juego") == "cronicas" else "aventuras")
    niv = niveles_original(pr, codex); rango = int(rango or rango_para(niv)); pre = presupuesto(rama, rango)
    secs = secciones(pr); crs = criaturas(pr, ref, rama)
    encs, opc = encuentros(secs, crs, pre)
    for e in encs:                                     # el número con que sale en su encuentro
        for q in e["criaturas"]:
            c = next(x for x in crs if x["id"] == q["id"])
            if c["numero"] is None:
                c["numero"] = q["n"]; c["nota"] = "; ".join(x for x in (c["nota"], "la ficha no dice cuántos hay: comprueba el número") if x)
    hs = hitos(encs, crs, secs, pre["nivel_diseno"])
    inv = tesoros(pr, secs, crs, rama)
    en_clave = {q["id"] for e in encs for q in e["criaturas"]} | {q["id"] for e in opc for q in e["criaturas"]}
    inv = [t for t in inv if not t.get("criatura") or t["criatura"] in en_clave]
    cx = pr.get("codex") or {}
    f = {"formato": FORMATO, "reglamento": REGLAMENTO, "creada": time.strftime("%Y-%m-%d"), "titulo": pr.get("titulo") or "Aventura", "rama": rama, "rango": rango, "numero": 0, "capitulo": "", "version": "0.1", "duracion": 4, "factor": 1,
         "letalidad": "media", "aventuras_por_nivel": 3, "adaptador": "", "niveles_original": niv, "paginas_pdf": pr.get("paginas_pdf"),
         "original": {"titulo": pr.get("titulo") or "", "publicacion": pr.get("codigo") or "", "paginas": f"1-{pr['paginas_pdf']}" if pr.get("paginas_pdf") else "", "autores": ", ".join((codex or {}).get("autores") or []), "url": cx.get("url") or ""},
         "resumen": "", "consideraciones": [], "criaturas": crs, "encuentros": encs, "opcionales": opc, "inventario": inv, "lotes": lotes(inv, pre), "magicos": magicos(pr, secs), "hitos": hs, "objetivos": [], "errantes": "",
         "final_por_tiempo": FINAL_TIEMPO, "relevos": RELEVOS, "favor": "", "pregenerados": pregenerados(rama, pre["nivel_diseno"]), "prueba": {"hecha": False, "master": "", "notas": ""}, "secciones": [{"t": s["titulo"], "p": s["pag"]} for s in secs if s["titulo"]][:200]}
    f["ambiguedades"] = ambiguedades(secs, crs, pr, pre["nivel_diseno"])
    if any(c["peligros"] for c in crs if any(q["id"] == c["id"] for e in encs for q in e["criaturas"])):
        f["letalidad"] = "alta"
    f["criterios"] = criterios(f, f["titulo"])
    f["consideraciones"] = consideraciones(f, pr, pre)
    return f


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
        out.append(f"El tesoro encontrado en el texto suma {mil(orig)} mo y el presupuesto es de {mil(pre['tesoro'])} mo: las cantidades de los lotes están multiplicadas por " + f"{pre['tesoro'] / orig:.2f}".replace(".", ",") + ".")
    if not orig:
        out.append("No se ha encontrado tesoro en el texto: hay que decidir dónde se coloca cada lote.")
    partidos = sum(1 for x in f["lotes"] if ".ª parte)" in x["ubicacion"])
    if partidos and orig:
        out.append(f"No hay diez tesoros distintos: {partidos} lotes son partes de otro mayor. Hay que decidir en qué sitio está cada uno.")
    nuevos = sum(1 for x in f["lotes"] if x["ubicacion"] == "…")
    if nuevos and orig:
        out.append(f"El texto no da para 10 lotes: hay que inventar {'uno' if nuevos == 1 else nuevos} y decidir dónde {'está' if nuevos == 1 else 'están'}.")
    fuertes = [c["nombre"] for c in f["criaturas"] if (c["dg"] or 0) > pre["nivel_diseno"] + 2]
    if fuertes:
        out.append("Tienen más DG que el nivel de diseño + 2: " + ", ".join(dict.fromkeys(fuertes[:8])) + ".")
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
    rama, rango = rama or f["rama"], int(rango or f["rango"]); pre = presupuesto(rama, rango, int(f.get("aventuras_por_nivel") or 3))
    if rama != f["rama"]:
        nuevas = {c["id"]: c for c in criaturas(pr, ref, rama)}
        for c in f["criaturas"]:
            n = nuevas.get(c["id"])
            if n:
                c.update({k: n[k] for k in ("dg", "dg_bonus", "caras", "pg", "ca", "ba", "ts", "mov", "px", "nota", "alineamiento")}, prop=True)
    if (rama, rango) != (f["rama"], f["rango"]):
        v = ajustar_lotes([x["mo"] for x in f["lotes"]], pre["tesoro"])
        for x, n in zip(f["lotes"], v):
            x["mo"] = n
        f["pregenerados"] = pregenerados(rama, pre["nivel_diseno"])
    f["rama"], f["rango"] = rama, rango
    return f


# ------------------------------------------------------------------ en disco
def carpeta_base(base):
    return os.path.join(base, ".competicion")


def leer(c):
    with open(os.path.join(c, "ficha.json"), encoding="utf-8") as g:
        return json.load(g)


def guardar(c, f):
    r = os.path.join(c, "ficha.json"); tmp = r + ".tmp"
    with open(tmp, "w", encoding="utf-8") as g:
        json.dump(f, g, ensure_ascii=False, indent=1)
    if os.path.exists(r):
        os.replace(r, r + ".bak")
    os.replace(tmp, r)


def validar_estructura(f):
    if not isinstance(f, dict) or f.get("rama") not in RAMAS or int(f.get("rango") or 0) not in RANGOS:
        raise ValueError("Los datos recibidos no son una Ficha de Liga")
    for k in ("criaturas", "encuentros", "lotes", "hitos", "criterios", "objetivos", "ambiguedades", "pregenerados"):
        if not isinstance(f.get(k), list):
            raise ValueError(f"A la Ficha le falta «{k}»")
    return f
