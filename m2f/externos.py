"""Programas externos (Tesseract, Node): primero los que vienen empaquetados en «vendor/» (ejecutables para Windows/macOS), luego los del sistema."""
import os, shutil, subprocess, sys

BASE = getattr(sys, "_MEIPASS", os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def binario(nombre):
    exe = nombre + (".exe" if os.name == "nt" else "")
    for c in (os.path.join(BASE, "vendor", nombre, exe), os.path.join(BASE, "vendor", nombre, "bin", exe)):
        if os.path.isfile(c):
            if nombre == "tesseract":
                td = os.path.join(os.path.dirname(c), "tessdata")
                if not os.path.isdir(td):
                    td = os.path.join(os.path.dirname(os.path.dirname(c)), "share", "tessdata")
                if os.path.isdir(td):
                    os.environ.setdefault("TESSDATA_PREFIX", td)
            return c
    return shutil.which(nombre)


def ejecutar(orden, **k):
    """`subprocess.run` que recoge la salida como texto. En Windows, con su propia consola oculta: no parpadean ventanas negras, y Node se cae
    («Assertion failed: process_title») si hereda una consola sin título."""
    return subprocess.run(orden, **{"capture_output": True, "text": True, "encoding": "utf-8", "errors": "replace",
                                    "creationflags": getattr(subprocess, "CREATE_NO_WINDOW", 0), **k})
