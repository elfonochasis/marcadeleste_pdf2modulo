"""Sincronización con el sistema «La Marca del Este» (github.com/elfonochasis/foundryvtt_marcadeleste).

- Descarga el repositorio (git o zip) y genera la referencia: objetos, conjuros, criaturas, clases, rasgos, tablas y diarios
  de los compendios del sistema, para enlazar y copiar lo que ya existe.
- Guarda una «huella» del formato de cada tipo de documento (sus campos). Si el sistema cambia el formato, se avisa de los
  campos nuevos o quitados y las fichas se generan a partir de una plantilla real del sistema, de modo que los campos nuevos
  llevan su valor por defecto.
- Comprueba, como mucho una vez al día, si hay una versión nueva del sistema y regenera la referencia.
"""
import copy, glob, io, json, os, shutil, subprocess, tempfile, time, urllib.request, zipfile

REPO = "elfonochasis/foundryvtt_marcadeleste"
RAMA = "main"
import sys
RAIZ = getattr(sys, "_MEIPASS", os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
USUARIO = os.path.join(os.path.expanduser("~"), ".marca2foundry")
REF_PAQUETE = os.path.join(RAIZ, "data", "referencia.json")
REF_USUARIO = os.path.join(USUARIO, "referencia.json")
# packs cuyo documento completo se guarda (para copiarlo dentro del módulo); del resto basta el índice para enlazar
COMPLETOS = ("armas", "armaduras", "equipo", "objetos-magicos", "conjuros")
JUEGOS = ("aventuras", "cronicas")


def _version_tupla(v):
    out = []
    for x in str(v).split("."):
        try:
            out.append(int("".join(c for c in x if c.isdigit()) or 0))
        except ValueError:
            out.append(0)
    return tuple(out)


def ruta_referencia():
    """La referencia más reciente: la del usuario (sincronizada) o la que viene con la herramienta."""
    cands = [r for r in (REF_USUARIO, REF_PAQUETE) if os.path.exists(r)]
    if not cands:
        return None
    def ver(r):
        try:
            with open(r, encoding="utf-8") as f:
                cab = f.read(400)
            i = cab.find('"version":"')
            return _version_tupla(cab[i + 11: cab.find('"', i + 11)]) if i >= 0 else (0,)
        except OSError:
            return (0,)
    return max(cands, key=ver)


def cargar_referencia():
    r = ruta_referencia()
    if not r:
        return {}
    with open(r, encoding="utf-8") as f:
        return json.load(f)


# ---------------------------------------------------------------- descarga
def descargar_repo(destino, progreso=print):
    """Clona (git) o descarga en zip el repositorio del sistema en `destino`."""
    if os.path.exists(destino):
        shutil.rmtree(destino)
    os.makedirs(os.path.dirname(destino), exist_ok=True)
    if shutil.which("git"):
        r = subprocess.run(["git", "clone", "--depth", "1", "-q", f"https://github.com/{REPO}.git", destino], capture_output=True, text=True, encoding="utf-8", errors="replace")
        if r.returncode == 0:
            return destino
        progreso(f"  git clone ha fallado ({r.stderr.strip()[:120]}); pruebo con el zip")
    url = f"https://codeload.github.com/{REPO}/zip/refs/heads/{RAMA}"
    with urllib.request.urlopen(url, timeout=120) as resp:
        datos = resp.read()
    with zipfile.ZipFile(io.BytesIO(datos)) as z, tempfile.TemporaryDirectory() as td:
        z.extractall(td)
        sub = next(os.path.join(td, d) for d in os.listdir(td) if os.path.isdir(os.path.join(td, d)))
        shutil.copytree(sub, destino)
    return destino


def version_remota(timeout=8):
    url = f"https://raw.githubusercontent.com/{REPO}/{RAMA}/system.json"
    with urllib.request.urlopen(url, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8")).get("version")


# ---------------------------------------------------------------- referencia
def _limpia(d):
    d = dict(d)
    for k in ("_key", "_stats", "folder", "sort", "ownership", "flags"):
        d.pop(k, None)
    d.setdefault("items", []); d.setdefault("effects", [])
    for it in d.get("items", []):
        for k in ("_key", "_stats", "folder", "ownership"):
            it.pop(k, None)
    return d


def _claves(d, pref=""):
    out = set()
    for k, v in (d or {}).items():
        out.add(pref + k)
        if isinstance(v, dict) and k not in ("saves", "abilities"):
            out |= _claves(v, pref + k + ".")
    return out


def generar_referencia(repo, destino=REF_USUARIO, progreso=print):
    sysj = json.load(open(os.path.join(repo, "system.json"), encoding="utf-8"))
    src = os.path.join(repo, "src", "packs")
    ref = {"sistema": {"id": sysj["id"], "version": sysj["version"], "fecha": time.strftime("%Y-%m-%d")},
           "objetos": [], "indice": [], "clases": {}, "plantillas": {}, "formato": {}}
    for pack in sorted(os.listdir(src)):
        juego = pack.split("-")[0]
        if juego not in JUEGOS:
            continue
        resto = pack[len(juego) + 1:].replace("suplemento-", "")
        for f in sorted(glob.glob(os.path.join(src, pack, "*.json"))):
            try:
                doc = json.load(open(f, encoding="utf-8"))
            except (OSError, json.JSONDecodeError):
                continue
            if doc.get("_key", "").startswith("!folders") or "name" not in doc:
                continue
            clave = doc.get("_key", "")
            pref = clave.split("!")[1] if clave.count("!") >= 2 else ""
            tipo = {"actors": "Actor", "items": "Item", "journal": "JournalEntry", "tables": "RollTable", "scenes": "Scene", "macros": "Macro"}.get(pref)
            if not tipo:
                tipo = "Actor" if "bestiario" in pack else "Item"
            uuid = f"Compendium.{sysj['id']}.{pack}.{tipo}.{doc['_id']}"
            dtipo = doc.get("type", tipo)
            e = {"juego": juego, "pack": pack, "uuid": uuid, "name": doc["name"], "type": dtipo, "doc_type": tipo}
            if dtipo == "spell":
                e["level"] = doc["system"].get("level")
            ref["indice"].append(e)
            if tipo in ("Actor", "Item") and "system" in doc:
                k = f"{tipo}.{dtipo}"
                cl = _claves(doc["system"])
                # plantilla: el documento de ese tipo con más campos
                if k not in ref["plantillas"] or len(cl) > len(_claves(ref["plantillas"][k])):
                    ref["plantillas"][k] = doc["system"]
                ref["formato"].setdefault(k, set()).update(cl)
            if resto in COMPLETOS and tipo == "Item":
                ref["objetos"].append({"juego": juego, "pack": pack, "uuid": uuid, "doc": _limpia(doc)})
            elif resto == "bestiario" and tipo == "Actor" and "system" in doc:
                # fichas completas del bestiario: en Crónicas se usan sus valores para las criaturas que ya existen
                ref.setdefault("actores", []).append({"juego": juego, "pack": pack, "uuid": uuid, "doc": _limpia(doc)})
        if resto == "clases":
            for f in glob.glob(os.path.join(src, pack, "*.json")):
                doc = json.load(open(f, encoding="utf-8"))
                prog = (doc.get("system") or {}).get("progression") or []
                sv = {str(r["level"]): r.get("saves") for r in prog if r.get("saves")}
                if sv:
                    ref["clases"].setdefault(juego, {})[doc["name"]] = sv
    ref["formato"] = {k: sorted(v) for k, v in ref["formato"].items()}
    os.makedirs(os.path.dirname(destino), exist_ok=True)
    tmp = destino + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(ref, f, ensure_ascii=False, separators=(",", ":"))
    os.replace(tmp, destino)
    progreso(f"  referencia del sistema {sysj['version']}: {len(ref['indice'])} entradas, {len(ref['objetos'])} objetos y conjuros completos, "
             f"{len(ref.get('actores', []))} criaturas de los bestiarios")
    return ref


def comparar_formato(viejo, nuevo):
    """Campos añadidos o quitados por tipo de documento entre dos referencias."""
    cambios = {}
    fv, fn = (viejo or {}).get("formato", {}), (nuevo or {}).get("formato", {})
    for k in sorted(set(fv) | set(fn)):
        a, b = set(fv.get(k, [])), set(fn.get(k, []))
        if a != b and fv:
            cambios[k] = {"nuevos": sorted(b - a), "quitados": sorted(a - b)}
    return cambios


def actualizar(forzar=False, progreso=print):
    """Descarga el sistema y regenera la referencia si hay versión nueva (o si se fuerza). Devuelve (actualizado, cambios_de_formato)."""
    vieja = cargar_referencia()
    v_local = (vieja.get("sistema") or {}).get("version", "0")
    try:
        v_remota = version_remota()
    except Exception as e:  # noqa: BLE001
        progreso(f"  no se puede consultar la versión del sistema en GitHub ({e})")
        return False, {}
    _marca_comprobacion()
    if not forzar and _version_tupla(v_remota) <= _version_tupla(v_local):
        progreso(f"  la referencia ya está al día (sistema {v_local})")
        return False, {}
    progreso(f"  descargando el sistema {v_remota} (la referencia es de la {v_local})…")
    repo = descargar_repo(os.path.join(USUARIO, "sistema"), progreso)
    nueva = generar_referencia(repo, REF_USUARIO, progreso)
    cambios = comparar_formato(vieja, nueva)
    for k, c in cambios.items():
        progreso(f"  ⚠ el formato de {k} ha cambiado: nuevos {c['nuevos'] or '—'}; quitados {c['quitados'] or '—'}")
    if cambios:
        with open(os.path.join(USUARIO, "cambios_formato.json"), "w", encoding="utf-8") as f:
            json.dump({"de": v_local, "a": v_remota, "cambios": cambios}, f, ensure_ascii=False, indent=1)
    return True, cambios


def _marca_comprobacion():
    os.makedirs(USUARIO, exist_ok=True)
    with open(os.path.join(USUARIO, "ultima_comprobacion"), "w") as f:
        f.write(str(time.time()))


def comprobar_al_iniciar(progreso=print, horas=24):
    """Comprobación silenciosa y rápida (una vez al día). Nunca detiene la conversión."""
    if os.environ.get("MARCA2FOUNDRY_SIN_RED"):
        return
    m = os.path.join(USUARIO, "ultima_comprobacion")
    try:
        if os.path.exists(m) and time.time() - float(open(m).read()) < horas * 3600:
            return
        actualizar(progreso=progreso)
    except Exception as e:  # noqa: BLE001
        progreso(f"  (no se ha podido comprobar si hay versión nueva del sistema: {e})")


# ---------------------------------------------------------------- plantillas
def con_plantilla(ref, clave, datos):
    """Fusiona `datos` sobre la plantilla real del sistema para ese tipo: los campos que el sistema añada llevan su valor por defecto
    y los que ya no existan se descartan (avisando)."""
    base = copy.deepcopy((ref or {}).get("plantillas", {}).get(clave))
    if not base:
        return datos, []
    def vaciar(d):
        for k, v in d.items():
            if isinstance(v, dict):
                vaciar(v)
            elif isinstance(v, str):
                d[k] = ""
            elif isinstance(v, bool):
                d[k] = False
            elif isinstance(v, list):
                d[k] = []
    vaciar(base)
    descartados = []
    def fusion(b, d, pref=""):
        for k, v in d.items():
            if k not in b:
                if k not in ("ruleset",):
                    descartados.append(pref + k)
                continue
            if isinstance(v, dict) and isinstance(b.get(k), dict) and k not in ("saves",):
                fusion(b[k], v, pref + k + ".")
            else:
                b[k] = v
    fusion(base, datos)
    # campos de texto largos de la plantilla (descripción del ejemplo) no se heredan
    for k in ("description", "notes", "special"):
        if k in base and k not in datos:
            base[k] = ""
    return base, descartados
