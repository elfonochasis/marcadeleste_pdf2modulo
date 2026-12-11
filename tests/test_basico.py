"""Pruebas de regresión de los analizadores (sin PDF). Ejecuta: python3 -m unittest discover tests"""
import json, os, sys, tempfile, unittest
RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RAIZ)
from m2f import fichas, tablas, objetos, validar
from m2f.estructura import Parrafo

from m2f.sistema import cargar_referencia
REF = cargar_referencia()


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
