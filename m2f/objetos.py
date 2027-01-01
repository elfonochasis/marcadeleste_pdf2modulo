"""Objetos del módulo: armas y armaduras mágicas («espada larga +2», «cota de malla +1»), objetos mágicos del Compendio
(«Bastón de Luz», «anillo de protección +1»), pociones, pergaminos, varitas… y el equipo de los PNJ.
Se enlazan con los objetos del sistema (data/referencia.json) cuando existen; si no, se crean desde el texto."""
import copy, re
from . import efectos
from .fichas import norm, DADO

ARMAS = {"espada": "1d8", "espadon": "1d10", "mandoble": "1d10", "daga": "1d4", "puñal": "1d4", "cuchillo": "1d4", "hacha": "1d6", "lanza": "1d6", "arco": "1d6",
         "ballesta": "1d6", "maza": "1d6", "martillo": "1d6", "mangual": "1d6", "alabarda": "1d10", "cimitarra": "1d8", "baston": "1d6", "honda": "1d4",
         "tridente": "1d6", "jabalina": "1d6", "kukri": "1d4", "estoque": "1d6", "sable": "1d8", "garrote": "1d4", "porra": "1d4", "pica": "1d8", "guja": "1d10",
         "katana": "1d10", "tetsubo": "1d8", "kama": "1d6", "sai": "1d6", "chakram": "1d4", "nunchaku": "1d6", "flecha": "1d6", "virote": "1d4", "dardo": "1d3", "boleadora": "1d4"}
ARMADURAS = {"armadura", "cota", "coraza", "escudo", "cuero", "loriga", "brigantina", "yelmo", "casco", "broquel"}
MAGICOS = r"poci[oó]n(?:es)?|pergaminos?|varitas?|anillos?|amuletos?|talism[aá]n|capas?|botas|yelmos?|cetros?|collar(?:es)?|brazales|guanteletes?|cintur[oó]n|medall[oó]n|bast[oó]n|vara|orbe|figurita|cuerda|anteojos|t[uú]nica|tomo|libro|manual|gema|piedra|broche|diadema|tiara|espejo|cuerno|tambor|flauta|l[aá]mpara|bola de cristal|carcaj|toga|corona|horquilla|estatuilla|abanico"
# cabezas que también son objetos corrientes: solo cuentan con más indicios (cursiva, mayúsculas, contexto mágico)
DEBILES = re.compile(r"^(?:manual|libro|tomo|piedra|cuerda|gema|espejo|cuerno|tambor|flauta|l[aá]mpara|capa|botas|orbe|vara|collar|broche|t[uú]nica|corona|estatuilla|abanico)", re.I)
# fichas del d20 (3.5, 5.ª) en los apéndices: «Cuerpo a cuerpo: gran maza +8 (2D8+6)» es la tirada de ataque, no un arma mágica
D20 = re.compile(r"\bFort\s*[+\-−]\s*\d|Ataque base|desprevenid[oa]\s+\d|Valor de desaf[ií]o|\bCuerpo a cuerpo\s*:\s*\+?\w[^.]{0,60}\+\d+\s*\(\d*[dD]\d|percepci[oó]n pasiva|Ataque (?:con arma )?(?:cuerpo a cuerpo|a distancia)[^.]{0,40}[+]\d+\s*(?:a impactar|\(|,\s*\d*d\d)", re.I)
# «y otra de ralentizar veneno», «y otro de caída de pluma»: se repone la palabra que falta
ELIPSIS = re.compile(r"\b((?:poci[oó]n|pergamino|varita|anillo|capa|amuleto|talism[aá]n)(?:es|s)?)\b([^.;:]{2,70}?\b(?:y|,)\s+)(?:otr[oa]s?|una?|dos)\s+(?=de\s)", re.I)
# dónde acaba el nombre de un objeto: verbos, cifras con unidad, otra cabeza de objeto…
CORTE = re.compile(r"\s+(?:es|son|est[aá]n?|era|fue|que|cuyo|cuya|durante|lanzad[oa]s?|para|hasta|cuando|si|pero|aunque|mientras)\b"
                   r"|\s+\d+(?:[.,]\d+)?\s*(?:kg|g|mo|mp|mc|px|m)\b|\s+\d+\s*$|\s*\(|\s+y\s+(?:una?\s+)?(?=" + MAGICOS + r")"
                   r"|\s+(?=(?:" + MAGICOS + r")\b)|\s+(?:x\s*)?\d*d\d|\s+\w{4,}mente\b", re.I)


def _sing(w):
    w = norm(w)
    for suf, rep in (("ones", "on"), ("ces", "z"), ("les", "l"), ("res", "r"), ("nes", "n"), ("s", "")):
        if w.endswith(suf) and len(w) > 4:
            return w[: -len(suf)] + rep
    return w


def _palabras(t):
    return [_sing(w) for w in re.findall(r"\+\s?\d+|[A-Za-zÁÉÍÓÚáéíóúñÑüÜ]+", t)]


def _norm_igual(t):
    """Como norm() pero conservando la longitud (para usar los índices en el texto original)."""
    import unicodedata
    out = []
    for ch in t:
        b = unicodedata.normalize("NFD", ch)[0]
        out.append(b.lower() if b.isascii() else " ")
    return "".join(out)


def _cap(t):
    t = re.sub(r"\s+", " ", t).strip(" ,.;:")
    return t[:1].upper() + t[1:]


def _frase(texto, a, b):
    ini = max(texto.rfind(". ", 0, a), texto.rfind("; ", 0, a))
    fin = min([x for x in (texto.find(". ", b), texto.find("; ", b)) if x >= 0] or [len(texto)])
    return texto[ini + 1 if ini >= 0 else 0: fin + 1].strip()


class Catalogo:
    def __init__(self, ref, juego):
        self.juego = juego
        objs = [o for o in ref["objetos"] if o["juego"] == juego and o["doc"]["type"] != "spell"]
        self.conjuros = {}
        self.conjuros_base = {}
        for o in ref["objetos"]:
            if o["juego"] == juego and o["doc"]["type"] == "spell":
                self.conjuros.setdefault(norm(o["doc"]["name"]), o)
                # «Detectar Magia (Clérigo)» / «Detectar Magia (Mago, Elfo)»: también por el nombre sin la clase
                base = norm(re.sub(r"\s*\(.*?\)\s*$", "", o["doc"]["name"]))
                self.conjuros_base.setdefault(base, []).append(o)
        self.objs = objs
        self.por_nombre = {}
        for o in objs:
            k = " ".join(_palabras(o["doc"]["name"]))
            self.por_nombre.setdefault(k, o)
        self.base = [o for o in objs if o["doc"]["type"] in ("weapon", "armor") and "objetos-magicos" not in o["pack"] and "+" not in o["doc"]["name"]]
        genericos = re.compile(r"^(arma|armadura|escudo|flecha|proyectil|municion)s?( |$)", re.I)
        self.magicos = sorted([o for o in objs if "objetos-magicos" in o["pack"] and not genericos.match(norm(o["doc"]["name"]))],
                              key=lambda o: -len(o["doc"]["name"]))
        self.patrones = [(o, re.compile(r"\b" + r"\s+".join(re.escape(norm(w))[:-1] + r"\w{0,3}" if len(w) > 3 else re.escape(norm(w)) for w in o["doc"]["name"].split()) + r"(?![\w+])"))
                         for o in self.magicos if len(o["doc"]["name"]) > 6]
        self.hechizos = {norm(e["name"]): e for e in ref["indice"] if e["juego"] == juego and e["type"] == "spell"}

    def base_de(self, ventana):
        """Arma/armadura base cuyas palabras están todas en la ventana (la de nombre más largo)."""
        ws = set(_palabras(ventana))
        mejor = None
        for o in self.base:
            pw = [w for w in _palabras(o["doc"]["name"]) if w not in ("de", "del", "la", "el") and not w.startswith("+")]
            if "mano" in pw and "dos" in ws and "dos" not in pw:
                continue                                   # «hacha a dos manos» no es un hacha de mano
            if pw and set(pw) <= ws and (mejor is None or len(pw) > len(mejor[1]) or len(pw) == len(mejor[1]) and "armadura" in mejor[1] and "armadura" not in pw):
                mejor = (o, pw)
        return mejor[0] if mejor else None

    def exacto(self, nombre):
        return self.por_nombre.get(" ".join(_palabras(nombre)))


def _nuevo(tipo, nombre, juego, desc, extra=None):
    sis = {"ruleset": juego, "description": desc, "quantity": 1, "weight": 0, "ve": 0, "cost": 0}
    if tipo == "weapon":
        sis.update({"damage": "1d6", "bonus": 0, "ranged": False, "thrown": False, "range": "", "equipped": True, "crit": "", "size": "", "damageType": "", "properties": "", "magic": ""})
    elif tipo == "armor":
        sis.update({"acBonus": 1, "maxDex": 99, "checkPenalty": 0, "equipped": False, "onlyFor": "", "forbidden": "", "slot": "body"})
    elif tipo == "consumable":
        sis.update({"formula": "", "heals": False, "spell": "", "charges": {"enabled": False, "value": 0, "max": 0}})
    else:
        tipo = "equipment"
        sis.update({"equipped": False, "acBonus": 0, "saveBonus": 0, "abilityMods": [], "spell": "", "charges": {"enabled": False, "value": 0, "max": 0}})
    sis.update(extra or {})
    if tipo == "weapon" and efectos.de_arma(nombre, desc):
        sis["extras"] = efectos.de_arma(nombre, desc)
    return {"name": nombre, "type": tipo, "system": sis}


def construir(cat, texto_obj, desc, bonus=None, danio=None):
    """Crea el documento de objeto (sin _id) para el texto «espada larga +2», «Bastón de Luz»…"""
    j = cat.juego
    nombre = _cap(texto_obj)
    ref_uuid = None
    # 1) objeto del compendio con el mismo nombre (incluido «Anillo de protección +1»)
    o = cat.exacto(nombre)
    if o:
        doc = copy.deepcopy(o["doc"]); doc.pop("_id", None)
        doc["name"] = o["doc"]["name"]; doc["system"]["description"] = (doc["system"].get("description") or "") + desc
        return doc, o["uuid"]
    # 2) arma o armadura base + bonificador
    if bonus is not None:
        base = cat.base_de(texto_obj)
        if base:
            doc = copy.deepcopy(base["doc"]); doc.pop("_id", None)
            ref_uuid = base["uuid"]
            nb = base["doc"]["name"]
            doc["name"] = f"{nb} +{bonus}"
            extra = re.sub(r"\+\s*\d", "", texto_obj).strip()
            if len(_palabras(extra)) > len(_palabras(nb)) + 1:
                doc["name"] = f"{_cap(extra)} +{bonus}"
            s = doc["system"]
            if doc["type"] == "weapon":
                s["bonus"] = bonus; s["properties"] = ", ".join(x for x in [s.get("properties"), "Mágica"] if x); s["magic"] = f"+{bonus}"
                if danio:
                    s["damage"] = danio
                if efectos.de_arma(doc["name"], desc):
                    s["extras"] = (s.get("extras") or []) + efectos.de_arma(doc["name"], desc)
            else:
                s["acBonus"] = (s.get("acBonus") or 0) + bonus
            s["description"] = desc + (s.get("description") or "")
            s["cost"] = 0
            return doc, ref_uuid
        cabeza = _palabras(texto_obj)[:1]
        if cabeza and cabeza[0] in ARMAS:
            return _nuevo("weapon", f"{nombre}" if "+" in nombre else f"{nombre} +{bonus}", j, desc,
                          {"damage": danio or ARMAS[cabeza[0]], "bonus": bonus, "properties": "Mágica", "magic": f"+{bonus}"}), None
        if cabeza and cabeza[0] in ARMADURAS:
            return _nuevo("armor", nombre if "+" in nombre else f"{nombre} +{bonus}", j, desc, {"acBonus": bonus, "slot": "shield" if cabeza[0] in ("escudo", "broquel") else "body"}), None
    w = _palabras(texto_obj)[:1]
    cab = w[0] if w else ""
    if re.match(r"poci", cab):
        return _nuevo("consumable", nombre, j, desc), None
    if re.match(r"pergamino", cab):
        sp = re.sub(r"^pergaminos?\s+(?:con|de)\s+(?:(?:el|los|un|una)\s+)?(?:hechizos?|conjuros?)?\s*(?:de\s+)?(?:(?:mago|clerigo|druida|elfo|ilusionista|nigromante)\s+(?:de\s+)?)?", "", norm(texto_obj))
        h = cat.hechizos.get(sp)
        if h:
            desc = f"<p>Conjuro: @UUID[{h['uuid']}]{{{h['name']}}}</p>" + desc
        return _nuevo("consumable", nombre, j, desc, {"spell": h["name"] if h else "", "charges": {"enabled": True, "value": 1, "max": 1}}), None
    if cab in ARMAS:
        return _nuevo("weapon", nombre, j, desc, {"damage": danio or ARMAS[cab], "properties": "Mágica" if bonus else ""}), None
    if cab in ARMADURAS:
        return _nuevo("armor", nombre, j, desc, {"slot": "shield" if cab == "escudo" else "body"}), None
    return _nuevo("equipment", nombre, j, desc, {"charges": {"enabled": bool(re.match(r"varita|baston|vara|cetro", cab)), "value": 0, "max": 0}}), None


RE_BONUS = re.compile(r"((?:[A-Za-zÁÉÍÓÚáéíóúñÑ]+\s+){0,4}[A-Za-zÁÉÍÓÚáéíóúñÑ]+)\s*(?:\((\d*d\d+[^)]*)\)\s*)?\+\s?(\d)\b(?!\s*(?:a |al |en |de bonificaci|por |contra |PG|puntos))")
RE_GENERICO = re.compile(rf"\b((?:{MAGICOS})\s+(?:de\s+(?:la\s+|las\s+|los\s+|el\s+)?|del\s+|contra\s+(?:el\s+|la\s+)?)[A-Za-zÁÉÍÓÚáéíóúñÑ][\wÁÉÍÓÚáéíóúñÑ\- ]{{2,45}}?)(?=\s*(?:[,.;:()]|\+|\s+y\s|\s+o\s|\s+que\s|\s+con\s|\s+para\s|\s+en\s|\s+por\s|\s+a\s|\s+sobre\s|\s+cuyo|$))", re.I)
RE_PERGAMINO = re.compile(r"\b(pergaminos?\s+(?:con|de)\s+(?:(?:el|los|un|una)\s+)?(?:hechizos?|conjuros?)\s+[A-ZÁÉÍÓÚ][^,.;(]{2,40})", re.U)


PROPIOS = "|".join(sorted(ARMAS, key=len, reverse=True)) + r"|alfanje|escudo|yelmo|corona|cetro|collar|amuleto|colgante|medall[oó]n|orbe|c[aá]liz|libro|grimorio|tomo|m[aá]scara|ojo|carcaj|toga|capa|cuerno|cristal"
RELIQUIA = re.compile(r"objetos? m[aá]gic|artefacto|reliquia|amuleto|tesoro:|gemas, \d|\bjoyas?, |portador|otorga|encantad|espada m[aá]gica|bonificador", re.I)
RE_PROPIO = re.compile(rf"\b(?P<obj>(?i:{PROPIOS})\s+(?:(?:de|del|de la|de los)\s+[A-ZÁÉÍÓÚÑ][a-záéíóúñü’'ḫ]{{2,}}(?:\s+(?:de\s+|del\s+)?[A-ZÁÉÍÓÚÑ][a-záéíóúñü]{{2,}})?|(?P<poder>(?:que|para)\s+(?:detect\w+|localiz\w+)\s+(?:a\s+)?(?:los\s+)?(?:no\s+)?\w+(?:\s+vivientes)?)))(?![\w“\"])")


def recortar(txt):
    """«Anillo de Almacenar conjuros Bastón de defensa 8 Kg» → «Anillo de Almacenar conjuros»; «poción de curación x3» → (…, 3)."""
    txt = re.sub(r"\s+", " ", txt).strip(" ,.;:")
    cant = 1
    mx = re.search(r"\s*[x×]\s*(\d+)$", txt)
    if mx:
        cant, txt = int(mx.group(1)), txt[:mx.start()]
    # el primer corte después de la cabeza (la primera palabra nunca se corta)
    w0 = re.match(r"\S+\s*", txt)
    resto = txt[w0.end():] if w0 else ""
    mc = CORTE.search(" " + resto)
    if mc:
        txt = (txt[:w0.end()] + (" " + resto)[:mc.start()]).strip()
    # «… mágicos Catalejo»: una palabra en mayúscula tras otra en minúscula (que no sea de/del/la…) empieza otro objeto de una lista
    ws = txt.split()
    for k in range(2, len(ws)):
        if ws[k][:1].isupper() and ws[k - 1][:1].islower() and ws[k - 1].lower() not in ("de", "del", "la", "las", "el", "los", "contra", "y", "a", "hechizo", "conjuro", "hechizos", "conjuros"):
            ws = ws[:k]
            break
    txt = " ".join(ws)
    txt = re.sub(r"\s+(?:de|del|con|y|el|la|los|las|un|una|a|en)$", "", txt, flags=re.I).strip(" ,.;:")
    # plurales: «Pociones de curar heridas» → «Poción de curar heridas»
    txt = re.sub(r"^(?i:pociones)\b", "Poción", txt); txt = re.sub(r"^(?i:pergaminos)\b", "Pergamino", txt)
    txt = re.sub(r"^(?i:varitas)\b", "Varita", txt); txt = re.sub(r"^(?i:anillos)\b", "Anillo", txt)
    return txt, cant


def detectar(parrafos, cat, fuente, excluir=()):
    """Busca objetos en los párrafos. Devuelve [{clave, doc, uuid_ref, pag, frase, puntos}]."""
    encontrados = {}

    def poner(txt, pag, frase, puntos, bonus=None, danio=None):
        txt = re.sub(r"^(?:un|una|unos|unas|el|la|los|las|dos|tres|cuatro|su|sus|otro|otra)\s+", "", txt.strip(), flags=re.I)
        propio = RE_PROPIO.fullmatch(txt)
        txt, cant = (txt, 1) if propio else recortar(txt)
        if len(txt) < 4 or len(txt.split()) > 8:
            return
        ws_ = txt.split()
        if not re.match(r"(?i)pergamin|varita|bast|cetro|anillo|poci", txt) and any(norm(" ".join(ws_[:k])) in cat.hechizos for k in range(2, len(ws_) + 1)):
            return                         # «bola de fuego» (o una lista de conjuros) no es un objeto
        if norm(txt) in ("arma magica", "armadura magica", "objeto magico", "objetos magicos", "pocion", "pergamino", "anillo", "varita", "corona", "bola", "libro de conjuros"):
            return
        desc = f"<p>{frase}</p><p><em>Fuente: {fuente}, pág. {pag}.</em></p>"
        doc, uuid = construir(cat, txt + (f" +{bonus}" if bonus and "+" not in txt else ""), desc, bonus, danio)
        mc = re.search(r"(\d+)\s+cargas", frase)
        if mc and doc["system"].get("charges") is not None and re.match(r"(?i)varita|bast|cetro|vara|anillo", doc["name"]):
            doc["system"]["charges"] = {"enabled": True, "value": int(mc.group(1)), "max": int(mc.group(1))}
        k = norm(doc["name"])
        if k in encontrados:
            encontrados[k]["puntos"] = max(encontrados[k]["puntos"], puntos)
            encontrados[k]["cantidad"] = max(encontrados[k].get("cantidad", 1), cant)
            return
        encontrados[k] = {"clave": k, "doc": doc, "uuid_ref": uuid, "pag": pag, "frase": frase, "puntos": puntos + (2 if uuid else 0), "cantidad": cant}

    for i, p in enumerate(parrafos):
        if p.tipo == "titulo" or i in excluir:
            continue
        t = p.texto; d20 = bool(D20.search(t))
        for _ in range(3):
            t = ELIPSIS.sub(lambda m: f"{m.group(1)}{m.group(2)}{m.group(1)} ", t)
        cursivas = " ".join(x for x, b, it in p.spans if it).lower()
        magia = bool(re.search(r"m[aá]gic|cargas|encantad|conjuro|hechizo", t, re.I))
        # «espada larga +2», «cota de malla +1», «dos escudos +1»
        for m in RE_BONUS.finditer(t):
            ventana, dado, b = m.group(1), m.group(2), int(m.group(3))
            ventana = re.split(r"\b(?:es|son|est[aá]n?|era|parece|resulta)\s+(?:una?\s+)?(?:m[aá]gic[oa]s?|arma|armadura)?\s*$", ventana)[0] or ventana
            ventana = re.sub(r"\s+(?:es|son)\s+m[aá]gic[oa]s?$", "", ventana)
            ventana = re.split(r"\s+[yo]\s+", ventana)[-1]              # «Guanteletes de Fuerza y brazales +4»: el +4 es de los brazales
            if b > 5 or d20 and not (b <= 3 and re.match(rf"\s*\(\d*[dD]\d+\+{b}\b", t[m.end():])):
                continue
            ws = ventana.split()
            elegido = None
            for k in range(len(ws), 0, -1):
                cand = " ".join(ws[-k:])
                cab = _sing(ws[-k])
                if cat.exacto(f"{cand} +{b}") or cab in ARMAS or cab in ARMADURAS or re.match(MAGICOS, cab):
                    elegido = cand
                    break
            if not elegido or norm(elegido) in ("arma", "armas", "armadura", "armaduras"):
                continue
            danio = None
            if dado:
                dm = DADO.search(dado)
                if dm:
                    danio = f"{dm.group(1) or 1}d{dm.group(2)}"
            if cat.exacto(f"{elegido} +{b}"):
                poner(f"{elegido} +{b}", p.pag, _frase(t, m.start(), m.end()), 3)
            else:
                poner(elegido, p.pag, _frase(t, m.start(), m.end()), 3, b, danio)
        tn = _norm_igual(t); vistos = []
        # objetos mágicos del Compendio por su nombre
        for o, rx in cat.patrones:
            for m in rx.finditer(tn):
                if re.match(r"\s*\+\s?\d", tn[m.end():m.end() + 3]) or re.search(r"[A-Z]{1,3}\d+\s*\W\s*$", t[max(0, m.start() - 9):m.start()]):
                    continue
                vistos.append(m.span()); poner(t[m.start():m.end()], p.pag, _frase(t, m.start(), m.end()), 3)
        # pergaminos con un conjuro concreto
        for m in RE_PERGAMINO.finditer(t):
            poner(m.group(1), p.pag, _frase(t, m.start(), m.end()), 3)
        # pociones, varitas, anillos… (más fiable si van en cursiva o con contexto mágico)
        for m in RE_GENERICO.finditer(t):
            txt = m.group(1)
            if re.search(r"[A-Z]{1,3}\d+\s*\W\s*$", t[max(0, m.start() - 9):m.start()]):
                continue   # título de un suplemento: «SP1 - Tomo de Magia»
            if any(a <= m.start() < b for a, b in vistos) or re.match(r"\s*\+\s?\d|,\s*p(?:[aá]g)?\.", t[m.end():m.end() + 7]) or re.search(r"\bcontra\s+" + re.escape(txt.split()[0]), txt, re.I):
                continue   # ya está («anillo de resistencia» de «… a los elementos»), lleva +N, es una cita («Tomo de Magia, p. 5») o «piedra contra piedra»
            if re.match(r"(?i)pergamino", txt) and RE_PERGAMINO.search(t[m.start():m.end() + 40]):
                continue
            puntos = -1 if DEBILES.match(txt) else 0
            if txt.lower()[:12] in cursivas:
                puntos += 2
            if re.match(r"(?i)poci|pergamino|varita|figurita", txt):
                puntos += 2
            if magia:
                puntos += 1
            if re.search(r"\b[A-ZÁÉÍÓÚ]", txt[1:]):
                puntos += 1
            if re.search(r"(?i)\bde (?:color|madera|cuero|piel|tela|lana|seda|oro|plata|hierro|bronce|piedra|hueso|metal|cobre|cristal|vidrio|papel)\b", txt):
                puntos -= 2
            if puntos >= 2:
                poner(txt, p.pag, _frase(t, m.start(), m.end()), puntos)
        # «la Espada de Khaboras», «una daga que detecta los muertos vivientes»: armas y reliquias con nombre o poder propio
        for m in RE_PROPIO.finditer(t):
            fr = _frase(t, m.start(), m.end())
            if not d20 and not any(a <= m.start() < b for a, b in vistos) and not re.match(r"\s*\+\s?\d", t[m.end():]) and (m.group("poder") or RELIQUIA.search(fr)):
                poner(m.group("obj"), p.pag, fr, 3)
    # «El Ojo de Sanna»: un título con nombre de objeto y, debajo, qué hace
    for p, q in zip(parrafos, parrafos[1:]):
        m = re.fullmatch(rf"(?:\d+[.)]\s*)?(?i:el\s+|la\s+|los\s+|las\s+)?((?i:{PROPIOS})\s+(?i:de|del|de la)\s+[A-ZÁÉÍÓÚÑ].{{2,30}})", p.texto.strip()) if p.tipo == "titulo" else None
        if m and q.tipo != "titulo" and RELIQUIA.search(q.texto):
            n = m.group(1); poner(" ".join(w.lower() if w.lower() in ("de", "del", "la") else w.capitalize() for w in n.split()), p.pag, q.texto[:400], 3)
    return [e for e in encontrados.values() if e["puntos"] >= 2]


def equipo_pnj(texto, cat, fuente, pag):
    """«Armadura de escamas +2, anillo de protección +2, espada dao +4 (…), poción de curación» → documentos de objeto."""
    partes, nivel, cur = [], 0, ""
    for ch in texto:
        if ch == "(":
            nivel += 1
        elif ch == ")":
            nivel = max(0, nivel - 1)
        if ch == "," and nivel == 0:
            partes.append(cur); cur = ""
        else:
            cur += ch
    partes.append(cur)
    # «poción de quitar el miedo y poción de curación» → dos objetos
    partes = [y for x in partes for y in re.split(r"\s+y\s+(?=(?:una?\s+)?(?:" + MAGICOS + r"|\d+\s))", x, flags=re.I)]
    out = []
    for parte in partes:
        parte = parte.strip(" .;")
        if not parte or len(parte) > 300 or re.fullmatch(r"(?i)(?:pociones|objetos|armas|pergaminos)\s+(?:adicionales|varias|diversas|m[aá]gic[oa]s)", parte):
            continue
        mp = re.match(r"(?i)(?:\d+\s+|varios\s+)?pergaminos?\s*\(([^)]+)\)$", parte)          # «3 Pergaminos (Dormir, Volar, Bola de Fuego)»
        if mp and not re.search(r"\d", mp.group(1)):
            for x in re.split(r"\s*,\s*|\s+y\s+", mp.group(1)):
                doc, uuid = construir(cat, f"Pergamino de {x.strip()}", f"<p><em>Fuente: {fuente}, pág. {pag}.</em></p>"); out.append((doc, uuid, True))
            continue
        cuerpo = re.sub(r"\s*\(.*\)\s*", " ", parte).strip()
        nota = re.search(r"\((.*)\)", parte)
        cant = 1
        mc = re.match(r"^(\d+)\s+(.*)$", cuerpo)
        if mc:
            cant, cuerpo = int(mc.group(1)), mc.group(2)
        cuerpo = re.sub(r"^(?:un|una|unos|unas)\s+", "", cuerpo, flags=re.I)
        mb = re.search(r"\+\s?(\d)", cuerpo)
        b = int(mb.group(1)) if mb else None
        nombre = re.sub(r"\s*\+\s?\d", "", cuerpo).strip() if b else cuerpo
        nombre, cant2 = recortar(nombre)
        cant = max(cant, cant2)
        if len(nombre) < 3 or re.fullmatch(r"(?i)(?:poci[oó]n|pociones|objetos?|armas?|pergaminos?)\s+(?:adicionales|varias|diversas|m[aá]gic[oa]s)", nombre):
            continue
        desc = (f"<p>{nota.group(1)}</p>" if nota else "") + f"<p><em>Fuente: {fuente}, pág. {pag}.</em></p>"
        doc, uuid = construir(cat, nombre + (f" +{b}" if b else ""), desc, b)
        if doc["type"] in ("weapon", "armor", "equipment"):
            doc["system"]["equipped"] = True
        doc["system"]["quantity"] = cant
        out.append((doc, uuid, bool(b or nota or uuid)))
    return out
