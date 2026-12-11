"""Construir el módulo para Crónicas de la Marca.

Sigue el apéndice «Conversión de Aventuras en la Marca a Crónicas de la Marca»:
- Criaturas: si la criatura está en el bestiario de Crónicas, se usan directamente sus valores. Si no, se conservan sus DG y
  ataques, la CA pasa a ser 19 − CA (CA 5 → 14; CA −3 → 22) y la salvación es física (F) si salva como guerrero, ladrón, enano
  o halfling, o mental (M) si salva como elfo, clérigo, druida o mago, con los DG como bonificador.
- Aventureros: conservan el nivel; la clase enano pasa a enano guerrero, la de mediano a mediano ladrón y la de elfo a elfo
  mago (si lanza conjuros) o elfo guerrero.
- Salvaciones: parálisis → FUE, aliento → DES, veneno/muerte → CON, varitas/ilusión → INT, conjuros → SAB,
  encantamiento y miedo → CAR. Tiradas de característica: dificultad 1 con los modificadores del texto.
El proyecto se extrae una vez; al construir para el otro reglamento se vuelven a buscar en sus compendios las criaturas,
objetos y conjuros por su nombre."""
import copy, re
from .fichas import norm

FISICAS = {"Guerrero", "Ladrón", "Enano", "Halfling", "Explorador", "Paladín", "Asesino", "Bárbaro", "Místico"}
SALVACIONES = [("Parálisis", "FUE"), ("Arma de aliento", "DES"), ("Veneno, muerte", "CON"), ("Varitas, cetros, ilusión", "INT"),
               ("Conjuros", "SAB"), ("Conjuros de encantamiento y miedo", "CAR")]


def nombre_juego(j):
    return "Crónicas de la Marca" if j == "cronicas" else "Aventuras en la Marca del Este"


def ca_cronicas(ca):
    """CA descendente de Aventuras → CA ascendente de Crónicas."""
    return 19 - int(ca)


def categoria(clase):
    return "F" if clase in FISICAS else "M"


def especie_y_clase(d):
    """Aventureros con clase-especie de Aventuras (enano, mediano, elfo) → (especie, clase) de Crónicas, o None."""
    c = d.get("ts_clase")
    if c == "Enano":
        return "Enano", "Guerrero"
    if c == "Halfling":
        return "Mediano", "Ladrón"
    if c == "Elfo":
        return "Elfo", "Mago" if d.get("conjuros") else "Guerrero"
    return None


def es_aventurero(d):
    return bool(d.get("caracteristicas") or d.get("salvaciones"))


def objetivo(pr, juego=None):
    """«aventuras», «cronicas» o «ambos»."""
    return juego or pr.get("construir_para") or pr.get("juego") or "aventuras"


def preparar(pr, ref, juego):
    """Copia del proyecto lista para construir en `juego`: enlaces a los compendios de ese reglamento, id y título propios."""
    from . import enriquecer
    pr = copy.deepcopy(pr)
    origen = pr.get("juego") or "aventuras"
    pr["juego_origen"] = origen
    for a in pr.get("actores", []):
        a["_origen"] = origen
    if juego != origen and juego == "aventuras":
        if "aventuras" not in pr["id_modulo"]:
            pr["id_modulo"] = (re.sub(r"-cronicas$", "", pr["id_modulo"]) + "-aventuras")[:64]
        if "(Aventuras)" not in pr["titulo"]:
            pr["titulo"] = re.sub(r"\s*\(Crónicas\)$", "", pr["titulo"]) + " (Aventuras)"
    if juego == "cronicas" and origen != "cronicas":
        if "cronicas" not in pr["id_modulo"]:
            pr["id_modulo"] = (pr["id_modulo"] + "-cronicas")[:64]
        if "rónicas" not in pr["titulo"]:
            pr["titulo"] = f"{pr['titulo']} (Crónicas)"
    if origen == juego or not ref:
        pr["juego"] = juego
        return pr
    por_uuid = {e["uuid"]: e for e in ref.get("indice", [])}
    idx = {}
    for e in ref.get("indice", []):
        if e["juego"] == juego:
            idx.setdefault((e["type"], norm(e["name"])), e)
    docs = {o["uuid"]: o["doc"] for o in ref.get("objetos", [])}

    def traducir(uuid):
        e = por_uuid.get(uuid)
        if not e:
            return None
        return e if e["juego"] == juego else idx.get((e["type"], norm(e["name"])))

    def cambiar_objeto(o):
        if not o.get("uuid_ref"):
            return
        n = traducir(o["uuid_ref"])
        if n:
            nombre = o["doc"].get("name")
            if n["uuid"] in docs:
                o["doc"] = copy.deepcopy(docs[n["uuid"]]); o["doc"].pop("_id", None)
                if nombre:
                    o["doc"]["name"] = nombre
            o["uuid_ref"] = n["uuid"]
        else:
            o["uuid_ref"] = None          # no existe en el otro reglamento: se crea con los datos del módulo

    for o in pr.get("objetos", []):
        cambiar_objeto(o)
    for a in pr.get("actores", []):
        for q in a.get("equipo") or []:
            cambiar_objeto(q)
        for c in a.get("conjuros") or []:
            if c.get("uuid_ref"):
                n = traducir(c["uuid_ref"])
                c["uuid_ref"] = n["uuid"] if n else None
        a.pop("en_sistema", None)
        a["usar_sistema"] = False
    enriquecer.comparar_con_sistema(pr.get("actores", []), [], ref, juego)
    pr["juego"] = juego
    return pr


def doc_bestiario(ref, a, juego="cronicas"):
    """Ficha del bestiario de `juego` de esta criatura (mismo nombre), o None."""
    e = a.get("en_sistema")
    if not e or f"{juego}-bestiario" not in e.get("pack", "") or "(variante)" in a["datos"]["nombre"]:
        return None        # una variante del módulo tiene cambios propios: se convierte en lugar de copiar el bestiario
    for o in ref.get("actores", []):
        if o["uuid"] == e["uuid"]:
            return o["doc"]
    return None


def texto_ficha(texto, d=None, ca_final=None, nota=None):
    """Texto de una ficha de Aventuras citado en el diario → con la CA y la salvación de Crónicas."""
    def ca(m):
        asc = m.group(3) or m.group(4)
        valor = ca_final if ca_final is not None else (int(asc) if asc else ca_cronicas(m.group(2)))
        return f"{m.group(1)}: {valor}"
    t = re.sub(r"\b(Clase de armadura|CA)\s*:?\s*(-?\d+)\s*(?:\[\s*(\d+)\s*\]|\(\s*(\d+)\s*\))?", ca, texto)
    if d:
        cat = "física" if (d.get("ts_cat") or categoria(d.get("ts_clase"))) == "F" else "mental"
        t = re.sub(r"\b(Salvaci[oó]n|TS|Tiradas? de salvaci[oó]n)\s*:\s*([^;,]+?)(?=\s*[;,]|\s+Moral|$)",
                   lambda m: f"{m.group(1)}: {cat} +{max(1, d.get('dg') or 1)}", t, count=1)
    return t + (f" [{nota}]" if nota else "")


def texto_ficha_aventuras(texto, d):
    """Texto de una ficha de Crónicas citado en el diario → CA descendente [ascendente] y salvación de Aventuras."""
    t = re.sub(r"\b(Clase de armadura|CA)\s*:?\s*(-?\d+)\b(?!\s*\[)", lambda m: f"{m.group(1)}: {19 - int(m.group(2))} [{m.group(2)}]", texto)
    if d:
        sal = f"{'Mag' if d.get('ts_clase') == 'Mago' else 'G'}{d.get('ts_nivel') or 1}"
        t = re.sub(r"\b(Salvaci[oó]n|TS)\s*:\s*(F[ií]sicas?|Mentales?)[^;,]*", lambda m: f"{m.group(1)}: {sal}", t, count=1, flags=re.I)
    return t


def pagina_notas(actores, juego_origen, juego="cronicas"):
    """Página «Conversión a …» para el diario del narrador."""
    from html import escape as esc
    usados = [a for a in actores if a.get("_conversion") == "bestiario"]
    convertidos = [a for a in actores if a.get("_conversion") == "convertida"]
    if juego == "cronicas":
        filas = "".join(f"<tr><td>{esc(a['datos']['nombre'])}</td><td>{a['datos']['ca']} → {efectivos(a, 'cronicas')['ca_asc']}</td>"
                        f"<td>{'física' if efectivos(a, 'cronicas').get('ts_cat') == 'F' else 'mental'} +{max(1, a['datos'].get('dg') or 1)}</td></tr>" for a in convertidos)
        sal = "".join(f"<li>{n} → {c}</li>" for n, c in SALVACIONES)
        return (f"<p>Este módulo se ha construido para <b>Crónicas de la Marca</b> a partir de una aventura de {esc(nombre_juego(juego_origen))}, "
                "siguiendo el apéndice de conversión del reglamento.</p>"
                f"<h2>Criaturas con los valores del bestiario de Crónicas ({len(usados)})</h2>"
                f"<p>{', '.join(esc(a['datos']['nombre']) for a in usados) or '—'}</p>"
                f"<h2>Criaturas convertidas ({len(convertidos)})</h2><p>No están en el bestiario de Crónicas: conservan sus DG y ataques, "
                "la CA es 19 − CA de Aventuras y la salvación es física (guerrero, ladrón, enano, halfling) o mental (elfo, clérigo, druida, mago) "
                "con los DG como bonificador.</p>"
                + (f"<table><tr><th>Criatura</th><th>CA</th><th>Salvación</th></tr>{filas}</table>" if filas else "")
                + f"<h2>Tiradas de salvación del texto</h2><p>Cuando la aventura pida una salvación de Aventuras, usa la característica:</p><ul>{sal}</ul>"
                "<h2>Tiradas de característica</h2><p>Usa un grado de dificultad de 1 y aplica a la tirada cualquier modificador que indique la aventura.</p>"
                "<h2>Aventureros</h2><p>Conservan su nivel con las reglas de su clase en Crónicas (los PG se recalculan con su dado de golpe). "
                "Un enano pasa a enano guerrero, un mediano a mediano ladrón y un elfo a elfo mago o elfo guerrero.</p>")
    filas = "".join(f"<tr><td>{esc(a['datos']['nombre'])}</td><td>{efectivos(a, 'aventuras')['ca_asc']} → {efectivos(a, 'aventuras')['ca']}</td>"
                    f"<td>{'Mag' if efectivos(a, 'aventuras')['ts_clase'] == 'Mago' else 'G'}{efectivos(a, 'aventuras')['ts_nivel']}</td></tr>" for a in convertidos)
    sal = "".join(f"<li>{c} → {n}</li>" for n, c in SALVACIONES)
    return ("<p>Este módulo se ha construido para <b>Aventuras en la Marca del Este</b> a partir de una aventura de Crónicas de la Marca, "
            "aplicando a la inversa el apéndice de conversión.</p>"
            f"<h2>Criaturas con los valores del bestiario de Aventuras ({len(usados)})</h2><p>{', '.join(esc(a['datos']['nombre']) for a in usados) or '—'}</p>"
            f"<h2>Criaturas convertidas ({len(convertidos)})</h2><p>Conservan sus DG y ataques; la CA descendente es 19 − CA de Crónicas y "
            "salvan como guerrero (salvación física) o como mago (mental) del nivel de sus DG.</p>"
            + (f"<table><tr><th>Criatura</th><th>CA</th><th>Salva como</th></tr>{filas}</table>" if filas else "")
            + f"<h2>Tiradas de característica del texto</h2><p>Cuando la aventura pida una tirada de característica, usa la salvación:</p><ul>{sal}</ul>")


# ---------------------------------------------------------------- valores de cada reglamento
CAMPOS = {
    "aventuras": ("ca", "ca_asc", "ba", "ts_clase", "ts_nivel", "salvaciones", "mov_texto", "alineamiento"),
    "cronicas": ("ca", "ba", "ts_cat", "mov_texto", "alineamiento", "tamano", "inteligencia", "tipo"),
}
ALINEAMIENTOS_CRONICAS = ["Legal bueno (LB)", "Neutral bueno (NB)", "Caótico bueno (CB)", "Legal neutral (LN)", "Neutral (N)",
                          "Caótico neutral (CN)", "Legal maligno (LM)", "Neutral maligno (NM)", "Caótico maligno (CM)", "Cualquiera"]


def _vacio(v):
    return v is None or v == "" or (isinstance(v, dict) and not any(x not in (None, "") for x in v.values()))


def efectivos(a, juego):
    """Datos de la ficha con los valores del reglamento `juego`: los del texto si el PDF es de ese reglamento, convertidos si no,
    y encima los que se hayan cambiado a mano en el editor (a["sistemas"][juego]). Devuelve una copia de a["datos"]."""
    d = dict(a["datos"])
    origen = a.get("_origen") or "aventuras"
    dg = max(1, d.get("dg") or 1)
    if juego != origen:
        if juego == "cronicas":
            ec = especie_y_clase(d) if es_aventurero(d) else None
            d["ca_asc"] = d.get("ca_asc") if d.get("ca_asc") is not None else ca_cronicas(d["ca"])
            d["ba"] = dg
            d["ts_cat"] = categoria(ec[1]) if ec else (d.get("ts_cat") if d.get("ts_clase") is None else categoria(d.get("ts_clase")))
            if d.get("mov"):
                d["mov_texto"] = f"{d['mov']} metros"
        else:   # Crónicas → Aventuras: CA descendente y salvaciones de guerrero (físicas) o mago (mentales) del nivel de sus DG
            asc = d.get("ca_asc") if d.get("ca_asc") is not None else 19 - (d.get("ca") or 9)
            d["ca"], d["ca_asc"] = 19 - asc, asc
            d["ts_clase"] = "Mago" if d.get("ts_cat") == "M" else "Guerrero"
            d["ts_nivel"] = dg
            d["ts_texto"] = None          # «Físicas» no vale en Aventuras: se escribe G/M + nivel
            d["ba"] = 0
            if d.get("mov"):
                d["mov_texto"] = f"{d['mov']} m"
    ov = (a.get("sistemas") or {}).get(juego) or {}
    for k in CAMPOS[juego]:
        v = ov.get(k)
        if _vacio(v):
            continue
        if juego == "cronicas" and k == "ca":
            d["ca_asc"] = int(v); d["ca"] = 19 - int(v)
        elif k in ("ca", "ca_asc", "ba", "ts_nivel"):
            try:
                d[k] = int(v)
            except (TypeError, ValueError):
                pass
        elif k == "tamano":
            d["tamano"] = v
        else:
            d[k] = v
    if juego == "aventuras" and (not _vacio(ov.get("ts_clase")) or not _vacio(ov.get("ts_nivel"))):
        d["ts_texto"] = None
    if juego == "aventuras" and not _vacio(ov.get("ca")) and _vacio(ov.get("ca_asc")):
        d["ca_asc"] = 19 - d["ca"]
    if juego == "cronicas" and d.get("ts_cat") not in ("F", "M"):
        d["ts_cat"] = categoria(d.get("ts_clase"))
    return d


def usa_bestiario(a, juego):
    return (((a.get("sistemas") or {}).get(juego) or {}).get("bestiario")) is not False


def resumen_bestiarios(pr, ref):
    """Para el editor: con qué criatura del bestiario de cada reglamento coincide cada ficha (nombre y valores principales)."""
    from . import enriquecer
    if not ref:
        return
    docs = {o["uuid"]: o["doc"] for o in ref.get("actores", [])}
    for juego in ("aventuras", "cronicas"):
        copia = [{"datos": {"nombre": a["datos"]["nombre"]}} for a in pr.get("actores", [])]
        enriquecer.comparar_con_sistema(copia, [], ref, juego)
        for a, c in zip(pr.get("actores", []), copia):
            e = c.get("en_sistema")
            doc = docs.get(e["uuid"]) if e and e.get("pack", "").endswith(f"{juego}-bestiario") else None
            a.setdefault("_bestiario", {})[juego] = None
            if doc:
                s = doc["system"]; hd = s.get("hd") or {}
                a["_bestiario"][juego] = {
                    "nombre": doc["name"], "uuid": e["uuid"],
                    "ca": s["ac"]["value"] if juego == "cronicas" else f"{s['ac']['value']} [{s['ac'].get('alt')}]",
                    "dg": f"{hd.get('count')}d{hd.get('faces')}" + (f"{hd['bonus']:+d}" if hd.get("bonus") else ""), "pg": (s.get("hp") or {}).get("max"),
                    "ba": s.get("ba"), "salvacion": s.get("saveText"), "mov": s.get("movementText"), "al": s.get("alignment")}
