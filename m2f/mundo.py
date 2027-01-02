"""Portada y descripción de la aventura, y mundo de Foundry con la aventura ya cargada.

El mundo usa el sistema La Marca del Este; su nombre es el de la aventura, su descripción la de la aventura y su imagen de fondo
la portada. Se crea a partir del módulo ya escrito: los mismos documentos (actores, objetos, diarios, escenas y tablas) pasan
a ser documentos del mundo, con los enlaces y las rutas de imágenes cambiados."""
import glob, json, os, re, shutil, threading, time
from html import escape as esc

from .foundry import COMPAT, STATS, SYS, nombre_zip

SISTEMA_MINIMO = "0.15.175"      # el primero con todo lo que usan las fichas (efectos añadidos de los ataques)
COLECCION = {"actores": "actors", "objetos": "items", "diarios": "journal", "escenas": "scenes", "tablas": "tables"}


# ---------------------------------------------------------------- portada y descripción
LADO_PORTADA = 4096      # el máximo que admite cualquier tarjeta gráfica como textura


def _origen_portada(assets, pr):
    """Imagen de la que sale la portada (la elegida en el editor o la del Códex), o None si es la primera página del PDF."""
    elegida = pr.get("portada")
    if elegida and elegida != "portada.webp" and os.path.exists(os.path.join(assets, elegida)):
        return os.path.join(assets, elegida)
    if pr.get("codex"):
        try:
            from . import codex
            e = next((x for x in codex.leer_cache().get("entradas", []) if x["slug"] == pr["codex"].get("slug")), None)
            return codex.portada(e) if e else None
        except Exception:  # noqa: BLE001
            pass
    return None


def imagen_portada(assets, pr, progreso=print, lado=LADO_PORTADA):
    """La portada con la resolución que tenga de verdad (sin ampliar)."""
    from PIL import Image
    from .nitidez import pagina_natural
    origen, fuente, im = _origen_portada(assets, pr), pr.get("fuente"), None
    if origen:
        try:
            im = Image.open(origen).convert("RGB")
        except Exception:  # noqa: BLE001
            im = None
    # la del Códex o una extraída suele ser pequeña: si es la misma que una de las primeras páginas del PDF, se saca de allí
    if fuente and os.path.exists(fuente) and (im is None or max(im.size) < lado):
        try:
            import pymupdf
            with pymupdf.open(fuente) as d:
                from .aventuras import primera
                p0 = primera(d) - 1; n = p0 if im is None else next((k for k in range(p0, min(p0 + 3, len(d))) if _parecidas(im, _pagina(d[k], 160))), None)
                if n is not None:
                    p = pagina_natural(d[n], lado); im = p if im is None or p.width > im.width else im
        except Exception as e:  # noqa: BLE001
            progreso(f"  ⚠ no se ha podido sacar la portada del PDF: {e}")
    return im


_CANDADO = threading.Lock()


def portada(carpeta, pr, assets, progreso=print):
    """Ruta (relativa a assets) de la portada: la elegida en el editor, la del Códex o la primera página del PDF, ampliada con nitidez si es pequeña."""
    try:
        import PIL  # noqa: F401
        from . import nitidez
    except ImportError:
        return None
    destino, sello = os.path.join(assets, "portada.webp"), os.path.join(carpeta, ".portada.json")
    with _CANDADO:                                    # al terminar la extracción se prepara en segundo plano: si aún está en ello, se espera
        clave = json.dumps([4] + [[r, os.stat(r).st_mtime_ns, os.stat(r).st_size] if r and os.path.isfile(r) else None for r in (_origen_portada(assets, pr), pr.get("fuente"))])
        try:
            with open(sello, encoding="utf-8") as g:
                if g.read() == f"{clave}|{os.stat(destino).st_size}":
                    return "portada.webp"
        except OSError:
            pass
        im = imagen_portada(assets, pr, progreso)
        if im is None:
            return None
        antes = im.size
        if max(antes) < LADO_PORTADA * 0.8:
            progreso("  mejorando la resolución de la portada (uno o dos minutos, solo la primera vez)…")
        im = nitidez.a_tamano(im, LADO_PORTADA)
        if im.size != antes:
            progreso(f"  portada: de {antes[0]} × {antes[1]} a {im.width} × {im.height} px")
        im.save(destino + ".tmp", "WEBP", quality=91, method=4); os.replace(destino + ".tmp", destino)
        with open(sello, "w", encoding="utf-8") as g:
            g.write(f"{clave}|{os.stat(destino).st_size}")
    return "portada.webp"


def _pagina(pagina, ancho):
    from PIL import Image
    import pymupdf
    z = ancho / pagina.rect.width
    pix = pagina.get_pixmap(matrix=pymupdf.Matrix(z, z), alpha=False)
    return Image.frombytes("RGB", (pix.width, pix.height), pix.samples)


def _parecidas(a, b):
    """¿Son la misma imagen a distinto tamaño? (misma proporción y grises muy correlacionados)"""
    import numpy as np
    if abs(a.width / a.height - b.width / b.height) > 0.06 * (a.width / a.height):
        return False
    x, y = (np.asarray(i.convert("L").resize((32, 44)), dtype=float).ravel() for i in (a, b))
    return x.std() > 1 and y.std() > 1 and float(np.corrcoef(x, y)[0, 1]) > 0.9


def color_borde(im):
    """Color medio del borde de una imagen, oscurecido: rodea la portada en la escena sin que se note el corte."""
    p = im.convert("RGB").resize((24, 24)); l = [p.getpixel((x, y)) for x in range(24) for y in range(24) if x in (0, 23) or y in (0, 23)]
    return "#%02x%02x%02x" % tuple(round(sum(c[k] for c in l) / len(l) * 0.55) for k in range(3))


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
LEEME = """{titulo}: mundo para Foundry VTT

QUÉ ES: un mundo (no un módulo) con la aventura ya cargada. Vale para Foundry 13 y 14.

ANTES: instala en Foundry el sistema «La Marca del Este» ({sistema} o posterior). Pestaña «Sistemas» > «Instalar sistema» > «URL del manifiesto»:
https://github.com/elfonochasis/foundryvtt_marcadeleste/releases/latest/download/system.json
Sin el sistema, el mundo sale en la lista pero no se puede abrir.

INSTALARLO:
1. Cierra Foundry.
2. Descomprime este archivo en cualquier sitio. Dentro está la carpeta «{id}».
3. Copia ESA carpeta en la carpeta «worlds» de los datos de Foundry (no en «modules»). En Windows suele ser:
   %LOCALAPPDATA%\\FoundryVTT\\Data\\worlds
   Tiene que quedar:  worlds\\{id}\\world.json
   Si queda  worlds\\otra-carpeta\\{id}\\world.json  (pasa con «Extraer todo» de Windows), Foundry no lo ve: saca la carpeta un nivel.
4. No cambies el nombre de la carpeta: si no coincide con el identificador del mundo, Foundry lo descarta.
5. Abre Foundry: está en la pestaña «Mundos».

LA PRIMERA VEZ: Foundry 14 avisa de que va a migrar el mundo; acepta. Se entra como «Gamemaster», sin contraseña.
"""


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
    carpetas, cuenta, escenas = [], {}, []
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
                doc["navigation"] = True; escenas.append(doc)
            with open(os.path.join(destino, "src", "data", col, os.path.basename(f)), "w", encoding="utf-8") as g:
                json.dump(doc, g, ensure_ascii=False)
            cuenta[col] = cuenta.get(col, 0) + 1
    if carpetas:
        os.makedirs(os.path.join(destino, "src", "data", "folders"), exist_ok=True)
        for c in carpetas:
            with open(os.path.join(destino, "src", "data", "folders", f"{c['_id']}.json"), "w", encoding="utf-8") as g:
                json.dump(c, g, ensure_ascii=False)
    # la escena con la que se abre el mundo: la portada o, sin ella, la primera
    if escenas:
        ini = next((d for d in escenas if (d["flags"].get("marca2foundry") or {}).get("inicial")), escenas[0]); ini["active"] = True
        ruta = next(f for f in glob.glob(os.path.join(destino, "src", "data", "scenes", "*.json")) if f.endswith(f".{ini['_id']}.json"))
        with open(ruta, "w", encoding="utf-8") as g:
            json.dump(ini, g, ensure_ascii=False)
    # No se escribe ningún usuario: Foundry crea «Gamemaster» sin contraseña al abrir un mundo que no tiene director de juego. Uno escrito aquí
    # con la contraseña vacía no podría entrar, porque Foundry guarda cifrada hasta la contraseña vacía y no coincidiría.
    s = (ref or {}).get("sistema") or {}
    fondo = f"worlds/{wid}/assets/portada.webp" if os.path.exists(os.path.join(destino, "assets", "portada.webp")) else None
    mundo = {"id": wid, "title": pr["titulo"], "description": html_descripcion(descripcion(pr), pr) or manifest.get("description", ""),
             "system": SYS, "systemVersion": s.get("version") or "0.15.0", "coreVersion": STATS["coreVersion"],
             "compatibility": COMPAT, "authors": manifest.get("authors", []),
             "background": fondo, "joinTheme": "default", "nextSession": None, "resetKeys": False, "safeMode": False, "version": manifest.get("version", "1.0.0"),
             "flags": {"marca2foundry": {"juego": (manifest.get("flags") or {}).get("marca2foundry", {}).get("juego"), "modulo": mid,
                                         "creado": time.strftime("%Y-%m-%d %H:%M")}}}
    from .foundry import estilos, guion
    mundo["styles"] = [estilos(destino)]; mundo["esmodules"] = [guion(destino)]
    with open(os.path.join(destino, "world.json"), "w", encoding="utf-8") as g:
        json.dump(mundo, g, ensure_ascii=False, indent=2)
    progreso(f"Mundo «{wid}»: " + ", ".join(f"{n} {k}" for k, n in cuenta.items()) + (", con portada de fondo" if fondo else ""))
    zip_ruta = None
    if compilar_datos:
        compilar(destino, raiz, os.path.join("src", "data"), "data")
        if zip_final:
            zip_ruta = empaquetar(destino, nombre_zip(destino), LEEME.format(titulo=pr["titulo"], id=wid, sistema=mundo["systemVersion"]))
    return destino, zip_ruta


def aviso_sistema(data):
    """Lo que dirá Foundry al abrir el mundo o activar el módulo si falta el sistema o es viejo. «» si está bien."""
    if data == "auto":
        from .construir import carpeta_foundry
        data = carpeta_foundry() or ""
    data = os.path.normpath(data); data = os.path.dirname(data) if os.path.basename(data) in ("worlds", "modules") else data
    try:
        with open(os.path.join(data, "systems", SYS, "system.json"), encoding="utf-8") as f:
            v = str(json.load(f).get("version") or "")
    except (OSError, ValueError):
        return "En este Foundry no está el sistema «La Marca del Este»: instálalo desde la pestaña «Sistemas» o no podrás abrir la aventura."
    n = lambda t: [int(x) for x in re.findall(r"\d+", t)[:3]]
    return f"El sistema «La Marca del Este» de este Foundry es el {v}: actualízalo al {SISTEMA_MINIMO} o posterior." if v and n(v) < n(SISTEMA_MINIMO) else ""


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
    final = os.path.join(base, wid); copias = os.path.join(os.path.dirname(os.path.normpath(base)), "marca2foundry-copias")
    # Las copias van fuera de «worlds»: allí Foundry las rechaza («Invalid world») porque la carpeta no se llama como el mundo. Las de antes se llevan también.
    for vieja in glob.glob(glob.escape(final) + "-copia-[0-9]*-[0-9]*"):
        try:
            os.makedirs(copias, exist_ok=True); os.rename(vieja, os.path.join(copias, os.path.basename(vieja)))
        except OSError:
            pass
    if os.path.exists(final):
        # un mundo ya jugado no se pisa: se guarda una copia
        copia = os.path.join(copias, wid + time.strftime("-copia-%Y%m%d-%H%M%S"))
        try:
            os.makedirs(copias, exist_ok=True); os.rename(final, copia)
        except OSError as e:
            raise RuntimeError(f"No se puede sustituir el mundo «{wid}»: Foundry lo tiene abierto. Cierra Foundry e inténtalo otra vez. No se ha cambiado nada.") from e
    from .almacen import reemplazar_carpeta
    return reemplazar_carpeta(destino, final)
