"""Hojas rellenables que acompañan a la guía: informe de mesa (con la puntuación calculada), pregenerados y Hoja de Crónica."""
import json

from . import liga, liga_param as lp
from .liga import mil, RANGOS
from .liga_doc import _limpio as T, niveles, pie_de, _coma
from .liga_pdf import Motor, NEGRO, GRIS, RAYA, CAJA

FILAS = 8
ESTADO = ["No logrado", "Logrado", "Parcial"]
VIAS = ["—", "A. Magia", "B. Templo", "C. Renombre", "D. Objeto", "E. Caridad", "F. Definitiva"]
TIPOS = ["", "Héroe", "Relevo", "Apoyo"]

# Calcula lo mismo que el algoritmo de referencia del reglamento (14.5). ES5 a propósito: lo ejecuta el lector de PDF.
GUION = r"""
var MF = %s;
var T = null;
function mfNum(n) { var c = this.getField(n); if (!c) return 0; var v = String(c.value).replace(/\s/g, '').replace(',', '.'); v = parseFloat(v); return isNaN(v) ? 0 : v; }
function mfTxt(n) { var c = this.getField(n); return c ? String(c.value) : ''; }
function mfSi(n) { var v = mfTxt(n); return v !== '' && v !== 'Off' && v !== 'false'; }
function mfRed(x) { return Math.floor(x + 0.5 + 1e-9); }
function mfTodo() {
  var i, j, k, r = {}, h = [], pd = 0, n = 0, alguno = false, LEJOS = 1e9;
  for (i = 1; i <= MF.filas; i++) {
    var tipo = mfTxt('tipo_' + i), niv = mfNum('nivel_' + i), via = mfTxt('via_' + i).charAt(0), hasta = mfTxt('hasta_' + i);
    var x = {i: i, tipo: tipo, hay: tipo !== '' && tipo !== ' ', niv: niv, muertes: mfNum('muertes_' + i), def: via === 'F', marcha: mfSi('marcha_' + i), desde: mfNum('desde_' + i), hasta: hasta.replace(/\s/g, '') === '' ? LEJOS : mfNum('hasta_' + i)};
    if ((x.def || x.marcha) && x.hasta === LEJOS) x.hasta = LEJOS - 1;
    h.push(x);
    if (x.hay && x.tipo !== 'Relevo' && niv > 0) pd += niv < MF.L ? 1 : niv === MF.L ? 2 : niv === MF.L + 1 ? 3 : niv === MF.L + 2 ? 4 : 6;
    if (x.hay && x.tipo === 'Héroe') n++;
  }
  var esc = pd === 0 ? 0 : pd < MF.pd[0] ? 1 : pd < MF.pd[1] ? 2 : pd < MF.pd[2] ? 3 : 4, her = mfSi('heroico'), her2 = her && esc > 0 && esc < 4;
  r.pd = pd || ''; r.escalon = ['', 'Débil', 'Estándar', 'Fuerte', 'Muy fuerte'][her2 ? esc + 1 : esc];
  function dentro(x, p) { return x.hay && p >= x.desde && p <= x.hasta; }
  function cuantos(p) { var c = 0, q; for (q = 0; q < h.length; q++) if (dentro(h[q], p)) c++; return Math.max(1, c); }
  var S = [], prim = true, mo = 0, lotes = 0, vivos = 0, gH = 0, gE = 0, gX = 0;
  for (j = 0; j < h.length; j++) S.push({H: 0, E: 0, px: 0});
  for (k = 0; k < MF.hitos.length; k++) {
    var t = MF.hitos[k], e = mfTxt('h_' + t[0]), v = e === 'Logrado' ? t[1] : e === 'Parcial' ? Math.floor(t[1] / 2) : 0;
    if (t[3] && e !== 'Logrado') prim = false;
    if (!v) continue;
    var p = t[2] ? LEJOS : mfNum('ho_' + t[0]); gH += v; if (e === 'Logrado') gX += t[4];
    for (j = 0; j < h.length; j++) if (dentro(h[j], p)) { S[j].H += v; if (e === 'Logrado') S[j].px += Math.floor(t[4] / cuantos(p)); }
  }
  for (k = 0; k < MF.enc.length; k++) {
    t = MF.enc[k]; if (!mfSi('e_' + t[0])) continue; p = mfNum('eo_' + t[0]); gE += t[1]; gX += t[2];
    for (j = 0; j < h.length; j++) if (dentro(h[j], p)) { S[j].E += t[1]; S[j].px += Math.floor(t[2] / cuantos(p)); }
  }
  for (k = 0; k < MF.lotes.length; k++) if (mfSi('l_' + MF.lotes[k][0])) { lotes++; mo += MF.lotes[k][1]; }
  for (j = 0; j < h.length; j++) if (h[j].hay && h[j].tipo !== 'Relevo' && !h[j].def && !h[j].marcha) vivos++;
  r.tH = gH || ''; r.tE = gE || ''; r.tL = lotes ? lotes * MF.lote : ''; r.tMo = mo || ''; r.tPx = gX + mo || '';
  var votos = [], nv = []; for (j = 0; j < h.length; j++) { votos.push(0); nv.push(0); }
  if (n > 2) for (i = 1; i <= MF.filas; i++) for (k = 1; k <= 6; k++) { var a = mfNum('v_' + i + '_' + k); if (a >= 1 && a <= MF.filas && a !== i && k <= n - 1) { votos[a - 1] += (n - 1 - k) / (n - 2); nv[a - 1]++; } }
  for (j = 0; j < h.length; j++) {
    x = h[j]; var id = '_' + x.i;
    if (!x.hay || x.tipo === 'Apoyo') { r['rH' + id] = r['rE' + id] = r['rL' + id] = r['rRM' + id] = r['rD' + id] = r['rHE' + id] = r['rP' + id] = r['r' + id] = r['px' + id] = r['mo' + id] = ''; continue; }
    var rel = x.tipo === 'Relevo', fuera = x.def || rel, sin = fuera || x.marcha;
    var L = sin ? 0 : MF.lote * lotes, op = fuera ? 0 : mfNum('op' + id), rm = fuera || !nv[j] ? 0 : mfRed(MF.rm * votos[j] / nv[j]), D = fuera || mfSi('amon' + id) ? 0 : MF.dep, HE = !sin && her && prim ? MF.he : 0;
    var P = rel ? 0 : x.muertes * MF.pen + mfNum('inc' + id) * MF.inc;
    r['rH' + id] = S[j].H; r['rE' + id] = S[j].E; r['rL' + id] = L; r['rRM' + id] = rm; r['rD' + id] = D; r['rHE' + id] = HE; r['rP' + id] = P;
    r['r' + id] = mfRed(Math.max(0, S[j].H + S[j].E + L + op + rm + D + HE - P) * MF.f);
    r['px' + id] = rel ? 0 : S[j].px + (sin || !vivos ? 0 : Math.floor(mo / vivos)); r['mo' + id] = rel || sin || !vivos ? 0 : Math.floor(mo / vivos);
  }
  return r;
}
function mfDa(k) { if (k === 'pd' || !T) T = mfTodo(); var v = T[k]; return v === undefined || v === null ? '' : v; }
"""


def _calc(k):
    return f"event.value = mfDa('{k}');"


def _cab(g, titulo, sub):
    g.titular(titulo, 1); g.atomos = []            # el titular de estas hojas va a lo ancho
    for l in g.lineas(titulo, 24, g.ancho, "u"):
        g.linea(l, g.IZQ, g.y + 20, g.ancho, 24, alinea="i"); g.y += 27
    for l in g.lineas(sub, 11.5, g.ancho, "i"):
        g.linea(l, g.IZQ, g.y + 8, g.ancho, 11.5, GRIS, "i"); g.y += 14
    g.y += 8


def _sec(g, t, nota="", alto=60):
    if g.y + alto > g.fin:
        g.pagina()
    g.escribe(g.IZQ, g.y + 13, t, "u", 14); g.y += 19
    if nota:
        for l in g.lineas(nota, 9.5, g.ancho):
            g.linea(l, g.IZQ, g.y + 8, g.ancho, 9.5, alinea="i"); g.y += 11.5
        g.y += 3


def _linea(g, campos, alto=17):
    """Fila de campos con su rótulo: [(rótulo, nombre, ancho relativo, opciones)]"""
    x = g.IZQ; tot = sum(c[2] for c in campos)
    for rot, n, an, o in campos:
        w = g.ancho * an / tot; a = g.escribe(x, g.y + 12, rot, "b", 10) + 4
        if o.get("tipo") == "casilla":
            g.campo("casilla", n, (a, g.y + 2, a + 12, g.y + 14), ayuda=rot)
        else:
            g.campo(o.get("tipo", "texto"), n, (a, g.y + 1, x + w - 8, g.y + alto - 1), o.get("v", ""), o.get("ops"), tam=10, calc=o.get("calc"), ayuda=rot, varias=o.get("varias", False))
        x += w
    g.y += alto + 3


def informe(f, c):
    P = lp.de(f); g = Motor(10.5, P["rellenable"], f"Informe de mesa {c['codigo']}"); g.pagina()
    tx = lambda n, **k: {"campo": "texto", "n": n, "alinea": 1, **k}  # noqa: E731
    cs = lambda n: {"campo": "casilla", "n": n}  # noqa: E731
    li = lambda n, ops, **k: {"campo": "lista", "n": n, "ops": ops, "tam": 8, **k}  # noqa: E731
    ca = lambda n: tx(n, calc=_calc(n), fondo=False)  # noqa: E731
    _cab(g, "Informe de mesa", f"{c['codigo']}, {f['titulo']}, versión {f['version']}. {P['liga']}")
    _linea(g, [("Fecha", "fecha", 2.4, {}), ("Partida", "modalidad", 2.6, {"tipo": "lista", "ops": ["Presencial", "Online"]}), ("Duración", "duracion", 2.4, {}), ("Continúa el", "continua", 2.6, {})])
    _linea(g, [("Máster", "master", 5, {}), ("Compañía", "compania", 5, {})])
    _linea(g, [("Puntos de Desafío", "pd", 3.2, {"calc": _calc("pd")}), ("Dificultad", "escalon", 3.6, {"calc": _calc("escalon")})] + ([("Modo heroico", "heroico", 3, {"tipo": "casilla"})] if P["heroico"] else []))
    g.y += 4
    _sec(g, "Mesa", "«Desde» y «Hasta» son los números de orden en que el héroe estuvo en juego. Vacíos, toda la aventura. El apoyo es el pregenerado que lleva la mesa.")
    g.tabla(["", "Tipo", "Jugador", "Héroe", "Nivel", "Desde", "Hasta", "Muertes", "Vuelve por", "Se fue", "Amon.", "Incid."], [[str(i), li(f"tipo_{i}", TIPOS), tx(f"jugador_{i}", alinea=0), tx(f"heroe_{i}", alinea=0), tx(f"nivel_{i}"), tx(f"desde_{i}"), tx(f"hasta_{i}"), tx(f"muertes_{i}"), li(f"via_{i}", VIAS), cs(f"marcha_{i}"), cs(f"amon_{i}"), tx(f"inc_{i}")] for i in range(1, FILAS + 1)],
            [3, 9.5, 16.5, 16.5, 6.5, 6.8, 6.6, 8.6, 13, 7, 7.4, 7], tam=8.6, ancha=True, alto_min=17)
    _sec(g, "Hitos", "Numera en «Orden» lo que se va logrando, hitos y encuentros juntos: 1, 2, 3… Los del final no llevan número.", 110)
    g.tabla(["", "Estado del mundo", "PG", "Estado", "Orden"], [[f"**{h['id']}**", T(h["enunciado"]) + (f"\n*Parcial:* {T(h['parcial'])}" if (h.get("parcial") or "").strip() else ""), str(h["pg"]), li("h_" + h["id"], ESTADO if (h.get("parcial") or "").strip() else ESTADO[:2]), tx("ho_" + h["id"]) if h["momento"] == "inmediato" else "final"] for h in f["hitos"]],
            [6, 62, 6, 17, 9], ancha=True, alinea={2: "c", 4: "c"}, alto_min=17)
    _sec(g, "Encuentros", alto=110)
    g.tabla(["", "Encuentro", "PG", "PX", "Superado", "Orden"], [[f"**{x['id']}**", T(x["nombre"]), str(x["pg"]), mil(c["encuentros"][x["id"]]["px"]), cs("e_" + x["id"]), tx("eo_" + x["id"])] for x in f["encuentros"]], [6, 60, 6, 9, 10, 9], ancha=True, alinea={2: "c", 3: "c"}, alto_min=17)
    _sec(g, "Lotes en poder del grupo al final", alto=110)
    g.tabla(["", "Dónde estaba", "mo", "Lo tienen"], [[f"**{x['id']}**", T(x["ubicacion"]), mil(x["mo"] or 0), cs("l_" + x["id"])] for x in f["lotes"]], [7, 71, 11, 11], ancha=True, alinea={2: "d"}, alto_min=15)
    _linea(g, [(r, n, 2, {"calc": _calc(n)}) for r, n in (("Hitos", "tH"), ("Encuentros", "tE"), ("Lotes", "tL"), ("mo", "tMo"), ("PX", "tPx"))])
    g.y += 6
    _sec(g, "Votación de reconocimiento", "Cada jugador ordena en secreto a los demás, del mejor al peor. Escribe el número de fila de cada uno, el de la tabla «Mesa». El máster no vota.", 210)
    g.tabla(["Vota", "1.º", "2.º", "3.º", "4.º", "5.º", "6.º"], [[f"Jugador {i}"] + [tx(f"v_{i}_{k}") for k in range(1, 7)] for i in range(1, FILAS + 1)], [22] + [13] * 6, ancha=True, alto_min=16)
    nota = f"Se calcula solo al rellenar lo anterior, con factor {_coma(f['factor'])}. Apunta a mano el objetivo personal cumplido (OP)."
    if not g.rellenable:
        nota = f"Resultado = (H + E + L + OP + RM + D" + (" + HE" if P["heroico"] else "") + f" − P) × {_coma(f['factor'])}, redondeado. Nunca baja de 0."
    _sec(g, "Puntuación", nota, 250)
    cols = [("H", "rH"), ("E", "rE"), ("L", "rL"), ("OP", None), ("RM", "rRM"), ("D", "rD")] + ([("HE", "rHE")] if P["heroico"] else []) + [("P", "rP"), ("Resultado", "r"), ("PX", "px"), ("mo", "mo")]
    g.tabla([""] + [t for t, _ in cols], [[f"Jugador {i}"] + [tx(f"op_{i}") if k is None else ca(f"{k}_{i}") for _, k in cols] for i in range(1, FILAS + 1)], [15] + [11 if t in ("Resultado", "PX", "mo") else 7 for t, _ in cols], ancha=True, alto_min=17)
    lin = "H hitos, E encuentros, L lotes, OP objetivo personal, RM reconocimiento de mesa, D deportividad, " + ("HE modo heroico, " if P["heroico"] else "") + "P penalizaciones. El resultado de un jugador es el de su héroe más el de su relevo."
    for l in g.lineas(lin, 9, g.ancho, "i"):
        g.linea(l, g.IZQ, g.y + 2, g.ancho, 9, GRIS, "i"); g.y += 11
    g.y += 8
    _sec(g, "Objetos, Renombre y fichas de prioridad", alto=90); r = min(90, max(30, g.fin - g.y - 130)); g.campo("texto", "reparto", (g.IZQ, g.y, g.IZQ + g.ancho, g.y + r), tam=10, varias=True); g.y += r + 8
    _sec(g, "Decisiones improvisadas e incidencias", alto=80); g.campo("texto", "notas", (g.IZQ, g.y, g.IZQ + g.ancho, g.fin), tam=10, varias=True)
    if not g.rellenable:
        g.rect(g.IZQ, g.y, g.IZQ + g.ancho, g.fin, RAYA)
    datos = {"filas": FILAS, "L": RANGOS[int(f["rango"])][0], "pd": [P["pd_estandar"], P["pd_fuerte"], P["pd_muy_fuerte"]], "lote": P["pg_lote"], "rm": P["pg_reconocimiento"], "dep": P["pg_deportividad"], "he": P["pg_heroico"] if P["heroico"] else 0, "pen": P["pen_muerte"], "inc": P["pen_incidente"], "f": float(f["factor"]),
             "hitos": [[h["id"], int(h["pg"] or 0), int(h["momento"] != "inmediato"), int(h["tipo"] == "primario"), c["mision"][h["id"]]] for h in f["hitos"]], "enc": [[x["id"], int(x["pg"] or 0), c["encuentros"][x["id"]]["px"]] for x in f["encuentros"]], "lotes": [[x["id"], int(x["mo"] or 0)] for x in f["lotes"]]}
    return g.bytes(pie_de(f, c), GUION % json.dumps(datos))


def _caja(g, x, y, w, h, rot, n, v="", tam=15):
    g.rect(x, y, x + w, y + h, NEGRO, None, .9); g.rect(x, y, x + w, y + 12, NEGRO, CAJA, .9)
    g.linea(([(rot, "b", 0)], g.largo(rot, "b", 8.5), True), x, y + 9, w, 8.5, alinea="c"); g.campo("texto", n, (x + 1.5, y + 13.5, x + w - 1.5, y + h - 1.5), v, tam=tam, alinea=1, ayuda=rot)


def pregenerados(f, c):
    """Media página por héroe, sin secretos de la aventura: para dar a los jugadores."""
    P = lp.de(f); g = Motor(10.5, P["rellenable"], f"Pregenerados {c['codigo']}"); alto = (g.fin - g.ARR - 16) / 2; X = g.IZQ
    if not f["pregenerados"]:
        g.pagina(); g.parrafo("Esta ficha no tiene pregenerados.")
    for k, h in enumerate(f["pregenerados"]):
        if k % 2 == 0:
            g.pagina(); y = g.ARR
        else:
            y = g.ARR + alto + 16; g.p.draw_line((X, y - 9), (X + g.ancho, y - 9), color=RAYA, width=.5, dashes="[3 3]")
        i = k + 1; tam = min(23, (g.ancho - 190) / max(1, g.largo(h["nombre"], "u", 1))); g.escribe(X, y + 21, T(h["nombre"]), "u", tam)
        g.escribe(X, y + 36, f"{h['clase']} de nivel {h['nivel']}. {P['liga']}, {c['codigo']}", "i", 11, GRIS)
        a = g.escribe(X + g.ancho - 180, y + 15, "Jugador", "b", 10) + 4; g.campo("texto", f"jugador_{i}", (a, y + 3, X + g.ancho, y + 19), tam=10)
        a = g.escribe(X + g.ancho - 180, y + 34, "Alineamiento", "b", 10) + 4; g.campo("texto", f"alineamiento_{i}", (a, y + 22, X + g.ancho, y + 38), tam=10)
        yy = y + 46; w = 46
        for j, ca in enumerate(liga.CARAC):
            v = int(h["car"].get(ca) or 10); m = liga.modificador(v); x = X + j * (w + 5); _caja(g, x, yy, w, 40, ca.upper(), f"{ca}_{i}", str(v)); g.linea(([(f"{m:+d}", "r", 0)], g.largo(f"{m:+d}", "r", 9.5), True), x, yy + 50, w, 9.5, alinea="c")
        x = X + 6 * (w + 5) + 8; w2 = (X + g.ancho - x - 10) / 3
        for j, (r, n, v) in enumerate((("CA", "ca", h.get("ca", "")), ("Ataque", "ba", f"{int(h['ba'] or 0):+d}"), ("Movimiento", "mov", ""))):
            _caja(g, x + j * (w2 + 5), yy, w2, 40, r, f"{n}_{i}", str(v))
        yy += 60; w3 = 74
        _caja(g, X, yy, w3, 40, "PG máximos", f"pgmax_{i}", str(h["pg"] or "")); _caja(g, X + w3 + 5, yy, w3, 40, "PG actuales", f"pg_{i}", "")
        x = X + 2 * (w3 + 5) + 6;
        if f["rama"] == "aventuras" and str(h.get("ts") or "").count("/") == 4:
            ts = [t.strip() for t in h["ts"].split("/")]; w4 = (X + g.ancho - x - 16) / 5
            for j, (r, v) in enumerate(zip(("Veneno", "Varitas", "Parálisis", "Aliento", "Conjuros"), ts)):
                _caja(g, x + j * (w4 + 4), yy, w4, 40, r, f"ts{j}_{i}", v)
        else:
            g.escribe(x, yy + 9, "Salvaciones", "b", 10)
            g.campo("texto", f"ts_{i}", (x, yy + 13, X + g.ancho, yy + 40), T(h.get("ts") or ""), tam=10, varias=True)
        yy += 48; mitad = (g.ancho - 10) / 2; h1 = 82
        eq = T(h.get("equipo") or ""); con = T(h.get("conjuros") or "")
        for x, r, n, v in ((X, "Armas y equipo", "equipo", eq[:1].upper() + eq[1:]), (X + mitad + 10, "Conjuros y habilidades", "conjuros", con and f"Conjuros: {con}")):
            g.escribe(x, yy + 9, r, "b", 10); g.campo("texto", f"{n}_{i}", (x, yy + 13, x + mitad, yy + 13 + h1), v, tam=10, varias=True)
            if not g.rellenable:
                g.rect(x, yy + 13, x + mitad, yy + 13 + h1, RAYA)
        yy += h1 + 19; g.escribe(X, yy + 9, "Notas de la partida", "b", 10); g.campo("texto", f"notas_{i}", (X, yy + 13, X + g.ancho, y + alto - 2), tam=10, varias=True)
        if not g.rellenable:
            g.rect(X, yy + 13, X + g.ancho, y + alto - 2, RAYA)
    return g.bytes(f"{c['codigo']}, pregenerados")


GUION_CRONICA = r"""
function mfN(n) { var v = parseFloat(String(this.getField(n).value).replace(/\s/g, '').replace(',', '.')); return isNaN(v) ? 0 : v; }
function mfHay(l) { for (var i = 0; i < l.length; i++) if (String(this.getField(l[i]).value) !== '') return true; return false; }
function mfSuma(mas, menos, f, min) { if (!mfHay(mas.concat(menos))) return ''; var s = 0, i; for (i = 0; i < mas.length; i++) s += mfN(mas[i]); for (i = 0; i < menos.length; i++) s -= mfN(menos[i]); if (min !== null) s = Math.max(min, s); return Math.floor(s * f + 0.5 + 1e-9); }
"""


def cronica(f, c):
    """Una Hoja por héroe (10.2). Lleva puesto lo que ya se sabe de la aventura y suma los saldos."""
    P = lp.de(f); g = Motor(10.5, P["rellenable"], f"Hoja de Crónica {c['codigo']}"); g.pagina(); X = g.IZQ
    _cab(g, "Hoja de Crónica", f"{c['codigo']}, {f['titulo']}, versión {f['version']}. {P['liga']}")
    _linea(g, [("Jugador", "jugador", 5, {}), ("Héroe", "heroe", 5, {})]); _linea(g, [("Clase", "clase", 4, {}), ("Hoja n.º", "hoja", 2.4, {}), ("Fecha", "fecha", 3, {})]); _linea(g, [("Máster", "master", 5, {}), ("Compañía", "compania", 5, {})]); g.y += 4
    def suma(mas, menos=(), k=1, mn=None):
        return f"event.value = mfSuma({json.dumps(list(mas))}, {json.dumps(list(menos))}, {k}, {'null' if mn is None else mn});"
    tx = lambda n, **k: {"campo": "texto", "n": n, "alinea": 1, "tam": 11, **k}  # noqa: E731
    _sec(g, "Puntos de Gloria", f"Factor de la aventura: {_coma(f['factor'])}.")
    cols = [("Hitos", "H"), ("Encuentros", "E"), ("Lotes", "L"), ("Objetivo", "OP"), ("Mesa", "RM"), ("Deport.", "D")] + ([("Heroico", "HE")] if P["heroico"] else [])
    g.tabla([t for t, _ in cols] + ["Penaliz.", "Resultado"], [[tx("pg_" + k) for _, k in cols] + [tx("pg_P"), tx("pg_R", calc=suma(["pg_" + k for _, k in cols], ["pg_P"], float(f["factor"]), 0), fondo=False)]], [10] * (len(cols) + 1) + [13], ancha=True, alto_min=24, alinea={k: "c" for k in range(9)})
    _sec(g, "Progresión")
    g.tabla(["", "Al empezar", "Gana", "Gasta o pierde", "Al terminar"], [[f"**{t}**", tx(k + "_ini"), tx(k + "_mas"), tx(k + "_menos"), tx(k + "_fin", calc=suma([k + "_ini", k + "_mas"], [k + "_menos"]), fondo=False)] for t, k in (("PX", "px"), ("Monedas de oro", "mo"), ("Renombre", "ren"), ("Días de asueto", "dias"), ("Fichas de prioridad", "fich"))], [24, 19, 19, 19, 19], ancha=True, alto_min=20)
    _linea(g, [("Nivel al empezar", "niv_ini", 3, {}), ("Nivel al terminar", "niv_fin", 3, {}), ("Renuncia a subir", "renuncia", 3, {"tipo": "casilla"})]); g.y += 4
    _sec(g, "Objetos")
    g.tabla(["Obtenidos", "Gastados", "Perdidos"], [[{"campo": "texto", "n": n, "varias": True, "alto": 76, "tam": 10} for n in ("obj_mas", "obj_gasta", "obj_pierde")]], [1, 1, 1], ancha=True)
    _sec(g, "Condiciones persistentes", "Enfermedades, venenos, maldiciones, niveles o características perdidas."); g.campo("texto", "condiciones", (X, g.y, X + g.ancho, g.y + 44), tam=10, varias=True)
    if not g.rellenable: g.rect(X, g.y, X + g.ancho, g.y + 44, RAYA)
    g.y += 52; _sec(g, "Notas de historia", "Favores, enemigos, títulos y secretos."); g.campo("texto", "historia", (X, g.y, X + g.ancho, g.fin - 26), tam=10, varias=True)
    if not g.rellenable: g.rect(X, g.y, X + g.ancho, g.fin - 26, RAYA)
    g.y = g.fin - 20; _linea(g, [("Firma del máster", "firma_master", 5, {}), ("Firma del jugador", "firma_jugador", 5, {})])
    return g.bytes(pie_de(f, c), GUION_CRONICA)
