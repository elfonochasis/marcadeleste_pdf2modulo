"""Parámetros de la conversión a competición.

Hay tres capas: el valor de serie (el del reglamento v0.3 y su guía), el general que el usuario fija en la aplicación y el de cada ficha. Al crear una
ficha se copian los generales, para que cambiarlos después no altere las fichas ya hechas. Solo se guarda lo que no coincide con el valor de serie."""
import re

SUPERADO = ["Vencido", "Evitado sin que vuelva a amenazar al grupo", "Pactado", "Engañado", "Ahuyentado"]
SUPERADO_TRAMPA = ["Desactivado", "Evitado por otra ruta"]
NO_SUPERA = ["Huir con el enemigo intacto y todavía entre el grupo y su objetivo"]
NO_SUPERA_TRAMPA = ["Que alguien la active sin que el grupo la haya detectado"]
FINAL_TIEMPO = ("Los héroes vivos salen con lo que llevan. Los hitos de comprobación final se evalúan tal como está la mesa en ese momento. "
                "Los encuentros y los hitos pendientes no cuentan.")
RELEVOS = "El relevo entra al comenzar la siguiente escena, como un aventurero que el grupo encuentra en el camino."
CRITERIOS = ["¿Cuándo huyen los enemigos? | Se tira moral con el valor del bestiario, sin ajustes, al caer el primero y al quedar la mitad.",
             "¿Puede el grupo salir a descansar y volver? | Sí, una vez. Los enemigos vencidos no se reponen, pero el tiempo de la sesión sigue corriendo.",
             "¿Qué responden los conjuros de adivinación? | Solo confirman o niegan lo que ya se puede averiguar en la aventura. No señalan los lotes excepcionales.",
             "¿Qué pasa si el grupo se separa? | Cada parte juega por turnos cortos. Un encuentro superado por una parte cuenta para todos los que estén en juego.",
             "¿Y si un encuentro se junta con otro por el ruido? | Pasa solo si la aventura lo dice. Se juegan juntos y cada uno puntúa por separado.",
             "¿Qué rumores conoce el grupo? | Todos los que la aventura da antes de empezar y que sean ciertos. Se leen a la vez a toda la mesa.",
             "¿Se puede registrar a los enemigos vencidos o rendidos? | Sí. Lo que llevan forma parte del lote de ese lugar.",
             "¿Qué pasa con los prisioneros y aliados que encuentre el grupo? | Pueden acompañar al grupo, pero no combaten, no cobran PX y no llevan lotes."]
CLASES_AME, CLASES_CRM = ["Guerrero", "Clérigo", "Mago", "Ladrón", "Enano"], ["Guerrero", "Clérigo", "Mago", "Ladrón", "Explorador"]


def _n(k, t, v, a, b, norma=None, paso=1, ay=""):
    """Número entre a y b. `norma`: lo que admite el reglamento, un valor fijo o (mínimo, máximo); sin ella, es libre."""
    return {"k": k, "t": t, "v": v, "tipo": "num", "min": a, "max": b, "paso": paso, "norma": norma, "ay": ay}


def _s(k, t, v=True, ay="", norma=None):
    return {"k": k, "t": t, "v": v, "tipo": "si", "ay": ay, "norma": norma}


def _l(k, t, v, ay=""):
    return {"k": k, "t": t, "v": v, "tipo": "lineas", "ay": ay}


def _v(k, t, v, ay=""):
    return {"k": k, "t": t, "v": v, "tipo": "varios", "ay": ay}


def _x(k, t, v="", ay="", largo=False):
    return {"k": k, "t": t, "v": v, "tipo": "largo" if largo else "texto", "ay": ay}


def _o(k, t, v, ops, ay=""):
    return {"k": k, "t": t, "v": v, "tipo": "op", "ops": ops, "ay": ay}


GRUPOS = [
    {"id": "partida", "t": "Valores de partida", "d": "Con lo que nace cada ficha nueva. Después se cambian en sus datos.", "p": [
        _x("adaptador", "Adaptación de", ay="Tu nombre o el de tu grupo"), _n("duracion", "Duración, en horas", 4, 1, 12, None, .5), _n("factor", "Factor", 1, .1, 5, None, .1),
        _o("letalidad", "Letalidad", "media", [["baja", "Baja"], ["media", "Media"], ["alta", "Alta"]], "Sube sola a alta si hay enemigos que matan con una salvación"),
        _n("diseno_mas", "Nivel de diseño: nivel de entrada más", 1, 0, 2, 1), _n("duracion_min", "Duración permitida, desde", 3, 1, 12, 3, .5), _n("duracion_max", "Duración permitida, hasta", 5, 1, 24, 5, .5), _n("factor_min", "Factor permitido, desde", .5, .1, 5, .5, .1), _n("factor_max", "Factor permitido, hasta", 2, .1, 10, 2, .1),
        _n("jugadores_min", "Jugadores, mínimo", 3, 1, 10, 3), _n("jugadores_max", "Jugadores, máximo", 7, 1, 12, 7),
        _v("clases_aventuras", "Pregenerados de la rama Clásica", CLASES_AME), _v("clases_cronicas", "Pregenerados de la rama Crónicas", CLASES_CRM)]},
    {"id": "oro", "t": "Oro y experiencia", "d": "De aquí sale cuánto tesoro y cuántos PX reparte la aventura.", "p": [
        _n("aventuras_por_nivel", "Aventuras para subir un nivel", 3, 1, 10, (2, 5)), _n("heroes", "Héroes para los que se calcula", 5, 1, 10, 5), _n("tesoro_pct", "Parte que llega como tesoro, en %", 75, 0, 100, 75, 5),
        _n("margen", "Margen del tesoro, en ±%", 10, 0, 50, 10), _n("redondeo", "Las cantidades se redondean a, en mo", 10, 1, 1000, 10),
        _l("monedas", "Otras monedas", ["dinar = 1", "corona = 1", "ducado = 1", "florín = 1", "dirham = 0,1", "real = 0,1"], "Cuántas mo vale cada una, una por línea")]},
    {"id": "puntos", "t": "Puntos de Gloria", "d": "El reglamento fija estos pesos para que los resultados de distintas ligas se puedan comparar.", "p": [
        _n("pg_primarios", "Hitos primarios, en total", 40, 0, 200, 40), _n("pg_secundarios", "Hitos secundarios, en total", 10, 0, 200, 10), _n("pg_encuentros", "Encuentros clave, en total", 20, 0, 200, 20), _n("pg_lote", "Cada lote", 2, 0, 20, 2),
        _n("primarios_min", "Hitos primarios, mínimo", 2, 1, 10, 2), _n("primarios_max", "Hitos primarios, máximo", 4, 1, 12, 4), _n("primarios_multiplo", "Los primarios pesan múltiplos de", 5, 1, 20, 5),
        _n("secundarios_min", "Hitos secundarios, mínimo", 1, 0, 10, 1), _n("secundarios_max", "Hitos secundarios, máximo", 3, 0, 12, 3), _n("peso_min", "Peso mínimo de un secundario o un encuentro", 2, 1, 20, 2),
        _n("encuentros_min", "Encuentros clave, mínimo", 4, 1, 20, 4), _n("encuentros_max", "Encuentros clave, máximo", 8, 1, 30, 8), _n("lotes", "Lotes, en total", 10, 1, 30, 10), _n("lotes_excepcionales", "De ellos, excepcionales", 2, 0, 10, 2),
        _n("lotes_ruta", "Lotes normales en la ruta principal, mínimo", 4, 0, 20, 4), _n("objetivos_max", "Objetivos personales, máximo", 3, 0, 10, 3), _n("objetivo_pg", "PG de un objetivo personal, máximo", 5, 1, 50, 5), _n("criterios_min", "Criterios fijados, mínimo", 10, 0, 50, 10)]},
    {"id": "dificultad", "t": "Dificultad de la mesa", "d": "Cómo se calculan las cuatro versiones de cada encuentro y qué enemigos se consideran demasiado fuertes.", "p": [
        _n("x_debil", "Enemigos en Débil, ×", .75, .1, 3, .75, .05), _n("x_estandar", "Enemigos en Estándar, ×", 1, .1, 3, 1, .05), _n("x_fuerte", "Enemigos en Fuerte, ×", 1.25, .1, 5, 1.25, .05), _n("x_muy_fuerte", "Enemigos en Muy fuerte, ×", 1.5, .1, 5, 1.5, .05),
        _s("jefes", "A los jefes les cambian los DG y los PG, no el número", True, norma=True), _n("pd_estandar", "Puntos de Desafío: Estándar desde", 12, 1, 100, 12), _n("pd_fuerte", "Puntos de Desafío: Fuerte desde", 18, 1, 100, 18), _n("pd_muy_fuerte", "Puntos de Desafío: Muy fuerte desde", 22, 1, 100, 22),
        _n("dg_exceso", "DG de más que puede tener un enemigo único obligatorio", 2, 0, 10, 2), _n("dg_imposible", "Se propone como opcional a partir de estos DG de más", 4, 0, 20)]},
    {"id": "mesa", "t": "Reglas de la liga", "d": "Salen en la guía del máster y el informe de mesa las usa para puntuar.", "p": [
        _x("liga", "Nombre de la liga", "Liga de la Marca"), _n("pen_muerte", "Penalización por muerte, en PG", 10, 0, 50, (0, 20)), _n("pen_incidente", "Penalización por incidente contra otro PJ, en PG", 10, 0, 50, 10), _s("heroico", "Se admite el modo heroico"), _n("pg_heroico", "PG del modo heroico", 5, 0, 50, 5),
        _n("pg_reconocimiento", "Reconocimiento de mesa, máximo de PG", 3, 0, 20, 3), _n("pg_deportividad", "Deportividad, en PG", 2, 0, 20, 2), _n("servicios", "Multiplicador del precio de los servicios", 1, 0, 5, (.5, 2), .1), _n("plazo", "Plazo para entregar el informe, en días", 7, 1, 60, (1, 14)),
        _n("aviso", "Aviso antes del final, en minutos", 15, 0, 60, 15), _n("asaltos", "Asaltos de más si el tiempo se acaba en combate", 3, 0, 20, 3)]},
    {"id": "deteccion", "t": "Qué se busca en el texto", "d": "Lo que se desactive deja de proponerse como ambigüedad.", "p": [
        _s("b_azar", "Probabilidades («un 20 % de que…»)"), _s("b_narrador", "Libertad del Narrador"), _s("b_errantes", "Encuentros errantes"), _s("b_salvacion", "Muerte con una sola tirada"), _s("b_recurso", "Recursos sin límite"), _s("b_pago", "Pagos y recompensas"), _s("b_px", "PX escritos en la aventura"),
        _s("b_maldito", "Artefactos y objetos malditos"), _s("b_revive", "Vuelta a la vida"), _s("b_tirada", "Tiradas que se hacen en la mesa", True, "Se mantienen siempre. Desactívalo para no tener que confirmarlas"), _s("b_numero", "Números que no coinciden entre el texto y el bloque"),
        _s("b_peligro", "Enemigos que drenan, petrifican o matan"), _s("b_poderoso", "Enemigos con demasiados DG"), _s("reacciones", "Dejar hechas las tiradas de reacción")]},
    {"id": "textos", "t": "Textos que se proponen", "d": "Una idea por línea. Se copian a cada ficha nueva y ahí se retocan.", "p": [
        _l("superado", "Lo que supera un encuentro", SUPERADO), _l("no_supera", "Lo que no lo supera", NO_SUPERA), _l("superado_trampa", "Lo que supera una trampa", SUPERADO_TRAMPA), _l("no_supera_trampa", "Lo que no supera una trampa", NO_SUPERA_TRAMPA),
        _x("final_por_tiempo", "Si se acaba el tiempo", FINAL_TIEMPO, largo=True), _x("relevos", "Cómo entra un relevo", RELEVOS, largo=True), _l("criterios", "Criterios fijados comunes", CRITERIOS, "Pregunta y respuesta separadas por una barra: ¿Pregunta? | Respuesta")]},
    {"id": "documento", "t": "Documentos", "d": "El aspecto y el contenido de lo que se descarga.", "p": [
        _s("portada", "Con portada"), _o("color", "Color de la portada", "rango", [["rango", "Según el rango"], ["hielo", "Turquesa"], ["purpura", "Púrpura"], ["sangre", "Granate"], ["bosque", "Verde"], ["noche", "Azul noche"], ["arena", "Ocre"], ["carbon", "Negro"]]),
        _n("letra", "Tamaño de la letra del texto", 10.5, 9, 13, None, .5), _s("rellenable", "PDF rellenables", True, "Con casillas y campos para escribir en el ordenador"), _s("d_indice", "Página de créditos e índice"), _s("d_presupuesto", "Presupuesto de oro y PX"), _s("d_opcional", "Contenido opcional"),
        _s("d_pregenerados", "Pregenerados en la guía"), _s("d_opcionales", "Reglas opcionales de los manuales", False), _s("d_notas", "Página de notas del máster")]}]
INICIALES = ("adaptador", "duracion", "factor", "letalidad")      # solo dan el primer valor de los datos de una ficha: ahí se cambian
DEFS = {p["k"]: p for g in GRUPOS for p in g["p"]}


def opciones(p):
    from .liga import clases
    return sorted(clases()[p["k"][7:]])


def limpiar(p, v):
    """Valor válido para el parámetro `p`, o el de serie si no se entiende."""
    t = p["tipo"]
    if t == "num":
        try:
            v = float(str(v).replace(",", "."))
        except ValueError:
            return p["v"]
        if v != v or v in (float("inf"), float("-inf")):
            return p["v"]
        v = min(p["max"], max(p["min"], v))
        return round(v, 4) if float(p["paso"]) % 1 or float(p["v"]) % 1 else int(round(v))
    if t == "si":
        return bool(v)
    if t == "varios":
        ops = opciones(p); l = [x for x in v if x in ops] if isinstance(v, list) else []
        return l or p["v"]
    if t == "lineas":
        l = v if isinstance(v, list) else str(v or "").split("\n")
        return [str(x).strip()[:400] for x in l if str(x).strip()][:60]
    if t == "op":
        return v if v in [o[0] for o in p["ops"]] else p["v"]
    return str(v if v is not None else "").strip()[:2000]


def solo_cambios(d):
    """Los parámetros conocidos de `d` que no coinciden con el valor de serie."""
    out = {}
    for k, v in (d or {}).items():
        if k in DEFS:
            x = limpiar(DEFS[k], v)
            if x != DEFS[k]["v"]:
                out[k] = x
    return out


def completos(d):
    return {k: d[k] if k in d else p["v"] for k, p in DEFS.items()}


def de(f):
    """Todos los parámetros de una ficha."""
    d = f.get("parametros") or {}
    if "aventuras_por_nivel" in f and "aventuras_por_nivel" not in d:       # fichas de la 2.3
        d = {**d, "aventuras_por_nivel": int(f["aventuras_por_nivel"] or 3)}
    return completos(d)


def problemas(P):
    """Combinaciones imposibles: con ellas no se puede repartir nada."""
    out = []
    for a, b, t in (("primarios_min", "primarios_max", "hitos primarios"), ("secundarios_min", "secundarios_max", "hitos secundarios"), ("encuentros_min", "encuentros_max", "encuentros"), ("jugadores_min", "jugadores_max", "jugadores"), ("duracion_min", "duracion_max", "la duración"), ("factor_min", "factor_max", "el factor")):
        if P[a] > P[b]:
            out.append(f"El mínimo de {t} es mayor que el máximo.".replace("de el ", "del "))
    if P["lotes_excepcionales"] >= P["lotes"]:
        out.append("Tiene que haber más lotes que lotes excepcionales.")
    elif P["lotes_ruta"] > P["lotes"] - P["lotes_excepcionales"]:
        out.append("Se piden más lotes en la ruta principal que lotes normales hay.")
    if P["pg_encuentros"] < P["encuentros_min"] * P["peso_min"]:
        out.append("Los PG de los encuentros no llegan para el mínimo de encuentros con su peso mínimo.")
    if P["pg_primarios"] % P["primarios_multiplo"]:
        out.append(f"Los hitos primarios suman {P['pg_primarios']} PG, que no es múltiplo de {P['primarios_multiplo']}.")
    if not P["pd_estandar"] < P["pd_fuerte"] < P["pd_muy_fuerte"]:
        out.append("Los Puntos de Desafío tienen que ir de menos a más.")
    return out


def fuera_de_norma(P):
    """Nombres de los parámetros que se apartan del reglamento."""
    out = []
    for k, p in DEFS.items():
        n = p.get("norma")
        if n is not None and not (n[0] <= P[k] <= n[1] if isinstance(n, tuple) else P[k] == n):
            out.append(p["t"])
    return out


def monedas(P):
    out = {}
    for l in P["monedas"]:
        m = re.match(r"\s*([^=:]+?)\s*[=:]\s*([\d.,]+)", l)
        if m:
            try:
                out[m.group(1).lower()] = float(m.group(2).replace(",", "."))
            except ValueError:
                continue
    return out


def generales():
    from . import biblioteca
    return solo_cambios(biblioteca.ajustes().get("liga"))


def guardar_generales(d):
    from . import biblioteca
    d = solo_cambios(d); biblioteca.guardar_ajustes({"liga": d})
    return d


def esquema(ficha=False):
    """Lo que necesita la interfaz para pintar el formulario."""
    return [{**g, "p": [{**p, "norma": list(p["norma"]) if isinstance(p.get("norma"), tuple) else p.get("norma"), **({"ops": [[c, c] for c in opciones(p)]} if p["tipo"] == "varios" else {})} for p in g["p"] if not (ficha and p["k"] in INICIALES)]} for g in GRUPOS]
