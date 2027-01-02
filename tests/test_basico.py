"""Pruebas de regresión de los analizadores (sin PDF). Ejecuta: python3 -m unittest discover tests"""
import atexit, contextlib, copy, io, json, os, re, shutil, sys, tempfile, time, unittest
RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RAIZ)
CASA = tempfile.mkdtemp(prefix="m2f-pruebas-"); atexit.register(shutil.rmtree, CASA, ignore_errors=True)
os.environ.update(HOME=CASA, USERPROFILE=CASA)      # ni leen ni escriben en los ajustes, el registro o los proyectos del usuario
from m2f import fichas, tablas, objetos, validar
from m2f.estructura import Parrafo

from m2f.sistema import cargar_referencia
REF = cargar_referencia()
from m2f import aprender, ia  # noqa: F401


class Fichas(unittest.TestCase):
    def test_formato_punto_y_coma(self):
        d = fichas.analizar("CA: 7 [12]; DG: 2 (6 PG); Mov: 10 m; Ataque: 1 arma (espada corta, daga y ballesta ligera); Daño: por arma; Salvación: Lad3; Moral: 7; Tesoro: 50 mo; Al: Caótico; PX: 20.", "Bandidos")
        self.assertEqual((d["ca"], d["ca_asc"], d["dg"], d["pg"], d["px"], d["moral"]), (7, 12, 2, 6, 20, 7))
        self.assertEqual((d["ts_clase"], d["ts_nivel"], d["alineamiento"]), ("Ladrón", 3, "Caótico"))

    def test_formato_comas_atq(self):
        d = fichas.analizar("CA: 5 [14], DG: 5 (32 PG), ATQ: 2 x zarpazos (1d8/1d8) o mordedura (1d4), BA: +4, Mov: 12, TS: G3, ML: 9, Tesoro: 1.500 mo, AL: Neutral, PX: 175.", "OSO LECHUZA")
        self.assertEqual(d["nombre"], "Oso lechuza")
        self.assertEqual([a[1] for a in d["ataques"]], ["1d8", "1d8", "1d4"])
        self.assertEqual(d["ba"], 4)

    def test_formato_compacto(self):
        d = fichas.analizar("CA 8[11]; Dg 2d8 (10); Ba +1, Daño garras (1d8): TS G1 ;Mov 12, Moral 12; AL C; VT - PX 20", "ZOMBI")
        self.assertEqual((d["ca"], d["dg"], d["pg"], d["px"], d["alineamiento"]), (8, 2, 10, 20, "Caótico"))
        self.assertEqual(d["ataques"][0][1], "1d8")

    def test_dos_columnas(self):
        d = fichas.analizar("Clase de armadura: 7 [11] TS: G1 Dados de golpe: 1 (7 pg) Moral: 12 Ataque: 1 x golpetazo (1d3) Tesoro: Ninguno BA: +1 Alineamiento: Neutral Movimiento: 9 Valor PX: 15", "Micónidos (3)")
        self.assertEqual((d["nombre"], d["numero"], d["pg"], d["px"]), ("Micónidos", "3", 7, 15))

    def test_px_con_miles_y_ca_negativa(self):
        d = fichas.analizar("CA: -3 [22]; DG: 15 (120 PG); MV: 50 m; ATQ: 2 garras, mordisco; Daño: Garra 2d10+15, mordisco 1d10+5; TS: Gue15; ML: n/a; AL: Caótico; PX: 25.000.", "Ithaqua")
        self.assertEqual((d["ca"], d["px"], d["moral"]), (-3, 25000, 12))

    def test_pnj(self):
        d = fichas.analizar("CA: 4 (cota de malla +1); DG: 8; PG: 40; Movimiento: 10 metros; Ataque: 1, espada larga +2; Daño: 1d10+2; Salvación: Gue8; Moral: 11; Alineamiento: Legal", "Príncipe Bedewall")
        self.assertTrue(d["pnj"])
        self.assertEqual(d["ataques"][0][:2], ["Espada larga +2", "1d10+2"] if isinstance(d["ataques"][0], list) else ("Espada larga +2", "1d10+2"))

    def test_no_es_ficha(self):
        self.assertIsNone(fichas.analizar("CA: lo que sea, sin más datos", "x"))


class Tablas(unittest.TestCase):
    def test_lista_numerada(self):
        P = lambda t: Parrafo("texto", t, [(t, False, False)], 1)
        ps = [P("Encuentros aleatorios en las alcantarillas (1d6)"), P("1.-Zombis: grupos de 1d4 zombis."), P("2.-Ratas gigantes zombis."),
              P("3.-Cubo gelatinoso."), P("4.-Acólitos con un barril."), P("5-6 .- no hay encuentro"), P("Fin del capítulo.")]
        t = tablas.detectar_listas(ps)
        self.assertEqual(len(t), 1)
        self.assertEqual([f["rango"] for f in t[0]["filas"]], [[1, 1], [2, 2], [3, 3], [4, 4], [5, 6]])


class Objetos(unittest.TestCase):
    def test_arma_mas_bonificador(self):
        cat = objetos.Catalogo(REF, "aventuras")
        P = Parrafo("texto", "encontrar un arcón con 200 mo, una cota de malla +1, una espada larga +2 y un Bastón de Luz.", [], 3)
        nombres = {e["doc"]["name"]: e["doc"] for e in objetos.detectar([P], cat, "Prueba")}
        self.assertIn("Espada larga +2", nombres)
        self.assertEqual(nombres["Espada larga +2"]["system"]["bonus"], 2)
        self.assertIn("Bastón de Luz", nombres)
        self.assertTrue(any(n.startswith("Cota de malla") and n.endswith("+1") for n in nombres))


class TodoElCodex(unittest.TestCase):
    """Formatos encontrados al pasar todas las aventuras del Códex."""
    def fichas(self, *ps):
        from types import SimpleNamespace as N
        from m2f.fichas import extraer
        P = [N(tipo=t, texto=x, pag=1, lineas=[]) for t, x in ps]
        return [(d["nombre"], d["numero"], d["ca"], d["dg"], d["pg"]) for d, _ in extraer(P, lambda i: "Sección")]

    def test_formatos_de_ficha(self):
        t = "texto"; f = self.fichas
        self.assertEqual(f((t, "Esqueletos: 4"), (t, "Clase de Armadura: 7 PG: 5,4,7,4 (1DG) Movimiento: 6 metros Ataque: 1 Daño: 1d6 Salvación: G1 Moral: 12")), [("Esqueletos", "4", 7, 1, 5)])
        self.assertEqual(f(("titulo", "Oso cavernario"), (t, "DG 5; PV 50; CA 15; ATAQUES- 2 zarpazos (2d4); SALV- F. Moral 7")), [("Oso cavernario", "", 4, 5, 50)])
        self.assertEqual(f((t, "Trasgos (6)."), (t, "Clase de Armadura: 6"), (t, "Dados de Golpe: 1-1"), (t, "Puntos de Vida: 3 Movimiento: 9 metros. Ataque: 1 arma Daño: 1d6 Salvación: G1")), [("Trasgos", "6", 6, 1, 3)])
        self.assertEqual(f(("titulo", "Moul"), (t, "CA 7, armadura de cuero; DG 2 PG 9"), (t, "Rango de movimiento: 9 metros."), (t, "15"), (t, "Ataque: Ballesta, daño 1d6"), (t, "Moral: 7.")), [("Moul", "", 7, 2, 9)])
        self.assertEqual(f(("titulo", "Santal"), (t, "-CA: 1 -Dados de golpe: 6 -Movimiento: 9 metros -Ataque: Espada bastarda 1D10+4 -Moral: 10"))[0][:4], ("Santal", "", 1, 6))
        self.assertEqual(f((t, "46-50 Encuentro"), (t, "Nutria Gigante [CA 4 (16); PG 5d8; AT 1 Mordida; D 2d6; ML 9]"))[0][:4], ("Nutria Gigante", "", 4, 5))
        self.assertEqual(f(("titulo", "Bestiario"), (t, "AMMUT: criatura antigua, considerada sagrada por las gentes de Visirtán antes de aprender a mirar al cielo."), (t, "CA: 6 Dados de golpe: 6 Movimiento: 12 metros Ataques: 2 Daño: 1d6 Salvación: G3 Moral: 10"))[0][0], "Ammut")
        self.assertEqual(f(("titulo", "Basira"), (t, "Prestigio: 10"), (t, "Clase de armadura: 0 Dados de golpe: 16+3 Movimiento: 13 Ataque: 2 Daño: 1d10+4 Salvación: Cle16"))[0][0], "Basira")
        self.assertEqual(f(("lista", "- Maestro Bautista Núñez. Vive en 11, dirige la tienda."), (t, "Ladrón de nivel 3 neutral"), (t, "Fu 14, Des 16, Con 8, Int 10, Sab 13, Car 10 CA 6(14), Dg 3, pg 7, ataque 1x espada corta (1d6), BA+1"))[0][0], "Maestro Bautista Núñez")
        self.assertEqual(f((t, "Los tiburones (CA 4; PG 16) nadan cerca y no molestan a nadie.")), [])

    def test_tesoros_de_aficionados(self):
        from types import SimpleNamespace as N
        from m2f.enriquecer import tesoros
        v = lambda x: sum(t["valor_mo"] for t in tesoros([N(tipo="texto", texto=x, pag=1)], ["Cofre"], []))
        self.assertEqual(v("El cofre contiene 150 m.o. y 550 m.p."), 205)
        self.assertEqual(v("El cofre contiene 100 mo, una varita de levitación (50 cargas, valor 4500 mo) [valor total 4.600 mo]."), 4600)
        self.assertEqual(v("En el cofre hay gemas (5x10 mo, 6x25 mo)."), 200)
        self.assertEqual(v("Les ofrecerá un tesoro de 50.000 mo a cambio de un 40% de los beneficios."), 0)

    def test_hoja_de_texto_no_es_un_mapa(self):
        from PIL import Image
        from m2f.imagenes import _es_hoja_de_texto as h
        b, n = Image.new("RGB", (300, 400), "white"), Image.new("RGB", (300, 400), "black")
        self.assertEqual([h(b, 450, 1.0, False), h(b, 47, 0.12, False), h(b, 90, 1.0, True)], [True] * 3)      # hoja de personaje, miniatura de otra portada, contraportada
        self.assertEqual([h(b, 20, 1.0, False), h(n, 184, 1.0, False), h(b, 226, 0.83, False)], [False] * 3)      # planos, también con la leyenda escrita dentro

    def test_diario_sin_titulos(self):
        from m2f.extraer import _salas
        r = _salas([{"nombre": "Créditos y presentación", "pag": 1, "bloques": [{"t": "p", "html": "x", "pag": 1 + k // 10} for k in range(100)]}])
        self.assertEqual([p["nombre"] for p in r], ["Créditos y presentación", "Páginas 4 a 6", "Páginas 7 a 9", "Página 10"]); self.assertEqual(sum(len(p["bloques"]) for p in r), 100)


class Revision(unittest.TestCase):
    """Fallos encontrados en la revisión de la 2.15."""
    def test_cifras_en_letra_y_nombres_largos(self):
        from m2f.enriquecer import tesoro_de_frase as t
        cosas = lambda f: [(o["cantidad"], o["que"], o["valor"]) for o in t(f)[1]]
        self.assertEqual(t("El duque otorgará diez mil monedas de oro.")[0], {"oro": 10000})
        self.assertEqual(t("Hay dos mil quinientas monedas de plata y 30 mo.")[0], {"plata": 2500, "oro": 30})
        self.assertEqual(cosas("Nada de valor, si exceptuamos la máscara funeraria de oro, valorada en tres mil monedas de oro."), [(1, "máscara funeraria de oro", 3000)])
        self.assertEqual(cosas("Hay dos parejas de cálices de cuarzo pulido (75 mo cada uno)"), [(4, "cálices de cuarzo pulido", 300)])
        self.assertEqual(cosas("En la pared hay dos trompetas de plata sobre escarpias doradas ancladas a la pared (150 mo cada una)."), [(2, "trompetas de plata", 300)])
        self.assertEqual(cosas("ocho anillos de oro y plata (300 mo)"), [(8, "anillos de oro y plata", 300)])
        self.assertEqual(t("Hay 70 mp, y dos zafiros (3000 mo cada uno)")[0], {"plata": 70})

    def test_plano_isometrico(self):
        from PIL import Image, ImageDraw
        from m2f.imagenes import isometrico
        def dibujo(dx, dy):
            im = Image.new("RGB", (900, 900), "white"); d = ImageDraw.Draw(im)
            for k in range(100, 800, 60):
                d.line((k, 450, k + dx, 450 + dy), fill="black", width=3); d.line((k, 450, k + dx, 450 - dy), fill="black", width=3)
            return im
        self.assertTrue(isometrico(dibujo(173, 100)))        # muros a 30°
        self.assertFalse(isometrico(dibujo(200, 0)))
        self.assertFalse(isometrico(dibujo(100, 100)))

    def test_tinta_plana_no_sale_en_negativo(self):
        import pymupdf
        from m2f.imagenes import _pix_a_pil
        d = pymupdf.open(); d.new_page(); f, x = d.get_new_xref(), d.get_new_xref()
        d.update_object(f, "<< /FunctionType 2 /Domain [0 1] /C0 [0 0 0 0] /C1 [0 0 0 1] /N 1 >>")
        d.update_object(x, f"<< /Type /XObject /Subtype /Image /Width 8 /Height 8 /BitsPerComponent 8 /ColorSpace [/DeviceN [/Black] /DeviceCMYK {f} 0 R] >>")
        d.update_stream(x, bytes([0] * 32 + [255] * 32))
        im = _pix_a_pil(pymupdf.Pixmap(d, x)).convert("L")
        self.assertGreater(im.getpixel((0, 0)), 240)          # sin tinta: el papel
        self.assertLess(im.getpixel((0, 7)), 60)

    def test_retratos(self):
        from unittest import mock
        from m2f import enriquecer as e
        act = lambda n, p, c="Criaturas": {"carpeta": c, "datos": {"nombre": n, "pag": p}}
        im = lambda a, p, nombre="", cerca="", w=600, h=800: {"archivo": a, "pag": p, "nombre": nombre, "texto_cerca": cerca, "ancho": w, "alto": h, "tipo": "ilustracion", "cobertura": 0.3}
        A = [act("Rata gigante", 6), act("Jalea ocre", 6), act("Trol marino", 13), act("Trucha", 13), act("Elfos oscuros", 21), act("Orco", 21), act("Serpiente gigante", 44)]
        I = [im("carro", 7, "Cámara de la cuadriga", "esculpido cual si se tratase de una serpiente"), im("trol", 13, "Trol marino"), im("elfo", 20, "Túnel", "aquí esperan los elfos oscuros"), im("paisaje", 21, "", "un orco vigila", 1200, 600)]
        with mock.patch.object(e, "recortar_token", return_value="t"):
            e.retratos(A, I, "")
        self.assertEqual({a["datos"]["nombre"]: a["retrato"] for a in A if a.get("retrato")}, {"Trol marino": "trol", "Elfos oscuros": "elfo"})

        # con la red: un paisaje no vale aunque lo nombre el texto, y el nombre único gana a los «goblins» de varias salas
        A = [act("Orco", 21), act("Goblins", 12), act("Rata", 12), act("Goblins (pág. 14)", 14), act("Kjindar, kenku", 13)]
        I = [{**im("paisaje", 21, "", "un orco vigila"), "figura": -0.8}, {**im("kenku", 12, "", "Kjindar y los goblins"), "figura": 1.1}]
        with mock.patch.object(e, "recortar_token", return_value="t"):
            e.retratos(A, I, "")
        self.assertEqual({a["datos"]["nombre"]: a["retrato"] for a in A if a.get("retrato")}, {"Kjindar, kenku": "kenku"})

    def test_efectos_de_los_ataques(self):
        from m2f import efectos
        from m2f.estructura import Parrafo
        def f(*ts):
            ps = [Parrafo("titulo", "Bicho", [], 1)] + [Parrafo("texto", t, [], 1) for t in ts]
            return [(a[0], a[1], [(e["label"], e["damage"], e["save"]) for e in (a[3] if len(a) > 3 else [])]) for a in fichas.extraer(ps, lambda i: "S")[0][0]["ataques"]]
        # en la línea del ataque, con su salvación; el veneno paralizante es parálisis, como en el sistema
        self.assertEqual(f("CA: 6; DG: 2; PG: 9; Ataques: 2 garras (1d3/1d3), 1 mordisco (1d3 + parálisis); Salvación: G2; Moral: 9"), [("Garras 1", "1d3", []), ("Garras 2", "1d3", []), ("Mordisco", "1d3", [("Parálisis", "", "paralisis")])])
        self.assertEqual(f("CA 9 [10], DG 1, At 1 x mordisco (Veneno), BA +2, GAC0 19, MV 16m, S G1, M 7, AL Neutral, PX 6", "Mordedura agonizante: TS contra Venenos. El dolor dura 1d10 días."), [("Mordisco", "1d6", [("Veneno", "", "veneno")])])
        self.assertEqual(f("CA 5; DG 3; Ataques: 1 aguijón (1d4 + veneno paralizante); TS G3; ML 8")[0][2], [("Parálisis", "", "paralisis")])
        # daño añadido con su tipo; «1d8 + 1d6» ya no se lee como 1d8+1, y el aliento es otro ataque
        self.assertEqual(f("CA 3; DG 5; Ataques: 1 espada flamígera (1d8 + 1d6 fuego); TS G5; ML 9"), [("Espada flamígera", "1d8", [("Fuego", "1d6", "")])])
        self.assertEqual(f("CA 2; DG 8; Ataques: 1 mordisco (2d8) o aliento de fuego 8d6; TS G8; ML 10")[0][2], [])
        # solo lo cuenta el texto: vale si nombra el ataque; la inmunidad o una mención suelta no
        self.assertEqual(f("CA 5; DG 4; Ataques: 2 garras (1d4) y 1 mordisco (1d8); TS G4; ML 10. Su mordisco inocula un veneno letal: salvación contra veneno o muerte en 1d4 asaltos."),
                         [("Garras", "1d4", []), ("Mordisco", "1d8", [("Veneno", "", "veneno")])])
        self.assertEqual(f("CA 7; DG 3; Ataques: 1 garrote (1d6); TS G3; ML 8. Inmune al veneno. Odia el fuego y la parálisis de los necrófagos.")[0][2], [])
        e = fichas.extraer([Parrafo("titulo", "Bicho", [], 1), Parrafo("texto", "CA 6; DG 2; Ataques: 1 mordisco (1d3); TS G2; ML 9", [], 1), Parrafo("texto", "El mordisco paraliza 2d4 asaltos si se falla una salvación contra parálisis. Mitad de nada.", [], 1)], lambda i: "S")[0][0]["ataques"][0][3][0]
        self.assertEqual((e["save"], e["onSave"], e["effect"][:21]), ("paralisis", "negates", "El mordisco paraliza "))
        # al sistema: Aventuras salva por categoría y Crónicas con una característica; lo que no vale se limpia
        ef = [{"label": "Veneno", "damage": "1d6", "type": "Veneno", "save": "veneno", "onSave": "half", "effect": "x", "otro": 1}, {"label": "", "save": "magia"}, {"label": "Miedo", "save": "sab", "damage": "mucho"}, "roto"]
        self.assertEqual([(x["save"], x["onSave"], x["damage"]) for x in efectos.para_sistema(ef, "aventuras")], [("veneno", "half", "1d6"), ("", "", "")])
        self.assertEqual([(x["save"], x["onSave"]) for x in efectos.para_sistema(ef, "cronicas")], [("con", "half"), ("sab", "negates")]); self.assertEqual(set(efectos.limpios(ef)[0]), set(efectos.CAMPOS))
        # armas del tesoro: solo lo que dice su texto junto al nombre
        self.assertEqual([(x["label"], x["damage"]) for x in efectos.de_arma("Espada larga +1", "<p>Espada larga +1 flamígera: causa 1d6 adicional de daño por fuego.</p>")], [("Fuego", "1d6")])
        self.assertEqual(efectos.de_arma("Maza +2", "dos redomas con veneno mortal y una maza +2"), []); self.assertEqual(efectos.de_arma("Daga envenenada", "una daga envenenada")[0]["save"], "veneno")

    def test_registros_con_mayuscula(self):
        from m2f.extraer import mayuscula, registros_con_mayuscula
        for a, b in (("joya pectoral representando un águila", "Joya pectoral representando un águila"), ("«espada» de plata", "«Espada» de plata"), ("<em>ópalo</em> negro", "<em>Ópalo</em> negro"),
                     ("1d4 lobos", "1d4 lobos"), ("d6", "d6"), ("mo", "mo"), ("2 perlas", "2 perlas"), ("Anillo", "Anillo"), ("", ""), (None, None)):
            self.assertEqual(mayuscula(a), b)
        pr = registros_con_mayuscula({"tesoros": [{"seccion": "cripta", "objetos": [{"que": "anillo de oro"}], "notas": ["oculto tras el altar"], "magicos": ["daga +1"]}],
                                      "tablas": [{"nombre": "encuentros", "columna": "monstruo", "filas": [{"texto": "manada de lobos (1d6)"}, {"texto": "2d6 gnolls"}]}], "objetos": [{"doc": {"name": "poción de volar"}}]})
        self.assertEqual((pr["tesoros"][0]["objetos"][0]["que"], pr["tesoros"][0]["notas"], pr["tesoros"][0]["magicos"], [f["texto"] for f in pr["tablas"][0]["filas"]], pr["tablas"][0]["nombre"], pr["objetos"][0]["doc"]["name"]),
                         ("Anillo de oro", ["Oculto tras el altar"], ["daga +1"], ["Manada de lobos (1d6)", "2d6 gnolls"], "Encuentros", "Poción de volar"))      # «magicos» son claves: no se tocan

    def test_guion_de_la_aventura(self):
        import shutil, subprocess
        raiz = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        if not shutil.which("node"):
            self.skipTest("sin Node")
        r = subprocess.run(["node", os.path.join(raiz, "tests", "aventura.prueba.mjs"), os.path.join(raiz, "data", "aventura.mjs")], capture_output=True, text=True, timeout=60)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr); self.assertIn("bien", r.stdout)

    def test_borra_el_repositorio_de_solo_lectura(self):
        import stat, tempfile
        from m2f import sistema
        with tempfile.TemporaryDirectory() as t:
            d = os.path.join(t, "sistema", ".git", "objects", "pack"); os.makedirs(d); f = os.path.join(d, "pack-1.idx")
            open(f, "w").close(); os.chmod(f, stat.S_IREAD)      # como los deja git: en Windows no se podían borrar
            sistema._quitar(os.path.join(t, "sistema")); self.assertFalse(os.path.exists(os.path.join(t, "sistema")))

    def test_donde_esta_en_la_pagina(self):
        import hashlib, json, tempfile, pymupdf
        from m2f import laminas
        with tempfile.TemporaryDirectory() as t:
            pdf = os.path.join(t, "a.pdf"); d = pymupdf.open(); p = d.new_page(width=600, height=800)
            p.insert_textbox((40, 60, 280, 300), "La sala está vacía. Nada de interés por aquí, salvo polvo y telarañas viejas.", fontsize=11)
            p.insert_textbox((320, 400, 560, 520), "Orco jefe: CA 5, DG 3, PG 14, Ataques: 1 hacha de ba-\ntalla (1d8), Moral 9, PX 50", fontsize=11)
            d.new_page(width=600, height=800); d.save(pdf); d.close()
            r = laminas.donde(pdf, 1, "CA 5, DG 3, PG 14, Ataque: 1 hacha de batalla (1d8), ML 9, PX 50")      # ni el guion ni lo que la extracción normalizó lo despistan
            self.assertEqual((r["pag"], len(r["zonas"])), (1, 1)); x, y, an, al = r["zonas"][0]
            self.assertTrue(0.5 < x < 0.62 and 0.48 < y < 0.56 and an < 0.45 and al < 0.1, r)
            self.assertEqual(laminas.donde(pdf, 2, "Orco jefe: CA 5, DG 3, PG 14")["pag"], 1)      # la página apuntada era la de al lado
            self.assertEqual(laminas.donde(pdf, 1, "Un dragón rojo duerme sobre su tesoro"), {"pag": 1, "zonas": []}); self.assertEqual(laminas.donde(pdf, 99, "CA 5, DG 3")["zonas"], [])
            # página leída por OCR: sirven las líneas que guardó la extracción
            with open(pdf, "rb") as f:
                clave = hashlib.md5(f.read()).hexdigest()[:12]
            with open(os.path.join(t, f"{clave}-p2-2.json"), "w", encoding="utf-8") as f:
                json.dump([{"pag": 2, "x0": 50, "y0": 100 + 14 * i, "x1": 290, "y1": 112 + 14 * i, "texto": x, "tam": 10, "fuente": "OCR", "ocr": True, "col": 0} for i, x in enumerate(["Título de la sala", "Goblin: CA 6, DG 1, PG 4,", "Ataques: 1 lanza (1d6)"])], f)
            r = laminas.donde(pdf, 2, "Goblin: CA 6, DG 1, PG 4, Ataques: 1 lanza (1d6)", t)
            self.assertEqual((r["pag"], len(r["zonas"])), (2, 1)); self.assertTrue(0.13 < r["zonas"][0][1] < 0.15 and r["zonas"][0][3] < 0.04, r)

    def test_que_es_cada_imagen(self):
        from unittest import mock
        from PIL import Image, ImageDraw
        from m2f import imagenes, vision
        plano = Image.new("RGB", (900, 700), "white"); d = ImageDraw.Draw(plano)
        for x, y, a, b in ((60, 60, 300, 260), (380, 60, 840, 260), (60, 340, 400, 640), (500, 340, 840, 640)):
            d.rectangle((x, y, a, b), outline="black", width=10)
            for k in range(x, a, 40): d.line((k, y, k, b), fill="gray")
            for k in range(y, b, 40): d.line((x, k, a, k), fill="gray")
        d.rectangle((300, 140, 380, 180), outline="black", width=6); d.rectangle((400, 460, 500, 500), outline="black", width=6)
        self.assertEqual(vision.rasgos(plano).shape, (512,))
        self.assertTrue(imagenes._que_es(plano, 4, 0.5)[0]); self.assertFalse(imagenes._que_es(Image.new("RGB", (300, 400), "gray"), 0, 0.2)[0])
        with mock.patch.object(vision, "MODELO", "no_existe.npz"), mock.patch.object(vision, "_m", None):
            self.assertEqual(imagenes._que_es(plano, 3, 0.5), (True, True, None))      # sin el modelo, las reglas de siempre

    def test_fichas_en_abreviatura(self):
        from m2f.estructura import Parrafo
        ps = [Parrafo("titulo", "¡Un intruso!", [], 11), Parrafo("texto", "Zaroff Sangredogro (yelmo emplumado. Capa blanca). Porte gigantesco.", [], 11),
              Parrafo("texto", "CA 7 [12], DG 1+1, At 2 x garras (1d4) 1 x mordisco (1d6), BA +1, GAC0 18, MV 12m, S G2, M NA, AL Caótico, PX 21", [], 11),
              Parrafo("titulo", "Celda Este: Sacerdote de Taranis (enjuto y moribundo).", [], 12), Parrafo("texto", "CA 6; DG 1; ATAQUES- 1 espada corta (1d6); SALV- C1; Moral 7", [], 12)]
        a, b = (d for d, _ in fichas.extraer(ps, lambda i: "Sección"))
        self.assertEqual((a["nombre"], a["ts_nivel"], a["moral"], a["mov"], [x[:2] for x in a["ataques"]]), ("Zaroff Sangredogro", 2, 12, 12, [["Garras", "1d4"], ["Mordisco", "1d6"]]))
        self.assertEqual((b["nombre"], b["ts_clase"], [x[:2] for x in b["ataques"]]), ("Sacerdote de Taranis", "Clérigo", [["Espada corta", "1d6"]]))

    def test_creditos_leidos_por_ocr(self):
        from types import SimpleNamespace as N
        from m2f.extraer import _basura
        p = lambda t: N(texto=t, tipo="texto", lineas=[N(ocr=True)])
        self.assertFalse(_basura(p("Autor: Jorge Gonzalez Conde Maquetación: Anonimo Ilustración de portada: Bing IA"), {"autor"}))
        self.assertTrue(_basura(p("MARE 2 97 RA"), {"autor"}))

    def test_ordenes_externas(self):
        from unittest import mock
        from m2f import externos
        self.assertEqual(externos.ejecutar([sys.executable, "-c", "print('ñ')"], env={**os.environ, "PYTHONIOENCODING": "utf-8"}).stdout.strip(), "ñ")
        with mock.patch.object(externos.subprocess, "CREATE_NO_WINDOW", 0x08000000, create=True), mock.patch.object(externos.subprocess, "run") as r:
            externos.ejecutar(["node"], timeout=5)
        self.assertEqual((r.call_args.kwargs["creationflags"], r.call_args.kwargs["timeout"]), (0x08000000, 5))

    def test_no_toca_los_datos_del_usuario(self):
        from m2f import almacen, aprender, ia, sistema
        for r in (almacen.ERRORES, aprender.ARCHIVO, ia.ARCHIVO, sistema.USUARIO):
            self.assertTrue(r.startswith(CASA), r)


class Validacion(unittest.TestCase):
    def test_repara_valores(self):
        pr = {"titulo": "X", "id_modulo": "Marca X!", "diario": [], "actores": [{"datos": {"nombre": "A", "ca": "abc", "dg": 2, "pg": 0, "ataques": [["Mordisco", "1dX"]]}}],
              "tablas": [{"nombre": "T", "dado": "d6", "filas": [{"rango": [1, 2], "texto": "a"}]}], "imagenes": [], "objetos": []}
        with tempfile.TemporaryDirectory() as d:
            av = validar.validar(pr, d)
        self.assertEqual(pr["id_modulo"], "marca-x")
        self.assertEqual(pr["actores"][0]["datos"]["ca"], 9)
        self.assertEqual(pr["actores"][0]["datos"]["pg"], 1)
        self.assertEqual(pr["actores"][0]["datos"]["ataques"][0][1], "1d6")
        self.assertTrue(av)


class Competicion(unittest.TestCase):
    """Fichas de Liga: cuentas del reglamento, propuesta, comprobaciones, documentos y servidor."""
    @staticmethod
    def proyecto():
        def cr(nombre, dg, px, tesoro="", numero=None, pag=5, especial="", carpeta="Criaturas"):
            return {"incluir": True, "carpeta": carpeta, "datos": {"nombre": nombre, "numero": numero, "ca": 6, "ca_asc": 13, "dg": dg, "dg_bonus": 0, "caras": 8, "pg": dg * 4, "mov": 9, "ataques": [["Arma", "1d6"]], "ba": dg - 1,
                    "ts_clase": "G", "ts_nivel": dg, "moral": 8, "tesoro": tesoro, "px": px, "especial": especial, "pag": pag}}
        def sala(n, t, act=(), txt=""):
            return [{"t": "h", "texto": f"{n}. {t}", "nivel": 3, "pag": 4 + n}, {"t": "p", "html": txt or "Una sala vacía.", "pag": 4 + n}] + [{"t": "ficha", "texto": "x", "actor": a} for a in act]
        acts = [cr("Goblins", 1, 5, "10 mo", "6"), cr("Espectro", 6, 725, especial="Drena dos niveles por golpe"), cr("Ratas", 1, 5, numero="4"), cr("Morgana", 3, 65, "300 mo", carpeta="PNJ")]
        blo = [{"t": "p", "html": "Una aventura para personajes de nivel 1 a 3.", "pag": 2}] + sala(1, "Entrada", [0], "Hay cuatro goblins de guardia. El narrador puede añadir más si lo desea.") + sala(2, "Cripta", [1], "Hay un 25% de probabilidad de que duerma.") \
            + sala(3, "Despensa", [2]) + sala(4, "Trono", [3]) + sala(5, "Pozo", (), "Una trampa de dardos guarda el paso.") + sala(6, "Pasillo", (), "Una trampa de foso.")
        return {"titulo": "La prueba", "juego": "aventuras", "paginas_pdf": 12, "actores": acts, "objetos": [{"incluir": True, "pag": 7, "doc": {"name": "Espada +1", "system": {}}}],
                "diario": [{"nombre": "La torre", "pag": 2, "bloques": blo}],
                "tesoros": [{"seccion": "3. Despensa", "pag": 7, "frase": "Un cofre oculto con 500 dinares", "monedas": {"dinar": 500}, "objetos": [], "valor_mo": 0, "origen": "texto"},
                            {"seccion": "1. Entrada", "pag": 5, "frase": "El alcalde ofrece una recompensa de 900 mo", "monedas": {"oro": 900}, "objetos": [], "valor_mo": 900, "origen": "texto"}]}

    def test_lectura(self):
        """Títulos, usos de los apartados, dificultad y objetivos del texto (m2f/liga_lee.py)."""
        from m2f import liga_lee as ll
        for t, x in (("- Encuentro con el gremio", "Encuentro con el gremio"), ("e Jinetes de lobo (+1)", "Jinetes de lobo"), ("7.a Tambores de guerra (+1)", "Tambores de guerra"), ("2 Estancia de los elfos", "Estancia de los elfos"), ("Aventuras en Sharishi:", "Aventuras en Sharishi"), ("(6) Zombie", "Zombie"), ("Y al fin, la calma", "Y al fin, la calma")):
            self.assertEqual(ll.limpio(t), x)
        self.assertEqual([ll.clave(t) for t in ("5. La cocina", "7.a Tambores", "La cocina")], ["5", "7.a", None])
        for t, u in (("Introducción", "fondo"), ("Tabla de serpientes", "reglas"), ("4. ajs pregenerados", "pregen"), ("Otros aldeanos (ANJ)", "fichas"), ("La cocina", "juego"), ("Nota para el narrador", "fondo")):
            self.assertEqual(ll.uso(t, "La torre", 1, False), u, t)
        self.assertEqual([ll.fuerza(l, 2)["clave"] for l in ([(1, 1, False)], [(8, 1, False)], [(20, 1, False)], [(1, 10, False)])], ["facil", "normal", "dura", "desmedida"])
        self.assertEqual([ll.sujeto({"nombre": n, "pnj": p}, c)[0] for n, p, c in (("Ugruk Grat, caudillo orco", True, 1), ("Centauro guerrero", False, 1), ("Araña gigante", False, 3), ("Mercenarios", False, 1))], ["Ugruk Grat", "El centauro guerrero", "Las arañas gigantes", "Los mercenarios"])
        s = [{"titulo": "Gancho", "capitulo": "Gancho", "uso": "fondo", "apendice": False, "textos": [(3, "El alcalde ruega a los héroes que logren rescatar a la hija del molinero. También hay que recuperar el cáliz de plata que robaron los trasgos. Una trama busca destruir la aldea. No se puede encontrar una trampa.")]}]
        e = [m["enunciado"] for m in ll.metas(s)]
        self.assertIn("La hija del molinero está a salvo", e); self.assertIn("El grupo tiene el cáliz de plata en su poder", e); self.assertIn("La aldea sigue a salvo", e); self.assertFalse(any("trampa" in x for x in e))
        j = [{"id": str(k), "min": 20, "cap": k // 5} for k in range(20)]; c = ll.capitulos(j, 100); self.assertEqual([len(x) for x in c], [5, 5, 5, 5]); self.assertEqual([y for x in c for y in x], [x["id"] for x in j])

    def test_alcance_y_versiones(self):
        from m2f import liga, liga_web
        pr = self.proyecto(); f = liga.crear(pr); a = liga.alcance(f, pr); self.assertEqual([s["clave"] for s in a["secciones"] if s["clave"]], ["1", "2", "3", "4", "5", "6"]); self.assertTrue(all(s["min"] > 0 for s in a["secciones"]))
        dos = next(x for x in f["ambiguedades"]); dos.update(hecha=True, decision="Se hace así")
        f["alcance"] = {"fuera": [s["id"] for s in a["secciones"] if s["clave"] in ("3", "4")]}; f["criaturas"][0]["pg"] = 7
        g = liga.rehacer(f, pr, None, liga_web.REPARTE); self.assertEqual({c["nombre"] for c in g["criaturas"]}, {"Goblins", "Espectro"}); self.assertEqual(g["criaturas"][0]["pg"], 7)
        self.assertTrue(any(x.get("decision") == "Se hace así" and x["hecha"] for x in g["ambiguedades"])); self.assertNotIn("Morgana", json.dumps(g["hitos"] + g["encuentros"], ensure_ascii=False)); self.assertEqual(g["original"]["paginas"], "2, 5-6, 9-10")
        g["alcance"] = {"fuera": []}; g = liga.rehacer(g, pr, None, liga_web.REPARTE); self.assertEqual(len(g["criaturas"]), 4)
        with tempfile.TemporaryDirectory() as d:
            liga.guardar(d, g); liga_web.publicar(d, g, "1.0", "Primera"); g["lotes"][0]["mo"] += 10; g["hitos"][0]["enunciado"] = "Otro"
            self.assertEqual(len(liga_web.sin_publicar(d, g)), 2); self.assertRaises(ValueError, liga_web.publicar, d, g, "1.0", ""); self.assertRaises(ValueError, liga_web.publicar, d, g, "../x", "")
            g = liga_web.publicar(d, g, "1.1", ""); self.assertEqual((len(g["versiones"]), len(g["versiones"][1]["cambios"])), (2, 2)); self.assertNotEqual(liga_web.leer_version(d, "1.0")["hitos"][0]["enunciado"], "Otro"); self.assertIsNone(liga_web.leer_version(d, "../ficha"))
            from m2f import liga_doc
            self.assertIn("Historial de versiones", str(liga_doc.generar(g, "docx", "master", d)[2]) + str([b for b in liga_doc.guia(g, liga.calcular(g)) if b[0] == "h"]))

    def test_presupuesto(self):
        from m2f import liga
        for rama, rango, px, te in (("aventuras", 1, 3333, 2500), ("cronicas", 1, 3333, 2500), ("aventuras", 2, 27500, 20600), ("cronicas", 2, 28300, 21200), ("aventuras", 3, 200000, 150000), ("cronicas", 3, 226700, 170000), ("cronicas", 4, 416700, 312500)):
            p = liga.presupuesto(rama, rango); self.assertEqual((p["px"], p["tesoro"]), (px, te), (rama, rango))

    def test_reparto_y_lotes(self):
        from m2f import liga
        self.assertEqual(sum(liga.repartir([0, 5, 900, 3], 20, 2)), 20); self.assertGreaterEqual(min(liga.repartir([0, 5, 900, 3], 20, 2)), 2)
        self.assertEqual(liga.ajustar_lotes([100, 300], 400), [100, 300]); self.assertEqual(liga.ajustar_lotes([100, 300], 4000), [1000, 3000])

    def test_propuesta(self):
        from m2f import liga
        f = liga.crear(self.proyecto()); c = liga.calcular(f)
        self.assertEqual((f["rango"], f["niveles_original"], c["codigo"]), (1, [1, 3], "AME-R1-00"))
        self.assertEqual(sum(e["pg"] for e in f["encuentros"]), 20); self.assertTrue(4 <= len(f["encuentros"]) <= 8)
        self.assertNotIn("Espectro", " ".join(e["nombre"] for e in f["encuentros"])); self.assertIn("Espectro", f["opcionales"][0]["nombre"])
        self.assertEqual(len(f["lotes"]), 10); self.assertTrue(c["presupuesto"]["min"] <= c["tesoro"] <= c["presupuesto"]["max"])
        self.assertEqual(sum(t["mo"] for t in f["inventario"]), 60 + 300 + 500)            # dinares sí; la recompensa, no
        self.assertIn("Morgana", f["hitos"][0]["enunciado"])
        self.assertTrue({"azar", "narrador", "numero", "peligro", "poderoso", "moneda"} <= {a["tipo"] for a in f["ambiguedades"]})
        self.assertEqual([x["pg"] for x in f["pregenerados"]][0], 15)                       # 9 + 5 + 1: máximo, medio dado más 1 y CON por nivel… de un d8
        self.assertEqual({e["sec"] for e in c["errores"]}, {"hitos", "lotes"})              # falta escribir los hitos secundarios y colocar dos lotes inventados
        self.assertEqual(sum(x["ubicacion"] == "…" for x in f["lotes"]), 2)
        self.assertEqual(c["encuentros"]["E1"]["escalado"], {"debil": "5 × Goblins", "estandar": "6 × Goblins", "fuerte": "8 × Goblins", "muy_fuerte": "9 × Goblins"})
        self.assertAlmostEqual(c["px_total"], c["presupuesto"]["px"], delta=c["presupuesto"]["tesoro"] * .1)

    def test_comprobaciones(self):
        from m2f import liga
        f = liga.crear(self.proyecto()); f["hitos"][0]["enunciado"] = "Matar a Morgana"; f["encuentros"][0]["pg"] += 1; f["lotes"][0]["mo"] = 9000; f["criterios"] = f["criterios"][:3]
        f["encuentros"][0]["criaturas"] = [{"id": "c1", "n": 1}]; f["encuentros"][0]["obligatorio"] = True; f["encuentros"][0]["bloquea"] = True
        t = " ".join(e["t"] for e in liga.calcular(f)["errores"])
        for x in ("como un método", "suman 21 PG", "Los lotes suman", "al menos 10 criterios", "letalidad declarada", "No puede ser obligatorio", "al menos dos formas"):
            self.assertIn(x, t)

    def test_cronicas(self):
        from m2f import liga
        m = {"px": 5, "dg": 1, "pg": 5}
        self.assertEqual((liga.px_criatura(m, "cronicas"), liga.px_criatura(m, "aventuras")), (10, 5))
        self.assertEqual(liga._valor("3", "cronicas"), 800); self.assertEqual(liga._valor("3", "aventuras"), 3)
        f = liga.crear(self.proyecto(), rama="cronicas", rango=2)
        self.assertEqual(liga.calcular(f)["codigo"], "CRM-R2-00"); self.assertEqual(f["pregenerados"][4]["clase"], "Explorador"); self.assertEqual(f["pregenerados"][0]["nivel"], 5)

    def test_documentos(self):
        import io, zipfile, xml.dom.minidom, pymupdf
        from m2f import liga, liga_doc
        f = liga.crear(self.proyecto()); f["titulo"] = "La <torre> & «el pozo»"; f["ambiguedades"][0].update(hecha=True, decision="Vale 1 mo")
        pdf, _, nombre = liga_doc.generar(f, "pdf"); self.assertTrue(nombre.endswith(".pdf"))
        d = pymupdf.open("pdf", pdf); t = " ".join(re.sub(r"-\n", "", p.get_text()).replace("\n", " ") for p in d)
        for x in ("Borrador", "hitos", "Lotes de tesoro", "Morgana", "Criterios fijados", "Vale 1 mo", "Créditos", "Índice"):
            self.assertIn(x, t)
        self.assertNotIn("puede añadir más si lo desea", t)            # no se copia el texto de la aventura
        self.assertTrue(any(x[1] == "Hitos" for x in d.get_toc()))
        n = {w.field_name: w.field_type_string for p in d for w in p.widgets()}
        self.assertEqual((n["superado_E1"], n["lote_L1"], n["notas"]), ("CheckBox", "CheckBox", "Text"))
        z = zipfile.ZipFile(io.BytesIO(liga_doc.generar(f, "docx")[0]))
        for x in z.namelist():
            if x.endswith((".xml", ".rels")):
                xml.dom.minidom.parseString(z.read(x))
        self.assertIn("word/fonts/font5.odttf", z.namelist())
        j = json.loads(liga_doc.generar(f, "json")[0]); self.assertEqual((j["branch"], j["rank"], len(j["lotes"]), len(j["encuentros"])), ("aventuras", 1, 10, len(f["encuentros"])))
        self.assertEqual(len(zipfile.ZipFile(io.BytesIO(liga_doc.generar(f, "zip")[0])).namelist()), 6)
        f["encuentros"][0]["notas"] = "palabra " * 4000; f["criterios"][0]["respuesta"] = "x" * 9000; f["lotes"][0]["contenido"] = "oro " * 3000      # textos enormes: no se atasca
        self.assertGreater(len(pymupdf.open("pdf", liga_doc.generar(f, "pdf")[0])), 6)

    def test_hojas_rellenables(self):
        import pymupdf
        from m2f import liga, liga_doc
        f = liga.crear(self.proyecto())
        for para, campos in (("informe", ("pd", "tipo_1", "h_P1", "e_E1", "l_L10", "v_1_1", "r_8")), ("pregenerados", ("fue_1", "pg_5", "ca_1")), ("cronica", ("pg_R", "px_fin"))):
            d = pymupdf.open("pdf", liga_doc.generar(f, "pdf", para)[0]); w = {x.field_name: x.field_value for p in d for x in p.widgets()}
            for c in campos:
                self.assertIn(c, w, para)
            if para == "pregenerados":
                self.assertEqual((w["fue_1"], w["ca_1"]), ("16", "3")); self.assertNotIn("Morgana", " ".join(p.get_text() for p in d))     # sin secretos: es para los jugadores
        f["parametros"] = {"rellenable": False, "portada": False, "d_indice": False}
        for para in ("master", "informe", "pregenerados", "cronica"):
            d = pymupdf.open("pdf", liga_doc.generar(f, "pdf", para)[0]); self.assertEqual(sum(1 for p in d for _ in p.widgets()), 0)

    def test_puntuacion_del_informe(self):
        """El ejemplo resuelto del reglamento (7.5), con el mismo guion que lleva el PDF."""
        import shutil, subprocess
        from m2f import liga_hojas
        if not shutil.which("node"):
            self.skipTest("hace falta node")
        d = {"filas": 8, "L": 1, "pd": [12, 18, 22], "lote": 2, "rm": 3, "dep": 2, "he": 5, "pen": 10, "inc": 10, "f": 1, "hitos": [["P1", 20, 0, 1, 0], ["P2", 10, 1, 1, 0], ["P3", 10, 1, 1, 0], ["S1", 6, 0, 0, 0], ["S2", 4, 1, 0, 0]], "enc": [[f"E{i}", 4, 0] for i in range(1, 6)], "lotes": [[f"L{i}", 250] for i in range(1, 11)]}
        v = {"h_P1": "Logrado", "ho_P1": 1, "h_P2": "Logrado", "h_P3": "No logrado", "h_S1": "Logrado", "ho_S1": 3, "h_S2": "Parcial", "tipo_6": "Relevo", "desde_6": 7, "op_1": 3, "op_2": 5, "muertes_4": 1, "via_4": "B. Templo", "muertes_5": 1, "via_5": "F. Definitiva", "hasta_5": 5, "amon_2": "Yes"}
        v.update({f"e_E{i}": "Yes" for i in range(1, 5)}); v.update({"eo_E1": 2, "eo_E2": 4, "eo_E3": 5, "eo_E4": 6}); v.update({f"l_L{i}": "Yes" for i in range(1, 8)}); v.update({f"tipo_{i}": "Héroe" for i in range(1, 6)}); v.update({f"nivel_{i}": 2 for i in range(1, 6)})
        for q, l in {1: [3, 4, 2, 5], 4: [1, 3, 5, 2], 5: [1, 3, 4, 2], 2: [3, 1, 4, 5], 3: [1, 2, 4, 5]}.items():
            v.update({f"v_{q}_{k + 1}": x for k, x in enumerate(l)})
        js = liga_hojas.GUION % json.dumps(d) + f"\nvar V = {json.dumps(v)}; globalThis.getField = function (n) {{ return {{value: V[n] === undefined ? '' : V[n]}}; }}; console.log(JSON.stringify([mfDa('pd'), mfDa('escalon')].concat([1,2,3,4,5,6].map(function (i) {{ return mfDa('r_' + i); }}))));"
        r = subprocess.run(["node", "-e", f"(0, eval)({json.dumps(js)})"], capture_output=True, text=True)
        self.assertEqual(json.loads(r.stdout), [15, "Estándar", 76, 74, 73, 61, 28, 12], r.stderr)

    def test_parametros(self):
        from m2f import liga, liga_param as lp
        self.assertEqual(lp.solo_cambios({"heroes": 5, "lotes": "12", "color": "fucsia", "nada": 1, "clases_aventuras": ["Paladín", "Astronauta"], "x_debil": "0,5"}), {"lotes": 12, "clases_aventuras": ["Paladín"], "x_debil": .5})
        self.assertEqual(lp.fuera_de_norma(lp.completos({})), []); self.assertEqual(lp.problemas(lp.completos({})), []); self.assertTrue(lp.problemas(lp.completos({"lotes": 2})))
        f = liga.crear(self.proyecto(), parametros={"lotes": 6, "lotes_excepcionales": 1, "pg_encuentros": 30, "primarios_max": 2, "pg_primarios": 60, "x_fuerte": 2, "b_narrador": False, "duracion": 3.5, "monedas": ["dinar = 2"], "clases_aventuras": ["Paladín", "Druida"]})
        self.assertEqual((len(f["lotes"]), [x["tipo"] for x in f["lotes"]].count("excepcional"), sum(e["pg"] for e in f["encuentros"]), [h["pg"] for h in f["hitos"]], f["duracion"]), (6, 1, 30, [40, 20, 5, 5], 3.5))
        self.assertNotIn("narrador", {a["tipo"] for a in f["ambiguedades"]}); self.assertEqual([x["clase"] for x in f["pregenerados"]], ["Paladín", "Druida"]); self.assertEqual(max(t["mo"] for t in f["inventario"]), 1000); self.assertNotIn("duracion", f["parametros"])
        c = liga.calcular(f); self.assertEqual(c["encuentros"]["E1"]["escalado"]["fuerte"], "12 × Goblins"); self.assertFalse({"encuentros", "pregenerados", "parametros"} & {e["sec"] for e in c["errores"]}); self.assertTrue(any("aparta" in a["t"] for a in c["avisos"]))
        f["hitos"][0]["enunciado"] = "La torre está vacía"; f["criaturas"].append({**f["criaturas"][0], "id": "c99", "actor": None}); f["parametros"] = {}
        liga.rehacer(f, self.proyecto(), None, ["lotes", "encuentros"])
        self.assertEqual((len(f["lotes"]), sum(e["pg"] for e in f["encuentros"]), f["hitos"][0]["enunciado"], f["criaturas"][-1]["id"]), (10, 20, "La torre está vacía", "c99"))


class Deteccion(unittest.TestCase):
    """Quién y qué sale en la aventura: casos sacados de módulos reales."""
    def par(self, *ts):
        from types import SimpleNamespace as N
        return [N(tipo=k, texto=t, pag=1, spans=[], lineas=[]) for k, t in (x if isinstance(x, tuple) else ("texto", x) for x in ts)]

    def ref(self):
        npc = lambda n: {"juego": "aventuras", "uuid": f"u.{n}", "doc": {"name": n, "type": "npc", "system": {}, "items": []}}  # noqa: E731
        return {"actores": [npc(n) for n in ("Chuul", "Oso negro", "Oso pardo", "Tumulario", "Vrock", "Dragón blanco", "Comerciante", "Gólem de piedra")], "objetos": [], "indice": []}

    def test_criaturas_de_las_tablas_y_del_texto(self):
        from m2f.citados import criaturas
        ps = self.par("El vrock Grazumbro ataca a quien entra. Si el vrock Grazumbro sobrevive, acechará en el túnel. Hay un 30% de probabilidad de que el vrock esté aquí.", "Un tapiz con dragones blancos adorna la sala.",
                      "Los comerciantes del zoco no saben nada.", "Una estatua del gólem de piedra.", "La puerta (CA 6, PG 20) está cerrada.", "Un oso negro sale de la cueva.")
        x = {a["datos"]["nombre"]: a["datos"] for a in criaturas(ps, [], self.ref(), "aventuras", (), [("1d4 osos pardos", 7), ("1 Chuul (CA -2; PG 88; AT 2; D 3D6/3D6)", 7), ("5d10 pirañas", 7), ("2d10 osos gigantes, pardo", 7), ("1d6 turnos de espera", 7), ("De 2 a 4 hombres cangrejo (CA 2; PG 24; AT 2; D 2D6/2D6)", 7), ("La cripta está protegida por 1d10 esqueletos y un tumulario", 8)])}
        self.assertEqual(sorted(x), ["Chuul", "Grazumbro, vrock", "Hombre cangrejo", "Oso negro", "Oso pardo", "Piraña", "Tumulario"]); self.assertEqual((x["Oso pardo"]["numero"], x["Chuul"]["ca"], x["Chuul"]["pg"], x["Hombre cangrejo"]["numero"]), ("1d4", -2, 88, "2-4"))
        self.assertEqual([a[1] for a in x["Hombre cangrejo"]["ataques"]], ["2d6", "2d6"])

    def test_un_nombre_mas_completo_no_es_una_perdida(self):
        from m2f.reproceso import comparar
        pr = lambda n, **k: {"actores": [{"datos": {"nombre": n}, **k}]}  # noqa: E731
        self.assertEqual(comparar(pr("Rusticci", sin_ficha=True), pr("Delmar Rusticci", sin_ficha=True))[1], []); self.assertEqual(comparar(pr("Goblin"), pr("Goblin jefe"))[1], ["la ficha de Goblin"])

    def test_nombres_de_criatura(self):
        from m2f.fichas import _nombre_y_numero, es_pnj
        for a, b in (("Golem, piedra", ("Golem de piedra", "")), ("Felino, jaguar", ("Jaguar", "")), ("Piratas (6, más otros 3 que llegan después)", ("Piratas", "6")), ("Kath Ixambel, «Garra del Inframundo", ("Kath Ixambel, «Garra del Inframundo»", "")), ("Tosko Grat, orco caudillo", ("Tosko Grat, orco caudillo", ""))):
            self.assertEqual(_nombre_y_numero(a), b)
        d = {"caracteristicas": {}, "equipo": "", "numero": "", "ts_clase": "Guerrero", "conjuros": ""}
        self.assertEqual([es_pnj({**d, "nombre": n}) for n in ("Tiranosaurio Rex", "Serpiente de agua", "Tosko Grat")], [False, False, True])

    def test_personajes_con_nombre(self):
        from m2f.citados import personajes
        ps = self.par("Encontrarán a Mormi, uno de los chicos del gremio.", "Evella era la hija mayor.", "Localizarán a Ubayd con facilidad. Ubayd guardaba un saquito. Ubayd no sabía más.", "Antes de morir, Godrin arrojó el martillo.", "El centauro se presenta como Trueno Lejano y les ayuda.",
                      "Bardugrak (poblado) está al norte.", "―Tranquilos, hermanos en la fe.", "Un poblado de tramperos, conocido como Vozmediano.", "Cada dominio, conocido como Impulso Mental, hace daño.")
        self.assertEqual(sorted(a["datos"]["nombre"] for a in personajes(ps, [""] * len(ps), [])), ["Evella", "Mormi", "Trueno Lejano", "Ubayd"])

    def test_objetos(self):
        from m2f.objetos import Catalogo, detectar, equipo_pnj
        cat = Catalogo(self.ref(), "aventuras"); f = lambda *t: sorted(o["doc"]["name"] for o in detectar(self.par(*t), cat, "x"))  # noqa: E731
        self.assertEqual(f("Trampa: Ataque a distancia (tridentes +4, 1D8 de daño)."), [])
        self.assertEqual(f("PG 38 (7D8+7) Fort +8, Ref +7 Cuerpo a cuerpo: gran maza +8 (2D8+6), tridente +4 (1D8)"), [])      # tiradas de ataque del d20
        self.assertEqual(f("Lleva una poción mágica de volar, otra de ralentizar veneno y otra de fuerza."), ["Poción de fuerza", "Poción de ralentizar veneno"])
        self.assertEqual(f("Hay una daga que detecta los muertos vivientes."), ["Daga que detecta los muertos vivientes"])
        self.assertEqual(f("Tesoro: 2 gemas, la Espada de Khaboras y unas pociones de curación relativamente decentes."), ["Espada de Khaboras", "Poción de curación"])
        self.assertEqual([x[0]["name"] for x in equipo_pnj("3 Pergaminos (Dormir, Volar, Bola de Fuego)", cat, "x", 1)], ["Pergamino de Dormir", "Pergamino de Volar", "Pergamino de Bola de Fuego"])

    def test_tesoros_en_listas(self):
        from m2f.enriquecer import tesoros
        def t(*ps, sec=""):
            ps = self.par(*ps); return [(x["valor_mo"], [o["que"] for o in x["objetos"]]) for x in tesoros(ps, [sec] * len(ps), [])]
        self.assertEqual(t("Hay una enorme pila de tesoro que contiene lo siguiente:", ("lista", "• 14000 mc."), ("lista", "• 3000 mo."), ("lista", "• 1 zafiro (200 mo)."), ("lista", "• El martillo de Keroun, no mágico, pero de gran valor (1000 mo)."), "Una puerta da al salón."), [(4340, ["zafiro", "martillo de keroun"])])
        self.assertEqual(t("En la bolsa hay varias coronas de metales preciosos, por un valor de 9000 mo; monedas de todo tipo, por valor de 6500 mo; y gemas preciosas por valor de 3000 mo.")[0][0], 18500)
        self.assertEqual(t("Guarda 70 mp y dos zafiros sin tallar (con un valor de 3000 mo cada uno).")[0][0], 6007)
        self.assertEqual(t("En esta sala hay 18 gemas de un valor de 500 monedas de oro cada una (total 9.000 mo).")[0][0], 9000)
        self.assertEqual(t("La carta ofrece bebidas:", ("lista", "- Cerveza: 4 mp (jarra), 2 mo (barril)"), sec="Bebidas"), []); self.assertEqual(t("Venderá cualquier objeto de 75 mo o menos."), [])


class Aprender(unittest.TestCase):
    """Las correcciones de unas aventuras cambian la conversión de las siguientes."""
    def setUp(self):
        t = tempfile.TemporaryDirectory(); self.addCleanup(t.cleanup); self.addCleanup(setattr, aprender, "ARCHIVO", aprender.ARCHIVO); aprender.ARCHIVO = os.path.join(t.name, "aprendido.json")

    def per(self, n, f="Habla con los héroes.", **k):
        return {"incluir": True, "carpeta": "PNJ", "sin_ficha": True, "frase": f, "datos": {"nombre": n, "ficha": "", "pag": 1}, **k}

    def obj(self, n, f="", **k):
        return {"incluir": True, "clave": n.lower(), "doc": {"name": n, "type": "equipment"}, "frase": f, **k}

    def corrige(self, titulo, base, cambia):
        import copy
        from unittest import mock
        base = {"titulo": titulo, "actores": [], "objetos": [], "tablas": [], "tesoros": [], **base}; mio = copy.deepcopy(base); cambia(mio)
        with mock.patch("m2f.reproceso._base", return_value=base):
            aprender.apuntar("", mio)
        return mio

    def test_nombres(self):
        def cambia(p):
            p["actores"][0]["incluir"] = False; p["actores"][1]["datos"]["nombre"] = "Dinarius"; p["actores"].append(self.per("Sshud", datos={"nombre": "Sshud", "dg": 9, "ficha": ""}, retrato="x.webp")); p["objetos"][0]["doc"]["type"] = "weapon"; del p["objetos"][1]
        self.corrige("A", {"actores": [self.per("Rostros"), self.per("Dinarlus"), self.per("Mormi")], "objetos": [self.obj("Carcaj de Weit"), self.obj("Espada +1", uuid_ref="u")]}, cambia)
        sabe = aprender.Aprendido("B"); x = sabe.aplicar("actores", [self.per("Rostros"), self.per("Dinarlus"), self.per("Mormi")]); o = sabe.aplicar("objetos", [self.obj("Carcaj de Weit"), self.obj("Espada +1", uuid_ref="u")])
        self.assertEqual([(a["datos"]["nombre"], a["incluir"]) for a in x], [("Rostros", False), ("Dinarius", True), ("Mormi", True)]); self.assertIn("«A»", x[0]["aprendido"]["por"])
        self.assertEqual([(y["doc"]["type"], y["incluir"]) for y in o], [("weapon", True), ("equipment", True)])      # la espada +1 es del compendio: quitarla una vez no basta
        y = sabe.buscar("actores", [Parrafo("texto", "Vortrok invoca a Sshud. Luego huye.", [], 7)], x)[-1]; self.assertEqual((y["datos"]["dg"], y["datos"]["pag"], y["frase"]), (9, 7, "Vortrok invoca a Sshud.")); self.assertNotIn("retrato", y)
        self.corrige("C", {"objetos": [self.obj("Espada +1", uuid_ref="u")]}, lambda p: p["objetos"].clear())
        self.assertFalse(aprender.Aprendido("B").aplicar("objetos", [self.obj("Espada +1", uuid_ref="u")])[0]["incluir"])

    def test_se_desaprende_y_no_se_refuerza_sola(self):
        quita = lambda p: p["actores"][0].update(incluir=False)  # noqa: E731
        self.corrige("A", {"actores": [self.per("Rostros")]}, quita); base = {"actores": aprender.Aprendido("B").aplicar("actores", [self.per("Rostros")])}
        self.corrige("B", base, lambda p: None); self.assertEqual([r["de"] for r in aprender.reglas()], [["A"]])      # en B lo quitó la regla, no el usuario
        self.corrige("B", base, quita_no := (lambda p: p["actores"][0].update(incluir=True))); self.assertEqual(aprender.reglas(), [])      # en B se vuelve a incluir: ya no está claro
        self.corrige("B", {"actores": [self.per("Rostros")]}, lambda p: None); self.assertEqual(len(aprender.reglas()), 1)
        propia = aprender.Aprendido("A").aplicar("actores", [self.per("Rostros")]); self.assertFalse(propia[0]["incluir"])                  # al volver a extraer A se conserva…
        self.corrige("A", {"actores": propia}, lambda p: None); self.assertEqual(len(aprender.reglas()), 1); self.assertTrue(aprender.Aprendido("A", propio=False).aplicar("actores", [self.per("Rostros")])[0]["incluir"])
        i = aprender.estado()["reglas"][0]["id"]; aprender.usar(i, False); self.assertTrue(aprender.Aprendido("B").aplicar("actores", [self.per("Rostros")])[0]["incluir"])
        self.assertEqual(quita_no(base), None)

    def test_pistas(self):
        tes = lambda f: {"incluir": True, "seccion": "", "frase": f, "pag": 1}  # noqa: E731
        ts = [tes(f"Recompensa: {n}00 mo por {q}.") for n, q in enumerate(("volver", "avisar", "luchar", "cazar"), 1)] + [tes(f"Un cofre con {n} mo bajo el suelo.") for n in range(1, 31)]
        def cambia(p):
            for t in p["tesoros"][:4]:
                t["incluir"] = False
        self.corrige("A", {"tesoros": ts}, cambia); x = aprender.Aprendido("B").aplicar("tesoros", [tes("Recompensa: 50 mo y un caballo."), tes("Un arcón con 50 mo.")])
        self.assertEqual([t["incluir"] for t in x], [False, True]); self.assertIn("«recompensa»", x[0]["aprendido"]["por"])
        self.corrige("A", {"tesoros": ts}, lambda p: p["tesoros"][0].update(incluir=False)); self.assertEqual([r for r in aprender.reglas() if r["que"] == "pista"], [])      # una vez es casualidad


class Tokens(unittest.TestCase):
    def test_quitar_el_fondo(self):
        """Fondo blanco con un marco negro que tiene un hueco de 1 px: se quita lo de fuera, no lo blanco de dentro, y el borde suavizado queda a medias."""
        import shutil, subprocess
        from m2f import ed_tokens
        if not shutil.which("node"):
            self.skipTest("hace falta node")
        js = ed_tokens.JS; js = js[js.index("function colorFondo"):js.index("const alfaDe")] + """
          globalThis.ImageData = class { constructor(w, h) { this.data = new Uint8ClampedArray(w * h * 4); } }; const W = 40, H = 40, S = new Uint8ClampedArray(W * H * 4).fill(255), pon = (x, y, v) => S.fill(v, (y * W + x) * 4, (y * W + x) * 4 + 3);
          for (let i = 10; i < 30; i++) for (const k of [10, 11, 28, 29]) { pon(i, k, 0); pon(k, i, 0); } for (let i = 10; i < 30; i++) pon(9, i, 128); [9, 10, 11].forEach(x => pon(x, 20, 255));
          const saca = (cierra) => { const M = new Uint16Array(W * H).fill(255), f = colorFondo(S, M, W, H), n = quitaColor(S, M, W, H, f.col, 30, cierra), D = compon(S, M, W, H, f.col).data, p = (x, y) => [...D.slice((y * W + x) * 4, (y * W + x) * 4 + 4)]; return {parte: f.parte, fuera: p(0, 0)[3], dentro: p(20, 20)[3], linea: p(10, 15), borde: p(9, 15)}; };
          console.log(JSON.stringify([saca(2), saca(0)]));"""
        r = subprocess.run(["node", "-e", js], capture_output=True, text=True); self.assertEqual(r.stderr, ""); con, sin = json.loads(r.stdout)
        self.assertEqual((con["parte"], con["fuera"], con["dentro"], con["linea"]), (1, 0, 255, [0, 0, 0, 255])); self.assertEqual(sin["dentro"], 0)      # sin cerrar huecos se cuela
        self.assertEqual(con["borde"][:3], [0, 0, 0]); self.assertAlmostEqual(con["borde"][3], 127, delta=2)      # sin halo blanco

    def test_los_efectos_llegan_al_modulo(self):
        from m2f.foundry import Modulo
        d = {**fichas.analizar("CA: 6; DG: 2 (9 PG); Mov: 9 m; Ataques: 2 garras (1d3/1d3), 1 mordisco (1d3 + parálisis); Salvación: G2; Moral: 9; PX: 25", "Necrófago"), "pag": 1}
        for juego, salva in (("aventuras", "paralisis"), ("cronicas", "con")):
            M = Modulo({"titulo": "Prueba", "id_modulo": "marca-prueba", "juego": juego}, REF); doc = M.actor({"datos": copy.deepcopy(d), "carpeta": "Criaturas"}, REF.get("clases", {}))
            armas = [i for i in doc["items"] if i["type"] == "weapon"]
            self.assertEqual([[(x["label"], x["save"], x["onSave"]) for x in i["system"].get("extras") or []] for i in armas], [[], [], [("Parálisis", salva, "negates")]])
            self.assertIn("magic", armas[0]["system"]); self.assertEqual(M.avisos_formato, set())      # ni se pierden ni se avisa de campos que el sistema sí tiene
        M = Modulo({"titulo": "Prueba", "id_modulo": "marca-prueba", "juego": "aventuras"}, {**REF, "sistema": {**REF["sistema"], "version": "0.15.100"}})
        M.actor({"datos": copy.deepcopy(d), "carpeta": "Criaturas"}, REF.get("clases", {})); self.assertIn("0.15.175", "".join(M.avisos_formato))

    def test_el_token_hecho_llega_al_modulo(self):
        from m2f.foundry import Modulo
        e = next(x for x in REF["actores"] if x["doc"]["name"] == "Troll" and x["juego"] == "aventuras")
        d = {**fichas.analizar("CA: 4 [15]; DG: 6 (30 PG); Mov: 36 m; Ataque: 1 garra; Daño: 1d6; Salvación: G6; Moral: 10; Al: Caótico; PX: 650", "Troll"), "pag": 1, "numero": "2"}
        M = Modulo({"titulo": "Prueba", "id_modulo": "marca-prueba", "juego": "aventuras"}, REF)
        a = {"datos": d, "carpeta": "Criaturas", "token": "propias/token-troll.webp", "token_hecho": {"marco": "liso"}}; doc = M.actor(a, REF.get("clases", {}), "modules/x/assets"); M.como_en_sistema(doc, e["uuid"])
        t = doc["prototypeToken"]; self.assertEqual((t["texture"]["src"], t["ring"]["enabled"]), ("modules/x/assets/propias/token-troll.webp", False))      # el aro de Foundry taparía el marco
        self.assertEqual((doc["system"]["special"], doc["system"]["count"], len(doc["items"])), (e["doc"]["system"]["special"], "2", len(e["doc"]["items"])))
        self.assertTrue(all(i["_key"] == f"!actors.items!{doc['_id']}.{i['_id']}" for i in doc["items"])); self.assertNotEqual(doc["_id"], e["doc"]["_id"])


class RepasoIA(unittest.TestCase):
    """Con un servicio de mentira que contesta lo que se le dice: [(código, respuesta)]."""
    def setUp(self):
        import http.server, threading
        t = tempfile.TemporaryDirectory(); self.addCleanup(t.cleanup); self.addCleanup(setattr, ia, "ARCHIVO", ia.ARCHIVO); ia.ARCHIVO = os.path.join(t.name, "ia.json"); self.vistas, self.guion = [], []
        class M(http.server.BaseHTTPRequestHandler):
            def do_POST(m):
                d = json.loads(m.rfile.read(int(m.headers["Content-Length"]))); self.vistas.append((m.path, dict(m.headers), d)); cod, r = self.guion.pop(0) if len(self.guion) > 1 else self.guion[0]; b = json.dumps(r).encode()
                m.send_response(cod); m.send_header("Content-Length", str(len(b))); m.send_header("Retry-After", "0")
                if cod == 302:
                    m.send_header("Location", "/v1/otro")
                m.end_headers(); m.wfile.write(b)
            def log_message(m, *a):
                pass
        s = http.server.ThreadingHTTPServer(("127.0.0.1", 0), M); threading.Thread(target=s.serve_forever, daemon=True).start(); self.addCleanup(s.server_close); self.addCleanup(s.shutdown); self.url = f"http://127.0.0.1:{s.server_address[1]}/v1"

    def pr(self):
        a = lambda n, **k: {"incluir": True, "carpeta": "PNJ", "datos": {"nombre": n, "ficha": "", "pag": 1}, "sin_ficha": True, **k}  # noqa: E731
        return {"titulo": "Prueba", "juego": "aventuras", "actores": [a("Rostros"), a("Mormi"), a("Zegarog", sin_ficha=False)], "objetos": [], "tablas": [], "tesoros": [], "diario": [{"nombre": "La cripta", "pag": 3, "bloques": [
            {"t": "p", "html": "Rostros de piedra miran a Mormi y a Zegarog. La cazadora <b>Simara Riotruto</b> vigila la puerta.", "pag": 3}, {"t": "p", "html": "Dos trolls duermen sobre 300 mo. En un nicho está el Ojo de Sanna.", "pag": 4}]}]}

    BIEN = {"faltan": [{"tipo": "personaje", "nombre": "Simara Riotruto", "parrafo": 2, "cita": "la cazadora Simara Riotruto", "detalle": "cazadora"}, {"tipo": "criatura", "nombre": "Troll", "parrafo": 3, "cita": "Dos trolls duermen", "detalle": "2"},
                       {"tipo": "objeto", "nombre": "Ojo de Sanna", "parrafo": 1, "cita": "el Ojo de Sanna", "detalle": ""}, {"tipo": "tesoro", "nombre": "tesoro", "parrafo": 3, "cita": "sobre 300 mo", "detalle": ""},
                       {"tipo": "personaje", "nombre": "Gandalf", "parrafo": 2, "cita": "Gandalf el gris", "detalle": "mago"}, {"tipo": "personaje", "nombre": "Mormi", "parrafo": 2, "cita": "miran a Mormi", "detalle": ""}, "ruido"],
            "sobran": [{"tipo": "personaje", "nombre": "Rostros", "motivo": "son <caras> talladas"}, {"tipo": "personaje", "nombre": "Zegarog", "motivo": "no"}]}

    def test_anade_lo_citado_y_nada_mas(self):
        ia.guardar({"servicio": "claude", "clave": "sk-1"}); c = {**ia.config(), "url": self.url}
        self.guion = [(529, {}), (200, {"stop_reason": "end_turn", "content": [{"type": "thinking", "thinking": "…"}, {"type": "text", "text": json.dumps(self.BIEN)}], "usage": {"input_tokens": 900, "output_tokens": 100}})]
        p = self.pr(); r = ia.preguntar(c, p, lambda *a: None); ruta, cab, d = self.vistas[-1]; self.assertEqual((ruta, cab["Authorization"], d["output_config"]["format"]["type"], r["tokens"], len(self.vistas)), ("/v1/messages", "Bearer sk-1", "json_schema", 1000, 2))
        self.assertIn("- personaje: Rostros", d["messages"][0]["content"]); h = ia.aplicar(p, r, REF, "m")
        self.assertEqual((h["mas"], h["menos"]), (["Simara Riotruto", "Troll", "Ojo de Sanna", "tesoro"], ["Rostros"]))      # Gandalf no está en el texto, Mormi ya estaba y Zegarog tiene ficha
        x = {a["datos"]["nombre"]: a for a in p["actores"]}; self.assertEqual((x["Troll"]["datos"]["numero"], x["Troll"]["datos"]["pag"], bool(x["Troll"]["en_sistema"]), x["Simara Riotruto"]["oficio"]), ("2", 4, True, "cazadora"))
        self.assertEqual((x["Rostros"]["incluir"], p["tesoros"][0]["valor_mo"], p["objetos"][0]["pag"]), (False, 300, 4)); self.assertEqual(ia.aplicar(p, r, REF, "m"), {"mas": [], "menos": []})      # otra vez no repite nada
        self.assertEqual(aprender.apuntes(self.pr(), p), [])                                      # lo que hace el modelo no es una corrección del usuario

    def test_los_compatibles_con_openai(self):
        ia.guardar({"servicio": "nvidia", "clave": "nv-1"}); c = {**ia.config(), "url": self.url}; bien = {"choices": [{"finish_reason": "stop", "message": {"content": "<think>{no}</think>```json\n" + json.dumps(self.BIEN) + "\n```"}}], "usage": {"total_tokens": 7}}
        self.guion = [(400, {"error": {"message": "response_format"}}), (200, bien)]; r = ia.preguntar(c, self.pr(), lambda *a: None); self.assertEqual((len(r["faltan"]), "response_format" in self.vistas[0][2], "response_format" in self.vistas[1][2], self.vistas[1][0]), (5, True, False, "/v1/chat/completions"))
        self.guion = [(200, {"choices": [{"finish_reason": "length", "message": {"content": "{"}}]}), (200, bien)]; self.vistas.clear(); r = ia.preguntar(c, self.pr(), lambda *a: None); self.assertEqual((len(self.vistas), r["fallos"]), (3, []))      # no cabe: en dos mitades
        self.guion = [(401, {"detail": "bad key nv-1"})]; r = ia.preguntar(c, self.pr(), lambda *a: None); self.assertIn("no acepta la clave", r["fallos"][0]); self.assertNotIn("nv-1", r["fallos"][0])
        self.guion = [(302, {})]; self.vistas.clear(); r = ia.preguntar(c, self.pr(), lambda *a: None); self.assertEqual({v[0] for v in self.vistas}, {"/v1/chat/completions"})      # la clave no sigue los desvíos

    def test_la_clave_no_sale(self):
        e = ia.guardar({"servicio": "qwen", "clave": " sk-secreta\n"}); self.assertNotIn("secreta", json.dumps(e)); self.assertTrue(e["servicios"]["qwen"]["clave"]); self.assertEqual(ia.config()["clave"], "sk-secreta")
        if os.name == "posix":
            self.assertEqual(os.stat(ia.ARCHIVO).st_mode & 0o777, 0o600)
        ia.guardar({"modelo": "qwen-max"}); self.assertEqual(ia.config()["clave"], "sk-secreta"); self.assertFalse(ia.lista(ia.config("claude"))); self.assertRaises(ia.ErrorIA, ia.guardar, {"url": "http://ejemplo.com/v1"})
        ia.guardar({"url": "https://ejemplo.com/v1"}); self.assertEqual(ia.config()["clave"], "")      # otra dirección: la clave no se manda allí


class Reprocesar(unittest.TestCase):
    """Volver a extraer con una versión mejor sin perder lo que se cambió en el editor."""
    def pr(self, fichas=("Orco", "Trol"), **mas):
        act = [{"incluir": True, "datos": {"nombre": n, "pag": 1, "pg": 5, "ficha": f"CA 5 {n}", "conjuros": ""}, "conjuros": [], "retrato": None} for n in fichas]
        t = {"incluir": True, "nombre": "Rumores", "dado": "1d4", "pag": 2, "grupo": 0, "columna": "Rumor", "filas": [{"rango": [1, 4], "texto": "Hay un trol"}]}
        dia = [{"nombre": "Uno", "pag": 1, "bloques": [{"t": "p", "html": "Un texto bastante largo de la primera página"}, {"t": "ficha", "actor": 1, "texto": "CA 5 Trol"}]},
               {"nombre": "Dos", "pag": 2, "bloques": [{"t": "tabla", "grupo": 0}, {"t": "p", "html": "Otro texto bastante largo, el de la segunda página"}]}]
        return {"titulo": "La cripta", "id_modulo": "marca-la-cripta", "version": "1.0.0", "actores": act, "objetos": [{"clave": "daga", "doc": {"name": "Daga"}}, {"clave": "maza", "doc": {"name": "Maza"}}], "tablas": [t],
                "tablas_html": {"0": {"dado": "1d4", "columnas": ["Rumor"], "filas": []}}, "tesoros": [], "imagenes": [{"archivo": "a.webp", "pag": 1, "tipo": "mapa", "zonas": []}], "galeria": [], "diario": dia, "avisos": [], **mas}

    def nuevo(self):
        n = self.pr(("Goblin", "Orco", "Trol")); n["actores"][1]["datos"]["conjuros"] = "Dormir"; n["diario"][0]["bloques"][1]["actor"] = 2      # sale una criatura más y se corren los números
        n["tablas"][0]["grupo"] = 3; n["tablas_html"] = {"3": n["tablas_html"]["0"]}; n["diario"][1]["bloques"][0]["grupo"] = 3; return n

    def test_conserva_los_cambios(self):
        from m2f.reproceso import fundir, comparar, _lim
        b, m, n = self.pr(), self.pr(), self.nuevo(); self.assertEqual(_lim(fundir(b, b, n)), _lim(n))      # sin cambios del usuario, sale lo nuevo
        m["titulo"] = "Mi cripta"; m["actores"][0]["datos"]["pg"] = 9; del m["objetos"][0]; m["tablas"].insert(0, {"nombre": "Mía", "dado": "1d4", "filas": [], "grupo": None}); m["_guardado"] = 1
        for k, p in enumerate(m["diario"]):
            p["uid"] = f"u{k}"
        m["imagenes"][0].update(zonas=[{"clave": "1", "pagina": "u1"}], fichas=[{"actor": 1, "x": 0, "y": 0}])
        m["diario"][1]["bloques"].append({"t": "p", "html": 'Ver <a data-ref="a:1">el trol</a> y <a data-ref="t:1">rumores</a>'}); m["diario"].insert(1, {"nombre": "Nueva", "uid": "z", "bloques": [{"t": "ficha", "actor": 0, "texto": ""}]})
        x = fundir(b, m, n)
        self.assertEqual((x["titulo"], x["id_modulo"]), ("Mi cripta", "marca-la-cripta")); self.assertEqual([(a["datos"]["nombre"], a["datos"]["pg"], a["datos"]["conjuros"]) for a in x["actores"]], [("Goblin", 5, ""), ("Orco", 9, "Dormir"), ("Trol", 5, "")])
        self.assertEqual([p["nombre"] for p in x["diario"]], ["Uno", "Nueva", "Dos"]); self.assertEqual((x["diario"][1]["bloques"][0]["actor"], x["diario"][2]["bloques"][0]["grupo"]), (1, 3)); self.assertEqual(x["diario"][0]["bloques"][1]["actor"], 2)
        t = next(k for k, q in enumerate(x["tablas"]) if q["nombre"] == "Rumores"); self.assertIn(f'"a:2">el trol</a> y <a data-ref="t:{t}"', x["diario"][2]["bloques"][-1]["html"]); self.assertIn("Mía", [q["nombre"] for q in x["tablas"]])
        self.assertEqual((x["imagenes"][0]["zonas"][0]["pagina"], x["imagenes"][0]["fichas"][0]["actor"]), ("u1", 2)); self.assertEqual([o.get("incluir", True) for o in x["objetos"]], [False, True])      # lo borrado vuelve excluido
        self.assertEqual(_lim(fundir(n, x, n)), _lim(x)); self.assertEqual(comparar(b, n)[0], ["1 ficha"]); self.assertEqual(comparar(n, b)[1], ["la ficha de Goblin"])
        x = self.pr(); x["diario"][1]["bloques"].pop(); self.assertEqual(comparar(b, x)[1], ["1 párrafo del texto"])
        # una imagen que antes pasaba por mapa y la red ve claro que no lo es: no es una pérdida, salvo que el usuario haya trabajado en ella
        im = lambda t, **k: {**self.pr(), "imagenes": [{"archivo": "campana.webp", "pag": 16, "nombre": "Mapa (pág. 16)", "tipo": t, **k}]}
        viejo, nuevo = im("mapa", zonas=[{"clave": "1"}]), im("ilustracion", dudosa=False, zonas=[{"clave": "1"}])
        self.assertEqual(comparar(viejo, fundir(viejo, viejo, nuevo)), (["1 mapa falso menos"], [])); self.assertEqual(comparar(viejo, im("ilustracion", dudosa=True))[1], ["1 mapa", "1 pin"])
        self.assertEqual(fundir(viejo, im("mapa", zonas=[{"clave": "1", "x": 5}]), nuevo)["imagenes"][0]["tipo"], "mapa")

    def test_sin_la_extraccion_anterior_no_se_toca_nada_escrito(self):
        from m2f.reproceso import fundir
        m = self.pr(); m["actores"][0]["datos"]["pg"] = 9; m["diario"][0]["bloques"][0]["html"] = "Lo mío"; x = fundir(None, m, self.nuevo())
        self.assertEqual([(a["datos"]["nombre"], a["datos"]["pg"], a["datos"]["conjuros"]) for a in x["actores"]], [("Goblin", 5, ""), ("Orco", 9, "Dormir"), ("Trol", 5, "")])
        self.assertEqual((x["diario"][0]["bloques"][0]["html"], x["diario"][0]["bloques"][1]["actor"], x["diario"][1]["bloques"][0]["grupo"], len(x["diario"])), ("Lo mío", 2, 3, 2))

    def test_si_pierde_algo_no_se_aplica_solo(self):
        from unittest import mock
        from m2f import almacen, reproceso as r
        with tempfile.TemporaryDirectory() as t:
            pj = os.path.join(t, "proyecto.json"); almacen.escribir(os.path.join(t, "a.pdf"), b"x"); almacen.escribir(pj, self.pr(fuente="a.pdf"))
            def falso(pdf, salida, **k):
                os.makedirs(salida); almacen.escribir(os.path.join(salida, "proyecto.json"), self.pr(("Orco",)))
            f = {"app": "9", "sistema": "s"}
            with mock.patch.object(r.ex, "extraer", falso), mock.patch.object(r.informe, "generar"), mock.patch.object(r, "firma", lambda ref=None: f), mock.patch.object(r.sistema, "cargar_referencia", lambda: {}):
                self.assertTrue(r.atrasado(t, f)); antes = open(pj, "rb").read(); x = r.reprocesar(t); self.assertEqual((x["pierde"], x["aplicado"]), (["la ficha de Trol"], False))
                self.assertEqual(open(pj, "rb").read(), antes); self.assertFalse(r.atrasado(t, f)); self.assertFalse(os.path.exists(os.path.join(t, ".reproceso")))
                self.assertTrue(r.reprocesar(t, forzar=True)["aplicado"]); self.assertEqual(len(almacen.leer(pj)["actores"]), 1); self.assertEqual(almacen.historial(t)[0]["fichas"], 2)


if __name__ == "__main__":
    unittest.main()


class Nuevos(unittest.TestCase):
    def test_conjuros(self):
        from m2f import enriquecer
        cat = objetos.Catalogo(REF, "aventuras")
        cs = enriquecer.conjuros_de("nivel 1: dormir, proyectil mágico (x2); nivel 2: invisibilidad, conjuro inventado", cat)
        nombres = [c["nombre"].lower() for c in cs]
        self.assertIn("dormir", nombres)
        self.assertTrue(all(c["uuid_ref"] for c in cs if c["nombre"].lower() in ("dormir", "invisibilidad")))
        self.assertIsNone(next(c for c in cs if "inventado" in c["nombre"].lower())["uuid_ref"])

    def test_tesoros(self):
        from m2f import enriquecer
        P = lambda t: Parrafo("texto", t, [(t, False, False)], 4)
        ts = enriquecer.tesoros([P("En el arcón hay 200 mo, 30 mp y tres gemas de 50 mo cada una."), P("La habitación cuesta 2 mo por noche.")], ["Sala", "Posada"], [])
        self.assertEqual(len(ts), 1)
        self.assertEqual(ts[0]["monedas"], {"oro": 200, "plata": 30})
        self.assertEqual(ts[0]["valor_mo"], 200 + 3 + 150)

    def test_numero_de_tokens(self):
        from m2f.construir import _num_criaturas
        self.assertEqual([_num_criaturas(x) for x in ("3", "1d6", "2d4", "", "3-5", "30")], [3, 4, 5, 1, 4, 8])

    def test_zonas(self):
        from m2f.imagenes import zonas_de
        z = zonas_de([("3", 90, 0.1, 0.2), ("3", 50, 0.5, 0.5), ("99", 95, 0.3, 0.3), ("4", 20, 0.4, 0.4)], {"3", "4"})
        self.assertEqual([(x["clave"], x["x"]) for x in z], [("3", 0.1)])

    def test_plantilla_sistema(self):
        from m2f.sistema import con_plantilla
        out, desc = con_plantilla(REF, "Actor.npc", {"hp": {"value": 5, "max": 5}, "campo_inexistente": 1})
        self.assertEqual(out["hp"]["value"], 5)
        self.assertIn("campo_inexistente", desc)


class FormatosNuevos(unittest.TestCase):
    def test_etiquetas_largas_y_px(self):
        d = fichas.analizar("Clase de armadura: 0 [19] Dados de Golpe: 12d8+2 (82pg) Ataque: mordisco + pisotón Daño: 1d10+4 mordisco, 2d6+4 pisotón "
                            "Salvación: G12 Moral: 10 Alineamiento: Neutral Px: 1.500", "Elasmoterio")
        self.assertEqual((d["dg"], d["pg"], d["px"]), (12, 82, 1500))

    def test_dg_repetido_y_minimo(self):
        d = fichas.analizar("Clase de armadura: 3 [16] Dados de golpe: 5 DG (35 PG) Movimiento: 10 metros Ataque: 1 ataque con hacha Daño: 1d8 Salvación: G5", "Ganor")
        self.assertEqual((d["dg"], d["pg"]), (5, 35))
        d = fichas.analizar("CA: -1 DG: 50 (mínimo 400 puntos de golpe) Ataque: 2 garras Daño: Garra 2d10+15 TS: Como un guerrero de nivel 20º Px: 40.000", "Avatar")
        self.assertEqual((d["pg"], d["px"], d["ts_nivel"]), (400, 40000, 20))

    def test_ts_con_nivel(self):
        d = fichas.analizar("Clase de armadura: -2 Dados de golpe: 20 (190 pg) Ataque: 2 golpetazos Daño: Golpetazo 1d6+3 Salvación: Elfo nivel 13 Moral: -", "Zhora Ada")
        self.assertEqual((d["ts_clase"], d["ts_nivel"]), ("Elfo", 13))

    def test_pg_sin_dos_puntos_no_es_pg(self):
        d = fichas.analizar("CA: 3 DG: 7 (38 PG) Ataque: 1 mordedura / veneno Daño: 2D6+4 / pérdida automática de 1 PG durante 1D8 turnos Salvación: G7", "Naga")
        self.assertEqual(d["pg"], 38)

    def test_lista_de_danos(self):
        d = fichas.analizar("CA: 5 DG: 3 (16 PG) Ataque: 1 Daño: Mordisco 1D6, Tridente 1D8, Cola 1D8 + veneno (salvación contra venenos o muere en 1D4 asaltos) Salvación: G3", "Profundos")
        self.assertEqual([a[0] for a in d["ataques"]], ["Mordisco", "Tridente", "Cola"])

    def test_otra_edicion(self):
        self.assertTrue(fichas.OTRA_EDICION.search("Clase de armadura: 12 (armadura natural) Puntos de golpe: 45 (6D10+12) Velocidad: 0 pies, nadar 40 pies"))
        self.assertTrue(fichas.OTRA_EDICION.search("CA 15 (-1 tamaño, +2 Des, +4 natural), toque 11, desprevenido 13 PG 38 (7D8+7) Fort +8, Ref +7"))
        self.assertFalse(fichas.OTRA_EDICION.search("CA: 4 DG: 8 (42 PG) Movimiento: 60 metros Ataque: 1 mordisco"))

    def test_salvaciones_pj(self):
        sv = fichas.salvaciones_pj("Salvación: Arma de aliento 13; Veneno o muerte 13; Petrificación o parálisis 14; Varita 15; Conjuro, bastón o cetro 16")
        self.assertEqual(sv, {"veneno": 13, "varitas": 15, "paralisis": 14, "aliento": 13, "conjuros": 16})

    def test_no_es_nombre(self):
        for t in ("Iniciativa +2;", "Explorador nivel 4", "Paladín de Valion, nivel 20", "Fuerza 16 +2", "Nota para el narrador", "(con forma de fragmento)"):
            self.assertTrue(fichas.NO_NOMBRE.match(t), t)
        for t in ("Centauro guerrero nivel 2", "Machete Connor", "Gran tiburón blanco"):
            self.assertFalse(fichas.NO_NOMBRE.match(t), t)

    def test_zonas_texto(self):
        import pymupdf
        from m2f.imagenes import zonas_texto
        lineas = [("1", pymupdf.Rect(90, 90, 110, 110), 30), ("2", pymupdf.Rect(190, 290, 210, 310), 30), ("Sala", pymupdf.Rect(0, 0, 50, 10), 30)]
        z = zonas_texto(lineas, pymupdf.Rect(0, 0, 400, 400), {"1", "2"})
        self.assertEqual([(x["clave"], x["x"], x["y"]) for x in z], [("1", 0.25, 0.25), ("2", 0.5, 0.75)])


class Cronicas(unittest.TestCase):
    """Apéndice «Conversión de Aventuras en la Marca a Crónicas de la Marca»."""
    def test_ca_y_salvacion(self):
        from m2f import cronicas
        self.assertEqual((cronicas.ca_cronicas(5), cronicas.ca_cronicas(-3)), (14, 22))
        self.assertEqual([cronicas.categoria(c) for c in ("Guerrero", "Halfling", "Elfo", "Mago", "Clérigo")], ["F", "F", "M", "M", "M"])
        t = cronicas.texto_ficha("CA: 6; DG: 1; Salvación: G1; Moral: 7", {"ts_clase": "Guerrero", "dg": 1})
        self.assertEqual(t, "CA: 13; DG: 1; Salvación: física +1; Moral: 7")
        self.assertIn("CA: 12", cronicas.texto_ficha("CA 7 [12]; DG 2"))

    def test_clases_de_especie(self):
        from m2f import cronicas
        self.assertEqual(cronicas.especie_y_clase({"ts_clase": "Enano"}), ("Enano", "Guerrero"))
        self.assertEqual(cronicas.especie_y_clase({"ts_clase": "Halfling"}), ("Mediano", "Ladrón"))
        self.assertEqual(cronicas.especie_y_clase({"ts_clase": "Elfo", "conjuros": "dormir"}), ("Elfo", "Mago"))

    def test_criatura_del_bestiario(self):
        from m2f import cronicas
        pr = {"id_modulo": "marca-x", "titulo": "X", "juego": "aventuras", "objetos": [],
              "actores": [{"datos": {"nombre": "Ratas gigantes"}}, {"datos": {"nombre": "Bicho inventado"}}]}
        p2 = cronicas.preparar(pr, REF, "cronicas")
        self.assertEqual((p2["id_modulo"], p2["juego"]), ("marca-x-cronicas", "cronicas"))
        self.assertEqual(p2["actores"][0]["en_sistema"]["name"], "Rata gigante")
        self.assertIsNotNone(cronicas.doc_bestiario(REF, p2["actores"][0]))
        self.assertIsNone(p2["actores"][1]["en_sistema"])
        self.assertEqual(pr["juego"], "aventuras")          # el proyecto no se modifica


class Cuadricula(unittest.TestCase):
    def test_desfase_del_fondo(self):
        from m2f.foundry import desfase
        self.assertEqual(desfase({"tam": 100, "escala": 2, "offset_x": 10, "offset_y": 30}), (-20, 40))
        self.assertEqual(desfase({}), (0, 0))

    def test_recorte_del_token(self):
        from PIL import Image
        from m2f.enriquecer import recortar_token
        with tempfile.TemporaryDirectory() as d:
            im = Image.new("RGB", (200, 100), "white"); im.paste((255, 0, 0), (120, 20, 180, 80)); im.save(os.path.join(d, "a.png"))
            f = recortar_token(os.path.join(d, "a.png"), d, "Prueba", {"x": 120, "y": 20, "lado": 60})
            t = Image.open(os.path.join(d, f)).convert("RGB")
            self.assertEqual(t.size, (400, 400)); r, g_, b_ = t.getpixel((200, 200)); self.assertTrue(r > 240 and g_ < 15 and b_ < 15)


class DosReglamentos(unittest.TestCase):
    def test_efectivos_en_los_dos_sentidos(self):
        from m2f.cronicas import efectivos
        a = {"_origen": "aventuras", "datos": {"nombre": "Bicho", "ca": 5, "ca_asc": 14, "dg": 3, "ts_clase": "Mago", "ts_nivel": 3, "mov": 9}}
        c = efectivos(a, "cronicas")
        self.assertEqual((c["ca_asc"], c["ba"], c["ts_cat"], c["mov_texto"]), (14, 3, "M", "9 metros"))
        a["sistemas"] = {"cronicas": {"ca": 16, "alineamiento": "Neutral (N)"}, "aventuras": {"ts_nivel": 4}}
        c = efectivos(a, "cronicas"); v = efectivos(a, "aventuras")
        self.assertEqual((c["ca_asc"], c["ca"], c["alineamiento"]), (16, 3, "Neutral (N)"))
        self.assertEqual((v["ca"], v["ts_nivel"], v["ts_texto"]), (5, 4, None))
        b = {"_origen": "cronicas", "datos": {"nombre": "Bicho", "ca": 6, "ca_asc": 13, "dg": 2, "ts_cat": "M", "ts_texto": "Mentales"}}
        v = efectivos(b, "aventuras")
        self.assertEqual((v["ca"], v["ca_asc"], v["ts_clase"], v["ts_nivel"], v["ts_texto"]), (6, 13, "Mago", 2, None))

    def test_ca_de_cronicas_al_extraer(self):
        from m2f.extraer import _ca_cronicas
        d = {"ficha": "CA 10; DG 1; Salvación: Físicas", "ca": 10, "ca_asc": 9}; _ca_cronicas(d)
        self.assertEqual((d["ca"], d["ca_asc"]), (9, 10))
        d = {"ficha": "CA 7 [12]; DG 1", "ca": 7, "ca_asc": 12}; _ca_cronicas(d)
        self.assertEqual((d["ca"], d["ca_asc"]), (7, 12))
        self.assertEqual(fichas._ts("Mentales +2", 1)[2:3], ("M",))


class TablasTesorosObjetos(unittest.TestCase):
    def _linea(self, texto, x, y, pag=1, tam=10.0, negrita=False, col=0):
        from types import SimpleNamespace
        return SimpleNamespace(texto=texto, x0=x, x1=x + 5.5 * len(texto), y0=y, y1=y + tam, pag=pag, tam=tam, negrita=negrita,
                               decorativa=False, col=col, cursiva=False, spans=[(texto, negrita, False)])

    def _doc(self, lineas):
        from types import SimpleNamespace
        return SimpleNamespace(lineas=lineas, ancho=595, cuerpo=10.0)

    def test_tabla_con_titulo_d100_y_rangos(self):
        from m2f import tablas
        L = [self._linea("Tabla de encuentros en el bosque", 150, 100, negrita=True)]
        y = 116
        for a, b, t in [("01 - 20", None, "1d6 Lobos."), ("21 - 60", None, "Clima/Terreno."), ("61 - 99", None, "2d4 Orcos."), ("00", None, "Un dragón.")]:
            L += [self._linea(a, 42, y), self._linea(t, 84, y)]; y += 15
        tb = tablas.detectar_maquetadas(self._doc(L))
        self.assertEqual(len(tb), 1)
        t = tb[0]
        self.assertEqual((t["dado"], t["titulo"]), ("1d100", "Tabla de encuentros en el bosque"))
        self.assertEqual([f["rango"] for f in t["filas"]], [[1, 20], [21, 60], [61, 99], [100, 100]])
        self.assertEqual(t["filas"][0]["celdas"], ["1d6 Lobos"])

    def test_celda_con_dados_no_es_cabecera(self):
        from m2f import tablas
        L = [self._linea("1d6", 42, 100, negrita=True), self._linea("Resultado", 84, 100, negrita=True)]
        L += [self._linea("1", 45, 115), self._linea("2d6 orcos", 84, 115), self._linea("2-5", 42, 130), self._linea("Nada", 84, 130), self._linea("6", 45, 145), self._linea("1 troll", 84, 145)]
        tb = tablas.detectar_maquetadas(self._doc(L))
        self.assertEqual(len(tb), 1)
        self.assertEqual([f["rango"] for f in tb[0]["filas"]], [[1, 1], [2, 5], [6, 6]])

    def test_tesoros(self):
        from m2f.enriquecer import tesoro_de_frase, valor_tesoro
        mon, objs, notas = tesoro_de_frase("En el cofre hay 300 mo, 2d6 x 10 mp, 2 ópalos con valor 1.000 mo cada uno y un collar de perlas (500 mo).")
        self.assertEqual(mon["oro"], 300); self.assertEqual(mon["plata"], "2d6x10")
        self.assertIn((2, "ópalos", 1000, "gema"), [(o["cantidad"], o["que"], o["valor_unidad"], o["tipo"]) for o in objs])
        self.assertIn(("collar de perlas", "joya"), [(o["que"], o["tipo"]) for o in objs])
        self.assertEqual(valor_tesoro(mon, objs), 300 + 2000 + 500 + 7)
        mon, objs, notas = tesoro_de_frase("En guarida: 5.000 monedas de oro, 5 gemas, 1 joya, 30% de posibilidades de 5 objetos mágicos.")
        self.assertEqual(mon, {"oro": 5000}); self.assertEqual(len(objs), 2); self.assertTrue(notas and notas[0].startswith("30%"))

    def test_nombres_de_objetos(self):
        from m2f.objetos import recortar
        self.assertEqual(recortar("Anillo de Almacenar conjuros Bastón de defensa 8 Kg"), ("Anillo de Almacenar conjuros", 1))
        self.assertEqual(recortar("Poción de curación x3"), ("Poción de curación", 3))
        self.assertEqual(recortar("Pociones de curar heridas moderadas")[0], "Poción de curar heridas moderadas")
        self.assertEqual(recortar("Libro de los muertos durante los siguientes tres días")[0], "Libro de los muertos")


class Actualizaciones(unittest.TestCase):
    def test_versiones(self):
        from m2f import aplicacion
        self.assertGreater(aplicacion.tupla("v1.10.0"), aplicacion.tupla("1.9.3"))
        self.assertEqual(aplicacion.tupla("1.7.0"), (1, 7, 0))
        self.assertIn(aplicacion.modo(), ("ejecutable", "git", "codigo"))

    def test_diferencias_de_compendios(self):
        from m2f.sistema import diferencias
        a = {"indice": [{"uuid": "u1", "name": "Goblin", "pack": "p"}, {"uuid": "u2", "name": "Orco", "pack": "p"}],
             "actores": [{"uuid": "u1", "doc": {"system": {"hp": 3}}}]}
        b = {"indice": [{"uuid": "u1", "name": "Goblin", "pack": "p"}, {"uuid": "u3", "name": "Troll", "pack": "p"}],
             "actores": [{"uuid": "u1", "doc": {"system": {"hp": 4}}}]}
        self.assertEqual(diferencias(a, b), {"p": {"nuevas": ["Troll"], "quitadas": ["Orco"], "cambiadas": ["Goblin"]}})

    def test_reenlazar(self):
        from m2f.enriquecer import reenlazar
        pr = {"juego": "aventuras", "actores": [{"datos": {"nombre": "Ratas gigantes"}, "conjuros": [{"nombre": "Proyectil mágico", "uuid_ref": "roto"}]}],
              "objetos": [{"doc": {"name": "Poción de curación", "type": "consumable", "system": {}}, "uuid_ref": None}]}
        r = reenlazar(pr, REF)
        self.assertEqual(pr["actores"][0]["en_sistema"]["name"], "Rata gigante")
        self.assertTrue(pr["actores"][0]["conjuros"][0]["uuid_ref"].startswith("Compendium."))
        self.assertTrue(pr["objetos"][0]["uuid_ref"])
        self.assertEqual((r["conjuros"], r["objetos"]), (1, 1))

    def test_palabras_de_mapa(self):
        from m2f.imagenes import _palabras
        self.assertEqual(_palabras("Mapa de la mazmorra"), 2)
        self.assertEqual(_palabras("Ocasionalmente se pueden encontrar pequeños asentamientos no indicados en el mapa general de la región, que es muy grande."), 1)


class Codex(unittest.TestCase):
    MD = """﻿---\r
title: B24 - La Niebla\r
summary:  Aventura pensada para jugadores jóvenes.\r
authors:\r
- José Francisco Asensi Noguera\r
date: 2025-08-17\r
categories:\r
- Clásicos de la Marca  \r
- Línea B\r
tags:\r
- Investigación\r
minlevels: "2"\r
maxlevels: "3"\r
eval:  oficial \r
cover: "b24-la-niebla.jpg"\r
download: "b24-la-niebla.rar"\r
draft: false\r
---\r
Hace ya meses que la niebla…\r
"""

    def test_entrada(self):
        from m2f import codex
        e = codex.entrada("b24-la-niebla.md", self.MD)
        self.assertEqual((e["slug"], e["codigo"], e["linea"], e["nivel_min"], e["nivel_max"], e["oficial"]), ("b24-la-niebla", "B24", "Línea B", 2, 3, True))
        self.assertEqual(e["autores"], ["José Francisco Asensi Noguera"])
        self.assertTrue(codex.urls_descarga(e)[0].endswith("/posts/downloads/b24-la-niebla.rar"))
        self.assertIsNone(codex.entrada("x.md", self.MD.replace("draft: false", "draft: true")))

    def test_convertidas(self):
        from m2f import codex
        e = codex.entrada("b24-la-niebla.md", self.MD)
        self.assertEqual(len(codex.proyectos_de(e, [{"titulo": "La niebla", "codigo": "B24"}, {"titulo": "La niebla roja", "codigo": ""}, {"titulo": "Otra", "codex": {"slug": "b24-la-niebla"}}])), 2)
        p = codex.entrada("el-pueblo.md", self.MD.replace("B24 - La Niebla", "El Pueblo"))
        self.assertEqual(codex.proyectos_de(p, [{"titulo": "El Pueblo Bendecido"}]), [])


class MundoYBiblioteca(unittest.TestCase):
    def test_enlaces_del_mundo(self):
        from m2f import mundo
        t = mundo._cambiar('@UUID[Compendium.marca-x.actores.Actor.abc]{Orco} <img src="modules/marca-x/assets/a.webp">', "marca-x", "marca-x")
        self.assertEqual(t, '@UUID[Actor.abc]{Orco} <img src="worlds/marca-x/assets/a.webp">')
        # los enlaces a los compendios del sistema no se tocan
        self.assertIn("Compendium.marca-del-este.", mundo._cambiar("@UUID[Compendium.marca-del-este.conjuros.Item.q]", "marca-x", "marca-x"))

    def test_descripcion(self):
        from m2f import mundo
        self.assertEqual(mundo.descripcion({"descripcion": " Hola "}), "Hola")
        pr = {"diario": [{"bloques": [{"t": "p", "html": "corto"}, {"t": "p", "html": "<b>Largo</b> " + "x" * 150}]}]}
        self.assertTrue(mundo.descripcion(pr).startswith("Largo"))
        self.assertIn("<p>a</p><p>b</p>", mundo.html_descripcion("a\n\nb"))

    def test_biblioteca(self):
        from m2f import biblioteca as bib
        with tempfile.TemporaryDirectory() as tmp:
            viejo = bib.CARPETA
            bib.CARPETA = os.path.join(tmp, "bib")
            try:
                mod = os.path.join(tmp, "marca-x")
                os.makedirs(os.path.join(mod, "src", "packs", "actores"))
                with open(os.path.join(mod, "src", "packs", "actores", "orco.json"), "w") as f:
                    json.dump({"_id": "a1", "name": "Orco", "img": "modules/marca-x/assets/orco.webp", "_key": "!actors!a1"}, f)
                man = {"id": "marca-x", "title": "X", "flags": {"marca2foundry": {"juego": "aventuras"}}}
                bib.anadir(mod, man, progreso=lambda *a: None, compilar_ya=False)
                ind = bib.anadir(mod, man, progreso=lambda *a: None, compilar_ya=False)
                self.assertEqual(ind["aventuras"]["marca-x"]["veces"], 2)
                self.assertEqual(ind["version"], "1.0.2")
                doc = json.load(open(os.path.join(bib.CARPETA, "marca-biblioteca", "src", "packs", "actores", "marca-x", "orco.json")))
                self.assertEqual(doc["img"], "modules/marca-biblioteca/assets/marca-x/orco.webp")
                self.assertTrue(doc["folder"])
                m = json.load(open(os.path.join(bib.CARPETA, "marca-biblioteca", "module.json")))
                self.assertEqual(m["version"], "1.0.2")
            finally:
                bib.CARPETA = viejo


def pdf_de_aventuras(titulos, paginas=6):
    """Un PDF con varias aventuras seguidas: portada, introducción y texto."""
    import pymupdf
    d = pymupdf.open(); texto = "Los personajes avanzan por la galería entre restos de antiguas batallas. " * 20
    for t in titulos:
        d.new_page().insert_text((60, 200), t, fontsize=40)
        for k in range(paginas - 1):
            p = d.new_page(); p.insert_text((50, 60), "Introducción" if not k else f"Sala {k}", fontsize=18, fontname="hebo"); p.insert_textbox((50, 80, 545, 800), texto, fontsize=10)
    return d.tobytes()


class LigaPropuestas(unittest.TestCase):
    def test_quien_habla(self):
        from m2f.liga import sin_mente
        for n, pnj, mudo in (("Jalea ocre", 0, 1), ("Estirges", 0, 1), ("Jabalí", 0, 1), ("Zombi de Azgoz", 1, 1), ("Pirata", 0, 0), ("Hombre lobo", 0, 0), ("Brok el Oso", 1, 0), ("Goblin", 0, 0)):
            self.assertEqual(sin_mente({"nombre": n, "pnj": pnj}), bool(mudo), n)

    def test_errantes_fijos(self):
        from m2f.liga import errantes
        t = lambda nombre, *f: {"titulo": "X", "tablas": [{"nombre": nombre, "pag": 3, "filas": [{"texto": x} for x in f]}]}  # noqa: E731
        pr = t("Encuentros errantes", "1d6+1 orcos", "2d4 lobos", "No hay encuentro", "1 ogro")
        r = errantes(pr, []); self.assertEqual(r, errantes(pr, [])); self.assertEqual(len(r.split("\n")), 3); self.assertNotRegex(r, r"\d[dD]\d|No hay"); self.assertIn("(tabla de la pág. 3)", r)
        self.assertEqual(errantes(t("Rumores", "uno dos", "tres", "cuatro"), []), "")

    def test_piezas_por_lote(self):
        from m2f.liga import _sueltas
        self.assertEqual(_sueltas(["corona de oro, cetro (plata, rubí), 30 monedas de oro"], 3), [["corona de oro"], ["cetro (plata, rubí)"], ["30 monedas de oro"]]); self.assertIsNone(_sueltas(["lo que llevan encima Orco"], 2))

    def test_metas_sin_reglas(self):
        from m2f.liga_lee import metas
        sec = lambda t, tit="Introducción": {"titulo": tit, "capitulo": "", "uso": "juego", "textos": [(4, t)]}  # noqa: E731
        m = [x["enunciado"] for x in metas([sec("El barón ruega a los personajes recuperar el Cetro de Ámbar. El Cetro de Ámbar fue robado."), sec("Posee la capacidad de destruir la madera y el cuero.", "Sala 4"), sec("Si rebuscan pueden hallar una espada corta.", "Sala 5")])]
        self.assertEqual(m, ["El grupo tiene el Cetro de Ámbar en su poder"])


class Ocr(unittest.TestCase):
    def test_ocr_incluido(self):
        from unittest import mock
        from m2f import ocr, pdfdoc
        import pymupdf
        if not ocr.disponible():
            self.skipTest("sin onnxruntime")
        from PIL import Image
        d = pymupdf.open(); p = d.new_page(width=420, height=120); p.insert_text((20, 50), "La cripta del nigromante", fontsize=18); p.insert_text((20, 90), "Tres esqueletos guardan el arcón", fontsize=14)
        x = p.get_pixmap(dpi=150); r = ocr.leer(Image.frombytes("RGB", (x.width, x.height), x.samples)); self.assertEqual([y["texto"] for y in r], ["La cripta del nigromante", "Tres esqueletos guardan el arcón"])
        with mock.patch.dict(os.environ, {"M2F_OCR_MOTOR": "incluido"}):
            self.assertEqual(pdfdoc.motor_ocr(), "incluido")


class Aventuras(unittest.TestCase):
    def test_rangos(self):
        from m2f.aventuras import paginas_de, rango
        self.assertEqual(paginas_de("3-5, 9 12-", 13), [3, 4, 5, 9, 12, 13]); self.assertEqual(paginas_de("", 2), [1, 2]); self.assertEqual(rango([9, 3, 4, 5]), "3-5, 9")
        for mal in ("a", "-", "90", "3-4-5"):
            self.assertRaises(ValueError, paginas_de, mal, 20)

    def test_recortar_conserva_los_numeros(self):
        import pymupdf
        from m2f import aventuras, extraer, pdfdoc
        with tempfile.TemporaryDirectory() as t:
            o = os.path.join(t, "o.pdf"); open(o, "wb").write(pdf_de_aventuras(["La cripta", "El faro", "La mina"]))
            self.assertEqual(aventuras.mirar(o)[1][1], {"titulo": "El faro", "desde": 7, "hasta": 12})
            for titulo, sale in (("", "El faro"), ("El faro de sal", "El faro de sal")):
                r = aventuras.recortar(o, range(7, 13), os.path.join(t, "r.pdf"), titulo); doc = pdfdoc.cargar(r, ocr="nunca", progreso=lambda *a, **k: None)
                self.assertEqual((doc.paginas, doc.primera, min(l.pag for l in doc.lineas), extraer.titulo_del_pdf(doc, r)), (12, 7, 7, sale)); doc.pdf.close()
            self.assertEqual(aventuras.mirar(r), (12, [])); self.assertEqual(len(pymupdf.open(o)), 18)


class Interfaz(unittest.TestCase):
    """El servidor de la interfaz, con peticiones de verdad."""
    @classmethod
    def setUpClass(cls):
        import threading
        from http.server import ThreadingHTTPServer
        from m2f import interfaz
        cls.i = interfaz
        cls.tmp = tempfile.TemporaryDirectory()
        cls.lanzados = []
        cls.orig = interfaz._lanzar
        interfaz._lanzar = lambda pid, pdf, carpeta, opciones, **k: cls.lanzados.append((pid, os.path.exists(pdf)))
        interfaz.Manejador.servidor_carpeta = cls.tmp.name
        cls.srv = ThreadingHTTPServer(("127.0.0.1", 0), interfaz.Manejador)
        threading.Thread(target=cls.srv.serve_forever, daemon=True).start()

    @classmethod
    def tearDownClass(cls):
        cls.srv.shutdown(); cls.srv.server_close(); cls.i._lanzar = cls.orig; cls.tmp.cleanup()

    def pide(self, ruta, cuerpo=None, **cab):
        import urllib.request, urllib.error
        r = urllib.request.Request(f"http://127.0.0.1:{self.srv.server_address[1]}{ruta}", data=cuerpo, headers=cab)
        try:
            with urllib.request.urlopen(r) as x:
                return x.status, json.loads(x.read() or b"null")
        except urllib.error.HTTPError as e:
            t = e.read()
            return e.code, json.loads(t) if t.startswith(b"{") else None

    def test_peticiones_ajenas_o_rotas(self):
        yo = f"http://127.0.0.1:{self.srv.server_address[1]}"
        for cab in ({"Origin": "http://localhost:30000"}, {"Origin": "null"}, {"Origin": "https://malo.com"}, {"Host": "malo.com"}, {"Sec-Fetch-Site": "cross-site"}, {"Sec-Fetch-Site": "same-site"}):
            self.assertEqual(self.pide("/api/proyectos", None, **cab)[0], 403, cab)
        self.assertEqual(self.pide("/api/proyectos", None, Origin=yo)[0], 200)
        for ruta, cuerpo, codigo in (("/api/ajustes", b"{", 400), ("/api/ajustes", b"[]", 400), ("/api/ajustes", b"\xff", 400), ("/api/espacio", b'{"que": "/"}', 400), ("/api/importar", b"hola", 400),
                                     ("/api/biblioteca/quitar/aventuras/..%2f..", b"", 404), ("/api/biblioteca/quitar/..%2f/x", b"", 404)):
            self.assertEqual(self.pide(ruta, cuerpo)[0], codigo, ruta)
        self.assertEqual(self.pide("/api/ajustes", b"x", **{"Content-Length": "-1"})[0], 400)

    def test_proyecto_estropeado_se_recupera(self):
        r = self.proyecto("roto"); from m2f import almacen; almacen.guardar_proyecto(os.path.dirname(r), {"titulo": "Entero", "actores": [], "diario": []})
        with open(r, "w") as f:
            f.write("{")
        p = next(x for x in self.pide("/api/proyectos")[1]["proyectos"] if x["id"] == "roto"); self.assertTrue(p["estropeado"])
        self.assertEqual(self.pide("/api/historial/roto/ultima", b"")[0], 200); self.assertFalse(next(x for x in self.pide("/api/proyectos")[1]["proyectos"] if x["id"] == "roto").get("estropeado"))

    def test_ocupado(self):
        from m2f import interfaz
        self.proyecto("cola")
        with interfaz.CANDADO:
            c, d = self.pide("/api/construir/cola", b"")
        self.assertEqual((c, d["ocupado"]), (409, "otro trabajo"))

    def proyecto(self, pid):
        c = os.path.join(self.tmp.name, pid); os.makedirs(c, exist_ok=True)
        with open(os.path.join(c, "proyecto.json"), "w") as f:
            json.dump({"titulo": pid.title(), "actores": [], "diario": [], "imagenes": []}, f)
        return os.path.join(c, "proyecto.json")

    def test_subir(self):
        pdf = pdf_de_aventuras(["Sola"]); tres = pdf_de_aventuras(["La cripta", "El faro", "La mina"])
        self.assertEqual(self.pide("/api/subir?nombre=Mi%20aventura.pdf", pdf)[1]["id"], "mi-aventura")
        self.assertEqual(self.lanzados[-1], ("mi-aventura", True))
        self.assertEqual(self.pide("/api/subir?nombre=malo.pdf", b"hola")[0], 400); self.assertEqual(self.pide("/api/subir?nombre=malo.pdf", b"%PDF-1.4 x")[0], 400)
        self.proyecto("mi-aventura"); n = len(self.lanzados)
        r = self.pide("/api/subir?nombre=Mi%20aventura.pdf", pdf)[1]; self.assertTrue(r["existe"]); self.assertEqual(len(self.lanzados), n)      # pregunta antes de rehacerlo
        self.assertEqual(self.pide("/api/partir/" + r["espera"], b'{"reemplazar": true}')[1]["id"], "mi-aventura")
        # varias aventuras: se eligen y sale un proyecto de cada una
        r = self.pide("/api/subir?nombre=Manual.pdf", tres)[1]; self.assertEqual([(v["titulo"], v["desde"]) for v in r["varias"]], [("La cripta", 1), ("El faro", 7), ("La mina", 13)])
        u = "/api/partir/" + r["espera"]; manda = lambda **d: self.pide(u, json.dumps(d).encode())  # noqa: E731
        self.assertEqual(manda(partes=[{"titulo": "x", "paginas": "90-99"}])[0], 400); self.assertEqual(manda(partes=[{"titulo": "x"}, {"titulo": "X"}])[0], 400); self.assertEqual(manda(partes="x")[0], 400)
        self.assertEqual(manda(partes=[{"titulo": "El faro", "paginas": "7-12"}, {"titulo": "", "paginas": "13-18"}])[1]["ids"], ["el-faro", "manual-pag-13-18"])
        self.assertEqual(manda(partes=[])[0], 404); self.assertEqual(self.pide("/api/partir/..", b"{}")[0], 404)      # ya no espera
        r = self.pide("/api/subir?elegir=1&nombre=Otra.pdf", pdf)[1]; self.assertEqual((r["paginas"], r["varias"]), (6, [])); self.pide("/api/partir/" + r["espera"], b'{"cancelar": true}')
        self.assertEqual(os.listdir(os.path.join(self.tmp.name, ".esperas")), [])

    def test_otras_paginas_no_mandan(self):
        self.assertEqual(self.pide("/api/papelera/vaciar", b"", Origin="https://otra.example")[0], 403)
        self.assertEqual(self.pide("/api/proyectos", None, Host="otra.example")[0], 403)
        self.assertEqual(self.pide("/api/proyectos")[0], 200)

    def test_papelera(self):
        self.proyecto("para-borrar")
        n = self.pide("/api/borrar/para-borrar", b"")[1]["papelera"]
        self.assertIn(n, [x["nombre"] for x in self.pide("/api/papelera")[1]])
        self.assertTrue(self.pide(f"/api/restaurar/{n}", b"")[1]["ok"])
        self.assertIn("para-borrar", [p["id"] for p in self.pide("/api/proyectos")[1]["proyectos"]])

    def test_guardar_con_conflicto(self):
        from m2f import informe
        pj = self.proyecto("conflicto"); base = informe.marca(pj)
        d = json.dumps({"titulo": "Nuevo", "actores": [], "diario": [], "imagenes": []}).encode()
        r = self.pide(f"/api/proyecto/conflicto?base={base}", d)[1]
        self.assertTrue(r["ok"])
        self.assertEqual(self.pide(f"/api/proyecto/conflicto?base={base}", d)[0], 409)
        self.assertTrue(self.pide(f"/api/proyecto/conflicto?base={r['base']}", d)[1]["ok"])
        self.assertEqual(self.pide("/api/proyecto/conflicto", b"[]")[0], 400)
        self.assertEqual([p["titulo"] for p in self.pide("/api/proyectos")[1]["proyectos"] if p["id"] == "conflicto"], ["Nuevo"])


    def test_competicion(self):
        d = os.path.join(self.tmp.name, "para-la-liga"); os.makedirs(d)
        with open(os.path.join(d, "proyecto.json"), "w", encoding="utf-8") as f:
            json.dump(Competicion.proyecto(), f)
        from m2f import biblioteca
        antes, biblioteca.AJUSTES = biblioteca.AJUSTES, os.path.join(self.tmp.name, "ajustes.json"); self.addCleanup(setattr, biblioteca, "AJUSTES", antes)
        x = self.pide("/api/liga/parametros", json.dumps({"adaptador": "Ana", "heroes": 5, "criterios_min": 8}).encode())[1]; self.assertEqual((x["valores"]["criterios_min"], len(x["fuera"])), (8, 1))
        self.assertEqual(self.pide("/api/liga/parametros")[1]["valores"]["adaptador"], "Ana")
        fid = self.pide("/api/liga/crear?proyecto=para-la-liga&rama=aventuras", b"")[1]["id"]
        l = self.pide("/api/liga")[1]; self.assertEqual([x["id"] for x in l], [fid]); self.assertEqual(l[0]["codigo"], "AME-R1-00")
        self.assertNotIn(fid, [p["id"] for p in self.pide("/api/proyectos")[1]["proyectos"]])          # flujo aparte
        r = os.path.join(self.tmp.name, ".competicion", fid, "ficha.json")
        with open(r, encoding="utf-8") as f:
            ficha = json.load(f)
        ficha["numero"] = 4; cuerpo = json.dumps(ficha).encode()
        c, x = self.pide(f"/api/liga/{fid}/guardar?base={os.stat(r).st_mtime_ns}", cuerpo); self.assertEqual((c, x["calculo"]["codigo"]), (200, "AME-R1-04"))
        self.assertEqual(self.pide(f"/api/liga/{fid}/guardar?base=1", cuerpo)[0], 409)
        with contextlib.redirect_stderr(io.StringIO()):        # el error es a propósito: que su traza no asuste al compilar
            self.assertEqual(self.pide(f"/api/liga/{fid}/guardar", b'{"rama": "x"}')[0], 400)
        x = self.pide(f"/api/liga/{fid}/accion?que=cambiar&rango=2", cuerpo)[1]; self.assertEqual(x["ficha"]["pregenerados"][0]["nivel"], 5); self.assertTrue(18540 <= x["calculo"]["tesoro"] <= 22660)
        self.assertEqual((x["ficha"]["adaptador"], x["ficha"]["parametros"]), ("Ana", {"criterios_min": 8}))
        self.assertEqual(self.pide(f"/api/liga/{fid}/documento.json")[1]["rank"], 2)
        self.assertGreater(self.pide(f"/api/liga/{fid}/vista?para=master")[1]["paginas"], 3)
        x = self.pide(f"/api/liga/{fid}/accion?que=rehacer&partes=hitos,nada", cuerpo)[1]; self.assertTrue(x["ok"])
        self.assertEqual(self.pide(f"/api/liga/{fid}/portada", b"no es una imagen")[0], 400)
        x = self.pide(f"/api/liga/{fid}/alcance")[1]; ids = [s["id"] for s in x["secciones"] if s["uso"] == "juego"]; self.assertEqual(self.pide(f"/api/liga/{fid}/dividir", json.dumps([ids]).encode())[0], 400)
        self.assertEqual(self.pide(f"/api/liga/{fid}/publicar", b'{"version": "1.0"}')[0], 409); self.assertEqual(self.pide(f"/api/liga/{fid}/recuperar?v=9.9", b"")[0], 404)
        self.assertEqual(self.pide(f"/api/liga/{fid}/duplicar", b"")[1]["capitulo"], "b"); self.assertEqual(len(self.pide("/api/liga")[1]), 2)
        n = self.pide(f"/api/liga/{fid}/borrar", b"")[1]["papelera"]; self.assertEqual(self.pide(f"/api/liga/restaurar/{n}", b"")[0], 200)
        self.assertEqual(self.pide("/api/liga/crear?nombre=x.pdf", b"nada")[0], 400); self.assertEqual(self.pide("/api/liga/..%2Fx/borrar", b"")[0], 404)


class LecturaEnVozAlta(unittest.TestCase):
    """Defectos de PDF reales vistos al probar aventuras del Códex."""
    def test_lo_que_sigue_al_alineamiento(self):
        from m2f.fichas import analizar, partir_relato
        base = "CA: 9, DG: 5 (15 PG), Mov.: 10 metros, Ataque: 1, Daño: Daga 1d4, TS: Elfo nivel 5, Moral: 9, Alineamiento: "
        a = analizar(base + "Neutral. Conjuros (2/1): Dormir, Leer Magia (nivel 1), Telaraña (nivel 2). Objetos mágicos: Botas élficas", "Elfo"); self.assertEqual((a["alineamiento"], a["conjuros"], a["equipo"]), ("Neutral", "nivel 1: Dormir, Leer Magia; nivel 2: Telaraña", "Botas élficas"))
        a = analizar(base + "Neutral. Inmune a armas normales o +1", "Gólem"); self.assertEqual((a["alineamiento"], a["especial"]), ("Neutral", "Inmune a armas normales o +1"))
        r = "Si los aventureros hablan con ella, les dejará pasar. " * 5
        a = analizar(base + "Neutral " + r, "Bárbara"); self.assertEqual((a["alineamiento"], a["especial"]), ("Neutral", "")); self.assertEqual(partir_relato(base + "Neutral " + r), (base + "Neutral", r))
        h = "Regenera 3 PG por asalto. " + "Es inmune al fuego y a los golpes de armas que no sean mágicas, y resiste el frío con una tirada de salvación. " * 3      # larga, pero son reglas: se queda en la ficha
        self.assertEqual(analizar(base + "Caótico. " + h, "Trol")["especial"], h.strip()); self.assertEqual(partir_relato(base + "Caótico. " + h)[1], "")
        a = analizar(base + "Caótico. Regenera 3 PG por asalto. " + r, "Trol"); self.assertEqual(a["especial"], "Regenera 3 PG por asalto."); self.assertEqual(partir_relato(base + "Caótico. Regenera 3 PG por asalto. " + r)[1], r)
        self.assertEqual(partir_relato(base + "Legal bueno"), (base + "Legal bueno", ""))

    def test_nombres_y_cantidades(self):
        from m2f.fichas import _nombre_y_numero as n
        self.assertEqual([n(x) for x in ("(15) Zombies", "(3)Mastodonte necrótico", "3 x Orcos", "Goblins (10)", "Orco (según número de jugadores)", "Las características de la serpiente son las siguientes", "? ojáncano", "Kobolds berserkers*")],
                         [("Zombies", "15"), ("Mastodonte necrótico", "3"), ("Orcos", "3"), ("Goblins", "10"), ("Orco", ""), ("Serpiente", ""), ("ojáncano", ""), ("Kobolds berserkers", "")])

    def test_ligaduras(self):
        from m2f import pdfdoc
        class P:
            def __init__(s, t): s.t = t
            def get_text(s): return s.t
        m = pdfdoc._ligaduras([P("e\ue25f e castillo de nue\ue25f ra tierra, e\ue25f a noche \uf0b7 fin")]); self.assertEqual(m.get("\ue25f"), "st")
        self.assertEqual(pdfdoc._con_ligaduras("nue\ue25f ra tierra", m), "nuestra tierra"); self.assertEqual(pdfdoc._ligaduras([P("sin rarezas")]), {})

    def test_paginas_bajo_el_indice(self):
        from m2f.extraer import _repartir_paginas
        h = lambda t, n=2: {"t": "h", "nivel": n, "texto": t, "pag": 1}; p = {"t": "p", "html": "x"}  # noqa: E731
        r = _repartir_paginas([{"nombre": "Índice", "pag": 2, "bloques": [p] + [x for k in range(4) for x in [h(f"Capítulo {k}"), h("Sala", 3)] + [p] * 12]}, {"nombre": "Licencia (OGL)", "pag": 9, "bloques": [p]}])
        self.assertEqual([x["nombre"] for x in r], ["Índice", "Capítulo 0", "Capítulo 1", "Capítulo 2", "Capítulo 3", "Licencia (OGL)"]); self.assertEqual(r[1]["bloques"][0]["nivel"], 2)

    def test_titulo_del_codex(self):
        from m2f.codex import arreglar_titulo as a
        self.assertEqual(a({"titulo": "La Luz Oe€ Valon", "paginas_ocr": [1], "id_modulo": "marca-la-luz-oe-valon"}, "La Luz de Valion")["titulo"], "La Luz de Valion")
        self.assertEqual(a({"titulo": "La cripta", "paginas_ocr": []}, "LA CRIPTA")["titulo"], "La cripta")
        self.assertEqual(a({"titulo": "Prólogo"}, "La caída de los justos.")["titulo"], "La caída de los justos")
        x = a({"titulo": "La tumba", "codigo": "B8", "id_modulo": "marca-b8-la-tumba"}, "B8 - La tumba de hielo"); self.assertEqual((x["titulo"], x["id_modulo"]), ("La tumba de hielo", "marca-b8-la-tumba-de-hielo"))


class Lectura(unittest.TestCase):
    """Texto para leer, tablas sin dado, listas, personajes sin ficha, diarios y nitidez."""
    def pdf(self, t, pinta):
        import pymupdf
        d = pymupdf.open(); p = d.new_page(width=595, height=842); pinta(p); r = os.path.join(t, "a.pdf"); d.save(r); return r

    def leer(self, pinta):
        from m2f import pdfdoc, tablas, cuadros, estructura
        with tempfile.TemporaryDirectory() as t:
            doc = pdfdoc.cargar(self.pdf(t, pinta), ocr="nunca"); self.assertNotIn("a.pdf", doc.pdf.name); tabs = tablas.detectar_maquetadas(doc); tirar, cua = cuadros.detectar(doc)
            for x in tabs + tirar:
                x["ancla"].texto = "⟦TABLA:0⟧"
            return tabs + tirar, cua, estructura.Analizador(doc).parrafos()

    def test_cuadros(self):
        def pinta(p):
            for k, (a, b, c) in enumerate((("Fuerza", "16", "+2"), ("Destreza", "13", "+1"), ("Sabiduría", "9", "0"), ("Carisma", "12", "0"))):
                for x, v in ((50, a), (150, b), (190, c)):
                    p.insert_text((x, 100 + 14 * k), v, fontsize=11)
            p.insert_text((50, 220), "Al internarse en el claro se encuentran con (tirar 1d4)", fontsize=11)
            for f, (a, b) in enumerate((("Nº", "Encuentro"), ("1", "Un jabalí"), ("2-3", "Kobolds"), ("4", "Nada"))):
                for x0, x1, v in ((50, 100, a), (100, 280, b)):
                    p.draw_rect((x0, 230 + 18 * f, x1, 248 + 18 * f)); p.insert_text((x0 + 5, 243 + 18 * f), v, fontsize=11)
        tirar, cua, ps = self.leer(pinta)
        self.assertEqual([c["filas"][0] for c in cua], [["Fuerza", "16", "+2"]]); self.assertIn("cuadro", [p.tipo for p in ps])
        self.assertEqual([(t["dado"], t["columnas"], [f["rango"] for f in t["filas"]]) for t in tirar], [("1d4", ["Encuentro"], [[1, 1], [2, 3], [4, 4]])])

    def test_texto_para_leer(self):
        from m2f.estructura import Parrafo, _marcar_lectura
        def uno(t):
            p = Parrafo("texto", t, [], 1); _marcar_lectura([p]); return p.tipo
        self.assertEqual(uno("Al despuntar el alba os internáis en la espesura. Frente a vosotros se alza una colina cubierta de maleza y arbustos."), "leer")
        self.assertEqual(uno("―¿Un callejón? ¡Oh, es cierto! Qué curioso, nunca había reparado en él. ¡Comino, jengibre!"), "leer")
        self.assertEqual(uno("Los personajes pueden buscar huellas: si alguno supera una tirada de SAB, encontrará el rastro que os lleva a la cueva y veréis la entrada."), "texto")
        self.assertEqual(uno("Después de seis meses, el país seguía en crisis a través de sus marqueses, y el interés por la aldea había desaparecido."), "texto")
        ps = [Parrafo("texto", "Cuando salgan de la ciudad puedes leer lo siguiente:", [], 1), Parrafo("texto", "La mañana es fresca y desapacible. Por el norte se acercan unos nubarrones oscuros y no se oye a nadie.", [], 1)]
        _marcar_lectura(ps); self.assertEqual([p.tipo for p in ps], ["texto", "leer"])

    def test_espacios(self):
        from m2f.estructura import espacios
        self.assertEqual(espacios("en  su capital,la viva.Ayer costó 1.500 mo; www.a.es"), "en su capital, la viva. Ayer costó 1.500 mo; www.a.es")

    def test_fichas_de_otros_clasicos(self):
        d = fichas.analizar("CA 15; 4DG(8)/-3; PV; ataque mordisco 2d4+1 y garras (2) 1d6; salvación F; Moral 12", "Lobo huargo")
        self.assertEqual((d["dg"], d["caras"], d["dg_bonus"], d["ca_asc"], d["moral"]), (4, 8, -3, 15, 12)); self.assertIn("2d4+1", [a[1] for a in d["ataques"]])
        self.assertEqual(fichas.analizar("CA: ninguna; DG: 2 (11 PG); Ataque: 1 toque; Salvación: G3; Moral: 7", "Lodo verde")["dg"], 2)
        self.assertEqual(fichas.analizar("CA: 4 DG: 8 (42 PG) Ataque: 1 mordisco Daño: 2D10 Salvación: G4 Moral: 7", "Tiburón")["dg"], 8)

    def test_citados(self):
        from m2f import citados
        from m2f.estructura import Parrafo
        ref = cargar_referencia(); P = lambda t: Parrafo("texto", t, [], 3)
        ps = [P("La sala está vacía, salvo por 1d4 gólems de piedra que vigilan la puerta. Hay también la estatua de un minotauro y una sombra de lo que fue el trono."),
              P("El posadero Borsin Tresdedos los recibirá con una sonrisa. Borsin dice que nadie ha vuelto del Paso de Torvan, en la ciudad de Marvalar, desde el invierno.")]
        self.assertEqual([(a["datos"]["nombre"], a["datos"]["numero"]) for a in citados.criaturas(ps, [], ref, "aventuras")], [("Gólem de piedra", "1d4")])
        self.assertEqual([(a["datos"]["nombre"], a["oficio"]) for a in citados.personajes(ps, ["", ""], [], "", ref)], [("Borsin Tresdedos", "posadero")])

    def test_diario(self):
        from m2f.construir import tirables, Enlazador
        from m2f.extraer import _salas
        self.assertEqual(tirables("Sufre 1d6 + 1 de daño, <b>d8</b> y @UUID[x.1d6]{Dado 1d6}"), "Sufre [[/r 1d6+1]]{1d6+1} de daño, <b>[[/r 1d8]]{1d8}</b> y @UUID[x.1d6]{Dado 1d6}")
        e = Enlazador(); e.anadir("Catoblepas", "Compendium.marca-la-furia-de-rastilon.Actor.1"); e.anadir("Rastilon", "Compendium.marca-la-furia-de-rastilon.Actor.2")
        r = e.aplicar("Un catoblepas y un rastilon.", set()); self.assertEqual(r.count("@UUID["), 2); self.assertIn("rastilon.Actor.1]{catoblepas}", r)      # el nombre del módulo no se enlaza
        b = lambda n: [{"t": "h", "nivel": 2, "texto": f"{n}. Sala"}] + [{"t": "p", "html": "x" * 700}] * 4
        self.assertEqual([(p["nombre"], p.get("nivel")) for p in _salas([{"nombre": "La cripta", "pag": 1, "bloques": [{"t": "p", "html": "Hola"}] + b(1) + b(2) + b(3)}])], [("La cripta", None), ("1. Sala", 2), ("2. Sala", 2), ("3. Sala", 2)])

    def test_nitidez(self):
        import numpy as np, pymupdf
        from PIL import Image, ImageDraw
        from m2f import nitidez
        im = Image.new("RGB", (60, 40), "white"); ImageDraw.Draw(im).ellipse((10, 5, 45, 35), fill="black")
        with tempfile.TemporaryDirectory() as t:
            viejo, nitidez.CACHE = nitidez.CACHE, t
            try:
                g = nitidez.a_tamano(im, 240); self.assertEqual(g.size, (240, 160)); self.assertEqual(len(os.listdir(t)), 1)
                self.assertLess(float(np.abs(np.asarray(g.resize(im.size), "f4") - np.asarray(im, "f4")).mean()), 12)      # la misma imagen, más grande
                self.assertEqual(nitidez.a_tamano(im, 9999).size, (240, 160)); self.assertEqual(nitidez.a_tamano(im, 30).size, (30, 20))
            finally:
                nitidez.CACHE = viejo
            f = os.path.join(t, "i.png"); im.save(f); d = pymupdf.open(); p = d.new_page(width=300, height=200); p.insert_image(p.rect, filename=f)
            self.assertAlmostEqual(nitidez.escala_natural(p), 0.2, places=2)


class Almacen(unittest.TestCase):
    """Copias, paquetes, limpieza del HTML y sustitución de carpetas."""
    def base(self, t, **mas):
        from m2f import almacen
        c = os.path.join(t, "uno"); os.makedirs(os.path.join(c, "assets", "propias")); pr = {"titulo": "Uno", "id_modulo": "marca-uno", "actores": [], "diario": [], "fuente": "", **mas}
        almacen.guardar_proyecto(c, pr); return c, pr

    def test_historial(self):
        from m2f import almacen
        with tempfile.TemporaryDirectory() as t:
            c, pr = self.base(t); self.assertEqual(almacen.historial(c), [])
            almacen.guardar_proyecto(c, {**pr, "titulo": "Dos"}); almacen.guardar_proyecto(c, {**pr, "titulo": "Tres"})
            h = almacen.historial(c); self.assertEqual([x["titulo"] for x in h], ["Uno"])                 # los guardados seguidos comparten copia
            almacen.volver_a(c, h[0]["id"]); self.assertEqual(almacen.leer(os.path.join(c, "proyecto.json"))["titulo"], "Uno"); self.assertEqual(almacen.historial(c)[0]["titulo"], "Tres")
            for mal in ("../proyecto.json", "nada", ""):
                self.assertRaises(ValueError, almacen.volver_a, c, mal)
            with open(os.path.join(c, "proyecto.json"), "w") as f:
                f.write('{"titulo": ')
            almacen.volver_a(c, "ultima"); self.assertEqual(almacen.leer(os.path.join(c, "proyecto.json"))["titulo"], "Tres")
            for k in range(30):
                almacen.apuntar_copia(c, "extraer"); time.sleep(.002)
            self.assertEqual(len(almacen._copias(c)), almacen.COPIAS)

    def test_escribir_no_deja_a_medias(self):
        from m2f import almacen
        with tempfile.TemporaryDirectory() as t:
            r = os.path.join(t, "a.json"); almacen.escribir(r, {"a": 1})
            self.assertRaises(TypeError, almacen.escribir, r, {"a": object()}); self.assertEqual((almacen.leer(r), os.listdir(t)), ({"a": 1}, ["a.json"]))

    def test_exportar_importar(self):
        import zipfile
        from PIL import Image
        from m2f import almacen
        from m2f.foundry import slug
        with tempfile.TemporaryDirectory() as t:
            c, pr = self.base(t, descripcion='<img src=x onerror="malo()">Hola'); Image.new("RGB", (9, 9)).save(os.path.join(c, "assets", "a.webp")); z = os.path.join(t, "z.zip"); almacen.exportar(c, z)
            pid, _ = almacen.importar(t, z, slug); q = almacen.leer(os.path.join(t, pid, "proyecto.json"))
            self.assertTrue(os.path.exists(os.path.join(t, pid, "assets", "a.webp"))); self.assertNotIn("onerror", q["descripcion"]); self.assertNotEqual(q["id_modulo"], "marca-uno")
            d = almacen.leer(os.path.join(t, almacen.duplicar(t, c), "proyecto.json")); self.assertNotEqual(d["id_modulo"], "marca-uno")
            def paquete(p, **mas):
                with zipfile.ZipFile(z, "w") as g:
                    for k, v in {"proyecto.json": json.dumps(p), **mas}.items():
                        g.writestr(k, v)
            paquete(pr, **{"../fuera.webp": "x", "assets/../../fuera.webp": "x", "assets/x.exe": "x", "malo.sh": "x"}); pid, _ = almacen.importar(t, z, slug)
            self.assertFalse(os.path.exists(os.path.join(t, "fuera.webp"))); self.assertEqual(sorted(os.listdir(os.path.join(t, pid))), ["assets", "proyecto.json"]); self.assertEqual(os.listdir(os.path.join(t, pid, "assets")), [])
            for mal in ({"titulo": "x"}, [1], {**pr, "imagenes": [{"archivo": "../../secreto.webp"}]}, {**pr, "portada": "/etc/passwd"}):
                paquete(mal); self.assertRaises(ValueError, almacen.importar, t, z, slug)
            self.assertFalse([x for x in os.listdir(t) if x.startswith(".")])

    def test_sanear(self):
        from m2f.sanear import limpiar, proyecto
        for bien in ("Hola <b>mundo</b> &amp; 3 < 4", '<p class="leer">x</p><a href="https://a.es">y</a>', "@UUID[Actor.x]{Goblin}", "<table><tr><td>1</td></tr></table>"):
            self.assertEqual(limpiar(bien), bien)
        for mal in ('<img src=x onerror=a()>', "<script>a()</script>", '<a href="javascript:a()">x</a>', '<a href="java&#115;cript:a()">x</a>', "<svg onload=a()>", "<iframe src=//x></iframe>", '<img src="x"/onerror=a()>', "<scr<script>ipt>a()</script>", '<p style="x">y</p>'):
            r = limpiar(mal).lower(); self.assertFalse(re.search(r"<script|<svg|<iframe|<[^>]*\son\w+=|<[^>]*script:|style=", r), (mal, r))
        self.assertEqual(proyecto({"a": [{"b": "<b onclick=x>c</b>"}], "n": 3}), {"a": [{"b": "<b>c</b>"}], "n": 3})

    def test_reemplazar_carpeta(self):
        from m2f import almacen
        with tempfile.TemporaryDirectory() as t:
            for n, x in (("nuevo", "2"), ("mods/m", "1")):
                os.makedirs(os.path.join(t, n)); open(os.path.join(t, n, x), "w").close()
            almacen.reemplazar_carpeta(os.path.join(t, "nuevo"), os.path.join(t, "mods", "m")); self.assertEqual((os.listdir(os.path.join(t, "mods")), os.listdir(os.path.join(t, "mods", "m"))), (["m"], ["2"]))
            self.assertRaises(OSError, almacen.reemplazar_carpeta, os.path.join(t, "no-existe"), os.path.join(t, "mods", "m")); self.assertEqual(os.listdir(os.path.join(t, "mods", "m")), ["2"])

    def test_biblioteca_no_sale_de_su_carpeta(self):
        from m2f import biblioteca as bib
        with tempfile.TemporaryDirectory() as t:
            for mal in ("..", "../..", "", "a/b", "."):
                self.assertRaises(ValueError, bib._quitar_archivos, t, mal)


class Foundry14(unittest.TestCase):
    """Escenas para la 14 y la 13, portada, mundo y lo que ven los jugadores."""
    def modulo(self, **mas):
        from m2f.foundry import Modulo
        return Modulo({"titulo": "Prueba", "id_modulo": "marca-prueba", "juego": "aventuras", "diario": [], **mas}, {})

    def test_escena_en_los_dos_formatos(self):
        from m2f.foundry import NIVEL0, origen_mapa
        cu = {"tam": 100, "escala": 1, "offset_x": 30, "offset_y": 0, "detectada": True}
        d = self.modulo().escena({"archivo": "m.webp", "nombre": "Cripta", "ancho": 1000, "alto": 800, "cuadricula": cu}, "modules/x/assets")
        n = d["levels"][0]; self.assertEqual((n["background"]["src"], n["_id"], d["initialLevel"], n["_key"]), (d["background"]["src"], NIVEL0, NIVEL0, f"!scenes.levels!{d['_id']}.{NIVEL0}"))
        # Foundry pone la escena en margen − desplazamiento: ahí tiene que caer también el origen de pines y muros
        self.assertEqual((d["shiftX"], d["background"]["offsetX"]), (30, 30)); self.assertEqual(origen_mapa(d, cu)[0], 100 - 30); self.assertEqual((origen_mapa(d, cu)[0] + 30) % 100, 0)

    def test_visibilidad(self):
        from m2f.foundry import visibilidad
        self.assertEqual([visibilidad(p, "actores", x) for p, x in (({}, None), ({"visibilidad": {"actores": "visible"}}, {}), ({"visibilidad": {"actores": "visible"}}, {"ver": "oculto"}), ({}, {"ver": "nada"}))], ["oculto", "visible", "oculto", "oculto"])
        pg = [{"nombre": "A", "html": ""}, {"nombre": "B", "html": "", "ver": "visible"}]; d = self.modulo().diario("D", pg)
        self.assertEqual((d["ownership"]["default"], [x["ownership"]["default"] for x in d["pages"]]), (1, [0, 2]))      # se ve la página elegida y ninguna más
        d = self.modulo().diario("D", [{"nombre": "A", "html": ""}], ver="visible"); self.assertEqual((d["ownership"]["default"], d["pages"][0]["ownership"]["default"]), (2, -1))

    def test_mundo_y_portada(self):
        from PIL import Image
        from m2f import mundo
        import pymupdf
        with tempfile.TemporaryDirectory() as t:
            M = self.modulo(); mod = os.path.join(t, "marca-prueba"); os.makedirs(os.path.join(t, "assets"))
            M.escena({"archivo": "a.webp", "nombre": "Aldea", "ancho": 500, "alto": 500}, "modules/marca-prueba/assets"); M.escena_portada("modules/marca-prueba/assets/portada.webp", 2400, 3400, "#112233")
            m = M.escribir(mod, None); d, _ = mundo.crear(mod, m, {"titulo": "Prueba", "diario": []}, compilar_datos=False, progreso=lambda *a: None)
            es = [json.load(open(os.path.join(d, "src", "data", "scenes", f), encoding="utf-8")) for f in os.listdir(os.path.join(d, "src", "data", "scenes"))]
            self.assertEqual([(e["name"], e["ownership"]["default"]) for e in es if e["active"]], [("Prueba", 2)]); self.assertEqual(len(es), 2)
            self.assertFalse(os.path.exists(os.path.join(d, "src", "data", "users")))      # Foundry crea el Gamemaster sin contraseña
            pdf = os.path.join(t, "a.pdf"); x = pymupdf.open(); p = x.new_page(width=400, height=560); p.draw_rect((40, 60, 300, 300), fill=(.8, .1, .1)); p.draw_circle((250, 420), 90, fill=(0, 0, .5)); x.save(pdf)
            pix = p.get_pixmap(dpi=40); Image.frombytes("RGB", (pix.width, pix.height), pix.samples).save(os.path.join(t, "assets", "mini.webp"))
            for elegida in (None, "mini.webp"):
                mundo.portada(t, {"fuente": pdf, "portada": elegida}, os.path.join(t, "assets")); self.assertEqual(Image.open(os.path.join(t, "assets", "portada.webp")).height, mundo.LADO_PORTADA)
            Image.new("RGB", (300, 100), "red").save(os.path.join(t, "assets", "otra.webp")); mundo.portada(t, {"fuente": pdf, "portada": "otra.webp"}, os.path.join(t, "assets")); self.assertEqual(Image.open(os.path.join(t, "assets", "portada.webp")).size, (1200, 400))      # una imagen pequeña se amplía, como mucho, cuatro veces

    def test_instalar_mundo_y_nombres(self):
        from m2f import mundo
        from m2f.foundry import empaquetar, nombre_zip, slug
        import zipfile
        self.assertEqual(slug("El túmulo perdido de Azgoz el testarudo y los cuatro reyes", 30), "el-tumulo-perdido-de-azgoz-el"); self.assertEqual(slug("x" * 60), "x" * 48)
        with tempfile.TemporaryDirectory() as t:
            hecho = os.path.join(t, "hecho", "marca-x"); os.makedirs(hecho); data = os.path.join(t, "Data"); w = os.path.join(data, "worlds"); os.makedirs(w)
            json.dump({"id": "marca-x", "title": "El túmulo perdido"}, open(os.path.join(hecho, "world.json"), "w"))
            z = nombre_zip(hecho); self.assertEqual(os.path.basename(z), "el-tumulo-perdido-mundo.zip")
            empaquetar(hecho, z, mundo.LEEME.format(titulo="X", id="marca-x", sistema="1")); self.assertEqual(sorted(zipfile.ZipFile(z).namelist()), ["LEEME.txt", "marca-x/world.json"])
            # las copias no se quedan en «worlds», donde Foundry las rechaza
            os.makedirs(os.path.join(w, "marca-x-copia-20260101-101010")); os.makedirs(os.path.join(w, "otro-copia-20260101-101010")); mundo.instalar(hecho, data); mundo.instalar(hecho, data)
            self.assertEqual(sorted(os.listdir(w)), ["marca-x", "otro-copia-20260101-101010"]); self.assertEqual(len(os.listdir(os.path.join(data, "marca2foundry-copias"))), 2)
            self.assertIn("no está el sistema", mundo.aviso_sistema(w)); os.makedirs(os.path.join(data, "systems", "marca-del-este"))
            for v, mal in (("0.15.9", True), ("0.15.175", False), ("1.0.0", False)):
                json.dump({"version": v}, open(os.path.join(data, "systems", "marca-del-este", "system.json"), "w")); self.assertEqual(bool(mundo.aviso_sistema(data)), mal)

    def test_construir_mundo_y_ambos(self):
        from m2f import construir
        if not os.path.isdir(os.path.join(construir.RAIZ, "node_modules")):
            self.skipTest("sin la CLI de Foundry")
        import zipfile
        with tempfile.TemporaryDirectory() as t:
            json.dump({"titulo": "Prueba", "id_modulo": "marca-prueba", "juego": "aventuras", "actores": [], "objetos": [], "tablas": [], "tablas_html": {}, "claves_zona": [], "tesoros": [], "imagenes": [],
                       "diario": [{"nombre": "A", "uid": "pa", "bloques": [{"t": "p", "html": "fin"}]}]}, open(os.path.join(t, "proyecto.json"), "w"))
            for crear, sale in (("modulo", "prueba-modulo.zip"), ("mundo", "prueba-mundo.zip"), ("ambos", "prueba-modulo-y-mundo.zip")):
                z = construir.construir(t, crear=crear, biblioteca=False, progreso=lambda *a, **k: None)[1]; self.assertEqual(os.path.basename(z), sale)
            self.assertEqual(zipfile.ZipFile(z).namelist(), ["prueba-modulo.zip", "prueba-mundo.zip"])

    def test_enlaces_de_la_aventura_y_minimo(self):
        from m2f import mundo
        M = self.modulo(); M.tabla({"nombre": "Encuentros", "dado": "1d1", "filas": [{"rango": [1, 1], "texto": "orco", "enlace": f"Compendium.{M.id}.actores.Actor.abcdefghijklmnop"}]}, lambda t: (None, None))
        M.aventura(None, "x"); e = lambda d: d["results"][0]["documentUuid"]  # noqa: E731
        self.assertEqual(e(M.docs["aventura"][0]["tables"][0]), "Actor.abcdefghijklmnop"); self.assertTrue(e(M.docs["tablas"][0]).startswith("Compendium."))      # el compendio sigue enlazando consigo mismo
        with tempfile.TemporaryDirectory() as t:
            self.assertEqual(M.escribir(os.path.join(t, "m"), None)["relationships"]["systems"][0]["compatibility"]["minimum"], mundo.SISTEMA_MINIMO)

    def test_tablas_que_no_son_para_tirar(self):
        f = lambda *r: [{"rango": list(x), "texto": "a"} for x in r]  # noqa: E731
        pr = {"titulo": "x", "id_modulo": "x", "actores": [], "objetos": [], "imagenes": [], "diario": [], "tablas": [{"nombre": "Tabla de combate", "dado": "1d10", "filas": f((9, 9), (10, 10))},
              {"nombre": "Cara o cruz", "dado": "1d2", "filas": f((1, 1), (2, 2))}, {"nombre": "Encuentros: ⟦tabla:4⟧", "dado": "1d6", "filas": f((1, 1), (2, 2), (3, 3))}]}
        validar.validar(pr, "."); self.assertEqual([(t["nombre"], t["incluir"]) for t in pr["tablas"]], [("Tabla de combate", False), ("Cara o cruz", True), ("Encuentros", True)])

    def test_escala_de_mapas(self):
        from PIL import Image, ImageDraw
        from m2f.imagenes import datos_cuadricula, reescalar, SIN_CUADRICULA
        liso = datos_cuadricula(Image.new("RGB", (600, 900), "white"), .8); self.assertEqual((liso["detectada"], round(900 * liso["escala"] / 100)), (False, 32))
        iso = Image.new("RGB", (3600, 3600), "white"); d = ImageDraw.Draw(iso)
        for k in range(-3600, 7200, 184):      # rombos de 80 px de ancho, con el trazo suavizado al reducir
            d.line((0, k, 3600, k + 2080), fill="black", width=9); d.line((0, k, 3600, k - 2080), fill="black", width=9)
        iso = iso.resize((900, 900))
        self.assertAlmostEqual(900 * datos_cuadricula(iso)["escala"] / 100, 900 / 80, delta=2)
        trama = Image.effect_noise((800, 800), 10).convert("RGB")      # ruido: sin casillas inventadas
        self.assertFalse(datos_cuadricula(trama)["detectada"])
        with tempfile.TemporaryDirectory() as t:
            Image.new("RGB", (600, 900), "white").save(os.path.join(t, "m.png"))
            im = {"archivo": "m.png", "tipo": "mapa", "cuadricula": dict(SIN_CUADRICULA)}; reescalar(t, im); self.assertGreater(im["cuadricula"]["escala"], 3)
            suyo = {"archivo": "m.png", "tipo": "mapa", "cuadricula": {**SIN_CUADRICULA, "escala": 2}}; reescalar(t, suyo); self.assertEqual(suyo["cuadricula"]["escala"], 2)

    def test_unir_imagenes(self):
        from PIL import Image
        from m2f import laminas
        with tempfile.TemporaryDirectory() as t:
            Image.new("RGB", (200, 100), "red").save(os.path.join(t, "a.png")); Image.new("RGB", (100, 200), "blue").save(os.path.join(t, "b.png"))
            p = [{"archivo": "a.png", "x": 5, "y": 5, "ancho": 100, "alto": 50, "giro": 0}, {"archivo": "b.png", "x": 105, "y": 5, "ancho": 100, "alto": 50, "giro": 90}]
            d = laminas.unir(t, p); self.assertEqual((d["ancho"], d["alto"]), (400, 100)); im = Image.open(os.path.join(t, d["archivo"])).convert("RGB")
            self.assertGreater(im.getpixel((190, 50))[0], 200); self.assertGreater(im.getpixel((210, 50))[2], 200)
            for mal in (p[:1], [p[0], {**p[1], "archivo": "../x"}], [p[0], {**p[1], "ancho": 0}], [p[0], {**p[1], "giro": 45}], [p[0], {**p[1], "x": float("nan")}]):
                self.assertRaises(ValueError, laminas.unir, t, mal)


class Laminas(unittest.TestCase):
    """Cuadrícula, muros y edición de imágenes sobre un mapa dibujado aquí mismo."""
    def setUp(self):
        from PIL import Image, ImageDraw
        self.t = tempfile.TemporaryDirectory(); self.a = self.t.name
        im = Image.new("RGB", (640, 480), "white"); d = ImageDraw.Draw(im)
        for x in range(13, 640, 40):
            d.line((x, 0, x, 480), fill=(120, 120, 120))
        for y in range(7, 480, 40):
            d.line((0, y, 640, y), fill=(120, 120, 120))
        for r in ((93, 87, 293, 91), (93, 87, 97, 287), (93, 285, 173, 289), (213, 285, 293, 289), (291, 87, 295, 287)):   # sala con un hueco abajo
            d.rectangle(r, fill="black")
        im.save(os.path.join(self.a, "m.webp"), "WEBP", lossless=True)

    def tearDown(self):
        self.t.cleanup()

    def test_cuadricula(self):
        from m2f import laminas
        c = laminas.cuadricula(self.a, "m.webp")
        self.assertTrue(c["detectada"])
        self.assertAlmostEqual(c["casilla_px"], 40, delta=.1)
        self.assertAlmostEqual(c["offset_x"], 13.5, delta=1); self.assertAlmostEqual(c["offset_y"], 7.5, delta=1)

    def test_muros(self):
        from m2f import laminas
        m = laminas.muros(self.a, "m.webp", casilla=40, ox=13.5, oy=7.5)["muros"]
        self.assertEqual(len(m), 5)                                                      # cuatro lados, el de abajo partido por el hueco
        self.assertAlmostEqual(sum(abs(x2 - x1) * 640 + abs(y2 - y1) * 480 for x1, y1, x2, y2 in m), 760, delta=8)
        self.assertGreater(len(laminas.muros(self.a, "m.webp")["muros"]), 7)             # por el contorno: las dos caras

    def test_editar(self):
        from m2f import laminas
        r = laminas.editar(self.a, "m.webp", giro=90, recorte=[0, 0, .5, .25])
        self.assertEqual((r["ancho"], r["alto"]), (240, 160))
        self.assertTrue(os.path.exists(os.path.join(self.a, r["min"])))
        with self.assertRaises(ValueError):
            laminas.editar(self.a, "../../etc/passwd")
        with self.assertRaises(ValueError):
            laminas.subir(self.a, b"no soy una imagen", "x.png")


class EscenasYDiario(unittest.TestCase):
    def test_construir_con_muros_luces_y_enlaces(self):
        from PIL import Image
        from m2f import construir
        with tempfile.TemporaryDirectory() as t:
            os.makedirs(os.path.join(t, "assets"))
            Image.new("RGB", (400, 200), "white").save(os.path.join(t, "assets", "m.webp"))
            pr = {"titulo": "Prueba", "id_modulo": "marca-prueba", "juego": "aventuras", "actores": [], "objetos": [], "tablas_html": {}, "claves_zona": [], "tesoros": [],
                  "tablas": [{"nombre": "Rumores", "dado": "1d2", "filas": [{"rango": [1, 1], "texto": "a", "vinculo": "-"}, {"rango": [2, 2], "texto": "b"}]}],
                  "imagenes": [{"archivo": "m.webp", "ancho": 400, "alto": 200, "tipo": "mapa", "nombre": "Cripta", "pag": None, "escena": {"diario": "pb", "padding": 0},
                                "cuadricula": {"tam": 100, "escala": 5, "detectada": True, "casilla_px": 20, "offset_x": 0, "offset_y": 0},
                                "muros": [{"x1": 0, "y1": .5, "x2": .5, "y2": .5}, {"x1": .5, "y1": .5, "x2": .55, "y2": .5, "tipo": "puerta", "estado": "cerrojo"}, {"x1": .1, "y1": .1, "x2": .1, "y2": .1}],
                                "luces": [{"x": .5, "y": .5, "radio": 9, "brillante": 4.5, "color": "#ff9329", "animacion": "torch"}],
                                "zonas": [{"clave": "1", "x": .1, "y": .1, "pagina": "pb", "manual": True}]}],
                  "diario": [{"nombre": "A", "uid": "pa", "bloques": [{"t": "p", "html": 'Ve a <a data-ref="p:pb">la B</a>, <a data-ref="m:0">el mapa</a> y <a data-ref="a:7">nadie</a>.'},
                                                                      {"t": "cuadro", "filas": [["x", "y"], ["1", "2"]]}, {"t": "nota", "html": "secreto"}]},
                             {"nombre": "B", "uid": "pb", "nivel": 2, "bloques": [{"t": "p", "html": "fin"}]}]}
            json.dump(pr, open(os.path.join(t, "proyecto.json"), "w"))
            d, _ = construir.construir(t, compilar_packs=False, zip_final=False, progreso=lambda *a, **k: None, biblioteca=False)
            lee = lambda p: [json.load(open(os.path.join(d, "src", "packs", p, f))) for f in os.listdir(os.path.join(d, "src", "packs", p)) if ".carpeta" not in f]  # noqa: E731
            esc = lee("escenas")[0]; dia = next(x for x in lee("diarios") if x["name"] == "Prueba"); pag = {p["name"]: p for p in dia["pages"]}
            for p in ("escenas", "diarios", "tablas"):      # todo cuelga de la carpeta de la aventura
                fs = {x["_id"]: x for f in os.listdir(os.path.join(d, "src", "packs", p)) if ".carpeta" in f for x in [json.load(open(os.path.join(d, "src", "packs", p, f)))]}
                self.assertEqual([x["name"] for x in fs.values() if not x["folder"]], ["Prueba"]); self.assertTrue(all(x["folder"] in fs for x in lee(p)))
            self.assertEqual([w["c"] for w in esc["walls"]], [[0, 500, 1000, 500], [1000, 500, 1100, 500]])
            self.assertEqual((esc["walls"][1]["door"], esc["walls"][1]["ds"]), (1, 2))
            self.assertEqual((esc["lights"][0]["x"], esc["lights"][0]["config"]["dim"]), (1000, 9))
            self.assertEqual(esc["journalEntryPage"], pag["B"]["_id"]); self.assertEqual(esc["notes"][0]["pageId"], pag["B"]["_id"])
            h = pag["A"]["text"]["content"]
            self.assertIn(f"JournalEntryPage.{pag['B']['_id']}]{{la B}}", h); self.assertIn(f"Scene.{esc['_id']}]{{el mapa}}", h); self.assertIn("y nadie.", h)
            self.assertIn("<th>x</th>", h); self.assertIn('class="secret"', h); self.assertEqual(pag["B"]["title"]["level"], 2)

    def test_validar_conserva_el_enlace_de_las_tablas(self):
        pr = {"titulo": "x", "id_modulo": "x", "actores": [], "objetos": [], "imagenes": [], "diario": [], "tablas": [{"nombre": "T", "dado": "1d1", "filas": [{"rango": [1, 1], "texto": "a", "vinculo": "a:3"}]}]}
        validar.validar(pr, ".")
        self.assertEqual(pr["tablas"][0]["filas"][0]["vinculo"], "a:3")
