# Ejecutables para Windows y macOS

Los ejecutables se generan con PyInstaller y llevan dentro Python, todas las librerías, la referencia del sistema y la CLI de Foundry.

## Automático (GitHub Actions)

Sube el proyecto a un repositorio de GitHub y crea una etiqueta (`git tag v1.2.0 && git push --tags`) o lanza a mano el flujo
**«Ejecutables»** (pestaña *Actions*). El flujo `.github/workflows/ejecutables.yml` compila en Windows y macOS y deja los zip como artefactos
(y, si es una etiqueta, en una *Release*):

- **Windows**: `marca2foundry-windows.zip` con Node.js y Tesseract (con español) incluidos. No hay que instalar nada.
- **macOS**: `marca2foundry-macos.zip` con Node.js incluido. Tesseract hay que instalarlo aparte (`brew install tesseract tesseract-lang`),
  porque sus librerías no se pueden empaquetar de forma fiable; sin él todo funciona salvo los PDF escaneados y los pines de los mapas.

## En tu equipo

En Windows, doble clic en `compilar-windows.bat` (raíz del proyecto), que llama a `empaquetado/compilar-windows.ps1` y hace todos los pasos.
En macOS y Linux, a mano. Está explicado en el [README principal](../README.md#compilar-el-proyecto).

El flujo `.github/workflows/script-windows.yml` ejecuta ese script en un Windows limpio cada vez que cambia.
