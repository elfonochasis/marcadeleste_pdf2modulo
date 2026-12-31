"""Enriquecimiento del proyecto tras la extracción:
- comparación con los compendios del sistema (qué existe ya y qué es nuevo),
- conjuros de los PNJ como objetos,
- retratos de los PNJ y criaturas (imagen de ficha y token),
- tesoros (monedas, gemas y joyas)."""
from collections import Counter
import os, re
from PIL import Image
from .fichas import norm

# ---------------------------------------------------------------- sistema
def _variantes(n):
    n = norm(re.sub(r"\s*\(.*?\)", "", n)).split(",")[0].strip()
    vs = {n}
    if n.endswith("es") and len(n) > 5:
        vs |= {n[:-2], n[:-1]}
    elif n.endswith("s") and len(n) > 4:
        vs.add(n[:-1])
    palabras = n.split()
    if 1 < len(palabras) <= 3:          # «ratas gigantes» → «rata gigante»
        import itertools
        opciones = [[w] + ([w[:-1]] if w.endswith("s") and len(w) > 3 else []) + ([w[:-2]] if w.endswith("es") and len(w) > 5 else [])
                    for w in palabras]
        vs |= {" ".join(c) for c in itertools.product(*opciones)}
    return vs


def comparar_con_sistema(actores, objetos_, ref, juego):
    """Marca cada actor/objeto con lo que ya existe en los compendios del sistema."""
    idx = {}
    for e in ref.get("indice", []):
        if e["juego"] == juego:
            for v in _variantes(e["name"]):
                idx.setdefault((e["doc_type"], v), []).append(e)

    def buscar(tipo, nombre):
        # determinista: antes los compendios básicos que los suplementos, luego el nombre tal cual y las variantes más largas
        exacto = norm(re.sub(r"\s*\(.*?\)", "", nombre))
        cands = [(("suplemento" in e["pack"]), v != exacto, -len(v), e["name"], e["uuid"], e) for v in _variantes(nombre) for e in idx.get((tipo, v), [])]
        return min(cands, key=lambda c: c[:5])[5] if cands else None
    for a in actores:
        d = a["datos"]
        e = buscar("Actor", d["nombre"])
        a["en_sistema"] = {"uuid": e["uuid"], "name": e["name"], "pack": e["pack"]} if e else None
        a.setdefault("usar_sistema", False)
    for o in objetos_:
        e = buscar("Item", o["doc"]["name"])
        o["en_sistema"] = bool(e) or bool(o.get("uuid_ref") and "+" not in o["doc"]["name"])
        if e and not o.get("uuid_ref"):
            o["uuid_ref"] = e["uuid"]


# ---------------------------------------------------------------- conjuros
def conjuros_de(texto, catalogo, clase=None):
    """«nivel 1: dormir, proyectil mágico; nivel 2: invisibilidad (x2)» → [{nombre, nivel, uuid_ref}]."""
    import difflib
    if not texto:
        return []
    out, nivel = [], None
    conocidos = getattr(catalogo, "conjuros", {}) if catalogo else {}
    for trozo in re.split(r"[;,\n]|\s+[yo]\s+", texto):
        t = trozo.strip(" .:;-–")
        m = re.match(r"^(?:nivel|niv\.?|n)\s*(\d)\s*(?:º|°|\.)?\s*[:\-–]?\s*(.*)$", t, re.I) or re.match(r"^(\d)(?:º|°|er|o)?\s*(?:nivel)?\s*[:\-–]\s*(.*)$", t, re.I)
        if m:
            nivel = int(m.group(1)); t = m.group(2).strip(" .:;-–")
        t = re.sub(r"\s*\((?:x?\s*\d+|×\s*\d+|\d+\s*veces?)\)|\s*[x×]\s*\d+$", "", t, flags=re.I).strip(" .:")
        t = re.sub(r"^\(?\d+(?:/\d+)*\)?\s*:?\s*", "", t)
        if not t or len(t) < 3 or len(t) > 50 or re.search(r"\d+\s*/\s*\d+", t):
            continue
        k = norm(t)
        e = conocidos.get(k)
        if not e:
            varios = getattr(catalogo, "conjuros_base", {}).get(k) or []
            if varios:   # el de la clase del lanzador si hay varios («Detectar Magia (Clérigo)»)
                cl = norm(clase or "")
                e = next((o for o in varios if cl and cl in norm(o["doc"]["name"])), None) or \
                    (next((o for o in varios if nivel and o["doc"]["system"].get("level") == nivel), None)) or varios[0]
        if not e and conocidos:
            cerca = difflib.get_close_matches(k, list(conocidos), n=1, cutoff=0.86)
            e = conocidos[cerca[0]] if cerca else None
        if not e:
            # «proyectil mágico verdoso», «protección contra el bien»: el conjuro cuyo nombre empieza igual (el más largo)
            base = getattr(catalogo, "conjuros_base", {}) if catalogo else {}
            pal = k.split()
            cl = norm(clase or "")
            elegir = lambda lista: next((o for o in lista if cl and cl in norm(o["doc"]["name"])), None) or lista[0]
            for n in range(len(pal) - 1, 0, -1):
                pre = " ".join(pal[:n])
                if n == 1 and len(pre) < 6:
                    break
                if pre in conocidos or pre in base:
                    e = conocidos.get(pre) or elegir(base[pre])
                    break
            if not e and re.match(r"proteccion contra el bien", k) and "proteccion contra el mal" in base:
                e = elegir(base["proteccion contra el mal"])      # el mismo conjuro invertido
        out.append({"nombre": e["doc"]["name"] if e else t[:1].upper() + t[1:], "nivel": (e["doc"]["system"].get("level") if e else nivel) or nivel or 1,
                    "uuid_ref": e["uuid"] if e else None})
    vistos, res = set(), []
    for c in out:
        if norm(c["nombre"]) not in vistos:
            vistos.add(norm(c["nombre"])); res.append(c)
    return res


# ---------------------------------------------------------------- retratos
def retratos(actores, imgs, assets, progreso=lambda *a, **k: None):
    """Asigna a cada actor la ilustración de su página (o la que lo nombra) y recorta un token cuadrado."""
    usadas = set(); raices = lambda t: {re.sub(r"(?<=\w{3})e?s$", "", w) for w in re.findall(r"\w+", norm(t))}      # palabras enteras: «rata» no está en «tratase»  # noqa: E731
    largas = lambda t: raices(" ".join(re.findall(r"[^\W\d]{4,}", t)))  # noqa: E731
    texto = [(largas(im.get("nombre", "")), raices(im.get("texto_cerca", ""))) for im in imgs]
    cands = [k for k, im in enumerate(imgs) if im["tipo"] != "mapa" and not im.get("pagina_completa") and 0.02 <= im.get("cobertura", 1) <= (1 if (im.get("figura") or 0) > 0.2 else 0.55)]
    por_pag = {}
    for a in actores:
        por_pag.setdefault(a["datos"].get("pag"), []).append(a)
    primeras = lambda a: frozenset(raices(" ".join(re.findall(r"[^\W\d]{4,}", a["datos"]["nombre"].split(",")[0])[:2])))  # noqa: E731
    veces = Counter(map(primeras, actores)); pares = []
    for n, a in enumerate(sorted(actores, key=lambda a: a["carpeta"] != "PNJ")):
        d = a["datos"]
        nombre, palabras = largas(d["nombre"]), primeras(a)
        for k in cands:
            im = imgs[k]; lejos = abs(im["pag"] - (d.get("pag") or 0))
            p = 0
            if palabras and palabras <= texto[k][0] <= nombre:        # el pie de la lámina es su nombre («Guarida de Muertenegra» no es Muertenegra)
                p += 3
            elif palabras and palabras <= texto[k][1] and lejos <= 1:          # sale en el texto de al lado
                p += 1.5 if veces[palabras] == 1 else 0.9          # los «goblins» de cinco salas dicen menos que un nombre único
            fig = im.get("figura")
            if fig is not None:                    # la red ve una figura, o un paisaje, un objeto, una escena…: sin figura, nada
                p += 0.5 if fig > 0.2 else -1 if fig > -0.3 else -9
            elif im.get("ancho", 0) > 1.2 * im.get("alto", 1):          # apaisada: suele ser una escena, no un retrato
                p -= 1.5
            if not lejos:
                p += 2 if len(por_pag.get(d.get("pag"), [])) == 1 else 1
            elif lejos == 1:
                p += 0.5
            if p >= 2:
                pares.append((-p, n, k, a))
    for _, _, k, a in sorted(pares, key=lambda x: x[:3]):      # primero, las parejas más claras de todo el libro
        if k not in usadas and not a.get("retrato"):
            d = a["datos"]
            usadas.add(k)
            im = imgs[k]
            a["retrato"] = im["archivo"]
            try:
                a["token"] = recortar_token(os.path.join(assets, im["archivo"]), assets, d["nombre"])
            except Exception as e:  # noqa: BLE001
                progreso(f"  (no se ha podido recortar el token de {d['nombre']}: {e})")
            im["retrato_de"] = d["nombre"]


def recortar_token(ruta, assets, nombre, recorte=None):
    """Token cuadrado de 400 px. `recorte` = {x, y, lado} en px de la imagen (elegido en el editor); sin él, recorte automático."""
    from .foundry import slug
    with Image.open(ruta) as im:
        im = im.convert("RGBA")
        if recorte and recorte.get("lado"):
            x, y, l = (int(round(recorte.get(k) or 0)) for k in ("x", "y", "lado"))
            t = im.crop((x, y, x + l, y + l)).resize((400, 400), Image.LANCZOS)   # fuera de la imagen queda transparente
            os.makedirs(os.path.join(assets, "tokens"), exist_ok=True)
            archivo = f"tokens/{slug(nombre, 40)}.webp"
            t.save(os.path.join(assets, archivo), "WEBP", quality=88)
            return archivo
        bb = im.getchannel("A").getbbox()
        if bb:
            im = im.crop(bb)
        w, h = im.size
        lado = min(w, h)
        if h > w * 1.15:                   # retrato vertical: la cabeza suele estar arriba
            y0 = int(min(h - lado, h * 0.04)); caja = (0, y0, lado, y0 + lado)
        else:
            x0 = (w - lado) // 2; caja = (x0, 0, x0 + lado, lado)
        t = im.crop(caja).resize((400, 400), Image.LANCZOS)
        os.makedirs(os.path.join(assets, "tokens"), exist_ok=True)
        archivo = f"tokens/{slug(nombre, 40)}.webp"
        t.save(os.path.join(assets, archivo), "WEBP", quality=88)
    return archivo


# ---------------------------------------------------------------- tesoros
NUM = {"un": 1, "una": 1, "dos": 2, "tres": 3, "cuatro": 4, "cinco": 5, "seis": 6, "siete": 7, "ocho": 8, "nueve": 9, "diez": 10, "doce": 12, "veinte": 20, "veinticuatro": 24, "cien": 100}
MONEDA = {"mo": ("oro", 1), "po": ("oro", 1), "oro": ("oro", 1), "mp": ("plata", 0.1), "pp": ("plata", 0.1), "plata": ("plata", 0.1),
          "mc": ("cobre", 0.01), "pc": ("cobre", 0.01), "cobre": ("cobre", 0.01), "me": ("electro", 0.5), "pe": ("electro", 0.5), "electro": ("electro", 0.5),
          "mpt": ("platino", 5), "ppt": ("platino", 5), "platino": ("platino", 5)}
RE_MON = re.compile(r"(?<![\w.])(\d{1,3}(?:\.\d{3})+|\d+)\s*(?:(mpt|ppt|mo|mp|mc|me|po|pp|pc|pe)\b|(?:monedas?|piezas?)\s+de\s+(oro|plata|cobre|electro|platino)|(dinares?|d[ií]rhams?|coronas?|ducados?|florines?|reales?))", re.I)
OTRAS_MONEDAS = {"dinar": 1, "corona": 1, "ducado": 1, "florin": 1, "florín": 1, "dirham": 0.1, "dírham": 0.1, "real": 0.1}     # las de oro valen 1 mo
PRECIO = re.compile(r"\b(precios?\b|cuesta|cuestan|coste|cobra[rn]?|pag(?:a|ar|an|ará)|permiso|vende[rn]?|compra[rn]?|alquil|tarifa|por noche|(?:mo|mp|mc|dinares|monedas? de \w+) al d[ií]a|diari[oa]s?|salario|sueldo|soborn|impuesto|peaje|apuesta|multa|valor de mercado|si se vende|\d+\s*mo o (?:menos|inferior))", re.I)


def _n(t):
    t = t.lower().replace(".", "")
    return int(t) if t.isdigit() else _UNID.get(t, 1)


GEMAS = r"gemas?|piedras?\s+preciosas?|perlas?|rub[ií](?:es)?|esmeraldas?|zafiros?|diamantes?|amatistas?|[oó]palos?|topacios?|granates?|jades?|[aá]mbar(?:es)?|turquesas?|aguamarinas?|onix|[oó]nices"
JOYAS = r"joyas?|collar(?:es)?|brazaletes?|pulseras?|anillos?\s+de\s+(?:oro|plata|platino)|broches?|pendientes?|ajorcas?|gargantillas?|coronas?|tiaras?|diademas?|camafeos?"
ARTE = r"c[aá]lices?|copas?|candelabros?|estatuillas?|estatuas?|tapices?|cuadros?|pinturas?|jarrones?|[aá]nforas?|bandejas?|cofrecillos?|relicarios?|lingotes?|barras?|vajillas?|figuras?|m[aá]scaras?|iconos?|incensarios?|cuernos?\s+de\s+\w+"
CONTEXTO_TESORO = re.compile(r"tesoro|reliquia|objetos de valor|siguientes? objetos?|lo siguiente|cofre|arc[oó]n|bols[ai]|bolsillo|saco|bot[ií]n|guarida|escondid|ocult|orfebre|metales preciosos|obsidiana|mithral|encontra|hall|\bhay\b|contien|guarda|lleva[n]?\b|posee|recompensa|otorgar[aá]|ofrec|entreg|escond|dep[oó]sito|caja fuerte|alhajero|joyero|cadáver|cuerpo", re.I)
LISTA_PRECIOS = re.compile(r"comerci|reacci[oó]n|men[uú]|bebida|comidas?\b|precios?\b|coste|tienda|mercado|equipo|tarifa|presupuesto|gastos?", re.I)
NO_TESORO = re.compile(r"financ|contrat|presupuesto|gast[aoe]|salario|sueldo|jornal|honorario|alquiler|mantenimiento|^\W*total\b|^\W*[•▪·-]?\s*[^:]{1,60}:\s*[\d.]+\s*(?:mo|mp|mc)\.?$", re.I)
RE_MON_DADOS = re.compile(r"(?<![\w.])(\d+d\d+(?:\s*[x×]\s*\d+)?)\s*(?:(mpt|ppt|mo|mp|mc|me|po|pp|pc|pe)\b|(?:monedas?|piezas?)\s+de\s+(oro|plata|cobre|electro|platino))", re.I)
RE_MON_DADOS2 = re.compile(r"monedas?\s+de\s+(oro|plata|cobre|electro|platino)\s*\((\d+d\d+(?:\s*[x×]\s*\d+)?)\)", re.I)
RE_VALOR = re.compile(r"(?<![\w])(?:(\d+|un|una|dos|tres|cuatro|cinco|seis|siete|ocho|nueve|diez|doce|veinte|cien)\s+)?"
                      r"((?:[a-záéíóúñü]+\s+){0,5}?[a-záéíóúñü]+)\s*,?\s*(?:\(\s*|(?:con\s+(?:un\s+)?valor|valorad[oa]s?|tasad[oa]s?|por\s+(?:un\s+)?valor(?:\s+total)?|que\s+valen?|de\s+un\s+valor|tienen?\s+un\s+valor)\s+(?:de\s+|en\s+)?(?:unas?\s+)?)"
                      r"(\d{1,3}(?:\.\d{3})+|\d+)\s*(mo|po|dinares|monedas\s+de\s+oro)\b(?:\s+de\s+valor)?\s*\)?\s*(cada\s+un[oa]|c/u|por\s+pieza|cada\s+una?|en\s+total)?", re.I)
RE_CANT = re.compile(rf"(?<![\w])(\d+|un|una|dos|tres|cuatro|cinco|seis|siete|ocho|nueve|diez|doce|veinte|cien)\s+((?:peque[ñn]as?\s+|grandes?\s+|valiosas?\s+)?(?:{GEMAS}|{JOYAS})(?:\s+de\s+(?!\d)[a-záéíóúñ]+)?)\b(?:\s+de\s+(\d{{1,3}}(?:\.\d{{3}})+|\d+)\s*(?:mo|po|monedas\s+de\s+oro)\b(\s+cada\s+un[oa])?)?", re.I)
RE_PROB = re.compile(r"(\d{1,3})\s*%\s*(?:de\s+)?(?:posibilidad(?:es)?|probabilidad(?:es)?)\s+de\s+([^,.;]{3,80})", re.I)


def _tipo_valioso(que):
    if re.search(rf"\b(?:{JOYAS})\b", que, re.I):
        return "joya"
    if re.search(rf"\b(?:{GEMAS})\b", que, re.I):
        return "gema"
    if re.search(r"poci|pergamin|varita|anillo de |\+\d|m[aá]gic", que, re.I):
        return "magico"
    if re.search(rf"\b(?:{ARTE})\b", que, re.I):
        return "arte"
    return "objeto"


def _media_dados(t):
    m = re.match(r"(\d+)d(\d+)(?:\s*[x×]\s*(\d+))?", t.replace(" ", ""))
    if not m:
        return 0
    return int(m.group(1)) * (int(m.group(2)) + 1) / 2 * int(m.group(3) or 1)


_UNID = {**NUM, "once": 11, "trece": 13, "catorce": 14, "quince": 15, "dieciséis": 16, "dieciseis": 16, "diecisiete": 17, "dieciocho": 18, "diecinueve": 19,
         "veinticinco": 25, "treinta": 30, "cuarenta": 40, "cincuenta": 50, "sesenta": 60, "setenta": 70, "ochenta": 80, "noventa": 90, "ciento": 100,
         "doscientas": 200, "trescientas": 300, "cuatrocientas": 400, "quinientas": 500, "seiscientas": 600, "setecientas": 700, "ochocientas": 800, "novecientas": 900}
_LETRA = "|".join(sorted([*_UNID, "mil"], key=len, reverse=True))
RE_LETRAS = re.compile(rf"\b((?:{_LETRA})(?:\s+(?:y\s+)?(?:{_LETRA}))*)(?=\s+(?:mo|mp|mc|monedas?|piezas?)\b)", re.I)


def _cifra(m):
    """«tres mil quinientas» → «3500»."""
    total = parte = 0
    for p in m.group(1).lower().split():
        if p == "mil":
            total += max(parte, 1) * 1000; parte = 0
        elif p != "y":
            parte += _UNID[p]
    return str(total + parte)


# lo que abre el objeto en su frase: «hay dos trompetas de…», «y un hermoso incensario de…»; no «el interior de una crátera»
RE_ABRE = re.compile(rf"(?<!\bde )(?<!\ben )(?<!\bcon (?=un))(?<!\ba )(?<!\bsobre )\b(\d+|{'|'.join(_UNID)})\s+(?!d[ea]\b)([^\W\d]\w+(?:\s+\w+)*)", re.I)
RE_CADA = re.compile(r"cada un[oa] de est[oa]s (\w+)[^.]*?(\d+)\s*mo\b[^.;)]*?\btotal de (\w+)[^.;)]*", re.I)


def _precios_claros(t):
    """Otras maneras de escribir lo mismo: «150 m.o.», «5x10 mo», «una varita (50 cargas, valor 4500 mo) [valor total 4.600 mo]», «otras 3600 monedas»."""
    t = re.sub(r"(?i)\b(\d+)\s*m\.\s?([opc])\.?(?=\W|$)", r"\1 m\2", t)
    t = re.sub(r"\b(\d{1,3})\s*x\s*(\d+)\s*mo\b", r"\1 gemas de \2 mo cada una", t)
    t = re.sub(r"\[(?:valor )?total[^\]]*\]", "", t)
    t = re.sub(r"\((?!cada)[^()\d]*[^()]*?[,;]\s*(?:con (?:un )?)?valor(?:ad[oa]s? en)?\s*(?:de\s+)?((?:\d{1,3}(?:\.\d{3})+|\d+)\s*mo)\)", r"(\1)", t)
    return re.sub(r"\b(?:otr[oa]s|unos|unas)\s+(?=\d)", "", t)


def tesoro_de_frase(frase):
    """Monedas (también en dados: «2d20 mp»), objetos de valor con su precio («2 ópalos, con valor 1.000 mo cada uno»),
    gemas y joyas sin precio («5 gemas, 1 joya») y probabilidades («30% de posibilidades de 5 objetos mágicos»)."""
    mon, objs, usado, notas = {}, [], [], []; frase = re.sub(r"(\d)\.\s(\d{3})\b", r"\1.\2", RE_LETRAS.sub(_cifra, frase))      # «1. 500 mo»
    frase = re.sub(r"\((?:cada un[oa] )?(?:con (?:un )?valor de|valorad[oa]s? en|por (?:un )?valor de)\s+(?:unas\s+)?(?=\d)", "(", re.sub(r"\((?:en\s+|un\s+)?total[^)]*\)", "", frase))      # «18 gemas de 500 mo cada una (total 9.000 mo)» no son 18.000
    m = RE_CADA.search(frase)                        # «cada uno de estos albarelos… costando 50 mo, para un total de veinticuatro»
    if m and (m.group(3).isdigit() or m.group(3).lower() in _UNID):
        cant, vu = _UNID.get(m.group(3).lower()) or int(m.group(3)), int(m.group(2))
        objs.append({"cantidad": cant, "que": m.group(1).lower(), "valor_unidad": vu, "valor": vu * cant, "unidad": "mo", "tipo": _tipo_valioso(m.group(1))})
        usado.append(m.span())
    for m in RE_VALOR.finditer(frase):
        if any(a <= m.start(3) < b for a, b in usado):
            continue
        que = m.group(2).strip()
        cant0 = m.group(1)
        if not cant0 and "(" in m.group(0):            # el nombre es más largo que lo que cabe en la expresión: se busca dónde empieza
            abre = list(RE_ABRE.finditer(re.split(r"[.;:()]", frase[:m.end(2)])[-1]))
            if abre:
                cant0, que = abre[-1].group(1), " ".join(re.split(r"\s+(?:sobre|que|depositad[oa]s?|colgad[oa]s?|ancl\w+)\b", abre[-1].group(2))[0].split()[:8])
        # «en uno de ellos hay un anillo de oro (50 mo)»: el objeto empieza después del verbo
        trozos = re.split(r"\b(?:hay|tiene[n]?|lleva[n]?|encuentra[n]?|guarda[n]?|contiene[n]?|esconde[n]?|es|son|est[aá]n?)\s+", que, flags=re.I)
        if len(trozos) > 1:
            que, cant0 = trozos[-1], None
            mq = re.match(r"(un|una|dos|tres|cuatro|cinco|\d+)\s+(.*)", que)
            if mq:
                cant0, que = mq.group(1), mq.group(2)
        partes = re.split(r"\s+(?:y|e|o|mo|mp|mc|po|pp)\s+", que)
        if cant0 and len(partes) > 1 and not re.match(r"(?:mo|mp|mc|po|pp|mpt|un|una|dos|tres|cuatro|cinco|\d+)\b", que + " ", re.I) and not re.match(r"(?:un|una|dos|tres|cuatro|cinco|\d+)\s", partes[-1], re.I):
            partes = [que]                  # «ocho anillos de oro y plata (300 mo)»: la «y» es del mismo objeto
        if len(partes) > 1:                 # «10 mp y un collar de perlas (500 mo)»: solo lo último es el objeto
            que, cant0 = partes[-1], None
            mq = re.match(r"(un|una|dos|tres|cuatro|cinco|\d+)\s+(.*)", que)
            if mq:
                cant0, que = mq.group(1), mq.group(2)
        mq = re.match(r"(?:y|e|o)\s+(dos|tres|cuatro|cinco|\d+)\s+(.*)", que)
        if mq:                              # «70 mp, y dos zafiros (3000 mo cada uno)»
            cant0, que = mq.group(1), mq.group(2)
        ini = m.start(2) + m.group(2).rfind(partes[-1]) if len(partes) > 1 else m.start()      # lo de delante («70 mp y…») se cuenta aparte
        while True:
            q2 = re.sub(r"^(?:y|e|o|de|del|con|un|una|unos|unas|el|la|los|las)\s+", "", que, flags=re.I)
            if q2 == que:
                break
            que = q2
        if cant0 and re.match(r"parejas? de ", que, re.I) and m.group(5):      # «dos parejas de cálices (75 mo cada uno)»
            cant0, que = str(_n(cant0) * 2), que.split(" de ", 1)[1]
        que = re.sub(r"(?i)^\w+(?:mos|[aeiá]n|[aei]r)\s+(?:un|una|el|la|los|las)\s+", "", que)      # «si exceptuamos la máscara», «encontrar un símbolo»
        if re.match(r"(?:mo|mp|mc|po|pp|m[aá]s|menos|otr[oa]s?|d[ií]as?|horas?|turnos?|asaltos?|semanas?|a[ñn]os?|metros?)\b", que, re.I):   # «125 mo más (625 mo en total)»: ni es un objeto ni se suma otra vez
            if re.match(r"en\s+total", m.group(5) or "", re.I):
                usado.append((m.start(3), m.end()))
            continue
        if not que or re.fullmatch(r"(?:monedas?|piezas?|oro|plata|cobre|valor|un|una|total|precio)", que, re.I):
            continue
        if re.match(r"tod[oa]s?(?: ello)?$|que\s|(?:ser|est|tendr)[íi]an?$", que, re.I):
            que = "objetos de valor (el conjunto)"
        cant = _n(cant0) if cant0 else 1
        valor = _n(m.group(3))
        cada = bool(m.group(5) and not re.match(r"en\s+total", m.group(5), re.I)) or cant == 1
        objs.append({"cantidad": cant, "que": que.lower(), "valor_unidad": valor if cada else round(valor / max(cant, 1), 2),
                     "valor": valor * cant if cada else valor, "unidad": "mo", "tipo": _tipo_valioso(que)})
        usado.append((ini, m.end()))
    for m in RE_CANT.finditer(frase):
        if any(a <= m.start() < b for a, b in usado):
            continue
        que = m.group(2).lower(); cant = _n(m.group(1))
        vu = _n(m.group(3)) if m.group(3) else None
        objs.append({"cantidad": cant, "que": que, "valor_unidad": vu, "valor": (vu or 0) * cant, "unidad": "mo", "tipo": _tipo_valioso(que)})
        usado.append(m.span())
    for rx, g_cant, g_tipo in ((RE_MON_DADOS, 1, None), (RE_MON_DADOS2, 2, 1)):
        for m in rx.finditer(frase):
            if any(a <= m.start() < b for a, b in usado):
                continue
            if g_tipo:
                tipo = m.group(1).lower()
            else:
                tipo = MONEDA[(m.group(2) or m.group(3)).lower()][0]
            mon[tipo] = f"{mon[tipo]} + {m.group(g_cant)}" if isinstance(mon.get(tipo), str) else m.group(g_cant).replace(" ", "")
            usado.append(m.span())
    for m in RE_MON.finditer(frase):
        if any(a <= m.start() < b for a, b in usado):
            continue
        cant = _n(m.group(1))
        if m.group(4):
            clave = re.sub(r"(es|s)$", "", m.group(4).lower())
        else:
            clave = MONEDA[(m.group(2) or m.group(3)).lower()][0]
        if isinstance(mon.get(clave), str):
            mon[clave] += f" + {cant}"
        else:
            mon[clave] = mon.get(clave, 0) + cant
    for m in RE_PROB.finditer(frase):
        notas.append(f"{m.group(1)}% de posibilidades de {m.group(2).strip()}")
    return mon, objs, notas


def valor_tesoro(mon, objs):
    tasa = {**{v[0]: v[1] for v in MONEDA.values()}, **OTRAS_MONEDAS}
    v = sum(o["valor"] for o in objs if o.get("unidad") == "mo" and o.get("valor"))
    for t, c in mon.items():
        v += (c if isinstance(c, (int, float)) else _media_dados(str(c).split("+")[0])) * tasa.get(t, 0)
    return round(v, 2)


def tesoros(pars, seccion_de, actores, excluir=(), fuente=""):
    """Tesoros citados en el texto (y en el campo Tesoro de las fichas).
    Devuelve [{seccion, pag, frase, monedas, objetos, notas, valor_mo, origen}]."""
    import copy
    pars = list(pars)
    for i, p in enumerate(pars):
        if (t := _precios_claros(p.texto)) != p.texto:
            pars[i] = copy.copy(p); pars[i].texto = t
    out = []; intro, abierta = None, None                 # la frase que abre una lista con viñetas y el tesoro que va sumando esa lista
    def sumar(t, mon, objs, notas, frase):
        for c, v in mon.items():
            x = t["monedas"].get(c)
            t["monedas"][c] = v if x is None else x + v if isinstance(x, (int, float)) and isinstance(v, (int, float)) else f"{x} + {v}"
        t["objetos"] += objs; t["notas"] += notas; t["frase"] = (t["frase"] + " " + frase)[:1500]; t["valor_mo"] = valor_tesoro(t["monedas"], t["objetos"])
    for i, p in enumerate(pars):
        if p.tipo == "titulo" or i in excluir:
            intro = abierta = None; continue
        sec = seccion_de[i] if i < len(seccion_de) else ""; vineta = p.tipo == "lista" or bool(re.match(r"\s*[•▪■·*»+–-]\s*\S", p.texto))
        if not vineta:
            intro, abierta = p.texto if p.texto.rstrip().endswith(":") else None, None
        # «• 14000 mc. • 1500 mp.» y «1 lingote (300 mo). Ropas (50 mo)»: la lista entera es un tesoro si lo dice su principio o su sección
        en_lista = vineta and bool(intro and CONTEXTO_TESORO.search(intro[-200:]) or CONTEXTO_TESORO.search(sec)) and not LISTA_PRECIOS.search((intro or "")[-120:])
        lista = en_lista or bool(CONTEXTO_TESORO.search(sec) or CONTEXTO_TESORO.search(p.texto[:160]) or (i and CONTEXTO_TESORO.search(pars[i - 1].texto[-160:]) and pars[i - 1].texto.rstrip().endswith(":"))) \
            and len(RE_MON.findall(p.texto)) >= 2 and not re.search(r"\d+d\d+", p.texto)
        juntos, anterior, seguida = abierta if en_lista else None, "", False
        for trozo in re.split(r"(?<=[.!?])\s+(?:[•▪■·-]\s*)?|\s+[•▪■]\s*|(?<=;)\s+", re.sub(r"(\d)\.\s(\d{3})\b", r"\1.\2", p.texto)):
            frase = trozo; sigue, seguida = seguida, trozo.rstrip().endswith(";")
            previa, anterior = anterior, trozo
            if re.search(r"\ba cambio de(?:l)? (?:un )?\d+\s*%", frase) or re.search(r"valor total del tesoro\b", frase, re.I) and any(t["seccion"] == sec and t["valor_mo"] for t in out):
                continue                                # un trato, o la suma de lo que ya se ha contado
            if PRECIO.search(frase) and not re.search(r"recompensa", frase, re.I):
                continue
            # listas de precios («Sai 8 mo 1d6 Espada mariposa 10 mo…»)
            n_mon = len(RE_MON.findall(frase))
            if (n_mon >= 3 and len(re.findall(r"\d+d\d+", frase)) >= 2) or (n_mon and LISTA_PRECIOS.search(sec)) or NO_TESORO.search(frase.strip()) and not (en_lista and n_mon):
                continue
            mv = re.match(r"\s*(?:Su valor|Tiene un valor|El valor)\b[^\d.]{0,30}(\d{1,3}(?:\.\d{3})+|\d+)\s*(?:mo|dinares|monedas de oro)\b", frase)
            mq = re.search(r"\b(?:[Ll]as?|[Ll]os|[Ee]l|[Uu]n[ao]?)\s+([a-záéíóúñ]+(?:\s+(?:de|del|la|con|en)?\s*[\wáéíóúñ]+){0,4})", re.split(r"[,(]", (previa if len(previa) > 12 and not vineta else "") or p.texto)[0]) if mv else None
            if mq:                                      # «La corona de Naen, fabricada en oro… Su valor es de 5000 mo.»
                v = _n(mv.group(1)); mon, notas = {}, []; objs = [{"cantidad": 1, "que": mq.group(1).lower(), "valor_unidad": v, "valor": v, "unidad": "mo", "tipo": _tipo_valioso(mq.group(1))}]; frase = p.texto if len(p.texto) < 300 else f"{previa} {frase}"
            else:
                mon, objs, notas = tesoro_de_frase(frase)
                if vineta and len(objs) == 1 and not mon and "(" in frase and not RE_CANT.search(frase):      # «• El martillo de Keroun, no mágico, pero de gran valor (1000 mo)»: es lo que encabeza la viñeta
                    objs[0]["que"] = re.sub(r"(?i)^\W*(?:(?:el|la|los|las|un|una)\s+)?", "", re.split(r"[,(]", frase.lstrip("•▪■·*»+–- "))[0]).strip().lower() or objs[0]["que"]
            ctx = lista or bool(mq) or CONTEXTO_TESORO.search(frase) or sigue and juntos is not None
            if not ctx or not mon and len(objs) == 1 and objs[0]["cantidad"] == 1 and re.fullmatch(r"joyas?|gemas?|piedra preciosa", objs[0]["que"]):
                objs = [o for o in objs if o.get("valor_unidad")]     # «sus ojos son dos gemas rojas», «hay una joya que sirve de llave»: descripción, no tesoro
            if not (mon or objs):
                continue
            # solo monedas, o un precio entre paréntesis («poción de curar enfermedad (750 mo)»): tesoro solo si el contexto lo dice
            solo_precios = all(o.get("valor_unidad") for o in objs) and "(" in frase
            if not ctx and ((mon and not objs) or (not mon and solo_precios)):
                continue
            if (lista or sigue) and juntos:                      # el resto de la lista, o de la frase tras «;»: el mismo tesoro
                sumar(juntos, mon, objs, notas, frase.strip()); continue
            out.append({"seccion": sec, "pag": p.pag, "frase": frase.strip()[:400], "monedas": mon, "objetos": objs, "notas": notas,
                        "valor_mo": valor_tesoro(mon, objs), "origen": "texto", "incluir": True})
            juntos = out[-1]
        if en_lista:
            abierta = juntos
    for a in actores:
        if a.get("citada"):                                 # su tesoro es el del bestiario, no de esta aventura
            continue
        d = a["datos"]
        t = d.get("tesoro") or ""
        if not t and RE_MON.search(d.get("equipo") or ""):      # «Equipo: … una poción de curación y 100 mo»
            t = ", ".join(m.group() for m in RE_MON.finditer(d["equipo"]))
        if t and not re.fullmatch(r"(?i)\s*(ninguno|nada|no|—|-|n/?a|especial|ver (?:texto|abajo).*)\s*", t):
            num = re.fullmatch(r"\s*[-–:]?\s*(\d{1,3}(?:\.\d{3})+|\d+)\**\s*", t)
            if num:                                    # «VT 125»: son monedas de oro (del 1 al 20 puede ser un índice de tabla)
                if int(num.group(1).replace(".", "")) <= 20:
                    continue
                t = f"{num.group(1)} mo"
            mon, objs, notas = tesoro_de_frase(_precios_claros(t))
            if not mon and not objs and not re.search(r"\d", t):
                continue
            out.append({"seccion": f"{d['nombre']}", "pag": d.get("pag"), "frase": t, "monedas": mon, "objetos": objs, "notas": notas,
                        "valor_mo": valor_tesoro(mon, objs), "origen": "ficha", "incluir": True})
    return out


# ---------------------------------------------------------------- volver a enlazar con los compendios
def reenlazar(pr, ref):
    """Tras actualizar los compendios: vuelve a buscar en ellos las fichas, los conjuros y los objetos del proyecto.
    Respeta lo decidido en el editor (usar la ficha del sistema, objetos editados). Devuelve un resumen de los cambios."""
    from .objetos import Catalogo
    juego = pr.get("juego") or "aventuras"
    uuids = {e["uuid"] for e in ref.get("indice", [])}
    res = {"fichas": 0, "conjuros": 0, "objetos": 0, "enlaces_rotos": 0}
    antes = {id(a): (a.get("en_sistema") or {}).get("uuid") for a in pr.get("actores", [])}
    comparar_con_sistema(pr.get("actores", []), [], ref, juego)
    for a in pr.get("actores", []):
        nuevo = (a.get("en_sistema") or {}).get("uuid")
        if nuevo != antes[id(a)]:
            res["fichas"] += 1
            if not nuevo:
                a["usar_sistema"] = False
    cat = Catalogo(ref, juego)
    for a in pr.get("actores", []):
        for c in a.get("conjuros") or []:
            viejo = c.get("uuid_ref")
            if viejo and viejo in uuids:
                continue
            k = norm(c.get("nombre") or "")
            e = cat.conjuros.get(k) or (cat.conjuros_base.get(k) or [None])[0]
            c["uuid_ref"] = e["uuid"] if e else None
            if c["uuid_ref"] != viejo:
                res["conjuros"] += 1
                res["enlaces_rotos"] += bool(viejo and not e)
    for o in pr.get("objetos", []):
        viejo = o.get("uuid_ref")
        if viejo and viejo in uuids:
            continue
        e = cat.exacto(o["doc"]["name"])
        o["uuid_ref"] = e["uuid"] if e else None
        if o["uuid_ref"] != viejo:
            res["objetos"] += 1
            res["enlaces_rotos"] += bool(viejo and not e)
    s = (ref.get("sistema") or {})
    pr["referencia"] = {"version": s.get("version"), "commit": (s.get("commit") or "")[:7]}
    return res
