"""Enriquecimiento del proyecto tras la extracción:
- comparación con los compendios del sistema (qué existe ya y qué es nuevo),
- conjuros de los PNJ como objetos,
- retratos de los PNJ y criaturas (imagen de ficha y token),
- tesoros (monedas, gemas y joyas)."""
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
        if e["juego"] != juego:
            continue
        for v in _variantes(e["name"]):
            idx.setdefault((e["doc_type"], v), e)
    for a in actores:
        d = a["datos"]
        e = next((idx[("Actor", v)] for v in _variantes(d["nombre"]) if ("Actor", v) in idx), None)
        a["en_sistema"] = {"uuid": e["uuid"], "name": e["name"], "pack": e["pack"]} if e else None
        a.setdefault("usar_sistema", False)
    for o in objetos_:
        e = next((idx[("Item", v)] for v in _variantes(o["doc"]["name"]) if ("Item", v) in idx), None)
        o["en_sistema"] = bool(e) or bool(o.get("uuid_ref") and "+" not in o["doc"]["name"])
        if e and not o.get("uuid_ref"):
            o["uuid_ref"] = e["uuid"]


# ---------------------------------------------------------------- conjuros
def conjuros_de(texto, catalogo):
    """«nivel 1: dormir, proyectil mágico; nivel 2: invisibilidad (x2)» → [{nombre, nivel, uuid_ref}]."""
    import difflib
    if not texto:
        return []
    out, nivel = [], None
    conocidos = getattr(catalogo, "conjuros", {}) if catalogo else {}
    for trozo in re.split(r"[;,\n]|\s+y\s+", texto):
        t = trozo.strip(" .:")
        m = re.match(r"^(?:nivel|niv\.?|n)\s*(\d)\s*(?:º|°|\.)?\s*[:\-–]?\s*(.*)$", t, re.I) or re.match(r"^(\d)(?:º|°|er|o)?\s*(?:nivel)?\s*[:\-–]\s*(.*)$", t, re.I)
        if m:
            nivel = int(m.group(1)); t = m.group(2).strip()
        t = re.sub(r"\s*\((?:x?\s*\d+|×\s*\d+|\d+\s*veces?)\)|\s*[x×]\s*\d+$", "", t, flags=re.I).strip(" .")
        t = re.sub(r"^\(?\d+(?:/\d+)*\)?\s*", "", t)
        if not t or len(t) < 3 or len(t) > 50 or re.search(r"\d+\s*/\s*\d+", t):
            continue
        k = norm(t)
        e = conocidos.get(k)
        if not e and conocidos:
            cerca = difflib.get_close_matches(k, list(conocidos), n=1, cutoff=0.86)
            e = conocidos[cerca[0]] if cerca else None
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
    usadas = set()
    cands = [k for k, im in enumerate(imgs) if im["tipo"] != "mapa" and not im.get("pagina_completa") and 0.02 <= im.get("cobertura", 1) <= 0.55]
    por_pag = {}
    for a in actores:
        por_pag.setdefault(a["datos"].get("pag"), []).append(a)
    orden = sorted(actores, key=lambda a: (a["carpeta"] != "PNJ",))
    for a in orden:
        d = a["datos"]
        palabras = [w for w in re.findall(r"[A-Za-zÁÉÍÓÚáéíóúñÑ]{4,}", d["nombre"])][:2]
        mejor, mp = None, 0
        for k in cands:
            if k in usadas:
                continue
            im = imgs[k]
            p = 0
            cerca = norm(im.get("texto_cerca", "") + " " + im.get("nombre", ""))
            if palabras and all(norm(w) in cerca for w in palabras[:1]):
                p += 3
            if im["pag"] == d.get("pag"):
                p += 2 if len(por_pag.get(d.get("pag"), [])) == 1 else 1
            elif abs(im["pag"] - (d.get("pag") or 0)) == 1:
                p += 0.5
            if p > mp:
                mejor, mp = k, p
        if mejor is not None and mp >= 2:
            usadas.add(mejor)
            im = imgs[mejor]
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
NUM = {"un": 1, "una": 1, "dos": 2, "tres": 3, "cuatro": 4, "cinco": 5, "seis": 6, "siete": 7, "ocho": 8, "nueve": 9, "diez": 10, "doce": 12, "veinte": 20, "cien": 100}
MONEDA = {"mo": ("oro", 1), "po": ("oro", 1), "oro": ("oro", 1), "mp": ("plata", 0.1), "pp": ("plata", 0.1), "plata": ("plata", 0.1),
          "mc": ("cobre", 0.01), "pc": ("cobre", 0.01), "cobre": ("cobre", 0.01), "me": ("electro", 0.5), "pe": ("electro", 0.5), "electro": ("electro", 0.5),
          "mpt": ("platino", 5), "ppt": ("platino", 5), "platino": ("platino", 5)}
RE_MON = re.compile(r"(?<![\w.])(\d{1,3}(?:\.\d{3})+|\d+)\s*(?:(mpt|ppt|mo|mp|mc|me|po|pp|pc|pe)\b|(?:monedas?|piezas?)\s+de\s+(oro|plata|cobre|electro|platino)|(dinares?|d[ií]rhams?|coronas?|ducados?|florines?|reales?))", re.I)
RE_OBJ = re.compile(r"(?<!\w)(\d+|un|una|dos|tres|cuatro|cinco|seis|siete|ocho|nueve|diez|doce|veinte)\s+((?:peque[ñn]as?\s+|grandes?\s+)?(?:gemas?|piedras?\s+preciosas?|perlas?|rub[ií](?:es)?|esmeraldas?|zafiros?|diamantes?|amatistas?|[oó]palos?|topacios?|granates?|joyas?|collar(?:es)?|brazaletes?|pulseras?|anillos?\s+de\s+(?:oro|plata)|broches?|c[aá]lices?|copas?\s+de\s+(?:oro|plata)|candelabros?\s+de\s+(?:oro|plata)|estatuillas?|coronas?|tiaras?|diademas?|lingotes?))\b([^.;]{0,70}?)(?:\s(?:de|por valor de|valorad[oa]s?\s+en|que valen?|que vale|cada una? de|de unos?)\s+)?(\d{1,3}(?:\.\d{3})+|\d+)\s*(mo|po|monedas de oro|dinares?)", re.I)
PRECIO = re.compile(r"\b(precio|cuesta|cuestan|coste|cobra[rn]?|pag(?:a|ar|an|ará)|vende[rn]?|compra[rn]?|alquil|tarifa|por noche|al d[ií]a|diari[oa]s?|salario|sueldo|soborn|impuesto|peaje|apuesta|multa|valor de mercado|si se vende)", re.I)


def _n(t):
    t = t.lower().replace(".", "")
    return int(t) if t.isdigit() else NUM.get(t, 1)


def tesoros(pars, seccion_de, actores, excluir=(), fuente=""):
    """Tesoros citados en el texto (y en el campo Tesoro de las fichas). Devuelve [{seccion, pag, frase, monedas, objetos, valor_mo, origen}]."""
    out = []
    for i, p in enumerate(pars):
        if p.tipo == "titulo" or i in excluir:
            continue
        for frase in re.split(r"(?<=[.;!?])\s+", p.texto):
            if PRECIO.search(frase):
                continue
            mon, objs = {}, []
            usado = []
            for m in RE_OBJ.finditer(frase):
                cant = _n(m.group(1)); valor = _n(m.group(4)); unidad = m.group(5).lower()
                cada = bool(re.search(r"cada|por pieza|por unidad|cada una|de \d", m.group(0) + frase[m.end():m.end() + 18], re.I)) or cant == 1
                total = valor * (cant if cada else 1)
                objs.append({"cantidad": cant, "que": m.group(2).lower(), "valor_unidad": valor if cada else round(valor / max(cant, 1), 2),
                             "valor": total, "unidad": "mo" if unidad in ("mo", "po", "monedas de oro") else unidad})
                usado.append(m.span())
            for m in RE_MON.finditer(frase):
                if any(a <= m.start() < b for a, b in usado):
                    continue
                cant = _n(m.group(1))
                if m.group(4):
                    clave = re.sub(r"(es|s)$", "", m.group(4).lower()); mon[clave] = mon.get(clave, 0) + cant
                else:
                    tipo, _ = MONEDA[(m.group(2) or m.group(3)).lower()]
                    mon[tipo] = mon.get(tipo, 0) + cant
            if mon or objs:
                valor = sum(objs_["valor"] for objs_ in objs if objs_["unidad"] == "mo")
                valor += sum(c * dict((v[0], v[1]) for v in MONEDA.values()).get(t, 0) for t, c in mon.items())
                out.append({"seccion": seccion_de[i], "pag": p.pag, "frase": frase.strip()[:400], "monedas": mon, "objetos": objs,
                            "valor_mo": round(valor, 2), "origen": "texto", "incluir": True})
    for a in actores:
        d = a["datos"]
        t = d.get("tesoro") or ""
        if t and not re.fullmatch(r"(?i)\s*(ninguno|nada|no|—|-|n/?a|especial|ver (?:texto|abajo).*)\s*", t):
            mon = {}
            for m in RE_MON.finditer(t):
                cant = _n(m.group(1))
                if m.group(4):
                    k = re.sub(r"(es|s)$", "", m.group(4).lower()); mon[k] = mon.get(k, 0) + cant
                else:
                    tipo, _ = MONEDA[(m.group(2) or m.group(3)).lower()]; mon[tipo] = mon.get(tipo, 0) + cant
            valor = sum(c * {"oro": 1, "plata": 0.1, "cobre": 0.01, "electro": 0.5, "platino": 5}.get(k, 0) for k, c in mon.items())
            if not mon and not re.search(r"\d", t):
                continue
            out.append({"seccion": f"{d['nombre']}", "pag": d.get("pag"), "frase": t, "monedas": mon, "objetos": [], "valor_mo": round(valor, 2),
                        "origen": "ficha", "incluir": True})
    return out
