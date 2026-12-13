"""Portada y descripción de la aventura, y mundo de Foundry con la aventura ya cargada.

El mundo usa el sistema La Marca del Este; su nombre es el de la aventura, su descripción la de la aventura y su imagen de fondo
la portada. Se crea a partir del módulo ya escrito: los mismos documentos (actores, objetos, diarios, escenas y tablas) pasan
a ser documentos del mundo, con los enlaces y las rutas de imágenes cambiados."""
import copy, glob, json, os, re, shutil, time
from html import escape as esc

from .foundry import mkid, STATS, SYS

COLECCION = {"actores": "actors", "objetos": "items", "diarios": "journal", "escenas": "scenes", "tablas": "tables"}


# ---------------------------------------------------------------- portada y descripción
def portada(carpeta, pr, assets, progreso=print):
    """Ruta (relativa a assets) de la portada: la elegida en el editor, la del Códex o la primera página del PDF."""
    try:
        from PIL import Image
    except ImportError:
        return None
    destino = os.path.join(assets, "portada.webp")
    elegida = pr.get("portada")
    origen = None
    if elegida and os.path.exists(os.path.join(assets, elegida)):
        origen = os.path.join(assets, elegida)
    elif pr.get("codex"):
        try:
            from . import codex
            e = next((x for x in codex.leer_cache().get("entradas", []) if x["slug"] == pr["codex"].get("slug")), None)
            origen = codex.portada(e) if e else None
        except Exception:  # noqa: BLE001
            origen = None
    if origen:
        try:
            im = Image.open(origen).convert("RGB")
            im.thumbnail((1600, 1600))
            im.save(destino, "WEBP", quality=85)
            return "portada.webp"
        except Exception:  # noqa: BLE001
            pass
    if os.path.exists(destino) and not elegida and pr.get("_portada_de") == "pdf":
        return "portada.webp"
    fuente = pr.get("fuente")
    if fuente and os.path.exists(fuente):
        try:
            import pymupdf
            with pymupdf.open(fuente) as d:
                pix = d[0].get_pixmap(dpi=110)
                im = Image.frombytes("RGB", (pix.width, pix.height), pix.samples)
                im.save(destino, "WEBP", quality=85)
            pr["_portada_de"] = "pdf"
            return "portada.webp"
        except Exception as e:  # noqa: BLE001
            progreso(f"  ⚠ no se ha podido sacar la portada del PDF: {e}")
    return None


def descripcion(pr):
    """Texto de presentación: el escrito en el editor, el resumen del Códex o el primer párrafo largo de la aventura."""
    if (pr.get("descripcion") or "").strip():
        return pr["descripcion"].strip()
    c = pr.get("codex") or {}
    if c.get("resumen"):
        return c["resumen"]
    try:
        from . import codex
        e = next((x for x in codex.leer_cache().get("entradas", []) if x["slug"] == c.get("slug")), None) if c else None
        if e and (e.get("resumen") or e.get("texto")):
            return (e.get("resumen") or "") + ("\n\n" + e["texto"] if e.get("texto") and len(e.get("resumen") or "") < 200 else "")
    except Exception:  # noqa: BLE001
        pass
    return next((re.sub(r"<[^>]+>", "", b["html"]) for pg in pr.get("diario", []) for b in pg["bloques"]
                 if b["t"] in ("p", "leer") and len(b.get("html", "")) > 120), "")[:900]


def html_descripcion(texto, pr=None):
    pars = [f"<p>{esc(p.strip())}</p>" for p in re.split(r"\n\s*\n", texto or "") if p.strip()]
    c = (pr or {}).get("codex") or {}
    if c.get("url"):
        pars.append(f"<p><em>Del <a href=\"{esc(c['url'])}\">Códex de la Marca</a>.</em></p>")
    return "".join(pars)


# ---------------------------------------------------------------- mundo
def _cambiar(texto, mid, wid):
    texto = texto.replace(f"modules/{mid}/", f"worlds/{wid}/")
    # enlaces a los compendios del módulo → documentos del mundo
    return re.sub(rf"Compendium\.{re.escape(mid)}\.[\w-]+\.((?:Actor|Item|JournalEntry|Scene|RollTable|Adventure))\.", r"\1.", texto)


def crear(modulo, manifest, pr, ref=None, progreso=print, compilar_datos=True, zip_final=True, raiz=None):
    """Mundo de Foundry a partir de un módulo escrito (con src/packs). Devuelve (carpeta, zip)."""
    from .foundry import compilar, empaquetar
    mid = manifest["id"]
    wid = mid
    destino = os.path.join(os.path.dirname(os.path.abspath(modulo)), "mundo", wid)   # la carpeta de un mundo se llama como su id
    if os.path.exists(destino):
        shutil.rmtree(destino)
    os.makedirs(os.path.join(destino, "src", "data"))
    if os.path.isdir(os.path.join(modulo, "assets")):
        shutil.copytree(os.path.join(modulo, "assets"), os.path.join(destino, "assets"))
    carpetas, cuenta = [], {}
    primera_escena = None
    for pack, col in COLECCION.items():
        d = os.path.join(modulo, "src", "packs", pack)
        if not os.path.isdir(d):
            continue
        os.makedirs(os.path.join(destino, "src", "data", col), exist_ok=True)
        for f in sorted(glob.glob(os.path.join(d, "**", "*.json"), recursive=True)):
            texto = _cambiar(open(f, encoding="utf-8").read(), mid, wid)
            doc = json.loads(texto)
            if doc.get("_key", "").startswith("!folders!"):
                carpetas.append(doc); continue
            if pack == "escenas":
                doc["navigation"] = True
                if primera_escena is None:
                    primera_escena = doc["_id"]; doc["active"] = True
            # en un mundo, los documentos los ve el director de juego; los jugadores, lo que se les muestre
            doc["ownership"] = {"default": 0}
            with open(os.path.join(destino, "src", "data", col, os.path.basename(f)), "w", encoding="utf-8") as g:
                json.dump(doc, g, ensure_ascii=False)
            cuenta[col] = cuenta.get(col, 0) + 1
    if carpetas:
        os.makedirs(os.path.join(destino, "src", "data", "folders"), exist_ok=True)
        for c in carpetas:
            with open(os.path.join(destino, "src", "data", "folders", f"{c['_id']}.json"), "w", encoding="utf-8") as g:
                json.dump(c, g, ensure_ascii=False)
    # el director de juego (Foundry pide una contraseña al entrar si se le pone una)
    gm = mkid(wid, "usuario", "gm")
    os.makedirs(os.path.join(destino, "src", "data", "users"), exist_ok=True)
    with open(os.path.join(destino, "src", "data", "users", "gamemaster.json"), "w", encoding="utf-8") as g:
        json.dump({"_id": gm, "name": "Gamemaster", "role": 4, "password": "", "passwordSalt": "", "avatar": None, "character": None,
                   "color": "#8a2a22", "pronouns": "", "hotbar": {}, "permissions": {}, "flags": {}, "_stats": STATS, "_key": f"!users!{gm}"}, g)
    s = (ref or {}).get("sistema") or {}
    fondo = f"worlds/{wid}/assets/portada.webp" if os.path.exists(os.path.join(destino, "assets", "portada.webp")) else None
    mundo = {"id": wid, "title": pr["titulo"], "description": html_descripcion(descripcion(pr), pr) or manifest.get("description", ""),
             "system": SYS, "systemVersion": s.get("version") or "0.15.0", "coreVersion": "13.341",
             "compatibility": {"minimum": "13", "verified": "14"}, "authors": manifest.get("authors", []),
             "background": fondo, "joinTheme": "default", "nextSession": None, "resetKeys": False, "safeMode": False, "version": manifest.get("version", "1.0.0"),
             "flags": {"marca2foundry": {"juego": (manifest.get("flags") or {}).get("marca2foundry", {}).get("juego"), "modulo": mid,
                                         "creado": time.strftime("%Y-%m-%d %H:%M")}}}
    with open(os.path.join(destino, "world.json"), "w", encoding="utf-8") as g:
        json.dump(mundo, g, ensure_ascii=False, indent=2)
    progreso(f"Mundo «{wid}»: " + ", ".join(f"{n} {k}" for k, n in cuenta.items()) + (", con portada de fondo" if fondo else ""))
    zip_ruta = None
    if compilar_datos:
        compilar(destino, raiz, os.path.join("src", "data"), "data")
        if zip_final:
            zip_ruta = empaquetar(destino, destino + ".zip")
    return destino, zip_ruta


def instalar(destino, data):
    """Copia el mundo (sin las fuentes) a Data/worlds/<id>."""
    from .construir import carpeta_foundry
    if data == "auto":
        data = carpeta_foundry()
        if not data:
            raise RuntimeError("No encuentro la carpeta de datos de Foundry; indícala (la carpeta Data).")
    base = data if os.path.basename(os.path.normpath(data)) == "worlds" else os.path.join(data, "worlds")
    if not os.path.isdir(base):
        raise RuntimeError(f"{base} no existe. Indica la carpeta Data de Foundry (la que contiene «worlds»).")
    wid = json.load(open(os.path.join(destino, "world.json"), encoding="utf-8"))["id"]
    final = os.path.join(base, wid)
    if os.path.exists(final):
        # un mundo ya jugado no se pisa: se guarda una copia
        copia = final + time.strftime("-copia-%Y%m%d-%H%M%S")
        shutil.move(final, copia)
    shutil.copytree(destino, final, ignore=shutil.ignore_patterns("src"))
    return final
