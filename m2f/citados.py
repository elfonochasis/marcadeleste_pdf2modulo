"""Quién sale en la aventura sin ficha propia: criaturas del bestiario que el texto cita con su número («1d4 gólems de piedra») y personajes con
nombre propio de los que el módulo no da valores."""
import collections, re

from .fichas import norm

NUM = {"dos": "2", "tres": "3", "cuatro": "4", "cinco": "5", "seis": "6", "siete": "7", "ocho": "8", "nueve": "9", "diez": "10", "doce": "12", "quince": "15", "veinte": "20"}
RE_NUM = re.compile(r"\b(\d{1,2}|\d*d\d+(?:\s?\+\s?\d+)?|" + "|".join(NUM) + r"|un par de|varios|un|una)\s+((?:[a-záéíóúñü]+\s?){1,3})", re.I)
# «una sombra de lo que fue», «parece una pesadilla»: palabras corrientes que también son criaturas
CORRIENTES = {"sombra", "pesadilla", "noble", "comerciante", "aguila", "espectro", "medusa", "tigre", "serpiente", "cuervo", "caballo", "humano", "elfo", "enano", "plebeyo", "guardia", "soldado", "mula", "perro",
              "gato", "ladron", "asesino", "sacerdote", "marinero", "dragon", "mercader", "aldeano", "explorador", "mago", "guerrero", "mediano", "tormenta", "aparicion", "aranas", "momia"}
NEGADO = re.compile(r"\b(?:estatuas?|cuadros?|tapi[cz]\w*|grabados?|dibujos?|disecad\w+|figuras?|estatuillas?|forma de|como|parec\w+|imagen|cr[aá]neos?|piel|huesos?|cad[aá]ver\w*|restos|silueta|ha[bn]?[íi]?an? sido|bordad\w+)\b", re.I)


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
        for v in {n, " ".join(pl), " ".join(pl[:i] + ws[i:]), " ".join(ps[:i] + ws[i:])}:
            out.setdefault(v, e)
    return out


def criaturas(pars, actores, ref, juego, excluir=()):
    """Criaturas del bestiario citadas con número y que no tienen ficha en la aventura. → [actor]"""
    bes = bestiario(ref, juego); hay = {norm(re.sub(r"\s*\(.*?\)", "", a["datos"]["nombre"])) for a in actores}
    raices = {re.sub(r"(?:es|s)$", "", w) for h in hay for w in [h, h.split(" ")[0]] if len(w) > 3}
    vistas = collections.OrderedDict()
    for i, p in enumerate(pars):
        if p.tipo == "titulo" or i in excluir:
            continue
        t = p.texto
        for m in RE_NUM.finditer(t):
            ws = norm(m.group(2)).split()
            for k in (3, 2, 1):
                x = " ".join(ws[:k]); e = bes.get(x) if len(ws) >= k else None
                if not e:
                    continue
                uno = m.group(1).lower() in ("un", "una", "1"); base = norm(e["doc"]["name"])
                if re.sub(r"(?:es|s)$", "", x) in raices or re.sub(r"(?:es|s)$", "", x.split()[0]) in raices or NEGADO.search(t[max(0, m.start() - 45):m.start()]) or NEGADO.search(t[m.end():m.end() + 14]):
                    break
                if uno and (k == 1 or base.split()[0] in CORRIENTES) or x in CORRIENTES and not re.search(r"\d", m.group(1)):
                    break
                v = vistas.setdefault(e["uuid"], {"e": e, "pag": p.pag, "numero": NUM.get(m.group(1).lower(), re.sub(r"\s", "", m.group(1)) if re.match(r"\d", m.group(1)) else ""), "frase": t[max(0, m.start() - 90):m.end() + 110].strip()})
                v["n"] = v.get("n", 0) + 1
                break
    return [_del_bestiario(v) for v in vistas.values()]


def _del_bestiario(v):
    doc = v["e"]["doc"]; s = doc["system"]; hd = s.get("hd") or {}; ac = s.get("ac") or {}
    mv = re.match(r"([A-Za-zÁÉÍÓÚáéíóú]+)\s*(\d+)", str(s.get("saveText") or "")); ca = ac.get("value") if isinstance(ac.get("value"), int) else 9
    at = [[i["name"], (i["system"].get("damage") or "1d6"), ""] for i in doc.get("items") or [] if i.get("type") in ("weapon", "attack", "npcAttack") and isinstance(i.get("system"), dict)]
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
          "bisabuel[oa]|amig[oa]|criad[oa]|mayordomo|monje|abad|abadesa|obispo|general|comandante|teniente|juglar|adivin[oa]|or[aá]culo")
PART = r"(?:\s+(?:de la|de|del|al|bin|ibn|bent|von|el|la|al-)\s+|\s+)"
MAY = r"[A-ZÁÉÍÓÚÑ][a-záéíóúñüâêîôûůà'’-]+(?:-[A-Za-záéíóúñ]+)?"
NOMBRE = rf"{MAY}(?:(?:\s+(?:de la|de|del|bin|ibn|bent|von)\s+|\s+(?:al-)?|\s+al-?){MAY}){{0,3}}"
VERBO = (r"(?:dice|dir[aá]|explica\w*|cuenta|contar[aá]|responde\w*|pide|pedir[aá]|quiere|sabe|teme|vive|viv[ií]a|muri[oó]|agradece\w*|ofrece\w*|desea|cree|odia|ama|trabaja|sonr[ií]e|mira|habla\w*|susurra|grita|"
         r"ataca\w*|lucha\w*|intenta\w*|huy\w+|escap\w+|decid\w+|confes\w+|afirma|asegura|observa|espera\w*|acompañ\w+|contrat\w+|conoc\w+|recuerda|llor\w+|es un[ao]?|era un[ao]?|est[aá] (?:sentad|enfad|muert|heri|dispuest|encerrad)\w+)")
LUGAR = re.compile(r"\b(?:en|a|hacia|desde|hasta|por|cerca de|ciudad de|villa de|pueblo de|reino de|imperio|valle de|isla|montes?|montañas?|bosque|r[ií]o|mar|califato de|capital|castillo de|torre de|tierras? de|región de|calle|plaza|posada|taberna|templo de|"
                   r"dios|diosa|deidad|culto (?:de|a)|sacerdot\w+ de|orden de|calendario|mes de|gremio|casa de)\s+(?:el\s+|la\s+|los\s+|las\s+)?$", re.I)
NO_NOMBRE = re.compile(r"^(?:Marca|Aventuras?|Cr[oó]nicas|Leyendas|Narrador|Director|Manual|Reglamento|Destreza|Fuerza|Constituci[oó]n|Inteligencia|Sabidur[ií]a|Carisma|Nota|Tabla|M[oó]dulo|Gran|Sala|Hombres?|Mujer|Conjuros?|Nivel|Ataques?|Daño|Moral|Tesoro|"
                       r"Movimiento|Alineamiento|Salvaci[oó]n|Clase|Dados|Puntos|Ajs?|Pjs?|Pnjs?|Los|Las|El|La|Un|Una|Si|No|En|Al|Por|Con|Para|Cuando|Como|Pero|Tras|Este|Esta|Estos|Estas|Aqu[ií]|Todo|Todos|Cada|Dos|Tres|Su|Sus|Se|Es|Que|Qu[eé]|Imperio|Reino|"
                       r"Casa|Castillo|Isla|Bah[ií]a|Templo|Torre|Bosque|Montañas?|Valle|Camino|Paso|Picos?|Ciudad|Puerto|Posada|Taberna|Campamento|Orden|C[ií]rculo|Consejo|Compañ[ií]a|Sol|Luna|Norte|Sur|Este|Oeste|Dios(?:es)?|Bola|Curar|Detectar|Fulgor|Tras|"
                       r"Hermanas?|Hijos?|Señor(?:es)?|Edici[oó]n|Autor|Ilustraci\w+|Cartograf\w+|Maquetaci\w+|Permite|Alcance|Duraci[oó]n|Velocidad|Sentidos|Habilidad\w*|Lenguajes?|Dotes|Adem[aá]s|Debido|Enemigos?|Caos|Ley|Mil|Primer\w*|Capa|Espada|Ojo|Abrir)$")


def personajes(pars, seccion_de, actores, titulo="", ref=None, juego="aventuras"):
    """PNJ con nombre propio y sin ficha. Hace falta que el texto los trate como personas (un oficio o un parentesco junto al nombre, o que hablen y actúen)."""
    ya = [norm(a["datos"]["nombre"]) for a in actores]; menciones, puntos, lugares, prim, ofi = collections.Counter(), collections.Counter(), collections.Counter(), {}, {}
    texto = [(i, p) for i, p in enumerate(pars) if p.tipo not in ("titulo", "tabla", "cuadro")]
    for i, p in texto:
        t = p.texto
        for m in re.finditer(NOMBRE, t):
            n = m.group().strip(" -"); ini = m.start()
            while n and NO_NOMBRE.match(n.split()[0]):               # «El Borsin», «Lord Maracan» se quedan sin la palabra corriente
                corte = re.match(r"\S+\s+(?:(?:de la|de|del|al)\s+)?", n)
                if not corte or n.split()[0] in ("Marca", "Aventuras", "Crónicas", "Leyendas", "Gran", "Castillo", "Isla", "Bahía", "Templo", "Torre", "Bosque", "Casa", "Orden", "Círculo", "Imperio", "Reino", "Montañas", "Valle", "Camino", "Paso", "Ojo", "Espada", "Capa", "Bola", "Mil", "Hijos", "Hermanas"):
                    n = ""; break
                n = n[corte.end():]; ini = m.end() - len(n)
            if len(n) < 3 or n.split()[0].lower() in ("de", "del", "al"):
                continue
            antes, tras = t[max(0, ini - 60):ini], t[m.end():m.end() + 60]
            frase = not antes.strip() or re.search(r"[.!?¿¡:«“\"―—…]\s*$", antes) is not None
            if re.search(rf"\b(?:{OFICIO})s?\s+(?:\w+\s+)?(?:de|del)\s+(?:la\s+)?$", antes, re.I):       # «la regente de Visirtán», «los hijos de Niord»
                lugares[n] += 1; continue
            if LUGAR.search(antes) and not re.search(r"\ba\s+$", antes):
                lugares[n] += 1; continue
            s = 0
            a1 = re.search(rf"\b({OFICIO})\s+(?:(?!de|del|al|a|en|y|o|que|con|por)\w+\s+)?$", antes, re.I); a2 = re.match(rf",\s+(?:un[ao]?|el|la|su|nuestr[oa]|hij[oa]|herman[oa]|espos[oa])\s*(?:[\w]+\s+){{0,2}}?({OFICIO})\b", tras, re.I)
            if a1 and not re.search(r"\b(?:en|calle|plaza)\s+\w+\s*$", antes):
                s += 2; ofi.setdefault(n, a1.group(1).lower())
            if a2:
                s += 3; ofi.setdefault(n, a2.group(1).lower())
            if re.match(rf"\s+(?:se\s+|le\s+|les\s+|no\s+|ya\s+|tambi[eé]n\s+|ha\s+|había\s+)?{VERBO}\b", tras) or re.search(rf"[―—]\s*(?:{VERBO})\s+$", antes):
                s += 1.5
            if re.search(r"\b(?:llamad[oa]|se llama|me llamo|nombre es|soy|conocid[oa] como)\s+$", antes, re.I):
                s += 3
            if frase and s == 0:
                s = -0.2                                               # empieza frase: la mayúscula no dice nada
            menciones[n] += 1; puntos[n] += s
            if n not in prim or s >= 2 and prim[n][1] < 2:
                prim[n] = (i, s)
    # el nombre corto se suma al completo («Yassir» y «Yassir ibn Madani»)
    grupos = {}
    for n in sorted(menciones, key=lambda x: (-len(x), x)):
        largo = next((g for g in grupos if n != g and re.search(rf"(?:^|\s){re.escape(n)}(?:\s|$)", g)), None)
        grupos.setdefault(largo or n, []).append(n)
    bes = bestiario(ref or {}, juego); out = []; comunes = _comunes(pars)
    for g, ns in grupos.items():
        men, pun, lug = (sum(c[n] for n in ns) for c in (menciones, puntos, lugares))
        if men < 2 and pun < 3 or pun < 3 or pun < 0.12 * men or lug > 0.4 * (men + lug):
            continue
        ws = [w for w in g.split() if w not in ("de", "del", "la", "al", "bin", "ibn", "bent", "von")]; com = [w.lower() in comunes for w in ws]
        if all(com) or com[0] and (re.match(r"\S+ (?:de|del) ", g) or sum(com) * 2 > len(com)):
            continue                                   # «Roca Sagrada», «Laberinto de Criseida»: no son personas
        if com[0] and len(ws) > 1 and (menciones[g] < 2 or menciones[" ".join(ws[1:])]):                # «Amadísima Fátima», «Maestro Renart»
            g = " ".join(ws[1:]); ns = [n for n in ns if n != g] + [g]; menciones[g] += 0
        k = norm(g); primero = k.split()[0]
        if any(primero in y.split() or len(k.split()) > 1 and k.split()[-1] in y.split() or k in y or y in k for y in ya if len(y) > 3) or k in bes or primero in bes or k in norm(titulo) and " " not in k or re.search(r"\d", g):
            continue
        if any(primero in norm(o[1]["datos"]["nombre"]).split() for o in out):
            continue
        i = min((prim[n] for n in ns if n in prim), key=lambda x: (-min(x[1], 2), x[0]))[0]; of = next((ofi[n] for n in ns if n in ofi), "")
        out.append((men, _persona(g, of, i, pars, ns, titulo, seccion_de)))
    out.sort(key=lambda x: -x[0])
    return [a for _, a in out[:30]]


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
    return {"incluir": True, "carpeta": "PNJ", "datos": d, "equipo": [], "sin_ficha": True, "oficio": oficio,
            "notas_html": (f"<p><em>{escape(oficio[:1].upper() + oficio[1:])}</em></p>" if oficio else "") + f"<p>{escape(desc)}</p><p><em>Fuente: {escape(titulo)}, pág. {pag}. El módulo no da su ficha: los valores son los de una persona corriente.</em></p>"}
