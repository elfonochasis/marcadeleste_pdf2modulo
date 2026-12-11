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
    return juego or pr.get("construir_para") or pr.get("juego") or "aventuras"


def preparar(pr, ref, juego):
    """Copia del proyecto lista para construir en `juego`: enlaces a los compendios de ese reglamento, id y título propios."""
    from . import enriquecer
    pr = copy.deepcopy(pr)
    origen = pr.get("juego") or "aventuras"
    pr["juego_origen"] = origen
    if juego == "cronicas":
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


def doc_bestiario(ref, a):
    """Ficha del bestiario de Crónicas de esta criatura (mismo nombre), o None."""
    e = a.get("en_sistema")
    if not e or "cronicas-bestiario" not in e.get("pack", "") or "(variante)" in a["datos"]["nombre"]:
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


def pagina_notas(actores, juego_origen):
    """Página «Conversión a Crónicas» para el diario del narrador."""
    from html import escape as esc
    usados = [a for a in actores if a.get("_cronicas") == "bestiario"]
    convertidos = [a for a in actores if a.get("_cronicas") == "convertida"]
    filas = "".join(f"<tr><td>{esc(a['datos']['nombre'])}</td><td>{a['datos']['ca']} → {a['datos'].get('ca_asc')}</td>"
                    f"<td>{'física' if a['datos'].get('ts_cat') == 'F' else 'mental'} +{max(1, a['datos'].get('dg') or 1)}</td></tr>" for a in convertidos)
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
