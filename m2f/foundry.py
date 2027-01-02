"""Generación de los documentos de Foundry (v13/v14, sistema «marca-del-este») y del módulo con sus compendios."""
import math, copy, hashlib, html, json, os, re, shutil, zipfile
from . import efectos
from .externos import binario, ejecutar
from .fichas import gsave, SK, norm

SYS = "marca-del-este"
GI = "systems/marca-del-este/icons/gi"
SISTEMA_MINIMO = "0.15.175"           # el primero con todo lo que usan las fichas (efectos añadidos de los ataques)
STATS = {"systemId": SYS, "systemVersion": SISTEMA_MINIMO, "coreVersion": "13.341"}      # formato de la 13: la 14 lo migra al abrirlo, y ya lleva dentro lo que la 14 cambia
COMPAT = {"minimum": "13", "verified": "14"}
NIVEL0 = "defaultLevel0000"           # el nivel que Foundry 14 da a una escena de una sola planta
PERMISO = {"oculto": 0, "limitado": 1, "visible": 2}
VISIBILIDAD = {"actores": "oculto", "objetos": "oculto", "diario": "oculto", "laminas": "oculto", "tablas": "oculto", "escenas": "oculto", "portada": "visible", "fichas": "oculto"}


def visibilidad(pr, tipo, elem=None):
    """Lo que ven los jugadores de un elemento: lo suyo si se ha elegido, y si no, lo de su tipo («oculto», «limitado» o «visible»)."""
    v = (elem or {}).get("ver") or (pr.get("visibilidad") or {}).get(tipo)
    return v if v in PERMISO else VISIBILIDAD[tipo]
IMG = {"criatura": f"{GI}/monster/fanged-skull.svg", "pnj": f"{GI}/species/swordman.svg", "weapon": f"{GI}/weapon/broadsword.svg",
       "armor": f"{GI}/armor/chest-armor.svg", "equipment": f"{GI}/equipment/backpack.svg", "consumable": f"{GI}/consumable/round-bottom-flask.svg",
       "tabla": "icons/svg/d20-grey.svg", "diario": "icons/svg/book.svg"}
ALFABETO = "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789"


def mkid(*partes):
    h = hashlib.sha256("::".join(str(p) for p in partes).encode()).digest()
    return "".join(ALFABETO[b % 62] for b in h[:16])


def slug(t, n=48):
    t = norm(t)
    t = re.sub(r"[^a-z0-9]+", "-", t).strip("-")
    if len(t) > n:                       # se corta entre palabras: «…-azgoz-el-testar» no dice nada
        t = t[:n + 1].rsplit("-", 1)[0] if "-" in t[:n + 1] else t[:n]
    return t.strip("-") or "aventura"


def nombre_zip(carpeta):
    """Ruta del .zip de un módulo o un mundo: con el título entero y qué es («el-tumulo-perdido-de-azgoz-el-testarudo-modulo.zip»)."""
    carpeta = os.path.abspath(carpeta).rstrip("/\\")
    for archivo, que in (("module.json", "modulo"), ("world.json", "mundo")):
        try:
            with open(os.path.join(carpeta, archivo), encoding="utf-8") as f:
                m = json.load(f)
            return os.path.join(os.path.dirname(carpeta), f"{slug(m.get('title') or m['id'], 90)}-{que}.zip")
        except (OSError, ValueError, KeyError):
            continue
    return carpeta + ".zip"


def esc(t):
    return html.escape(str(t or ""))


def p(t):
    return "".join(f"<p>{esc(x)}</p>" for x in str(t).split("\n") if x.strip())


def desfase(cuad):
    """Desplazamiento (px de la escena) del fondo para que las líneas de la cuadrícula dibujada en el mapa coincidan con las de
    Foundry. `offset_x/offset_y` son la posición (px de la imagen) de una línea de la cuadrícula del mapa."""
    tam = cuad.get("tam", 100)
    out = []
    for k in ("offset_x", "offset_y"):
        v = (cuad.get(k) or 0) * cuad.get("escala", 1)
        d = -(v % tam)
        if d < -tam / 2:
            d += tam
        out.append(round(d))
    return tuple(out)


# tipo de muro del editor → (luz, movimiento, visión, sonido, puerta) de Foundry: 0 deja pasar, 10 lo limita, 20 lo impide
TIPOS_MURO = {"muro": (20, 20, 20, 20, 0), "puerta": (20, 20, 20, 20, 1), "secreta": (20, 20, 20, 20, 2), "ventana": (0, 20, 0, 20, 0),
              "terreno": (10, 20, 10, 0, 0), "invisible": (0, 20, 0, 0, 0), "etereo": (20, 0, 20, 0, 0)}


def origen_mapa(sc, cuad):
    """Posición (px de la escena) de la esquina superior izquierda del mapa: margen de la escena más el ajuste de la cuadrícula."""
    g, pad = sc["grid"]["size"], sc.get("padding", 0)
    dx, dy = desfase(cuad or {})
    return math.ceil(pad * sc["width"] / g) * g + dx, math.ceil(pad * sc["height"] / g) * g + dy


# Campos que el sistema tiene (module/data-models.mjs) aunque ningún documento de sus compendios los traiga: la plantilla, que sale de
# esos documentos, no los conoce, y sin esto se perdían con el aviso de que «el sistema ya no tiene el campo».
EN_EL_SISTEMA = {"Item.weapon": ("magic", "mastery", "extras"), "Actor.npc": ("hireling", "role", "loyalty", "wage", "employer"),
                 "Item.equipment": ("spell", "charges"), "Item.consumable": ("spell", "charges")}


RAIZ_AV = "\0aventura"      # clave de la carpeta con el nombre de la aventura, distinta de cualquier nombre de carpeta


class Modulo:
    def __init__(self, proyecto, ref=None):
        self.pr = proyecto
        self.ref = ref or {}
        self.avisos_formato = set()
        self.id = proyecto["id_modulo"]
        self.juego = proyecto.get("juego", "aventuras")
        self.packs = {"diarios": ("JournalEntry", "Diarios"), "actores": ("Actor", "PNJ y criaturas"), "objetos": ("Item", "Objetos"),
                      "tablas": ("RollTable", "Tablas aleatorias"), "escenas": ("Scene", "Escenas y mapas"), "aventura": ("Adventure", "Aventura (importar todo)")}
        self.docs = {k: [] for k in self.packs}
        self.carpetas = {k: {} for k in self.packs}

    # ---------- utilidades ----------
    def uuid(self, pack, tipo, _id):
        return f"Compendium.{self.id}.{pack}.{tipo}.{_id}"

    def carpeta(self, pack, nombre, color=None):
        if not nombre:
            return None
        c = self.carpetas[pack]; tipo = self.packs[pack][0]
        if RAIZ_AV not in c:             # todo cuelga de una carpeta con el nombre de la aventura: con varias en un mundo no se mezclan
            rid = mkid(self.id, pack, "raiz")
            c[RAIZ_AV] = {"_id": rid, "name": self.pr["titulo"], "type": tipo, "folder": None, "sorting": "a", "sort": 0, "color": "#8a2a22", "description": "",
                          "flags": {"marca2foundry": {"aventura": self.id}}, "_stats": STATS, "_key": f"!folders!{rid}"}
        if nombre not in c:
            fid = mkid(self.id, pack, "carpeta", nombre)
            c[nombre] = {"_id": fid, "name": nombre, "type": tipo, "folder": c[RAIZ_AV]["_id"], "sorting": "a", "sort": len(c) * 1000, "color": color, "description": "",
                         "flags": {}, "_stats": STATS, "_key": f"!folders!{fid}"}
        return c[nombre]["_id"]

    # ---------- actores ----------
    def _ref_doc(self, uuid):
        if not hasattr(self, "_por_uuid"):
            self._por_uuid = {o["uuid"]: o["doc"] for o in (self.ref or {}).get("objetos", []) + (self.ref or {}).get("actores", [])}
        return self._por_uuid.get(uuid)

    def _plantilla(self, clave, datos):
        from .sistema import con_plantilla, _version_tupla
        out, descartados = con_plantilla(self.ref, clave, datos)
        for c in EN_EL_SISTEMA.get(clave, ()):
            if c in descartados:
                descartados.remove(c); out[c] = datos[c]
        if out.get("extras") and _version_tupla((self.ref.get("sistema") or {}).get("version") or "") < (0, 15, 175):
            self.avisos_formato.add("Los efectos añadidos de los ataques (veneno, parálisis…) se ven con el sistema 0.15.175 o posterior: actualiza el sistema en Foundry")
        for c in descartados:
            self.avisos_formato.add(f"{clave}: el sistema ya no tiene el campo «{c}»")
        return out

    def actor(self, a, ref_clases, ruta_assets=""):
        from . import cronicas
        a.setdefault("_origen", self.pr.get("juego_origen") or self.pr.get("juego") or "aventuras")
        d = cronicas.efectivos(a, self.juego)       # valores de este reglamento (convertidos y/o cambiados en el editor)
        _id = a.get("_id") or mkid(self.id, "actor", d["nombre"], d.get("pag"))
        usados, n = {x["_id"] for x in self.docs["actores"]}, 1
        while _id in usados:
            n += 1
            _id = mkid(self.id, "actor", d["nombre"], d.get("pag"), n)
        a["_id"] = _id
        pnj = a.get("carpeta", "PNJ" if d.get("pnj") else "Criaturas") == "PNJ"
        cron = self.juego == "cronicas"
        nivel = max(1, d.get("ts_nivel") or 1)
        tabla = (ref_clases.get("aventuras", {}).get(d.get("ts_clase") or "Guerrero") or {})
        sv = tabla.get(str(min(nivel, max(int(k) for k in tabla)))) if tabla else None
        saves = dict(zip(SK, sv if sv and len(sv) == 5 else gsave(nivel)))
        if isinstance(d.get("salvaciones"), dict):        # editadas a mano en el editor
            saves.update({k: int(v) for k, v in d["salvaciones"].items() if k in SK and str(v).lstrip("-").isdigit() and int(v) > 0})
        items = []
        for i, (nombre, danio, desc, *ef) in enumerate(d.get("ataques") or []):
            iid = mkid(_id, "atq", i, nombre)
            items.append({"_id": iid, "name": nombre[:60], "type": "weapon", "img": IMG["weapon"],
                          "system": self._plantilla("Item.weapon", {"ruleset": self.juego, "description": p(desc) if desc else "", "quantity": 1, "weight": 0, "ve": 0, "cost": 0, "damage": danio, "bonus": 0,
                                     "ranged": bool(re.search(r"arco|ballesta|honda|jabalina|dardo|cerbatana|escupitajo|proyectil|rayo", nombre, re.I)), "thrown": False, "range": "",
                                     "equipped": True, "crit": "", "size": "", "damageType": "", "properties": "", "magic": "",
                                     **({"extras": efectos.para_sistema(ef[0], self.juego)} if ef and ef[0] else {})}),
                          "effects": [], "folder": None, "sort": (i + 1) * 100000, "ownership": {"default": 0}, "flags": {}, "_stats": STATS,
                          "_key": f"!actors.items!{_id}.{iid}"})
        for j, o in enumerate(a.get("equipo") or []):
            doc = copy.deepcopy(o["doc"]); iid = mkid(_id, "eq", j, doc["name"])
            doc.update({"_id": iid, "img": doc.get("img") or IMG.get(doc["type"], IMG["equipment"]), "effects": doc.get("effects", []), "folder": None, "sort": (50 + j) * 100000,
                        "ownership": {"default": 0}, "flags": {SYS: {"fuente": self.pr["titulo"]}}, "_stats": STATS, "_key": f"!actors.items!{_id}.{iid}"})
            doc["system"]["ruleset"] = self.juego
            items.append(doc)
        # conjuros: copias de los del compendio del sistema (o creados con su nombre y nivel)
        for j, c in enumerate(a.get("conjuros") or []):
            ref_doc = self._ref_doc(c.get("uuid_ref")) if c.get("uuid_ref") else None
            iid = mkid(_id, "conj", j, c["nombre"])
            if ref_doc:
                doc = copy.deepcopy(ref_doc); doc.pop("_id", None)
            else:
                doc = {"name": c["nombre"][:1].upper() + c["nombre"][1:], "type": "spell", "img": "icons/svg/book.svg",
                       "system": self._plantilla("Item.spell", {"ruleset": self.juego, "description": "<p>Conjuro citado en el módulo; no está en el compendio del sistema.</p>", "level": c.get("nivel") or 1})}
            doc.update({"_id": iid, "effects": doc.get("effects", []), "folder": None, "sort": (100 + j) * 100000, "ownership": {"default": 0},
                        "flags": {SYS: {"fuente": self.pr["titulo"], **({"origen": c["uuid_ref"]} if c.get("uuid_ref") else {})}}, "_stats": STATS, "_key": f"!actors.items!{_id}.{iid}"})
            doc["system"]["ruleset"] = self.juego
            items.append(doc)
        notas = a.get("notas_html", "")
        if a.get("en_sistema"):
            notas += f"<p><em>Esta criatura también está en el compendio del sistema: @UUID[{a['en_sistema']['uuid']}]{{{esc(a['en_sistema']['name'])}}}.</em></p>"
        sistema = {
            "ruleset": self.juego,
            "hd": {"count": d["dg"], "faces": d.get("caras") or 8, "bonus": d.get("dg_bonus") or 0},
            "hp": {"value": d["pg"], "max": d["pg"]},
            "ac": {"value": d["ca_asc"] if cron else d["ca"], "alt": "" if cron else str(d["ca_asc"])},
            "ba": d["dg"] if cron else (d.get("ba") or 0), "attackBonus": 0,
            "movement": d.get("mov") or 9, "movementText": d.get("mov_texto") or f"{d.get('mov') or 9} m",
            "saves": saves, "saveText": ("Físicas" if d.get("ts_cat") == "F" else "Mentales") if cron else (d.get("ts_texto") or f"{ {'Mago': 'Mag', 'Clérigo': 'Cle', 'Ladrón': 'Lad', 'Elfo': 'Elf', 'Druida': 'Dru'}.get(d.get('ts_clase'), 'G')}{nivel}"),
            "saveCat": d.get("ts_cat") or "F", "morale": d.get("moral") or 8, "treasure": d.get("tesoro") or "", "alignment": d.get("alineamiento") or "",
            "xp": d.get("px") or 0, "count": d.get("numero") or "", "size": d.get("tamano") or "", "intelligence": d.get("inteligencia") or "", "kind": "humanoide" if pnj else "",
            "hireling": False, "role": "", "loyalty": 7, "wage": "", "employer": "",
            "special": p(d["especial"]) if d.get("especial") else "", "notes": notas}
        if cron:
            sistema = self._cronicas(a, d, sistema, items, _id, notas)
        elif a["_origen"] != self.juego:
            sistema = self._desde_otro(a, d, sistema, items, _id, notas)
        sistema = self._plantilla("Actor.npc", sistema)
        if cron:
            sistema.pop("saves", None)      # en Crónicas la salvación es una sola tirada física o mental
        img = a.get("img") or (f"{ruta_assets}/{a['retrato']}" if a.get("retrato") else (IMG["pnj"] if pnj else IMG["criatura"]))
        token_img = f"{ruta_assets}/{a['token']}" if a.get("token") else img
        doc = {"_id": _id, "name": d["nombre"], "type": "npc", "img": img, "system": sistema, "items": items, "effects": [],
               "folder": self.carpeta("actores", "PNJ" if pnj else "Criaturas"), "sort": 0,
               "prototypeToken": {"name": d["nombre"], "actorLink": pnj, "disposition": 0 if pnj else -1, "displayName": 20, "displayBars": 20,
                                  "bar1": {"attribute": "hp"}, "texture": {"src": token_img}, "ring": {"enabled": bool(a.get("token")) and not (a.get("token_hecho") or {}).get("marco")}},
               "ownership": {"default": PERMISO[visibilidad(self.pr, "actores", a)]}, "flags": {SYS: {"fuente": self.pr["titulo"], "pagina": d.get("pag")}}, "_stats": STATS, "_key": f"!actors!{_id}"}
        self.docs["actores"].append(doc)
        return doc

    def como_en_sistema(self, doc, uuid):
        """Deja en `doc` los datos de la ficha del compendio (con su nombre, su número y su token)."""
        r = self._ref_doc(uuid)
        if not r:
            return
        nuevo = copy.deepcopy(r["system"]); nuevo["count"] = doc["system"].get("count") or nuevo.get("count", ""); doc["system"] = nuevo; doc["items"] = []
        if doc["img"] in IMG.values():
            doc["img"] = r.get("img") or doc["img"]
        for j, o in enumerate(r.get("items") or []):
            o = copy.deepcopy(o); iid = mkid(doc["_id"], "sis", j, o["name"]); o.update({"_id": iid, "_stats": STATS, "_key": f"!actors.items!{doc['_id']}.{iid}"}); doc["items"].append(o)

    def _bestiario(self, a, d, items, _id, notas, juego):
        """Ficha del bestiario de `juego` para una criatura de un módulo del otro reglamento: sus valores, con el nombre, el número
        y los PG del módulo y lo que se haya cambiado a mano. None si no está o se ha desactivado en el editor."""
        from . import cronicas
        if a["_origen"] == juego or not cronicas.usa_bestiario(a, juego) or cronicas.es_aventurero(a["datos"]):
            return None
        bdoc = cronicas.doc_bestiario(self.ref or {}, a, juego)
        if not bdoc:
            return None
        nuevo = copy.deepcopy(bdoc["system"])
        if (nuevo.get("hd") or {}).get("count") == d["dg"] and d.get("pg"):
            nuevo["hp"] = {"value": d["pg"], "max": d["pg"]}
        nuevo["count"] = d.get("numero") or nuevo.get("count", "")
        nuevo["ruleset"] = juego
        nombre = "Crónicas de la Marca" if juego == "cronicas" else "Aventuras en la Marca del Este"
        nuevo["notes"] = notas + f"<p><em>Valores del bestiario de {nombre}: @UUID[{a['en_sistema']['uuid']}]{{{esc(a['en_sistema']['name'])}}}.</em></p>"
        items[:] = [i for i in items if i["type"] != "weapon"]
        for k, it in enumerate(bdoc.get("items") or []):
            it = copy.deepcopy(it); iid = mkid(_id, "best", k, it.get("name", ""))
            it.update({"_id": iid, "folder": None, "ownership": {"default": 0}, "flags": {}, "_stats": STATS, "_key": f"!actors.items!{_id}.{iid}"})
            items.insert(k, it)
        for k in ("hireling", "role", "loyalty", "wage", "employer"):
            nuevo.setdefault(k, {"hireling": False, "role": "", "loyalty": 7, "wage": "", "employer": ""}[k])
        # lo cambiado a mano en el editor manda sobre el bestiario
        ov = (a.get("sistemas") or {}).get(juego) or {}
        if not cronicas._vacio(ov.get("ca")):
            nuevo["ac"] = {"value": d["ca_asc"], "alt": ""} if juego == "cronicas" else {"value": d["ca"], "alt": str(d["ca_asc"])}
        for k, campo in (("ba", "ba"), ("mov_texto", "movementText"), ("alineamiento", "alignment"), ("tamano", "size"), ("inteligencia", "intelligence"), ("tipo", "kind")):
            if not cronicas._vacio(ov.get(k)):
                nuevo[campo] = d[k]
        if juego == "cronicas" and ov.get("ts_cat") in ("F", "M"):
            nuevo["saveCat"] = ov["ts_cat"]; nuevo["saveText"] = "Físicas" if ov["ts_cat"] == "F" else "Mentales"
        a["_conversion"] = "bestiario"
        return nuevo

    def _cronicas(self, a, d, sistema, items, _id, notas):
        """Crónicas: bestiario de Crónicas si la criatura está en él; si no, CA ascendente, BA = DG y salvación física o mental."""
        from . import cronicas
        sistema.pop("saves", None)
        if (d.get("alineamiento") or "").lower() in ("neutral", "neutro"):
            sistema["alignment"] = "Neutral (N)"
        nuevo = self._bestiario(a, d, items, _id, notas, "cronicas")
        if nuevo:
            return nuevo
        ec = cronicas.especie_y_clase(a["datos"]) if a["_origen"] != "cronicas" and cronicas.es_aventurero(a["datos"]) else None
        if ec:
            sistema["notes"] = notas + f"<p><em>En Crónicas: {ec[0].lower()} {ec[1].lower()} de nivel {d.get('ts_nivel') or d['dg']} (en Aventuras: {esc(a['datos'].get('ts_clase') or '')}).</em></p>"
        cat = d.get("ts_cat") or "F"
        sistema["saveCat"] = cat
        sistema["saveText"] = "Físicas" if cat == "F" else "Mentales"
        sistema["ac"] = {"value": d["ca_asc"], "alt": ""}
        sistema["ba"] = d["ba"]
        for k, campo in (("tamano", "size"), ("inteligencia", "intelligence"), ("tipo", "kind")):
            if d.get(k):
                sistema[campo] = d[k]
        a["_conversion"] = "convertida" if a["_origen"] != "cronicas" else "texto"
        return sistema

    def _desde_otro(self, a, d, sistema, items, _id, notas):
        """Aventuras a partir de un módulo de Crónicas: bestiario de Aventuras si está; si no, CA descendente (19 − CA) y
        salvaciones de guerrero (físicas) o mago (mentales) del nivel de sus DG (ya calculadas en `sistema`)."""
        nuevo = self._bestiario(a, d, items, _id, notas, self.juego)
        if nuevo:
            return nuevo
        a["_conversion"] = "convertida"
        return sistema

    # ---------- objetos ----------
    def objeto(self, o):
        doc = copy.deepcopy(o["doc"])
        usados = {d["_id"] for d in self.docs["objetos"]}
        _id = o.get("_id") or mkid(self.id, "obj", doc["name"])
        n = 1
        while _id in usados:  # dos objetos con el mismo nombre (p. ej. dos tesoros de «Gemas (100 mo)»)
            n += 1
            _id = mkid(self.id, "obj", doc["name"], n)
        o["_id"] = _id
        carpeta = o.get("carpeta") or {"weapon": "Armas", "armor": "Armaduras", "consumable": "Consumibles"}.get(doc["type"], "Objetos maravillosos")
        doc.update({"_id": _id, "img": doc.get("img") or IMG.get(doc["type"], IMG["equipment"]), "effects": doc.get("effects", []), "folder": self.carpeta("objetos", carpeta),
                    "sort": 0, "ownership": {"default": PERMISO[visibilidad(self.pr, "objetos", o)]}, "flags": {SYS: {"fuente": self.pr["titulo"], "pagina": o.get("pag"), **({"origen": o["uuid_ref"]} if o.get("uuid_ref") else {})}},
                    "_stats": STATS, "_key": f"!items!{_id}"})
        doc["system"]["ruleset"] = self.juego
        if doc["system"].get("extras"):
            doc["system"]["extras"] = efectos.para_sistema(doc["system"]["extras"], self.juego)
        doc["system"] = self._plantilla(f"Item.{doc['type']}", doc["system"])
        self.docs["objetos"].append(doc)
        return doc

    # ---------- tablas ----------
    def tabla(self, t, enlazar):
        _id = t.get("_id") or mkid(self.id, "tabla", t["nombre"])
        usados, n = {x["_id"] for x in self.docs["tablas"]}, 1
        while _id in usados:
            n += 1
            _id = mkid(self.id, "tabla", t["nombre"], n)
        t["_id"] = _id
        resultados = []
        for k, f in enumerate(t["filas"]):
            texto = (f.get("texto") or "").strip() or "—"
            rid = mkid(_id, k)
            # las cantidades («1d3 Sagas», «2d10 + 20 hombres») se tiran al sacar el resultado
            desc = re.sub(r"(?<![\w\[])(\d*d\d+(?:\s*[+\-x×]\s*\d+)?)(?![\w\]])",
                          lambda m: f"[[/r {m.group(1).replace('×', '*').replace(' x ', '*').replace('x', '*')}]]", esc(texto))
            r = {"_id": rid, "type": "text", "name": texto[:250], "description": desc if (len(texto) > 250 or desc != esc(texto)) else "",
                 "img": f.get("img") or IMG["tabla"], "weight": f.get("peso") or 1,
                 "range": f["rango"], "drawn": False, "flags": {}, "_stats": STATS, "_key": f"!tables.results!{_id}.{rid}"}
            uuid, nombre = (f["enlace"], None) if f.get("enlace") else (None, None) if f.get("vinculo") == "-" else enlazar(texto)
            if uuid:
                r.update({"type": "document", "documentUuid": uuid, "name": texto[:250], "description": desc})
            resultados.append(r)
        doc = {"_id": _id, "name": t["nombre"], "img": IMG["tabla"], "description": t.get("descripcion", ""), "results": resultados,
               "formula": t["dado"], "replacement": True, "displayRoll": True, "folder": None, "sort": 0, "ownership": {"default": PERMISO[visibilidad(self.pr, "tablas", t)]},
               "flags": {SYS: {"fuente": self.pr["titulo"], "pagina": t.get("pag")}}, "_stats": STATS, "_key": f"!tables!{_id}"}
        self.docs["tablas"].append(doc)
        return doc

    # ---------- escenas ----------
    def escena(self, im, ruta_assets):
        _id = im.get("_id") or mkid(self.id, "escena", im["archivo"])
        im["_id"] = _id
        src = f"{ruta_assets}/{im['archivo']}"
        cuad = im.get("cuadricula") or {}
        dx, dy = desfase(cuad)               # Foundry resta el desplazamiento: escena = margen − desplazamiento
        es = im.get("escena") or {}          # ajustes de la escena elegidos en el editor
        doc = {"_id": _id, "name": im["nombre"], "active": False, "navigation": bool(es.get("navegacion")), "navName": es.get("nombre_nav") or "", "thumb": f"{ruta_assets}/thumbs/{im['archivo']}",
               "background": {"src": src, "fit": "fill", "anchorX": 0.5, "anchorY": 0.5, "offsetX": -dx, "offsetY": -dy, "scaleX": 1, "scaleY": 1, "rotation": 0, "tint": "#ffffff", "alphaThreshold": 0},
               "width": round(im["ancho"] * cuad.get("escala", 1)), "height": round(im["alto"] * cuad.get("escala", 1)), "padding": es.get("padding", 0.1), "backgroundColor": es.get("fondo") or "#1e1e1e",
               "grid": {"type": cuad.get("tipo", 1), "size": cuad.get("tam", 100), "style": "solidLines", "thickness": 1, "color": "#000000",
                        "alpha": cuad.get("opacidad", 0), "distance": cuad.get("distancia", 1.5), "units": cuad.get("unidades", "m")},
               "tokenVision": es.get("vision", True), "fog": {"exploration": es.get("niebla", True)},
               "environment": {"globalLight": {"enabled": es.get("luz_global", True)}, "darknessLevel": float(es.get("oscuridad", 0) or 0)},
               "drawings": [], "tokens": [], "lights": [], "notes": [], "sounds": [], "regions": [], "templates": [], "tiles": [], "walls": [],
               "journal": None, "journalEntryPage": None, "playlist": None, "playlistSound": None, "weather": "", "folder": None, "sort": 0,
               "ownership": {"default": PERMISO[visibilidad(self.pr, "escenas", im)]}, "flags": {SYS: {"fuente": self.pr["titulo"], "pagina": im.get("pag")}}, "_stats": STATS, "_key": f"!scenes!{_id}"}
        self._para_la_14(doc)
        self._muros_y_luces(doc, im, cuad)
        self.docs["escenas"].append(doc)
        return doc

    @staticmethod
    def _para_la_14(doc):
        """Foundry 14 guarda la imagen de la escena en un nivel y cambia los campos de niebla y desplazamiento. La 13 ignora estos."""
        fo = doc["background"]
        doc.update({"initialLevel": NIVEL0, "shiftX": fo["offsetX"], "shiftY": fo["offsetY"],
                    "levels": [{"_id": NIVEL0, "name": doc["name"], "elevation": {"bottom": 0, "top": None}, "background": {"src": fo["src"], "color": doc["backgroundColor"], "tint": "#ffffff", "alphaThreshold": 0},
                                "foreground": {"src": None, "tint": "#ffffff", "alphaThreshold": 0}, "fog": {"src": None}, "textures": {"anchorX": 0.5, "anchorY": 0.5, "fit": "fill", "scaleX": 1, "scaleY": 1},
                                "visibility": {"levels": []}, "sort": 0, "flags": {}, "_key": f"!scenes.levels!{doc['_id']}.{NIVEL0}"}]})
        doc["fog"]["mode"] = 1 if doc["fog"]["exploration"] else 0

    def escena_portada(self, src, ancho, alto, fondo):
        """Escena de bienvenida: la portada sin cuadrícula, sin niebla y sin visión. En un mundo es la escena activa."""
        _id = mkid(self.id, "escena", "portada"); k = min(1.0, 1500 / alto)       # la escena mide menos que la imagen: cabe entera en la pantalla y sigue nítida al acercarse
        ancho, alto = round(ancho * k), round(alto * k)
        doc = {"_id": _id, "name": self.pr["titulo"], "active": False, "navigation": True, "navOrder": 0, "navName": "", "thumb": src,
               "background": {"src": src, "fit": "fill", "anchorX": 0.5, "anchorY": 0.5, "offsetX": 0, "offsetY": 0, "scaleX": 1, "scaleY": 1, "rotation": 0, "tint": "#ffffff", "alphaThreshold": 0},
               "width": ancho, "height": alto, "padding": 0, "backgroundColor": fondo, "grid": {"type": 0, "size": 100, "style": "solidLines", "thickness": 1, "color": "#000000", "alpha": 0, "distance": 1.5, "units": "m"},
               "tokenVision": False, "fog": {"exploration": False}, "environment": {"globalLight": {"enabled": True}, "darknessLevel": 0},
               "drawings": [], "tokens": [], "lights": [], "notes": [], "sounds": [], "regions": [], "templates": [], "tiles": [], "walls": [],
               "journal": None, "journalEntryPage": None, "playlist": None, "playlistSound": None, "weather": "", "folder": None, "sort": -100000,
               "ownership": {"default": PERMISO[visibilidad(self.pr, "portada")]}, "flags": {"marca2foundry": {"inicial": True}}, "_stats": STATS, "_key": f"!scenes!{_id}"}
        self._para_la_14(doc)
        self.docs["escenas"].insert(0, doc)
        return doc

    def _muros_y_luces(self, doc, im, cuad):
        """Muros, puertas y luces dibujados en el editor de mapas (coordenadas de 0 a 1 sobre la imagen)."""
        px, py = origen_mapa(doc, cuad); W, H, sid = doc["width"], doc["height"], doc["_id"]
        for k, m in enumerate(im.get("muros") or []):
            try:
                c = [round(px + float(m["x1"]) * W), round(py + float(m["y1"]) * H), round(px + float(m["x2"]) * W), round(py + float(m["y2"]) * H)]
            except (KeyError, TypeError, ValueError):
                continue
            if c[:2] == c[2:]:
                continue
            luz, mover, vista, sonido, puerta = TIPOS_MURO.get(m.get("tipo") or "muro", TIPOS_MURO["muro"])
            mid = mkid(sid, "muro", k)
            doc["walls"].append({"_id": mid, "c": c, "light": luz, "move": mover, "sight": vista, "sound": sonido, "dir": 0, "door": puerta,
                                 "ds": {"abierta": 1, "cerrojo": 2}.get(m.get("estado"), 0) if puerta else 0,
                                 "threshold": {"light": None, "sight": None, "sound": None, "attenuation": False}, "flags": {}, "_key": f"!scenes.walls!{sid}.{mid}"})
        for k, l in enumerate(im.get("luces") or []):
            try:
                x, y, radio = float(l["x"]), float(l["y"]), max(0.0, float(l.get("radio") or 0))
            except (KeyError, TypeError, ValueError):
                continue
            lid = mkid(sid, "luz", k)
            anim = l.get("animacion") or None
            doc["lights"].append({"_id": lid, "x": round(px + x * W), "y": round(py + y * H), "elevation": 0, "rotation": 0, "walls": True, "vision": False, "hidden": bool(l.get("apagada")),
                                  "config": {"negative": False, "priority": 0, "alpha": 0.4, "angle": 360, "bright": round(min(radio, float(l.get("brillante") or 0)), 2), "dim": round(radio, 2),
                                             "color": l.get("color") or None, "coloration": 1, "attenuation": 0.5, "luminosity": 0.5, "saturation": 0, "contrast": 0, "shadows": 0,
                                             "animation": {"type": anim, "speed": 3, "intensity": 3, "reverse": False}, "darkness": {"min": 0, "max": 1}},
                                  "flags": {}, "_key": f"!scenes.lights!{sid}.{lid}"})

    # ---------- diarios ----------
    def diario(self, nombre, paginas, carpeta=None, orden=0, ver="oculto"):
        """`ver`: lo que ven los jugadores. Una página puede llevar el suyo; entonces todas lo llevan escrito, para que ninguna herede de más."""
        propias = any(pg.get("ver") in PERMISO for pg in paginas)
        _id = mkid(self.id, "diario", nombre)
        pags = []
        for k, pg in enumerate(paginas):
            pid = mkid(_id, k, pg["nombre"])
            base = {"_id": pid, "name": pg["nombre"][:250], "title": {"show": not pg.get("sin_titulo"), "level": max(1, min(3, int(pg.get("nivel") or 1)))}, "sort": (k + 1) * 100000, "ownership": {"default": PERMISO[pg["ver"] if pg.get("ver") in PERMISO else ver] if propias else -1},
                    "flags": {}, "system": {}, "_stats": STATS, "_key": f"!journal.pages!{_id}.{pid}", "video": {"controls": True, "volume": 0.5}, "src": None, "image": {}}
            if pg.get("tipo") == "image":
                base.update({"type": "image", "src": pg["src"], "image": {"caption": pg.get("leyenda", "")}, "text": {"format": 1, "content": ""}})
            else:
                base.update({"type": "text", "text": {"format": 1, "content": pg["html"]}})
            pags.append(base)
        doc = {"_id": _id, "name": nombre, "pages": pags, "folder": self.carpeta("diarios", carpeta) if carpeta else None, "sort": orden, "categories": [],
               "ownership": {"default": max([PERMISO[ver]] + ([min(1, x["ownership"]["default"]) for x in pags] if propias else []))}, "flags": {SYS: {"fuente": self.pr["titulo"]}}, "_stats": STATS, "_key": f"!journal!{_id}"}
        self.docs["diarios"].append(doc)
        return doc

    def pid(self, diario, k, nombre):
        return mkid(diario["_id"], k, nombre)

    # ---------- aventura (importación completa) ----------
    def a_su_carpeta(self):
        """Lo que no tiene carpeta propia (diarios, escenas, tablas) va a la de la aventura."""
        for pack in ("actores", "objetos", "diarios", "escenas", "tablas"):
            for d in self.docs[pack]:
                if not d.get("folder"):
                    d["folder"] = self.carpeta(pack, RAIZ_AV)

    def aventura(self, portada, descripcion):
        self.a_su_carpeta()
        _id = mkid(self.id, "aventura")
        def limpiar(d):
            # al importarla, todo entra en el mundo con su mismo id: los enlaces llevan a lo importado y no a la copia del compendio
            d = json.loads(al_mundo(json.dumps(d, ensure_ascii=False), self.id)); d.pop("_key", None)
            for k in ("items", "pages", "results", "notes", "tokens", "walls", "lights", "levels"):
                for e in d.get(k, []) or []:
                    e.pop("_key", None)
            return d
        carpetas = []
        for pack, cs in self.carpetas.items():
            for c in cs.values():
                c2 = dict(c); c2.pop("_key", None); carpetas.append(c2)
        doc = {"_id": _id, "name": self.pr["titulo"], "img": portada, "caption": f"Aventura para {('Crónicas de la Marca' if self.juego == 'cronicas' else 'Aventuras en la Marca del Este')}",
               "description": descripcion, "actors": [limpiar(d) for d in self.docs["actores"]], "items": [limpiar(d) for d in self.docs["objetos"]],
               "journal": [limpiar(d) for d in self.docs["diarios"]], "scenes": [limpiar(d) for d in self.docs["escenas"]], "tables": [limpiar(d) for d in self.docs["tablas"]],
               "macros": [], "cards": [], "playlists": [], "combats": [], "folders": carpetas, "sort": 0, "flags": {}, "_stats": STATS, "_key": f"!adventures!{_id}"}
        self.docs["aventura"].append(doc)

    # ---------- escritura ----------
    def escribir(self, destino, assets_origen, autor=""):
        if os.path.exists(destino):
            shutil.rmtree(destino)
        os.makedirs(destino)
        packs, usados = [], []
        for k, (tipo, etiqueta) in self.packs.items():
            docs = self.docs[k]
            if not docs:
                continue
            ids = [d["_id"] for d in docs] + [c["_id"] for c in self.carpetas[k].values()]
            if len(ids) != len(set(ids)):
                raise RuntimeError(f"Identificadores repetidos en el compendio «{k}»: revisa los nombres duplicados en proyecto.json")
            d = os.path.join(destino, "src", "packs", k)
            os.makedirs(d)
            for doc in list(docs) + list(self.carpetas[k].values()):
                nombre = re.sub(r"[^\w\-]+", "_", doc["name"])[:60] + "." + doc["_id"] + (".carpeta" if doc["_key"].startswith("!folders") else "") + ".json"
                with open(os.path.join(d, nombre), "w", encoding="utf-8") as f:
                    json.dump(doc, f, ensure_ascii=False, indent=1)
            # un compendio se abre entero o no se abre: vale lo del documento más reservado
            packs.append({"name": k, "label": etiqueta, "type": tipo, "path": f"packs/{k}", "system": SYS,
                          "ownership": {"PLAYER": "NONE" if k == "aventura" else ("NONE", "LIMITED", "OBSERVER")[min([d["ownership"]["default"] for d in docs] + [x["ownership"]["default"] for d in docs for x in d.get("pages", []) if x["ownership"]["default"] >= 0])], "ASSISTANT": "OWNER"}})
            usados.append(k)
        if assets_origen and os.path.isdir(assets_origen):
            # la galería (todas las imágenes del PDF) y las imágenes propias solo se copian en lo que usa el módulo
            shutil.copytree(assets_origen, os.path.join(destino, "assets"),
                            ignore=lambda d, n: ["galeria", "propias"] if os.path.samefile(d, assets_origen) or os.path.basename(d) == "thumbs" else [])
            texto = json.dumps(self.docs, ensure_ascii=False)
            for rel in set(re.findall(r"/assets/((?:thumbs/)?(?:galeria|propias)/[^\s\"']+?\.webp)", texto)):
                o = os.path.join(assets_origen, rel)
                if os.path.exists(o):
                    os.makedirs(os.path.dirname(os.path.join(destino, "assets", rel)), exist_ok=True)
                    shutil.copy2(o, os.path.join(destino, "assets", rel))
        manifest = {"id": self.id, "title": self.pr["titulo"], "description": f"<p>Compendio generado automáticamente a partir del PDF «{esc(os.path.basename(self.pr.get('fuente', '')))}» para el sistema La Marca del Este.</p>",
                    "version": self.pr.get("version", "1.0.0"), "authors": [{"name": autor or "marca2foundry"}],
                    "compatibility": COMPAT,
                    "relationships": {"systems": [{"id": SYS, "type": "system", "compatibility": {"minimum": SISTEMA_MINIMO}}]},
                    "packs": packs, "packFolders": [{"name": self.pr["titulo"], "sorting": "m", "color": "#8a2a22", "packs": usados}],
                    "flags": {"marca2foundry": {"juego": self.juego, "codex": (self.pr.get("codex") or {}).get("slug")}}}
        if self.pr.get("_descripcion_html"):
            manifest["description"] = self.pr["_descripcion_html"] + manifest["description"]
        if self.pr.get("_portada_url") and self.pr["_portada_url"].startswith("modules/"):
            manifest["media"] = [{"type": "cover", "url": self.pr["_portada_url"]}]
        manifest["styles"] = [estilos(destino)]
        manifest["esmodules"] = [guion(destino)]
        with open(os.path.join(destino, "module.json"), "w", encoding="utf-8") as f:
            json.dump(manifest, f, ensure_ascii=False, indent=2)
        return manifest


def al_mundo(texto, mid):
    """Enlaces a los compendios del módulo → enlaces a los mismos documentos dentro del mundo."""
    return re.sub(rf"Compendium\.{re.escape(mid)}\.[\w-]+\.((?:Actor|Item|JournalEntry|Scene|RollTable|Adventure))\.", r"\1.", texto)


def guion(destino):
    """Copia data/aventura.mjs (pines, escenas sueltas, carpeta de compendios) en el módulo, el mundo o la biblioteca. → ruta para el manifiesto"""
    from .sistema import RAIZ
    os.makedirs(os.path.join(destino, "scripts"), exist_ok=True); shutil.copy2(os.path.join(RAIZ, "data", "aventura.mjs"), os.path.join(destino, "scripts", "aventura.mjs"))
    return "scripts/aventura.mjs"


def estilos(destino):
    """Copia la hoja de estilo de los diarios en el módulo, el mundo o la biblioteca. → ruta para el manifiesto"""
    from .sistema import RAIZ
    os.makedirs(os.path.join(destino, "styles"), exist_ok=True); shutil.copy2(os.path.join(RAIZ, "data", "diario.css"), os.path.join(destino, "styles", "diario.css"))
    return "styles/diario.css"


def compilar(destino, raiz_herramienta, origen=None, salida=None):
    """Compila src/packs/* a LevelDB con @foundryvtt/foundryvtt-cli (Node). Para un mundo: origen «src/data», salida «data»."""
    from .externos import BASE
    raiz_herramienta = BASE if os.path.exists(os.path.join(BASE, "compilar.mjs")) else raiz_herramienta
    script = os.path.join(raiz_herramienta, "compilar.mjs")
    if not binario("node"):
        raise RuntimeError("Hace falta Node.js (v18 o superior) para compilar los compendios. Instálalo y ejecuta «npm install» en la carpeta de la herramienta.")
    if not os.path.isdir(os.path.join(raiz_herramienta, "node_modules", "@foundryvtt")):
        npm = binario("npm") or shutil.which("npm.cmd")
        if not npm:
            raise RuntimeError("Falta la CLI de Foundry (node_modules) y no encuentro npm para instalarla.")
        r = ejecutar([npm, "install", "--silent"], cwd=raiz_herramienta)
        if r.returncode:
            raise RuntimeError("npm no ha podido instalar la CLI de Foundry (¿hay conexión a internet?): " + (r.stderr or r.stdout).strip()[-400:])
    r = ejecutar([binario("node"), script, destino] + ([origen, salida] if origen else []), cwd=raiz_herramienta)
    if r.returncode != 0:
        raise RuntimeError("Error al compilar los compendios:\n" + (r.stdout or "") + (r.stderr or ""))
    return r.stdout or ""


def empaquetar(destino, zip_ruta, leeme=None):
    with zipfile.ZipFile(zip_ruta + ".tmp", "w", zipfile.ZIP_DEFLATED) as z:
        raiz = os.path.basename(destino.rstrip("/"))
        for base, dirs, files in os.walk(destino):
            if os.path.relpath(base, destino).startswith("src"):
                continue
            for f in files:
                full = os.path.join(base, f)
                z.write(full, os.path.join(raiz, os.path.relpath(full, destino)), zipfile.ZIP_STORED if f.endswith((".webp", ".png", ".jpg")) else None)      # las imágenes ya van comprimidas
        if leeme:
            z.writestr("LEEME.txt", "\ufeff" + leeme.replace("\n", "\r\n"))
    os.replace(zip_ruta + ".tmp", zip_ruta)
    return zip_ruta
