"""Documentos de una Ficha de Liga: la guía del máster (vista previa, PDF y Word) y la hoja para el informe de mesa."""
import datetime, html, io, re, zipfile
from xml.sax.saxutils import escape

from . import liga
from .liga import ESCALONES, RAMAS, RANGOS, mil

e = lambda t: html.escape(str(t if t is not None else ""), quote=False)  # noqa: E731


def _coma(x):
    return f"{float(x):g}".replace(".", ",")


def _min(t):
    return re.sub(r"(^|; )([A-ZÁÉÍÓÚÑ])", lambda m: m.group(1) + m.group(2).lower(), t).rstrip(".")


def _pag(p):
    return str(p) if p else "—"


def bloques(f, c=None, para="master"):
    """El documento como lista de bloques: ("t", título), ("h", nivel, texto), ("p", texto), ("aviso", texto), ("ul", [..]), ("casillas", [..]),
    ("tabla", cabeceras, filas, anchos %), ("salto",). En los textos, **negrita**."""
    c = c or liga.calcular(f); pre = c["presupuesto"]; B = []
    mons = {m["id"]: m for m in f["criaturas"]}
    A = B.append
    if para == "informe":
        _informe(f, c, B); return B
    borrador = c["errores"] or c["pendientes"]
    A(("t", f["titulo"], f"Ficha de Liga {c['codigo']}, versión {f['version']}"))
    A(("aviso", "Contiene los secretos de la aventura. Es solo para el máster."))
    if borrador:
        n = len(c["errores"]); A(("aviso", "**Borrador, no apto para competir.** " + (f"Incumple {n} {'regla' if n == 1 else 'reglas'} del reglamento. " if n else "") + ("Pendiente: " + "; ".join(x["t"] for x in c["pendientes"]) + "." if c["pendientes"] else "")))
    o = f["original"]
    A(("h", 1, "Datos generales"))
    filas = [["Aventura original", ", ".join(x for x in (o.get("titulo"), o.get("publicacion"), o.get("autores")) if x) or "—"], ["Páginas que se usan", o.get("paginas") or "—"], ["Rama", RAMAS[f["rama"]][1]],
             ["Rango y nivel de diseño", f"R{f['rango']} (niveles {RANGOS[int(f['rango'])][0]} a {RANGOS[int(f['rango'])][1]}{' o más' if int(f['rango']) == 4 else ''}), diseñada para nivel {pre['nivel_diseno']}"], ["Duración", f"{_coma(f['duracion'])} horas de juego"], ["Jugadores", "De 3 a 7"],
             ["Letalidad declarada", f["letalidad"].capitalize()], ["Factor", _coma(f["factor"])]]
    if f.get("adaptador"):
        filas.append(["Adaptación", f["adaptador"]])
    A(("tabla", None, filas, [30, 70]))
    A(("p", "Esta ficha no sustituye a la aventura: hay que tenerla delante. Los números de página son los del PDF original."))
    if (f.get("resumen") or "").strip():
        A(("h", 1, "Resumen para el máster"))
        for x in f["resumen"].split("\n"):
            if x.strip(): A(("p", x.strip()))
    cons = [x for x in f.get("consideraciones") or [] if x.strip()]
    if cons:
        A(("h", 1, "Consideraciones de esta aventura")); A(("ul", cons))
    A(("h", 1, "Antes de empezar"))
    L = RANGOS[int(f["rango"])][0]
    A(("casillas", ["Leer la ficha completa y las erratas vigentes", "Preguntar si alguien ha jugado, dirigido o leído la aventura", "Comprobar que los héroes están validados, en su rango y con la última Hoja de Crónica cerrada", "Revisar los objetos que lleva cada uno",
                    "Calcular los Puntos de Desafío y fijar el escalón", "Preguntar por el modo heroico"] + (["Sortear los objetivos personales"] if f["objetivos"] else [])))
    A(("p", f"**Puntos de Desafío.** Cada héroe aporta 1 si está por debajo de nivel {L}, 2 a nivel {L}, 3 a nivel {L + 1}, 4 a nivel {L + 2} y 6 a partir de nivel {L + 3}. Con 3 jugadores se añade un pregenerado de nivel {L}."))
    A(("tabla", ["Total de la mesa", "11 o menos", "De 12 a 17", "De 18 a 21", "22 o más"], [["Escalón"] + [n for _, n, _ in ESCALONES]], [24, 19, 19, 19, 19]))
    A(("h", 1, "Hitos (40 + 10 PG)"))
    A(("tabla", ["Hito", "Estado que se comprueba", "PG", "Momento", "PX de misión"], [[h["id"], h["enunciado"] + (f"\n**Parcial ({int(h['pg']) // 2} PG):** {h['parcial']}" if h.get("parcial") else "") + ("\nAsegura la zona: los cuerpos se pueden recuperar." if h.get("zona_asegurada") else ""), h["pg"],
        "Al ocurrir" if h["momento"] == "inmediato" else "Al final", mil(c["mision"][h["id"]])] for h in f["hitos"]], [8, 58, 8, 13, 13]))
    A(("h", 1, "Encuentros clave (20 PG)"))
    A(("tabla", ["Encuentro", "Pág.", "PG", "PX"] + [n for _, n, _ in ESCALONES], [[f"**{x['id']}** {x['nombre']}", _pag(x.get("pag")), x["pg"], mil(c["encuentros"][x["id"]]["px"])] + [c["encuentros"][x["id"]]["escalado"][k] for k, _, _ in ESCALONES] for x in f["encuentros"]], [22, 6, 5, 7, 15, 15, 15, 15]))
    A(("p", "Los PX son los mismos en los cuatro escalones. El encuentro cuenta como superado, y da sus PX, aunque no se combata."))
    listas = [tuple("; ".join(t.strip() for t in x[k] if t.strip()) for k in ("superado", "no_supera")) for x in f["encuentros"]]
    comun = max(set(listas), key=listas.count) if listas else None
    if comun and listas.count(comun) > 1 and comun[0]:
        A(("p", f"**Lo supera**, si no se dice otra cosa: {_min(comun[0])}."))
        if comun[1]:
            A(("p", f"**No lo supera:** {_min(comun[1])}."))
    else:
        comun = None
    for x, ls in zip(f["encuentros"], listas):
        if ls == comun and not (x.get("formas") or "").strip() and not (x.get("notas") or "").strip():
            continue
        A(("h", 2, f"{x['id']}. {x['nombre']}"))
        if ls != comun:
            A(("p", f"**Lo supera:** {_min(ls[0])}."))
            if ls[1]:
                A(("p", f"**No lo supera:** {_min(ls[1])}."))
        fo = [t.strip() for t in (x.get("formas") or "").split("\n") if t.strip()]
        if fo:
            A(("p", ("**Bloquea el avance. Formas de superarlo:** " if x.get("bloquea") else "**Formas de superarlo:** ") + "; ".join(fo) + "."))
        if (x.get("notas") or "").strip():
            A(("p", "**Nota:** " + x["notas"].strip()))
    usados = [q["id"] for x in f["encuentros"] + f.get("opcionales", []) for q in x.get("criaturas") or []]
    cr = [m for m in f["criaturas"] if m["id"] in usados]
    if cr:
        A(("h", 1, "Criaturas"))
        A(("tabla", ["Criatura", "DG", "PG", "CA", "BA", "Ataques", "TS", "Mov.", "Moral", "PX", "Pág."], [[f"**{m['nombre']}**" + (f"\n{', '.join(m['peligros']).capitalize()}" if m.get("peligros") else ""), liga.dg_texto(m["dg"], m.get("dg_bonus")), "/".join(map(str, m["pgs"])) if m.get("pgs") else m["pg"], m["ca"] if m["ca"] is not None else "—",
            f"+{m['ba']}" if isinstance(m.get("ba"), int) and m["ba"] >= 0 else m.get("ba") or "—", m.get("ataques") or "—", m.get("ts") or "—", m.get("mov") or "—", m.get("moral") if m.get("moral") is not None else "—", mil(c["criaturas"][m["id"]]), _pag(m.get("pag"))] for m in cr], [19, 6, 8, 5, 5, 20, 9, 8, 8, 6, 6]))
        A(("p", "Los puntos de golpe son fijos en todas las mesas." + (" Los PX de Crónicas ya incluyen DG × PG." if f["rama"] == "cronicas" else "")))
    A(("h", 1, "Lotes de tesoro (20 PG)"))
    A(("tabla", ["Lote", "Dónde", "Qué es", "mo", "Pág."], [[f"**{x['id']}**" + ("\nExcepcional" if x["tipo"] == "excepcional" else ""), x["ubicacion"] + (f"\nReubicable: {x['reubicable']}" if x.get("reubicable") else ""), x["contenido"] + (f"\n{x['condicion']}" if x.get("condicion") and x["condicion"] != "En poder de un héroe vivo o revivido al final de la aventura" else ""), mil(x["mo"]), _pag(x.get("pag"))] for x in f["lotes"]] + [["**Total**", "", "", f"**{mil(c['tesoro'])}**", ""]], [14, 32, 38, 9, 7]))
    A(("p", "Cada lote vale 2 PG si al final está en poder de un héroe vivo o revivido. 1 mo da 1 PX."))
    mag = f.get("magicos") or []
    if mag:
        A(("h", 2, "Objetos mágicos"))
        A(("p", "No son lotes ni dan PX. Se reparten con el procedimiento del apartado 8.3 del reglamento, por este orden."))
        A(("tabla", ["Objeto", "Dónde", "Pág.", "Se reparte"], [[m["nombre"], m.get("donde") or "—", _pag(m.get("pag")), ("Sí" + (", consumible" if m.get("consumible") else "") if m.get("reparto") else "No") + (f". {m['nota']}" if m.get("nota") else "")] for m in mag], [34, 34, 8, 24]))
    dec = [a for a in f["ambiguedades"] if a.get("hecha") and not a.get("descartada")]; sin = [a for a in f["ambiguedades"] if not a.get("hecha")]
    if dec or sin:
        A(("h", 1, "Ambigüedades cerradas"))
        A(("p", "Lo que el texto deja abierto se juega así en todas las mesas."))
        if dec:
            A(("tabla", ["Pág.", "Dónde", "Qué dejaba abierto", "Se juega así"], [[_pag(a.get("pag")), a.get("donde") or "", a["titulo"], a["decision"]] for a in dec], [7, 25, 25, 43]))
        if sin:
            A(("aviso", f"Quedan {len(sin)} sin decidir: " + "; ".join(f"{a['titulo'].lower()} ({a.get('donde') or 'general'}{', pág. ' + str(a['pag']) if a.get('pag') else ''})" for a in sin[:12]) + ("…" if len(sin) > 12 else ".")))
    if f.get("opcionales") or (f.get("errantes") or "").strip():
        A(("h", 1, "Contenido opcional y encuentros errantes"))
        if f.get("opcionales"):
            A(("p", "Sigue en la aventura, pero no puntúa ni da PX."))
            A(("ul", [f"{x['nombre']}" + (f" (pág. {x['pag']})" if x.get("pag") else "") + (f". {x['motivo']}" if x.get("motivo") else "") for x in f["opcionales"]]))
        if (f.get("errantes") or "").strip():
            A(("p", "**Errantes, en secuencia fija:**")); A(("ul", [x.strip() for x in f["errantes"].split("\n") if x.strip()]))
    A(("h", 1, "Presupuesto de oro y PX"))
    A(("tabla", ["Concepto", "Presupuesto", "Esta aventura"], [["Tesoro (mo y PX)", f"{mil(pre['tesoro'])} (de {mil(pre['min'])} a {mil(pre['max'])})", mil(c["tesoro"])], ["PX de encuentros", "Los del manual", mil(c["px_encuentros"])], ["PX de misión", "Lo que falta", mil(sum(c["mision"].values()))], ["**Total**", f"**{mil(pre['px'])}**", f"**{mil(c['px_total'])}**"]], [40, 32, 28]))
    A(("p", f"Con todo conseguido, cada uno de cinco héroes gana unos {mil(c['px_heroe'])} PX."))
    if f["objetivos"]:
        A(("h", 1, "Objetivos personales")); A(("p", "Uno por héroe como máximo, por sorteo y en secreto."))
        A(("tabla", ["", "Condición", "PG"], [[f"OP{k + 1}", x["condicion"], x["pg"]] for k, x in enumerate(f["objetivos"])], [10, 78, 12]))
    A(("h", 1, "Criterios fijados"))
    A(("tabla", ["Pregunta", "Respuesta"], [[x["pregunta"], x["respuesta"]] for x in f["criterios"] if x.get("pregunta")], [42, 58]))
    A(("h", 1, "Final, relevos y favores"))
    A(("p", "**Si se acaba el tiempo.** " + (f["final_por_tiempo"] or ""))); A(("p", "**Entrada de un relevo.** " + (f["relevos"] or "")))
    if (f.get("favor") or "").strip():
        A(("p", "**Favor especial (1 de Renombre).** " + f["favor"]))
    A(("p", "**Avisa** a 15 minutos del límite. Si el tiempo se acaba en mitad de un combate, se juegan como mucho 3 asaltos más."))
    if f["pregenerados"]:
        A(("h", 1, "Pregenerados"))
        A(("tabla", ["Héroe", "FUE", "DES", "CON", "INT", "SAB", "CAR", "PG", "BA", "Salvaciones", "Equipo y conjuros"], [[f"**{x['nombre']}**\n{x['clase']} de nivel {x['nivel']}"] + [x["car"].get(k, "") for k in liga.CARAC] + [x["pg"], f"+{x['ba']}", x.get("ts") or "", (x.get("equipo") or "").capitalize() + (f"\nConjuros: {x['conjuros']}" if x.get("conjuros") else "")] for x in f["pregenerados"]], [18, 6, 6, 6, 6, 6, 6, 5, 5, 15, 21]))
        if f["rama"] == "aventuras":
            A(("p", "Salvaciones por este orden: veneno, varitas, parálisis, aliento y conjuros. Características con el arreglo fijo de la liga y PG según el apartado 4 del reglamento."))
        else:
            A(("p", "Características con el arreglo fijo de la liga y PG según el apartado 4 del reglamento."))
    return B


def _informe(f, c, B):
    """Hoja en blanco para apuntar en la mesa lo que luego pide el informe de la web."""
    A = B.append; r = "☐"
    A(("t", "Informe de mesa", f"{c['codigo']}  {f['titulo']}, versión {f['version']}"))
    A(("tabla", None, [["Fecha", "", "Máster", ""], ["Presencial u online", "", "Compañía", ""], ["Puntos de Desafío", "", "Escalón", ""], ["Modo heroico", "☐ Sí   ☐ No", "Duración real", ""]], [20, 30, 20, 30]))
    A(("h", 1, "Mesa"))
    A(("tabla", ["Jugador", "Héroe", "Nivel", "Objetivo personal", "Muertes (dónde)", "Vía", "Notas"], [[""] * 7 for _ in range(7)], [17, 17, 7, 15, 16, 6, 22]))
    A(("h", 1, "Hitos")); A(("p", "Apunta en «Orden» el número de paso en que se logró cada hito inmediato y cada encuentro."))
    A(("tabla", ["", "Hito", "PG", "Logrado", "Parcial", "Orden"], [[h["id"], h["enunciado"], h["pg"], r, r if h.get("parcial") else "—", "" if h["momento"] == "inmediato" else "final"] for h in f["hitos"]], [7, 57, 7, 10, 9, 10]))
    A(("h", 1, "Encuentros"))
    A(("tabla", ["", "Encuentro", "PG", "PX", "Superado", "Orden"], [[x["id"], x["nombre"], x["pg"], mil(c["encuentros"][x["id"]]["px"]), r, ""] for x in f["encuentros"]], [7, 53, 7, 11, 12, 10]))
    A(("h", 1, "Lotes en poder del grupo al final"))
    A(("tabla", ["", "Dónde", "mo", "Lo tienen"], [[x["id"], x["ubicacion"], mil(x["mo"]), r] for x in f["lotes"]], [8, 64, 14, 14]))
    A(("h", 1, "Votación de reconocimiento")); A(("p", "Cada jugador ordena en secreto a los demás, del mejor al peor. El máster no vota."))
    A(("tabla", ["Votante", "1.º", "2.º", "3.º", "4.º", "5.º", "6.º"], [[""] * 7 for _ in range(7)], [22, 13, 13, 13, 13, 13, 13]))
    A(("h", 1, "Decisiones improvisadas e incidencias")); A(("tabla", None, [[""]] * 6, [100]))


# ------------------------------------------------------------------ HTML y PDF
CSS = """body{font-family:sans-serif;font-size:9.5pt;line-height:1.4;color:#17232d}h1{font-size:14pt;color:#1d5f96;margin:16pt 0 5pt;border-bottom:1pt solid #1d5f96;padding-bottom:2pt}h2{font-size:10.5pt;margin:9pt 0 2pt}
.tit{font-size:22pt;font-weight:bold;color:#1d5f96;margin:0}.sub{font-size:11pt;color:#4d606e;margin:2pt 0 8pt}p{margin:3pt 0 5pt}table{border-collapse:collapse;width:100%;margin:4pt 0 8pt}td,th{border:0.6pt solid #b8c8d4;padding:3pt 4pt;text-align:left;vertical-align:top;font-size:8.6pt}
th{background-color:#e2eef8;font-weight:bold}ul{margin:3pt 0 6pt;padding-left:15pt}li{margin:0 0 2pt}.aviso{background-color:#fdf0cf;padding:5pt 7pt;margin:4pt 0 7pt}"""


def _neg(t):
    return re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", e(t)).replace("\n", "<br>")


def cuerpo_html(bl):
    o = []
    for b in bl:
        k = b[0]
        if k == "t":
            o.append(f'<p class="tit">{e(b[1])}</p><p class="sub">{e(b[2])}</p>')
        elif k == "h":
            o.append(f"<h{b[1]}>{e(b[2])}</h{b[1]}>")
        elif k == "p":
            o.append(f"<p>{_neg(b[1])}</p>")
        elif k == "aviso":
            o.append(f'<p class="aviso">{_neg(b[1])}</p>')
        elif k in ("ul", "casillas"):
            o.append("<ul>" + "".join(f"<li>{_neg(x)}</li>" for x in b[1]) + "</ul>")
        elif k == "tabla":
            cab, filas, an = b[1:]
            o.append("<table>" + ("<tr>" + "".join(f'<th style="width:{w}%">{_neg(x)}</th>' for x, w in zip(cab, an)) + "</tr>" if cab else "")
                     + "".join("<tr>" + "".join(f'<td style="width:{w}%">{_neg(x) or "&nbsp;"}</td>' for x, w in zip(r, an)) + "</tr>" for r in filas) + "</table>")
    return "".join(o)


def a_html(bl, titulo):
    css = CSS + "@media screen{html{background:#dfe7ed}body{max-width:780px;margin:18px auto;background:#fff;padding:42px 50px;font-size:14.5px}td,th{font-size:13px}h1{font-size:21px}h2{font-size:16px}.tit{font-size:34px}.sub{font-size:16px}}@media print{h1,h2{break-after:avoid}tr{break-inside:avoid}}@media (max-width:640px){body{padding:16px;margin:0;overflow-x:auto}}"
    return f'<!doctype html><html lang="es"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{e(titulo)}</title><style>{css}</style></head><body>{cuerpo_html(bl)}</body></html>'


AZUL, TINTA, GRIS, LINEA = (.114, .373, .588), (.09, .137, .176), (.3, .376, .431), (.72, .78, .83)


class _Pagina:
    """Maquetador sencillo sobre PyMuPDF: párrafos con negritas, listas y tablas con cabecera repetida que no parten las filas."""
    IZQ, ARR, ABA = 42, 44, 52

    def __init__(self):
        import pymupdf
        self.mu = pymupdf; self.doc = pymupdf.open(); self.f = {False: pymupdf.Font("helv"), True: pymupdf.Font("hebo")}
        self.hoja = pymupdf.paper_rect("a4"); self.ancho = self.hoja.width - 2 * self.IZQ; self.fin = self.hoja.height - self.ABA
        self.p = None; self.anchos = {}; self.nueva()

    def _cierra(self):
        if self.p is not None:
            for (col, tw) in self.tw.items():
                tw.write_text(self.p, color=col)

    def nueva(self):
        self._cierra(); self.p = self.doc.new_page(width=self.hoja.width, height=self.hoja.height); self.tw = {}; self.y = self.ARR

    def largo(self, t, tam, neg):
        k = (t, neg)
        if k not in self.anchos:
            self.anchos[k] = self.f[neg].text_length(t, fontsize=1)
        return self.anchos[k] * tam

    def lineas(self, t, tam, ancho, negrita=False):
        """Parte el texto en líneas de [(trozo, negrita)]."""
        out = []
        for parr in str(t if t is not None else "").split("\n"):
            lin, w = [], 0
            for k, tr in enumerate(re.split(r"\*\*(.+?)\*\*", parr)):
                neg = negrita or bool(k % 2)
                for pal in re.findall(r"\S+\s*|\s+", tr):
                    solo = pal.rstrip(); lp = self.largo(solo, tam, neg)
                    if lin and w + lp > ancho:
                        out.append(lin); lin, w = [], 0
                    while lp > ancho and len(solo) > 1:          # palabra más larga que la columna
                        n = max(1, next((i for i in range(min(len(solo), int(ancho / tam * 4) + 2), 0, -1) if self.largo(solo[:i], tam, neg) <= ancho), 1))
                        out.append([(solo[:n], neg)]); solo = pal = solo[n:]; lp = self.largo(solo, tam, neg)
                    lin.append((pal, neg)); w += self.largo(pal, tam, neg)
            out.append(lin)
        return out

    def pinta(self, lin, x, y, tam, color=TINTA):
        for t, neg in lin:
            for k, tr in enumerate(re.split("(☐)", t)):
                if tr == "☐":
                    self.p.draw_rect(self.mu.Rect(x, y - tam * .78, x + tam * .8, y + tam * .02), color=GRIS, width=.7); x += tam * 1.05
                elif tr:
                    if color not in self.tw:
                        self.tw[color] = self.mu.TextWriter(self.hoja)
                    self.tw[color].append((x, y), tr, font=self.f[neg], fontsize=tam); x += self.largo(tr, tam, neg)

    def parrafo(self, t, tam=9.5, color=TINTA, neg=False, antes=0, despues=5, sangria=0, vin=None, fondo=None, junto=0):
        ls = self.lineas(t, tam, self.ancho - sangria - (14 if fondo else 0), neg); alto = tam * 1.38
        if self.y > self.ARR:
            self.y += antes
        if self.y + alto * min(len(ls), 40 if fondo else 2) + junto + (10 if fondo else 0) > self.fin:
            self.nueva()
        if fondo:
            self.p.draw_rect(self.mu.Rect(self.IZQ, self.y, self.IZQ + self.ancho, self.y + alto * len(ls) + 10), color=None, fill=fondo); self.y += 5
        for k, l in enumerate(ls):
            if self.y + alto > self.fin:
                self.nueva()
            if vin and not k:
                self.pinta([(vin, False)], self.IZQ + sangria - 11, self.y + tam, tam, color)
            self.pinta(l, self.IZQ + sangria + (7 if fondo else 0), self.y + tam, tam, color); self.y += alto
        self.y += despues + (5 if fondo else 0)

    def tabla(self, cab, filas, anchos, tam=8.6):
        xs = [self.IZQ]
        for w in anchos:
            xs.append(xs[-1] + self.ancho * w / sum(anchos))
        alto = tam * 1.3
        def mide(r, neg=False):
            c = [self.lineas(t, tam, xs[k + 1] - xs[k] - 7, neg) for k, t in enumerate(r)]
            return c, max(max(len(l) for l in c) * alto + 6, 17)
        def fila(c, h, fondo=None):
            for k, l in enumerate(c):
                self.p.draw_rect(self.mu.Rect(xs[k], self.y, xs[k + 1], self.y + h), color=LINEA, width=.6, fill=fondo)
                for j, x in enumerate(l):
                    self.pinta(x, xs[k] + 3.5, self.y + 3 + tam * .95 + j * alto, tam)
            self.y += h
        cb = mide(cab, True) if cab else None
        pinta_cab = lambda: cb and fila(*cb, (.886, .933, .973))  # noqa: E731
        med = [mide(r) for r in filas]
        if self.y + (cb[1] if cb else 0) + (med[0][1] if med else 0) > self.fin:
            self.nueva()
        pinta_cab()
        util = self.fin - self.ARR - (cb[1] if cb else 0)
        for c, h in med:
            while h > util:                                       # una fila más alta que la página se parte
                n = int((util - 6) // alto)
                if self.y > self.ARR + (cb[1] if cb else 0) + 1:
                    self.nueva(); pinta_cab()
                fila([l[:n] for l in c], util); c = [l[n:] or [[]] for l in c]; h = max(len(l) for l in c) * alto + 6; self.nueva(); pinta_cab()
            if self.y + h > self.fin:
                self.nueva(); pinta_cab()
            fila(c, h)
        self.y += 9


def a_pdf(bl, pie):
    g = _Pagina()
    for b in bl:
        k = b[0]
        if k == "t":
            g.parrafo(b[1], 22, AZUL, True, despues=1); g.parrafo(b[2], 11, GRIS, despues=8)
        elif k == "h" and b[1] == 1:
            g.parrafo(b[2], 14, AZUL, True, antes=11, despues=2, junto=46); g.p.draw_line((g.IZQ, g.y), (g.IZQ + g.ancho, g.y), color=AZUL, width=.9); g.y += 6
        elif k == "h":
            g.parrafo(b[2], 10.5, TINTA, True, antes=5, despues=2, junto=28)
        elif k == "p":
            g.parrafo(b[1])
        elif k == "aviso":
            g.parrafo(b[1], fondo=(.992, .941, .812), despues=7)
        elif k in ("ul", "casillas"):
            for x in b[1]:
                g.parrafo(x, sangria=15, vin="•" if k == "ul" else "☐", despues=1.5)
            g.y += 4
        elif k == "tabla":
            g.tabla(*b[1:])
    g._cierra()
    for n, p in enumerate(g.doc):
        tw = g.mu.TextWriter(g.hoja); t = f"{n + 1} / {len(g.doc)}"
        tw.append((g.IZQ, g.hoja.height - 26), pie[:105], font=g.f[False], fontsize=8); tw.append((g.IZQ + g.ancho - g.largo(t, 8, False), g.hoja.height - 26), t, font=g.f[False], fontsize=8)
        tw.write_text(p, color=GRIS)
    g.doc.set_metadata({"title": pie, "creator": "marca2foundry"})
    try:
        g.doc.subset_fonts()
    except Exception:       # sin fontTools: el PDF pesa algo más, nada más
        pass
    return g.doc.tobytes(garbage=3, deflate=True)


# ------------------------------------------------------------------ Word (.docx), sin dependencias
W = 'xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"'
ANCHO = 9900    # ancho útil en veinteavos de punto (A4 con márgenes de 1,8 cm)


def _runs(t, extra=""):
    o = []
    for k, trozo in enumerate(re.split(r"\*\*(.+?)\*\*", str(t if t is not None else ""))):
        if trozo:
            pr = ("<w:b/>" if k % 2 else "") + extra
            for j, l in enumerate(trozo.split("\n")):
                l = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f]", "", l)
                o.append(f"<w:r>{f'<w:rPr>{pr}</w:rPr>' if pr else ''}{'<w:br/>' if j else ''}<w:t xml:space=\"preserve\">{escape(l)}</w:t></w:r>")
    return "".join(o)


def _par(t, estilo=None, ppr="", extra=""):
    p = (f'<w:pStyle w:val="{estilo}"/>' if estilo else "") + ppr
    return f"<w:p>{f'<w:pPr>{p}</w:pPr>' if p else ''}{_runs(t, extra)}</w:p>"


def _tabla(cab, filas, an):
    g = [round(ANCHO * w / sum(an)) for w in an]
    def fila(r, c):
        som = '<w:shd w:val="clear" w:color="auto" w:fill="E2EEF8"/>' if c else ""; neg = "<w:b/>" if c else ""
        cel = "".join(f'<w:tc><w:tcPr><w:tcW w:w="{w}" w:type="dxa"/>{som}</w:tcPr>{_par(x, "Celda", "", neg)}</w:tc>' for x, w in zip(r, g))
        return f"<w:tr><w:trPr><w:cantSplit/>{'<w:tblHeader/>' if c else ''}</w:trPr>{cel}</w:tr>"
    return (f'<w:tbl><w:tblPr><w:tblStyle w:val="Rejilla"/><w:tblW w:w="{sum(g)}" w:type="dxa"/><w:tblLayout w:type="fixed"/></w:tblPr><w:tblGrid>' + "".join(f'<w:gridCol w:w="{w}"/>' for w in g) + "</w:tblGrid>"
            + (fila(cab, True) if cab else "") + "".join(fila(r, False) for r in filas) + "</w:tbl>" + _par("", None, '<w:spacing w:after="60" w:line="120" w:lineRule="exact"/>'))


ESTILOS = f"""<?xml version="1.0" encoding="UTF-8" standalone="yes"?><w:styles {W}><w:docDefaults><w:rPrDefault><w:rPr><w:rFonts w:ascii="Calibri" w:hAnsi="Calibri" w:cs="Calibri" w:eastAsia="Calibri"/><w:sz w:val="22"/><w:szCs w:val="22"/><w:lang w:val="es-ES"/></w:rPr></w:rPrDefault>
<w:pPrDefault><w:pPr><w:spacing w:after="110" w:line="264" w:lineRule="auto"/></w:pPr></w:pPrDefault></w:docDefaults><w:style w:type="paragraph" w:default="1" w:styleId="Normal"><w:name w:val="Normal"/><w:qFormat/></w:style>
<w:style w:type="paragraph" w:styleId="Title"><w:name w:val="Title"/><w:basedOn w:val="Normal"/><w:qFormat/><w:pPr><w:spacing w:after="40"/></w:pPr><w:rPr><w:b/><w:color w:val="1D5F96"/><w:sz w:val="46"/></w:rPr></w:style>
<w:style w:type="paragraph" w:styleId="Subtitle"><w:name w:val="Subtitle"/><w:basedOn w:val="Normal"/><w:qFormat/><w:pPr><w:spacing w:after="180"/></w:pPr><w:rPr><w:color w:val="4D606E"/><w:sz w:val="25"/></w:rPr></w:style>
<w:style w:type="paragraph" w:styleId="Heading1"><w:name w:val="heading 1"/><w:basedOn w:val="Normal"/><w:next w:val="Normal"/><w:qFormat/><w:pPr><w:keepNext/><w:pBdr><w:bottom w:val="single" w:sz="6" w:space="2" w:color="1D5F96"/></w:pBdr><w:spacing w:before="320" w:after="120"/><w:outlineLvl w:val="0"/></w:pPr><w:rPr><w:b/><w:color w:val="1D5F96"/><w:sz w:val="30"/></w:rPr></w:style>
<w:style w:type="paragraph" w:styleId="Heading2"><w:name w:val="heading 2"/><w:basedOn w:val="Normal"/><w:next w:val="Normal"/><w:qFormat/><w:pPr><w:keepNext/><w:spacing w:before="200" w:after="60"/><w:outlineLvl w:val="1"/></w:pPr><w:rPr><w:b/><w:sz w:val="24"/></w:rPr></w:style>
<w:style w:type="paragraph" w:styleId="ListBullet"><w:name w:val="List Bullet"/><w:basedOn w:val="Normal"/><w:pPr><w:numPr><w:ilvl w:val="0"/><w:numId w:val="1"/></w:numPr><w:spacing w:after="50"/></w:pPr></w:style>
<w:style w:type="paragraph" w:customStyle="1" w:styleId="Celda"><w:name w:val="Celda"/><w:basedOn w:val="Normal"/><w:pPr><w:spacing w:before="20" w:after="20" w:line="240" w:lineRule="auto"/></w:pPr><w:rPr><w:sz w:val="19"/></w:rPr></w:style>
<w:style w:type="paragraph" w:customStyle="1" w:styleId="Aviso"><w:name w:val="Aviso"/><w:basedOn w:val="Normal"/><w:pPr><w:shd w:val="clear" w:color="auto" w:fill="FDF0CF"/><w:spacing w:after="140"/></w:pPr></w:style>
<w:style w:type="table" w:default="1" w:styleId="TableNormal"><w:name w:val="Normal Table"/><w:tblPr><w:tblInd w:w="0" w:type="dxa"/><w:tblCellMar><w:left w:w="85" w:type="dxa"/><w:right w:w="85" w:type="dxa"/></w:tblCellMar></w:tblPr></w:style>
<w:style w:type="table" w:customStyle="1" w:styleId="Rejilla"><w:name w:val="Rejilla"/><w:basedOn w:val="TableNormal"/><w:tblPr><w:tblBorders>{"".join(f'<w:{x} w:val="single" w:sz="4" w:space="0" w:color="B8C8D4"/>' for x in ("top", "left", "bottom", "right", "insideH", "insideV"))}</w:tblBorders></w:tblPr></w:style></w:styles>"""


def a_docx(bl, pie):
    o = []
    for b in bl:
        k = b[0]
        if k == "t":
            o += [_par(b[1], "Title"), _par(b[2], "Subtitle")]
        elif k == "h":
            o.append(_par(b[2], f"Heading{b[1]}"))
        elif k == "p":
            o.append(_par(b[1]))
        elif k == "aviso":
            o.append(_par(b[1], "Aviso"))
        elif k == "ul":
            o += [_par(x, "ListBullet") for x in b[1]]
        elif k == "casillas":
            o += [_par("☐  " + x, None, '<w:spacing w:after="50"/>') for x in b[1]]
        elif k == "tabla":
            o.append(_tabla(*b[1:]))
    doc = (f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?><w:document {W}><w:body>{"".join(o)}<w:sectPr><w:footerReference w:type="default" r:id="rId3"/><w:pgSz w:w="11906" w:h="16838"/>'
           '<w:pgMar w:top="1020" w:right="1003" w:bottom="1020" w:left="1003" w:header="567" w:footer="454" w:gutter="0"/></w:sectPr></w:body></w:document>')
    gris = '<w:color w:val="4D606E"/><w:sz w:val="17"/>'
    campo = lambda c: f'<w:r><w:rPr>{gris}</w:rPr><w:fldChar w:fldCharType="begin"/></w:r><w:r><w:rPr>{gris}</w:rPr><w:instrText xml:space="preserve"> {c} </w:instrText></w:r><w:r><w:rPr>{gris}</w:rPr><w:fldChar w:fldCharType="separate"/></w:r><w:r><w:rPr>{gris}</w:rPr><w:t>1</w:t></w:r><w:r><w:rPr>{gris}</w:rPr><w:fldChar w:fldCharType="end"/></w:r>'  # noqa: E731
    pieX = f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?><w:ftr {W}><w:p><w:pPr><w:tabs><w:tab w:val="right" w:pos="{ANCHO}"/></w:tabs></w:pPr>{_runs(pie, gris)}<w:r><w:tab/></w:r>{campo("PAGE")}{_runs(" / ", gris)}{campo("NUMPAGES")}</w:p></w:ftr>'
    num = f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?><w:numbering {W}><w:abstractNum w:abstractNumId="0"><w:multiLevelType w:val="hybridMultilevel"/><w:lvl w:ilvl="0"><w:start w:val="1"/><w:numFmt w:val="bullet"/><w:lvlText w:val="•"/><w:lvlJc w:val="left"/><w:pPr><w:ind w:left="400" w:hanging="260"/></w:pPr></w:lvl></w:abstractNum><w:num w:numId="1"><w:abstractNumId w:val="0"/></w:num></w:numbering>'
    R = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"; T = "application/vnd.openxmlformats-officedocument.wordprocessingml."
    ahora = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    arch = {
        "[Content_Types].xml": f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/><Override PartName="/word/document.xml" ContentType="{T}document.main+xml"/><Override PartName="/word/styles.xml" ContentType="{T}styles+xml"/><Override PartName="/word/numbering.xml" ContentType="{T}numbering+xml"/><Override PartName="/word/footer1.xml" ContentType="{T}footer+xml"/><Override PartName="/docProps/core.xml" ContentType="application/vnd.openxmlformats-package.core-properties+xml"/></Types>',
        "_rels/.rels": f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="{R}/officeDocument" Target="word/document.xml"/><Relationship Id="rId2" Type="http://schemas.openxmlformats.org/package/2006/relationships/metadata/core-properties" Target="docProps/core.xml"/></Relationships>',
        "word/_rels/document.xml.rels": f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="{R}/styles" Target="styles.xml"/><Relationship Id="rId2" Type="{R}/numbering" Target="numbering.xml"/><Relationship Id="rId3" Type="{R}/footer" Target="footer1.xml"/></Relationships>',
        "word/document.xml": doc, "word/styles.xml": ESTILOS, "word/numbering.xml": num, "word/footer1.xml": pieX,
        "docProps/core.xml": f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?><cp:coreProperties xmlns:cp="http://schemas.openxmlformats.org/package/2006/metadata/core-properties" xmlns:dc="http://purl.org/dc/elements/1.1/" xmlns:dcterms="http://purl.org/dc/terms/" xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance"><dc:title>{escape(pie)}</dc:title><dc:creator>marca2foundry</dc:creator><dcterms:created xsi:type="dcterms:W3CDTF">{ahora}</dcterms:created></cp:coreProperties>'}
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        for n, x in arch.items():
            z.writestr(n, x)
    return buf.getvalue()


def generar(f, formato, para="master"):
    """→ (bytes, tipo MIME, nombre de archivo)"""
    c = liga.calcular(f); base = re.sub(r"[^\w\- ]+", "", f"{c['codigo']} {f['titulo']}").strip()[:80] + (" informe de mesa" if para == "informe" else "")
    pie = f"{c['codigo']}  {f['titulo']}, v{f['version']}" + ("  Borrador" if c["errores"] or c["pendientes"] else "")
    if formato == "json":
        import json
        return json.dumps(liga.exportar(f, c), ensure_ascii=False, indent=2).encode("utf-8"), "application/json; charset=utf-8", base + ".json"
    bl = bloques(f, c, para)
    if formato == "pdf":
        return a_pdf(bl, pie), "application/pdf", base + ".pdf"
    if formato == "docx":
        return a_docx(bl, pie), "application/vnd.openxmlformats-officedocument.wordprocessingml.document", base + ".docx"
    return a_html(bl, base).encode("utf-8"), "text/html; charset=utf-8", base + ".html"
