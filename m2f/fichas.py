"""Fichas de criaturas y PNJ en los formatos de los módulos de la Marca:
  «CA: 7 [12]; DG: 2 (6 PG); Mov: 10 m; Ataque: …; Daño: …; Salvación: Lad3; Moral: 7; Tesoro: 50 mo; Al: Caótico; PX: 20»
  «CA: 7 [12], DG: 1 (4 PG), ATQ: 1 x arco (1d6), BA: +1, Mov: 9, TS: L1, Moral: 9, Tesoro: 10 mo, AL: Caótico, PX: 13»
  «CA 8[11]; Dg 2d8 (10); Ba +1, Daño garras (1d8): TS G1 ;Mov 12, Moral 12; AL C; VT - PX 20»
  «Clase de armadura: 7 [11]  TS: G1 / Dados de golpe: 1 (7 pg) … Valor PX: 15» (dos columnas)
  y los PNJ con características (FUE 15 (+1) DES 18…), conjuros y equipo."""
import re
import unicodedata
from . import efectos

CLAVES = [
    ("ca", r"(?i:Clase de armadura)|CA"),
    ("dg", r"(?i:Dados de go?l?pe)|DG|Dg"),
    ("pg", r"(?i:Puntos de (?:golpe|vida))|PG|PV"),
    ("mov", r"Rango de movimiento|Movimiento|Mov|MV"),
    ("atq", r"N[úu]mero de ataques|Ataques|Ataque|ATQ|AT"),
    ("dano", r"Daños|Daño"),
    ("ba", r"Bonificador de ataque|BA|Ba"),
    ("ts", r"Tiradas? de salvaci[óo]n|Salvaci[óo]n|Salva como|SALV|TS"),
    ("ml", r"Moral|ML"),
    ("vt", r"Valor (?:del? )?tesoro|Tipo de tesoro|Tesoro|VT"),
    ("al", r"Alineamiento|AL|Al"),
    ("px", r"Valor (?:en |de )?P\.?\s?[Xx]\.?|Valor de experiencia|P\.\s?X\.?|PX|Px|XP"),
    ("int", r"Inteligencia"),
    ("tam", r"Tama[ñn]o"),
    ("num", r"N[úu]mero (?:de encuentro|aparecido)|N\.?º aparecido"),
    ("conj", r"Conjuros(?: (?:preparados|de \w+ preparados|memorizados))?"),
    ("esp", r"Especial|Habilidades especiales|Habilidades adicionales|Habilidad especial"),
    ("equipo", r"Equipo|Posesiones|Objetos"),
]
ABREV_SIN_DOS_PUNTOS = {"CA", "DG", "Dg", "PG", "PV", "MV", "Mov", "BA", "Ba", "TS", "ML", "AL", "VT", "PX", "ATQ", "Daño"}
_ALT = "|".join(f"(?P<{k}>{r})" for k, r in CLAVES)
RE_CLAVE = re.compile(rf"(?:(?<=^)|(?<=[\s;,.(\[/]))(?:{_ALT})(?=\s*[:.]?\s*[\-+\w\d(\[«\"—–])", re.U)
INICIO = re.compile(r"(?:^|[\s;,(])(?:CA|(?i:Clase de armadura))\s*(?::?\s*-?\d|:\s*(?:ningun[oa]|nula|[—–-]+)\s*[;,.]|:\s*Siempre\b)", re.U)
CARACT_LARGA = re.compile(r"\b(Fuerza|Destreza|Constituci[oó]n|Inteligencia|Sabidur[ií]a|Carisma)\s*:?\s*(\d{1,2})\b(?=\s*(?:\(?[+\-−]\d|Fuerza|Destreza|Constit|Intelig|Sabidur|Carisma|$))", re.I)
CARACT = re.compile(r"\b(FUE|DES|CON|INT|SAB|CAR)\s*:?\s*(\d{1,2})\b(?:\s*\(([+\-−]?\d)\))?(?:\s*/\s*(\d{1,2})\s*\(([+\-−]?\d)\))?")
DADO = re.compile(r"(\d*)\s*[dD]\s*(\d+)(?:\s*([+\-−‐‑‒–—])\s*(\d+)(?!\s*[dD]\s*\d|\d))?")      # «1d8 + 1d6 de fuego» no es 1d8+1
CLASES_TS = [
    (r"gue|g\b|guerrero", "Guerrero", "F"), (r"lad|l\b|ladr", "Ladrón", "F"), (r"mag|m\b|mago", "Mago", "M"), (r"cl[eé]|c\b|cl[ée]rigo", "Clérigo", "M"),
    (r"elf|e\b|elfo", "Elfo", "M"), (r"ena|enano|d\b", "Enano", "F"), (r"med|h\b|hal|mediano", "Halfling", "F"), (r"dru|druida", "Druida", "M"),
    (r"exp|explorador", "Explorador", "F"), (r"pal|palad", "Paladín", "F"), (r"ase|asesino", "Asesino", "F"), (r"b[aá]r|b[aá]rbaro", "Bárbaro", "F"),
    (r"bardo", "Bardo", "M"), (r"mis|m[ií]stico|monje", "Místico", "F"), (r"cha|cham", "Druida", "M"), (r"n\b|normal|humano", "Guerrero", "F"),
]
GS = [[12, 13, 14, 15, 16], [10, 11, 12, 13, 14], [8, 9, 10, 9, 12], [6, 7, 8, 7, 10], [4, 5, 6, 5, 8], [4, 4, 5, 4, 7], [3, 3, 4, 4, 6]]
SK = ["veneno", "varitas", "paralisis", "aliento", "conjuros"]


def norm(s):
    return unicodedata.normalize("NFD", s or "").encode("ascii", "ignore").decode().lower().strip()


def gsave(n):
    return GS[0 if n <= 3 else 1 if n <= 6 else 2 if n <= 9 else 3 if n <= 12 else 4 if n <= 15 else 5 if n <= 18 else 6]


def _int(s, defecto=None):
    m = re.search(r"[+\-−]?\d[\d.]*", s or "")
    if not m:
        return defecto
    t = m.group(0).replace("−", "-").rstrip(".")
    if re.fullmatch(r"[+\-]?\d{1,3}(\.\d{3})+", t):
        t = t.replace(".", "")
    try:
        return int(float(t))
    except ValueError:
        return defecto


def trocear(texto):
    """Divide el texto de una ficha en {clave: valor} según las etiquetas que aparecen."""
    marcas = []
    for m in RE_CLAVE.finditer(texto):
        k = next(k for k, _ in CLAVES if m.group(k))
        etiqueta = m.group(0)
        tras = texto[m.end():m.end() + 2]
        dos_puntos = tras.lstrip().startswith((":", "."))
        if not dos_puntos and etiqueta not in ABREV_SIN_DOS_PUNTOS and k not in ("ca", "dg", "atq", "dano", "mov", "vt", "ml", "al", "ts", "px", "ba"):
            continue
        if not dos_puntos and etiqueta in ("Al", "AT", "Ba") :
            continue
        if not dos_puntos and k in ("atq", "dano", "mov", "vt", "ml", "al", "ts") and etiqueta[0].islower():
            continue
        if not dos_puntos and k == "pg" and not re.match(r"\s*\d+\s*(?![\s\d]*\))", texto[m.end():]):      # «DG 2 PG 9»; no «(PG 9)»
            continue
        if marcas and marcas[-1][2] == k and k not in ("esp", "conj", "equipo"):
            continue
        marcas.append((m.start(), m.end(), k))
    out, orden = {}, []
    for i, (a, b, k) in enumerate(marcas):
        fin = marcas[i + 1][0] if i + 1 < len(marcas) else len(texto)
        v = texto[b:fin].strip()
        v = re.sub(r"^[:.]\s*", "", v).strip().rstrip(";,").strip()
        if k == "vt" and len(v) > len(out.get(k) or ""):      # «Valor del tesoro: 80 mc … Tesoro: Posee 80 mc; un granate (100 mo)…»: el que lo cuenta entero
            out[k] = v; continue
        if k in out and k not in ("esp", "conj", "equipo"):
            continue
        out[k] = (out[k] + " " + v).strip() if k in out else v
        orden.append(k)
    return out


def _ordenar(t):
    """«CA 15; 4DG(8)/2; PV; Ataque: o golpetazo 1d10» → «CA 15; DG 4d8; Ataque: golpetazo 1d10»: las fichas al estilo de otros juegos clásicos."""
    if re.search(r"\bDG\s*:|\bDG\s+\d|Dados? de golpe", t, re.I):
        return t
    t = re.sub(r"(?<![\wd])(\d{1,2})\s*DG(?!\s*:|\s+\d)\s*(?:\((\d{1,2})\))?\s*(?:/\s*([+\-]?\d+))?", lambda m: f"DG {m.group(1)}" + (f"d{m.group(2)}" if m.group(2) in CARAS else "") + (m.group(3) if m.group(3) and m.group(3)[0] in "+-" else ""), t)
    t = re.sub(r"\bPV\s*;", "", t)
    return re.sub(r"\b([Aa]taques?|[Ss]alvaci[oó]n)\b(?=[: ])", lambda m: m.group(1)[:1].upper() + m.group(1)[1:], re.sub(r"(Ataques?:)\s*o\s+", r"\1 ", t)) if re.search(r"\bDG \d+d\d+", t) else t


def _ca(v):
    if re.match(r"\s*(?:ningun|nula|siempre|[—–-]+\s*$)", v or "", re.I):
        return 10, 9                       # limos y similares: siempre se les acierta
    m = re.search(r"(-?\d+)\s*(?:\[\s*(-?\d+)\s*\])?", v or "")
    if not m:
        return None, None
    a = int(m.group(1)); b = int(m.group(2)) if m.group(2) else None
    if b is None and a >= 11:        # sólo CA ascendente
        return 19 - a, a
    return a, b if b is not None else 19 - a


def _dg(v, pg_txt):
    """«2 (6 PG)», «8 + 2 (56 PG)», «2d8 (10)», «1/2 (4-8 PG)», «7d8 (26)», «3+1», «1-1», «10 (81 PG)»."""
    v = v or ""
    caras, n, bon = 8, 1, 0
    m = re.match(r"\s*(\d+)\s*[dD]\s*(\d+)\s*(?:([+\-−])\s*(\d+))?", v)
    if m:
        n, caras = int(m.group(1)), int(m.group(2))
        bon = int(m.group(4)) * (-1 if m.group(3) in "-−" else 1) if m.group(4) else 0
    else:
        m = re.match(r"\s*(\d+)\s*/\s*(\d+)", v)
        if m:
            n = 0; caras = 4
        else:
            m = re.match(r"\s*(\d+)\s*(?:([+\-−])\s*(\d+))?", v) or re.search(r"(\d+)\s*(?:([+\-−])\s*(\d+)\s*)?DG", v)
            if m:
                n = int(m.group(1))
                bon = int(m.group(3)) * (-1 if m.group(2) in "-−" else 1) if m.group(3) else 0
    pg = None
    mp = re.search(r"\(\s*(?:m[ií]nimo\s+|aprox\w*\s+|unos\s+)?(?:PG\s*:?\s*)?(\d+)(?:\s*[-–]\s*(\d+))?\s*(?:PG|pg|puntos de golpe|PV)?\s*(?:,[^)]*)?\)", v)
    if mp:
        pg = int(mp.group(2) or mp.group(1)) if mp.group(2) else int(mp.group(1))
    if pg_txt:
        pg = _int(pg_txt, pg)
    if pg is None:
        pg = max(1, round(max(n, 0.5) * (caras + 1) / 2) + bon)
    return n, caras, bon, pg


def _ts(v, nivel_def):
    """→ (clase, nivel, categoría F/M, texto)"""
    t = (v or "").strip()
    mc = re.match(r"(?i)^\s*(f[ií]sicas?|mentales?|F|M)\b\.?\s*(?:\+?\s*(\d{1,2}))?", t)
    if mc:                                   # Crónicas: «Físicas +2», «Mentales», «F»
        cat = "F" if mc.group(1)[0] in "fF" else "M"
        return ("Guerrero" if cat == "F" else "Mago"), int(mc.group(2)) if mc.group(2) else nivel_def, cat, t
    m = re.search(r"(?:como\s+(?:un|una)?\s*)?([A-Za-zÁÉÍÓÚáéíóúñ]+)\.?\s*(?:(?:de\s+)?nivel\s*)?(\d{1,2})", t, re.I)
    if not m:
        return "Guerrero", nivel_def, "F", t
    pref, nivel = norm(m.group(1)), int(m.group(2))
    for rx, clase, cat in CLASES_TS:
        if re.match(rf"^(?:{rx})", pref):
            return clase, nivel, cat, t
    return "Guerrero", nivel, "F", t


AL = {"c": "Caótico", "l": "Legal", "n": "Neutral", "caotico": "Caótico", "legal": "Legal", "neutral": "Neutral", "neutro": "Neutral"}


def _al(v):
    t = (v or "").strip().strip(".;, ")
    return AL.get(norm(t), t[:1].upper() + t[1:] if t else "")


RE_AL = r"(?i:legal|neutral|neutro|ca[oó]tic[oa]|cualquiera)(?:\s+(?i:buen[oa]|malign[oa]|neutral))?"


def _tras_alineamiento(v):
    """«Neutral. Conjuros (1): dormir (nivel 1)» → («Neutral», «Conjuros…»). El alineamiento suele cerrar la ficha y arrastra lo que venga detrás."""
    m = re.match(rf"\s*({RE_AL})(?:\.\s+|\s+(?=[A-ZÁÉÍÓÚ]))(\S.*)$", v or "", re.S)
    return (m.group(1), m.group(2)) if m else (v, "")


RE_HABILIDAD = re.compile(r"inmun|resisten|regenera|tirada|salvaci|\bdaño|asalto|\d*d\d|al d[ií]a\b|habilidad|especial|conjuro|[+-]\d|puntos de golpe|\b(?:PG|DG|TS|CA)\b", re.I)


def _separar_relato(resto):
    """→ (habilidades, relato). Las primeras frases con reglas (inmunidades, dados, salvaciones…) son de la criatura; desde la primera que no
    las tiene, si queda un párrafo, es la aventura."""
    if re.match(r"(?i)conjuros", resto):
        return resto, ""
    cortes = [0] + [m.end() for m in re.finditer(r"(?<=[.!?])\s+(?=[A-ZÁÉÍÓÚÑ¿¡«—])", resto)] + [len(resto)]
    k = next((i for i, j in zip(cortes, cortes[1:]) if not RE_HABILIDAD.search(resto[i:j])), len(resto))
    return (resto[:k].strip(), resto[k:]) if len(resto) - k > 80 else (resto, "")


def partir_relato(texto):
    """Separa de la ficha el párrafo de la aventura que el PDF le pega detrás, sin salto. Devuelve (ficha, relato)."""
    m = re.search(r"\bAlineamiento\s*:?\s*", texto or ""); resto = _tras_alineamiento(texto[m.end():])[1] if m else ""
    relato = _separar_relato(resto)[1]
    return (texto[:-len(relato)].strip(), relato) if relato else (texto, "")


def _ataques(atq, dano, ba):
    """Lista de (nombre, daño, descripción)."""
    atq = (atq or "").strip(); dano = (dano or "").strip()
    out = []
    # «1 x arco (1d6)», «2 zarpazos (1d8/1d8) o mordedura (1d4)», «Espada flamígera (1d8+1/1d6 fuego)»
    fuente = atq if DADO.search(atq) else dano
    for m in re.finditer(r"(?:\b[yo]\s+)?(?:(\d+)\s*(?:x|×)?\s*)?([A-Za-zÁÉÍÓÚáéíóúñü][^,;()/]*?)\s*\((\s*\d*\s*[dD]\d+[^)]*)\)", fuente):
        nombre = m.group(2).strip(" ,.")
        if re.match(r"(?:aunque|uno|una|pero|si|que|cuando|m[aá]s|salvo|excepto)\b", nombre, re.I):
            # «2 x cimitarra doble, aunque puede sustituir uno por… (2d4)»: el arma es lo que va antes de la coma
            previo_seg = re.split(r"[,;]", fuente[:m.start(2)].rstrip(" ,;"))[-1]
            nombre = re.sub(r"^\s*\d+\s*(?:x|×)?\s*", "", previo_seg).strip(" ,.") or "Ataque"
        if not re.search(r"[A-Za-zÁÉÍÓÚáéíóúñ]{3,}", nombre) or DADO.match(nombre):
            continue
        dados = DADO.findall(m.group(3))
        nd = DADO.search(nombre)
        if nd and re.search(r"[A-Za-zÁÉÍÓÚáéíóúñ]{3,}", nombre[:nd.start()]):
            dados = [nd.groups()]; nombre = nombre[:nd.start()].strip(" ,.")
        n = int(m.group(1)) if m.group(1) else 1
        for j, d in enumerate(dados[:max(1, min(n, len(dados)))] if len(dados) > 1 and n > 1 else dados[:1]):
            nombre = re.sub(r"^(?:o|y)\s+", "", nombre); nombre = nombre[:1].upper() + nombre[1:]
            out.append((nombre if len(dados) == 1 or n == 1 else f"{nombre} {j + 1}", _fmt_dado(d), m.group(0).strip()))
    if out:
        return out
    atq2 = re.sub(r"\(([^()]*)\)", lambda m: " " + m.group(1) + " " if not DADO.search(m.group(1)) else "", atq)
    nombres = [x.strip(" .") for x in re.split(r"\s*/\s*|,\s*|\s+o\s+|\s+y\s+|\s+\+\s+", atq2) if x.strip(" .")]
    nombres = [re.sub(r"^\d+\s*(?:x|×)?\s*", "", n).strip() for n in nombres]
    nombres = [n for n in nombres if n and not re.fullmatch(r"\d+", n) and not (len(nombres) > 1 and re.fullmatch(r"ataques?", n, re.I)) and not re.fullmatch(r"(?:especial|ver abajo|por arma|seg[uú]n arma)", n, re.I)]
    dados = DADO.findall(dano) or DADO.findall(atq)
    # «Daño: garra 1d6, mordisco 1d8»
    pares = re.findall(r"(?:^|(?<=[\s,;/]))([A-Za-zÁÉÍÓÚáéíóúñ][\wáéíóúñ ]{2,30}?)\s+(\d*[dD]\d+(?:\s*[+\-−]\s*\d+)?)", re.sub(r"\([^)]*\)", " ", dano))
    pares = [(re.sub(r"^(?:y|o|e|u)\s+", "", n.strip(), flags=re.I), d) for n, d in pares if not re.fullmatch(r"(?:m[aá]s|y|o|con|de|m[aá]s veneno)", n.strip(), re.I)]
    if len(pares) >= 2 or (pares and not nombres):
        return [(n.strip().capitalize(), _fmt_dado(DADO.match(d.strip()).groups()), dano) for n, d in pares]
    if not dados:
        if re.search(r"por arma|seg[uú]n arma", dano + atq, re.I):
            dados = [("1", "8", None, None)]
        else:
            return [(nombres[0].capitalize() if nombres else "Ataque", "1d6", (atq + " / " + dano).strip(" /"))] if (atq or dano) else []
    if not nombres:
        nombres = ["Ataque"]
    for j, d in enumerate(dados[:4]):
        n = nombres[j] if j < len(nombres) else (nombres[-1] if len(nombres) == 1 else f"Ataque {j + 1}")
        out.append((n[:1].upper() + n[1:], _fmt_dado(d), dano))
    # nombres repetidos
    vistos = {}
    res = []
    out = [(re.sub(r"\s{2,}", " ", re.sub(r"^(?:y|o)\s+", "", n, flags=re.I)).strip(" ,.;") or "Ataque", d, t) for n, d, t in out]
    for n, d, t in out:
        vistos[n] = vistos.get(n, 0) + 1
        res.append((n if vistos[n] == 1 else f"{n} {vistos[n]}", d, t))
    return res


CARAS = {"2", "3", "4", "6", "8", "10", "12", "20", "100"}


def _fmt_dado(d):
    n, c, s, b = d
    if c not in CARAS and c[:-1] in CARAS:      # «1d64»: un número pegado al dado en el PDF
        c = c[:-1]
    elif c not in CARAS and c[:1] in CARAS:
        c = c[:1]
    t = f"{n or 1}d{c}"
    if b:
        t += ("+" if s == "+" else "-") + b
    return t


def _nombre_y_numero(t):
    num = ""; t = re.sub(r"[\s\ue000-\uf8ff]+", " ", t).strip(" :.-–?¿*•»<>|"); t = re.sub(r"\s+PG:?\s*\d+\b.*$", "", t) or t; mc = re.match(r"(?i)(.{3,60}?)\W+cantidad\W+(\d*).*$", t)
    if mc:
        t, num = mc.groups()
    m = re.match(r"(?i)las (?:caracter[ií]sticas|estad[ií]sticas) (?:de|del|de la|de los|de las|de el)\s+(?:(?:la|los|las|el)\s+)?(.{3,40}?)\s+son\b", t)
    if m:
        t = m.group(1)[:1].upper() + m.group(1)[1:]
    t = re.sub(r"\s*\((?:seg[uú]n|(?:1|uno|una)\s*(?:x|por)|tantos)[^)]*(?:jugador|personaje|h[eé]roe|aventurer|\baj)[^)]*\)", "", t, flags=re.I)      # «Orco (según número de jugadores)»
    t = re.sub(r"^([^:,(]{3,40}):\s+(?=\w)", r"\1, ", t)      # «Jonás: humano»
    m = re.fullmatch(r"([^\d:,]{4,40}?)\s*[:,]?\s+(\d{1,2})|(\d{1,2}|\d+d\d+)\s+([A-ZÁÉÍÓÚÑ][^\d]{3,40})", t)      # «Esqueletos: 4», «1d4 Garrapatas gigantes»
    if m and not re.search(r"(?i)\b(?:nivel|zona|sala|nv|n[uú]mero|proyecto)$", m.group(1) or ""):
        num = m.group(2) or m.group(3); t = m.group(1) or m.group(4)
    m = re.search(r"(?i)\s*\(x?(\d+(?:\s*[-–]\s*\d+)?|\d*d\d+(?:\s*\+\s*\d+)?)\)\s*$", t)
    if m:
        num = m.group(1); t = t[:m.start()].strip()
    m = re.match(r"\((\d{1,2}|\d*d\d+(?:\+\d+)?)\)\s*(?=[A-Za-zÁÉÍÓÚÑáéíóúñ])|(\d{1,2})\s*[x×]\s+(?=[A-Za-zÁÉÍÓÚÑáéíóúñ])", t)      # «(15) Zombies», «3 x Orcos»
    if m and not num:
        num = m.group(1) or m.group(2); t = t[m.end():].strip()
    m = re.search(r"\s*\((\d+),[^)]*\)?$", t)                 # «Piratas (6, más otros 3 que reforzarán al grupo…)»
    if m:
        num = num or m.group(1); t = t[:m.start()]
    if t.count("«") > t.count("»"):
        t += "»"
    m = re.fullmatch(r"([Gg][oó]lem|Elemental|Drag[oó]n|Gigante|Manada|Enjambre|Felino|Oso|Ara[ñn]a|Naga),\s+(?:de\s+)?([a-záéíóúñ]+(?: [a-záéíóúñ]+)?)", t)      # orden de índice: «Golem, piedra», «Felino, jaguar»
    if m:
        g, q = m.groups(); t = q[:1].upper() + q[1:] if g == "Felino" else f"{g} {q}" if g in ("Oso", "Araña", "Naga", "Dragón") else f"{g} de {q}" + ("s" if g in ("Manada", "Enjambre") and q[-1] in "aeiou" else "")
    t = t.rstrip("*").strip() or t
    if t.isupper() and len(t) > 3:
        t = t[:1] + t[1:].lower()
    elif re.search(r"\b[A-ZÁÉÍÓÚÑ]{3,}\b", t):
        t = re.sub(r"\b([A-ZÁÉÍÓÚÑ])([A-ZÁÉÍÓÚÑ]+)\b", lambda m: m.group(1) + m.group(2).lower(), t)
        t = t[:1].upper() + t[1:]
        t = re.sub(r"\b(de|del|la|las|los|el|y)\b", lambda m: m.group(1).lower(), t)
    return t, num


def es_inicio(texto):
    return bool(INICIO.search(texto[:200])) and len(trocear(_ordenar(texto))) >= 3


def analizar(texto, nombre="", previo=""):
    """Texto de la ficha (desde la CA) → dict con los datos del actor. `previo`: texto anterior (características, descripción)."""
    texto = _ordenar(texto)
    c = trocear(texto)
    if "ca" not in c or not ({"dg", "atq", "dano", "px", "ts"} & set(c)):
        return None
    ca, ca_asc = _ca(c.get("ca"))
    if ca is None:
        return None
    n, caras, bon, pg = _dg(c.get("dg"), c.get("pg"))
    clase, nivel, cat, ts_txt = _ts(c.get("ts"), max(1, n))
    nom, num = _nombre_y_numero(nombre or "Criatura")
    ba = _int(c.get("ba"))
    if ba is None:
        m = re.search(r"BA\s*:?\s*([+\-−]?\d+)", c.get("atq", ""))
        ba = int(m.group(1).replace("−", "-")) if m else max(0, n - 1) if n < 10 else n - 1
    if re.search(r"Ataque (?:cuerpo a cuerpo|a distancia)", texto, re.I):
        danos = re.findall(r"Daño\s*:\s*(.+?)(?=\s*(?:Ataque a distancia|Salvaci[oó]n|Habilidades|Equipo|Conjuros|$))", texto, re.I)
        if danos:
            c["dano"], c["atq"] = " , ".join(danos), ""
    mcl = re.search(rf"(?i)\b({CLASE_PJ})\b[^.;\d]{{0,30}}?(?:\bnivel\s*(\d+)|(\d+)\s*º?\s*nivel)", previo)
    if mcl and (not c.get("ts") or salvaciones_pj(texto)):
        clase, nivel, cat, _ = _ts(f"{mcl.group(1)} {mcl.group(2) or mcl.group(3)}", nivel)
    c["al"], resto = _tras_alineamiento(c.get("al"))
    if re.match(r"(?i)conjuros", resto):       # «Conjuros (2/1): dormir (nivel 1), telaraña (nivel 2)» → «nivel 1: dormir; nivel 2: telaraña»
        resto, _, obj = resto.partition("Objetos mágicos:"); c["equipo"] = ", ".join(x for x in (c.get("equipo"), obj.strip(" .")) if x)
        c.setdefault("conj", re.sub(r"([^;()]+?)\s*\(nivel (\d)\)\s*[;,.]?\s*", r"nivel \2: \1; ", re.sub(r"^[^:]*:\s*", "", resto)).strip(" ;"))
    elif resto:
        c["esp"] = " ".join(x for x in (c.get("esp"), _separar_relato(resto)[0]) if x)
    mov_t = c.get("mov", "")
    car = {k.lower(): int(v) for k, v, *_ in CARACT.findall(previo + " " + texto)}
    if not car:
        car = {norm(k)[:3]: int(v) for k, v in CARACT_LARGA.findall(previo + " " + texto)}
        car = car if len(car) >= 4 else {}
    d = {
        "nombre": nom, "numero": num or c.get("num", ""),
        "ca": ca, "ca_asc": ca_asc, "dg": n, "caras": caras, "dg_bonus": bon, "pg": pg,
        "mov": _int(mov_t, 9) or 9, "mov_texto": mov_t,
        "ataques": efectos.de_ataques(_ataques(c.get("atq"), c.get("dano"), ba), c.get("atq"), c.get("dano"), c.get("esp"), texto),
        "ba": ba, "ts_clase": clase, "ts_nivel": nivel, "ts_cat": cat, "ts_texto": ts_txt,
        "moral": max(2, min(12, _int(c.get("ml"), 12 if re.search(r"n/?a|—|-|fanát", c.get("ml", "") or "", re.I) else 8) or 8)),
        "tesoro": (c.get("vt") or "").strip(" .;"), "alineamiento": _al(c.get("al")),
        "px": abs(_int(c.get("px"), 0) or 0), "px_estimado": "px" not in c,
        "inteligencia": c.get("int", ""), "tamano": c.get("tam", ""),
        "conjuros": c.get("conj", ""), "especial": c.get("esp", ""), "equipo": c.get("equipo", ""),
        "caracteristicas": car, "ficha": re.sub(r"\s+", " ", texto).strip(),
    }
    if d["px_estimado"]:
        XP = {0: 5, 1: 10, 2: 20, 3: 35, 4: 75, 5: 175, 6: 275, 7: 450, 8: 650, 9: 900, 10: 1100, 11: 1350, 12: 1600, 13: 1750, 14: 1900, 15: 2050}
        d["px"] = XP.get(min(n, 15), 2050 + (n - 15) * 150)
    d["pnj"] = es_pnj(d)
    return d


GENERICAS = ("golem|elemental|dragon|gigante|gigantes|felino|manada|enjambre|horda|oso|osos|arana|serpiente|lobo|rata|naga|troll|ogro|esqueleto|zombi|tiburon|tiranosaurio|cortina|estatua|armadura|lagarto|escorpion|demonio|diablo|lodo|cieno|"
             "limo|jalea|sapo|simio|murcielago|escarabajo|hormiga|avispa|abeja|cocodrilo|perro|aguila|cuervo|vibora|plaga|armas?|planta|hongo|gusano|mastin|caballo|babaza|espiritu|sombra|fantasma")


def es_pnj(d):
    """PNJ (personaje con nombre o con ficha de personaje) frente a criatura genérica."""
    nom = d["nombre"]
    if re.match(rf"(?:{GENERICAS})s?\b", norm(nom)) and not d["equipo"]:      # «Tiranosaurio Rex», «Golem, piedra», «Serpiente de agua»
        return False
    if d["caracteristicas"] or d["equipo"]:
        return True
    if d["numero"] and d["numero"] != "1":
        return False
    if re.match(r"(?i)(?:manada|horda|enjambre|plaga|grupo|banda|patrulla)\b", nom):
        return False
    primera = nom.split(",")[0].split(" de ")[0].split()[0] if nom.split() else ""
    if re.search(r"(?:s|es)$", primera.lower()) and not d["numero"] == "1":
        return False
    palabras = nom.replace(",", " ").split()
    if "," in nom or any(w[:1].isupper() for w in palabras[1:] if w.lower() not in ("de", "del", "la", "el")):
        return True
    return d["ts_clase"] not in ("Guerrero",) and bool(d["conjuros"] or d["ts_clase"] in ("Ladrón", "Mago", "Clérigo", "Paladín", "Druida", "Explorador", "Asesino", "Bardo", "Místico"))


LUGAR = re.compile(r"^(?:\d{1,2}[a-z]?\s*[.\-–)]+\s*)|\b(?:habitaci[oó]n|sala|c[aá]mara|pasillo|dormitorio|cocina|entrada|patio|s[oó]tano|almac[eé]n|capilla|cripta|establo|torre|planta|nivel|zona|[aá]rea|claro|camino|calle|plaza|puerta|puente|t[uú]nel|cueva|bodega|despensa|biblioteca|taller|tienda|posada|taberna)\b", re.I)


def _corregir_nombre(nombre, previo, conocidos, ocr):
    """Nombre de lugar («10. Habitación…») → la criatura que se nombra en el texto anterior; errores de OCR → nombre del bestiario."""
    import difflib
    base = re.sub(r"\s*\((?:[^)]*\b(?:ver|v[eé]ase|p[aá]g|manual|bestiario|BS\d|reglamento)\b[^)]*)\)", "", nombre, flags=re.I).strip(" :.")
    base = re.sub(r"\s*:\s*(?=\()", " ", base)          # «Magual: (Liche nivel 20)» → «Magual (Liche nivel 20)»
    sin_paren = re.sub(r"\s*\(.*?\)", "", base).strip()
    if conocidos and (LUGAR.search(sin_paren) or re.search(r"[A-Za-z]\d|\d[A-Za-z]", sin_paren)) and not (base.isupper() and not re.search(r"\d", base)):      # un sitio, o letras y cifras mezcladas por el OCR
        mejor = None
        ws = re.findall(r"[A-Za-zÁÉÍÓÚáéíóúñÑ]+", previo[-400:])
        for j in range(len(ws)):
            for cand in (" ".join(ws[j:j + 3]), " ".join(ws[j:j + 2]), ws[j]):
                k = norm(cand)
                if len(k) < 4:
                    continue
                hit = next((conocidos[v] for v in (k, k[:-1] if k.endswith("s") else None, k[:-2] if k.endswith("es") else None) if v and v in conocidos), None)
                if hit:
                    mejor = hit; break
        if mejor:
            return mejor
    if ocr and conocidos and norm(base) not in conocidos:
        cerca = difflib.get_close_matches(norm(base), list(conocidos), n=1, cutoff=0.8)
        if cerca:
            return conocidos[cerca[0]]
    return base


def _limpiar_nombre(nombre, previos):
    """Título que no es un nombre («14. Gran salón», «¡Un intruso!») → quien abre uno de los párrafos que siguen: «Zaroff Sangredogro (yelmo emplumado…».
    Y fuera lo que sobra alrededor: «Celda Este: Sacerdote de Taranis (enjuto y moribundo)», «Algunas estadísticas útiles Osgos»."""
    if re.match(r"\d{1,2}[a-z]?\s*\.\s|[¡¿].*[!?]$", nombre):
        for q in reversed(previos):
            m = re.match(r"((?:(?:El|La|Los|Las) [a-záéíóúñ]{4,}|(?!(?:Suelo|Techo|Puerta|Muebles|Sillares)\b)[A-ZÁÉÍÓÚÑ][a-záéíóúñ]+ [A-ZÁÉÍÓÚÑ][a-záéíóúñ]+))\s*\(", q)
            if m:
                return m.group(1)
    n = re.sub(r"^(?i:Celda\s+(?:norte|sur|este|oeste|central)\s*[:,]?|(?:algunas )?estad[ií]sticas(?: [uú]tiles)?(?: de)?\s*:?)\s+(?=[A-ZÁÉÍÓÚÑ])", "", nombre)
    n = re.sub(r"\s*\((?:[^()\d]*\.\s[^()\d]*|[a-záéíóúñ]+ y [a-záéíóúñ]+)\)", "", re.sub(r"\s*[\ue000-\uf8ff]\s*", " ", n)).strip(" .,:;")
    return n or nombre


CLASE_PJ = r"(?:palad[ií]n|paladina|mag[oa]|guerrer[oa]|cl[ée]rig[oa]|ladr[oó]n|ladrona|elf[oa]|enan[oa]|halfling|mediano|exploradora?|b[aá]rbar[oa]|druida|bardo|asesin[oa]|hechicer[oa]|sacerdot(?:e|isa)|m[ií]stic[oa]|monje)"
NO_NOMBRE = re.compile(r"(?i)^\s*(?:iniciativa\b|ca\s*:?\s*-?\d|al\s+(?:neutral|legal|ca[oó]tic)|velocidad\b|dg\s*:|(?:fue|des|con|int|sab|car)\s*:?\s*\d+\b|\((?!\d)|(?:criatura|constructo|monstruo|demonio|humanoide|bestia|no muerto)\s+(?:diminut|peque|median|grande|enorme|gigantesc)\w*\s*$|\W*prestigio\b|clase de armadura\b|dados de golpe\b|puntos de (?:golpe|vida)\b|prestigio\b|cantidad\b|(?:alineamiento|movimiento|moral|salvaci[oó]n|daño|ataques?)\s*:|valor (?:de |del )?(?:px|tesoro)\b|caracter[ií]sticas\b|tiradas? de salvaci|habilidades\b|equipo\b|conjuros\b|nota para el narrador|ap[eé]ndices?\b|introducci[oó]n\b|\(con forma|⟦"
                       r"|(?:fuerza|destreza|constituci[oó]n|inteligencia|sabidur[ií]a|carisma|veneno|varitas?|petrificaci[oó]n|par[aá]lisis|aliento|arma de aliento|sortilegios|conjuros?,)\b[^.]{0,40}\d|(?:FUE|DES)\s*:?\s*\d"
                       rf"|{CLASE_PJ}\b[^.]{{0,30}}\b(?:nivel\s*\d+|\d+\s*º?\s*nivel)(?:\s+(?:legal|neutral|ca[oó]tic[oa]))?\s*\.?\s*$)")
NIVEL_FINAL = re.compile(r"\s*,?\s*(?:\b(?:de\s+)?nivel\s*\d+|\b\d+\s*º?\s*nivel)\s*\.?\s*$", re.I)
# fichas de otras ediciones (5.ª, 3.5/OGL) que traen algunos módulos en un apéndice: no son fichas de la Marca
OTRA_EDICION = re.compile(r"Valor de desaf[ií]o|\bVD\s*\d|\bFort\s*[+\-]\d|Ataque base\s*/|\bVelocidad\s*:?\s*\d+\s*pies|\balcance\s+\d+\s*pies|Tiradas? de Salvaci[oó]n\s*:\s*(?:Des|Con|Sab|Fue)\b|\bdesprevenid[oa]\s+\d", re.I)
# el texto anterior a «CA» acaba en una palabra que sigue la frase: «…y dos campeones con CA6, DG 1-1…» es una mención, no una ficha
MENCION = re.compile(r"(?i)\b(?:con|de|y|tiene|tienen|como|sus|un|una|por|en|los|las|el|la|del|al|e|o)\s*$")
TS_PJ = [("veneno", r"veneno(?:\s+o\s+muerte)?"), ("varitas", r"varitas?(?:\s+m[aá]gicas)?"), ("paralisis", r"(?:petrificaci[oó]n\s+o\s+)?par[aá]lisis(?:\s+o\s+petrificaci[oó]n)?"),
         ("aliento", r"(?:arma\s+de\s+)?aliento(?:\s+de\s+drag[oó]n)?"), ("conjuros", r"(?:sortilegios|conjuros?)(?:,?\s+(?:varas|bast[oó]n|cetros?|y|o)\b[\w ,]{0,25}?)?")]


def salvaciones_pj(texto):
    """«Veneno o muerte 13; Varitas mágicas 14; …» (hojas de personaje) → {veneno: 13, …}; sólo si hay al menos tres."""
    out = {}
    for k, rx in TS_PJ:
        m = re.search(rf"(?i)\b{rx}\s*:?\s*(\d{{1,2}})\b", texto)
        if m:
            out[k] = int(m.group(1))
    return out if len(out) >= 3 else {}


def _dividir(parrafos):
    """Varios bloques en un mismo párrafo («Elfo salvaje (nivel 1). CA 8, DG 1… Campeón elfo salvaje (nivel 3). CA 6…»)."""
    import copy
    out, orig = [], []
    for io, p in enumerate(parrafos):
        ms = [m for m in INICIO.finditer(p.texto)]
        cortes = []
        for m in ms[1:]:
            ini = m.start() + (1 if p.texto[m.start()].isspace() else 0)
            pre = p.texto[:ini].rstrip()
            pre = pre[:-1] if pre.endswith(".") else pre
            frase = pre.rfind(". ")
            nombre = p.texto[frase + 2:ini].strip(" .") if frase >= 0 else ""
            if 0 < len(nombre) < 70 and es_inicio(p.texto[ini:ini + 400]) and len(set(trocear(p.texto[ini:ini + 250]))) >= 4:
                cortes.append(frase + 2)
        if not cortes:
            out.append(p); orig.append(io); continue
        prev = 0
        for c in cortes + [len(p.texto)]:
            q = copy.copy(p); q.texto = p.texto[prev:c].strip(); out.append(q); orig.append(io); prev = c
    return out, orig


_DG_CA = re.compile(r"\b((?:DG|Dg)\s*:?\s*\d+[^;,.\n]{0,12}[;,.]?\s*(?:(?i:PV|PG|PdG)\s*:?\s*\d+\s*[;,.]?\s*)?)((?i:CA)\s*:?\s*-?\d+(?:\s*[(\[][^)\]]{1,28}[)\]])?)\s*[;,.]?\s*")
_CAR = r"[ :]*(\d{1,2})\s*[;,]?\s*"
_CAR_CORTAS = re.compile(rf"\bFu(?:e|erza)?{_CAR}Des{_CAR}Con{_CAR}Int{_CAR}Sab{_CAR}Car{_CAR}", re.I)


def _a_la_marca(t):
    """Variantes de aficionados, puestas como las del libro: la CA la primera («DG 5; PV 50; CA 15; …»), las características abreviadas
    («Fu 14, Des 16…») y sin «Atacar a CA 0: 19», que no es la CA de nadie."""
    t = re.sub(r"(?<!\S)[-–•]\s?(?=(?:CA|DG|PG|PX|Clase de armadura|Dados de golpe|Puntos de|Movimiento|Ataques?|Daño|Moral|Alineamiento|Valor PX|Salvaci[oó]n|Tesoro|Habilidades)\b\s*:?)", "", t, flags=re.I) if re.search(r"(?i)[-–•]\s?(?:CA|Clase de armadura)\s*:?\s*-?\d", t) or re.match(r"[-–•]\s?[A-ZÁÉÍÓÚ][\w ]{1,20}:", t) else t
    t = re.sub(r"\bPG\s*:?\s*((?:\d+\s*,\s*)*\d+)(\s*de media)?\s*\((\d+(?:/\d+)?(?:[+-]\d+)?)\s*DG\)", r"DG \3; PG: \1;", t)      # «PG: 5,4,7,4 (1DG)»
    t = re.sub(r"\[(CA\s*-?\d+)", r"\1", re.sub(r"(\[CA[^\[\]]*(?:\[[^\]]*\])?[^\[\]]*?;\s*)PG(\s*\d+d\d)", r"\1DG\2", t))      # «Nutria gigante [CA 4 (16); PG 5d8; …]»
    t = re.sub(r"\bAtacar a CA\s*0\s*:?\s*\d+", "", t)
    t = re.sub(r"^PG\s+[A-ZÁÉÍÓÚa-záéíóúñ][\w ]{3,28}:\s*(?=\d)", "PG: ", t)      # «PG Capilla: 15»
    if re.search(r"\b(?:DG|Dg)\b.*?\b(?:A[Tt]|ATAQUES?-|ataques?)\s+\d", t) or re.search(r"\bA[Tt] \d", t) and re.search(r"\b(?:CA|MV|BA)\b", t):      # «DG 3, At 1 x mordisco (1d6), BA +1, GAC0 17, MV 12m, S G3, M 9, AL Caótico»
        t = re.sub(r"\bGAC[0O]\s*:?\s*\d+\s*[,;]?", "", t)
        t = re.sub(r"\b(?:A[Tt]|ataques?)\s+(?=\d)", "Ataques: ", t)
        t = re.sub(r"(?<=[;,])\s*D\s+(?=\d)", " Daño: ", t); t = re.sub(r"(?<=[;,\s])S (?=(?:G|C|M|L|E|H|D)\d|(?:Guerrero|Mago|Cl[eé]rigo|Ladr[oó]n|Elfo|Enano)\b)", "TS ", t); t = re.sub(r"(?<=[;,\s])M (?=\d{1,2}\b|NA\b)", "ML ", t)
    t = re.sub(r"\b(ATAQUES?|SALV)-\s*", lambda m: m.group(1).capitalize() + ": " if m.group(1) != "SALV" else "TS: ", t)
    t = re.sub(r"\bATAQUES?\s*:?\s+(?=[\dA-ZÁÉÍÓÚa-z])", "Ataques: ", t)
    t = _CAR_CORTAS.sub(r"FUE \1 DES \2 CON \3 INT \4 SAB \5 CAR \6. ", t)
    return _DG_CA.sub(lambda m: f"CA {re.sub(r'(?i)^ca *:? *', '', m.group(2))}; {re.sub(r'(?i)pv|pg|pdg', 'PG', m.group(1)).strip(' ;,.')}; ", t)


_SUELTO = re.compile(r"\s*(?:\d{1,3}|(?:Maestr[ií]as|B[aá]sico|Entrenado|Expert[oa]|Maestr[oa])\s*:.*)$")      # el número de la página o las maestrías, en medio de una ficha de un campo por línea


def extraer(parrafos, secciones_de, conocidos=None):
    """Busca fichas en la lista de párrafos. `secciones_de(i)` → título de la sección del párrafo i.
    Devuelve [(datos, indices_de_parrafos_usados)]."""
    import copy
    out, usados = [], set(); parrafos = list(parrafos)
    for i, p in enumerate(parrafos):
        if p.tipo not in ("titulo", "tabla") and (t := _a_la_marca(p.texto)) != p.texto:
            parrafos[i] = copy.copy(p); parrafos[i].texto = t
    parrafos, orig = _dividir(parrafos)
    _secc = secciones_de
    secciones_de = lambda i: _secc(orig[i])  # noqa: E731
    for i, p in enumerate(parrafos):
        if i in usados or p.tipo == "titulo":
            continue
        m = INICIO.search(p.texto)
        if not m:
            continue
        ini = m.start() if not p.texto[m.start()].isspace() else m.start() + 1
        while ini < len(p.texto) and p.texto[ini] in " ;,(":
            ini += 1
        texto = p.texto[ini:]
        antes = p.texto[:ini].strip()
        idx = [i]
        # continuación de la ficha en los párrafos siguientes (dos columnas, «Especial:», «Conjuros:», «Equipo:»)
        j = i + 1
        while j < len(parrafos) and parrafos[j].tipo != "titulo" and len(idx) < 18:
            t = parrafos[j].texto
            k = trocear(t)
            empieza_clave = bool(re.match(r"^\s*(?:" + "|".join(r for _, r in CLAVES) + r")\s*[:.]?", t))
            if (empieza_clave or texto.rstrip().endswith(":")) and not INICIO.match(t) and k:
                texto += " " + t; idx.append(j); j += 1; continue
            if _SUELTO.match(t) and j + 1 < len(parrafos) and len(idx) > 1:
                if not t.strip().isdigit():
                    texto += " " + t
                idx.append(j); j += 1; continue
            break
        if not es_inicio(texto):
            continue
        if MENCION.search(antes) or OTRA_EDICION.search(texto[:600] + " " + (parrafos[i + 1].texto[:300] if i + 1 < len(parrafos) else "")):
            continue
        # nombre: línea corta inmediatamente anterior o el título de la sección
        nombre, previo = "", antes
        a2 = re.sub(r"^\d{1,2}\s*[.)\-–]+\s*", "", antes).strip().rstrip(".:;").strip()
        if re.match(r"(?:el|la|los|las|de|del|con|y|al)\s", a2) or antes.rstrip().endswith(".") and i and parrafos[i - 1].tipo == "titulo" and len(a2.split()) > 3:
            a2 = ""                                    # el final de una frase, o una frase entre el título y la ficha
        if a2 and not NO_NOMBRE.match(a2) and len(a2) < (95 if a2 != antes else 60) and "." not in re.sub(r"\(.*?\)", "", a2):
            nombre = a2
        k = i - 1
        bloque_prev = []
        # «RATA COMÚN Atacarán en dos grupos…»: nombre en mayúsculas al principio del párrafo anterior
        if not nombre and i > 0 and parrafos[i - 1].tipo != "titulo":
            mm = re.match(r"^((?:[A-ZÁÉÍÓÚÑÜ]{2,}\s+){0,4}[A-ZÁÉÍÓÚÑÜ]{3,})\s+[A-ZÁÉÍÓÚ][a-záéíóúñ]", parrafos[i - 1].texto)
            if mm:
                nombre = mm.group(1)
                bloque_prev = [parrafos[i - 1].texto[mm.end(1):].strip()]
        variante = False; cantidad = ""
        while k >= 0 and not nombre:
            q = parrafos[k]
            if re.fullmatch(r"\s*\d{1,3}\s*", q.texto):      # el número de la página
                bloque_prev.insert(0, ""); k -= 1; continue
            mm = re.match(r"(?i)\W*(?:monstruos?|enemigos?|criaturas?)\s*:\s*(\d*\s*[^.:;]{4,40})\.?\s*$", q.texto)
            if mm:                                     # «Monstruo: 3 ratas gigantes.»
                nombre = re.sub(r"^(\d*\s*)(\w)", lambda x: x.group(1) + x.group(2).upper(), mm.group(1)); break
            mm = re.match(r"([A-ZÁÉÍÓÚÑÜ][A-ZÁÉÍÓÚÑÜ'’ -]{2,38}[A-ZÁÉÍÓÚÑÜ])\s*:\s+\S", q.texto)
            if mm and not NO_NOMBRE.match(q.texto) and len(q.texto) > 60:      # «AMMUT: antes de que las gentes de Visirtán…», unos párrafos más arriba
                nombre = mm.group(1); bloque_prev.insert(0, q.texto); break
            ml = re.match(r"\W*((?:[A-ZÁÉÍÓÚÑ][\wáéíóúñ]+)(?:\s+(?:de\s+|del\s+|la\s+|el\s+)*[A-ZÁÉÍÓÚÑ][\wáéíóúñ]+){1,3})\s*[.:,]", q.texto) if q.tipo == "lista" and i - k <= 3 else None
            if ml:                                     # «- Maestro Bautista Núñez. Vive en 11, dirige la tienda…»
                nombre = ml.group(1); bloque_prev.insert(0, q.texto); break
            mc = re.match(r"(?i)\s*(?:cantidad|n[uú]mero(?: de apariciones)?|n[.º°]+ (?:de )?apariciones)\s*:\s*(.{1,70})$", q.texto)
            if mc:                                     # «Cantidad: 2-20 (2d10)»: el nombre está más arriba
                n_ = re.search(r"\d*d\d+(?:\s*[+x]\s*\d+)?|\d+", mc.group(1)[mc.group(1).find("(") + 1:] if re.search(r"\(\s*\d*d\d", mc.group(1)) else mc.group(1))
                cantidad = cantidad or (n_.group().replace(" ", "") if n_ else ""); bloque_prev.insert(0, ""); k -= 1; continue
            if NO_NOMBRE.match(q.texto) and len(q.texto) < 300:
                # «Explorador nivel 4», «Características», «Fuerza 16 +2», «Iniciativa +2;», «Nota para el narrador»…
                variante = variante or bool(re.match(r"(?i)\s*nota para el narrador", q.texto))
                bloque_prev.insert(0, q.texto)
                if len(bloque_prev) > 24:
                    break
                k -= 1; continue
            if q.tipo == "titulo":
                if re.fullmatch(r"(?:habilidades?(?: especiales| adicionales)?|especial|conjuros?.*|equipo|t[aá]cticas|estad[ií]sticas|notas?|descripci[oó]n|inmunidades|ataques?)", norm(q.texto)):
                    k -= 1; continue
                nombre = q.texto; break
            if len(q.texto) < 60 and not q.texto[:1].islower() and (not re.search(r"[.,;]$", q.texto) or k == i - 1 and len(q.texto) < 40 and not (k and parrafos[k - 1].tipo == "titulo") and re.fullmatch(r"[A-ZÁÉÍÓÚÑ][^.,;:]+\.", q.texto) and not re.match(r"\d", q.texto)) and not CARACT.search(q.texto) and k == i - 1 - len(bloque_prev):
                nombre = q.texto
                # «(5)» suelto: es el número de criaturas; el nombre está en la línea anterior
                if re.fullmatch(r"\(\s*[\dd\s\-–+]+\)", nombre.strip()) and k > 0 and len(parrafos[k - 1].texto) < 70:
                    nombre = parrafos[k - 1].texto + " " + nombre.strip()
                break
            bloque_prev.insert(0, q.texto)
            if len(bloque_prev) > 12:
                break
            k -= 1
        if variante and out and abs(out[-1][0]["pag"] - p.pag) <= 2:
            nombre = out[-1][0]["nombre"] + " (variante)"
        if not nombre:
            nombre = secciones_de(i) or "Criatura"
        if not re.search(r"[A-Za-zÁÉÍÓÚáéíóúñÑ]{3}", nombre) or re.match(r"⟦", nombre or ""):
            nombre = secciones_de(i) or "Criatura"
        nombre = NIVEL_FINAL.sub("", nombre).strip() or nombre
        mc = re.match(r"(?i)las (?:caracter[ií]sticas|estad[ií]sticas) (?:de|del)\s+(?:el\s+|la\s+)?(\S.{2,38}?)\s+son\b", nombre); sec = secciones_de(i) or ""
        if mc and norm(mc.group(1)) in norm(sec) and len(sec) < 45:      # el título lleva el nombre completo: «Istanel el Erudito»
            nombre = sec
        previo = " ".join(bloque_prev) + " " + antes
        es_ocr = any(l.ocr for l in p.lineas)
        nombre = _corregir_nombre(nombre, " ".join(q.texto for q in parrafos[max(0, i - 3):i]), conocidos or {}, es_ocr)
        nombre = _limpiar_nombre(nombre, bloque_prev)
        d = analizar(texto, nombre, previo)
        if not d or (re.match(r"(?i)\s*(?:cap[ií]tulo|acto|escena|parte|[ií]ndice)\b", nombre) and "dg" not in trocear(texto)):
            continue                                   # «…el posadero (CA 9; PG 4)…» en mitad del relato: no es una ficha
        d["pag"] = p.pag
        if cantidad and not d["numero"]:
            d["numero"] = cantidad if cantidad != "1" else ""
        sv = salvaciones_pj(previo) or salvaciones_pj(texto)
        if sv:
            d["salvaciones"] = sv
        # descripción: párrafos entre el título y la ficha (si pertenecen a esta criatura)
        desc = [q for q in bloque_prev if not CARACT.search(q)]
        d["descripcion"] = desc[-6:] if (k >= 0 and parrafos[k].tipo == "titulo") else []
        despues = []                                    # «Mordedura agonizante: TS contra venenos…» suele ir justo debajo de la ficha
        for q in parrafos[max(idx) + 1:max(idx) + 3]:
            if q.tipo != "texto" or len(q.texto) > 700 or "dg" in trocear(q.texto):
                break
            despues.append(q.texto)
        d["ataques"] = efectos.completar(d["ataques"], despues + d["descripcion"])
        for at in d["ataques"]:
            for e in at[3] if len(at) > 3 else []:
                e.pop("provisional", None)
        usados.update(idx)
        out.append((d, sorted({orig[j] for j in idx})))
    return out
