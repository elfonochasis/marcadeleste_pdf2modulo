# -*- mode: python ; coding: utf-8 -*-
# PyInstaller: genera un ejecutable (carpeta) con Python, las librerías, la CLI de Foundry y, si existen,
# Node y Tesseract en vendor/. Uso: pyinstaller empaquetado/marca2foundry.spec  (desde la raíz del proyecto)
import os
RAIZ = os.path.abspath(os.path.join(SPECPATH, ".."))
datos = [(os.path.join(RAIZ, "data"), "data"), (os.path.join(RAIZ, "compilar.mjs"), "."), (os.path.join(RAIZ, "package.json"), ".")]
for extra in ("node_modules", "vendor"):
    if os.path.isdir(os.path.join(RAIZ, extra)):
        datos.append((os.path.join(RAIZ, extra), extra))
a = Analysis([os.path.join(RAIZ, "marca2foundry.py")], pathex=[RAIZ], datas=datos,
             hiddenimports=["m2f." + m[:-3] for m in os.listdir(os.path.join(RAIZ, "m2f")) if m.endswith(".py")] + ["scipy.ndimage", "numpy", "onnxruntime"],      # onnxruntime: el OCR incluido (m2f/ocr.py); si no está instalado, PyInstaller solo avisa
             excludes=["tkinter", "matplotlib", "pandas", "IPython", "pytest"])
pyz = PYZ(a.pure)
exe = EXE(pyz, a.scripts, [], exclude_binaries=True, name="marca2foundry", console=True, icon=None)
coll = COLLECT(exe, a.binaries, a.datas, name="marca2foundry")
app = None
