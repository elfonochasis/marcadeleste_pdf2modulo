"""Interfaz gráfica: una página local (http://127.0.0.1) donde se arrastra el PDF, se sigue el progreso, se revisa en el editor
y se descarga o instala el módulo. Solo usa la biblioteca estándar de Python; no expone nada fuera del propio ordenador."""
import collections, contextlib, glob, json, os, re, secrets, shutil, sys, threading, time, traceback, urllib.parse, webbrowser
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler

from . import almacen, aprender, aventuras, ia, extraer as ex, construir as co, informe, sistema, aplicacion, enriquecer, codex, laminas, liga_web, reproceso, biblioteca as bib
from .pagina import PAGINA
from .foundry import nombre_zip, PERMISO, slug, VISIBILIDAD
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


class Peticion(Exception):
    """La petición no se puede atender: se contesta con el mensaje y el código, sin anotarlo como un fallo del programa."""
    def __init__(self, texto, codigo=400, **mas):
        super().__init__(texto); self.codigo = codigo; self.mas = mas


@contextlib.contextmanager
def _en_turno():
    """Para lo que se hace mientras el navegador espera: si hay otro trabajo en marcha se dice cuál y la página lo vuelve a intentar."""
    if not CANDADO.acquire(timeout=0.8):
        t = next((t for t in list(TRABAJOS.values()) if not t.get("terminado") and t.get("fase") != "En cola"), None)
        raise Peticion("Está ocupado con otro trabajo", 409, ocupado=(t or {}).get("titulo") or "otro trabajo")
    try:
        yield
    finally:
        CANDADO.release()


def _titulo_zip(t):
    return slug(t or "proyecto", 60) + "-proyecto.zip"


def _reenlazar(c):
    with open(os.path.join(c, "proyecto.json"), encoding="utf-8") as f:
        pr = json.load(f)
    res = enriquecer.reenlazar(pr, sistema.cargar_referencia())
    almacen.guardar_proyecto(c, pr, "enlaces")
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
    with CANDADO_PORTADA:                 # la miniatura sale del original: no hay que esperar a la portada grande
        im = mundo.imagen_portada(assets, _leer(pj), progreso=lambda *a, **k: None, lado=900)
        if im is None:
            return None
        im.thumbnail((420, 840)); im.convert("RGB").save(mini + ".tmp", "WEBP", quality=84); os.replace(mini + ".tmp", mini)
        return mini


def _diagnostico():
    out = []
    def l(ok, texto, ayuda=""):
        out.append({"ok": bool(ok), "texto": texto, "ayuda": ayuda})
    node = binario("node")
    l(node, "Node.js (compila los compendios)", "Instala Node.js 18+ desde nodejs.org")
    tess = binario("tesseract")
    from . import ocr
    l(tess or ocr.disponible(), "OCR para PDF escaneados y números de los mapas: " + ("Tesseract" if tess else "el incluido en el programa (más lento que Tesseract)"),
      "Instala onnxruntime (pip install onnxruntime) para usar el OCR incluido, o Tesseract con el idioma español")
    ref = sistema.cargar_referencia()
    v = (ref.get("sistema") or {}).get("version")
    l(bool(ref), f"Referencia del sistema La Marca del Este {v or ''}".strip(), "Pulsa «Actualizar compendios»")
    fd, elegida = _carpeta_foundry()
    l(fd and os.path.isdir(fd), "Carpeta de datos de Foundry", "Indícala arriba, en «Foundry»")
    return {"requisitos": out, "foundry": fd, "foundry_elegida": elegida}


CSP = ("default-src 'self'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline'; img-src 'self' data: blob:; font-src 'self' data:; connect-src 'self' blob: data:; "
       "object-src 'none'; base-uri 'none'; form-action 'self'; frame-ancestors 'none'")


def _pagina_error(titulo, texto, boton=""):
    from html import escape
    from .estilo import CSS, JS_TEMA
    return (f'<!doctype html><html lang="es"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{escape(titulo)}</title><script>{JS_TEMA}</script>'
            f'<style>{CSS}main{{max-width:560px;margin:12vh auto;padding:0 20px}}main p{{margin:12px 0 20px;white-space:pre-wrap}}</style></head><body><main><h1>{escape(titulo)}</h1><p>{escape(texto)}</p>{boton}<a class="b" href="/">Volver a los proyectos</a></main></body></html>')


class Servidor(ThreadingHTTPServer):
    daemon_threads = True

    def handle_error(self, request, client_address):
        if not isinstance(sys.exc_info()[1], (ConnectionError, TimeoutError)):      # el navegador ha cerrado la conexión: no es un error
            almacen.anotar_error("servidor")


class Manejador(BaseHTTPRequestHandler):
    servidor_carpeta = None
    timeout = 120            # una conexión parada no se queda un hilo para siempre
    server_version, sys_version = "marca2foundry", ""

    def log_message(self, *a):
        pass

    def _permitido(self):
        """Solo se atiende a esta misma página: ni otra web abierta en el navegador ni otro programa web de este ordenador pueden dar órdenes."""
        def local(h):
            return (urllib.parse.urlparse("//" + h).hostname or "") in ("127.0.0.1", "localhost", "::1")
        origen, host = self.headers.get("Origin"), self.headers.get("Host") or ""
        ajena = self.headers.get("Sec-Fetch-Site") in ("cross-site", "same-site") and not (self.command == "GET" and self.headers.get("Sec-Fetch-Mode") == "navigate" and not self.path.startswith("/api/"))
        if local(host) and not ajena and (not origen or urllib.parse.urlparse(origen).netloc == host):
            return True
        self.close_connection = True; self.send_error(403); return False

    def end_headers(self):
        self.send_header("X-Content-Type-Options", "nosniff"); self.send_header("X-Frame-Options", "DENY"); self.send_header("Referrer-Policy", "no-referrer"); self.send_header("Cross-Origin-Resource-Policy", "same-origin")
        super().end_headers()

    def _largo(self):
        t = (self.headers.get("Content-Length") or "0").strip()
        if not re.fullmatch(r"\d{1,12}", t):
            self.close_connection = True; raise Peticion("Petición no válida")
        return int(t)

    def _datos(self, maximo=200 << 20, tipo=dict):
        """El JSON de la petición, comprobado."""
        n = self._largo()
        if n > maximo:
            self.close_connection = True; raise Peticion("Los datos son demasiado grandes", 413)
        try:
            d = json.loads(self.rfile.read(n).decode("utf-8") or "{}")
        except (ValueError, UnicodeDecodeError) as e:
            raise Peticion("Los datos recibidos no se entienden") from e
        if not isinstance(d, tipo):
            raise Peticion("Los datos recibidos no son los esperados")
        return d

    def _espera(self, ficha):
        c = os.path.join(self.servidor_carpeta, ".esperas", ficha)
        return c if re.fullmatch(r"[0-9a-f]{16}", ficha) and os.path.isfile(os.path.join(c, "espera.json")) else None

    def _empezar(self, c, espera, partes, reemplazar):
        """Convierte el PDF que espera en la carpeta `c`: entero o, con `partes` ([{"titulo", "paginas"}]), un proyecto por cada una.
        Si ya hay proyectos con ese nombre no toca nada y lo dice (con la ficha de la espera, para poder repetirlo con `reemplazar`)."""
        origen, base, hacer = os.path.join(c, "a.pdf"), os.path.splitext(espera["nombre"])[0], []
        if not isinstance(partes, list) or len(partes) > 40 or not all(isinstance(p, dict) for p in partes):
            raise Peticion("Las partes elegidas no se entienden")
        for p in partes:
            titulo = " ".join(str(p.get("titulo") or "").split())[:90]
            try:
                pags = aventuras.paginas_de(str(p.get("paginas") or ""), espera["paginas"])
            except ValueError as e:
                return {"error": (f"«{titulo}»: " if titulo else "") + str(e), "codigo": 400}
            hacer.append((slug(titulo or f"{base} pag {pags[0]}-{pags[-1]}", 50), titulo or f"{base} (págs. {aventuras.rango(pags)})", titulo, pags))
        hacer = hacer or [(slug(base, 50), base, "", None)]
        repes = [x for x, n in collections.Counter(h[0] for h in hacer).items() if n > 1]
        if repes:
            return {"error": "Hay dos aventuras con el mismo título: cámbialo en una.", "codigo": 400}
        for pid, nombre, _, _ in hacer:
            if pid in TRABAJOS and not TRABAJOS[pid].get("terminado"):
                return {"error": f"«{nombre}» ya se está convirtiendo", "codigo": 409}
        ya = [pid for pid, *_ in hacer if os.path.exists(os.path.join(self.servidor_carpeta, pid, "proyecto.json"))]
        if ya and not reemplazar:
            return {"existe": True, "titulo": "», «".join((self._resumen(p, os.path.join(self.servidor_carpeta, p), os.path.join(self.servidor_carpeta, p, "proyecto.json")) or {}).get("titulo") or p for p in ya), "espera": os.path.basename(c)}
        for pid, nombre, titulo, pags in hacer:
            carpeta = os.path.join(self.servidor_carpeta, pid); os.makedirs(carpeta, exist_ok=True)
            for viejo in os.listdir(carpeta):
                if viejo.lower().endswith(".pdf"):
                    os.remove(os.path.join(carpeta, viejo))
            if pags:
                pdf = aventuras.recortar(origen, pags, os.path.join(carpeta, pid + ".pdf"), titulo)
            else:
                pdf = os.path.join(carpeta, re.sub(r"[^\w\-. ]+", "_", espera["nombre"]).strip() or "aventura.pdf"); os.replace(origen, pdf)
            _lanzar(pid, pdf, carpeta, espera["opciones"], titulo=nombre)
        return {"id": hacer[0][0], "ids": [h[0] for h in hacer]}

    def _recibir(self, ruta, maximo, que):
        """Guarda en el disco el archivo que se sube, y comprueba que ha llegado entero."""
        n = self._largo()
        if n > maximo:
            self.close_connection = True; raise Peticion(f"{que} es demasiado grande (máx. {maximo >> 20} MB)", 413)
        if shutil.disk_usage(os.path.dirname(ruta)).free < n + (200 << 20):
            self.close_connection = True; raise Peticion("No queda sitio en el disco. Libera espacio en Ajustes o en el ordenador.", 507)
        falta = n
        with open(ruta, "wb") as f:
            while falta > 0:
                t = self.rfile.read(min(1 << 20, falta))
                if not t:
                    break
                f.write(t); falta -= len(t)
        if falta or not n:
            raise Peticion("El archivo no ha llegado entero. Vuelve a subirlo.")

    def _fallo(self, e):
        """Contesta a un error: los previstos, con su mensaje; los demás se anotan en el registro."""
        if isinstance(e, Peticion):
            return self._json({"error": str(e), **e.mas}, e.codigo)
        if isinstance(e, almacen.DatoInvalido):
            return self._json({"error": str(e)}, 400)
        almacen.anotar_error(f"{self.command} {self.path.split('?')[0]}")
        try:
            return self._json({"error": str(e) or type(e).__name__}, 500)
        except OSError:
            pass

    def _json(self, datos, codigo=200):
        cuerpo = json.dumps(datos, ensure_ascii=False).encode("utf-8")
        self.send_response(codigo); self.send_header("Content-Type", "application/json; charset=utf-8"); self.send_header("Content-Length", str(len(cuerpo)))
        self.end_headers(); self.wfile.write(cuerpo)

    def _html(self, texto, codigo=200):
        cuerpo = texto.encode("utf-8")
        self.send_response(codigo); self.send_header("Content-Type", "text/html; charset=utf-8"); self.send_header("Content-Length", str(len(cuerpo)))
        self.send_header("Content-Security-Policy", CSP); self.send_header("Cache-Control", "no-store")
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
                return self._json({"visibilidad": bib.ajustes().get("visibilidad") or {}, "reprocesar_solo": bool(bib.ajustes().get("reprocesar_solo"))})
            if partes == ["api", "aprendido"]:
                return self._json(aprender.estado())
            if partes[:2] == ["api", "ia"] and len(partes) in (2, 3):
                r = ia.estado()
                if len(partes) == 3:                       # cuánto texto se mandaría
                    c = self._carpeta(partes[2])
                    if not c:
                        return self._json({"error": "proyecto no encontrado"}, 404)
                    r["caracteres"] = sum(len(p.texto) for p in ia.parrafos(almacen.leer(os.path.join(c, "proyecto.json"))))
                return self._json(r)
            if partes == ["api", "espacio"]:
                return self._json(almacen.espacio(self.servidor_carpeta, codex.CARPETA))
            if partes == ["api", "informe"]:
                d = _diagnostico(); import platform
                t = almacen.informe([f"marca2foundry {aplicacion.version_actual()} ({aplicacion.modo()})", f"{platform.platform()}, Python {platform.python_version()}", time.strftime("%Y-%m-%d %H:%M"), ""]
                                    + [("sí  " if r["ok"] else "NO  ") + r["texto"] for r in d["requisitos"]]).encode("utf-8")
                self.send_response(200); self.send_header("Content-Type", "text/plain; charset=utf-8"); self.send_header("Content-Length", str(len(t)))
                self.send_header("Content-Disposition", 'attachment; filename="informe-marca2foundry.txt"'); self.end_headers(); self.wfile.write(t); return
            if partes[:2] == ["api", "historial"] and len(partes) == 3:
                c = self._carpeta(partes[2])
                return self._json(almacen.historial(c) if c else {"error": "proyecto no encontrado"}, 200 if c else 404)
            if partes[:2] == ["api", "exportar"] and len(partes) == 3:
                c = self._carpeta(partes[2])
                if not c or not os.path.exists(os.path.join(c, "proyecto.json")):
                    return self.send_error(404)
                pr = _leer(os.path.join(c, "proyecto.json")); z = os.path.join(self.servidor_carpeta, f".exporta-{threading.get_ident()}.zip")
                try:
                    almacen.exportar(c, z, informe.pdf_de(c, pr) if urllib.parse.parse_qs(u.query).get("pdf") else None)
                    return self._archivo(z, descarga=_titulo_zip(pr.get("titulo")))
                finally:
                    if os.path.exists(z):
                        os.remove(z)
            if partes == ["api", "papelera"]:
                return self._json(self._papelera())
            if partes == ["api", "trabajos"]:
                return self._json([{"id": k, **{x: t.get(x) for x in ("fase", "terminado", "error", "duracion", "progreso", "inicio", "liga", "forzar")}, "titulo": t.get("titulo") or k,
                                    "proyecto": not t.get("liga") and bool(self._carpeta(k)), "mensajes": t["mensajes"][-200:]} for k, t in sorted(list(TRABAJOS.items()), key=lambda x: -x[1]["inicio"])])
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
                                   "rar": bool(codex.herramienta_rar()), "trabajos": {k: v.get("terminado") for k, v in list(TRABAJOS.items())}})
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
            if partes[0] == "api" and partes[1:3] == ["biblioteca", "zip"] and len(partes) == 4 and partes[3] in bib.TITULO:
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
            if partes[:2] == ["api", "espera"] and len(partes) == 4 and partes[3].isdigit():      # las miniaturas para elegir páginas
                c = self._espera(partes[2])
                try:
                    return self._archivo(laminas.pagina(os.path.join(c, "a.pdf"), int(partes[3]), os.path.join(c, "pag"), 220)) if c else self.send_error(404)
                except (ValueError, OSError):      # OSError: se ha cancelado mientras se dibujaban
                    return self.send_error(404)
            if partes[:2] == ["api", "donde"] and len(partes) == 4 and partes[3].isdigit():      # el punto de la página del que salió una ficha, un objeto…
                c = self._carpeta(partes[2])
                pdf = c and informe.pdf_de(c, _leer(os.path.join(c, "proyecto.json")))
                if not pdf:
                    return self._json({"error": "No se encuentra el PDF del proyecto"}, 404)
                return self._json(laminas.donde(pdf, int(partes[3]), urllib.parse.parse_qs(u.query).get("t", [""])[0][:3000], ex._dir_cache(c)))
            if partes[0] == "editor" and len(partes) >= 2:
                c = self._carpeta(partes[1])
                if not c or not os.path.exists(os.path.join(c, "proyecto.json")):
                    return self._html(_pagina_error("Este proyecto ya no está", "Puede que se haya movido a la papelera o que se haya cambiado el nombre de su carpeta."), 404) if len(partes) == 2 else self.send_error(404)
                if len(partes) == 2:
                    if not u.path.endswith("/"):
                        self.send_response(301); self.send_header("Location", f"/editor/{partes[1]}/"); self.end_headers(); return
                    try:
                        return self._html(informe.generar(c, servidor_id=partes[1]))
                    except (ValueError, KeyError, TypeError, AttributeError):
                        almacen.anotar_error("abrir el editor")
                        return self._html(_pagina_error("No se puede abrir el proyecto", "Su archivo «proyecto.json» está dañado o le faltan datos. Vuelve a los proyectos y elige «Recuperar la última copia»."), 500)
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
            return self._fallo(e)

    # ------------------------------------------------------------ POST
    def do_POST(self):
        if not self._permitido():
            return
        u = urllib.parse.urlparse(self.path); partes = [p for p in u.path.split("/") if p]; q = urllib.parse.parse_qs(u.query)
        try:
            largo = self._largo()
            if partes[:2] == ["api", "liga"]:
                return None if liga_web.post(self, partes, q, largo) else self.send_error(404)
            if partes[:2] == ["api", "subir"]:
                nombre = os.path.basename(q.get("nombre", ["aventura.pdf"])[0].replace("\\", "/"))
                j = q.get("juego", ["aventuras"])[0]
                opciones = {"juego": j.split(">")[0] if j.split(">")[0] in ("aventuras", "cronicas") else "aventuras",
                            "para": j.split(">")[1] if ">" in j and j.split(">")[1] in ("aventuras", "cronicas", "ambos") else None, "ocr": q.get("ocr", ["auto"])[0], "imagenes_on": not q.get("sin_imagenes", [""])[0]}
                esperas = os.path.join(self.servidor_carpeta, ".esperas")      # un PDF subido, mientras se decide qué páginas se convierten
                for viejo in glob.glob(os.path.join(glob.escape(esperas), "*")):
                    if time.time() - os.path.getmtime(viejo) > 86400:
                        shutil.rmtree(viejo, ignore_errors=True)
                ficha = secrets.token_hex(8); c = os.path.join(esperas, ficha); pdf = os.path.join(c, "a.pdf"); os.makedirs(c); sigue = False
                try:
                    self._recibir(pdf, 600 << 20, "El PDF")
                    with open(pdf, "rb") as f:
                        if f.read(5) != b"%PDF-":
                            return self._json({"error": f"«{nombre}» no es un PDF válido"}, 400)
                    try:
                        ex.abrir_pdf(pdf); n, varias = aventuras.mirar(pdf)
                    except ex.ErrorPDF as e:
                        return self._json({"error": str(e)}, 400)
                    espera = {"nombre": nombre, "opciones": opciones, "paginas": n}; almacen.escribir(os.path.join(c, "espera.json"), espera)
                    r = {"espera": ficha, "paginas": n, "varias": varias} if varias or q.get("elegir") else self._empezar(c, espera, [], bool(q.get("reemplazar")))
                    sigue = "espera" in r
                    return self._json(r, r.pop("codigo", 200))
                finally:
                    if not sigue:
                        shutil.rmtree(c, ignore_errors=True)
            if partes[:2] == ["api", "partir"] and len(partes) == 3:      # lo que se ha elegido para un PDF en espera
                c = self._espera(partes[2])
                if not c:
                    return self._json({"error": "Ha pasado mucho tiempo: vuelve a subir el PDF."}, 404)
                d = self._datos(1 << 20)
                if d.get("cancelar"):
                    shutil.rmtree(c, ignore_errors=True); return self._json({"ok": True})
                r = self._empezar(c, _leer(os.path.join(c, "espera.json")), d.get("partes") or [], bool(d.get("reemplazar")))
                if "espera" not in r and not r.get("error"):
                    shutil.rmtree(c, ignore_errors=True)
                return self._json(r, r.pop("codigo", 200))
            if partes[:2] == ["api", "proyecto"] and len(partes) == 3:
                c = self._carpeta(partes[2])
                if not c:
                    return self._json({"error": "proyecto no encontrado"}, 404)
                datos = self._datos()
                if not isinstance(datos.get("actores"), list) or not isinstance(datos.get("diario"), list):
                    return self._json({"error": "Los datos recibidos no son un proyecto"}, 400)
                base, pj = q.get("base", [""])[0], os.path.join(c, "proyecto.json")
                with almacen.CANDADO:             # comprobar y guardar, sin que otra pestaña se cuele en medio
                    if base and not q.get("forzar") and os.path.exists(pj) and informe.marca(pj) != base:
                        return self._json({"error": "El proyecto ha cambiado en el disco desde que abriste el editor", "conflicto": True}, 409)
                    almacen.guardar_proyecto(c, datos); aprender.apuntar(c, datos)
                    return self._json({"ok": True, "base": informe.marca(pj)})
            if partes == ["api", "importar"]:
                z = os.path.join(self.servidor_carpeta, f".subida-{threading.get_ident()}.zip")
                try:
                    self._recibir(z, 1500 << 20, "El .zip"); pid, titulo = almacen.importar(self.servidor_carpeta, z, slug)
                except ValueError as e:
                    raise Peticion(str(e)) from e
                finally:
                    if os.path.exists(z):
                        os.remove(z)
                return self._json({"id": pid, "titulo": titulo})
            if partes[:2] == ["api", "duplicar"] and len(partes) == 3:
                c = self._carpeta(partes[2])
                if not c:
                    raise Peticion("proyecto no encontrado", 404)
                return self._json({"id": almacen.duplicar(self.servidor_carpeta, c)})
            if partes[:2] == ["api", "historial"] and len(partes) == 4:
                c = self._carpeta(partes[2])
                if not c:
                    raise Peticion("proyecto no encontrado", 404)
                if partes[2] in TRABAJOS and not TRABAJOS[partes[2]].get("terminado"):
                    raise Peticion("El proyecto se está convirtiendo", 409)
                try:
                    return self._json({"ok": True, "titulo": almacen.volver_a(c, partes[3]).get("titulo")})
                except ValueError as e:
                    raise Peticion(str(e), 404) from e
            if partes == ["api", "espacio"]:
                que = self._datos(1 << 16).get("que")
                if que not in ("vistas", "propias", "papelera", "codex"):
                    raise Peticion("No se sabe qué hay que borrar")
                if que != "papelera" and any(not t.get("terminado") for t in list(TRABAJOS.values())):
                    raise Peticion("Hay una conversión en marcha: espera a que termine", 409)
                return self._json({"liberado": almacen.liberar(self.servidor_carpeta, codex.CARPETA, que), **almacen.espacio(self.servidor_carpeta, codex.CARPETA)})
            if partes[:2] == ["api", "imagen"] and len(partes) == 4:
                c = self._carpeta(partes[2])
                if not c:
                    return self._json({"error": "proyecto no encontrado"}, 404)
                return self._json(self._imagen(c, partes[3], q, largo))
            if partes == ["api", "aprendido"]:
                d = self._datos(1 << 16); aprender.usar(str(d.get("id"))[:400], bool(d.get("activa")))
                return self._json(aprender.estado())
            if partes == ["api", "ia"]:                    # guardar; con `probar`, además, comprobar la clave y el modelo
                d = self._datos(1 << 16)
                try:
                    r = ia.guardar(d)
                    if d.get("probar"):
                        c = ia.config(); r["modelos"] = ia.modelos(c)
                        if c["servicio"] == "local" and not c["modelo"] and len(r["modelos"]) == 1:
                            r = {**ia.guardar({"modelo": r["modelos"][0]}), "modelos": r["modelos"]}; c = ia.config()
                        r["funciona"] = ia.lista(c) and ia.probar(c)
                    return self._json(r)
                except ia.ErrorIA as e:
                    return self._json({"error": str(e)}, 400)
            if partes[:2] == ["api", "ia"] and len(partes) == 3:
                p = next((p for p in self._proyectos() if p["id"] == urllib.parse.unquote(partes[2])), None)
                if not p:
                    return self._json({"error": "proyecto no encontrado"}, 404)
                if not ia.lista(ia.config()):
                    return self._json({"error": "Falta elegir el modelo o poner la clave en Ajustes"}, 400)
                if not TRABAJOS.get(p["id"], {"terminado": True})["terminado"]:
                    return self._json({"error": "El proyecto ya se está convirtiendo"}, 409)
                return self._json({"id": _repasar_ia(p)})
            if partes == ["api", "ajustes"]:
                d = self._datos(1 << 20)
                if "foundry_data" in d:
                    r = str(d["foundry_data"]).strip().strip('"')
                    if r and not os.path.isdir(os.path.join(r, "modules")) and os.path.isdir(os.path.join(r, "Data", "modules")):
                        r = os.path.join(r, "Data")     # han dado la carpeta de encima
                    if r and not os.path.isdir(os.path.join(r, "modules")):
                        return self._json({"error": f"En «{r}» no hay ninguna carpeta «modules»: no parece la carpeta Data de Foundry."}, 400)
                    bib.guardar_ajustes({"foundry_data": r or None})
                if "aprender" in d:
                    bib.guardar_ajustes({"aprender": bool(d["aprender"])})
                if "reprocesar_solo" in d:
                    bib.guardar_ajustes({"reprocesar_solo": bool(d["reprocesar_solo"])})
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
                ids = self._datos(1 << 20).get("ids") or []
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
            if partes == ["api", "reprocesar"]:
                d = self._datos(1 << 20); ps = self._proyectos()
                if d.get("ids") is None:
                    return self._json({"id": _reprocesar_atrasadas(ps)})
                ps = [p for p in ps if p["id"] in d["ids"] and p["fuente"]]
                if not ps:
                    return self._json({"error": "No se encuentra el PDF del proyecto: súbelo otra vez"}, 404)
                if any(not TRABAJOS.get(p["id"], {"terminado": True})["terminado"] for p in ps):
                    return self._json({"error": "El proyecto ya se está convirtiendo"}, 409)
                return self._json({"id": _reprocesar(ps, "reprocesar-" + ps[0]["id"], f"Reprocesar «{ps[0]['titulo']}»" if len(ps) == 1 else f"Reprocesar {len(ps)} aventuras", forzar=bool(d.get("forzar")))})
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
                avisos = []
                def apunta(*a, **k):
                    t = " ".join(map(str, a)).strip()
                    if t.startswith("⚠") and t[1:].strip() not in avisos:
                        avisos.append(t[1:].strip())
                with _en_turno():
                    destino, z = co.construir(c, progreso=apunta, crear=crear if crear in ("modulo", "mundo", "ambos") else None)
                nombres = [os.path.basename(x) for x in (destino if isinstance(destino, list) else [destino])]
                return self._json({"ok": True, "modulo": ", ".join(nombres), "avisos": avisos[:200], "zip": os.path.basename(z or ""),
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
                return self._json({"ok": True, "ruta": ", ".join(hechos), "aviso": mu.aviso_sistema(ruta)})
            if partes[:2] == ["api", "actualizar"]:
                msgs = []
                with _en_turno():
                    hecho, _ = sistema.actualizar(forzar=bool(q.get("forzar")), progreso=lambda *a, **k: msgs.append(" ".join(map(str, a)).strip()))
                if hecho and bib.ajustes().get("reprocesar_solo"):
                    _reprocesar_atrasadas(self._proyectos())
                return self._json({"mensajes": msgs, "actualizado": hecho})
            if partes[:2] == ["api", "actualizar_app"]:
                msgs = []
                if any(not t.get("terminado") for t in list(TRABAJOS.values())):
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
                with _en_turno():
                    return self._json(_reenlazar(c))
            if partes[:2] == ["api", "reenlazar_todos"]:
                out = []
                with _en_turno():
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
                mid = urllib.parse.unquote(partes[4])
                if partes[3] not in bib.TITULO or mid not in bib.indice(partes[3])["aventuras"]:
                    raise Peticion("Esa aventura no está en la biblioteca", 404)
                with _en_turno():
                    bib.quitar(partes[3], mid)
                return self._json(bib.estado())
            if partes[:2] == ["api", "biblioteca"] and partes[2:3] == ["instalar"] and len(partes) == 4 and partes[3] in bib.TITULO:
                ruta, falta = _destino_foundry(q)
                return self._json(falta, 404) if falta else self._json({"ok": True, "ruta": bib.instalar(partes[3], ruta)})
            if partes[:2] == ["api", "biblioteca"] and partes[2:3] == ["reconstruir"]:
                return self._json({"id": _construir_varios(self._proyectos(), "biblioteca", "Reconstruir todas las aventuras", True)})
            if partes[:2] == ["api", "cerrar"]:
                vivos = [t.get("titulo") for t in list(TRABAJOS.values()) if not t.get("terminado")]
                if vivos and not q.get("forzar"):
                    raise Peticion(f"Todavía se está trabajando en «{vivos[0]}»", 409, vivos=len(vivos))
                def salir():
                    time.sleep(0.4); almacen.CANDADO.acquire(timeout=10); CANDADO.acquire(timeout=0 if vivos else 20); os._exit(0)      # nunca a mitad de un guardado
                threading.Thread(target=salir, daemon=True).start()
                return self._json({"ok": True})
            self.send_error(404)
        except (BrokenPipeError, ConnectionResetError):
            pass
        except Exception as e:  # noqa: BLE001
            return self._fallo(e)

    # ------------------------------------------------------------ imágenes del editor
    def _imagen(self, c, accion, q, largo):
        assets = os.path.join(c, "assets"); os.makedirs(assets, exist_ok=True)
        if accion == "subir":
            if largo > 80 * 1024 * 1024:
                self.close_connection = True; raise Peticion("La imagen es demasiado grande (máx. 80 MB)", 413)
            datos = self.rfile.read(largo)
            if len(datos) != largo:
                raise Peticion("La imagen no ha llegado entera. Vuelve a subirla.")
        else:
            datos = self._datos(8 << 20)
        try:
            if accion == "subir":
                return laminas.subir(assets, datos, q.get("nombre", ["imagen"])[0])
            if accion == "editar":
                return laminas.editar(assets, datos["archivo"], **{k: datos[k] for k in ("giro", "recorte", "brillo", "contraste", "gris", "invertir", "espejo", "nitidez") if k in datos})
            if accion == "nitida":
                return laminas.nitida(assets, datos["archivo"])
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
        return next((z for z in (nombre_zip(m), m + ".zip") if os.path.exists(z)), None) if m else None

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
            except Exception:  # noqa: BLE001  (un proyecto estropeado no impide ver los demás, pero se dice para poder recuperarlo)
                r = {"id": d, "titulo": d, "carpeta": c, "actores": 0, "objetos": 0, "mapas": 0, "para": "", "referencia": "", "codex": None, "codigo": None, "fuente": False, "fecha": st.st_mtime, "estropeado": True}
            _CACHE_PROY[c] = (clave, r)
        return _CACHE_PROY[c][1]

    def _proyectos(self):
        out = []
        base = self.servidor_carpeta; actual = reproceso.firma()
        for d in os.listdir(base):
            c = os.path.join(base, d); pj = os.path.join(c, "proyecto.json")
            if d.startswith(".") or not os.path.exists(pj):
                continue
            try:
                r = self._resumen(d, c, pj); z = self._zip(c); u = self._ultima(c) or {}
                out.append({**r, "zip": bool(z), "pendiente": bool(z) and r["fecha"] > os.path.getmtime(z) + 1, "tipo": "mundo" if u.get("solo_mundo") else "modulo",
                            "atrasado": r["fuente"] and not r.get("estropeado") and reproceso.atrasado(c, actual)})
            except OSError:                       # se está moviendo o borrando ahora mismo
                continue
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
                shutil.copy2(anterior, os.path.join(carpeta, "proyecto-anterior.json")); almacen.apuntar_copia(carpeta, "extraer")
            with _turno(estado, "Extrayendo"):
                ex.extraer(ruta_pdf, carpeta, juego=opciones["juego"], ocr=opciones["ocr"], imagenes_on=opciones["imagenes_on"],
                           ref=sistema.cargar_referencia(), progreso=reg, forzar=True)
                rp = os.path.join(carpeta, "proyecto.json")
                if opciones.get("para") or datos_extra:    # que el editor y «Construir módulo» recuerden la elección
                    pj = json.load(open(rp, encoding="utf-8"))
                    if opciones.get("para"):
                        pj["construir_para"] = opciones["para"]
                    pj.update(datos_extra); codex.arreglar_titulo(pj, (datos_extra.get("codex") or {}).get("titulo"))
                    almacen.escribir(rp, pj, indent=1)
                informe.generar(carpeta)
                if ia.config()["auto"] and ia.lista(ia.config()):
                    estado["fase"] = "Repasando con IA"; estado["progreso"] = None
                    try:
                        salida("Repaso con IA: " + ia.resumen(ia.reforzar(carpeta, sistema.cargar_referencia(), salida)))
                    except ia.ErrorIA as e:                # la aventura ya está extraída: sigue sin el repaso
                        salida(f"  ⚠ repaso con IA: {e}")
                estado["fase"] = "Construyendo el módulo"; estado["progreso"] = None
                co.construir(carpeta, progreso=salida, para=opciones.get("para"))
            estado["fase"] = "Listo"
        except Cancelado:
            estado["error"] = "Cancelado"
        except Exception as e:  # noqa: BLE001
            estado["error"] = str(e).splitlines()[0] if str(e) else type(e).__name__
            reg.lineas.append(traceback.format_exc()); reg.guardar()
            if not isinstance(e, ex.ErrorPDF):
                almacen.anotar_error(f"convertir {titulo or pid}")
        if estado["error"] and not os.path.exists(os.path.join(carpeta, "proyecto.json")):
            shutil.rmtree(carpeta, ignore_errors=True)      # una primera conversión que no sale no deja una carpeta suelta con el PDF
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


def _repasar_ia(p):
    pid = "ia-" + p["id"]
    if pid in TRABAJOS and not TRABAJOS[pid]["terminado"]:
        return pid
    estado = {"fase": "Repasando con IA", "mensajes": [], "terminado": False, "error": None, "inicio": time.time(), "titulo": f"Repaso con IA de «{p['titulo']}»", "progreso": None}
    TRABAJOS[pid] = estado
    def lee(t):
        if estado.get("cancelar"):
            raise Cancelado()
        estado["mensajes"].append(t.strip()); m = re.search(r"(\d+) de (\d+)$", t)
        if m:
            estado["progreso"] = round(100 * (int(m[1]) - 1) / int(m[2]))
    def trabajo():
        try:
            with _turno(estado, "Repasando con IA"):
                estado["mensajes"].append(ia.resumen(ia.reforzar(p["carpeta"], sistema.cargar_referencia(), lee)))
        except Cancelado:
            estado["error"] = "Cancelado"
        except Exception as e:  # noqa: BLE001
            estado["error"] = str(e)
            if not isinstance(e, ia.ErrorIA):
                almacen.anotar_error(f"repaso con IA de {p['titulo']}")
        estado["fase"] = "Listo"; estado["terminado"] = True; estado["duracion"] = round(time.time() - estado["inicio"])
    threading.Thread(target=trabajo, daemon=True).start()
    return pid


def _reprocesar(proyectos, pid, titulo, forzar=False):
    """Pone al día varias aventuras, una detrás de otra, conservando lo cambiado en el editor. Las que ya estaban construidas se vuelven a construir."""
    if pid in TRABAJOS and not TRABAJOS[pid]["terminado"]:
        return pid
    estado = {"fase": "Reprocesando", "mensajes": [], "terminado": False, "error": None, "inicio": time.time(), "titulo": titulo, "progreso": None}
    TRABAJOS[pid] = estado
    def lee(*a, **k):
        if estado.get("cancelar"):
            raise Cancelado()
    def trabajo():
        peores, fallos = [], []
        try:
            for k, p in enumerate(proyectos):
                estado["fase"] = f"Reprocesando {k + 1} de {len(proyectos)}: {p['titulo']}" if len(proyectos) > 1 else "Reprocesando"
                try:
                    with _turno(estado, estado["fase"]):
                        r = reproceso.reprocesar(p["carpeta"], progreso=lee, forzar=forzar)
                        if r["aplicado"] and p.get("zip") and not p.get("pendiente"):
                            co.construir(p["carpeta"], progreso=lambda *a, **kw: None)
                    if r["cambia"] and not r["aplicado"]:
                        peores.append(p); t = f"no se ha cambiado, porque se perdería: {', '.join(r['pierde'])}" + (f" (y se ganaría: {', '.join(r['gana'])})" if r["gana"] else "")
                    else:
                        t = "ya estaba bien, no cambia nada" if not r["cambia"] else "mejorada" + (f": {', '.join(r['gana'])} más" if r["gana"] else ", con correcciones en lo que ya había")
                except Exception as e:  # noqa: BLE001  (una que falla no detiene las demás)
                    fallos.append(p["titulo"]); t = f"ha fallado: {e}"
                    if not isinstance(e, ex.ErrorPDF):
                        almacen.anotar_error(f"reprocesar {p['titulo']}")
                estado["mensajes"].append(f"{p['titulo']}: {t}")
            if fallos:
                estado["error"] = f"Han fallado {len(fallos)}: {', '.join(fallos)}"
        except Cancelado:
            estado["error"] = "Cancelado"
        if peores and not estado["error"]:
            estado["forzar"] = [p["id"] for p in peores]
        estado["fase"] = "Listo"; estado["terminado"] = True; estado["duracion"] = round(time.time() - estado["inicio"])
    threading.Thread(target=trabajo, daemon=True).start()
    return pid


def _reprocesar_atrasadas(proyectos):
    ps = [p for p in proyectos if p["atrasado"]]
    return _reprocesar(ps, "reprocesar", "Reprocesar " + (f"«{ps[0]['titulo']}»" if len(ps) == 1 else f"{len(ps)} aventuras")) if ps else None


def preparar_codex(e, carpeta, opciones):
    """→ función que descarga una aventura del Códex y elige su PDF principal (el resto de PDF del paquete van a «extras»)."""
    def preparar(salida):
        archivo = codex.descargar(e, progreso=salida)
        pdfs = codex.abrir_paquete(archivo, progreso=salida)
        if not pdfs:
            raise RuntimeError("El archivo descargado no trae ningún PDF. Si es un documento de Word, ábrelo desde «Descargas», guárdalo como PDF y arrástralo a Proyectos")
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
            srv = Servidor(("127.0.0.1", p), Manejador); break
        except OSError:
            continue
    if not srv:
        raise RuntimeError("No hay ningún puerto libre entre %d y %d" % (puerto, puerto + 19))
    url = f"http://127.0.0.1:{srv.server_address[1]}/"
    print(f"marca2foundry: interfaz en {url}\n  proyectos en {carpeta}\n  (cierra esta ventana o pulsa Ctrl+C para salir)")
    def al_iniciar():
        aprender.repasar(carpeta)
        sistema.comprobar_al_iniciar(progreso=lambda *a, **k: None)
        if bib.ajustes().get("reprocesar_solo"):          # la aplicación o los compendios pueden ser más nuevos que la última vez
            _reprocesar_atrasadas(Manejador.__new__(Manejador)._proyectos())
    threading.Thread(target=al_iniciar, daemon=True).start()
    if abrir:
        threading.Timer(0.8, lambda: webbrowser.open(url)).start()
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        print("\nAdiós.")
