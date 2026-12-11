#!/usr/bin/env python3
"""Genera data/referencia.json (la que viaja con la herramienta) a partir de un clon del sistema.
Uso: python3 herramientas/generar_referencia.py <ruta al repo del sistema>
Para el uso normal no hace falta: «marca2foundry.py actualizar» descarga el sistema y regenera la referencia del usuario."""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from m2f.sistema import generar_referencia, REF_PAQUETE
generar_referencia(sys.argv[1], REF_PAQUETE)
