"""Interfaz gráfica: una página local (http://127.0.0.1) donde se arrastra el PDF, se sigue el progreso, se revisa en el editor
y se descarga o instala el módulo. Solo usa la biblioteca estándar de Python; no expone nada fuera del propio ordenador."""
import contextlib, json, os, re, shutil, threading, time, traceback, urllib.parse, webbrowser
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler

from . import extraer as ex, construir as co, informe, sistema, aplicacion, enriquecer, codex, laminas, liga_web, biblioteca as bib
from .pagina import PAGINA
from .foundry import PERMISO, slug, VISIBILIDAD
from .registro import Registro
from .externos import binario

TRABAJOS = {}     # id → {"fase", "mensajes", "error", "terminado"}
CANDADO = threading.Lock()
CANDADO_PORTADA = threading.Lock()
_CACHE_PROY = {}  # carpeta → (fecha y tamaño de proyecto.json, resumen): leer los proyecto.json enteros en cada consulta es lento
_CACHE_VERSION = {"t": 0, "datos": None}


def _version_app(forzar=False):
    """Estado de la aplicación en GitHub (en caché 6 h: la API de GitHub limita las consultas sin cuenta)."""
    if os.environ.get("MARCA2FOUNDRY_SIN_RED"):
        return {"actual": aplicacion.version_actual(), "modo": aplicacion.modo(), "ultima": None, "hay_nueva": False, "puede": False,
                "error": "Sin conexión (MARCA2FOUNDRY_SIN_RED)."}
    if forzar or time.time() - _CACHE_VERSION["t"] > 6 * 3600 or not _CACHE_VERSION["datos"]:
        _CACHE_VERSION["datos"] = aplicacion.estado()
        _CACHE_VERSION["t"] = time.time()
    return _CACHE_VERSION["datos"]


def _guardar_proyecto(c, pr):
    ruta = os.path.join(c, "proyecto.json")
    if os.path.exists(ruta):
        shutil.copy2(ruta, ruta + ".bak")
    with open(ruta + ".tmp", "w", encoding="utf-8") as f:
        json.dump(pr, f, ensure_ascii=False, indent=1)
    os.replace(ruta + ".tmp", ruta)


def _reenlazar(c):
    with open(os.path.join(c, "proyecto.json"), encoding="utf-8") as f:
        pr = json.load(f)
    res = enriquecer.reenlazar(pr, sistema.cargar_referencia())
    _guardar_proyecto(c, pr)
    return {**res, "titulo": pr.get("titulo"), "referencia": pr.get("referencia")}


FAVICON = ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 32 32"><path fill="#1d5f96" d="M0 0h32v32H0z"/><path fill="#eef3f7" d="M4 4h11v9H4zM19 17h9v11h-9zM8 13h3v9h8v3H8z"/></svg>')


class Cancelado(BaseException):
    """El usuario ha cancelado el trabajo. No es Exception a propósito: las etapas de la extracción omiten sus errores y siguen."""


@contextlib.contextmanager
def _turno(estado, fase):
    """Espera a que acabe el trabajo anterior (se hacen de uno en uno), sin dejar de poder cancelarse."""
    if not CANDADO.acquire(blocking=False):
        estado["fase"] = "En cola"
        while not CANDADO.acquire(timeout=0.4):
            if estado.get("cancelar"):
                raise Cancelado()
    try:
        if estado.get("cancelar"):
            raise Cancelado()
        estado["fase"] = fase
        yield
    finally:
        CANDADO.release()


def _leer(ruta):
    with open(ruta, encoding="utf-8") as f:
        return json.load(f)


def _carpeta_foundry():
    """Carpeta Data de Foundry: la elegida en Ajustes o, si no, la habitual del sistema. → (ruta o None, ¿elegida?)"""
    c = bib.ajustes().get("foundry_data")
    return (c, True) if c else (co.carpeta_foundry(), False)


def _destino_foundry(q):
    """Para instalar: la ruta pedida o la de Ajustes. → (ruta, error)"""
    ruta = (q.get("ruta", [""])[0]).strip() or _carpeta_foundry()[0]
    if not ruta:
        return None, {"error": "No se ha encontrado la carpeta de datos de Foundry en este ordenador.", "falta_carpeta": True}
    if not os.path.isdir(ruta):
        return None, {"error": f"La carpeta de Foundry «{ruta}» no existe.", "falta_carpeta": True, "carpeta": ruta}
    return ruta, None


def _miniatura(origen, destino, lado=420):
    """Miniatura de una portada, en caché mientras no cambie el original."""
    if os.path.exists(destino) and os.path.getmtime(destino) >= os.path.getmtime(origen):
        return destino
    from PIL import Image
    tmp = f"{destino}.{threading.get_ident()}"
    with Image.open(origen) as im:
        im = im.convert("RGBA" if im.mode in ("RGBA", "LA", "P") else "RGB"); im.thumbnail((lado, lado * 2)); im.save(tmp, "WEBP", quality=80)
    os.replace(tmp, destino)
    return destino


def _portada_proyecto(c):
    """Portada del proyecto en pequeño (la misma que tendrán el módulo y el mundo)."""
    from . import mundo
    pj = os.path.join(c, "proyecto.json"); mini = os.path.join(c, ".portada-mini.webp")
    if os.path.exists(mini) and os.path.getmtime(mini) >= os.path.getmtime(pj):
        return mini
    assets = os.path.join(c, "assets"); os.makedirs(assets, exist_ok=True)
    with CANDADO_PORTADA:
        rel = mundo.portada(c, _leer(pj), assets, progreso=lambda *a, **k: None)
        if not rel:
            return None
        if os.path.exists(mini):
            os.remove(mini)
        return _miniatura(os.path.join(assets, rel), mini)


def _diagnostico():
    import shutil as sh, subprocess, sys
    out = []
    def l(ok, texto, ayuda=""):
        out.append({"ok": bool(ok), "texto": texto, "ayuda": ayuda})
    node = binario("node")
    l(node, "Node.js (compila los compendios)", "Instala Node.js 18+ desde nodejs.org")
    tess = binario("tesseract")
    l(tess, "Tesseract OCR (PDF escaneados y números de los mapas)", "Instálalo con el idioma español")
    ref = sistema.cargar_referencia()
    v = (ref.get("sistema") or {}).get("version")
    l(bool(ref), f"Referencia del sistema La Marca del Este {v or ''}".strip(), "Pulsa «Actualizar compendios»")
    fd, elegida = _carpeta_foundry()
    l(fd and os.path.isdir(fd), "Carpeta de datos de Foundry", "Indícala arriba, en «Foundry»")
    return {"requisitos": out, "foundry": fd, "foundry_elegida": elegida}


def _vendor(prog):
    from .sistema import RAIZ
    import sys
    base = getattr(sys, "_MEIPASS", RAIZ)
    for c in (os.path.join(base, "vendor", prog, prog + (".exe" if os.name == "nt" else "")), os.path.join(base, "vendor", prog, "bin", prog)):
        if os.path.exists(c):
            return c
    return None


class Manejador(BaseHTTPRequestHandler):
    servidor_carpeta = None

    def log_message(self, *a):
        pass

    def _permitido(self):
        """Solo se atiende a esta misma página: otra web abierta en el navegador no puede dar órdenes al programa."""
        def local(h):
            return (urllib.parse.urlparse("//" + h).hostname or "") in ("127.0.0.1", "localhost", "::1")
        origen = self.headers.get("Origin")
        if local(self.headers.get("Host") or "") and (not origen or (origen != "null" and local(urllib.parse.urlparse(origen).netloc))):
            return True
        self.send_error(403); return False

    def _json(self, datos, codigo=200):
        cuerpo = json.dumps(datos, ensure_ascii=False).encode("utf-8")
        self.send_response(codigo); self.send_header("Content-Type", "application/json; charset=utf-8"); self.send_header("Content-Length", str(len(cuerpo)))
        self.end_headers(); self.wfile.write(cuerpo)

    def _html(self, texto):
        cuerpo = texto.encode("utf-8")
        self.send_response(200); self.send_header("Content-Type", "text/html; charset=utf-8"); self.send_header("Content-Length", str(len(cuerpo)))
        self.end_headers(); self.wfile.write(cuerpo)

    def _archivo(self, ruta, tipo=None, descarga=None):
        if not os.path.isfile(ruta):
            self.send_error(404); return
        st = os.stat(ruta); etag = f'"{st.st_mtime_ns:x}-{st.st_size:x}"'
        if self.headers.get("If-None-Match") == etag:
            self.send_response(304); self.send_header("ETag", etag); self.end_headers(); return
        self.send_response(200); self.send_header("ETag", etag); self.send_header("Cache-Control", "no-cache")
        self.send_header("Content-Type", tipo or {"webp": "image/webp", "png": "image/png", "jpg": "image/jpeg", "jpeg": "image/jpeg", "zip": "application/zip"}.get(ruta.rsplit(".", 1)[-1], "application/octet-stream"))
        self.send_header("Content-Length", str(st.st_size))
        if descarga:
            self.send_header("Content-Disposition", f"attachment; filename=\"{descarga}\"")
        self.end_headers()
        with open(ruta, "rb") as f:
            shutil.copyfileobj(f, self.wfile)

    def _carpeta(self, pid):
        # carpetas creadas desde la interfaz o con «convertir … -o» (mayúsculas, «_»); nunca rutas («..», «/»)
        pid = urllib.parse.unquote(pid or "")
        if not re.fullmatch(r"[A-Za-z0-9_\-][A-Za-z0-9_.\-]*", pid) or ".." in pid:
            return None
        c = os.path.join(self.servidor_carpeta, pid)
        return c if os.path.isdir(c) else None

    # ------------------------------------------------------------ GET
    def do_GET(self):
        if not self._permitido():
            return
        u = urllib.parse.urlparse(self.path); partes = [p for p in u.path.split("/") if p]
        try:
            if not partes:
                return self._html(PAGINA)
            if partes == ["favicon.svg"]:
                cuerpo = FAVICON.encode(); self.send_response(200); self.send_header("Content-Type", "image/svg+xml"); self.send_header("Content-Length", str(len(cuerpo)))
                self.send_header("Cache-Control", "max-age=604800"); self.end_headers(); self.wfile.write(cuerpo); return
            if partes == ["favicon.ico"]:
                self.send_response(204); self.end_headers(); return
            if (partes[0] == "liga" or partes[:2] == ["api", "liga"]):
                return None if liga_web.get(self, partes, urllib.parse.parse_qs(u.query)) else self.send_error(404)
            if partes == ["api", "proyectos"]:
                return self._json({"proyectos": self._proyectos(), "papelera": len(self._papelera())})
            if partes == ["api", "ajustes"]:
                return self._json({"visibilidad": bib.ajustes().get("visibilidad") or {}})
            if partes == ["api", "papelera"]:
                return self._json(self._papelera())
            if partes == ["api", "trabajos"]:
                return self._json([{"id": k, **{x: t.get(x) for x in ("fase", "terminado", "error", "duracion", "progreso", "inicio", "liga")}, "titulo": t.get("titulo") or k,
                                    "proyecto": not t.get("liga") and bool(self._carpeta(k)), "mensajes": t["mensajes"][-200:]} for k, t in sorted(TRABAJOS.items(), key=lambda x: -x[1]["inicio"])])
            if partes[:2] == ["api", "portada"] and len(partes) == 3:
                c = self._carpeta(partes[2])
                m = _portada_proyecto(c) if c and os.path.exists(os.path.join(c, "proyecto.json")) else None
                return self._archivo(m) if m else self.send_error(404)
            if partes[:3] == ["api", "biblioteca", "portada"] and len(partes) == 5 and partes[3] in ("aventuras", "cronicas"):
                mid = urllib.parse.unquote(partes[4])
                o = os.path.join(bib.carpeta(partes[3]), "assets", mid, "portada.webp")
                if not re.fullmatch(r"[a-z0-9\-]+", mid) or not os.path.exists(o):
                    return self.send_error(404)
                minis = os.path.join(bib.CARPETA, ".portadas"); os.makedirs(minis, exist_ok=True)
                return self._archivo(_miniatura(o, os.path.join(minis, mid + ".webp")))
            if partes[0] == "api" and partes[1:2] == ["diagnostico"]:
                return self._json(_diagnostico())
            if partes[0] == "api" and partes[1:2] == ["codex"] and len(partes) == 2:
                q = urllib.parse.parse_qs(u.query)
                c = codex.catalogo(forzar=bool(q.get("forzar")))
                proys = self._proyectos()
                for x in c.get("entradas", []):
                    x["proyectos"] = [{"id": p["id"], "titulo": p["titulo"], "zip": p["zip"]} for p in codex.proyectos_de(x, proys)]
                    d = codex.carpeta_descargas(x["slug"])
                    x["descargado"] = os.path.isdir(d) and any(not f.endswith(".part") for f in os.listdir(d))
                    x["nueva"] = x["slug"] in (c.get("nuevas") or []) or (bool(c.get("visto")) and (x.get("fecha") or "") > time.strftime("%Y-%m-%d", time.localtime(c["visto"])))
                return self._json({"entradas": c.get("entradas", []), "origen": c.get("origen"), "error": c.get("error"), "t": c.get("t"),
                                   "rar": bool(codex.herramienta_rar()), "trabajos": {k: v.get("terminado") for k, v in TRABAJOS.items()}})
            if partes[0] == "api" and partes[1:3] == ["codex", "portada"] and len(partes) == 4:
                ident = urllib.parse.unquote(partes[3])
                e = next((x for x in codex.leer_cache().get("entradas", []) if x["slug"] == ident), None)
                ruta = codex.portada(e) if e else None
                if not ruta:
                    self.send_response(204); self.end_headers(); return
                self.send_response(200); self.send_header("Content-Type", "image/jpeg" if ruta.endswith(".jpg") else "image/png")
                self.send_header("Cache-Control", "max-age=604800"); self.send_header("Content-Length", str(os.path.getsize(ruta))); self.end_headers()
                with open(ruta, "rb") as f:
                    shutil.copyfileobj(f, self.wfile)
                return
            if partes[0] == "api" and partes[1:2] == ["biblioteca"] and len(partes) == 2:
                return self._json(bib.estado())
            if partes[0] == "api" and partes[1:3] == ["biblioteca", "zip"] and len(partes) == 4:
                z = bib.carpeta(partes[3]) + ".zip"
                if not os.path.exists(z):
                    return self._json({"error": "La biblioteca todavía no tiene aventuras"}, 404)
                self.send_response(200); self.send_header("Content-Type", "application/zip")
                self.send_header("Content-Disposition", f'attachment; filename="{os.path.basename(z)}"'); self.send_header("Content-Length", str(os.path.getsize(z))); self.end_headers()
                with open(z, "rb") as f:
                    shutil.copyfileobj(f, self.wfile)
                return
            if partes[0] == "api" and partes[1:2] == ["ping"]:
                return self._json({"app": "marca2foundry", "version": aplicacion.version_actual()})
            if partes[0] == "api" and partes[1:2] == ["version"]:
                q = urllib.parse.parse_qs(u.query)
                return self._json(_version_app(bool(q.get("forzar"))))
            if partes[0] == "api" and partes[1:2] == ["sistema"]:
                q = urllib.parse.parse_qs(u.query)
                return self._json(sistema.estado(consultar=not q.get("local")))
            if partes[0] == "api" and partes[1:2] == ["estado"] and len(partes) == 3:
                t = TRABAJOS.get(partes[2]) or {"fase": "desconocido", "mensajes": [], "terminado": True, "error": "trabajo no encontrado"}
                return self._json({**{k: v for k, v in t.items() if k != "hilo"}, "mensajes": t["mensajes"][-200:]})
            if partes[0] == "api" and partes[1:2] == ["descargar"] and len(partes) == 3:
                c = self._carpeta(partes[2])
                z = self._zip(c) if c else None
                if not z:
                    return self._json({"error": "Primero construye el módulo"}, 404)
                return self._archivo(z, descarga=os.path.basename(z))
            if partes[:2] == ["api", "pagina"] and len(partes) == 4 and partes[3].isdigit():
                c = self._carpeta(partes[2])
                pdf = c and informe.pdf_de(c, _leer(os.path.join(c, "proyecto.json")))
                if not pdf:
                    return self.send_error(404)
                try:
                    return self._archivo(laminas.pagina(pdf, int(partes[3]), os.path.join(c, ".paginas"), urllib.parse.parse_qs(u.query).get("ancho", ["1100"])[0]))
                except ValueError:
                    return self.send_error(404)
            if partes[0] == "editor" and len(partes) >= 2:
                c = self._carpeta(partes[1])
                if not c:
                    return self.send_error(404)
                if len(partes) == 2:
                    if not u.path.endswith("/"):
                        self.send_response(301); self.send_header("Location", f"/editor/{partes[1]}/"); self.end_headers(); return
                    return self._html(informe.generar(c, servidor_id=partes[1]))
                if partes[2] == "assets":
                    ruta = os.path.normpath(os.path.join(c, "assets", *partes[3:]))
                    if not ruta.startswith(os.path.join(c, "assets") + os.sep):
                        return self.send_error(403)
                    if u.query == "mini" and os.path.isfile(ruta):      # las rejillas del editor no necesitan la imagen entera
                        d = os.path.join(c, ".minis"); os.makedirs(d, exist_ok=True)
                        try:
                            return self._archivo(_miniatura(ruta, os.path.join(d, re.sub(r"[^\w.\-]+", "_", "_".join(partes[3:])) + ".webp"), 480))
                        except Exception:  # noqa: BLE001
                            pass
                    return self._archivo(ruta)
            self.send_error(404)
        except (BrokenPipeError, ConnectionResetError):
            pass
        except Exception as e:  # noqa: BLE001
            traceback.print_exc()
            return self._json({"error": str(e) or type(e).__name__}, 500)

    # ------------------------------------------------------------ POST
    def do_POST(self):
        if not self._permitido():
            return
        u = urllib.parse.urlparse(self.path); partes = [p for p in u.path.split("/") if p]; q = urllib.parse.parse_qs(u.query)
        largo = int(self.headers.get("Content-Length") or 0)
        try:
            if partes[:2] == ["api", "liga"]:
                return None if liga_web.post(self, partes, q, largo) else self.send_error(404)
            if partes[:2] == ["api", "subir"]:
                if largo > 600 * 1024 * 1024:
                    return self._json({"error": "El PDF es demasiado grande (máx. 600 MB)"}, 413)
                nombre = os.path.basename(q.get("nombre", ["aventura.pdf"])[0])
                pid = slug(os.path.splitext(nombre)[0], 50)
                carpeta = os.path.join(self.servidor_carpeta, pid)
                seguro = re.sub(r"[^\w\-. ]+", "_", nombre).strip() or "aventura.pdf"
                recibido = os.path.join(self.servidor_carpeta, f".subida-{pid}-{threading.get_ident()}")
                try:
                    with open(recibido, "wb") as f:
                        restante = largo
                        while restante > 0:
                            trozo = self.rfile.read(min(1 << 20, restante))
                            if not trozo:
                                break
                            f.write(trozo); restante -= len(trozo)
                    with open(recibido, "rb") as f:
                        if f.read(5) != b"%PDF-":
                            return self._json({"error": f"«{nombre}» no es un PDF válido"}, 400)
                    if pid in TRABAJOS and not TRABAJOS[pid].get("terminado"):
                        return self._json({"error": f"«{nombre}» ya se está convirtiendo"}, 409)
                    pj = os.path.join(carpeta, "proyecto.json")
                    if os.path.exists(pj) and not q.get("reemplazar"):
                        return self._json({"existe": True, "titulo": (self._resumen(pid, carpeta, pj) or {}).get("titulo") or pid})
                    os.makedirs(carpeta, exist_ok=True)
                    for viejo in os.listdir(carpeta):
                        if viejo.lower().endswith(".pdf"):
                            os.remove(os.path.join(carpeta, viejo))
                    pdf = os.path.join(carpeta, seguro)
                    os.replace(recibido, pdf)
                finally:
                    if os.path.exists(recibido):
                        os.remove(recibido)
                j = q.get("juego", ["aventuras"])[0]
                opciones = {"juego": j.split(">")[0] if j.split(">")[0] in ("aventuras", "cronicas") else "aventuras",
                            "para": j.split(">")[1] if ">" in j and j.split(">")[1] in ("aventuras", "cronicas", "ambos") else None, "ocr": q.get("ocr", ["auto"])[0], "imagenes_on": not q.get("sin_imagenes", [""])[0]}
                _lanzar(pid, pdf, carpeta, opciones, titulo=os.path.splitext(nombre)[0])
                return self._json({"id": pid})
            if partes[:2] == ["api", "proyecto"] and len(partes) == 3:
                c = self._carpeta(partes[2])
                if not c:
                    return self._json({"error": "proyecto no encontrado"}, 404)
                datos = json.loads(self.rfile.read(largo).decode("utf-8"))
                if not isinstance(datos, dict) or not isinstance(datos.get("actores"), list) or not isinstance(datos.get("diario"), list):
                    return self._json({"error": "Los datos recibidos no son un proyecto"}, 400)
                base, pj = q.get("base", [""])[0], os.path.join(c, "proyecto.json")
                if base and not q.get("forzar") and os.path.exists(pj) and informe.marca(pj) != base:
                    return self._json({"error": "El proyecto ha cambiado en el disco desde que abriste el editor", "conflicto": True}, 409)
                _guardar_proyecto(c, datos)
                return self._json({"ok": True, "base": informe.marca(pj)})
            if partes[:2] == ["api", "imagen"] and len(partes) == 4:
                c = self._carpeta(partes[2])
                if not c:
                    return self._json({"error": "proyecto no encontrado"}, 404)
                return self._json(self._imagen(c, partes[3], q, largo))
            if partes == ["api", "ajustes"]:
                d = json.loads(self.rfile.read(largo).decode("utf-8"))
                if "foundry_data" in d:
                    r = str(d["foundry_data"]).strip().strip('"')
                    if r and not os.path.isdir(os.path.join(r, "modules")) and os.path.isdir(os.path.join(r, "Data", "modules")):
                        r = os.path.join(r, "Data")     # han dado la carpeta de encima
                    if r and not os.path.isdir(os.path.join(r, "modules")):
                        return self._json({"error": f"En «{r}» no hay ninguna carpeta «modules»: no parece la carpeta Data de Foundry."}, 400)
                    bib.guardar_ajustes({"foundry_data": r or None})
                if isinstance(d.get("visibilidad"), dict):
                    bib.guardar_ajustes({"visibilidad": {k: v for k, v in d["visibilidad"].items() if k in VISIBILIDAD and v in PERMISO}})
                return self._json({"ok": True})
            if partes[:2] == ["api", "trabajos"] and len(partes) == 4:
                t = TRABAJOS.get(urllib.parse.unquote(partes[3]))
                if t and partes[2] == "cancelar" and not t["terminado"]:
                    t["cancelar"] = True; t["fase"] = "Cancelando…"
                elif t and partes[2] == "quitar" and t["terminado"]:
                    TRABAJOS.pop(urllib.parse.unquote(partes[3]), None)
                return self._json({"ok": True})
            if partes == ["api", "construir_varios"]:
                ids = json.loads(self.rfile.read(largo).decode("utf-8")).get("ids", [])
                ps = [p for p in self._proyectos() if p["id"] in ids]
                return self._json({"id": _construir_varios(ps, "construir-varios", f"Construir {len(ps)} aventuras")} if ps else {"error": "No hay proyectos que construir"})
            if partes[:2] == ["api", "reextraer"] and len(partes) == 3:
                c = self._carpeta(partes[2])
                pr = _leer(os.path.join(c, "proyecto.json")) if c else None
                fuente = pr and informe.pdf_de(c, pr)
                if not fuente:
                    return self._json({"error": "No se encuentra el PDF del proyecto: súbelo otra vez"}, 404)
                pid = os.path.basename(c)
                if pid in TRABAJOS and not TRABAJOS[pid].get("terminado"):
                    return self._json({"error": "El proyecto ya se está convirtiendo"}, 409)
                _lanzar(pid, fuente, c, {"juego": pr.get("juego") or "aventuras", "para": pr.get("construir_para"), "ocr": "auto", "imagenes_on": True},
                        extra={k: pr[k] for k in ("codex", "crear", "descripcion", "portada") if pr.get(k)}, titulo=pr.get("titulo"))
                return self._json({"id": pid})
            if partes[:2] == ["api", "restaurar"] and len(partes) == 3:
                n = urllib.parse.unquote(partes[2])
                if n not in [x["nombre"] for x in self._papelera()]:
                    return self._json({"error": "Ya no está en la papelera"}, 404)
                destino = os.path.join(self.servidor_carpeta, re.sub(r"-\d{8}-\d{6}$", "", n))
                if os.path.exists(destino):
                    return self._json({"error": "Ya hay otro proyecto con ese nombre"}, 409)
                shutil.move(os.path.join(self.servidor_carpeta, ".papelera", n), destino)
                return self._json({"ok": True})
            if partes == ["api", "papelera", "vaciar"]:
                for x in self._papelera():
                    shutil.rmtree(os.path.join(self.servidor_carpeta, ".papelera", x["nombre"]))
                return self._json({"ok": True})
            if partes[:2] == ["api", "construir"] and len(partes) == 3:
                c = self._carpeta(partes[2])
                if not c:
                    return self._json({"error": "proyecto no encontrado"}, 404)
                crear = q.get("crear", [None])[0]
                with CANDADO:
                    destino, z = co.construir(c, progreso=lambda *a, **k: None, crear=crear if crear in ("modulo", "mundo", "ambos") else None)
                nombres = [os.path.basename(x) for x in (destino if isinstance(destino, list) else [destino])]
                return self._json({"ok": True, "modulo": ", ".join(nombres), "zip": os.path.basename(z or ""),
                                   "crear": crear or _leer(os.path.join(c, "proyecto.json")).get("crear") or "modulo"})
            if partes[:2] == ["api", "instalar"] and len(partes) == 3:
                c = self._carpeta(partes[2])
                destinos = self._modulos(c) if c else []
                if not destinos:
                    return self._json({"error": "Primero construye el módulo"}, 404)
                ruta, falta = _destino_foundry(q)
                if falta:
                    return self._json(falta, 404)
                from . import mundo as mu
                u = self._ultima(c) or {}
                hechos = [co.instalar_modulo(d, ruta) for d in destinos] if not u.get("mundos") or u.get("solo_mundo") is not True else []
                hechos += [mu.instalar(m, ruta) for m in u.get("mundos", [])]
                return self._json({"ok": True, "ruta": ", ".join(hechos)})
            if partes[:2] == ["api", "actualizar"]:
                msgs = []
                with CANDADO:
                    hecho, _ = sistema.actualizar(forzar=bool(q.get("forzar")), progreso=lambda *a, **k: msgs.append(" ".join(map(str, a)).strip()))
                return self._json({"mensajes": msgs, "actualizado": hecho})
            if partes[:2] == ["api", "actualizar_app"]:
                msgs = []
                if any(not t.get("terminado") for t in TRABAJOS.values()):
                    return self._json({"ok": False, "mensaje": "Hay una extracción en marcha: espera a que termine."})
                with CANDADO:
                    r = aplicacion.actualizar(progreso=lambda *a, **k: msgs.append(" ".join(map(str, a)).strip()))
                r["mensajes"] = msgs
                if r.get("ok") and r.get("reiniciar") == "proceso":
                    threading.Thread(target=aplicacion.reiniciar_proceso, daemon=True).start()
                elif r.get("ok") and r.get("reiniciar") == "script":
                    threading.Timer(1.0, lambda: os._exit(0)).start()
                return self._json(r)
            if partes[:2] == ["api", "reenlazar"] and len(partes) == 3:
                c = self._carpeta(partes[2])
                if not c:
                    return self._json({"error": "proyecto no encontrado"}, 404)
                with CANDADO:
                    return self._json(_reenlazar(c))
            if partes[:2] == ["api", "reenlazar_todos"]:
                out = []
                with CANDADO:
                    for p in self._proyectos():
                        try:
                            out.append(_reenlazar(p["carpeta"]))
                        except Exception as e:  # noqa: BLE001
                            out.append({"titulo": p["titulo"], "error": str(e)})
                return self._json({"proyectos": out})
            if partes[:2] == ["api", "abrir"] and len(partes) == 3:
                c = self._carpeta(partes[2])
                if c:
                    import subprocess, sys as _s
                    if os.name == "nt":
                        os.startfile(c)  # noqa: S606
                    else:
                        subprocess.Popen(["open" if _s.platform == "darwin" else "xdg-open", c], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                return self._json({"ok": bool(c)})
            if partes[:2] == ["api", "borrar"] and len(partes) == 3:
                c = self._carpeta(partes[2])
                if not c or not os.path.exists(os.path.join(c, "proyecto.json")) and not any(f.endswith(".pdf") for f in os.listdir(c)):
                    return self._json({"error": "proyecto no encontrado"}, 404)
                if partes[2] in TRABAJOS and not TRABAJOS[partes[2]].get("terminado"):
                    return self._json({"error": "El proyecto se está extrayendo"}, 409)
                papelera = os.path.join(self.servidor_carpeta, ".papelera")
                os.makedirs(papelera, exist_ok=True)
                nombre = f"{os.path.basename(c)}-{time.strftime('%Y%m%d-%H%M%S')}"
                shutil.move(c, os.path.join(papelera, nombre))
                return self._json({"ok": True, "papelera": nombre})
            if partes[:2] == ["api", "codex"] and len(partes) == 4 and partes[2] in ("convertir", "descargar"):
                ident = urllib.parse.unquote(partes[3])
                e = next((x for x in codex.leer_cache().get("entradas", []) if x["slug"] == ident), None)
                if not e:
                    return self._json({"error": "Aventura no encontrada en el catálogo (actualízalo)"}, 404)
                if partes[2] == "descargar":
                    archivo = codex.descargar(e)
                    pdfs = codex.abrir_paquete(archivo)
                    return self._json({"ok": True, "archivo": archivo, "pdfs": [{k: p[k] for k in ("nombre", "paginas", "tam")} for p in pdfs]})
                j = q.get("juego", [e.get("juego") or "aventuras"])[0]
                origen = j.split(">")[0] if j.split(">")[0] in ("aventuras", "cronicas") else "aventuras"
                para = j.split(">")[1] if ">" in j and j.split(">")[1] in ("aventuras", "cronicas", "ambos") else None
                pid = _lanzar_codex(self.servidor_carpeta, e, {"juego": origen, "para": para, "ocr": q.get("ocr", ["auto"])[0],
                                                               "imagenes_on": not q.get("sin_imagenes", [""])[0], "pdf": q.get("pdf", [None])[0]})
                return self._json({"id": pid})
            if partes[:2] == ["api", "codex"] and partes[2:3] == ["visto"]:
                codex.marcar_visto()
                return self._json({"ok": True})
            if partes[:2] == ["api", "codex"] and partes[2:3] == ["carpeta"]:
                import subprocess, sys as _s
                d = os.path.join(codex.CARPETA, "descargas"); os.makedirs(d, exist_ok=True)
                if os.name == "nt":
                    os.startfile(d)  # noqa: S606
                else:
                    subprocess.Popen(["open" if _s.platform == "darwin" else "xdg-open", d], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                return self._json({"ok": True})
            if partes[:2] == ["api", "biblioteca"] and partes[2:3] == ["ajustes"]:
                bib.guardar_ajustes({"biblioteca_automatica": q.get("automatica", ["1"])[0] == "1"})
                return self._json(bib.estado())
            if partes[:2] == ["api", "biblioteca"] and partes[2:3] == ["quitar"] and len(partes) == 5:
                with CANDADO:
                    bib.quitar(partes[3], urllib.parse.unquote(partes[4]))
                return self._json(bib.estado())
            if partes[:2] == ["api", "biblioteca"] and partes[2:3] == ["instalar"] and len(partes) == 4:
                ruta, falta = _destino_foundry(q)
                return self._json(falta, 404) if falta else self._json({"ok": True, "ruta": bib.instalar(partes[3], ruta)})
            if partes[:2] == ["api", "biblioteca"] and partes[2:3] == ["reconstruir"]:
                return self._json({"id": _construir_varios(self._proyectos(), "biblioteca", "Reconstruir todas las aventuras", True)})
            if partes[:2] == ["api", "cerrar"]:
                threading.Timer(0.5, lambda: os._exit(0)).start()
                return self._json({"ok": True})
            self.send_error(404)
        except Exception as e:  # noqa: BLE001
            traceback.print_exc()
            return self._json({"error": str(e)}, 500)

    # ------------------------------------------------------------ imágenes del editor
    def _imagen(self, c, accion, q, largo):
        assets = os.path.join(c, "assets"); os.makedirs(assets, exist_ok=True)
        if accion == "subir":
            if largo > 80 * 1024 * 1024:
                return {"error": "La imagen es demasiado grande (máx. 80 MB)"}
            datos = self.rfile.read(largo)
        else:
            datos = json.loads(self.rfile.read(largo).decode("utf-8"))
        try:
            if accion == "subir":
                return laminas.subir(assets, datos, q.get("nombre", ["imagen"])[0])
            if accion == "editar":
                return laminas.editar(assets, datos["archivo"], **{k: datos[k] for k in ("giro", "recorte", "brillo", "contraste", "gris", "invertir", "espejo", "nitidez") if k in datos})
            if accion == "unir":
                return laminas.unir(assets, datos["piezas"], datos.get("fondo") or "#ffffff")
            if accion == "cuadricula":
                return laminas.cuadricula(assets, datos["archivo"], datos.get("casilla"))
            if accion == "muros":
                return laminas.muros(assets, datos["archivo"], **{k: datos[k] for k in ("umbral", "grosor", "detalle", "minimo", "casilla", "ox", "oy") if datos.get(k) is not None})
            if accion == "pagina":
                pdf = informe.pdf_de(c, _leer(os.path.join(c, "proyecto.json")))
                if not pdf:
                    return {"error": "No se encuentra el PDF del proyecto"}
                return laminas.recorte_pagina(pdf, int(datos["pag"]), datos.get("recorte"), assets, datos.get("ppp", 220))
        except (ValueError, KeyError, TypeError) as e:
            return {"error": str(e) or "Datos no válidos"}
        return {"error": "Acción desconocida"}

    # ------------------------------------------------------------ util
    def _modulo(self, c):
        """El último módulo construido (puede haber uno para Aventuras y otro para Crónicas)."""
        ms = [os.path.join(c, d) for d in os.listdir(c) if d.startswith("marca-") and os.path.isfile(os.path.join(c, d, "module.json"))]
        return max(ms, key=lambda m: os.path.getmtime(os.path.join(m, "module.json"))) if ms else None

    def _ultima(self, c):
        try:
            with open(os.path.join(c, "ultima_construccion.json"), encoding="utf-8") as f:
                u = json.load(f)
            return u if all(os.path.isdir(m) for m in u.get("modulos", [])) else None
        except (OSError, ValueError):
            return None

    def _modulos(self, c):
        """Los módulos de la última construcción (dos si se construyó para los dos reglamentos)."""
        u = self._ultima(c)
        if u:
            return u["modulos"]
        ms = [os.path.join(c, d) for d in os.listdir(c) if d.startswith("marca-") and os.path.isfile(os.path.join(c, d, "module.json"))]
        if not ms:
            return []
        t = max(os.path.getmtime(os.path.join(m, "module.json")) for m in ms)
        return [m for m in ms if t - os.path.getmtime(os.path.join(m, "module.json")) < 120]

    def _zip(self, c):
        u = self._ultima(c)
        if u and u.get("zip") and os.path.exists(u["zip"]):
            return u["zip"]
        ms = self._modulos(c)
        if len(ms) > 1:
            ambos = [os.path.join(c, f) for f in os.listdir(c) if f.endswith("-ambos.zip")]
            if ambos:
                return max(ambos, key=os.path.getmtime)
        m = self._modulo(c)
        return m + ".zip" if m and os.path.exists(m + ".zip") else None

    def _resumen(self, d, c, pj):
        """Datos de un proyecto para la lista; solo se vuelve a leer proyecto.json si ha cambiado."""
        st = os.stat(pj); clave = (st.st_mtime_ns, st.st_size)
        if _CACHE_PROY.get(c, (None,))[0] != clave:
            try:
                p = _leer(pj)
                ref_p = p.get("referencia") or {}
                r = {"id": d, "titulo": p.get("titulo") or d, "carpeta": c, "actores": len(p.get("actores", [])), "objetos": len(p.get("objetos", [])),
                     "para": {"cronicas": "Crónicas", "ambos": "los dos reglamentos", "aventuras": "Aventuras"}.get(p.get("construir_para") or p.get("juego") or "aventuras"),
                     "referencia": f"{ref_p.get('version', '')} {ref_p.get('commit', '')}".strip(), "codex": p.get("codex"), "codigo": p.get("codigo"),
                     "mapas": sum(1 for i in p.get("imagenes", []) if i.get("tipo") == "mapa"), "fuente": bool(informe.pdf_de(c, p)), "fecha": st.st_mtime}
            except Exception:  # noqa: BLE001  (un proyecto estropeado no impide ver los demás)
                r = None
            _CACHE_PROY[c] = (clave, r)
        return _CACHE_PROY[c][1]

    def _proyectos(self):
        out = []
        base = self.servidor_carpeta
        for d in os.listdir(base):
            c = os.path.join(base, d); pj = os.path.join(c, "proyecto.json")
            if d.startswith(".") or not os.path.exists(pj):
                continue
            r = self._resumen(d, c, pj)
            if not r:
                continue
            z = self._zip(c); u = self._ultima(c) or {}
            out.append({**r, "zip": bool(z), "pendiente": bool(z) and r["fecha"] > os.path.getmtime(z) + 1, "tipo": "mundo" if u.get("solo_mundo") else "modulo"})
        return sorted(out, key=lambda p: -p["fecha"])

    def _papelera(self):
        base = os.path.join(self.servidor_carpeta, ".papelera"); out = []
        for n in (os.listdir(base) if os.path.isdir(base) else []):
            try:
                titulo = _leer(os.path.join(base, n, "proyecto.json")).get("titulo")
            except (OSError, ValueError):
                titulo = None
            m = re.search(r"-(\d{8}-\d{6})$", n)
            out.append({"nombre": n, "titulo": titulo or n, "fecha": time.mktime(time.strptime(m.group(1), "%Y%m%d-%H%M%S")) if m else 0})
        return sorted(out, key=lambda x: -x["fecha"])


def _lanzar(pid, pdf, carpeta, opciones, preparar=None, extra=None, titulo=None):
    """Extrae y construye en segundo plano. `preparar(salida)` (opcional) se ejecuta antes —p. ej. descargar del Códex— y
    devuelve la ruta del PDF; `extra` son datos que se guardan en proyecto.json (de dónde viene la aventura…)."""
    estado = {"fase": "Descargando…" if preparar else "Extrayendo…", "mensajes": [], "terminado": False, "error": None, "inicio": time.time(), "titulo": titulo}
    TRABAJOS[pid] = estado
    def salida(*a, **k):
        if estado.get("cancelar") and threading.current_thread() is estado["hilo"]:
            raise Cancelado()
        t = " ".join(str(x) for x in a).strip()
        if t:
            if k.get("end") == "\r" and estado["mensajes"] and estado["mensajes"][-1].startswith("…"):
                estado["mensajes"][-1] = "…" + t
            else:
                estado["mensajes"].append(("…" if k.get("end") == "\r" else "") + t)
                if estado.get("progreso") == 100:      # las páginas ya están leídas: el resto de etapas no tiene porcentaje
                    estado["progreso"] = None
            m = re.search(r"p[aá]gina\s+(\d+)\s*(?:/|de)\s*(\d+)", t)
            if m and int(m.group(2)):
                estado["progreso"] = round(100 * int(m.group(1)) / int(m.group(2)))
    def trabajo():
        os.makedirs(carpeta, exist_ok=True)
        reg = Registro(os.path.join(carpeta, "registro.txt"), salida=salida)
        reg.tty = True     # para ver el progreso página a página
        datos_extra = dict(extra or {})
        try:
            ruta_pdf = pdf
            if preparar:
                ruta_pdf, mas = preparar(salida)
                datos_extra.update(mas or {})
            anterior = os.path.join(carpeta, "proyecto.json")
            if os.path.exists(anterior):    # se rehace desde cero: lo corregido en el editor se guarda aparte
                shutil.copy2(anterior, os.path.join(carpeta, "proyecto-anterior.json"))
            with _turno(estado, "Extrayendo"):
                ex.extraer(ruta_pdf, carpeta, juego=opciones["juego"], ocr=opciones["ocr"], imagenes_on=opciones["imagenes_on"],
                           ref=sistema.cargar_referencia(), progreso=reg, forzar=True)
                rp = os.path.join(carpeta, "proyecto.json")
                if opciones.get("para") or datos_extra:    # que el editor y «Construir módulo» recuerden la elección
                    pj = json.load(open(rp, encoding="utf-8"))
                    if opciones.get("para"):
                        pj["construir_para"] = opciones["para"]
                    pj.update(datos_extra); codex.arreglar_titulo(pj, (datos_extra.get("codex") or {}).get("titulo"))
                    with open(rp, "w", encoding="utf-8") as f:
                        json.dump(pj, f, ensure_ascii=False, indent=1)
                informe.generar(carpeta)
                estado["fase"] = "Construyendo el módulo"; estado["progreso"] = None
                co.construir(carpeta, progreso=salida, para=opciones.get("para"))
            estado["fase"] = "Listo"
        except Cancelado:
            estado["error"] = "Cancelado"
        except Exception as e:  # noqa: BLE001
            estado["error"] = str(e).splitlines()[0] if str(e) else type(e).__name__
            reg.lineas.append(traceback.format_exc()); reg.guardar()
        estado["terminado"] = True
        estado["duracion"] = round(time.time() - estado["inicio"])
    estado["hilo"] = threading.Thread(target=trabajo, daemon=True); estado["hilo"].start()


def _construir_varios(proyectos, pid, titulo, biblioteca=None):
    """Construye varios proyectos, uno detrás de otro, con la versión actual de la herramienta y de los compendios."""
    if pid in TRABAJOS and not TRABAJOS[pid]["terminado"]:
        return pid
    estado = {"fase": "Construyendo", "mensajes": [], "terminado": False, "error": None, "inicio": time.time(), "progreso": 0, "titulo": titulo}
    TRABAJOS[pid] = estado
    def trabajo():
        hechos, fallos = 0, []
        try:
            for k, p in enumerate(proyectos):
                estado["mensajes"].append(f"[{k + 1}/{len(proyectos)}] {p['titulo']}")
                try:
                    with _turno(estado, "Construyendo"):
                        co.construir(p["carpeta"], progreso=lambda *a, **kw: None, biblioteca=biblioteca)
                    hechos += 1
                except Exception as e:  # noqa: BLE001
                    fallos.append(p["titulo"]); estado["mensajes"].append(f"   ✘ {e}")
                estado["progreso"] = round(100 * (k + 1) / max(1, len(proyectos)))
            estado["mensajes"].append(f"{hechos} de {len(proyectos)} aventuras construidas" + (f"; con errores: {', '.join(fallos)}" if fallos else ""))
            if fallos:
                estado["error"] = f"Han fallado {len(fallos)}: {', '.join(fallos)}"
        except Cancelado:
            estado["error"] = f"Cancelado ({hechos} construidas)"
        estado["fase"] = "Listo"; estado["terminado"] = True; estado["duracion"] = round(time.time() - estado["inicio"])
    threading.Thread(target=trabajo, daemon=True).start()
    return pid


def preparar_codex(e, carpeta, opciones):
    """→ función que descarga una aventura del Códex y elige su PDF principal (el resto de PDF del paquete van a «extras»)."""
    def preparar(salida):
        archivo = codex.descargar(e, progreso=salida)
        pdfs = codex.abrir_paquete(archivo, progreso=salida)
        if not pdfs:
            raise RuntimeError("El archivo descargado no contiene ningún PDF")
        elegido = next((p for p in pdfs if p["nombre"] == opciones.get("pdf")), pdfs[0])
        os.makedirs(carpeta, exist_ok=True)
        for viejo in os.listdir(carpeta):
            if viejo.lower().endswith(".pdf"):
                os.remove(os.path.join(carpeta, viejo))
        destino = os.path.join(carpeta, re.sub(r"[^\w\-. ]+", "_", elegido["nombre"]))
        shutil.copy2(elegido["ruta"], destino)
        otros = [p for p in pdfs if p is not elegido]
        if otros:
            os.makedirs(os.path.join(carpeta, "extras"), exist_ok=True)
            for p in otros:
                shutil.copy2(p["ruta"], os.path.join(carpeta, "extras", p["nombre"]))
            salida(f"Se convierte «{elegido['nombre']}» ({elegido['paginas']} pág.); los otros PDF del paquete están en la carpeta extras: "
                   + ", ".join(p["nombre"] for p in otros))
        return destino, {"codex": {"slug": e["slug"], "titulo": e["titulo"], "url": e["url"], "archivo": e.get("descarga"), "pdf": elegido["nombre"],
                                   "otros": [p["nombre"] for p in otros], "fecha": time.strftime("%Y-%m-%d")}}
    return preparar


def _lanzar_codex(base, e, opciones):
    """Descarga una aventura del Códex y la convierte."""
    pid = re.sub(r"[^A-Za-z0-9_\-]+", "-", codex.norm(e["slug"]).replace(" ", "-"))[:60].strip("-") or "codex"
    carpeta = os.path.join(base, pid)
    if pid in TRABAJOS and not TRABAJOS[pid]["terminado"]:
        return pid
    _lanzar(pid, None, carpeta, opciones, preparar=preparar_codex(e, carpeta, opciones), extra={}, titulo=e["titulo"])
    return pid


def lanzar(carpeta=None, puerto=8765, abrir=True):
    carpeta = os.path.abspath(carpeta or os.path.join(os.path.expanduser("~"), "marca2foundry-proyectos"))
    os.makedirs(carpeta, exist_ok=True)
    Manejador.servidor_carpeta = carpeta
    # ¿ya está abierta? (doble clic otra vez en el ejecutable): se abre el navegador en la que hay
    for p in range(puerto, puerto + 20):
        try:
            import urllib.request as _ur
            with _ur.urlopen(f"http://127.0.0.1:{p}/api/ping", timeout=0.4) as r:
                if json.loads(r.read().decode()).get("app") == "marca2foundry":
                    url = f"http://127.0.0.1:{p}/"
                    print(f"marca2foundry ya está abierto en {url}")
                    if abrir:
                        webbrowser.open(url)
                    return
        except Exception:  # noqa: BLE001
            continue
    srv = None
    for p in range(puerto, puerto + 20):
        try:
            srv = ThreadingHTTPServer(("127.0.0.1", p), Manejador); break
        except OSError:
            continue
    if not srv:
        raise RuntimeError("No hay ningún puerto libre entre %d y %d" % (puerto, puerto + 19))
    url = f"http://127.0.0.1:{srv.server_address[1]}/"
    print(f"marca2foundry: interfaz en {url}\n  proyectos en {carpeta}\n  (cierra esta ventana o pulsa Ctrl+C para salir)")
    threading.Thread(target=sistema.comprobar_al_iniciar, kwargs={"progreso": lambda *a, **k: None}, daemon=True).start()
    if abrir:
        threading.Timer(0.8, lambda: webbrowser.open(url)).start()
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        print("\nAdiós.")
