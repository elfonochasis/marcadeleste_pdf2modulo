"""Sincronización con el sistema «La Marca del Este» (github.com/elfonochasis/foundryvtt_marcadeleste).

- Descarga el repositorio (git o zip) y genera la referencia: objetos, conjuros, criaturas, clases, rasgos, tablas y diarios
  de los compendios del sistema, para enlazar y copiar lo que ya existe.
- Guarda una «huella» del formato de cada tipo de documento (sus campos). Si el sistema cambia el formato, se avisa de los
  campos nuevos o quitados y las fichas se generan a partir de una plantilla real del sistema, de modo que los campos nuevos
  llevan su valor por defecto.
- Comprueba, como mucho una vez al día, si hay una versión nueva del sistema y regenera la referencia.
"""
import copy, glob, io, json, os, shutil, tempfile, time, urllib.request, zipfile
from .externos import ejecutar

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
        # (versión del sistema, fecha del último cambio del repositorio): una referencia de la misma versión pero de un commit
        # posterior (compendios corregidos sin cambiar de versión) también es más reciente
        try:
            with open(r, encoding="utf-8") as f:
                cab = f.read(600)
            i = cab.find('"version":"')
            v = _version_tupla(cab[i + 11: cab.find('"', i + 11)]) if i >= 0 else (0,)
            j = cab.find('"fecha_commit":"')
            return (v, cab[j + 16: cab.find('"', j + 16)] if j >= 0 else "")
        except OSError:
            return ((0,), "")
    return max(cands, key=ver)


def cargar_referencia():
    r = ruta_referencia()
    if not r:
        return {}
    with open(r, encoding="utf-8") as f:
        return json.load(f)


# ---------------------------------------------------------------- descarga
def _quitar(carpeta):
    """Borra la carpeta aunque tenga archivos de solo lectura: git deja así los de .git/objects y Windows no los borra («Acceso denegado»)."""
    import stat, sys
    def suelta(borrar, ruta, _):
        os.chmod(ruta, stat.S_IWRITE); borrar(ruta)
    shutil.rmtree(carpeta, **{"onexc" if sys.version_info >= (3, 12) else "onerror": suelta})


def descargar_repo(destino, progreso=print):
    """Clona (git) o descarga en zip el repositorio del sistema en `destino`."""
    if os.path.exists(destino):
        _quitar(destino)
    os.makedirs(os.path.dirname(destino), exist_ok=True)
    if shutil.which("git"):
        r = ejecutar(["git", "clone", "--depth", "1", "-q", f"https://github.com/{REPO}.git", destino])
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


def commit_remoto(timeout=8):
    """Último commit de la rama del sistema (git ls-remote o la API de GitHub); None si no se puede saber."""
    if shutil.which("git"):
        try:
            r = ejecutar(["git", "ls-remote", f"https://github.com/{REPO}.git", f"refs/heads/{RAMA}"], timeout=timeout)
            if r.returncode == 0 and r.stdout.strip():
                return r.stdout.split()[0]
        except Exception:  # noqa: BLE001
            pass
    try:
        req = urllib.request.Request(f"https://api.github.com/repos/{REPO}/commits/{RAMA}",
                                     headers={"Accept": "application/vnd.github.sha", "User-Agent": "marca2foundry"})
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            t = resp.read().decode("utf-8").strip()
            return t if len(t) == 40 else None
    except Exception:  # noqa: BLE001
        return None


def _commit_local(repo):
    try:
        r = ejecutar(["git", "-C", repo, "log", "-1", "--format=%H %cI"])
        if r.returncode == 0 and r.stdout.strip():
            sha, fecha = r.stdout.split()
            return sha, fecha
    except Exception:  # noqa: BLE001
        pass
    return None, None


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
    sha, fecha_commit = _commit_local(repo)
    sha = sha or getattr(generar_referencia, "_sha", None)
    ref = {"sistema": {"id": sysj["id"], "version": sysj["version"], "fecha_commit": fecha_commit or time.strftime("%Y-%m-%dT%H:%M:%S"),
                       "fecha": time.strftime("%Y-%m-%d"), "commit": sha},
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


def diferencias(vieja, nueva):
    """Qué ha cambiado en los compendios entre dos referencias: por compendio, entradas nuevas, quitadas y modificadas."""
    import hashlib
    def por_pack(ref):
        out = {}
        docs = {o["uuid"]: o["doc"] for o in (ref or {}).get("objetos", []) + (ref or {}).get("actores", [])}
        for e in (ref or {}).get("indice", []):
            d = docs.get(e["uuid"])
            h = hashlib.md5(json.dumps(d, sort_keys=True, ensure_ascii=False).encode()).hexdigest() if d else None
            out.setdefault(e["pack"], {})[e["uuid"]] = (e["name"], h)
        return out
    a, b = por_pack(vieja), por_pack(nueva)
    res = {}
    for pack in sorted(set(a) | set(b)):
        va, vb = a.get(pack, {}), b.get(pack, {})
        nuevas = sorted(vb[u][0] for u in set(vb) - set(va))
        quitadas = sorted(va[u][0] for u in set(va) - set(vb))
        cambiadas = sorted(vb[u][0] for u in set(va) & set(vb) if va[u][1] != vb[u][1] or va[u][0] != vb[u][0])
        if nuevas or quitadas or cambiadas:
            res[pack] = {"nuevas": nuevas, "quitadas": quitadas, "cambiadas": cambiadas}
    return res


def estado(consultar=True, timeout=8):
    """Para la interfaz: referencia en uso y lo último que hay en GitHub."""
    ref = cargar_referencia()
    s = ref.get("sistema") or {}
    import collections
    por_juego = collections.Counter((e["juego"], e["type"]) for e in ref.get("indice", []))
    out = {"version": s.get("version"), "commit": (s.get("commit") or "")[:7], "fecha": s.get("fecha_commit") or s.get("fecha"),
           "entradas": len(ref.get("indice", [])), "remota": None, "commit_remoto": None, "hay_nueva": False, "error": None,
           "resumen": {j: {"criaturas": por_juego[(j, "npc")], "conjuros": por_juego[(j, "spell")],
                           "objetos": sum(por_juego[(j, t)] for t in ("weapon", "armor", "equipment", "consumable")), "tablas": por_juego[(j, "RollTable")]}
                       for j in JUEGOS},
           "ultimos_cambios": None}
    try:
        with open(os.path.join(USUARIO, "ultimos_cambios.json"), encoding="utf-8") as f:
            out["ultimos_cambios"] = json.load(f)
    except (OSError, ValueError):
        pass
    if consultar and not os.environ.get("MARCA2FOUNDRY_SIN_RED"):
        try:
            out["remota"] = version_remota(timeout)
            c = commit_remoto(timeout)
            out["commit_remoto"] = (c or "")[:7]
            out["hay_nueva"] = _version_tupla(out["remota"]) > _version_tupla(out["version"] or "0") or bool(c and s.get("commit") and c != s.get("commit"))
        except Exception as e:  # noqa: BLE001
            out["error"] = f"No se puede consultar GitHub: {e}"
    return out


def actualizar(forzar=False, progreso=print):
    """Descarga el sistema y regenera la referencia si hay versión o cambios nuevos (o si se fuerza).
    Devuelve (actualizado, cambios_de_formato). Las diferencias de los compendios se guardan en ultimos_cambios.json."""
    vieja = cargar_referencia()
    s = vieja.get("sistema") or {}
    v_local = s.get("version", "0")
    try:
        v_remota = version_remota()
    except Exception as e:  # noqa: BLE001
        progreso(f"  no se puede consultar la versión del sistema en GitHub ({e})")
        return False, {}
    c_remoto = commit_remoto()
    _marca_comprobacion()
    mismo_commit = bool(c_remoto and s.get("commit") == c_remoto)
    if not forzar and _version_tupla(v_remota) <= _version_tupla(v_local) and (mismo_commit or not c_remoto or not s.get("commit")):
        progreso(f"  los compendios ya están al día (sistema {v_local}{', ' + s['commit'][:7] if s.get('commit') else ''})")
        return False, {}
    progreso(f"  descargando el sistema {v_remota}{' (' + c_remoto[:7] + ')' if c_remoto else ''}; la referencia era de la {v_local}…")
    repo = descargar_repo(os.path.join(USUARIO, "sistema"), progreso)
    generar_referencia._sha = c_remoto
    nueva = generar_referencia(repo, REF_USUARIO, progreso)
    cambios = comparar_formato(vieja, nueva)
    for k, c in cambios.items():
        progreso(f"  ⚠ el formato de {k} ha cambiado: nuevos {c['nuevos'] or '—'}; quitados {c['quitados'] or '—'}")
    if cambios:
        with open(os.path.join(USUARIO, "cambios_formato.json"), "w", encoding="utf-8") as f:
            json.dump({"de": v_local, "a": v_remota, "cambios": cambios}, f, ensure_ascii=False, indent=1)
    dif = diferencias(vieja, nueva)
    total = {k: sum(len(v[k]) for v in dif.values()) for k in ("nuevas", "quitadas", "cambiadas")}
    progreso(f"  compendios: {total['nuevas']} entradas nuevas, {total['cambiadas']} modificadas y {total['quitadas']} quitadas")
    with open(os.path.join(USUARIO, "ultimos_cambios.json"), "w", encoding="utf-8") as f:
        json.dump({"de": f"{v_local} {(s.get('commit') or '')[:7]}".strip(), "a": f"{v_remota} {(c_remoto or '')[:7]}".strip(),
                   "fecha": time.strftime("%Y-%m-%d %H:%M"), "total": total, "packs": dif}, f, ensure_ascii=False, indent=1)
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
