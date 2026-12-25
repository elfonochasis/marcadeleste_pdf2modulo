"""Actualizar la propia aplicación desde la interfaz.

Tres formas de instalación:
- ejecutable (PyInstaller, Windows/macOS): se descarga el .zip de la última Release de GitHub y un pequeño script sustituye la carpeta
  del programa cuando este se cierra y lo vuelve a abrir;
- copia de git: `git pull`;
- código descargado: se baja el código de la última Release (o de la rama principal) y se copia encima, con una copia de seguridad.
Los proyectos, la caché del OCR y la referencia del sistema están en otras carpetas y no se tocan."""
import io, json, os, platform, re, shutil, subprocess, sys, tempfile, time, urllib.request, zipfile

REPO_APP = "elfonochasis/marcadeleste_pdf2modulo"
RAMA_APP = "main"
USUARIO = os.path.join(os.path.expanduser("~"), ".marca2foundry")
AGENTE = {"User-Agent": "marca2foundry", "Accept": "application/vnd.github+json"}


def version_actual():
    import importlib
    try:
        return importlib.import_module("__main__").VERSION
    except Exception:  # noqa: BLE001
        pass
    m = re.search(r'VERSION\s*=\s*"([^"]+)"', open(os.path.join(raiz(), "marca2foundry.py"), encoding="utf-8").read()) \
        if os.path.exists(os.path.join(raiz(), "marca2foundry.py")) else None
    return m.group(1) if m else "0"


def raiz():
    """Carpeta de la aplicación (la del ejecutable o la del código)."""
    if getattr(sys, "frozen", False):
        return os.path.dirname(os.path.abspath(sys.executable))
    return os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def modo():
    if getattr(sys, "frozen", False):
        return "ejecutable"
    if os.path.isdir(os.path.join(raiz(), ".git")) and shutil.which("git"):
        return "git"
    return "codigo"


def tupla(v):
    return tuple(int(x) for x in re.findall(r"\d+", str(v))[:3]) or (0,)


def _get(url, timeout=10, binario=False):
    req = urllib.request.Request(url, headers=AGENTE)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        datos = r.read()
    return datos if binario else json.loads(datos.decode("utf-8"))


def ultima_version(timeout=10):
    """{version, etiqueta, notas, fecha, url, recursos:[{nombre, url, tam}], origen} de la última Release; si no hay ninguna,
    la versión del código de la rama principal."""
    try:
        d = _get(f"https://api.github.com/repos/{REPO_APP}/releases/latest", timeout)
        return {"version": d["tag_name"].lstrip("vV"), "etiqueta": d["tag_name"], "notas": d.get("body") or "", "fecha": (d.get("published_at") or "")[:10],
                "url": d.get("html_url"), "origen": "release",
                "recursos": [{"nombre": a["name"], "url": a["browser_download_url"], "tam": a.get("size", 0), "sha256": (a.get("digest") or "").removeprefix("sha256:")} for a in d.get("assets", [])]}
    except Exception:  # noqa: BLE001
        texto = _get(f"https://raw.githubusercontent.com/{REPO_APP}/{RAMA_APP}/marca2foundry.py", timeout, binario=True).decode("utf-8")
        m = re.search(r'VERSION\s*=\s*"([^"]+)"', texto)
        return {"version": m.group(1) if m else "0", "etiqueta": RAMA_APP, "notas": "", "fecha": "", "url": f"https://github.com/{REPO_APP}",
                "origen": "rama", "recursos": []}


def estado(timeout=10):
    """Lo que necesita la interfaz: versión instalada, la última publicada y si se puede actualizar desde aquí."""
    out = {"actual": version_actual(), "modo": modo(), "carpeta": raiz(), "ultima": None, "hay_nueva": False, "error": None, "puede": True}
    try:
        u = ultima_version(timeout)
        out["ultima"] = u
        out["hay_nueva"] = tupla(u["version"]) > tupla(out["actual"])
        if out["modo"] == "ejecutable" and not recurso_plataforma(u):
            out["puede"] = False
            out["error"] = "La última versión no trae ejecutable para este sistema: descárgala a mano desde GitHub."
    except Exception as e:  # noqa: BLE001
        out["error"] = f"No se puede consultar GitHub: {e}"
    if not _escribible(raiz()):
        out["puede"] = False
        out["error"] = (out["error"] + " " if out["error"] else "") + f"No hay permiso para escribir en {raiz()}."
    return out


def _escribible(d):
    try:
        p = os.path.join(d, ".prueba_escritura")
        open(p, "w").close(); os.remove(p)
        return True
    except OSError:
        return False


def recurso_plataforma(u):
    clave = {"Windows": "windows", "Darwin": "macos"}.get(platform.system(), "linux")
    return next((r for r in u.get("recursos") or [] if clave in r["nombre"].lower() and r["nombre"].endswith(".zip")), None)


# ---------------------------------------------------------------- actualizar
def actualizar(progreso=print, timeout=120):
    """Instala la última versión. Devuelve {"ok", "reiniciar": "proceso"|"script"|None, "mensaje"}."""
    m = modo()
    if m == "git":
        progreso("Actualizando con git pull…")
        r = subprocess.run(["git", "-C", raiz(), "pull", "--ff-only"], capture_output=True, text=True, encoding="utf-8", errors="replace")
        if r.returncode:
            return {"ok": False, "mensaje": "git pull ha fallado: " + (r.stderr or r.stdout).strip()[-400:]}
        _dependencias(progreso)
        return {"ok": True, "reiniciar": "proceso", "mensaje": (r.stdout or "").strip()[-300:] or "Código actualizado."}
    u = ultima_version()
    if m == "ejecutable":
        rec = recurso_plataforma(u)
        if not rec:
            return {"ok": False, "mensaje": "La última versión no trae ejecutable para este sistema."}
        progreso(f"Descargando {rec['nombre']}…")
        datos = _get(rec["url"], timeout, binario=True)
        import hashlib
        if (rec["tam"] and len(datos) != rec["tam"]) or (rec.get("sha256") and hashlib.sha256(datos).hexdigest() != rec["sha256"]):
            return {"ok": False, "mensaje": "La descarga no coincide con la publicada en GitHub (puede haberse cortado). No se ha cambiado nada: vuelve a intentarlo."}
        destino = os.path.join(USUARIO, "actualizacion")
        shutil.rmtree(destino, ignore_errors=True); os.makedirs(destino)
        zipfile.ZipFile(io.BytesIO(datos)).extractall(destino)
        nueva = _carpeta_con(destino, "marca2foundry.exe" if os.name == "nt" else "marca2foundry")
        if not nueva:
            return {"ok": False, "mensaje": "El .zip descargado no contiene el programa."}
        _script_sustitucion(nueva, raiz())
        return {"ok": True, "reiniciar": "script", "mensaje": f"Versión {u['version']} descargada: el programa se cerrará y se volverá a abrir."}
    # código: se copia encima (con copia de seguridad)
    url = (f"https://codeload.github.com/{REPO_APP}/zip/refs/tags/{u['etiqueta']}" if u["origen"] == "release"
           else f"https://codeload.github.com/{REPO_APP}/zip/refs/heads/{RAMA_APP}")
    progreso(f"Descargando el código de la versión {u['version']}…")
    datos = _get(url, timeout, binario=True)
    tmp = tempfile.mkdtemp(prefix="m2f-act-")
    zipfile.ZipFile(io.BytesIO(datos)).extractall(tmp)
    nueva = _carpeta_con(tmp, "marca2foundry.py")
    if not nueva:
        return {"ok": False, "mensaje": "El código descargado no tiene marca2foundry.py."}
    copia = os.path.join(USUARIO, f"copia-app-{version_actual()}-{time.strftime('%Y%m%d-%H%M%S')}.zip")
    os.makedirs(USUARIO, exist_ok=True)
    for vieja in sorted(f for f in os.listdir(USUARIO) if f.startswith("copia-app-"))[:-2]:   # se guardan las 3 últimas copias
        try:
            os.remove(os.path.join(USUARIO, vieja))
        except OSError:
            pass
    _comprimir(raiz(), copia, excluir={"node_modules", ".git", "dist", "build", "__pycache__"})
    progreso(f"Copia de seguridad de la versión actual en {copia}")
    for base, dirs, archivos in os.walk(nueva):
        rel = os.path.relpath(base, nueva)
        os.makedirs(os.path.join(raiz(), rel), exist_ok=True)
        for a in archivos:
            shutil.copy2(os.path.join(base, a), os.path.join(raiz(), rel, a))
    shutil.rmtree(tmp, ignore_errors=True)
    _dependencias(progreso)
    return {"ok": True, "reiniciar": "proceso", "mensaje": f"Actualizado a la versión {u['version']} (copia de la anterior en {copia})."}


def _carpeta_con(base, archivo):
    for d, _, fs in os.walk(base):
        if archivo in fs:
            return d
    return None


def _comprimir(carpeta, destino, excluir=()):
    with zipfile.ZipFile(destino, "w", zipfile.ZIP_DEFLATED) as z:
        for base, dirs, archivos in os.walk(carpeta):
            dirs[:] = [d for d in dirs if d not in excluir]
            for a in archivos:
                ruta = os.path.join(base, a)
                z.write(ruta, os.path.relpath(ruta, carpeta))


def _dependencias(progreso):
    """Tras actualizar el código: dependencias de Python y de Node si han cambiado (sin detenerse si fallan)."""
    req = os.path.join(raiz(), "requirements.txt")
    if os.path.exists(req):
        r = subprocess.run([sys.executable, "-m", "pip", "install", "-q", "-r", req], capture_output=True, text=True, encoding="utf-8", errors="replace")
        if r.returncode:
            r = subprocess.run([sys.executable, "-m", "pip", "install", "-q", "--break-system-packages", "-r", req], capture_output=True, text=True,
                               encoding="utf-8", errors="replace")
        progreso("Dependencias de Python al día." if not r.returncode else "⚠ No se han podido instalar las dependencias de Python: " + r.stderr.strip()[-200:])
    from .externos import binario
    npm = shutil.which("npm") or binario("npm")
    if npm and os.path.exists(os.path.join(raiz(), "package.json")):
        r = subprocess.run([npm, "install", "--omit=dev", "--no-audit", "--no-fund"], cwd=raiz(), capture_output=True, text=True, encoding="utf-8", errors="replace")
        progreso("Dependencias de Node al día." if not r.returncode else "⚠ npm install ha fallado (la compilación de compendios puede no funcionar).")


def _script_sustitucion(nueva, carpeta):
    """Script que espera a que se cierre el programa, sustituye su carpeta por la nueva y lo vuelve a abrir."""
    pid = os.getpid()
    if os.name == "nt":
        ruta = os.path.join(USUARIO, "actualizar.bat")
        exe = os.path.join(carpeta, "marca2foundry.exe")
        with open(ruta, "w", encoding="utf-8") as f:
            f.write("@echo off\r\nchcp 65001 >nul\r\necho Actualizando marca2foundry...\r\n"
                    f":espera\r\ntasklist /FI \"PID eq {pid}\" | find \"{pid}\" >nul && (timeout /t 1 /nobreak >nul & goto espera)\r\n"
                    f"robocopy \"{nueva}\" \"{carpeta}\" /E /R:5 /W:1 /NFL /NDL /NJH /NJS >nul\r\n"
                    f"start \"\" \"{exe}\"\r\n")
        subprocess.Popen(["cmd", "/c", ruta], creationflags=getattr(subprocess, "CREATE_NEW_CONSOLE", 0), close_fds=True)
    else:
        ruta = os.path.join(USUARIO, "actualizar.sh")
        exe = os.path.join(carpeta, "marca2foundry")
        with open(ruta, "w", encoding="utf-8") as f:
            f.write("#!/bin/sh\n"
                    f"while kill -0 {pid} 2>/dev/null; do sleep 1; done\n"
                    f"rsync -a \"{nueva}/\" \"{carpeta}/\" 2>/dev/null || cp -R \"{nueva}\"/. \"{carpeta}/\"\n"
                    f"xattr -dr com.apple.quarantine \"{carpeta}\" 2>/dev/null\n"
                    f"chmod +x \"{exe}\"\n"
                    f"\"{exe}\" >/dev/null 2>&1 &\n")
        os.chmod(ruta, 0o755)
        subprocess.Popen(["/bin/sh", ruta], start_new_session=True, close_fds=True)


def reiniciar_proceso():
    """Vuelve a lanzar el programa con los mismos argumentos (código actualizado)."""
    time.sleep(0.5)
    args = [a for a in sys.argv if a != "--no-abrir"] + ["--no-abrir"]
    if os.name == "nt":          # en Windows, execv parte las rutas con espacios y deja la consola sin dueño
        subprocess.Popen([sys.executable] + args, close_fds=True); os._exit(0)
    os.execv(sys.executable, [sys.executable] + args)
