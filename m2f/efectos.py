"""Efectos añadidos de un ataque o un arma: «mordisco (1d6 + veneno)», «garras 1d4 y parálisis», «espada +1, 1d6 de fuego»…

El sistema (0.15.175 o posterior) los guarda en `system.extras` del arma: nombre, daño extra, tipo, salvación, qué pasa al superarla y texto.
Aquí se leen del texto del módulo, sin suponer nada que no diga: la salvación es la que toca a ese efecto en el reglamento (veneno, parálisis)
o la que nombre el texto; el daño extra, solo si viene pegado al efecto; y el texto, las frases de la ficha que lo explican.
En el proyecto cada ataque es [nombre, daño, texto] y, si tiene efectos, un cuarto elemento con la lista."""
import re

CAMPOS = ("label", "damage", "type", "save", "onSave", "effect")
SALVACIONES = ("veneno", "varitas", "paralisis", "aliento", "conjuros")      # las de Aventuras; en Crónicas se salva con una característica
CARACTERISTICAS = ("fue", "des", "con", "int", "sab", "car")
_DADO = r"\d*\s*[dD]\s*\d+(?:\s*[+\-−]\s*\d+)?"
# (patrón, nombre, tipo de daño, salvación en Aventuras, ¿vale sin daño extra?)
EFECTOS = [
    (r"venen", "Veneno", "Veneno", "veneno", True),
    (r"par[aá]lisis|paraliz", "Parálisis", "", "paralisis", True),
    (r"petrific", "Petrificación", "", "paralisis", True),
    (r"enferm", "Enfermedad", "", "", True),
    (r"dren(?:a|aje de)\s+(?:\w+\s+)?(?:nivel|energ[ií]a)|absor(?:be|ci[oó]n de)\s+(?:\w+\s+)?(?:nivel|energ[ií]a)|p[eé]rdida de (?:\w+\s+)?nivel", "Drenaje de energía", "", "", True),
    (r"fuego|llamas|flam[ií]ger|ígne", "Fuego", "Fuego", "", False),
    (r"[aá]cido", "Ácido", "Ácido", "", False),
    (r"\bfr[ií]o\b|hielo|g[eé]lid", "Frío", "Frío", "", False),
    (r"electricidad|el[eé]ctric", "Electricidad", "Electricidad", "", False),
]
_TS = [(r"venen|muerte", "veneno"), (r"par[aá]lisis|petrific", "paralisis"), (r"conjuros?|sortilegios?|hechizos?|varas", "conjuros"), (r"varitas?", "varitas"), (r"aliento|soplo", "aliento"),
       (r"fue(?:rza)?\b", "fue"), (r"des(?:treza)?\b", "des"), (r"con(?:stituci[oó]n)?\b", "con"), (r"int(?:eligencia)?\b", "int"), (r"sab(?:idur[ií]a)?\b", "sab"), (r"car(?:isma)?\b", "car")]
_RE_TS = re.compile(r"(?i)\b(?:TS|salvaci[oó]n|tirada de salvaci[oó]n|salvar)\s+(?:de\s+|contra\s+|vs\.?\s+|frente a\s+|con\s+)(?:el\s+|la\s+|los\s+|las\s+)?(\w+)")


_ES_LINEA = re.compile(r"\b(?:CA|DG|PG|GAC0|Da[ñn]o|Ataques?|Salvaci[oó]n|Moral|Movimiento|Clase de armadura|Dados de golpe)\s*:?\s*[\d\[(]|\b(?:Da[ñn]o|Ataques?)\s*:")      # la línea de valores de la ficha no explica nada


_MECANICA = re.compile(r"(?i)\bTS\b|salvaci|\basaltos?\b|\bturnos?\b|\bhoras?\b|\bd[ií]as?\b|\bmuer|\bmorir|\d")      # una frase que explica el efecto dice cómo se salva, cuánto dura o qué quita


def _frases(texto):
    return [f.strip() for f in re.split(r"(?<=[.!?])\s+(?=[A-ZÁÉÍÓÚÑ¡¿(])", texto or "") if f.strip()]


def _salvacion(texto, defecto):
    m = _RE_TS.search(texto or "")
    if m:
        for pat, clave in _TS:
            if re.match(pat, m.group(1), re.I):
                return clave
    return defecto


def _explicacion(pat, base, textos):
    """Las frases de la ficha que cuentan el efecto: la primera que lo nombra (mejor si nombra también el ataque) y la siguiente si la completa."""
    for exigir in (True, False):
        for t in textos:
            fr = _frases(t)
            for i, f in enumerate(fr):
                if re.search(pat, f, re.I) and not _ES_LINEA.search(f) and (base and re.search(re.escape(base), f, re.I) if exigir else _MECANICA.search(f)):
                    sig = fr[i + 1] if i + 1 < len(fr) and len(f) < 140 and not _ES_LINEA.search(fr[i + 1]) else ""
                    return re.sub(r"^(?:Especial|Habilidades? especial(?:es)?|Notas?)\s*:\s*", "", re.sub(r"\s+", " ", f"{f} {sig}").strip())[:300]
    return ""


def _trozos(nombre, i, n, atq, dano):
    """El texto que habla de este ataque: desde su nombre hasta la coma siguiente (fuera de paréntesis), y su parte del «Daño:» si van en el mismo orden."""
    base = re.sub(r"\s+\d+$", "", nombre).strip(); out = []
    if n == 1:
        return base, f"{atq} ; {dano}"
    for fuente in (atq, dano):
        for m in re.finditer(re.escape(base), fuente or "", re.I):
            fin, hondo = len(fuente), 0
            for k in range(m.end(), len(fuente)):
                c = fuente[k]
                hondo += c == "("; hondo -= c == ")"
                if hondo <= 0 and (c in ",;/" or re.match(r"\s+[oy]\s+\d", fuente[k:])):
                    fin = k; break
            out.append(fuente[m.start():min(fin, m.start() + 110)])
    partes = [x for x in re.split(r"\s*[/,;]\s*", re.sub(r"\([^)]*\)", lambda m: m.group(0).replace("/", "|").replace(",", "|"), dano or "")) if x.strip()]
    if len(partes) == n:
        out.append(partes[i])
    return base, " ; ".join(out)


def _efecto(etiqueta, tipo, salva, pat, dado, trozo, explica):
    salva = _salvacion(" ".join(f for f in _frases(f"{trozo}. {explica}") if re.search(pat, f, re.I)) or explica, salva)
    return {"label": etiqueta, "damage": dado, "type": tipo if dado else "", "save": salva, "onSave": ("half" if dado and re.search(r"mitad", explica, re.I) else "negates") if salva else "", "effect": explica}


def de_ataques(ataques, atq="", dano="", especial="", ficha=""):
    """Añade a cada ataque los efectos que nombra su línea de ataque o de daño. → lista de listas [nombre, daño, texto(, efectos)]."""
    atq, dano = atq or "", dano or ""; out = []; sitio = {}
    for i, a in enumerate(ataques):
        nombre, principal, desc = a[0], a[1], a[2] if len(a) > 2 else ""
        base, trozo = _trozos(nombre, i, len(ataques), atq, dano)
        if len(ataques) > 1 and desc and len(desc) < 110:
            trozo = f"{desc} ; {trozo}"
        efectos = []
        for pat, etiqueta, tipo, salva, sin_dano in EFECTOS:
            if not re.search(pat, trozo, re.I):
                continue
            extra = re.search(rf"({_DADO})\s*(?:puntos?\s+)?(?:de\s+)?(?:da[ñn]o\s+)?(?:adicional(?:es)?\s+|extra\s+)?(?:de\s+|por\s+)?(?:{pat})", trozo, re.I) or re.search(rf"(?:{pat})\w*\s*[(:]?\s*({_DADO})", trozo, re.I)
            dado = re.sub(r"\s+", "", extra.group(1)).replace("−", "-").lower() if extra else ""
            if dado == principal and len(re.findall(_DADO, trozo)) < 2:
                dado = ""                                   # «mordisco 1d6 de veneno»: es el daño del ataque, no uno añadido
            if not dado and not sin_dano or etiqueta == "Veneno" and re.search(r"veneno\s+paraliz", trozo, re.I):      # el veneno paralizante lo recoge «Parálisis», como en el sistema
                continue
            if re.search(rf"(?:aliento|soplo|bola|rayo|cono|nube|conjuro|hechizo)s?\s+(?:de\s+)?(?:{pat})", trozo, re.I):
                continue                                    # «aliento de fuego 8d6» es otro ataque, no algo que se sume a este
            efectos.append(_efecto(etiqueta, tipo, salva, pat, dado, trozo, ""))
            m = re.search(pat, trozo, re.I); sitio[(i, etiqueta)] = re.sub(r"\s+", " ", trozo[max(0, m.start() - 70):m.end() + 90]).strip(" ;,")
        nombre = re.sub(r"(?i)\s+(?:\+|y|con|m[aá]s)\s+(?:un\s+)?(?:veneno|par[aá]lisis|enfermedad)\b.*$|\s*\b(?:veneno(?:so|sa)?|par[aá]lisis|paralizante)\s*$", "", nombre).strip(" ,.+") or nombre if efectos else nombre
        out.append([nombre, principal, desc] + ([efectos] if efectos else []))
    out = completar(out, [ficha, especial])      # la ficha entera primero: «Especial» a veces llega cortado
    for (i, etiqueta), donde in sitio.items():      # el sistema no enseña un efecto que solo tiene nombre: que diga al menos lo que pone la ficha
        for e in out[i][3] if len(out[i]) > 3 else []:
            if e["label"] == etiqueta and not (e["damage"] or e["save"] or e["effect"]):
                e["effect"] = donde; e["provisional"] = True      # hasta que un párrafo de al lado lo explique (completar)
    return out


def completar(ataques, textos):
    """Con lo que la ficha cuenta aparte («Especial», los párrafos de al lado): explica los efectos ya vistos y añade los que solo salen ahí, si la
    frase nombra el ataque («su mordisco paraliza…») o si no hay más que un ataque y pide una salvación."""
    out = []
    for a in ataques:
        base = re.sub(r"\s+\d+$", "", a[0]).strip(); efectos = [dict(e) for e in (a[3] if len(a) > 3 else [])]
        for pat, etiqueta, tipo, salva, sin_dano in EFECTOS:
            e = next((e for e in efectos if e["label"] == etiqueta), None)
            if e and (not e["effect"] or e.get("provisional")):
                explica = _explicacion(pat, base, textos)
                if explica:
                    e["effect"] = explica; e.pop("provisional", None)
                if e["effect"] and e["save"] == salva:
                    e["save"] = _salvacion(e["effect"], salva); e["onSave"] = (e["onSave"] or "negates") if e["save"] else ""
            elif not e and sin_dano and not (etiqueta in ("Veneno", "Parálisis") and any(x["label"] in ("Veneno", "Parálisis", "Enfermedad") for x in efectos)):      # la enfermedad ya se salva «contra veneno»
                raiz = base[:-1] if len(base) > 4 else base
                frase = next((f for t in textos for f in _frases(t) if re.search(pat, f, re.I) and not _ES_LINEA.search(f) and not re.search(r"(?i)\binmun|\bresist", f)
                              and (len(raiz) > 3 and re.search(r"\b" + re.escape(raiz), f, re.I) or len(ataques) == 1 and _RE_TS.search(f))), "")
                if frase:
                    efectos.append(_efecto(etiqueta, tipo, salva, pat, "", "", _explicacion(pat, base, textos) or frase[:300]))
        out.append(list(a[:3]) + ([efectos] if efectos else []))
    return out


def de_arma(nombre, texto):
    """Efectos de un arma del tesoro: el daño extra que su texto dé justo tras nombrarla («espada +1 flamígera: 1d6 adicional de fuego») o el
    veneno de un arma que se llame envenenada."""
    texto = re.sub(r"<[^>]+>", " ", texto or ""); out = []
    m0 = re.search(re.escape(re.sub(r"\s*\+\s*\d+", "", nombre).strip().split(" ")[0]), texto, re.I) if nombre.strip() else None
    cerca = texto[m0.start():m0.start() + 160] if m0 else ""
    for pat, etiqueta, tipo, salva, _ in EFECTOS:
        m = re.search(rf"({_DADO})\s*(?:puntos?\s+)?(?:de\s+)?(?:da[ñn]o\s+)?(?:adicional(?:es)?\s+|extra\s+)?(?:de\s+|por\s+)(?:da[ñn]o\s+(?:de\s+|por\s+)?)?(?:{pat})", cerca, re.I)
        if m:
            out.append({"label": etiqueta, "damage": re.sub(r"\s+", "", m.group(1)).replace("−", "-").lower(), "type": tipo, "save": "", "onSave": "", "effect": ""})
        elif etiqueta == "Veneno" and re.search(r"envenenad", nombre, re.I):
            explica = _explicacion(pat, "", [texto])
            out.append({"label": "Veneno", "damage": "", "type": "", "save": _salvacion(explica, "veneno"), "onSave": "negates", "effect": explica})
    return out


def limpios(efectos):
    """Los efectos tal como se guardan: solo sus campos, como texto, con claves de salvación válidas y sin los vacíos."""
    out = []
    for e in efectos if isinstance(efectos, list) else []:
        if not isinstance(e, dict):
            continue
        x = {k: str(e.get(k) or "").strip()[:400 if k == "effect" else 60] for k in CAMPOS}
        x["save"] = x["save"] if x["save"] in SALVACIONES + CARACTERISTICAS else ""
        x["onSave"] = (x["onSave"] if x["onSave"] in ("negates", "half") else "negates") if x["save"] else ""
        x["damage"] = x["damage"] if re.fullmatch(_DADO.replace(r"\s*", "") + r"|\d+", x["damage"]) else ""
        if x["label"] or x["damage"] or x["effect"] or x["save"]:
            out.append(x)
    return out[:6]


def para_sistema(efectos, juego):
    """`system.extras` para el reglamento del módulo: Aventuras salva por categoría; Crónicas, con una característica (veneno y parálisis, con CON)."""
    out = []
    for e in limpios(efectos):
        s = e["save"]
        if juego == "cronicas":
            s = s if s in CARACTERISTICAS else "con" if s in ("veneno", "paralisis") else ""
        else:
            s = s if s in SALVACIONES else ""
        out.append({**e, "save": s, "onSave": e["onSave"] if s else ""})
    return out


def texto(efectos):
    """«veneno, parálisis»: para decirlo junto al ataque."""
    return ", ".join((e.get("damage") + " " if e.get("damage") else "") + (e.get("label") or e.get("type") or "efecto").lower() for e in efectos or [])
