"""Quién sale en la aventura sin ficha propia: criaturas del bestiario que el texto cita con su número («1d4 gólems de piedra») y personajes con
nombre propio de los que el módulo no da valores."""
import collections, re
from html import escape
from types import SimpleNamespace

from .fichas import norm

NUM = {"dos": "2", "tres": "3", "cuatro": "4", "cinco": "5", "seis": "6", "siete": "7", "ocho": "8", "nueve": "9", "diez": "10", "doce": "12", "quince": "15", "veinte": "20"}
# «una sombra de lo que fue», «parece una pesadilla»: palabras corrientes que también son criaturas
CORRIENTES = {"sombra", "pesadilla", "noble", "comerciante", "aguila", "espectro", "medusa", "tigre", "serpiente", "cuervo", "caballo", "humano", "elfo", "enano", "plebeyo", "guardia", "soldado", "mula", "perro",
              "gato", "ladron", "asesino", "sacerdote", "marinero", "dragon", "mercader", "aldeano", "explorador", "mago", "guerrero", "mediano", "tormenta", "aparicion", "aranas", "momia", "fauce", "capitan", "primogenito", "cosechado", "desbocado", "ascuas", "acosador", "nomada", "incorporeo", "gacela", "dromedario", "jabali", "ciervo", "comerciante", "mercenario", "pirata"}
NEGADO = re.compile(r"\b(?:estatuas?|cuadros?|tapi[cz]\w*|grabados?|dibujos?|disecad\w+|figuras?|estatuillas?|forma de|como|parec\w+|imagen|cr[aá]neos?|piel|huesos?|cad[aá]ver\w*|restos|silueta|ha[bn]?[íi]?an? sido|bordad\w+)\b", re.I)


LEGAL = re.compile(r"Open Game (?:License|Content)|Product Identity|copyright|Leyendas de la Marca del Este,? o |reglamento de (?:Leyendas|Cr[oó]nicas)", re.I)


def bestiario(ref, juego):
    """Nombre normalizado (y su plural) → ficha del compendio."""
    out = {}
    for e in ref.get("actores", []):
        if e["juego"] != juego:
            continue
        n = norm(re.sub(r"\s*\(.*?\)", "", e["doc"]["name"])).split(",")[0].strip()
        if len(n) < 4:
            continue
        ws = n.split(); pl = [w if w in ("de", "del", "la", "las", "los") else w + ("s" if w[-1] in "aeiou" else "" if w[-1] == "s" else "es") for w in ws]
        i = ws.index("de") if "de" in ws else len(ws)                       # «gólems de piedra»
        ps = [w + "s" if w[-1] not in "s" else w for w in ws]                  # «gólems», «orcs»
        for v in {n, " ".join(pl), " ".join(pl[:1] + ws[1:]), " ".join(pl[:i] + ws[i:]), " ".join(ps[:i] + ws[i:])}:
            out.setdefault(v, e)
    return out


# señales de que la criatura está ahí para encontrarla, no de que se hable de ella
PRESENTE = re.compile(r"\b(?:atac\w+|combat\w+|enfrent\w+|surg\w+|sal(?:ga|en?|ir[aá]n?|ir)|emerg\w+|aparec\w+|acech\w+|guard\w+|protegid\w+|custodi\w+|vigila\w*|patrulla\w*|se esconde\w*|se abalanz\w+|dispuest\w+|encontrar\w*|se encuentran?|hay|habita\w*|moran?|viven?|anida\w*|"
                      r"convoca\w*|invoca\w*|al mando|capitanead\w+|llamad\w+|hostil\w*|derrot\w+|emboscad\w+|sorprend\w+|jinetes?|probabilidad\w*|posibilidad\w*)\b|\bDG\b|\bPG\b", re.I)
ACTUA = re.compile(r"\s+(?:\w+\s+){0,3}?(?:atac\w+|surg\w+|sal(?:e|ta|dr[aá]|tar[aá])|emerg\w+|aparec\w+|acech\w+|duerm\w+|encadenad\w+|vigila\w*|guarda\w*|custodia\w*|patrulla\w*)\b", re.I)      # «un gusano púrpura surgirá del pozo»
RE_CORTA = re.compile(r"(?:\b(?:de\s+)?(\d+(?:\s*a\s*\d+)?|\d*d\d+(?:\s*\+\s*\d+)?|una?|" + "|".join(NUM) + r")\s+)?([A-Za-zÁÉÍÓÚáéíóúñ][A-Za-zÁÉÍÓÚáéíóúñü ]{3,40}?)\s*\((CA\s*:?\s*-?\d[^()]*?\bPG\s*:?\s*\d[^()]*?\b(?:ATQ?|DG|D|Daño)\b[^()]*)\)", re.I)


SUELTA = re.compile(r"\s*(\d*[dD]\d+(?:\s*[x×+]\s*\d+)?)\s+([A-Za-zÁÉÍÓÚáéíóúñ]{4,}(?:\s+(?:de\s+)?[a-záéíóúñ]{4,})?)\s*(?:[.,;:(*]|$)")
NO_CRIATURA = re.compile(r"(?:dia|hora|turno|asalto|semana|mes|ano|minuto|metro|kilo|pie|punto|gema|joya|poci|pergamin|moneda|racion|objeto|arma|armadura|escudo|flecha|virote|miembro|habitante|persona|pj|pg|pv|dano|vez|vec|nivel|libro|carta|cofre|saco|barril|trampa|"
                         r"pieza|piedra|diamante|perla|rubi|esmeralda|zafiro|cantidad|resultado|tirada|dado|hexagono|legua|milla|botella|frasco|vial|llave|hierba|planta|fruta|seta|arbol|puerta|sala|casa|barco|bote|canoa|carro|baul|anillo|varita|personaje|jugador|"
                         r"aventurero|heroe|victima|superviviente|herido|muerto|cadaver|huella|ruido|grito)\w{0,3}\b")


def _singular(n):
    return " ".join(re.sub(r"ones$", "ón", w) if w.endswith("ones") else re.sub(r"(?:(?<=[aeiouáéíóú][nrld])es|(?<=[aeiou])s)$", "", w) for w in n.split())


def cortas(textos):
    """Fichas mínimas entre paréntesis: «De 2 a 5 espumarios (CA 7; PG 18; AT 1/2/2; D 2D8/2D8/2D6)». → [(nombre, número, datos)]"""
    from .fichas import analizar
    out = []
    for t, pag in textos:
        for m in RE_CORTA.finditer(t):
            f = re.sub(r"\bATQ?\b\s*:?", "ATQ:", re.sub(r"(?<=[;,])\s*D\s+(?=\d*[dD]\d)", " Daño: ", m.group(3))); nom = _singular(m.group(2).strip())
            pg = int(re.search(r"PG\s*:?\s*(\d+)", f, re.I).group(1)); f = f if re.search(r"\bDG\b", f) else re.sub(r"(;|$)", f"; DG: {max(1, round(pg / 4.5))} ({pg} PG);", f, count=1)
            d = analizar(f, nom[:1].upper() + nom[1:])
            if d:
                n = re.sub(r"\s*a\s*", "-", (m.group(1) or "").lower()); d.update(numero=NUM.get(n, "" if n in ("un", "una", "1") else n.replace(" ", "")), pag=pag, descripcion=[], ficha=m.group().strip(), pnj=False)
                out.append(d)
    return out


def criaturas(pars, actores, ref, juego, excluir=(), filas=()):
    """Criaturas que salen en el texto o en las tablas de encuentros (`filas`: [(texto, pág.)]) y no tienen ficha en la aventura. → [actor]
    Un número («1d4 osos»), una fila de tabla o varias menciones con señales de encuentro bastan; una comparación o un adorno, no."""
    bes = bestiario(ref, juego); hay = {norm(re.sub(r"\s*\(.*?\)", "", a["datos"]["nombre"])) for a in actores}
    raiz = lambda x: " ".join(re.sub(r"(?:es|s|e)$", "", w) for w in x.split())  # noqa: E731
    raices = {raiz(h) for h in hay}; vistas = collections.OrderedDict(); out = []
    textos = [(p.texto, p.pag, False) for i, p in enumerate(pars) if p.tipo not in ("titulo", "tabla", "cuadro") and i not in excluir and not LEGAL.search(p.texto)] + [(t, pag, True) for t, pag in filas]
    for d in cortas([(t, pag) for t, pag, _ in textos]):
        r = raiz(norm(d["nombre"]))
        if r in raices:
            continue
        raices.add(r); e = bes.get(norm(d["nombre"])); base = _del_bestiario({"e": e, "pag": d["pag"], "numero": d["numero"], "frase": d["ficha"]}) if e else {"incluir": True, "carpeta": "Criaturas", "notas_html": "", "equipo": [], "citada": True}
        if e:                                              # lo que da el módulo manda; lo demás, del bestiario
            base["datos"].update({k: d[k] for k in ("ca", "ca_asc", "pg", "ficha")}); base["usar_sistema"] = False
        else:
            base["datos"] = d; base["notas_html"] = f"<p>{d['ficha']}</p>"
        out.append(base)
    # el nombre más largo primero: «gólem de piedra» antes que «gólem»
    rx = re.compile(r"\b(" + "|".join(map(re.escape, sorted(bes, key=len, reverse=True))) + r")\b") if bes else None
    RN = re.compile(r"(?:^|\s)(\d{1,2}|\d*d\d+(?:\s?\+\s?\d+)?|" + "|".join(NUM) + r"|un par de|varios|varias|otros|(?:un\s+)?nuevo|un|una|el|la|los|las)\s+(?:(?:grandes?|enormes?|feroz|feroces|furios[oa]s?|peque[nñ][oa]s?|siniestr[oa]s?|viej[oa]s?|jov\w+|enorme|terribles?)\s+)?$")
    for t, pag, fila in textos if rx else ():
        tn = norm(t); lon = len(tn) == len(t)
        for m in rx.finditer(tn):
            x = m.group(1); e = bes[x]; r = raiz(x)
            if r in raices or any(r in h.split() or h in r.split() for h in raices) or NEGADO.search(tn[max(0, m.start() - 45):m.start()]) or NEGADO.search(tn[m.end():m.end() + 14]) or lon and t[m.start()].isupper() and not re.search(r"(?:^|[.!?:•]\s*)$", t[:m.start()]) and " " not in x and not fila:
                continue
            q = RN.search(tn[max(0, m.start() - 26):m.start()]); n = q.group(1) if q else ""; num = NUM.get(n, n.replace(" ", "") if re.match(r"\d", n) else "")
            comun = x in CORRIENTES or r in CORRIENTES or x.split()[0] in CORRIENTES and " " not in x; con = bool(PRESENTE.search(t[max(0, m.start() - 90):m.end() + 60]))
            if comun and "d" not in num:
                continue
            quien = re.match(rf"\s+(?:llamad[oa]\s+|de nombre\s+)?({MAY})", t[m.end():]) if lon else None
            if quien and any(norm(quien.group(1)) in h for h in hay):      # «el vampiro Dinarius», que ya tiene su ficha
                continue
            v = vistas.setdefault(e["uuid"], {"e": e, "pag": pag, "numero": "", "puntos": 0, "alias": collections.Counter(), "frase": t[max(0, m.start() - 90):m.end() + 110].strip()})
            v["puntos"] += 3 if fila and (num or n or len(t) < 60) or num and num != "1" else 3 if n in ("un", "una") and (ACTUA.match(t[m.end():]) or re.search(r"\bhay\s+una?\s+(?:\w+\s+)?$", tn[:m.start()])) else 1.5 if n in ("un", "una", "1", "el", "la", "los", "las") and con else 1 if con else 0.4
            v["numero"] = v["numero"] or (num if num != "1" else "")
            if quien:
                v["alias"][quien.group(1)] += 1
    for v in vistas.values():
        if v["puntos"] >= 3:
            a = _del_bestiario(v); nom, veces = (v["alias"].most_common(1) or [("", 0)])[0]
            if veces > 1 and not v["numero"]:                # «el vrock Grazumbro»
                a["datos"]["nombre"] = f"{nom}, {a['datos']['nombre'].lower()}"
            out.append(a)
    # «5d10 pirañas»: están en la tabla de encuentros, pero ni el módulo ni el compendio dicen cómo son
    for t, pag in filas:
        m = SUELTA.match(t); n = _singular(m.group(2)).strip() if m else ""; r = raiz(norm(n))
        if not m or not r or r in raices or NO_CRIATURA.match(norm(n)) or any(norm(m.group(2)).startswith(b + " ") or norm(m.group(2)) == b for b in bes) or any(raiz(norm(a["datos"]["nombre"])).startswith(r) for a in out):
            continue
        cual = {raiz(w) for w in re.findall(r"\w{4,}", norm(t[m.end(2):m.end(2) + 25]))}      # «2d10 arañas gigantes, cangrejo» es la araña cangrejo
        if any(raiz(k).split()[0] == r.split()[0] and cual & set(raiz(k).split()[1:]) for k in {*hay, *(norm(a["datos"]["nombre"]) for a in out)} if k):
            continue
        raices.add(r); a = _persona(n[:1].upper() + n[1:], "", 0, [SimpleNamespace(tipo="texto", texto=t, pag=pag)], [m.group(2)], "", None)
        out.append(sin_datos(a, re.sub(r"\s", "", m.group(1)), t[:400], pag))
    return out


def sin_datos(a, numero, frase, pag):
    """La ficha de relleno de `_persona`, para una criatura que nadie dice cómo es."""
    a["datos"].update(pnj=False, numero=numero)
    a.update(carpeta="Criaturas", frase=frase, notas_html=f"<p>{escape(frase)}</p><p><em>Sale en la pág. {pag}. Ni el módulo ni el compendio dan su ficha: pon tú los valores.</em></p>")
    return a


def _del_bestiario(v):
    doc = v["e"]["doc"]; s = doc["system"]; hd = s.get("hd") or {}; ac = s.get("ac") or {}
    mv = re.match(r"([A-Za-zÁÉÍÓÚáéíóú]+)\s*(\d+)", str(s.get("saveText") or "")); ca = ac.get("value") if isinstance(ac.get("value"), int) else 9
    at = [[i["name"], (i["system"].get("damage") or "1d6"), ""] + ([i["system"]["extras"]] if i["system"].get("extras") else []) for i in doc.get("items") or [] if i.get("type") in ("weapon", "attack", "npcAttack") and isinstance(i.get("system"), dict)]
    d = {"nombre": re.sub(r"\s*\(\d*d?\d+[^)]*\)$", "", doc["name"]), "numero": v["numero"], "ca": ca, "ca_asc": 19 - ca, "dg": hd.get("count") or 1, "caras": hd.get("faces") or 8, "dg_bonus": hd.get("bonus") or 0,
         "pg": (s.get("hp") or {}).get("max") or 4, "mov": s.get("movement") if isinstance(s.get("movement"), int) else 9, "mov_texto": s.get("movementText") or "", "ataques": at, "ba": s.get("ba") or 0, "ts_clase": "Guerrero",
         "ts_nivel": int(mv.group(2)) if mv else max(1, hd.get("count") or 1), "ts_cat": s.get("saveCat") or "F", "ts_texto": s.get("saveText") or "", "moral": s.get("morale") or 8, "tesoro": s.get("treasure") or "",
         "alineamiento": s.get("alignment") or "", "px": s.get("xp") or 0, "px_estimado": False, "inteligencia": "", "tamano": s.get("size") or "", "conjuros": "", "especial": "", "equipo": "", "caracteristicas": {}, "descripcion": [],
         "ficha": f"Citada en la pág. {v['pag']}: «…{v['frase']}…»", "pag": v["pag"], "pnj": False}
    return {"incluir": True, "carpeta": "Criaturas", "datos": d, "notas_html": "", "equipo": [], "citada": True, "usar_sistema": True}


# ---------------------------------------------------------------- personajes con nombre
OFICIO = ("alcalde|alcaldesa|posader[oa]|taberner[oa]|herrer[oa]|capit[aá]na?|sargento|guardias?|guardabosques|soldado|mercader|comerciante|sacerdote|sacerdotisa|cl[eé]rigo|mag[oa]|bruj[oa]|hechicer[oa]|nigromante|alquimista|rey|reina|duque|"
          "duquesa|conde|condesa|bar[oó]n|baronesa|señor|señora|lord|lady|dama|pr[ií]ncipe|princesa|noble|joven|ancian[oa]|niñ[oa]|muchach[oa]|hij[oa]|herman[oa]|padre|madre|espos[oa]|marido|mujer|hombre|viud[oa]|ladr[oó]n|ladrona|aprendiz|"
          "elf[oa]|enan[oa]|halfling|mediano|semielf[oa]|semiorco|l[ií]der|jef[ea]|caudillo|gu[ií]a|cazador|cazadora|explorador|exploradora|palad[ií]n|guerrer[oa]|bardo|druida|cham[aá]n|curander[oa]|im[aá]n|regente|maestr[oa]|vampir[oa]|liche|"
          "demonio|bandid[oa]|mercenari[oa]|erudit[oa]|sabi[oa]|escriba|bibliotecari[oa]|granjer[oa]|pescador|carnicer[oa]|panader[oa]|enterrador|prisioner[oa]|marinero|vecin[oa]|t[ií][oa]|abuel[oa]|prometid[oa]|consejer[oa]|embajador|"
          "emperador|emperatriz|visir|califa|sult[aá]n|sultana|sahir|gobernador|gobernadora|asceta|profeta|chic[oa]|centauro|niet[oa]|hereder[oa]|galen[oa]|mendig[oa]|hermitaño|ermitaño|bisabuel[oa]|amig[oa]|criad[oa]|mayordomo|monje|abad|abadesa|obispo|general|comandante|teniente|juglar|adivin[oa]|or[aá]culo")
MAY = r"[A-ZÁÉÍÓÚÑ][a-záéíóúñüâêîôûůà'’]+(?:-[A-Za-záéíóúñ’']+){0,3}-?"
NOMBRE = rf"{MAY}(?:(?:\s+(?:de la|de|del|bin|ibn|bent|von)\s+|\s+el\s+|\s+(?:[Aa]l-)?|\s+al-?){MAY}){{0,3}}"
SUYO = r"esp[ií]ritus?|cuerpo|cad[aá]ver|llanto|diario|habitaci[oó]n|alcoba|voz|rostro|mirada|ojos|manos?|muerte|tumba|alma|corazón|hij[oa]|herman[oa]|espos[oa]|padre|madre|marido|viud[oa]|hereder[oa]|niet[oa]"
TRATO = "encontr|localiz|conoc|mat|rescat|ayud|convenc|salv|captur|visit|acompañ|derrot|engañ|proteg|asesin|liber|deten|pregunt|interrog|escolt|persig|secuestr|enamor|convirt|cur|entreg"
VERBO = (r"(?:dice|dir[aá]|explica\w*|cuenta|contar[aá]|responde\w*|pide|pedir[aá]|quiere|sabe|teme|vive|viv[ií]a|muri[oó]|agradece\w*|ofrece\w*|desea|cree|odia|ama|trabaja|sonr[ií]e|mira|habla\w*|susurra|grita|"
         r"ataca\w*|lucha\w*|intenta\w*|huy\w+|escap\w+|decid\w+|confes\w+|afirma|asegura|observa|espera\w*|acompañ\w+|contrat\w+|conoc\w+|recuerda|llor\w+|es un[ao]?|era un[ao]?|est[aá] (?:sentad|enfad|muert|heri|dispuest|encerrad)\w+)")
LUGAR = re.compile(r"\b(?:en|a|hacia|desde|hasta|por|cerca de|ciudad de|villa de|pueblo de|reino de|imperio|valle de|isla|montes?|montañas?|bosque|r[ií]o|mar|califato de|capital|castillo de|torre de|habitantes? de|aldea de|poblado de|tribu de|familia|clan|tierras? de|región de|calle|plaza|posada|taberna|templo de|"
                   r"dios|diosa|deidad|culto (?:de|a)|sacerdot\w+ de|orden de|calendario|mes de|gremio|casa de)\s+(?:el\s+|la\s+|los\s+|las\s+)?$", re.I)
NO_NOMBRE = re.compile(r"^(?:Marca|Aventuras?|Cr[oó]nicas|Leyendas|Narrador|Director|Manual|Reglamento|Destreza|Fuerza|Constituci[oó]n|Inteligencia|Sabidur[ií]a|Carisma|Nota|Tabla|M[oó]dulo|Gran|Sala|Hombres?|Mujer|Conjuros?|Nivel|Ataques?|Daño|Moral|Tesoro|"
                       r"Movimiento|Alineamiento|Salvaci[oó]n|Clase|Dados|Puntos|Ajs?|Pjs?|Pnjs?|Los|Las|El|La|Un|Una|Si|No|En|Al|Por|Con|Para|Cuando|Como|Pero|Tras|Este|Esta|Estos|Estas|Aqu[ií]|Todo|Todos|Cada|Dos|Tres|Su|Sus|Se|Es|Que|Qu[eé]|Imperio|Reino|"
                       r"Casa|Castillo|Isla|Bah[ií]a|Templo|Torre|Bosque|Montañas?|Valle|Camino|Paso|Picos?|Ciudad|Puerto|Posada|Taberna|Campamento|Orden|C[ií]rculo|Consejo|Compañ[ií]a|Sol|Luna|Norte|Sur|Este|Oeste|Dios(?:es)?|Bola|Curar|Detectar|Fulgor|Tras|"
                       r"Hermanas?|Hijos?|Señor(?:es)?|Edici[oó]n|Autor|Ilustraci\w+|Cartograf\w+|Maquetaci\w+|Permite|Alcance|Duraci[oó]n|Velocidad|Sentidos|Habilidad\w*|Lenguajes?|Dotes|Adem[aá]s|Debido|Enemigos?|Caos|Ley|Mil|Primer\w*|Capa|Espada|Ojo|Abrir|Soy|Aj['’]?s|Dep[oó]sito|Barrancas?|Villorrio|Arboledas?|Encanto|Valion|Ungoloz|Robleda|Marvalar|Visirt[aá]n|Noveno|Sub-oficial|\w+(?:mente|iendo))$")


def personajes(pars, seccion_de, actores, titulo="", ref=None, juego="aventuras"):
    """PNJ con nombre propio y sin ficha. Hace falta que el texto los trate como personas (un oficio o un parentesco junto al nombre, o que hablen y actúen)."""
    ya = [" ".join(re.findall(r"\w+", norm(a["datos"]["nombre"]))) for a in actores]; menciones, puntos, lugares, prim, ofi, nombrados = collections.Counter(), collections.Counter(), collections.Counter(), {}, {}, set()
    texto = [(i, p) for i, p in enumerate(pars) if p.tipo not in ("titulo", "tabla", "cuadro") and not LEGAL.search(p.texto)]
    for i, p in texto:
        t = p.texto
        for m in re.finditer(NOMBRE, t):
            n = m.group().strip(" -"); ini = m.start()
            while n and NO_NOMBRE.match(n.split()[0]):               # «El Borsin», «Lord Maracan» se quedan sin la palabra corriente
                corte = re.match(r"\S+\s+(?:(?:de la|de|del|al)\s+)?", n)
                if not corte or n.split()[0] in ("Marca", "Aventuras", "Crónicas", "Leyendas", "Gran", "Castillo", "Isla", "Bahía", "Templo", "Torre", "Bosque", "Casa", "Orden", "Círculo", "Imperio", "Reino", "Montañas", "Valle", "Camino", "Paso", "Ojo", "Espada", "Capa", "Bola", "Mil", "Hijos", "Hermanas"):
                    n = ""; break
                n = n[corte.end():]; ini = m.end() - len(n)
            n = re.sub(r"\s+(?:Legal|Neutral|Ca[oó]tic[oa]|[Ii]bn|[Bb]in)$", "", n)      # «Leticia Legal: guerrera…»
            if len(n) < 3 or n.split()[0].lower() in ("de", "del", "al", "el") or re.search(r"(?:íd|ad|id)[oa]s(?:\s|$)", n):
                continue
            antes, tras = t[max(0, ini - 60):ini], t[m.end():m.end() + 60]
            frase = not antes.strip() or re.search(r"[.!?¿¡:«“\"―—…]\s*$", antes) is not None
            if re.search(rf"\b(?:{OFICIO})s?\s+(?:\w+\s+)?(?:de|del)\s+(?:la\s+)?$", antes, re.I) and not re.search(rf"\b(?:{SUYO})\s+de\s+$", antes, re.I):       # «la regente de Visirtán», «los hijos de Niord»
                lugares[n] += 1; continue
            if LUGAR.search(antes) and not re.search(r"\ba\s+$", antes):
                lugares[n] += 1; continue
            if re.match(r"\s*\((?:poblad|ciudad|aldea|fuerte|pueblo|puerto)", tras):      # «Bardugrak (poblado)»
                lugares[n] += 5; continue
            s = 0
            a1 = re.search(rf"\b({OFICIO})\s+(?:(?!de|del|al|a|en|y|o|que|con|por|como|para|contra|sobre|hasta|desde|entre)\w+\s+)?$", antes, re.I); a2 = re.match(rf",\s+(?:(?:un[ao]?|el|la|su|nuestr[oa]|hij[oa]|herman[oa]|espos[oa])\s+(?:de\s+l[oa]s\s+)?(?:[\w]+\s+){{0,2}}?({OFICIO})s?|({OFICIO}))\b", tras, re.I)
            if a1 and not re.search(r"\b(?:en|calle|plaza)\s+\w+\s*$", antes):
                s += 2; ofi.setdefault(n, a1.group(1).lower())
            if a2:
                s += 3; ofi.setdefault(n, (a2.group(1) or a2.group(2)).lower())
            if re.match(rf"\s+(?:se\s+|le\s+|les\s+|no\s+|ya\s+|tambi[eé]n\s+|ha\s+|había\s+)?{VERBO}\b", tras) or re.search(rf"[―—]\s*(?:{VERBO})\s+$", antes):
                s += 1.5
            if re.search(r"\b(?:llamad[oa]|se llama|llamarse|me llamo|nombre es|de nombre|soy|conocid[oa] como|se presenta(?:r[aá])? como)\s+$", antes, re.I) and not re.search(r"\b(?:pobla\w+|aldea|pueblo|ciudad|fuerte|lugar|isla|sala|regi[oó]n|bosque|bast[ií][oó]n)\s+(?:de\s+\w+\s*,?\s+)?(?:\w+\s+)?\w+(?:\s+como)?\s+$", antes, re.I):
                s += 3
                if not re.search(r"(?:llamad|conocid)\S*(?:\s+como)?\s+$", antes, re.I):
                    nombrados.add(n)
            if re.search(rf"\b(?:{TRATO})\w*\s+a\s+$", antes, re.I):       # «localizarán a Ubayd»: la «a» personal solo va con personas
                s += 2
            if re.match(r"\s+y\s+su\s+(?:familia|espos|marid|mujer|hij|herman|padre|madre)|\s+(?:es|era|fue)\s+(?:el|la|su|un[ao]?)\s+(?:\w+\s+)?(?:" + OFICIO + r")\b|\s*\((?!señor)(?:" + OFICIO + r")\b", tras, re.I) or re.search(r"\bfantasma de\s+$", antes) or re.match(r",?\s+(?:pues\s+)?as[ií] se llama", tras):
                s += 3
            if s < 2 and (re.match(r"\s+(?:se\s+|l[eoa]s?\s+|no\s+){0,2}(?!había)\w{2,}(?:ó|aba|ía|[aei]rá)\b", tras) or re.search(rf"\b(?:{SUYO})\s+de\s+$", antes, re.I)):      # «Godrin arrojó…», «el diario de Meirón»
                s += 1
            if frase and s == 0:
                s = -0.2                                               # empieza frase: la mayúscula no dice nada
            menciones[n] += 1; puntos[n] += s
            if n not in prim or s >= 2 and prim[n][1] < 2:
                prim[n] = (i, s)
    for p in pars:                                       # «Aventuras en Osha-Ridh», «Dominio de Rasshashi»
        for n in re.findall(rf"\b(?:en|[Dd]ominio de|[Rr]eino de|[Cc]iudad de) ({MAY})", p.texto) if p.tipo == "titulo" else ():
            lugares[n] += 5
    # el nombre corto se suma al completo («Yassir» y «Yassir ibn Madani»)
    grupos = {}
    for n in sorted(menciones, key=lambda x: (-len(x), x)):
        largo = next((g for g in grupos if n != g and re.search(rf"(?:^|\s){re.escape(n)}(?:\s|$)", g)), None)
        grupos.setdefault(largo or n, []).append(n)
    bes = bestiario(ref or {}, juego); out = []; comunes = _comunes(pars)
    for g, ns in grupos.items():
        if menciones[g] == 1 and len(ns) > 1:              # «Correspondencia de Keroun», «Desposeídos Allí»: manda el nombre que se repite
            otro = max(ns, key=lambda n: (menciones[n], len(n))); g = otro if menciones[otro] > 2 and (g.split()[0].lower() in comunes or " de " in g) else g
        men, pun, lug = (sum(c[n] for n in ns) for c in (menciones, puntos, lugares))
        if pun < 2.7 or pun < 0.12 * men or lug > 0.4 * (men + lug):
            continue
        ws = [w for w in g.split() if w not in ("de", "del", "la", "al", "bin", "ibn", "bent", "von")]; com = [w.lower() in comunes for w in ws]
        cola = re.sub(r"^\S+ (?:de la|de|del) ", "", g)
        if com[0] and cola != g and puntos[cola] >= 2.5 and cola.split()[0].lower() not in comunes:      # «Laberinto de Criseida» y «Criseida»: ella sí
            g = cola; ns = [cola]; ws = cola.split(); com = [False]
        if all(com) and not (len(ws) > 1 and g in nombrados) or com[0] and not all(com) and (re.match(r"\S+ (?:de|del) ", g) or sum(com) * 2 > len(com)):
            continue                                   # «Roca Sagrada», «Laberinto de Criseida»: no son personas
        if com[0] and len(ws) > 1 and (g not in nombrados or "ísim" in g) and (menciones[g] < 2 or menciones[" ".join(ws[1:])]):                # «Amadísima Fátima», «Maestro Renart»
            g = " ".join(ws[1:]); ns = [n for n in ns if n != g] + [g]; menciones[g] += 0
        k = norm(g); primero = k.split()[0]
        if any(primero in y.split() or len(k.split()) > 2 and " ".join(k.split()[-2:]) in y or len(k.split()[-1]) > 5 and k.split()[-1] == y.split()[-1] or k in y or y in k for y in ya if len(y) > 3) or k in bes or primero in bes or k in norm(titulo) and " " not in k or re.search(r"\d", g):
            continue
        if any(primero in norm(o[1]["datos"]["nombre"]).split() for o in out):
            continue
        i = min((prim[n] for n in ns if n in prim), key=lambda x: (-min(x[1], 2), x[0]))[0]; of = next((ofi[n] for n in ns if n in ofi), "")
        out.append((men, _persona(g, of, i, pars, ns, titulo, seccion_de)))
    out.sort(key=lambda x: -x[0])
    return [a for _, a in out[:60]]


def _comunes(pars):
    """Palabras corrientes: las del diccionario y las que la propia aventura escribe con minúscula."""
    import os
    from .sistema import RAIZ
    with open(os.path.join(RAIZ, "data", "palabras.txt"), encoding="utf-8") as f:
        voc = set(f.read().split())
    return voc | {w for p in pars for w in re.findall(r"(?<![\w-])[a-záéíóúñü]{3,}(?![\w-])", p.texto)}


def _persona(nombre, oficio, i, pars, alias, titulo, seccion_de):
    from html import escape
    rx = re.compile(r"\b(?:" + "|".join(re.escape(x) for x in alias) + r")\b"); fr = []
    for p in pars[i:i + 6]:
        for f in re.split(r"(?<=[.!?])\s+", p.texto if p.tipo not in ("titulo", "tabla", "cuadro") else ""):
            if rx.search(f) and f not in fr:
                fr.append(f)
    desc = " ".join(fr[:4])[:900]; pag = pars[i].pag
    d = {"nombre": nombre, "numero": "", "ca": 9, "ca_asc": 10, "dg": 1, "caras": 6, "dg_bonus": 0, "pg": 4, "mov": 9, "mov_texto": "9 m", "ataques": [["Arma improvisada", "1d4", ""]], "ba": 0, "ts_clase": "Guerrero", "ts_nivel": 1, "ts_cat": "F",
         "ts_texto": "G1", "moral": 7, "tesoro": "", "alineamiento": "Neutral", "px": 5, "px_estimado": True, "inteligencia": "", "tamano": "", "conjuros": "", "especial": "", "equipo": "", "caracteristicas": {}, "descripcion": [desc],
         "ficha": "", "pag": pag, "pnj": True}
    return {"incluir": True, "carpeta": "PNJ", "datos": d, "equipo": [], "sin_ficha": True, "frase": desc, "oficio": oficio,
            "notas_html": (f"<p><em>{escape(oficio[:1].upper() + oficio[1:])}</em></p>" if oficio else "") + f"<p>{escape(desc)}</p><p><em>Fuente: {escape(titulo)}, pág. {pag}. El módulo no da su ficha: los valores son los de una persona corriente.</em></p>"}
