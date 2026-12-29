"""Lo que se guarda en el disco: escrituras que nunca dejan un archivo a medias, copias anteriores de cada proyecto, copias completas
para llevar a otro ordenador, espacio ocupado y registro de errores."""
import gzip, json, os, re, shutil, sys, threading, time, traceback, zipfile

USUARIO = os.path.join(os.path.expanduser("~"), ".marca2foundry")
ERRORES = os.path.join(USUARIO, "errores.log")
CANDADO = threading.RLock()
COPIAS = 25              # copias anteriores que se conservan de cada proyecto
CADA = 300               # al guardar a mano, una copia como mucho cada 5 minutos
SIN_COPIAR = (".paginas", ".minis", ".vista", ".historial", "mundo", "extras")


class DatoInvalido(ValueError):
    """Lo que ha llegado no vale y el mensaje dice por qué: se le enseña a quien lo ha mandado y no se anota como un fallo del programa."""


# ---------------------------------------------------------------- archivos
def escribir(ruta, datos, **k):
    """Escribe texto, bytes o JSON en un archivo aparte y lo pone en su sitio de una vez: si se corta la luz o se llena el disco, queda el anterior."""
    tmp = f"{ruta}.{os.getpid()}-{threading.get_ident()}.tmp"
    try:
        with open(tmp, "wb") as f:
            if not isinstance(datos, (bytes, str)):
                datos = json.dumps(datos, ensure_ascii=False, **k)
            f.write(datos if isinstance(datos, bytes) else datos.encode("utf-8", "replace"))
            f.flush(); os.fsync(f.fileno())
        for intento in range(6):
            try:
                os.replace(tmp, ruta); return
            except PermissionError:          # en Windows, el antivirus o el indexador pueden tenerlo abierto un instante
                if intento == 5:
                    raise
                time.sleep(0.15 * (intento + 1))
    finally:
        if os.path.exists(tmp):
            os.remove(tmp)


def leer(ruta):
    with open(ruta, encoding="utf-8") as f:
        return json.load(f)


def reemplazar_carpeta(origen, final, ignorar=("src",)):
    """Copia una carpeta en el sitio de otra. La anterior no se toca hasta que la nueva está entera."""
    marca = f"{os.getpid()}-{time.time_ns()}"; base, nombre = os.path.split(final)
    nueva, vieja = os.path.join(base, f".m2f-nueva-{marca}"), os.path.join(base, f".m2f-vieja-{marca}")
    try:
        shutil.copytree(origen, nueva, ignore=shutil.ignore_patterns(*ignorar))
        if os.path.exists(final):
            try:
                os.rename(final, vieja)
            except OSError as e:
                raise RuntimeError(f"No se puede sustituir «{nombre}»: Foundry lo tiene abierto. Cierra Foundry (o vuelve a la pantalla de inicio) e inténtalo otra vez. No se ha cambiado nada.") from e
        try:
            os.rename(nueva, final)
        except OSError:
            if os.path.exists(vieja):
                os.rename(vieja, final)
            raise
    finally:
        shutil.rmtree(nueva, ignore_errors=True)
    shutil.rmtree(vieja, ignore_errors=True)
    return final


# ---------------------------------------------------------------- copias anteriores
MOTIVOS = {"guardar": "antes de guardar", "extraer": "antes de volver a extraer el PDF", "reprocesar": "antes de reprocesar la aventura", "volver": "antes de volver a otra copia", "enlaces": "antes de actualizar los enlaces", "ia": "antes del repaso con IA"}


def _copias(c):
    d = os.path.join(c, ".historial")
    return sorted((f for f in (os.listdir(d) if os.path.isdir(d) else []) if re.fullmatch(r"\d+-[a-z]+\.json\.gz", f)), reverse=True)


def apuntar_copia(c, motivo="guardar"):
    """Guarda el proyecto.json actual en «.historial» (los guardados seguidos comparten copia)."""
    ruta = os.path.join(c, "proyecto.json")
    if not os.path.exists(ruta):
        return
    fs = _copias(c); d = os.path.join(c, ".historial"); ahora = int(time.time() * 1000)
    if motivo == "guardar" and fs and ahora - int(fs[0].split("-")[0]) < CADA * 1000:
        return
    try:
        with open(ruta, "rb") as f:
            datos = f.read()
        json.loads(datos)                                 # un archivo estropeado no desplaza a una copia buena
        os.makedirs(d, exist_ok=True); escribir(os.path.join(d, f"{ahora}-{motivo}.json.gz"), gzip.compress(datos, 5))
        for f in fs[COPIAS - 1:]:
            os.remove(os.path.join(d, f))
    except (OSError, ValueError):
        anotar_error("copia del proyecto")


def _resumen(pr):
    return {"titulo": pr.get("titulo"), "fichas": len(pr.get("actores") or []), "objetos": len(pr.get("objetos") or []), "paginas": len(pr.get("diario") or []),
            "mapas": sum(1 for i in pr.get("imagenes") or [] if i.get("tipo") == "mapa"), "pines": sum(len(i.get("zonas") or []) for i in pr.get("imagenes") or [])}


def leer_copia(c, nombre):
    if nombre not in _copias(c):
        raise DatoInvalido("Esa copia ya no existe")
    with gzip.open(os.path.join(c, ".historial", nombre), "rb") as f:
        return json.loads(f.read().decode("utf-8"))


def historial(c):
    out = []
    for f in _copias(c):
        try:
            out.append({"id": f, "fecha": int(f.split("-")[0]) / 1000, "motivo": MOTIVOS.get(f.split("-")[1].split(".")[0], ""), **_resumen(leer_copia(c, f))})
        except (OSError, ValueError, EOFError):
            continue
    return out


def guardar_proyecto(c, pr, motivo="guardar"):
    ruta = os.path.join(c, "proyecto.json")
    with CANDADO:
        apuntar_copia(c, motivo)
        if os.path.exists(ruta):
            shutil.copy2(ruta, ruta + ".bak")
        escribir(ruta, pr, indent=1)


def volver_a(c, nombre):
    """Recupera una copia anterior («ultima»: la más reciente que se pueda leer). Lo que había se guarda también."""
    if nombre != "ultima":
        pr = leer_copia(c, nombre)
    else:
        pr = None
        for lee in [lambda: leer(os.path.join(c, "proyecto.json.bak"))] + [lambda f=f: leer_copia(c, f) for f in _copias(c)] + [lambda: leer(os.path.join(c, "proyecto-anterior.json"))]:
            try:
                pr = lee(); break
            except (OSError, ValueError, EOFError):
                continue
        if pr is None:
            raise DatoInvalido("No queda ninguna copia que se pueda leer. Vuelve a extraer el PDF.")
        malo = os.path.join(c, "proyecto.json")
        if os.path.exists(malo):                          # no se copia encima del .bak bueno
            os.replace(malo, os.path.join(c, "proyecto-estropeado.json"))
    guardar_proyecto(c, pr, "volver")
    return pr


# ---------------------------------------------------------------- copias completas y duplicados
IMAGEN = re.compile(r"assets/(?:[\w.\- ]+/){0,4}[\w.\- ]+\.(?:webp|png|jpe?g)", re.I)
MAX_PAQUETE, MAX_ARCHIVOS = 3 << 30, 8000


def id_libre(base, nombre):
    k, n = nombre, 2
    while os.path.exists(os.path.join(base, k)):
        k = f"{nombre}-{n}"; n += 1
    return k


def duplicar(base, c):
    pid = id_libre(base, os.path.basename(c)[:50] + "-copia"); d = os.path.join(base, pid); tmp = os.path.join(base, f".copia-{time.time_ns()}")
    pr = leer(os.path.join(c, "proyecto.json"))
    def fuera(r, ns):
        return [n for n in ns if n in SIN_COPIAR or n.endswith((".zip", ".bak", ".tmp")) or os.path.exists(os.path.join(r, n, "module.json")) or n in ("ultima_construccion.json", ".portada-mini.webp", "revision.html", "registro.txt")] \
            if os.path.samefile(r, c) else []
    try:
        shutil.copytree(c, tmp, ignore=fuera)
        n = int((re.search(r"-copia-(\d+)$", pid) or [0, 1])[1])
        pr["titulo"] = f"{pr.get('titulo') or pid} (copia{'' if n == 1 else f' {n}'})"; pr["id_modulo"] = (pr.get("id_modulo") or "marca-" + pid)[:52] + f"-copia{n}"      # otro id: si no, en Foundry una pisaría a la otra
        f = pr.get("fuente") or ""
        if f and os.path.exists(os.path.join(tmp, os.path.basename(f))):
            pr["fuente"] = os.path.join(d, os.path.basename(f))
        escribir(os.path.join(tmp, "proyecto.json"), pr, indent=1); os.rename(tmp, d)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    return pid


def exportar(c, destino, pdf=None):
    """Una copia del proyecto en un .zip (datos e imágenes; el PDF, si se da) para otro ordenador u otra persona."""
    pr = leer(os.path.join(c, "proyecto.json")); pr["fuente"] = os.path.basename((pr.get("fuente") or "").replace("\\", "/"))
    with zipfile.ZipFile(destino, "w", zipfile.ZIP_STORED) as z:
        z.writestr("proyecto.json", json.dumps(pr, ensure_ascii=False, indent=1), zipfile.ZIP_DEFLATED)
        a = os.path.join(c, "assets")
        for d, _, fs in os.walk(a):
            for f in fs:
                rel = "assets/" + os.path.relpath(os.path.join(d, f), a).replace(os.sep, "/")
                if IMAGEN.fullmatch(rel) and not rel.startswith("assets/thumbs/"):
                    z.write(os.path.join(d, f), rel)
        if pdf:
            z.write(pdf, os.path.basename(pdf))


def _rutas_malas(x, clave=""):
    """¿Apunta algún campo de imagen fuera del proyecto?"""
    if isinstance(x, dict):
        return any(_rutas_malas(v, k) for k, v in x.items())
    if isinstance(x, list):
        return any(_rutas_malas(v, clave) for v in x)
    return isinstance(x, str) and clave in ("archivo", "min", "portada", "retrato", "token", "imagen", "src", "origen", "fondo_de") and (".." in x.replace("\\", "/").split("/") or re.match(r"[/\\]|[A-Za-z]:", x) is not None)


def importar(base, paquete, slug):
    """Crea un proyecto con una copia hecha con `exportar`. El .zip puede venir de otra persona: solo se saca lo que tiene que haber."""
    from . import sanear
    tmp = os.path.join(base, f".importa-{time.time_ns()}")
    try:
        with zipfile.ZipFile(paquete) as z:
            fs = [m for m in z.infolist() if not m.is_dir()]
            if "proyecto.json" not in {m.filename for m in fs}:
                raise DatoInvalido("El .zip no es una copia de un proyecto. Los módulos y mundos construidos se instalan en Foundry, no se abren aquí.")
            if len(fs) > MAX_ARCHIVOS or sum(m.file_size for m in fs) > MAX_PAQUETE:
                raise DatoInvalido("El .zip es demasiado grande para ser una copia de un proyecto")
            if z.getinfo("proyecto.json").file_size > 200 << 20:
                raise DatoInvalido("Los datos del proyecto son demasiado grandes")
            pr = json.loads(z.read("proyecto.json").decode("utf-8"))
            if not isinstance(pr, dict) or not isinstance(pr.get("actores"), list) or not isinstance(pr.get("diario"), list) or not pr.get("titulo"):
                raise DatoInvalido("Los datos del .zip no son un proyecto de marca2foundry")
            if _rutas_malas(pr):
                raise DatoInvalido("El proyecto apunta a archivos de fuera de su carpeta: no se abre")
            os.makedirs(os.path.join(tmp, "assets")); pdf = None
            for m in fs:
                n = m.filename
                if IMAGEN.fullmatch(n) and ".." not in n.split("/"):
                    r = os.path.join(tmp, *n.split("/")); os.makedirs(os.path.dirname(r), exist_ok=True)
                elif not pdf and re.fullmatch(r"[\w\-. ]+\.pdf", n, re.I):
                    pdf = n; r = os.path.join(tmp, n)
                else:
                    continue
                with z.open(m) as o, open(r, "wb") as g:
                    shutil.copyfileobj(o, g)
        pid = id_libre(base, slug(str(pr["titulo"]), 50) or "aventura"); d = os.path.join(base, pid)
        pr["fuente"] = os.path.join(d, pdf) if pdf else ""; pr.pop("_carpeta", None)
        otros = set()
        for x in os.listdir(base):
            try:
                otros.add(leer(os.path.join(base, x, "proyecto.json")).get("id_modulo")) if not x.startswith(".") else None
            except (OSError, ValueError, AttributeError):
                pass
        if pr.get("id_modulo") in otros:                  # ya hay un proyecto con ese id: en Foundry uno pisaría al otro
            pr["id_modulo"] = pr["id_modulo"][:52] + "-" + pid.rsplit("-", 1)[-1][:8]; pr["titulo"] = f"{pr['titulo']} (importado)"
        escribir(os.path.join(tmp, "proyecto.json"), sanear.proyecto(pr), indent=1); os.rename(tmp, d)
        return pid, pr["titulo"]
    except (zipfile.BadZipFile, UnicodeDecodeError, json.JSONDecodeError) as e:
        raise DatoInvalido("El .zip está dañado o incompleto") from e
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


# ---------------------------------------------------------------- espacio
def _tam(ruta):
    if os.path.isfile(ruta):
        return os.path.getsize(ruta)
    n = 0
    for d, _, fs in os.walk(ruta):
        for f in fs:
            try:
                n += os.path.getsize(os.path.join(d, f))
            except OSError:
                pass
    return n


def _sin_usar(c):
    """Imágenes propias (recortes, mapas unidos…) que ya no salen ni en el proyecto ni en ninguna de sus copias."""
    d = os.path.join(c, "assets", "propias")
    if not os.path.isdir(d):
        return []
    texto = ""
    for r in ("proyecto.json", "proyecto.json.bak", "proyecto-anterior.json", "proyecto-estropeado.json"):
        try:
            with open(os.path.join(c, r), encoding="utf-8", errors="replace") as f:
                texto += f.read()
        except OSError:
            pass
    for f in _copias(c):
        try:
            with gzip.open(os.path.join(c, ".historial", f), "rb") as g:
                texto += g.read().decode("utf-8", "replace")
        except (OSError, EOFError):
            return []                       # sin poder leer una copia no se sabe qué usa: no se borra nada
    limite = time.time() - 86400            # lo de hoy puede estar en un editor abierto y sin guardar
    return [r for f in os.listdir(d) if f != "min" and f not in texto for r in (os.path.join(d, f), os.path.join(d, "min", f)) if os.path.isfile(r) and os.path.getmtime(r) < limite]


def _espacio(base, codex):
    ps = [os.path.join(base, x) for x in os.listdir(base) if not x.startswith(".") and os.path.isdir(os.path.join(base, x))]
    lg = os.path.join(base, ".competicion"); ls = [os.path.join(lg, x) for x in (os.listdir(lg) if os.path.isdir(lg) else []) if not x.startswith(".")]
    return {"vistas": [r for c in ps + ls for x in (".paginas", ".minis", ".vista") for r in [os.path.join(c, x)] if os.path.isdir(r)],
            "propias": [r for c in ps for r in _sin_usar(c)],
            "papelera": [os.path.join(p, x) for p in (os.path.join(base, ".papelera"), os.path.join(lg, ".papelera")) if os.path.isdir(p) for x in os.listdir(p)],
            "codex": [os.path.join(codex, "descargas", x) for x in (os.listdir(os.path.join(codex, "descargas")) if os.path.isdir(os.path.join(codex, "descargas")) else [])]}


def espacio(base, codex):
    e = _espacio(base, codex)
    return {"total": _tam(base), "partes": {k: {"n": len(v), "tam": sum(_tam(r) for r in v)} for k, v in e.items()}}


def liberar(base, codex, que):
    n = 0
    for r in _espacio(base, codex).get(que, []):
        n += _tam(r)
        shutil.rmtree(r, ignore_errors=True) if os.path.isdir(r) else os.remove(r)
    return n


# ---------------------------------------------------------------- errores
def anotar_error(donde=""):
    """El error que se está tratando, al registro (y a la consola si la hay)."""
    t = traceback.format_exc()
    try:
        if sys.stderr:
            sys.stderr.write(t)
        os.makedirs(USUARIO, exist_ok=True)
        if os.path.exists(ERRORES) and os.path.getsize(ERRORES) > 512 << 10:
            os.replace(ERRORES, ERRORES + ".1")
        with open(ERRORES, "a", encoding="utf-8", errors="replace") as f:
            f.write(f"\n===== {time.strftime('%Y-%m-%d %H:%M:%S')} {donde}\n{t}")
    except OSError:
        pass


def informe(lineas):
    """Texto para contar un problema: versión, requisitos y últimos errores, sin el nombre de usuario de las rutas."""
    try:
        with open(ERRORES, encoding="utf-8", errors="replace") as f:
            ult = f.read()[-20000:]
    except OSError:
        ult = "Ninguno."
    casa = os.path.expanduser("~"); t = "\n".join(lineas) + "\n\nÚltimos errores\n---------------\n" + ult.strip() + "\n"
    return t.replace(casa, "~").replace(casa.replace("\\", "\\\\"), "~") if len(casa) > 3 else t
