# Ejecutables para Windows y macOS

Los ejecutables se generan con PyInstaller y llevan dentro Python, todas las librerías, la referencia del sistema y la CLI de Foundry.

## Automático (GitHub Actions)

Sube el proyecto a un repositorio de GitHub y crea una etiqueta (`git tag v1.2.0 && git push --tags`) o lanza a mano el flujo
**«Ejecutables»** (pestaña *Actions*). El flujo `.github/workflows/ejecutables.yml` compila en Windows y macOS y deja los zip como artefactos
(y, si es una etiqueta, en una *Release*):

- **Windows**: `marca2foundry-windows.zip` con Node.js y Tesseract (con español) incluidos. No hay que instalar nada.
- **macOS**: `marca2foundry-macos.zip` con Node.js incluido. Tesseract hay que instalarlo aparte (`brew install tesseract tesseract-lang`),
  porque sus librerías no se pueden empaquetar de forma fiable; sin él todo funciona salvo los PDF escaneados y los pines de los mapas.

## A mano

```bash
pip install pyinstaller -r requirements.txt
npm install                     # CLI de Foundry
# opcional: copia Node y Tesseract portables en vendor/node y vendor/tesseract
pyinstaller --noconfirm empaquetado/marca2foundry.spec
# → dist/marca2foundry/  (ejecuta marca2foundry o marca2foundry.exe; sin argumentos abre la interfaz)
```

En macOS, la primera vez el sistema puede bloquear el ejecutable por no estar firmado: clic derecho → *Abrir*.
