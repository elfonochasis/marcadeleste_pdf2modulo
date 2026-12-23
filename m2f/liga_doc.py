"""Contenido de los documentos de una Ficha de Liga: guía del máster (PDF y Word), informe de mesa, hojas de pregenerados, Hoja de Crónica y JSON.
La guía se describe una sola vez, como lista de bloques, y de ahí salen el PDF y el Word."""
import json, os, re

from . import liga, liga_param as lp
from .liga import ESCALONES, RAMAS, RANGOS, mil

DOCS = [("master", "Guía del máster"), ("informe", "Informe de mesa"), ("pregenerados", "Hojas de pregenerados"), ("cronica", "Hoja de Crónica")]
JUEGO = {"aventuras": "Aventuras en la Marca del Este", "cronicas": "Crónicas de la Marca"}
OPCIONALES = [("Tirar 4d6 y descartar el menor", "AME p. 10", "No: arreglo fijo"), ("Clase de armadura positiva", "AME p. 12", "Libre: es solo notación"), ("Guerrero mejorado (d10 y ataques extra)", "AME p. 21", "No"), ("Clérigos con armas de filo", "AME p. 16; CRM p. 22", "No"),
              ("Conjuros extra por Inteligencia", "AME p. 11", "No"), ("Habilidades opcionales del gnomo", "AME p. 36", "No"), ("Iniciativa individual", "AME p. 47", "No"), ("Tiradas de moral", "AME p. 47; CRM p. 68", "Sí, con el valor del bestiario y sin ajustes"),
              ("Críticos y pifias", "AME p. 50; CRM p. 68", "Crítico: daño doble. Pifia: fallo sin más consecuencias"), ("Veneno con daño gradual en vez de muerte", "AME p. 143", "No"), ("Multiclase", "CRM p. 37", "No"), ("Habilidades secundarias", "CRM pp. 73-74", "No"),
              ("5 PX por mo y entrenamiento de pago", "CRM p. 75", "No"), ("Objetos malditos al azar", "CRM p. 153", "No"), ("Elfo oscuro y semiorco", "AME pp. 33 y 38; CRM pp. 39-45", "Solo con permiso del Gran Maestre")]
DE_SERIE = "En poder de un héroe vivo o revivido al final de la aventura"


def _coma(x):
    return f"{float(x):g}".replace(".", ",")


def _pag(p):
    return f" (pág. {p})" if p else ""


def _punto(t):
    t = str(t or "").strip()
    return t if not t or t[-1] in ".!?…:»" else t + "."


def _min(t):
    return re.sub(r"(^|; )([A-ZÁÉÍÓÚÑ])(?=[a-záéíóúñ ])", lambda m: m.group(1) + m.group(2).lower(), t).rstrip(".")


def _limpio(t):
    """Texto de una persona dentro de un párrafo con formato: sus asteriscos no son nuestros."""
    return str(t if t is not None else "").replace("*", "")


def niveles(f):
    a, b = RANGOS[int(f["rango"])]
    return f"{a} o más" if int(f["rango"]) == 4 else f"{a} a {b}"


def criatura(m, c, rama):
    """Ficha compacta, como las de las aventuras: «CA: 6; DG: 1-1; Movimiento: 9 m; …»"""
    d = [("CA", m.get("ca")), ("DG", liga.dg_texto(m.get("dg"), m.get("dg_bonus"))), ("PG", "/".join(map(str, m["pgs"])) if m.get("pgs") else m.get("pg")), ("Movimiento", m.get("mov")), ("Ataque", (f"{int(m['ba']):+d}, " if isinstance(m.get("ba"), (int, float)) else "") + (m.get("ataques") or "—")),
         ("Salvación", m.get("ts")), ("Moral", m.get("moral")), ("PX", mil(c["criaturas"].get(m["id"], 0)))]
    t = "; ".join(f"{k}: {_limpio(v)}" for k, v in d if v not in (None, ""))
    return t + "." + (f" **{', '.join(m['peligros']).capitalize()}.**" if m.get("peligros") else "") + (f" *Pág. {m['pag']}.*" if m.get("pag") else "")


def guia(f, c):
    """Bloques de la guía: ("h", nivel, texto) · ("p", texto) · ("caja", texto) · ("ul", […]) · ("casillas", [(campo, texto)]) · ("ficha", nombre, texto)
    · ("tabla", cabecera, filas, anchos, ancha) · ("campo", etiqueta, nombre, alto) · ("notas", título, nombre)"""
    P = lp.de(f); pre = c["presupuesto"]; mons = {m["id"]: m for m in f["criaturas"]}; o = f["original"]; B = []; A = B.append; L = RANGOS[int(f["rango"])][0]; T = _limpio
    chk = lambda n: {"campo": "casilla", "n": n}  # noqa: E731
    A(("h", 1, "Introducción"))
    A(("p", f"Esta ficha adapta *{T(o.get('titulo') or f['titulo'])}*" + (f" ({T(o['publicacion'])})" if o.get("publicacion") else "") + f" para jugarla en competición. Es para {P['jugadores_min']} a {P['jugadores_max']} aventureros de nivel {niveles(f)}, dura {_coma(f['duracion'])} horas y está ajustada a nivel {pre['nivel_diseno']}."))
    A(("p", f"**Letalidad declarada:** {f['letalidad']}. **Factor:** {_coma(f['factor'])}." + (f" **Páginas de la aventura:** {T(o['paginas'])}." if o.get("paginas") else "")))
    A(("p", "No sustituye a la aventura: hay que tenerla delante. Los números de página son los del PDF original."))
    if c["errores"] or c["pendientes"]:
        n = len(c["errores"])
        A(("caja", "**Borrador, no apto para competir.** " + (f"Incumple {n} {'regla' if n == 1 else 'reglas'}. " if n else "") + ("Pendiente: " + "; ".join(x["t"][:1].lower() + x["t"][1:] for x in c["pendientes"]) + "." if c["pendientes"] else "")))
    if (f.get("resumen") or "").strip():
        A(("h", 1, "Resumen para el máster"))
        for x in f["resumen"].split("\n"):
            if x.strip(): A(("p", T(x.strip())))
    cons = [T(x) for x in f.get("consideraciones") or [] if x.strip()]
    if cons:
        A(("h", 2, "Consideraciones de esta aventura")); A(("ul", cons))
    fn = lp.fuera_de_norma(P)
    if fn:
        A(("p", f"**Esta ficha se aparta del reglamento v{liga.REGLAMENTO}** en: " + "; ".join(x[:1].lower() + x[1:] for x in fn) + ". Sus resultados no se pueden comparar con los de otras ligas."))
    A(("h", 1, "Antes de empezar"))
    A(("casillas", [(f"lista_{k + 1}", x) for k, x in enumerate(["Leer la ficha completa y las erratas vigentes", "Preguntar si alguien ha jugado, dirigido o leído la aventura", "Comprobar que los héroes están validados, en su rango y con la última Hoja de Crónica cerrada", "Revisar los objetos que lleva cada uno",
        "Calcular los Puntos de Desafío y fijar la dificultad"] + (["Preguntar por el modo heroico"] if P["heroico"] else []) + (["Sortear los objetivos personales"] if f["objetivos"] else []))]))
    A(("h", 3, "Puntos de Desafío"))
    A(("p", f"Cada héroe aporta 1 si está por debajo de nivel {L}, 2 a nivel {L}, 3 a nivel {L + 1}, 4 a nivel {L + 2} y 6 a partir de nivel {L + 3}. Con {P['jugadores_min']} jugadores se añade un pregenerado de nivel {L}."))
    a, b, d = P["pd_estandar"], P["pd_fuerte"], P["pd_muy_fuerte"]
    A(("tabla", ["Total de la mesa", "Dificultad"], [[f"{a - 1} o menos", "Débil"], [f"De {a} a {b - 1}", "Estándar"], [f"De {b} a {d - 1}", "Fuerte"], [f"{d} o más", "Muy fuerte"]], [55, 45], False))
    if P["heroico"]:
        A(("p", f"**Modo heroico.** Si todos lo aceptan, se juega un escalón por encima. Vale {P['pg_heroico']} PG si se logran todos los hitos primarios. No se puede elegir en Muy fuerte."))
    A(("h", 1, "Hitos"))
    A(("p", f"Los primarios suman {P['pg_primarios']} PG y los secundarios {P['pg_secundarios']}. Se puntúa el resultado, sea cual sea el método."))
    for h in f["hitos"]:
        A(("h", 3, f"{h['id']}. {h['pg']} PG"))
        A(("casillas", [("logrado_" + h["id"], "**" + _punto(T(h["enunciado"])) + "**")]))
        A(("p", ("Se comprueba en cuanto ocurre." if h["momento"] == "inmediato" else "Se comprueba al final.") + (f" Da {mil(c['mision'][h['id']])} PX de misión." if c["mision"][h["id"]] else "") + (" Al lograrlo, la zona queda asegurada y se pueden recuperar los cuerpos." if h.get("zona_asegurada") else "")
           + (f"\n**Parcial ({int(h['pg']) // 2} PG):** {_punto(T(h['parcial']))}" if (h.get("parcial") or "").strip() else "")))
    A(("h", 1, "Encuentros clave"))
    A(("p", f"Suman {P['pg_encuentros']} PG. Un encuentro cuenta como superado, y da sus PX, aunque no se combata. Los PX son los mismos en las cuatro dificultades."))
    listas = [tuple("; ".join(T(t.strip()) for t in x[k] if t.strip()) for k in ("superado", "no_supera")) for x in f["encuentros"]]
    comun = max(set(listas), key=listas.count) if listas else None
    if comun and listas.count(comun) > 1 and comun[0]:
        A(("p", f"**Lo supera**, si no se dice otra cosa: {_min(comun[0])}." + (f" **No lo supera:** {_min(comun[1])}." if comun[1] else "")))
    else:
        comun = None
    vistas = set()
    for x, ls in zip(f["encuentros"], listas):
        i = x["id"]; ce = c["encuentros"][i]
        A(("h", 2, f"{i}. {T(x['nombre'])}"))
        A(("casillas", [("superado_" + i, f"**{x['pg']} PG** y {mil(ce['px'])} PX. {'Página ' + str(x['pag']) + '.' if x.get('pag') else ''}")]))
        if (x.get("notas") or "").strip():
            A(("caja", _punto(T(x["notas"].strip()))))
        for q in x.get("criaturas") or []:
            m = mons.get(q["id"])
            if not m:
                continue
            if m["id"] in vistas:
                cuantos = f" ({q['n']})" if int(q.get("n") or 1) > 1 else ""
                A(("p", f"**{T(m['nombre'])}{cuantos}:** la ficha está más arriba."))
            else:
                vistas.add(m["id"]); A(("ficha", T(m["nombre"]) + (f" ({q['n']})" if int(q.get("n") or 1) > 1 else ""), criatura(m, c, f["rama"])))
        if x.get("criaturas"):
            A(("campo", "PG en juego", "pg_" + i, 16))
        esc = [ce["escalado"][k] for k, _ in ESCALONES]
        if len(set(esc)) > 1:
            A(("tabla", None, [[f"**{n}**", T(v)] for (_, n), v in zip(ESCALONES, esc)], [26, 74], False))
        if ls != comun:
            A(("p", f"**Lo supera:** {_min(ls[0])}." + (f" **No lo supera:** {_min(ls[1])}." if ls[1] else "")))
        fo = [T(t.strip()) for t in (x.get("formas") or "").split("\n") if t.strip()]
        if fo:
            A(("p", ("**Bloquea el avance. Se supera:** " if x.get("bloquea") else "**Formas de superarlo:** ") + "; ".join(_min(t) for t in fo) + "."))
    if P["d_opcional"] and (f.get("opcionales") or (f.get("errantes") or "").strip()):
        A(("h", 1, "Contenido opcional"))
        if f.get("opcionales"):
            A(("p", "Sigue en la aventura, pero no puntúa ni da PX."))
            A(("ul", [f"{T(x['nombre'])}{_pag(x.get('pag'))}." + (f" {_punto(T(x['motivo']))}" if (x.get("motivo") or "").startswith("Demasiado") else "") for x in f["opcionales"]]))
        if (f.get("errantes") or "").strip():
            A(("h", 3, "Encuentros errantes, en este orden")); A(("casillas", [(f"errante_{k + 1}", _punto(T(x.strip()))) for k, x in enumerate(t for t in f["errantes"].split("\n") if t.strip())]))
    A(("h", 1, "Lotes de tesoro"))
    A(("p", f"Cada lote vale {P['pg_lote']} PG si al final está en poder de un héroe vivo o revivido. Una moneda de oro da 1 PX."))
    A(("tabla", ["", "Lote", "Dónde está", "Qué es", "mo", "Pág."], [[chk("lote_" + x["id"]), f"**{x['id']}**" + ("\n*excepcional*" if x["tipo"] == "excepcional" else ""), T(x["ubicacion"]) + (f"\n*Si no pasan por ahí:* {T(x['reubicable'])}" if (x.get("reubicable") or "").strip() else ""),
        T(x["contenido"]) + (f"\n*{T(x['condicion'])}*" if (x.get("condicion") or DE_SERIE).strip() != DE_SERIE else ""), mil(x["mo"] or 0), str(x.get("pag") or "")] for x in f["lotes"]] + [["", "", "**Total**", "", f"**{mil(c['tesoro'])}**", ""]], [5, 13, 32, 34, 10, 6], True))
    mag = f.get("magicos") or []
    if mag:
        A(("h", 2, "Objetos mágicos")); A(("p", "No son lotes ni dan PX. Se asignan por este orden, con el procedimiento del apartado 8.3 del reglamento."))
        A(("tabla", ["", "Objeto", "Dónde está", "Se reparte", "Pág."], [[chk(f"objeto_{k + 1}"), T(m["nombre"]), T(m.get("donde") or "—"), ("Sí" + (", consumible" if m.get("consumible") else "") if m.get("reparto") else "No") + (f". {T(m['nota'])}" if m.get("nota") else ""), str(m.get("pag") or "")] for k, m in enumerate(mag)], [5, 34, 32, 23, 6], True))
    dec = [a for a in f["ambiguedades"] if a.get("hecha") and not a.get("descartada")]; sin = [a for a in f["ambiguedades"] if not a.get("hecha")]
    if dec or sin:
        A(("h", 1, "Ambigüedades cerradas")); A(("p", "Lo que el texto deja abierto se juega así en todas las mesas."))
        for a in dec:
            A(("p", f"**{T(a.get('donde') or a['titulo'])}{_pag(a.get('pag'))}.** {T(a['titulo']) + ': ' if a.get('donde') else ''}{_punto(T(a['decision']))}"))
        if sin:
            A(("caja", f"Quedan {len(sin)} sin decidir: " + "; ".join(f"{T(a['titulo'])[:1].lower() + T(a['titulo'])[1:]} ({T(a.get('donde') or 'general')}{', pág. ' + str(a['pag']) if a.get('pag') else ''})" for a in sin[:12]) + ("…" if len(sin) > 12 else ".")))
    A(("h", 1, "Criterios fijados"))
    for x in f["criterios"]:
        if (x.get("pregunta") or "").strip():
            A(("p", f"**{T(x['pregunta'].strip())}** {_punto(T(x.get('respuesta')))}"))
    if f["objetivos"]:
        A(("h", 1, "Objetivos personales")); A(("p", "Uno por héroe como máximo, por sorteo y en secreto."))
        A(("casillas", [(f"objetivo_{k + 1}", f"**OP{k + 1}, {x['pg']} PG.** {_punto(T(x['condicion']))}") for k, x in enumerate(f["objetivos"])]))
    A(("h", 1, "Final de la partida"))
    A(("p", f"Avisa a {P['aviso']} minutos del límite. Si el tiempo se acaba en mitad de un combate, se juegan como mucho {P['asaltos']} asaltos más."))
    A(("p", "**Si se acaba el tiempo.** " + _punto(T(f["final_por_tiempo"])))); A(("p", "**Entrada de un relevo.** " + _punto(T(f["relevos"]))))
    if (f.get("favor") or "").strip():
        A(("p", "**Favor especial (1 de Renombre).** " + _punto(T(f["favor"]))))
    A(("p", f"**Informe.** Se registra en la web en un plazo de {P['plazo']} {'día' if P['plazo'] == 1 else 'días'}. Cada muerte resta {P['pen_muerte']} PG a su jugador."))
    if P["d_presupuesto"]:
        A(("h", 2, "Presupuesto de oro y PX"))
        A(("tabla", ["", "Previsto", "Aquí"], [["Tesoro", mil(pre["tesoro"]), mil(c["tesoro"])], ["Encuentros", "—", mil(c["px_encuentros"])], ["Misión", "lo que falte", mil(sum(c["mision"].values()))], ["**Total de PX**", f"**{mil(pre['px'])}**", f"**{mil(c['px_total'])}**"]], [40, 32, 28], False))
        A(("p", f"Con todo conseguido, cada uno de {c['heroes']} héroes gana unos {mil(c['px_heroe'])} PX."))
    if P["d_opcionales"]:
        k = "AME" if f["rama"] == "aventuras" else "CRM"
        A(("h", 1, "Reglas opcionales de los manuales")); A(("tabla", ["Regla", "Dónde", "En la liga"], [[r, "; ".join(x for x in d.split("; ") if x.startswith(k)), v] for r, d, v in OPCIONALES if k in d], [42, 20, 38], True))
    if P["d_pregenerados"] and f["pregenerados"]:
        A(("h", 1, "Pregenerados")); A(("p", "Cada uno tiene su hoja aparte, para dársela al jugador."))
        A(("tabla", ["Héroe", "FUE", "DES", "CON", "INT", "SAB", "CAR", "PG", "CA", "BA", "Salvaciones", "Equipo y conjuros"], [[f"**{T(x['nombre'])}**\n{x['clase']} de nivel {x['nivel']}"] + [str(x["car"].get(k, "")) for k in liga.CARAC] + [str(x["pg"]), str(x.get("ca", "")), f"{int(x['ba'] or 0):+d}", T(x.get("ts") or ""), T(x.get("equipo") or "")[:1].upper() + T(x.get("equipo") or "")[1:] + (f"\n*Conjuros:* {T(x['conjuros'])}" if x.get("conjuros") else "")]
            for x in f["pregenerados"]], [18, 5.6, 5.6, 5.8, 5.6, 5.6, 5.6, 5, 5, 5, 13, 20], True))
        A(("p", ("Salvaciones por este orden: veneno, varitas, parálisis, aliento y conjuros. " if f["rama"] == "aventuras" else "") + "Las características usan el arreglo fijo de la liga y los PG, la regla del apartado 4 del reglamento."))
    vs = [v for v in f.get("versiones") or [] if v.get("nota") or v.get("cambios")]
    if vs:
        A(("h", 1, "Historial de versiones")); A(("tabla", ["Versión", "Fecha", "Qué cambia"], [[f"**{v['version']}**", "/".join(reversed(v["fecha"].split("-"))), T("; ".join(x for x in [v.get("nota")] + (v.get("cambios") or [])[:12] if x))] for v in reversed(vs[-8:])], [14, 18, 68], True))
    if P["d_notas"]:
        A(("notas", "Notas del máster", "notas"))
    return B


def datos_portada(f, c):
    P = lp.de(f); col = P["color"] if P["color"] != "rango" else None
    from .liga_pdf import POR_RANGO
    gan = (f.get("gancho") or "").strip() or f"Ficha de competición con hitos, encuentros, tesoro y criterios ya decididos, para que todas las mesas jueguen la misma aventura. Contiene sus secretos: es solo para el máster."
    return {"titulo": f["titulo"], "liga": P["liga"], "codigo": c["codigo"], "subtitulo": f"AVENTURA PARA PERSONAJES DE NIVEL {niveles(f).upper()}", "banda": ["Ficha de competición para", JUEGO[f["rama"]]], "gancho": gan, "color": col or POR_RANGO[int(f["rango"])]}


def imagen_portada(carpeta):
    r = os.path.join(carpeta, "portada.jpg") if carpeta else ""
    return r if r and os.path.isfile(r) else None


def _creditos(g, f, c, P):
    """Segunda página: título, créditos e índice. El índice se rellena al final, cuando se saben las páginas."""
    p = g.pagina(); t = g.lineas(f["titulo"], 34, g.ancho - 40, "u"); y = 118
    for l in t:
        g.linea(l, g.IZQ, y, g.ancho, 34, alinea="c"); y += 38
    for s, e, tam in ((P["liga"], "u", 15), (f"{c['codigo']}, versión {f['version']}", "i", 13)):
        g.linea(g.lineas(s, tam, g.ancho, e)[0], g.IZQ, y + 4, g.ancho, tam, alinea="c"); y += 22
    y += 22; g.escribe(g.IZQ, y, "Créditos", "u", 13); y += 17; o = f["original"]
    for k, v in (("Aventura original", ", ".join(x for x in (o.get("titulo"), o.get("publicacion")) if x)), ("Autoría de la aventura", o.get("autores")), ("Adaptación a competición", f.get("adaptador")), ("Prueba de juego", (f.get("prueba") or {}).get("master") if (f.get("prueba") or {}).get("hecha") else ""), ("Reglas", f"reglamento v{liga.REGLAMENTO}, rama {RAMAS[f['rama']][1]}"), ("Fecha", "/".join(reversed((f.get("creada") or "").split("-"))))):
        if v:
            for l in g.lineas(f"**{k}:** {_limpio(v)}", 11, g.ancho):
                g.linea(l, g.IZQ, y, g.ancho, 11, alinea="i"); y += 13.5
    y += 8
    for l in g.lineas("Documento de aficionados para el juego organizado. Cita páginas y no reproduce el texto de la aventura, que pertenece a sus autores.", 10, g.ancho, "i"):
        g.linea(l, g.IZQ, y, g.ancho, 10); y += 12
    return p.number, y + 28


def _indice(g, p, y):
    g.cierra(); viejo = g.p.number; p = g.p = g.doc[p]; g.escribe(g.IZQ, y, "Índice", "u", 13); y += 19; l = [x for x in g.indice if x[0] == 1]; mitad = max(1, -(-len(l) // 2))
    for k, (_, t, pg, yy) in enumerate(l):
        x = g.IZQ + (g.col + g.CALLE) * (k // mitad); yl = y + (k % mitad) * 16; n = str(pg + 1); a = g.escribe(x, yl, t, "r", 11); b = x + g.col - g.largo(n, "r", 11)
        while a + 6 < b:
            g.escribe(b - 5, yl, ".", "r", 11, (.55, .54, .52)); b -= 5
        g.escribe(x + g.col - g.largo(n, "r", 11), yl, n, "r", 11); p.insert_link({"kind": g.mu.LINK_GOTO, "from": g.mu.Rect(x, yl - 11, x + g.col, yl + 4), "page": pg, "to": g.mu.Point(0, max(0, yy - 20))})
    g.cierra(); g.p = g.doc[viejo]


def pie_de(f, c):
    return f"{c['codigo']}, {f['titulo']}, versión {f['version']}" + (", borrador" if c["errores"] or c["pendientes"] else "")


def pdf_guia(f, c, carpeta=None, solo_portada=False):
    from .liga_pdf import Motor, portada
    P = lp.de(f); g = Motor(P["letra"], P["rellenable"], f"{c['codigo']} {f['titulo']}"); cred = None
    if P["portada"] or solo_portada:
        portada(g, **datos_portada(f, c), imagen=imagen_portada(carpeta))
        if solo_portada:
            g.cierra(); return g.doc.tobytes(deflate=True)
    if P["d_indice"]:
        cred = _creditos(g, f, c, P)
    g.pagina(); bl = guia(f, c); ancha = lambda i: 0 <= i < len(bl) and bl[i][0] == "tabla" and bl[i][4]  # noqa: E731
    for i, b in enumerate(bl):
        k = b[0]
        # el titular y la entradilla de una tabla ancha, y el párrafo que la cierra, van también a lo ancho
        if k == "h" and (ancha(i + 1) or bl[min(i + 1, len(bl) - 1)][0] == "p" and ancha(i + 2)):
            g.a_lo_ancho(b[2], b[1])
        elif k == "p" and (ancha(i + 1) or ancha(i - 1)):
            g.a_lo_ancho(b[1])
        elif k == "h":
            g.titular(b[2], b[1])
        elif k == "p":
            g.parrafo(b[1])
        elif k == "caja":
            g.recuadro(b[1])
        elif k == "ul":
            for x in b[1]:
                g.parrafo(x, sangria=11, vineta="■", despues=2.5)
            g.hueco(6)
        elif k == "casillas":
            for n, x in b[1]:
                g.parrafo(x, sangria=16, casilla=n, despues=3, alinea="i")
            g.hueco(5)
        elif k == "ficha":
            g.titular(b[1], 3); g.parrafo(b[2], despues=3)
        elif k == "campo":
            g.fila_campo(b[1], b[2], b[3]); g.hueco(5)
        elif k == "tabla":
            g.tabla(b[1], b[2], b[3], ancha=b[4])
        elif k == "notas":
            g.vuelca()
            if g.fin - g.y < 200:
                g.pagina()
            g.titular(b[1], 1); g.vuelca(); g.campo("texto", b[2], (g.IZQ, g.y - 4, g.IZQ + g.ancho, g.fin), tam=11, varias=True)
            if not g.rellenable:
                for yy in range(int(g.y) + 14, int(g.fin), 20):
                    g.p.draw_line((g.IZQ, yy), (g.IZQ + g.ancho, yy), color=(.7, .69, .67), width=.4)
            g.y = g.fin
    g.vuelca()
    if cred:
        _indice(g, *cred)
    return g.bytes(pie_de(f, c))


def nombre_archivo(f, c, para, ext):
    base = re.sub(r"[^\w\- ]+", "", f"{c['codigo']} {f['titulo']}").strip()[:80]
    return base + ("" if para == "master" else " " + dict(DOCS)[para].lower()) + "." + ext


def generar(f, formato, para="master", carpeta=None):
    """→ (bytes, tipo MIME, nombre de archivo)"""
    from . import liga_hojas as hojas
    c = liga.calcular(f)
    if formato == "json":
        return json.dumps(liga.exportar(f, c), ensure_ascii=False, indent=2).encode("utf-8"), "application/json; charset=utf-8", nombre_archivo(f, c, "master", "json")
    if formato == "docx":
        from . import liga_word
        return liga_word.guia(f, c, carpeta), "application/vnd.openxmlformats-officedocument.wordprocessingml.document", nombre_archivo(f, c, "master", "docx")
    if formato == "zip":
        import io, zipfile
        b = io.BytesIO()
        with zipfile.ZipFile(b, "w", zipfile.ZIP_DEFLATED) as z:
            for d, _ in DOCS:
                x = generar(f, "pdf", d, carpeta); z.writestr(x[2], x[0])
            for e in ("docx", "json"):
                x = generar(f, e, "master", carpeta); z.writestr(x[2], x[0])
        return b.getvalue(), "application/zip", nombre_archivo(f, c, "master", "zip")
    hacer = {"informe": hojas.informe, "pregenerados": hojas.pregenerados, "cronica": hojas.cronica}.get(para)
    return (hacer(f, c) if hacer else pdf_guia(f, c, carpeta)), "application/pdf", nombre_archivo(f, c, para if hacer else "master", "pdf")
