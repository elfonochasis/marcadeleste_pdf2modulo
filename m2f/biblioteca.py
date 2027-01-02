"""Biblioteca: un único módulo con todas las aventuras convertidas.

Cada vez que se construye el módulo de una aventura, se copia (o se sustituye, si ya estaba) dentro de la biblioteca: sus
actores, objetos, diarios, escenas, tablas y su documento de aventura van a los compendios comunes, cada aventura en su carpeta,
con los enlaces y las imágenes cambiados. La biblioteca sube de versión en cada cambio, así que Foundry la puede actualizar.
Hay una biblioteca para Aventuras en la Marca del Este y otra para Crónicas de la Marca."""
import glob, json, os, re, shutil, time
from html import escape as esc

from .almacen import DatoInvalido
from .foundry import COMPAT, mkid, SISTEMA_MINIMO, STATS, SYS

CARPETA = os.path.join(os.path.expanduser("~"), ".marca2foundry", "biblioteca")
AJUSTES = os.path.join(os.path.expanduser("~"), ".marca2foundry", "ajustes.json")
PACKS = {"aventura": ("Adventure", "Aventuras"), "diarios": ("JournalEntry", "Diarios"), "actores": ("Actor", "PNJ y criaturas"),
         "objetos": ("Item", "Objetos"), "escenas": ("Scene", "Escenas"), "tablas": ("RollTable", "Tablas")}
TITULO = {"aventuras": "La Marca del Este: biblioteca de aventuras", "cronicas": "Crónicas de la Marca: biblioteca de aventuras"}


def ajustes():
    try:
        with open(AJUSTES, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


def guardar_ajustes(cambios):
    from .almacen import escribir, CANDADO
    with CANDADO:
        a = {**ajustes(), **cambios}
        os.makedirs(os.path.dirname(AJUSTES), exist_ok=True); escribir(AJUSTES, a, indent=1)
    return a


def automatica():
    """¿Se añade cada módulo construido a la biblioteca? (sí, salvo que se desactive)."""
    return ajustes().get("biblioteca_automatica", True)


def id_biblioteca(juego):
    return "marca-biblioteca" + ("-cronicas" if juego == "cronicas" else "")


def carpeta(juego):
    return os.path.join(CARPETA, id_biblioteca(juego))


def indice(juego):
    try:
        with open(os.path.join(carpeta(juego), "indice.json"), encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return {"aventuras": {}, "version": "1.0.0"}


def _version_siguiente(v):
    p = [int(x) for x in re.findall(r"\d+", v or "1.0.0")[:3]] + [0, 0, 0]
    return f"{p[0]}.{p[1]}.{p[2] + 1}"


def _cambiar(texto, mid, bid):
    texto = texto.replace(f"modules/{mid}/assets/", f"modules/{bid}/assets/{mid}/")
    return texto.replace(f"Compendium.{mid}.", f"Compendium.{bid}.")


def anadir(modulo, manifest, pr=None, progreso=print, compilar_ya=True):
    """Añade (o actualiza) el módulo de una aventura en la biblioteca de su reglamento."""
    mid = manifest["id"]
    juego = (manifest.get("flags") or {}).get("marca2foundry", {}).get("juego") or "aventuras"
    bid = id_biblioteca(juego)
    base = carpeta(juego)
    _quitar_archivos(base, mid)
    titulo = manifest["title"]
    n = 0
    for pack, (tipo, _) in PACKS.items():
        d = os.path.join(modulo, "src", "packs", pack)
        if not os.path.isdir(d):
            continue
        dest = os.path.join(base, "src", "packs", pack, mid)
        os.makedirs(dest, exist_ok=True)
        # cada aventura en su carpeta dentro del compendio (los documentos de aventura no admiten carpetas en su compendio)
        fid = mkid(bid, mid, pack, "carpeta")
        if pack != "aventura" and not glob.glob(os.path.join(glob.escape(d), f"*.{mkid(mid, pack, 'raiz')}.carpeta.json")):      # los módulos nuevos ya traen su carpeta
            with open(os.path.join(dest, f"_carpeta.{fid}.json"), "w", encoding="utf-8") as g:
                json.dump({"_id": fid, "name": titulo, "type": tipo, "folder": None, "sorting": "a", "sort": 0, "color": "#8a2a22",
                           "description": "", "flags": {"marca2foundry": {"aventura": mid}}, "_stats": STATS, "_key": f"!folders!{fid}"}, g, ensure_ascii=False)
        for f in glob.glob(os.path.join(d, "*.json")):
            doc = json.loads(_cambiar(open(f, encoding="utf-8").read(), mid, bid))
            if pack != "aventura" and not doc.get("folder"):
                doc["folder"] = fid
            with open(os.path.join(dest, os.path.basename(f)), "w", encoding="utf-8") as g:
                json.dump(doc, g, ensure_ascii=False)
            n += 1
    if os.path.isdir(os.path.join(modulo, "assets")):
        shutil.copytree(os.path.join(modulo, "assets"), os.path.join(base, "assets", mid))
    ind = indice(juego)
    previo = ind["aventuras"].get(mid, {})
    ind["aventuras"][mid] = {"titulo": titulo, "fecha": time.strftime("%Y-%m-%d %H:%M"), "documentos": n,
                             "veces": previo.get("veces", 0) + 1, "codex": (manifest.get("flags") or {}).get("marca2foundry", {}).get("codex"),
                             "portada": next((m["url"].replace(f"modules/{mid}/assets/", f"modules/{bid}/assets/{mid}/") for m in manifest.get("media", [])
                                              if m.get("type") == "cover"), None),
                             "proyecto": (pr or {}).get("_carpeta")}
    _escribir(base, juego, ind)
    progreso(f"Biblioteca «{bid}» {ind['version']}: {'actualizada' if previo else 'añadida'} «{titulo}» ({len(ind['aventuras'])} aventuras)")
    if compilar_ya:
        compilar_biblioteca(juego)
    return ind


def quitar(juego, mid):
    base = carpeta(juego)
    _quitar_archivos(base, mid)
    ind = indice(juego)
    ind["aventuras"].pop(mid, None)
    _escribir(base, juego, ind)
    compilar_biblioteca(juego)
    return ind


def _quitar_archivos(base, mid):
    if not re.fullmatch(r"[a-z0-9][a-z0-9_\-]*", mid or ""):      # el id forma la ruta que se borra
        raise DatoInvalido(f"«{mid}» no es el id de una aventura")
    for pack in PACKS:
        shutil.rmtree(os.path.join(base, "src", "packs", pack, mid), ignore_errors=True)
    shutil.rmtree(os.path.join(base, "assets", mid), ignore_errors=True)


def _escribir(base, juego, ind):
    bid = id_biblioteca(juego)
    ind["version"] = _version_siguiente(ind.get("version"))
    os.makedirs(base, exist_ok=True)
    from .almacen import escribir
    escribir(os.path.join(base, "indice.json"), ind, indent=1)
    packs, usados = [], []
    for pack, (tipo, etiqueta) in PACKS.items():
        d = os.path.join(base, "src", "packs", pack)
        if os.path.isdir(d) and any(os.listdir(d)):
            packs.append({"name": pack, "label": etiqueta, "type": tipo, "path": f"packs/{pack}", "system": SYS,
                          "ownership": {"PLAYER": "NONE", "ASSISTANT": "OWNER"}})
            usados.append(pack)
    lista = "".join(f"<li>{esc(a['titulo'])}</li>" for a in sorted(ind["aventuras"].values(), key=lambda a: a["titulo"]))
    manifest = {"id": bid, "title": TITULO.get(juego, TITULO["aventuras"]),
                "description": f"<p>Todas las aventuras convertidas con marca2foundry, cada una en su carpeta de cada compendio "
                               f"(o completa desde el compendio «Aventuras»).</p><ul>{lista}</ul>",
                "version": ind["version"], "authors": [{"name": "marca2foundry"}], "compatibility": COMPAT,
                "relationships": {"systems": [{"id": SYS, "type": "system", "compatibility": {"minimum": SISTEMA_MINIMO}}]},
                "packs": packs, "packFolders": [{"name": TITULO.get(juego, TITULO["aventuras"]), "sorting": "m", "color": "#8a2a22", "packs": usados}],
                "flags": {"marca2foundry": {"juego": juego, "biblioteca": True}}}
    portadas = [a["portada"] for a in ind["aventuras"].values() if a.get("portada")]
    if portadas:
        manifest["media"] = [{"type": "cover", "url": portadas[0]}]
    from .foundry import estilos, guion
    manifest["styles"] = [estilos(base)]; manifest["esmodules"] = [guion(base)]
    with open(os.path.join(base, "module.json"), "w", encoding="utf-8") as f:
        json.dump(manifest, f, ensure_ascii=False, indent=2)


def compilar_biblioteca(juego, zip_final=True):
    from .foundry import compilar, empaquetar
    from .construir import RAIZ
    base = carpeta(juego)
    if not os.path.exists(os.path.join(base, "module.json")):
        return None
    compilar(base, RAIZ)
    return empaquetar(base, base + ".zip") if zip_final else None


def estado():
    out = []
    for juego in ("aventuras", "cronicas"):
        ind = indice(juego)
        base = carpeta(juego)
        out.append({"juego": juego, "id": id_biblioteca(juego), "titulo": TITULO[juego], "version": ind.get("version") if ind["aventuras"] else None,
                    "aventuras": [{"id": k, **v} for k, v in sorted(ind["aventuras"].items(), key=lambda x: x[1]["titulo"])],
                    "zip": os.path.exists(base + ".zip"), "carpeta": base})
    return {"bibliotecas": out, "automatica": automatica()}


def instalar(juego, data):
    from .construir import instalar_modulo
    return instalar_modulo(carpeta(juego), data)
