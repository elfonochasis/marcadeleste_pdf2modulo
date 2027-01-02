"""Comprueba y repara el proyecto antes de construir: campos que faltan, valores imposibles, imágenes perdidas, fórmulas de dados…
Los problemas leves se corrigen y se avisan; los graves detienen la construcción con un mensaje claro."""
import os, re
from . import efectos

DADO = re.compile(r"^\s*\d*d\d+(?:\s*[+\-]\s*\d+)?(?:\s*[+\-]\s*\d*d\d+)*\s*$", re.I)
ID_MODULO = re.compile(r"^[a-z0-9][a-z0-9\-_]*$")


class ProyectoInvalido(Exception):
    pass


def validar(pr, carpeta):
    avisos, graves = [], []
    def av(m):
        avisos.append(m)
    for k in ("titulo", "id_modulo", "diario"):
        if k not in pr:
            graves.append(f"falta el campo «{k}»")
    if graves:
        raise ProyectoInvalido("; ".join(graves))
    pr["titulo"] = str(pr["titulo"]).strip() or "Aventura"
    pr["id_modulo"] = str(pr["id_modulo"])
    if not ID_MODULO.fullmatch(pr["id_modulo"]) or len(pr["id_modulo"]) > 64:
        nuevo = re.sub(r"[^a-z0-9\-]+", "-", pr["id_modulo"].lower())[:52].strip("-") or "marca-aventura"
        av(f"id_modulo «{pr['id_modulo']}» no es válido para Foundry: se usa «{nuevo}»"); pr["id_modulo"] = nuevo
    if pr["id_modulo"] in ("assets", "mundo", "extras"):         # el módulo se crea en una carpeta con su id, y esas ya son del proyecto
        pr["id_modulo"] = "marca-" + pr["id_modulo"]; av(f"ese identificador está reservado: se usa «{pr['id_modulo']}»")
    if pr.get("juego") not in ("aventuras", "cronicas"):
        av(f"juego «{pr.get('juego')}» desconocido: se usa «aventuras»"); pr["juego"] = "aventuras"
    for k in ("actores", "objetos", "tablas", "imagenes"):
        if not isinstance(pr.get(k), list):
            pr[k] = []

    # actores
    for i, a in enumerate(pr["actores"]):
        d = a.get("datos") or {}
        nom = d.get("nombre") or f"Actor {i}"
        d["nombre"] = str(nom).strip()[:120] or f"Actor {i}"
        for campo, defecto, lo, hi in (("ca", 9, -20, 30), ("dg", 1, 0, 60), ("pg", 4, 1, 2000), ("ba", 0, -5, 40), ("mov", 9, 0, 400),
                                       ("moral", 8, 2, 12), ("px", 0, 0, 10 ** 7), ("ts_nivel", 1, 1, 40), ("caras", 8, 2, 20), ("dg_bonus", 0, -20, 200)):
            v = d.get(campo, defecto)
            try:
                v = int(v)
            except (TypeError, ValueError):
                av(f"actor «{nom}»: {campo}={v!r} no es un número; se usa {defecto}"); v = defecto
            if not lo <= v <= hi:
                av(f"actor «{nom}»: {campo}={v} fuera de rango [{lo}, {hi}]; se ajusta"); v = max(lo, min(hi, v))
            d[campo] = v
        if d.get("ca_asc") is None:
            d["ca_asc"] = 19 - d["ca"]
        ataques = []
        for at in d.get("ataques") or []:
            if not isinstance(at, (list, tuple)) or len(at) < 2:
                continue
            n, dmg = str(at[0])[:60] or "Ataque", str(at[1]).replace(" ", "")
            if not DADO.match(dmg):
                av(f"actor «{nom}»: daño «{dmg}» de «{n}» no es una fórmula válida; se usa 1d6"); dmg = "1d6"
            ef = efectos.limpios(at[3]) if len(at) > 3 else []
            ataques.append([n, dmg, at[2] if len(at) > 2 else ""] + ([ef] if ef else []))
        d["ataques"] = ataques
        a["datos"] = d
        if a.get("carpeta") not in ("PNJ", "Criaturas"):
            a["carpeta"] = "PNJ" if d.get("pnj") else "Criaturas"
        a.setdefault("incluir", True); a.setdefault("equipo", []); a.setdefault("notas_html", "")

    # objetos
    for o in pr["objetos"]:
        doc = o.get("doc") or {}
        if doc.get("type") not in ("weapon", "armor", "equipment", "consumable"):
            av(f"objeto «{doc.get('name')}»: tipo «{doc.get('type')}» no válido; se usa «equipment»"); doc["type"] = "equipment"
        doc["name"] = str(doc.get("name") or "Objeto").strip()[:120]
        doc.setdefault("system", {})
        if doc["type"] == "weapon" and not DADO.match(str(doc["system"].get("damage", "1d6"))):
            av(f"objeto «{doc['name']}»: daño no válido; se usa 1d6"); doc["system"]["damage"] = "1d6"
        o["doc"] = doc; o.setdefault("incluir", True)

    # tablas
    for t in pr["tablas"]:
        t.setdefault("incluir", True)
        t["nombre"] = re.sub(r"\s*:?\s*⟦[^⟧]*⟧", "", str(t.get("nombre") or "")).strip()[:120] or "Tabla"
        if not DADO.match(str(t.get("dado", ""))):
            av(f"tabla «{t['nombre']}»: dado «{t.get('dado')}» no válido; se usa 1d6"); t["dado"] = "1d6"
        filas = []
        for f in t.get("filas") or []:
            r = f.get("rango") or [0, 0]
            try:
                a_, b_ = int(r[0]), int(r[1] if len(r) > 1 else r[0])
            except (TypeError, ValueError, IndexError):
                continue
            filas.append({**f, "rango": [min(a_, b_), max(a_, b_)], "texto": str(f.get("texto", ""))})     # conserva el enlace elegido en el editor
        if not filas:
            av(f"tabla «{t['nombre']}» sin filas: se omite"); t["incluir"] = False
        t["filas"] = filas
        m = re.match(r"(\d*)d(\d+)", t["dado"])
        if m and filas and t["incluir"] and len(filas) <= 2 and sum(f["rango"][1] - f["rango"][0] + 1 for f in filas) < 0.5 * (int(m.group(1) or 1) * (int(m.group(2)) - 1) + 1):
            av(f"tabla «{t['nombre']}»: solo tiene {len(filas)} de los resultados de {t['dado']}; no es una tabla para tirar y se omite (en el diario sigue)"); t["incluir"] = False
        if m and filas:
            maxi = int(m.group(1) or 1) * int(m.group(2))
            if filas[-1]["rango"][1] > maxi:
                av(f"tabla «{t['nombre']}»: hay resultados por encima de {maxi} con {t['dado']}")

    # imágenes
    for im in pr["imagenes"]:
        im.setdefault("incluir", True)
        if im.get("tipo") not in ("mapa", "ilustracion"):
            av(f"imagen {im.get('archivo')}: tipo «{im.get('tipo')}» no válido; se usa «ilustracion»"); im["tipo"] = "ilustracion"
        im["archivo"] = str(im.get("archivo") or "")
        if ".." in im["archivo"].replace("\\", "/").split("/") or os.path.isabs(im["archivo"]):
            av(f"imagen {im['archivo']}: está fuera del proyecto; se omite"); im["incluir"] = False
        if im["incluir"] and not os.path.isfile(os.path.join(carpeta, "assets", im["archivo"])):
            av(f"imagen {im.get('archivo')}: no está en assets/; se omite"); im["incluir"] = False
        im["nombre"] = str(im.get("nombre") or im.get("archivo") or "Imagen")[:120]

    # referencias rotas en el diario (índices de actores, tablas o imágenes)
    for pg in pr["diario"]:
        buenos = []
        for b in pg.get("bloques", []):
            if b.get("t") == "ficha" and not (0 <= b.get("actor", -1) < len(pr["actores"])):
                b = {"t": "p", "html": b.get("texto", "")}
            if b.get("t") == "img" and not (0 <= b.get("imagen", -1) < len(pr["imagenes"])):
                continue
            if b.get("t") in ("p", "leer", "li", "nota"):
                b["html"] = str(b.get("html") or "")
            elif b.get("t") == "h":
                b["texto"] = str(b.get("texto") or ""); b["nivel"] = max(1, min(6, int(b.get("nivel") or 2)))
            elif b.get("t") == "cuadro":
                b["filas"] = [[str(c or "") for c in f] for f in b.get("filas") or [] if isinstance(f, list)]
            buenos.append(b)
        pg["bloques"] = buenos
    from .extraer import registros_con_mayuscula
    registros_con_mayuscula(pr)
    return avisos
