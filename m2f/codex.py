"""El Códex de la Marca (codexdelamarca.com): catálogo de aventuras, descarga y estado de conversión.

El catálogo se lee del código fuente de la web (github.com/diacritica/codexlmde: un archivo Markdown por aventura con sus datos)
y, si GitHub no responde, de la tabla de https://codexdelamarca.com/allposts/. Las descargas salen de la web del Códex
(con el repositorio de GitHub como réplica). Los .zip se abren con Python; los .rar, con 7-Zip, unrar o bsdtar (el «tar» de
Windows 10+ y de macOS lo es)."""
import html, io, json, os, re, shutil, subprocess, tempfile, time, unicodedata, urllib.parse, urllib.request, zipfile

WEB = "https://codexdelamarca.com"
REPO = "diacritica/codexlmde"
RAMA = "master"
RUTA = "codex/content/es/posts"
CARPETA = os.path.join(os.path.expanduser("~"), ".marca2foundry", "codex")
AGENTE = {"User-Agent": "marca2foundry (+https://github.com/elfonochasis/marcadeleste_pdf2modulo)"}
NO_AVENTURA = re.compile(r"reglamento|gazetteer|bestiario|manual|tomo de magia", re.I)


def _get(url, timeout=30, binario=True, cabeceras=None):
    req = urllib.request.Request(url, headers={**AGENTE, **(cabeceras or {})})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        d = r.read()
    return d if binario else d.decode("utf-8", "replace")


def norm(t):
    t = unicodedata.normalize("NFD", str(t or "")).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", " ", t).strip()


def _urlize(nombre):
    """Como Hugo: minúsculas y espacios por guiones (la web usa el nombre del archivo como dirección)."""
    return re.sub(r"\s+", "-", nombre.strip().lower())


# ---------------------------------------------------------------- datos de cada aventura
def _frontmatter(texto):
    """Cabecera YAML sencilla de los archivos del Códex (clave: valor y listas «- x»), tolerante con comillas, BOM y espacios."""
    texto = texto.lstrip("\ufeff").replace("\r\n", "\n")
    m = re.match(r"\s*---\s*\n(.*?)\n---\s*(?:\n|$)(.*)", texto, re.S)
    if not m:
        return {}, texto
    datos, clave = {}, None
    for linea in m.group(1).split("\n"):
        if not linea.strip() or linea.lstrip().startswith("#"):
            continue
        ml = re.match(r"^\s*-\s+(.*)$", linea)
        if ml and clave:
            v = ml.group(1).strip().strip("\"'").strip()
            if not isinstance(datos.get(clave), list):
                datos[clave] = []
            if v:
                datos[clave].append(v)
            continue
        mk = re.match(r"^([A-Za-z_][\w-]*)\s*:\s*(.*)$", linea)
        if mk:
            clave = mk.group(1).lower()
            v = mk.group(2).strip()
            v = re.sub(r"\s+#.*$", "", v) if not v.startswith(("\"", "'")) else v
            datos[clave] = v.strip().strip("\"'").strip()
    return datos, m.group(2)


def _entero(v):
    m = re.search(r"\d+", str(v or ""))
    return int(m.group(0)) if m else None


def entrada(nombre_archivo, texto):
    """Archivo del Códex → datos de la aventura para la interfaz."""
    d, cuerpo = _frontmatter(texto)
    listas = ("categories", "tags", "authors")
    d = {k: (v if k in listas else (" ".join(v) if isinstance(v, list) else v)) for k, v in d.items()}
    for k in listas:
        if isinstance(d.get(k), str):
            d[k] = [x.strip() for x in d[k].strip("[]").split(",") if x.strip()]
    if not d or str(d.get("draft", "")).lower() == "true":
        return None
    base = os.path.splitext(nombre_archivo)[0]
    slug = _urlize(d.get("slug") or base)
    cats = [c.strip() for c in d.get("categories") or [] if c.strip()] if isinstance(d.get("categories"), list) else []
    tags = [c.strip() for c in d.get("tags") or [] if c.strip()] if isinstance(d.get("tags"), list) else []
    autores = d.get("authors") if isinstance(d.get("authors"), list) else ([d["authors"]] if d.get("authors") else [])
    desc = (d.get("download") or "").strip()
    externa = desc.startswith("http")
    portada = (d.get("cover") or "").strip()
    titulo = d.get("title") or base
    linea = next((c for c in cats if c.lower().startswith("línea") or c.lower().startswith("linea")), "")
    juego = "estelar" if any("estelar" in c.lower() for c in cats) else "cronicas" if any("crónicas" in c.lower() or "cronicas" in c.lower() for c in cats) else "aventuras"
    codigo = re.match(r"^\s*([A-Z]{1,3}\d{1,2})\b", titulo)
    return {
        "slug": slug, "archivo_md": nombre_archivo, "titulo": titulo.strip(), "codigo": codigo.group(1) if codigo else "",
        "resumen": re.sub(r"\s+", " ", d.get("summary") or "").strip(), "texto": re.sub(r"\s+", " ", cuerpo).strip()[:600],
        "autores": [a.strip() for a in autores if a and a.strip()], "fecha": (d.get("date") or "")[:10],
        "categorias": cats, "etiquetas": tags, "linea": linea, "juego": juego,
        "tipo": "suplemento" if any(NO_AVENTURA.search(c) for c in cats + [titulo]) else "aventura",
        "nivel_min": _entero(d.get("minlevels")), "nivel_max": _entero(d.get("maxlevels")),
        "pj_min": _entero(d.get("mincharacters")), "pj_max": _entero(d.get("maxcharacters")), "sesiones": (d.get("session") or "").strip(),
        "precio": (d.get("prices") or "").strip(), "oficial": norm(d.get("eval")) == "oficial", "licencia": (d.get("license") or "").strip(),
        "mas_info": (d.get("moreinfo") or "").strip(), "url": f"{WEB}/posts/{urllib.parse.quote(slug)}/",
        "portada": portada, "descarga": desc, "descarga_externa": externa,
    }


def urls_descarga(e):
    """Dónde descargar el archivo de una aventura: la web del Códex y, como réplica, GitHub (LFS)."""
    if not e.get("descarga"):
        return []
    if e.get("descarga_externa"):
        return [e["descarga"]]
    f = urllib.parse.quote(e["descarga"])
    return [f"{WEB}/posts/downloads/{f}", f"https://media.githubusercontent.com/media/{REPO}/{RAMA}/{RUTA}/downloads/{f}"]


def urls_portada(e):
    if not e.get("portada"):
        return []
    f = urllib.parse.quote(e["portada"])
    return [f"https://raw.githubusercontent.com/{REPO}/{RAMA}/{RUTA}/covers/{f}", f"{WEB}/posts/covers/{f}"]


# ---------------------------------------------------------------- catálogo
def _ruta_catalogo():
    return os.path.join(CARPETA, "catalogo.json")


def leer_cache():
    try:
        with open(_ruta_catalogo(), encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return {"t": 0, "entradas": [], "shas": {}, "visto": 0}


def _guardar_cache(c):
    os.makedirs(CARPETA, exist_ok=True)
    from .almacen import escribir
    escribir(_ruta_catalogo(), c)


def _por_api(cache, progreso):
    lista = json.loads(_get(f"https://api.github.com/repos/{REPO}/contents/{urllib.parse.quote(RUTA)}?ref={RAMA}", binario=False,
                            cabeceras={"Accept": "application/vnd.github+json"}))
    viejas = {e["archivo_md"]: e for e in cache.get("entradas", [])}
    shas, out = {}, []
    mds = [x for x in lista if x.get("type") == "file" and x["name"].endswith(".md")]
    for k, x in enumerate(mds):
        shas[x["name"]] = x["sha"]
        if cache.get("shas", {}).get(x["name"]) == x["sha"] and x["name"] in viejas:
            out.append(viejas[x["name"]]); continue
        if k % 20 == 0:
            progreso(f"Leyendo el Códex… {k}/{len(mds)}")
        e = entrada(x["name"], _get(x["download_url"], binario=False))
        if e:
            out.append(e)
    return out, shas


def _por_git(progreso):
    """Sin la API de GitHub: solo los .md del repositorio (sin los PDF), con git."""
    if not shutil.which("git"):
        raise RuntimeError("git no está instalado")
    tmp = tempfile.mkdtemp(prefix="m2f-codex-")
    try:
        env = {**os.environ, "GIT_LFS_SKIP_SMUDGE": "1"}
        r = subprocess.run(["git", "clone", "-q", "--depth", "1", "--filter=blob:none", "--sparse", f"https://github.com/{REPO}.git", tmp],
                           capture_output=True, text=True, encoding="utf-8", errors="replace", env=env, timeout=180)
        if r.returncode:
            raise RuntimeError(r.stderr.strip()[-200:])
        subprocess.run(["git", "-C", tmp, "sparse-checkout", "set", "--no-cone", f"/{RUTA}/*.md"], capture_output=True, env=env, timeout=180)
        d = os.path.join(tmp, RUTA)
        out = []
        for n in sorted(os.listdir(d)):
            if n.endswith(".md"):
                e = entrada(n, open(os.path.join(d, n), encoding="utf-8", errors="replace").read())
                if e:
                    out.append(e)
        return out, {}
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def _por_web(progreso):
    """Último recurso: la tabla de «Todas» de la web (sin enlaces de descarga, que se buscan al descargar)."""
    pagina = _get(f"{WEB}/allposts/", binario=False)
    out = []
    for fila in re.findall(r"<tr>(.*?)</tr>", pagina, re.S):
        celdas = re.findall(r"<td[^>]*>(.*?)</td>", fila, re.S)
        m = re.search(r'href="([^"]*/posts/([^"/]+)/?)"[^>]*>(.*?)</a>', celdas[0] if celdas else "", re.S)
        if not m:
            continue
        limpio = [html.unescape(re.sub(r"<[^>]+>", "", c)).strip() for c in celdas]
        slug = urllib.parse.unquote(m.group(2))
        out.append({"slug": slug, "archivo_md": slug + ".md", "titulo": html.unescape(re.sub(r"<[^>]+>", "", m.group(3))).strip(),
                    "codigo": (re.match(r"^\s*([A-Z]{1,3}\d{1,2})\b", limpio[0]) or [None, ""])[1] if limpio else "",
                    "resumen": "", "texto": "", "autores": [a.strip() for a in (limpio[1] if len(limpio) > 1 else "").split(",") if a.strip()],
                    "nivel_min": _entero(limpio[2] if len(limpio) > 2 else None), "nivel_max": _entero(limpio[3] if len(limpio) > 3 else None),
                    "pj_min": _entero(limpio[4] if len(limpio) > 4 else None), "pj_max": _entero(limpio[5] if len(limpio) > 5 else None),
                    "oficial": norm(limpio[6] if len(limpio) > 6 else "") == "oficial", "sesiones": limpio[7] if len(limpio) > 7 else "",
                    "precio": limpio[8] if len(limpio) > 8 else "", "fecha": (limpio[9] if len(limpio) > 9 else "")[:10],
                    "categorias": [], "etiquetas": [], "linea": "", "juego": "aventuras", "tipo": "aventura", "licencia": "", "mas_info": "",
                    "url": m.group(1) if m.group(1).startswith("http") else WEB + m.group(1), "portada": "", "descarga": "", "descarga_externa": False,
                    "solo_web": True})
    if not out:
        raise RuntimeError("no se ha podido leer la tabla de la web del Códex")
    return out, {}


def catalogo(forzar=False, progreso=lambda *a, **k: None, horas=6):
    """Las aventuras del Códex (en caché unas horas). → {"t", "entradas", "origen", "error"}."""
    cache = leer_cache()
    if not forzar and cache.get("entradas") and time.time() - cache.get("t", 0) < horas * 3600:
        return cache
    if os.environ.get("MARCA2FOUNDRY_SIN_RED"):
        return {**cache, "error": "Sin conexión (MARCA2FOUNDRY_SIN_RED)."}
    errores = []
    for nombre, f in (("GitHub", lambda: _por_api(cache, progreso)), ("git", lambda: _por_git(progreso)), ("web", lambda: _por_web(progreso))):
        try:
            entradas, shas = f()
            entradas.sort(key=lambda e: (e.get("fecha") or "", e["titulo"]), reverse=True)
            nuevo = {**cache, "t": time.time(), "entradas": entradas, "shas": shas, "origen": nombre, "error": None}
            antes = {e["slug"] for e in cache.get("entradas", [])}
            nuevo["nuevas"] = sorted({e["slug"] for e in entradas} - antes) if antes else []
            _guardar_cache(nuevo)
            return nuevo
        except Exception as e:  # noqa: BLE001
            errores.append(f"{nombre}: {e}")
    return {**cache, "error": "No se ha podido leer el Códex (" + "; ".join(errores) + ")" + (" — se muestra la última copia." if cache.get("entradas") else "")}


def marcar_visto():
    c = leer_cache()
    c["visto"] = time.time(); c["nuevas"] = []
    _guardar_cache(c)


# ---------------------------------------------------------------- descargas
def carpeta_descargas(slug):
    return os.path.join(CARPETA, "descargas", re.sub(r"[^\w\-.]+", "_", slug))


def _buscar_descarga_en_web(e):
    """Para entradas leídas de la web: el enlace «Descarga» de la página de la aventura."""
    pagina = _get(e["url"], binario=False)
    m = re.search(r'href="([^"]*/posts/downloads/[^"]+)"', pagina) or re.search(r'href="(https?://[^"]+\.(?:pdf|zip|rar))"', pagina, re.I)
    if not m:
        return None
    u = html.unescape(m.group(1))
    return u if u.startswith("http") else WEB + u


def descargar(e, progreso=lambda *a, **k: None, timeout=300):
    """Descarga el archivo de la aventura (si no está ya) y devuelve su ruta."""
    destino = carpeta_descargas(e["slug"])
    os.makedirs(destino, exist_ok=True)
    urls = urls_descarga(e)
    if not urls and e.get("solo_web"):
        u = _buscar_descarga_en_web(e)
        urls = [u] if u else []
    if not urls:
        raise RuntimeError("Esta entrada del Códex no tiene archivo para descargar" + (f": mira {e['mas_info']}" if e.get("mas_info") else "."))
    nombre = os.path.basename(urllib.parse.unquote(urllib.parse.urlparse(urls[0]).path)) or "aventura.pdf"
    ruta = os.path.join(destino, nombre)
    if os.path.exists(ruta) and os.path.getsize(ruta) > 1024 and _tipo(ruta):
        return ruta
    errores = []
    for u in urls:
        if not re.match(r"https?://", u, re.I):          # el enlace viene del catálogo: nunca un archivo de este ordenador
            errores.append("el enlace no es de una web"); continue
        try:
            progreso(f"Descargando {nombre} de {urllib.parse.urlparse(u).netloc}…")
            req = urllib.request.Request(u, headers=AGENTE)
            with urllib.request.urlopen(req, timeout=timeout) as r, open(ruta + ".part", "wb") as f:
                total = int(r.headers.get("Content-Length") or 0); hecho = 0; ultimo = 0
                while True:
                    trozo = r.read(1 << 20)
                    if not trozo:
                        break
                    f.write(trozo); hecho += len(trozo)
                    if total and hecho - ultimo > (4 << 20):
                        ultimo = hecho
                        progreso(f"…{hecho >> 20} de {total >> 20} MB", end="\r")
            if total and hecho != total:
                raise RuntimeError(f"la descarga se ha cortado ({hecho >> 20} de {total >> 20} MB)")
            if not _tipo(ruta + ".part"):
                raise RuntimeError("lo descargado no es un PDF, ZIP ni RAR (¿una página de aviso?)")
            os.replace(ruta + ".part", ruta)
            return ruta
        except Exception as ex:  # noqa: BLE001
            errores.append(f"{urllib.parse.urlparse(u).netloc}: {ex}")
            try:
                os.remove(ruta + ".part")
            except OSError:
                pass
    raise RuntimeError("No se ha podido descargar: " + "; ".join(errores))


def _tipo(ruta):
    try:
        with open(ruta, "rb") as f:
            cab = f.read(8)
    except OSError:
        return None
    return "pdf" if cab.startswith(b"%PDF") else "zip" if cab.startswith(b"PK") else "rar" if cab.startswith(b"Rar!") else None


def herramienta_rar():
    """Programa para abrir .rar (o None)."""
    for p in ("7z", "7za", "7zz", "unrar", "bsdtar"):
        if shutil.which(p):
            return p
    for c in (r"C:\Program Files\7-Zip\7z.exe", r"C:\Program Files (x86)\7-Zip\7z.exe", "/opt/homebrew/bin/7zz", "/usr/local/bin/7zz"):
        if os.path.exists(c):
            return c
    tar = shutil.which("tar")
    if tar:
        try:
            v = subprocess.run([tar, "--version"], capture_output=True, text=True, timeout=10).stdout
            if "bsdtar" in v or "libarchive" in v:
                return tar
        except Exception:  # noqa: BLE001
            pass
    return None


def abrir_paquete(ruta, progreso=lambda *a, **k: None):
    """Extrae un .zip o .rar junto al archivo y devuelve la lista de PDF que contiene (ruta, tamaño, páginas), los más
    probables primero (el módulo, no los mapas sueltos ni las fichas)."""
    t = _tipo(ruta)
    if t == "pdf":
        return [_info_pdf(ruta)]
    final = dest = os.path.splitext(ruta)[0] + "_archivos"
    if not os.path.isdir(final) or not os.listdir(final):
        dest = final + ".part"; shutil.rmtree(dest, ignore_errors=True); os.makedirs(dest)      # si se corta a medias, la próxima vez se empieza de nuevo
        if t == "zip":
            with zipfile.ZipFile(ruta) as z:
                if sum(m.file_size for m in z.infolist()) > 4 << 30:
                    raise RuntimeError("El .zip ocupa más de 4 GB descomprimido: no se abre")
                for m in z.infolist():
                    n = os.path.normpath(m.filename)
                    if n.startswith("..") or os.path.isabs(n):
                        continue
                    z.extract(m, dest)
        elif t == "rar":
            h = herramienta_rar()
            if not h:
                raise RuntimeError("Para abrir el .rar hace falta 7-Zip, unrar o bsdtar. Instala 7-Zip (7-zip.org) o descomprímelo a mano y arrastra el PDF.")
            base = os.path.basename(h).lower()
            if base.startswith("7z"):
                cmd = [h, "x", "-y", f"-o{dest}", ruta]
            elif base.startswith("unrar"):
                cmd = [h, "x", "-o+", ruta, dest + os.sep]
            else:
                cmd = [h, "-xf", ruta, "-C", dest]
            progreso("Descomprimiendo…")
            r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=600)
            if r.returncode and not any(f.lower().endswith(".pdf") for _, _, fs in os.walk(dest) for f in fs):
                raise RuntimeError("No se ha podido descomprimir el .rar: " + (r.stderr or r.stdout).strip()[-200:])
        else:
            raise RuntimeError("Formato de archivo desconocido")
        shutil.rmtree(final, ignore_errors=True); os.rename(dest, final)
    pdfs = [_info_pdf(os.path.join(d, f)) for d, _, fs in os.walk(final) for f in fs if f.lower().endswith(".pdf") and not os.path.islink(os.path.join(d, f))]
    secundario = re.compile(r"mapa|map\b|maps|pregenerad|hoja|ficha|handout|portada|cover|ayuda|resumen|cartel|tablero", re.I)
    pdfs.sort(key=lambda p: (bool(secundario.search(os.path.basename(p["ruta"]))), -(p["paginas"] or 0), -p["tam"]))
    return pdfs


def _info_pdf(ruta):
    try:
        import pymupdf
        with pymupdf.open(ruta) as d:
            pags = len(d)
    except Exception:  # noqa: BLE001
        pags = None
    return {"ruta": ruta, "nombre": os.path.basename(ruta), "tam": os.path.getsize(ruta), "paginas": pags}


def portada(e, timeout=20):
    """Ruta local de la portada (se descarga una vez)."""
    d = os.path.join(CARPETA, "portadas")
    os.makedirs(d, exist_ok=True)
    if not e.get("portada"):
        return None
    ruta = os.path.join(d, re.sub(r"[^\w\-.]+", "_", e["portada"]))
    for r in (os.path.splitext(ruta)[0] + ".jpg", ruta):     # la miniatura se guarda siempre como .jpg
        if os.path.exists(r) and os.path.getsize(r) > 200:
            return r
    for u in urls_portada(e):
        try:
            datos = _get(u, timeout)
            if len(datos) > 200:
                try:      # miniatura ligera para la lista
                    from PIL import Image
                    im = Image.open(io.BytesIO(datos)).convert("RGB"); im.thumbnail((360, 480))
                    ruta = os.path.splitext(ruta)[0] + ".jpg"
                    im.save(ruta, "JPEG", quality=82)
                except Exception:  # noqa: BLE001
                    open(ruta, "wb").write(datos)
                return ruta
        except Exception:  # noqa: BLE001
            continue
    return None


# ---------------------------------------------------------------- ¿ya convertida?
def proyectos_de(e, proyectos):
    """Proyectos (de la carpeta de proyectos) que corresponden a esta aventura del Códex."""
    out = []
    nt = norm(re.sub(r"^\s*[A-Z]{1,3}\d{1,2}\s*[-–:.]\s*", "", e["titulo"]))
    for p in proyectos:
        c = p.get("codex") or {}
        if c.get("slug") == e["slug"]:
            out.append(p); continue
        tp = norm(p.get("titulo"))
        mismo_codigo = e.get("codigo") and (p.get("codigo") or "").upper() == e["codigo"].upper()
        parecido = nt == tp or ((nt in tp or tp in nt) and min(len(nt), len(tp)) / max(len(nt), len(tp), 1) >= 0.75)
        if (nt and len(nt) > 5 and parecido and (not p.get("codigo") or not e.get("codigo") or mismo_codigo)) or \
                (mismo_codigo and nt and set(nt.split()) & set(tp.split())):
            out.append(p)
    return out


def arreglar_titulo(pr, titulo):
    """En un PDF escaneado el título leído por OCR sale con erratas («La Luz Oe€ Valon»): se usa el del Códex si es claramente el mismo o si el leído no se entiende."""
    import difflib
    from .foundry import slug
    a, b = norm(pr.get("titulo") or ""), norm(titulo or "")
    if not b or a == b:
        return pr
    r = difflib.SequenceMatcher(None, a, b).ratio(); escaneada = 1 in (pr.get("paginas_ocr") or []) or 2 in (pr.get("paginas_ocr") or [])
    if re.match(r"(?:ganchos?|introduccion|indice|creditos|capitulo|trasfondo|contenido)\b", a) or len(a) > 70 or 0.72 <= r < 1 or (escaneada and (r > 0.5 or not a)) or not a:
        cod = pr.get("codigo") or ""; auto = "marca-" + slug((cod + " " if cod else "") + (pr.get("titulo") or ""), 40)
        if pr.get("id_modulo") == auto:
            pr["id_modulo"] = "marca-" + slug((cod + " " if cod else "") + titulo, 40)
        pr["titulo"] = titulo
    return pr
