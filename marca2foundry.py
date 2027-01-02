#!/usr/bin/env python3
"""marca2foundry — convierte aventuras en PDF de «Aventuras en la Marca del Este» / «Crónicas de la Marca»
en un módulo de Foundry VTT (v13/v14) para el sistema «La Marca del Este» (marca-del-este).

  python3 marca2foundry.py convertir aventura.pdf                 # PDF → módulo (.zip) en un paso
  python3 marca2foundry.py extraer aventura.pdf -o proyecto/      # 1) PDF → proyecto.json + imágenes + revision.html
  python3 marca2foundry.py construir proyecto/                    # 2) proyecto (revisado) → módulo
  python3 marca2foundry.py lote carpeta_con_pdfs/ -o salida/      # todos los PDF de una carpeta
  python3 marca2foundry.py diagnostico                            # comprueba que está todo instalado
  python3 marca2foundry.py interfaz                               # interfaz gráfica en el navegador (también sin argumentos)
  python3 marca2foundry.py actualizar                             # descarga el sistema y actualiza la referencia
  python3 marca2foundry.py actualizar --app                       # instala la última versión de esta aplicación
  python3 marca2foundry.py reenlazar salida/mi-aventura           # revisa los enlaces con los compendios actuales
  python3 marca2foundry.py codex niebla                           # busca en el Códex de la Marca
  python3 marca2foundry.py codex --convertir b24-la-niebla        # descarga del Códex y convierte

Opciones: --juego aventuras|cronicas  --para aventuras|cronicas|ambos  --ocr auto|siempre|nunca  --sin-imagenes  --autor NOMBRE
          --paginas 12-40  (solo esa parte del PDF)  --separar  (un módulo por cada aventura que traiga)
          --instalar [RUTA|auto]  (copia el módulo a la carpeta Data/modules de Foundry)
          --abrir (abre revision.html)  --forzar (re-extrae aunque hayas editado proyecto.json)  -v (trazas de error)
"""
import argparse, glob, os, re, sys, time, webbrowser

RAIZ = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, RAIZ)
VERSION = "2.21.1"


def _ref():
    from m2f import sistema
    sistema.comprobar_al_iniciar()
    ref = sistema.cargar_referencia()
    if not ref:
        print("⚠ No hay referencia del sistema: ejecuta «marca2foundry.py actualizar» (no se enlazarán objetos ni conjuros).")
    return ref


def diagnostico():
    ok = True
    def linea(bien, texto, ayuda=""):
        nonlocal ok
        ok &= bien or ayuda.startswith("(opcional)")
        print(f"  {'✔' if bien else '✘'} {texto}" + (f"\n      → {ayuda}" if not bien and ayuda else ""))
    print(f"marca2foundry {VERSION} — diagnóstico")
    linea(sys.version_info >= (3, 9), f"Python {sys.version.split()[0]}", "Hace falta Python 3.9 o superior")
    for mod, pip in (("pymupdf", "pymupdf"), ("PIL", "Pillow"), ("numpy", "numpy")):
        try:
            __import__(mod); linea(True, f"módulo {pip}")
        except ImportError:
            linea(False, f"módulo {pip}", ("(opcional) mejora la detección de mapas y cuadrículas: " if mod == "numpy" else "") + f"pip install {pip}")
    from m2f.externos import binario, ejecutar
    node = binario("node")
    v = (ejecutar([node, "--version"]).stdout or "").strip() if node else ""
    linea(bool(node) and int((v.lstrip("v").split(".") or ["0"])[0] or 0) >= 18, f"Node.js {v or '(no encontrado)'}", "Instala Node.js 18+ (https://nodejs.org) para compilar los compendios")
    linea(os.path.isdir(os.path.join(RAIZ, "node_modules", "@foundryvtt")), "CLI de Foundry (node_modules)", "(opcional) se instala sola la primera vez; o ejecuta «npm install» aquí")
    tess = binario("tesseract")
    langs = (ejecutar([tess, "--list-langs"]).stdout or "") if tess else ""
    from m2f import ocr
    linea(bool(tess), "Tesseract OCR", "(opcional) lee más rápido los PDF escaneados y los números de los mapas")
    linea(ocr.disponible(), "OCR incluido (onnxruntime)", "(opcional) lee los PDF escaneados sin Tesseract: pip install onnxruntime")
    if tess:
        linea("spa" in langs.split(), "Tesseract: idioma español (spa)", "(opcional) instala el paquete de idioma «spa» de Tesseract")
    from m2f import sistema
    ref = sistema.cargar_referencia()
    linea(bool(ref), f"referencia del sistema {(ref.get('sistema') or {}).get('version', '')} ({sistema.ruta_referencia()})", "Ejecuta «marca2foundry.py actualizar»")
    for mod in ("scipy",):
        try:
            __import__(mod); linea(True, "módulo scipy")
        except ImportError:
            linea(False, "módulo scipy", "(opcional) necesario para leer los números de zona de los mapas: pip install scipy")
    from m2f.construir import carpeta_foundry
    d = carpeta_foundry()
    print(f"  {'✔' if d else '·'} carpeta de datos de Foundry: {d or 'no encontrada (usa --instalar RUTA)'}")
    print("Todo listo." if ok else "Hay requisitos sin cumplir (ver arriba).")
    return ok


def cmd_extraer(a, pdf=None, salida=None):
    from m2f import extraer as ex, informe
    from m2f.foundry import slug
    from m2f.registro import Registro
    from m2f import aventuras
    pdf = pdf or a.pdf
    if getattr(a, "motor_ocr", "auto") != "auto":
        os.environ["M2F_OCR_MOTOR"] = a.motor_ocr
    base = slug(os.path.splitext(os.path.basename(pdf))[0], 50); pags = getattr(a, "paginas", None); titulo = getattr(a, "titulo", "") or ""
    ex.abrir_pdf(pdf)
    if pags:
        import pymupdf
        with pymupdf.open(pdf) as d:
            try:
                pags = aventuras.paginas_de(pags, len(d))
            except ValueError as e:
                raise ex.ErrorPDF(str(e)) from e
        base = slug(titulo, 50) if titulo else f"{base}-pag-{pags[0]}-{pags[-1]}"
    salida = salida or a.salida or os.path.join(os.getcwd(), base)
    if pags:
        os.makedirs(salida, exist_ok=True); pdf = aventuras.recortar(pdf, pags, os.path.join(salida, base + ".pdf"), titulo)
        print(f"Páginas elegidas: {aventuras.rango(pags)}")
    elif not getattr(a, "separar", False) and (varias := aventuras.detectar(pdf)):
        print(f"ℹ Este PDF parece traer {len(varias)} aventuras: " + "; ".join(f"«{v['titulo']}» ({v['desde']}-{v['hasta']})" for v in varias)
              + ".\n  Con --separar se hace un módulo de cada una, y con --paginas 12-40 solo de esas páginas.")
    reg = Registro(os.path.join(salida, "registro.txt"), detallado=a.detallado)
    pr = ex.extraer(pdf, salida, juego=a.juego, ocr=a.ocr, imagenes_on=not a.sin_imagenes, ref=_ref(), progreso=reg, forzar=a.forzar)
    r = informe.generar(salida)
    print(f"Proyecto en {salida}\n  revisión: {r}" + (f"\n  {len(pr['avisos'])} avisos (ver revisión o registro.txt)" if pr.get("avisos") else ""))
    if getattr(a, "abrir", False):
        webbrowser.open("file://" + os.path.abspath(r))
    return salida


def cmd_separar(a):
    """Un proyecto por cada aventura que traiga el PDF. → [carpeta]"""
    from m2f import aventuras
    from m2f.foundry import slug
    varias = aventuras.detectar(a.pdf)
    if not varias:
        print("Solo se ve una aventura en este PDF: se convierte entero."); return [cmd_extraer(a)]
    raiz, hechas = a.salida or os.path.join(os.getcwd(), slug(os.path.splitext(os.path.basename(a.pdf))[0], 50)), []
    for v in varias:
        print(f"\n«{v['titulo']}» (páginas {v['desde']}-{v['hasta']})")
        a.paginas, a.titulo = f"{v['desde']}-{v['hasta']}", v["titulo"]
        hechas.append(cmd_extraer(a, salida=os.path.join(raiz, f"{len(hechas) + 1}-{slug(v['titulo'], 40)}")))
    return hechas


def cmd_construir(a, carpeta=None):
    from m2f import construir as co
    carpeta = carpeta or a.proyecto
    destino, zipf = co.construir(carpeta, compilar_packs=not a.sin_compilar, autor=a.autor, instalar=a.instalar, para=getattr(a, "para", None),
                                  crear=getattr(a, "crear", None), biblioteca=False if getattr(a, "sin_biblioteca", False) else None)
    if isinstance(destino, list):
        print("Módulos: " + ", ".join(destino) + (f"\nZIP con los dos: {zipf}" if zipf else ""))
    else:
        print(f"Módulo: {destino}" + (f"\nZIP para instalar: {zipf}" if zipf else ""))
    return destino, zipf


def main():
    for f in (sys.stdout, sys.stderr):       # en Windows, si la salida no es la consola, no admite «✔»
        try:
            f.reconfigure(encoding="utf-8", errors="replace")
        except (AttributeError, ValueError):
            pass
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--version", action="version", version=f"marca2foundry {VERSION}")
    sub = ap.add_subparsers(dest="orden", required=True)
    def comunes(p, construir=True, extraer=True):
        p.add_argument("-v", "--detallado", action="store_true", help="muestra las trazas completas de los errores")
        if extraer:
            p.add_argument("--juego", choices=["aventuras", "cronicas"], default="aventuras", help="reglamento de las fichas (por defecto: aventuras)")
            p.add_argument("--ocr", choices=["auto", "siempre", "nunca"], default="auto", help="OCR para páginas sin texto (por defecto: auto)")
            p.add_argument("--motor-ocr", choices=["auto", "tesseract", "incluido"], default="auto", help="con qué se leen las páginas escaneadas (auto: Tesseract si está instalado; si no, el incluido)")
            p.add_argument("--sin-imagenes", action="store_true", help="no extraer ilustraciones ni mapas")
            p.add_argument("--forzar", action="store_true", help="vuelve a extraer aunque proyecto.json tenga cambios (guarda copia .bak)")
            p.add_argument("--abrir", action="store_true", help="abre revision.html en el navegador al terminar")
        if construir:
            p.add_argument("--autor", default="", help="autor que figura en el módulo")
            p.add_argument("--sin-compilar", action="store_true", help="no compilar los compendios (deja solo src/packs en JSON)")
            p.add_argument("--instalar", nargs="?", const="auto", default=None, metavar="RUTA", help="copia el módulo a Foundry (carpeta Data; sin RUTA la busca sola)")
            p.add_argument("--para", choices=["aventuras", "cronicas", "ambos"], default=None,
                           help="reglamento del módulo («ambos»: uno para cada uno); el que no es el del PDF se convierte con el apéndice de conversión")
            p.add_argument("--crear", choices=["modulo", "mundo", "ambos"], default=None,
                           help="qué crear: módulo (por defecto), mundo de Foundry con la aventura cargada, o los dos")
            p.add_argument("--mundo", dest="crear", action="store_const", const="mundo", help="atajo de --crear mundo")
            p.add_argument("--sin-biblioteca", action="store_true", help="no añadir la aventura a la biblioteca de aventuras")
    def partes(p):
        q = p.add_mutually_exclusive_group()
        q.add_argument("--paginas", metavar="RANGO", help="solo esas páginas del PDF: 12-40, o 12-40,55")
        q.add_argument("--separar", action="store_true", help="si el PDF trae varias aventuras, un proyecto por cada una")
        p.add_argument("--titulo", help="título de la aventura (con --paginas)")
    p = sub.add_parser("extraer", help="PDF → proyecto editable"); p.add_argument("pdf"); p.add_argument("-o", "--salida"); comunes(p, construir=False); partes(p)
    p = sub.add_parser("construir", help="proyecto → módulo de Foundry"); p.add_argument("proyecto"); comunes(p, extraer=False)
    p = sub.add_parser("convertir", help="PDF → módulo en un paso"); p.add_argument("pdf"); p.add_argument("-o", "--salida"); comunes(p); partes(p)
    p = sub.add_parser("lote", help="convierte todos los PDF de una carpeta"); p.add_argument("carpeta"); p.add_argument("-o", "--salida", default="salida"); comunes(p)
    p = sub.add_parser("revisar", help="regenera y abre revision.html de un proyecto"); p.add_argument("proyecto")
    sub.add_parser("diagnostico", help="comprueba las dependencias")
    p = sub.add_parser("interfaz", help="abre la interfaz gráfica en el navegador"); p.add_argument("--carpeta", help="carpeta de proyectos"); p.add_argument("--puerto", type=int, default=8765)
    p.add_argument("--no-abrir", action="store_true", help="no abre el navegador")
    p = sub.add_parser("actualizar", help="descarga el sistema La Marca del Este y regenera la referencia (con --app, actualiza esta aplicación)")
    p.add_argument("--forzar", action="store_true"); p.add_argument("--app", action="store_true", help="instala la última versión de marca2foundry")
    p = sub.add_parser("codex", help="aventuras del Códex de la Marca: listar, descargar o convertir")
    p.add_argument("buscar", nargs="?", default="", help="texto a buscar (título, autor, línea…)")
    p.add_argument("--descargar", metavar="SLUG"); p.add_argument("--convertir", metavar="SLUG"); p.add_argument("-o", "--salida", default="salida")
    p.add_argument("--actualizar", action="store_true", help="vuelve a leer el catálogo"); comunes(p)
    p = sub.add_parser("biblioteca", help="módulo único con todas las aventuras: listar, quitar, compilar o instalar")
    p.add_argument("accion", nargs="?", default="listar", choices=["listar", "quitar", "compilar", "instalar", "auto"])
    p.add_argument("aventura", nargs="?", help="id del módulo de la aventura (quitar) o on/off (auto)")
    p.add_argument("--cronicas", action="store_true", help="la biblioteca de Crónicas"); p.add_argument("--ruta", default="auto", help="carpeta Data de Foundry (instalar)")
    p = sub.add_parser("reenlazar", help="vuelve a buscar en los compendios las fichas, conjuros y objetos de un proyecto"); p.add_argument("proyecto")
    if len(sys.argv) == 1:          # doble clic en el ejecutable: interfaz gráfica
        sys.argv.append("interfaz")
    a = ap.parse_args()
    t0 = time.time()
    from m2f.extraer import ErrorPDF
    from m2f.validar import ProyectoInvalido
    try:
        if a.orden == "diagnostico":
            sys.exit(0 if diagnostico() else 1)
        elif a.orden == "interfaz":
            from m2f import interfaz
            interfaz.lanzar(a.carpeta, a.puerto, not a.no_abrir)
            return
        elif a.orden == "actualizar" and a.app:
            from m2f import aplicacion
            e = aplicacion.estado()
            print(f"Instalada: {e['actual']} ({e['modo']}); última: {(e['ultima'] or {}).get('version', '?')}" + (f" — {e['error']}" if e["error"] else ""))
            if not e["hay_nueva"] and not a.forzar:
                print("Ya tienes la última versión."); return
            r = aplicacion.actualizar()
            print(r["mensaje"])
            if r.get("reiniciar") == "script":
                os._exit(0)
            return
        elif a.orden == "codex":
            from m2f import codex
            c = codex.catalogo(forzar=a.actualizar, progreso=print)
            if c.get("error"):
                print("⚠", c["error"])
            slug = a.descargar or a.convertir
            if slug:
                e = next((x for x in c["entradas"] if x["slug"] == slug), None)
                if not e:
                    sys.exit(f"No está en el catálogo: {slug}")
                archivo = codex.descargar(e, progreso=print)
                pdfs = codex.abrir_paquete(archivo, progreso=print)
                print(f"Descargado: {archivo}"); [print(f"  {p['nombre']} ({p['paginas']} pág.)") for p in pdfs]
                if a.convertir and pdfs:
                    dest = os.path.join(a.salida, re.sub(r"[^A-Za-z0-9_\-]+", "-", codex.norm(e["slug"]).replace(" ", "-")))
                    sys.argv = [sys.argv[0], "convertir", pdfs[0]["ruta"], "-o", dest] + (["--juego", e["juego"]] if e["juego"] in ("aventuras", "cronicas") else []) \
                        + (["--para", a.para] if a.para else [])
                    return main()
                return
            q = codex.norm(a.buscar)
            for e in c["entradas"]:
                if q and q not in codex.norm(" ".join([e["titulo"], e["linea"], " ".join(e["autores"]), " ".join(e["etiquetas"])])):
                    continue
                niv = f"niv. {e['nivel_min']}-{e['nivel_max']}" if e.get("nivel_min") else ""
                print(f"{e['slug']:45} {e['titulo'][:45]:45} {e['linea'] or '':10} {niv:11} {'oficial' if e['oficial'] else 'comunidad'}  {e['fecha']}")
            return
        elif a.orden == "biblioteca":
            from m2f import biblioteca as bib
            juego = "cronicas" if a.cronicas else "aventuras"
            if a.accion == "quitar":
                bib.quitar(juego, a.aventura or sys.exit("Indica el id de la aventura")); print("Quitada.")
            elif a.accion == "compilar":
                print(bib.compilar_biblioteca(juego) or "La biblioteca está vacía")
            elif a.accion == "instalar":
                print("Instalada en", bib.instalar(juego, a.ruta))
            elif a.accion == "auto":
                bib.guardar_ajustes({"biblioteca_automatica": (a.aventura or "on") != "off"}); print("Hecho.")
            e = bib.estado()
            print(f"Añadir automáticamente: {'sí' if e['automatica'] else 'no'}")
            for b in e["bibliotecas"]:
                print(f"\n{b['titulo']} ({b['id']}) {('v' + b['version']) if b['version'] else '(vacía)'} — {b['carpeta']}")
                for x in b["aventuras"]:
                    print(f"  {x['id']:45} {x['titulo'][:40]:40} {x['fecha']}")
            return
        elif a.orden == "reenlazar":
            from m2f import sistema, enriquecer
            import json as _json, shutil as _sh
            ruta = os.path.join(a.proyecto, "proyecto.json") if os.path.isdir(a.proyecto) else a.proyecto
            pr = _json.load(open(ruta, encoding="utf-8"))
            r = enriquecer.reenlazar(pr, sistema.cargar_referencia())
            _sh.copy2(ruta, ruta + ".bak")
            with open(ruta, "w", encoding="utf-8") as f:
                _json.dump(pr, f, ensure_ascii=False, indent=1)
            print(f"{r['fichas']} fichas, {r['conjuros']} conjuros y {r['objetos']} objetos cambian de enlace"
                  + (f"; {r['enlaces_rotos']} enlaces ya no existen" if r["enlaces_rotos"] else "") + ". Vuelve a construir el módulo.")
            return
        elif a.orden == "actualizar":
            from m2f import sistema
            hecho, cambios = sistema.actualizar(forzar=a.forzar)
            print("Referencia actualizada." if hecho else "Sin cambios.")
            if cambios:
                print(f"⚠ El formato de {len(cambios)} tipos de documento ha cambiado (detalles en {os.path.join(sistema.USUARIO, 'cambios_formato.json')}). "
                      "Las fichas se generan a partir de las plantillas nuevas; revisa el módulo tras convertir.")
        elif a.orden == "revisar":
            from m2f import informe
            webbrowser.open("file://" + os.path.abspath(informe.generar(a.proyecto)))
        elif a.orden == "extraer":
            cmd_separar(a) if a.separar else cmd_extraer(a)
        elif a.orden == "construir":
            cmd_construir(a)
        elif a.orden == "convertir":
            for c in cmd_separar(a) if a.separar else [cmd_extraer(a)]:
                cmd_construir(a, c)
        elif a.orden == "lote":
            from m2f.foundry import slug
            pdfs = sorted(glob.glob(os.path.join(a.carpeta, "*.pdf")) + glob.glob(os.path.join(a.carpeta, "*.PDF")))
            if not pdfs:
                raise ErrorPDF(f"No hay PDF en {a.carpeta}")
            os.makedirs(a.salida, exist_ok=True)
            resumen = []
            for n, pdf in enumerate(pdfs, 1):
                print(f"\n[{n}/{len(pdfs)}] {os.path.basename(pdf)}")
                try:
                    carpeta = cmd_extraer(a, pdf, os.path.join(a.salida, slug(os.path.splitext(os.path.basename(pdf))[0], 50)))
                    resumen.append((pdf, cmd_construir(a, carpeta)[1] or carpeta, ""))
                except KeyboardInterrupt:
                    raise
                except Exception as e:  # noqa: BLE001 — sigue con el resto
                    resumen.append((pdf, "", str(e).splitlines()[0]))
                    print(f"  ✘ {e}")
            print("\nResumen:")
            with open(os.path.join(a.salida, "resumen.txt"), "w", encoding="utf-8") as f:
                for pdf, r, err in resumen:
                    l = f"  {'✔' if not err else '✘'} {os.path.basename(pdf)} → {r or err}"
                    print(l); f.write(l + "\n")
            if any(err for _, _, err in resumen):
                sys.exit(1)
    except (ErrorPDF, ProyectoInvalido, RuntimeError) as e:
        print(f"✘ {e}", file=sys.stderr)
        if getattr(a, "detallado", False):
            raise
        sys.exit(1)
    except KeyboardInterrupt:
        print("\nInterrumpido.", file=sys.stderr)
        sys.exit(130)
    print(f"Hecho en {time.time() - t0:.0f} s.")


if __name__ == "__main__":
    main()
