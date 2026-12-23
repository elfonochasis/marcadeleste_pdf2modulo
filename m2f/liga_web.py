"""Rutas de «Competición» para la interfaz: crear fichas (de un PDF, del Códex o de un proyecto), guardarlas y exportarlas.
Todo vive en «.competicion», dentro de la carpeta de proyectos, para no mezclarse con los módulos de Foundry."""
import io, json, os, re, shutil, threading, time, traceback, urllib.parse

from . import liga, liga_doc, liga_param as lp, extraer as ex, informe, laminas, sistema
from .foundry import slug
from .registro import Registro


def carpeta(base, fid):
    fid = urllib.parse.unquote(fid or "")
    if not re.fullmatch(r"[A-Za-z0-9_\-][A-Za-z0-9_.\-]*", fid) or ".." in fid:
        return None
    c = os.path.join(liga.carpeta_base(base), fid)
    return c if os.path.isfile(os.path.join(c, "ficha.json")) else None


def libre(base, nombre):
    """Identificador sin usar para una ficha nueva: hacer otra ficha de la misma aventura no pisa la primera."""
    b = slug(nombre, 50) or "aventura"; r = liga.carpeta_base(base); k, n = b, 2
    from .interfaz import TRABAJOS
    while os.path.exists(os.path.join(r, k)) or not (TRABAJOS.get("liga-" + k) or {"terminado": True})["terminado"]:
        k = f"{b}-{n}"; n += 1
    return k


_CACHE = {}


def lista(base):
    r = liga.carpeta_base(base); out = []
    for d in (os.listdir(r) if os.path.isdir(r) else []):
        j = os.path.join(r, d, "ficha.json")
        if d.startswith(".") or not os.path.isfile(j):
            continue
        st = os.stat(j); clave = (st.st_mtime_ns, st.st_size)
        if _CACHE.get(j, (None,))[0] != clave:
            try:
                f = liga.leer(os.path.join(r, d)); c = liga.calcular(f)
                x = {"id": d, "titulo": f["titulo"], "codigo": c["codigo"], "rama": liga.RAMAS[f["rama"]][0], "rango": f["rango"], "version": f["version"], "errores": len(c["errores"]), "pendientes": len(c["pendientes"]),
                     "pasos": [p["estado"] for p in c["pasos"]], "duracion": f["duracion"], "nivel": c["presupuesto"]["nivel_diseno"], "fecha": st.st_mtime}
            except Exception:  # noqa: BLE001  (una ficha estropeada no impide ver las demás)
                traceback.print_exc(); x = None
            _CACHE[j] = (clave, x)
        if _CACHE[j][1]:
            out.append(_CACHE[j][1])
    return sorted(out, key=lambda x: -x["fecha"])


def _numero(v, posibles):
    try:
        return int(v) if int(v) in posibles else None
    except (TypeError, ValueError):
        return None


def crear_ficha(c, pr, rama=None, rango=None, codex=None):
    f = liga.crear(pr, sistema.cargar_referencia(), rama=rama if rama in liga.RAMAS else None, rango=_numero(rango, liga.RANGOS), codex=codex, parametros=lp.generales())
    liga.guardar(c, f)
    return f


def desde_proyecto(base, c, rama, rango):
    """Parte de un proyecto ya convertido y revisado: no se vuelve a leer el PDF."""
    with open(os.path.join(c, "proyecto.json"), encoding="utf-8") as g:
        pr = json.load(g)
    fid = libre(base, pr.get("titulo") or os.path.basename(c)); d = os.path.join(liga.carpeta_base(base), fid); os.makedirs(d)
    try:
        pdf = informe.pdf_de(c, pr)
        if pdf:
            shutil.copy2(pdf, os.path.join(d, os.path.basename(pdf))); pr["fuente"] = os.path.join(d, os.path.basename(pdf))
        cx = pr.get("codex") or {}
        crear_ficha(d, pr, rama, rango, entrada_codex(cx.get("slug")))
        with open(os.path.join(d, "proyecto.json"), "w", encoding="utf-8") as g:
            json.dump(pr, g, ensure_ascii=False)
    except BaseException:
        shutil.rmtree(d, ignore_errors=True); raise
    return fid


def entrada_codex(ident):
    if not ident:
        return None
    from . import codex
    return next((x for x in codex.leer_cache().get("entradas", []) if x["slug"] == ident), None)


def lanzar(base, fid, titulo, opciones, pdf=None, preparar=None, codex=None):
    """Lee el PDF y prepara el borrador en segundo plano. No construye ningún módulo."""
    from .interfaz import TRABAJOS, Cancelado, _turno
    d = os.path.join(liga.carpeta_base(base), fid); os.makedirs(d, exist_ok=True)
    estado = {"fase": "Descargando…" if preparar else "Extrayendo…", "mensajes": [], "terminado": False, "error": None, "inicio": time.time(), "titulo": f"{titulo} (competición)", "liga": fid}
    TRABAJOS["liga-" + fid] = estado
    def salida(*a, **k):
        if estado.get("cancelar") and threading.current_thread() is estado["hilo"]:
            raise Cancelado()
        t = " ".join(str(x) for x in a).strip()
        if not t:
            return
        temporal = k.get("end") == "\r"
        if temporal and estado["mensajes"] and estado["mensajes"][-1].startswith("…"):
            estado["mensajes"][-1] = "…" + t
        else:
            estado["mensajes"].append(("…" if temporal else "") + t)
            if estado.get("progreso") == 100:
                estado["progreso"] = None
        m = re.search(r"p[aá]gina\s+(\d+)\s*(?:/|de)\s*(\d+)", t)
        if m and int(m.group(2)):
            estado["progreso"] = round(100 * int(m.group(1)) / int(m.group(2)))
    def trabajo():
        reg = Registro(os.path.join(d, "registro.txt"), salida=salida); reg.tty = True
        try:
            ruta, mas = (pdf, None) if not preparar else preparar(salida)
            with _turno(estado, "Extrayendo"):
                ex.extraer(ruta, d, juego=opciones["juego"], ocr=opciones["ocr"], imagenes_on=False, ref=sistema.cargar_referencia(), progreso=reg, forzar=True)
                estado["fase"] = "Preparando la ficha"; estado["progreso"] = None
                rp = os.path.join(d, "proyecto.json")
                with open(rp, encoding="utf-8") as g:
                    pr = json.load(g)
                pr.update(mas or {})
                with open(rp, "w", encoding="utf-8") as g:
                    json.dump(pr, g, ensure_ascii=False)
                f = crear_ficha(d, pr, opciones.get("rama"), opciones.get("rango"), codex)
                salida(f"Borrador listo: {len(f['encuentros'])} encuentros clave, {len(f['lotes'])} lotes y {len(f['ambiguedades'])} ambigüedades por decidir")
            estado["fase"] = "Listo"
        except Cancelado:
            estado["error"] = "Cancelado"
        except Exception as e:  # noqa: BLE001
            estado["error"] = str(e).splitlines()[0] if str(e) else type(e).__name__
            reg.lineas.append(traceback.format_exc()); reg.guardar()
        if estado["error"] and not os.path.exists(os.path.join(d, "ficha.json")):
            shutil.rmtree(d, ignore_errors=True)
        estado["terminado"] = True; estado["duracion"] = round(time.time() - estado["inicio"])
    estado["hilo"] = threading.Thread(target=trabajo, daemon=True); estado["hilo"].start()


def _descarga(man, datos, tipo, nombre, ver):
    man.send_response(200); man.send_header("Content-Type", tipo); man.send_header("Content-Length", str(len(datos))); man.send_header("Cache-Control", "no-store")
    if not ver:
        llano = nombre.encode("ascii", "ignore").decode() or "ficha"
        man.send_header("Content-Disposition", f"attachment; filename=\"{llano}\"; filename*=UTF-8''{urllib.parse.quote(nombre)}")
    man.end_headers(); man.wfile.write(datos)


def get(man, partes, q):
    """GET /api/liga… y /liga/<id>/. Devuelve True si ha respondido."""
    base = man.servidor_carpeta
    if partes == ["api", "liga", "parametros"]:
        man._json({"grupos": lp.esquema(), "valores": lp.completos(lp.generales())}); return True
    if partes == ["api", "liga"]:
        man._json(lista(base)); return True
    if partes[0] == "liga" and len(partes) == 2:
        c = carpeta(base, partes[1])
        if not c:
            return False
        if not urllib.parse.urlparse(man.path).path.endswith("/"):
            man.send_response(301); man.send_header("Location", f"/liga/{partes[1]}/"); man.end_headers(); return True
        from . import ed_liga
        man._html(ed_liga.pagina(c, partes[1])); return True
    if partes[:2] != ["api", "liga"] or len(partes) < 4:
        return False
    c = carpeta(base, partes[2])
    if not c:
        return False
    if partes[3] == "pagina" and len(partes) == 5 and partes[4].isdigit():
        with open(os.path.join(c, "proyecto.json"), encoding="utf-8") as g:
            pdf = informe.pdf_de(c, json.load(g))
        if not pdf:
            return False
        try:
            man._archivo(laminas.pagina(pdf, int(partes[4]), os.path.join(c, ".paginas"), q.get("ancho", ["1100"])[0])); return True
        except ValueError:
            return False
    para = q.get("para", ["master"])[0]; para = para if para in dict(liga_doc.DOCS) else "master"
    m = re.fullmatch(r"documento\.(pdf|docx|json|zip)", partes[3])
    if m:
        datos, tipo, nombre = liga_doc.generar(liga.leer(c), m.group(1), para, c)
        _descarga(man, datos, tipo, nombre, m.group(1) == "pdf" and bool(q.get("ver"))); return True
    if partes[3] == "vista":
        ruta = vista(c, para)
        if len(partes) == 4:
            import pymupdf
            with pymupdf.open(ruta) as d:
                man._json({"paginas": len(d), "marca": os.path.basename(ruta)[len(para) + 1:-4]})
            return True
        if len(partes) == 5 and partes[4].isdigit():
            try:
                man._archivo(laminas.pagina(ruta, int(partes[4]), ruta[:-4], q.get("ancho", ["1000"])[0])); return True
            except ValueError:
                return False
    if partes[3] == "portada" and liga_doc.imagen_portada(c):
        man._archivo(liga_doc.imagen_portada(c)); return True
    return False


_CANDADO_VISTA = threading.Lock()


def vista(c, para):
    """El PDF de la vista previa, que solo se rehace si ha cambiado la ficha o la portada. → ruta"""
    img = liga_doc.imagen_portada(c); marca = informe.marca(os.path.join(c, "ficha.json")) + ("-" + informe.marca(img) if img else ""); d = os.path.join(c, ".vista"); ruta = os.path.join(d, f"{para}-{marca}.pdf")
    with _CANDADO_VISTA:
        if not os.path.exists(ruta):
            datos = liga_doc.generar(liga.leer(c), "pdf", para, c)[0]; os.makedirs(d, exist_ok=True)
            for x in os.listdir(d):
                if x.startswith(para + "-"):
                    y = os.path.join(d, x); shutil.rmtree(y, ignore_errors=True) if os.path.isdir(y) else os.remove(y)
            with open(ruta + ".tmp", "wb") as g:
                g.write(datos)
            os.replace(ruta + ".tmp", ruta)
    return ruta


def respuesta(c, f):
    return {"ok": True, "base": informe.marca(os.path.join(c, "ficha.json")), "calculo": liga.calcular(f)}


def post(man, partes, q, largo):
    """POST /api/liga/… Devuelve True si ha respondido."""
    base = man.servidor_carpeta; uno = lambda k, d="": q.get(k, [d])[0]  # noqa: E731
    r = liga.carpeta_base(base)
    if partes[2:] == ["parametros"]:
        d = json.loads(man.rfile.read(largo).decode("utf-8"))
        if not isinstance(d, dict):
            man._json({"error": "El archivo no contiene parámetros"}, 400); return True
        P = lp.completos(lp.guardar_generales(d)); man._json({"valores": P, "problemas": lp.problemas(P), "fuera": lp.fuera_de_norma(P)}); return True
    if partes[2:] == ["crear"]:
        os.makedirs(r, exist_ok=True)
        ops = {"juego": uno("juego") if uno("juego") in liga.RAMAS else "aventuras", "ocr": uno("ocr", "auto"), "rama": uno("rama"), "rango": uno("rango")}
        if uno("proyecto"):
            c = man._carpeta(uno("proyecto"))
            if not c or not os.path.exists(os.path.join(c, "proyecto.json")):
                man._json({"error": "No se encuentra el proyecto"}, 404); return True
            man._json({"id": desde_proyecto(base, c, ops["rama"], ops["rango"]), "listo": True}); return True
        if uno("codex"):
            from .interfaz import preparar_codex
            e = entrada_codex(uno("codex"))
            if not e:
                man._json({"error": "Esa aventura no está en el catálogo"}, 404); return True
            fid = libre(base, e["titulo"]); d = os.path.join(r, fid); ops["juego"] = "cronicas" if e.get("juego") == "cronicas" else "aventuras"
            lanzar(base, fid, e["titulo"], ops, preparar=preparar_codex(e, d, {}), codex=e)
            man._json({"id": fid}); return True
        nombre = os.path.basename(uno("nombre", "aventura.pdf").replace("\\", "/"))
        if largo > 600 * 1024 * 1024:
            man._json({"error": "El PDF es demasiado grande (máx. 600 MB)"}, 413); return True
        fid = libre(base, os.path.splitext(nombre)[0]); d = os.path.join(r, fid); os.makedirs(d)
        pdf = os.path.join(d, re.sub(r"[^\w\-. ]+", "_", nombre).strip() or "aventura.pdf")
        with open(pdf, "wb") as g:
            falta = largo
            while falta > 0:
                t = man.rfile.read(min(1 << 20, falta))
                if not t:
                    break
                g.write(t); falta -= len(t)
        with open(pdf, "rb") as g:
            bien = g.read(5) == b"%PDF-"
        if not bien:
            shutil.rmtree(d, ignore_errors=True); man._json({"error": f"«{nombre}» no es un PDF válido"}, 400); return True
        lanzar(base, fid, os.path.splitext(nombre)[0], ops, pdf=pdf)
        man._json({"id": fid}); return True
    if partes[2:3] == ["restaurar"] and len(partes) == 4:
        n = urllib.parse.unquote(partes[3]); o = os.path.join(r, ".papelera", n); d = os.path.join(r, re.sub(r"-\d{8}-\d{6}$", "", n))
        if not re.fullmatch(r"[\w.\-]+-\d{8}-\d{6}", n) or not os.path.isdir(o) or os.path.exists(d):
            man._json({"error": "No se puede recuperar"}, 409); return True
        shutil.move(o, d); man._json({"ok": True}); return True
    if len(partes) != 4:
        return False
    c = carpeta(base, partes[2]); que = partes[3]
    if not c:
        man._json({"error": "No se encuentra la ficha"}, 404); return True
    j = os.path.join(c, "ficha.json")
    if que in ("guardar", "accion"):
        f = liga.validar_estructura(json.loads(man.rfile.read(largo).decode("utf-8")))
        if uno("base") and not q.get("forzar") and informe.marca(j) != uno("base"):
            man._json({"error": "La ficha ha cambiado en el disco desde que la abriste", "conflicto": True}, 409); return True
        if que == "accion":
            a = uno("que")
            if a == "cambiar":
                with open(os.path.join(c, "proyecto.json"), encoding="utf-8") as g:
                    pr = json.load(g)
                f = liga.cambiar(f, pr, sistema.cargar_referencia(), uno("rama") if uno("rama") in liga.RAMAS else None, _numero(uno("rango"), liga.RANGOS))
            elif a == "ajustar_lotes":
                P = lp.de(f); pre = liga.presupuesto(f["rama"], int(f["rango"]), P)
                for x, v in zip(f["lotes"], liga.ajustar_lotes([int(x.get("mo") or 0) for x in f["lotes"]], pre["tesoro"], True, P)):
                    x["mo"] = v
            elif a == "repartir_encuentros":
                cal = liga.calcular(f)
                for x, v in zip(f["encuentros"], liga.repartir([cal["encuentros"][x["id"]]["px"] ** (1 / 3) for x in f["encuentros"]], lp.de(f)["pg_encuentros"], lp.de(f)["peso_min"])):
                    x["pg"] = v
            elif a == "rehacer":
                with open(os.path.join(c, "proyecto.json"), encoding="utf-8") as g:
                    pr = json.load(g)
                f = liga.rehacer(f, pr, sistema.cargar_referencia(), [x for x in uno("partes").split(",") if x in liga.PARTES])
            elif a == "pregenerados":
                f["pregenerados"] = liga.pregenerados(f["rama"], liga.presupuesto(f["rama"], int(f["rango"]), lp.de(f))["nivel_diseno"], lp.de(f))
            else:
                man._json({"error": "Acción desconocida"}, 400); return True
        liga.guardar(c, f)
        man._json({**respuesta(c, f), **({"ficha": f} if que == "accion" else {})}); return True
    if que == "portada":
        r_ = os.path.join(c, "portada.jpg")
        if not largo:
            if os.path.exists(r_):
                os.remove(r_)
            man._json({"ok": True, "hay": False}); return True
        if largo > 40 * 1024 * 1024:
            man._json({"error": "La imagen es demasiado grande (máx. 40 MB)"}, 413); return True
        from PIL import Image, ImageOps
        try:
            im = ImageOps.exif_transpose(Image.open(io.BytesIO(man.rfile.read(largo)))).convert("RGB")
        except Exception:  # noqa: BLE001
            man._json({"error": "El archivo no es una imagen que se pueda abrir"}, 400); return True
        im.thumbnail((2400, 2400)); im.save(r_ + ".tmp", "JPEG", quality=90); os.replace(r_ + ".tmp", r_)
        man._json({"ok": True, "hay": True}); return True
    if que == "duplicar":
        f = liga.leer(c); fid = libre(base, f["titulo"]); d = os.path.join(r, fid)
        shutil.copytree(c, d, ignore=shutil.ignore_patterns(".paginas", ".vista", "*.bak"))
        usados = {x["codigo"][-1] for x in lista(base) if x["codigo"].startswith(liga.codigo({**f, "capitulo": ""})) and x["codigo"][-1].isalpha()}
        if not f.get("capitulo"):
            f["capitulo"] = "a"; liga.guardar(c, f); usados.add("a")
        g = {**f, "capitulo": next((x for x in "abcdefghijklmnopqrstuvwxyz" if x not in usados), "z"), "prueba": {"hecha": False, "master": "", "notas": ""}}
        liga.guardar(d, g); man._json({"id": fid, "capitulo": g["capitulo"]}); return True
    if que == "borrar":
        n = f"{os.path.basename(c)}-{time.strftime('%Y%m%d-%H%M%S')}"; os.makedirs(os.path.join(r, ".papelera"), exist_ok=True)
        shutil.move(c, os.path.join(r, ".papelera", n)); man._json({"ok": True, "papelera": n}); return True
    return False
