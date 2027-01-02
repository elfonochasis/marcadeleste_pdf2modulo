[![ko-fi](https://ko-fi.com/img/githubbutton_sm.svg)](https://ko-fi.com/B0B83H7BQ)

# marca2foundry

[![Última versión](https://img.shields.io/github/v/release/elfonochasis/marcadeleste_pdf2modulo?label=versi%C3%B3n)](https://github.com/elfonochasis/marcadeleste_pdf2modulo/releases/latest)
![Foundry v13–v14](https://img.shields.io/badge/Foundry-v13%20%E2%80%93%20v14-orange)
[![Descargas](https://img.shields.io/github/downloads/elfonochasis/marcadeleste_pdf2modulo/total?label=descargas)](https://github.com/elfonochasis/marcadeleste_pdf2modulo/releases)

Convierte una aventura en PDF de **Aventuras en la Marca del Este** o **Crónicas de la Marca** (las del [Codex de la Marca](https://codexdelamarca.com/))
en un **módulo de Foundry VTT** (versión 14, compatible con la 13) para el sistema [La Marca del Este](https://github.com/elfonochasis/foundryvtt_marcadeleste).

El módulo trae estos compendios:

| Compendio | Contenido |
|---|---|
| **Aventura (importar todo)** | Un documento *Aventura*: un clic en «Importar» y lo crea todo en el mundo, con carpetas. Los enlaces del diario llevan a las fichas, objetos, tablas y mapas importados. |
| **Diarios** | El texto del módulo, una página por capítulo, con el texto para leer en voz alta destacado, las tablas, las ilustraciones y enlaces a los PNJ, criaturas, objetos, tablas y mapas. Un segundo diario reúne las ilustraciones y mapas para enseñarlos a los jugadores. |
| **PNJ y criaturas** | Una ficha `npc` del sistema por cada bloque de estadísticas (CA, DG, PG, BA, movimiento, ataques con su daño y sus efectos añadidos (veneno, parálisis…), salvaciones según clase y nivel, moral, tesoro, alineamiento, PX). Los PNJ llevan su equipo, sus características y sus conjuros enlazados al compendio del sistema. |
| **Objetos** | Armas y armaduras mágicas (`espada larga +2` → copia de la *Espada larga* del sistema con +2), objetos mágicos del compendio del sistema (*Bastón de Luz*, *Anillo de Protección +1*…) y pociones, pergaminos, varitas… que se citan en el texto. |
| **Tablas aleatorias** | Rumores, encuentros aleatorios, ofertas… Las tablas de varias columnas se separan en una tabla por columna. Los resultados que nombran una criatura del módulo o del bestiario del sistema se enlazan con su ficha. |
| **Escenas y mapas** | Una escena por cada mapa detectado. Si el plano tiene cuadrícula dibujada, se escala para que la casilla mida 100 px; en los isométricos se mide la baldosa y en los demás se estima, para que fichas y pines guarden proporción con las salas. Lleva **pines de zona** (las notas «3. Almacén…» que abren el diario en ese apartado) y los **tokens de los encuentros** ya colocados y ocultos. |
| **Para el narrador** | Un diario con lo que hay que revisar a mano (tablas incompletas, imágenes dudosas, pines por confirmar, PX estimados…), los encuentros por zona y qué criaturas, objetos y conjuros son **nuevos** frente a los compendios del sistema. |

En cada compendio, y en el mundo al importar, todo cuelga de **una carpeta con el nombre de la aventura**: con varias en el mismo mundo no se mezclan.

## Interfaz gráfica

```bash
python3 marca2foundry.py            # (o doble clic en el ejecutable)
```

Se abre una página en el navegador, con cinco secciones: **Proyectos**, **Códex**, **Competición**, **Biblioteca** y **Ajustes**. Todo ocurre en tu ordenador:
la página solo escucha en `127.0.0.1` y rechaza las órdenes que lleguen de otras webs. Tiene tema claro y oscuro.

- **Convertir**: suelta uno o varios PDF en cualquier parte de la página. Se hacen de uno en uno; cada trabajo muestra su progreso, se puede
  **cancelar** y sigue en marcha aunque recargues la página. Si ya hay un proyecto con ese nombre, pregunta antes de rehacerlo.
- **Elegir páginas**: marca esa casilla antes de soltar un manual o un recopilatorio y escoge en las miniaturas (o escribiendo `12-40, 45`) qué páginas son la
  aventura. Las demás se quedan fuera y cada página conserva su número.
- **Varias aventuras en un PDF**: si parece traer más de una, se muestra cada una con su título y sus páginas para corregirlas, quitar las que no quieras o
  añadir otra. Sale un proyecto por cada una. También puedes convertir el PDF entero. Se detectan por sus portadas e introducciones, así que
  un PDF escaneado sin texto no se separa solo: usa «Elegir páginas» y «Añadir otra aventura».
- **Proyectos**: cada aventura con su portada y su estado (sin construir, **cambios sin construir**, módulo listo). **Editar** y **Construir** están
  a la vista; en «…» están crear un mundo, instalar, descargar, actualizar los enlaces, **reprocesar conservando tus cambios**, **volver a extraer desde cero**, abrir la carpeta y la papelera.
  Al volver a extraer desde cero, lo que hiciste en el editor queda en `proyecto-anterior.json`.
- **Varias a la vez**: marca las casillas de las portadas para construir, instalar o borrar varios proyectos.
- **Papelera**: lo borrado se puede deshacer al momento o restaurar después.
- **Instalar en Foundry** usa la carpeta `Data` que encuentre o la que indiques, que se recuerda (se cambia en Ajustes).

Los proyectos se guardan en `~/marca2foundry-proyectos` (cámbialo con `interfaz --carpeta`). Si vuelves a abrir el programa con la interfaz ya
abierta, se va a la que hay. Para cerrarlo del todo: Ajustes, **Cerrar marca2foundry**.

### Códex de la Marca

La sección **Códex** muestra todas las aventuras publicadas en [codexdelamarca.com](https://codexdelamarca.com/allposts/)
con su portada, línea, si es oficial o de la comunidad, niveles, número de jugadores, sesiones, autoría, fecha y resumen, y un aviso de las
**nuevas** desde la última vez que entraste (también en la barra lateral). Se puede buscar y filtrar por línea, oficiales o de la comunidad, nivel
y **estado**: sin convertir, **ya convertidas** (las que tienes entre tus proyectos), nuevas o descargadas.

- **Descargar y convertir** descarga la aventura (de la web del Códex o, si no responde, de su réplica en GitHub), la descomprime si es un .zip
  o un .rar, elige el PDF del módulo (los mapas, hojas de personaje y demás PDF del paquete van a la carpeta `extras` del proyecto) y la convierte,
  con el progreso arriba. Elige antes si la quieres **para Aventuras, Crónicas o los dos**. Al terminar aparece **Editar**.
- **Descargar sin convertir** (en «…») la deja en `~/.marca2foundry/codex/descargas` (**Descargas** abre la carpeta).
- Las de la *Marca Estelar* (otro sistema) no se convierten; las que tienen descarga externa abren su enlace.
- El catálogo se lee del código fuente de la web (GitHub) y se guarda unas horas; **Actualizar catálogo** lo vuelve a leer.
- Para los **.rar** hace falta 7-Zip, unrar o bsdtar: Windows 10+ y macOS ya traen bsdtar (`tar`); en Linux, instala `libarchive-tools` o `7zip`.

En la línea de órdenes: `marca2foundry.py codex [texto]` lista y busca, `codex --descargar <slug>` descarga y `codex --convertir <slug> [--para …]` convierte.

### Competición: fichas para la Liga de la Marca

La sección **Competición** convierte una aventura en una **Ficha de Liga**, según el reglamento de juego organizado (v0.3) y su guía de conversión.
Es un flujo aparte: no crea proyectos ni módulos de Foundry, y sus archivos viven en `.competicion`, dentro de la carpeta de proyectos.

Se puede partir de un **PDF** (con el botón o soltándolo en la página), de una aventura del **Códex** (en su menú «…») o de un **proyecto** ya convertido,
que conserva lo corregido en el editor. Se elige la rama (Clásica o Crónicas) y el rango, o se deja que lo deduzca de los niveles de la aventura.

La herramienta prepara un borrador: inventario de criaturas y tesoros, encuentros clave con sus 20 PG y las cuatro dificultades, 10 lotes ajustados al
presupuesto, hitos de partida, criterios fijados con las tiradas de reacción ya hechas, cinco pregenerados y la lista de **ambigüedades** del texto
(probabilidades, libertad del Narrador, enemigos demasiado fuertes, pagos, recursos sin límite…). Todo lo propuesto queda **marcado hasta que alguien lo
revisa**.

Para proponer, primero **lee la aventura por apartados**: separa lo que se juega del trasfondo, las reglas, los listados de PNJ y los personajes de ejemplo;
distingue enemigos de aliados y los que hablan de los que no (un limo o una bestia no negocian); si faltan encuentros, los busca entre las criaturas que el texto cita sin ficha y en las trampas; estima la dificultad de cada grupo frente a los héroes de diseño (número y dados de golpe), y busca en el texto lo que se
pide a los héroes (rescatar, recuperar, impedir…). Si hay tabla de encuentros errantes, la tira y deja la secuencia fija. Con eso elige los encuentros que más pesan, repartidos por la aventura, el antagonista y los hitos. Si la
aventura no dice su nivel, propone el rango en el que mejor encajan sus enemigos. Son estimaciones: no puntúan y se pueden cambiar todas.

El editor tiene una pantalla por paso: Resumen, Revisión guiada, Datos, Alcance, Criaturas, Ambigüedades, Hitos, Encuentros, Tesoro, Criterios, Pregenerados, En la mesa, Parámetros y Documento.
Guarda solo, deshace (Ctrl+Z), abre al lado la página del PDF que se cita y comprueba las reglas a cada cambio: sumas de PG, presupuesto de oro y PX,
número de encuentros y lotes, letalidad declarada, hitos escritos como métodos…

- **Revisión guiada**: todo lo propuesto de uno en uno, con la página del PDF al lado. Corriges, **Ctrl+Intro** y al siguiente.
- **Alcance**: qué apartados se juegan y cuánto se tarda. Puedes quitar los que no quieras y volver a proponer solo con el resto, o **dividir una aventura
  larga en capítulos** de la duración elegida: se crea una ficha por capítulo, cada una con sus encuentros, lotes y hitos.
- **Hitos**: debajo salen los objetivos que plantea el texto, con su frase y su página, para usarlos en cualquier hito.
- **Versiones** (en Documento): **Publicar** guarda una copia fija con su número, la fecha y lo que ha cambiado, que también sale en la guía. Se pueden
  descargar los documentos de cualquier versión o volver a ella.

**Documentos.** Siguen la maqueta de las aventuras de la Marca (portada con banda, titulares unciales, Garamond a dos columnas y fichas de criatura compactas):

| Documento | Para qué |
|---|---|
| **Guía del máster** | Todo lo decidido, con casillas para marcar hitos, encuentros y lotes. También en Word. |
| **Informe de mesa** | Lo que pide el apartado 10.1. Al rellenarlo calcula Puntos de Desafío, dificultad, votación, puntuación, PX y oro de cada jugador. |
| **Hojas de pregenerados** | Media página por héroe, sin secretos, para los jugadores. |
| **Hoja de Crónica** | Una por héroe, con los saldos sumados. |

Los PDF se **rellenan en el ordenador** con Chrome, Edge, Firefox o Acrobat. Los cálculos usan JavaScript del propio PDF: en un lector que no lo admita, los
totales se escriben a mano. La portada lleva un mapa dibujado a partir del título, o la imagen que elijas. El JSON para la web sigue el apartado 14.2, más
`rutaPrincipal` en cada lote. Se citan páginas y no se copia el texto de la aventura. Mientras quede algo sin revisar o se incumpla una regla, la guía sale
como borrador.

**Parámetros.** El botón **Parámetros** de la sección fija los valores generales con los que nace cada ficha: oro y PX, Puntos de Gloria, número de hitos,
encuentros y lotes, dificultad, reglas de la liga, qué ambigüedades se buscan, textos que se proponen y aspecto de los documentos. Se guardan solos y se
pueden pasar a otra persona en un archivo. Cada ficha conserva los suyos, que se cambian en su pantalla **Parámetros**; desde ahí, **Rehacer la propuesta**
vuelve a preparar solo las partes que marques. Lo que se aparta del reglamento v0.3 se avisa en pantalla y se dice en la guía.

Fuentes incluidas: EB Garamond y Uncial Antiqua, con licencia SIL OFL 1.1 (`data/fuentes`).

**Actualizaciones** (en Ajustes):
- **Aplicación**: la versión instalada y la última publicada en GitHub (con sus novedades). **Actualizar la aplicación** la instala:
  con el ejecutable descarga el de la última *Release* para tu sistema y lo sustituye al cerrarse (se vuelve a abrir solo); con una copia de git
  hace `git pull`; con el código descargado, copia el nuevo encima (guarda una copia de la versión anterior en `~/.marca2foundry/copia-app-*.zip`)
  y actualiza las dependencias. Después la aplicación se reinicia y la página se recarga sola. Los proyectos, la caché del OCR y la referencia
  del sistema están en otras carpetas y no se tocan. En la línea de órdenes: `marca2foundry.py actualizar --app`.
- **Compendios del sistema**: la versión y el commit en uso y en GitHub, cuántas criaturas, conjuros, objetos y tablas tiene cada reglamento,
  **Actualizar compendios** (o *Volver a descargar*), qué cambió en la última actualización y **Revisar los enlaces de todos los proyectos**.

Hay **ejecutables para Windows y macOS** que no necesitan instalar Python: descárgalos de la página de
[*Releases*](https://github.com/elfonochasis/marcadeleste_pdf2modulo/releases) (en Windows llevan también Node y Tesseract; ver `empaquetado/README.md`).

Desde el código:

```bash
git clone https://github.com/elfonochasis/marcadeleste_pdf2modulo
cd marcadeleste_pdf2modulo
pip install -r requirements.txt
npm install
python3 marca2foundry.py
```

## Requisitos

- **Python 3.9+** con `pip install -r requirements.txt` (PyMuPDF, Pillow, numpy y scipy).
- **Node.js 18+** (para compilar los compendios con la CLI oficial de Foundry; la primera vez se instala sola con `npm install`).
- **Tesseract OCR** con el idioma español (`spa`) para los PDF escaneados o con el texto incrustado como imagen y para reconocer los mapas
  (Windows: instalador de UB Mannheim; macOS: `brew install tesseract tesseract-lang`; Linux: `apt install tesseract-ocr tesseract-ocr-spa`).
  **No es imprescindible**: el programa lleva su propio OCR (modelos PP-OCR en `data/`, con `onnxruntime`), que acierta lo mismo en el texto corriente pero tarda
  unas cuatro veces más y lee peor los títulos de letra decorativa. Si hay Tesseract, se usa Tesseract; se elige con `--motor-ocr`.

Para usar el programa sin instalar nada de esto, descarga el ejecutable de [Releases](https://github.com/elfonochasis/marcadeleste_pdf2modulo/releases) o compílalo tú.

## Compilar el proyecto

Compilar crea un programa que funciona solo, con Python, Node.js, la CLI de Foundry y Tesseract dentro.

### Windows: con doble clic

1. Descarga el proyecto (**Code → Download ZIP**) y **extráelo entero** en una carpeta de ruta corta, por ejemplo `C:\marca2foundry`. También vale `git clone`.
2. Haz doble clic en **`compilar-windows.bat`**. Si aparece el aviso «Windows protegió su PC», elige **Más información → Ejecutar de todas formas**.
3. Espera a que ponga «Terminado». Se abre la carpeta con el programa.

Hace falta Windows 10 u 11 de 64 bits, conexión a internet y unos 2 GB libres. No hay que instalar nada antes. El script:

1. comprueba el equipo;
2. descarga Python en `build\win`, sin instalarlo en el sistema;
3. instala ahí las librerías;
4. descarga Node.js y la CLI de Foundry;
5. copia Tesseract, con el español. Si no lo tienes, lo instala con `winget`, y Windows puede pedirte permiso;
6. pasa las pruebas;
7. crea el ejecutable;
8. lo comprueba y lo empaqueta.

| Resultado | Qué es |
|---|---|
| `dist\marca2foundry\marca2foundry.exe` | El programa. Necesita el resto de su carpeta: si lo mueves, mueve la carpeta entera. |
| `dist\marca2foundry-windows.zip` | Lo mismo en un .zip, para pasárselo a alguien. |

Las siguientes veces tarda menos, porque aprovecha lo descargado. Desde una consola admite opciones, que se pueden combinar:

```bat
compilar-windows.bat -SinOCR       :: sin Tesseract: no lee PDF escaneados ni los números de los mapas
compilar-windows.bat -SinPruebas   :: se salta las pruebas
compilar-windows.bat -Limpio       :: borra lo descargado y lo compilado, y empieza de cero
```

| Si pasa esto | Haz esto |
|---|---|
| «Faltan archivos del proyecto» | Has abierto el .bat desde dentro del .zip: extráelo antes. |
| «marca2foundry está abierto» | Ciérralo en Ajustes, **Cerrar marca2foundry**, y repite. |
| Falla una descarga | Repite. Si sigue igual, puede que un antivirus o la red bloqueen `nuget.org`, `nodejs.org`, `pypi.org`, `npmjs.org` o `github.com`. |
| Termina con el aviso «sin OCR» | Instala [Tesseract](https://github.com/UB-Mannheim/tesseract/wiki) a mano y repite. El programa funciona sin él, salvo con PDF escaneados y los números de los mapas. |
| El antivirus borra el .exe | Pasa a veces con ejecutables sin firmar: añade la carpeta `dist` a sus exclusiones. |

### macOS y Linux: a mano

Con Python 3.9+ y Node.js 18+ instalados, desde la carpeta del proyecto:

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install pyinstaller -r requirements.txt
npm install --omit=dev
python -m unittest discover -s tests                    # opcional
pyinstaller --noconfirm empaquetado/marca2foundry.spec  # → dist/marca2foundry/marca2foundry
```

El resultado usa el Node.js y el Tesseract del equipo. Para meterlos dentro, cópialos antes en `vendor/node/bin/` y `vendor/tesseract/`. En macOS, la
primera vez hay que abrirlo con clic derecho → **Abrir**, porque no está firmado.

### En GitHub, sin compilar en tu equipo

El flujo **Ejecutables** (pestaña *Actions*) compila las versiones de Windows y macOS. Se lanza a mano o al subir una etiqueta, y entonces las publica en *Releases*:

```bash
git tag v2.21.1 && git push origin v2.21.1
```

### Ejecutar sin compilar

```bash
pip install -r requirements.txt
npm install --omit=dev
python3 marca2foundry.py        # en Windows: py marca2foundry.py
```

## Uso

```bash
# Comprueba que está todo instalado (Python, Node, Tesseract…)
python3 marca2foundry.py diagnostico

# En un paso: PDF → módulo .zip (y, opcionalmente, instalado directamente en Foundry)
python3 marca2foundry.py convertir "B26 La arboleda de la bruja muerta.pdf" --instalar

# En dos pasos, para revisar antes de construir
python3 marca2foundry.py extraer aventura.pdf -o mi-aventura/ --abrir
#   → se abre revision.html: corrige y pulsa «Guardar proyecto.json»; pon el archivo descargado en mi-aventura/
python3 marca2foundry.py construir mi-aventura/

# Todos los PDF de una carpeta (sigue aunque alguno falle; deja salida/resumen.txt)
python3 marca2foundry.py lote pdfs/ -o salida/
```

Opciones:

| Opción | Para qué |
|---|---|
| `--juego cronicas` | Fichas para Crónicas (CA ascendente = 19 − CA, salvaciones físicas/mentales). |
| `--paginas 12-40,45` | Solo esas páginas del PDF. Con `--titulo "…"` se pone además el título. |
| `--separar` | Si el PDF trae varias aventuras, un proyecto (y un módulo) por cada una. |
| `--motor-ocr auto\|tesseract\|incluido` | Con qué se leen las páginas escaneadas. |
| `--ocr auto\|siempre\|nunca` | OCR de las páginas sin texto o con el texto como imagen (por defecto, `auto`). |
| `--sin-imagenes` | No extrae ilustraciones ni mapas (mucho más rápido). |
| `--instalar [RUTA]` | Copia el módulo a `Data/modules` de Foundry. Sin RUTA busca la carpeta de datos por defecto del sistema operativo. |
| `--abrir` | Abre `revision.html` al terminar la extracción. |
| `--forzar` | Vuelve a extraer aunque hayas editado `proyecto.json` (guarda una copia en `proyecto.json.bak`). |
| `--crear modulo\|mundo\|ambos`, `--mundo` | Qué crear: el módulo (por defecto), un **mundo** de Foundry con la aventura ya cargada, o los dos. |
| `--sin-biblioteca` | No añadir la aventura a la biblioteca de aventuras. |
| `--autor`, `--sin-compilar`, `-v` | Autor del módulo; dejar los compendios en JSON; ver las trazas de error completas. |

`revisar CARPETA` regenera y abre el informe de revisión de un proyecto.

### Instalar el módulo en Foundry

Con `--instalar` se copia solo. A mano: descomprime el `.zip` en la carpeta `Data/modules/` de Foundry (queda `Data/modules/marca-…/module.json`),
reinicia Foundry, activa el módulo en tu mundo del sistema La Marca del Este y abre el compendio **Aventura (importar todo)** → *Importar*.

### Crear un mundo con la aventura cargada

Con «Crear un mundo con la aventura» (en el menú «…» de cada proyecto), el selector **Crear** del editor o `--mundo`, se genera un mundo de Foundry listo para jugar, en la 14 y en la 13:
sistema La Marca del Este, el **nombre del mundo es el de la aventura**, la **descripción** es la escrita en el editor (o, si está vacía, el resumen
del Códex o el primer párrafo largo de la aventura) y la **imagen de fondo es la portada** (la elegida en el editor, la del Códex o la primera página
del PDF). Dentro están ya los PNJ, objetos, diarios, escenas (con sus notas y en la barra de navegación) y tablas, en sus carpetas y con los enlaces
entre ellos apuntando a los documentos del mundo; los enlaces a los compendios del sistema se conservan. Se entra como «Gamemaster»,
sin contraseña: lo crea Foundry al abrir el mundo por primera vez. (Los mundos hechos con la 2.5 o anterior pueden pedirla: con Foundry cerrado, borra la
carpeta `data/users` del mundo y vuelve a abrirlo).

El mundo se abre en una **escena con la portada**, que se puede quitar en el Resumen del editor. La portada sale del PDF
a su resolución real y, si es pequeña (muchas van a unos 1.200 px), se amplía hasta 4.096 px con una red neuronal incluida en el programa, sin conexión ni programas
aparte. Tarda uno o dos minutos la primera vez; después se guarda. En **Imágenes**, «Duplicar la resolución» hace lo mismo con cualquier otra.

**Foundry 14 y 13.** Las escenas llevan la imagen en los dos formatos: el nivel de escena que usa la 14 y el fondo de la 13. Los mundos nacen en el formato
de la 13, así que la 14 avisa la primera vez de que va a migrarlos: acepta. Un mundo ya migrado a la 14 no vuelve a abrirse en la 13.

Para instalarlo, «Instalar en Foundry», o a mano: descomprime el `…-mundo.zip` y copia la carpeta `marca-…` en `Data/worlds/`. Tiene que quedar
`Data/worlds/marca-…/world.json`; el .zip lleva un `LEEME.txt` con los pasos. Si Foundry no muestra el mundo o no lo abre, suele ser por esto:

- la carpeta ha quedado dentro de otra («Extraer todo» de Windows crea una más) o se le ha cambiado el nombre: tiene que llamarse igual que el `id` de `world.json`;
- se ha copiado en `Data/modules`, o se ha descargado el `…-modulo.zip`: el nombre del archivo dice qué es;
- falta el sistema La Marca del Este o es antiguo (hace falta el 0.15.175 o posterior). Al instalar desde el programa, avisa.

Si ya existe un mundo con ese id, se guarda antes en `Data/marca2foundry-copias`: reconstruir un mundo **no** conserva lo jugado en él. Las copias de
versiones anteriores, que se quedaban en `worlds` y Foundry rechazaba, se llevan también ahí. Con «Módulo y mundo» se descarga un `.zip` con los dos.

### Biblioteca de aventuras: un módulo con todas

Cada aventura que se construye se añade también (o se actualiza, si ya estaba) a un **módulo único**, *La Marca del Este: biblioteca de aventuras*
(`marca-biblioteca`; para Crónicas, `marca-biblioteca-cronicas`). Cada compendio tiene una carpeta por aventura, y el compendio *Aventuras* un documento
importable por aventura. Cada cambio sube la versión del módulo, así que basta con sustituirlo en Foundry para tener las aventuras nuevas y mejoradas.
Se guarda en `~/.marca2foundry/biblioteca/`. La sección **Biblioteca** permite descargarla, instalarla, quitar
aventuras, desactivar el añadido automático y **reconstruir todas las aventuras** con la versión actual de la herramienta y de los compendios.
En consola: `python3 marca2foundry.py biblioteca [listar|quitar ID|compilar|instalar|auto on/off] [--cronicas]`.

## Enlaces con el sistema y actualizaciones

La herramienta lleva una **referencia** de los compendios del sistema (objetos, conjuros, criaturas, clases, tablas…) y la usa para:

- copiar armas, armaduras, objetos mágicos y **conjuros** del sistema (los conjuros de los PNJ van como objetos en su ficha, listos para lanzar);
- enlazar las criaturas que ya existen (en el editor puedes marcar «usar la ficha del sistema» en vez de crear una copia);
- avisar en «Para el narrador» de lo que es **nuevo** y no está en el sistema.

Una vez al día comprueba en GitHub si hay una versión nueva del sistema **o cambios en sus compendios** (aunque no cambie el número de versión:
se compara el último commit); si los hay, la descarga y regenera la referencia en `~/.marca2foundry/` y guarda qué ha cambiado
(entradas nuevas, modificadas y quitadas por compendio) para verlo en la interfaz.
Después, **Reenlazar** vuelve a buscar en los compendios las fichas, los conjuros y los objetos de un proyecto (o de todos): enlaza lo que ahora
existe y avisa de los enlaces que ya no existen. Respeta lo que hayas decidido en el editor. A mano: `marca2foundry.py reenlazar <proyecto>`.
La búsqueda en los compendios es determinista: ante varias coincidencias, antes el libro básico que los suplementos.
Si el sistema cambia el **formato** de sus fichas, lo detecta (campos nuevos o quitados), lo avisa y genera los documentos a partir de las
plantillas reales del sistema, de modo que los campos nuevos llevan su valor por defecto. A mano: `marca2foundry.py actualizar [--forzar]`.
Para trabajar sin red: variable de entorno `MARCA2FOUNDRY_SIN_RED=1`.

## Revisar y corregir

La extracción es automática y conviene echarle un vistazo. **`revision.html`** (o «Revisar y editar» en la interfaz) es un editor por pestañas:

- **Módulo para** (en la cabecera): *Aventuras*, *Crónicas* o **los dos reglamentos** (un módulo para cada uno, ver más abajo).
  **Ctrl+S** guarda, **/** busca en la pestaña y **Alt+1…9** cambia de pestaña. El botón Guardar avisa de los cambios sin guardar; el navegador guarda
  un borrador cada 15 s y, si se cierra con cambios pendientes, los ofrece al volver a abrir el editor.
- **Deshacer y rehacer** (los botones de arriba, Ctrl+Z y Ctrl+Y): en fichas, objetos, tablas y tesoros se vuelve atrás paso a paso (cada botón pulsado es
  un paso; al escribir, cada pausa). Si el cambio deshecho está en otra pestaña, el editor va a ella. Dentro de un campo de texto, Ctrl+Z deshace lo escrito en
  ese campo; en el diario, lo del diario. La historia dura mientras el editor está abierto.
- **Duplicar, quitar y reordenar**: cada ficha, objeto, tabla y tesoro tiene abajo las flechas para subirlo o bajarlo en su lista, «Duplicar» y «Quitar».
  También los ataques de una ficha, los objetos de valor de un tesoro y las filas de una tabla.
- Los nombres de los registros (objetos de valor, filas de tabla, ataques, objetos, tablas, tesoros) empiezan por mayúscula: se corrige al salir del campo,
  al abrir un proyecto antiguo y al construir.
- **El PDF al lado**: al desplegar una ficha, un objeto, una tabla o un tesoro, a la derecha se abre su página del PDF con el punto del que salió señalado
  y ampliado. Sigue a la fila en la que trabajas; tiene flechas para pasar de página, «Acercar» para ver la página entera y se cierra con la ✕ o Esc
  (cerrado, vuelve a abrirse con el botón de página de cualquier fila). En pantallas de menos de 1280 px se abre solo con ese botón, encima del editor.
  Hace falta abrir el editor desde la interfaz y que el PDF siga en su sitio. Si el texto no se localiza (tablas muy partidas, páginas sin OCR guardado)
  se enseña la página sin señalar.
- **Comprobar con el PDF** (en PNJ y criaturas): pasa las fichas de una en una con la página al lado y la ficha señalada; las comprobadas quedan marcadas.
- **PNJ y criaturas**: buscador y filtros (nuevas, en el sistema, en el bestiario de Crónicas, PNJ, criaturas, excluidas, sin retrato, sin comprobar), abrir/cerrar todas.
  Cada ficha tiene los datos **comunes** (nombre, DG, PG, movimiento, moral, PX, tesoro, ataques, conjuros, especial) y **un panel por reglamento**
  con lo que cambia entre ellos:
  - *Aventuras*: CA descendente y ascendente, BA, «salva como» clase y nivel, las cinco salvaciones, movimiento y alineamiento (Legal/Neutral/Caótico).
  - *Crónicas*: CA ascendente, BA, salvación física o mental, movimiento en metros, alineamiento de nueve casillas, tamaño, inteligencia y tipo.

  Los campos vacíos muestran en gris el valor que tendrá (el del texto en el reglamento del PDF, el convertido en el otro, o el del bestiario).
  Lo que escribas en un panel solo cambia el módulo de ese reglamento. En el panel del reglamento contrario se puede desactivar
  «usar los valores del bestiario». La cabecera de cada ficha resume los dos (por ejemplo, `AEM CA 6 [13] · TS Guerrero 1` y `CR CA 15 · Físicas · 📖 Goblin`).
  **Elegir retrato y recorte del token…** abre la **galería con todas las imágenes del PDF** (las de la página de la ficha primero): eliges una
  y ajustas el círculo del token (arrastrar para moverlo, esquina o rueda del ratón para el tamaño). Al construir se recorta el token de 400×400.
- **Buscar en toda la aventura** (**Ctrl+K**): fichas, objetos, tablas, tesoros, escenas y el texto del diario; Intro lleva al resultado.
- **Deshacer** al quitar objetos, tablas, tesoros, páginas o bloques del diario. Si el proyecto ha cambiado fuera del editor, avisa antes de sobrescribirlo.
- **Resumen**: además del recuento, una **revisión rápida** (tablas con huecos, mapas sin cuadrícula o sin pines, fichas sin retrato,
  objetos que no están en el compendio, valor de los tesoros) con un botón que lleva a cada cosa.
- **Objetos**: buscador y filtros por tipo, una tarjeta por objeto con los campos **comunes** (nombre, tipo, carpeta, cantidad, coste, peso, icono,
  descripción) y los **de su tipo**: *arma* (daño, bonificador mágico, tipo de daño, crítico, tamaño, alcance, a distancia, arrojadiza, propiedades),
  *armadura o escudo* (bonificador a la CA, ranura, destreza máxima, penalización, clases que pueden o no llevarla), *consumible* (fórmula, si cura,
  conjuro, cargas) y *equipo u objeto maravilloso* (bonificadores a la CA y a las salvaciones, modificadores de característica, conjuro, cargas).
  Cambiar el tipo cambia los campos. Se pueden crear, duplicar y quitar objetos.
- **Tablas**: cada tabla con su nombre, dado y resultados editables (rango, texto y **enlace** a una ficha u objeto del módulo, automático o ninguno),
  añadir, mover y quitar resultados, **renumerar** y **🎲 probar tirada** (resalta el resultado). Una etiqueta avisa si faltan o se repiten números
  del dado. Se pueden crear, duplicar y quitar tablas.
- **Tesoros**: dónde, página, **monedas** de cada tipo (número o dados: `2d20`, `3d6x10`), **objetos de valor** (cantidad, qué, valor por unidad y tipo:
  gema, joya, arte, objeto o mágico), **objetos mágicos** del módulo que contiene y notas («30% de posibilidades de…»). El valor total se recalcula solo.
- **Imágenes**: buscar, filtrar, cambiar el tamaño de la rejilla y elegir varias a la vez. Cada una es *mapa* o *ilustración*, y desde «…» se puede
  insertar en el diario, usar como retrato o como portada, excluir y **recortar, girar, enderezar o ajustar** (brillo, contraste, blanco y negro…).
  La original se conserva siempre. Se añaden imágenes propias con el botón, soltándolas o pegándolas, y con **Sacar de una página del PDF** se marca una zona
  de una página: sirve para mapas que el PDF dibuja por trozos. Debajo, las imágenes del PDF que no se detectaron.
- **Mapas**: cada mapa es una escena. **Editar el mapa** lo abre a pantalla completa con estas herramientas (y deshacer con **Ctrl+Z**):
  - **Pines**: clave, texto, icono, a qué página del diario llevan y si los ven todos. Al colocar uno se pasa al siguiente que falta.
  - **Muros**: punto a punto o por salas, con imán a la cuadrícula y a otros muros (Alt lo suelta). Tipos: muro, puerta, puerta secreta, ventana,
    vegetación, barrera invisible y cortina. **Proponer muros** los busca en el dibujo, por casillas o por el contorno: se ajusta viendo el resultado y se
    acepta o no. Es una ayuda: va bien en planos limpios de mazmorra y mal en planos isométricos, a color o muy recargados.
  - **Puertas**: pulsar un muro abre en él una puerta, una ventana o un hueco de una casilla.
  - **Luces**: antorcha, linterna, vela, hoguera, mágica… con alcance, color y movimiento.
  - **Criaturas**: coloca sus tokens donde quieras. Las que no coloques van solas junto a su pin (se puede desactivar).
  - **Cuadrícula**: la busca y la encaja en las líneas del dibujo, o se mide marcando dos cruces. En Foundry la casilla mide 100 px.
  - **Escena**: niebla, visión, oscuridad, página del diario, barra de escenas, fondo y margen.
  - **Imagen**: al recortar o girar, los pines, muros, luces y criaturas se recolocan solos.
- **Diario**: se escribe como en un documento. Intro parte el párrafo y Retroceso lo une; `# `, `- ` y `> ` crean títulos, listas y texto para leer; **/** inserta
  imágenes, fichas, tablas, **notas solo para el narrador** (secretos de Foundry) y separadores. Los bloques se arrastran por el asa, también a otra página;
  con Mayús+clic en el asa se eligen varios. Las páginas se ordenan arrastrándolas y pueden ir unas dentro de otras.
  - **Enlace** (Ctrl+E): a fichas, objetos, tablas, mapas u otras páginas. No se rompen al mover o renombrar.
  - **PDF**: la página original al lado, que sigue al texto; «Usar una zona» la convierte en imagen. (En proyectos de versiones anteriores sigue a la página
    del diario, no a cada párrafo: vuelve a extraer el PDF para tenerlo.)
  - **Arreglar texto**: palabras y párrafos cortados, espacios de más y restos del OCR, viendo antes cuántos hay.
  - **Reemplazar** (Ctrl+H) en una página o en todo el diario, **Vista previa**, y deshacer con Ctrl+Z.

Fuera de la interfaz, **Guardar proyecto.json** descarga el archivo corregido; dentro, guarda directamente. Muestra también los avisos de la extracción.

También puedes editar `proyecto.json` a mano (por ejemplo, la cuadrícula de un mapa:
`"cuadricula": {"tam": 100, "escala": 1.5, "distancia": 1.5, "unidades": "m", "opacidad": 0.3}`).
Antes de construir se valida todo: los valores imposibles se corrigen y se avisa, y si el JSON está roto te dice la línea y la columna.

Los identificadores de los documentos son estables: reconstruir no rompe los enlaces. Si vuelves a extraer, el OCR no se repite (se guarda en `.cache_ocr`),
y si habías editado `proyecto.json` la herramienta se niega a pisarlo salvo con `--forzar`.

### Cómo quedan los diarios

- Cada capítulo es una página, y sus salas o apartados cuelgan de él como subpáginas: en la partida se va directo a la sala, y los pines del mapa abren justo la suya.
- La **ficha** acaba donde acaba: si el PDF le pega detrás un párrafo de la aventura, vuelve al texto; los conjuros y los objetos mágicos que siguen al alineamiento pasan a su sitio.
- El **texto para leer en voz alta** va en un recuadro. Se reconoce por el recuadro del PDF, porque habla a los jugadores («os topáis con…»), porque es un diálogo o porque
  viene detrás de «puedes leer lo siguiente:».
- Las **fichas** llevan una tabla con CA, DG, PG…, los ataques y, debajo, lo que decía el módulo.
- Los **dados del texto** se tiran con un clic.
- Las tablas que no se tiran (características, salvaciones, equipo, precios) salen como tablas, y las listas sin viñetas, como listas.
- Lo que el OCR «lee» en dibujos y planos y el resumen repetido de la contraportada no pasan al diario.

### A quién y qué detecta

Todo son propuestas: quita lo que sobre en el editor.

- **Criaturas**: las que tienen ficha en el módulo, las fichas cortas del texto («1 chuul (CA -2; PG 88; AT 2…)») y las del bestiario que salen con su número
  («1d4 gólems de piedra»), en una tabla de encuentros o haciendo algo («un gusano púrpura surgirá del pozo»). Las de estatuas, tapices y comparaciones no cuentan.
- **Retratos**: la ilustración con su nombre al pie, la que está junto al texto que lo nombra o la única de su página, siempre que en ella se vea una figura
  (no un paisaje ni un objeto). Ante la duda se queda sin retrato, y lo eliges tú.
- **Personajes con nombre** sin ficha: los que el texto trata como personas (tienen oficio o familia, hablan, actúan). Salen con los valores de una persona corriente y lo
  que se cuenta de ellos.
- **Efectos añadidos de un ataque** (veneno, parálisis, petrificación, enfermedad, drenaje de energía, o daño extra de fuego, ácido, frío o electricidad):
  «mordisco (1d6 + veneno)», «1d8 + 1d6 de fuego», o una frase de la ficha que nombre el ataque («su mordisco paraliza…»). Cada ataque lleva los suyos con la
  salvación que le toca (la de veneno o la de parálisis, o la que diga el texto), el daño extra si viene junto al efecto y las frases de la ficha que lo explican.
  En el módulo son los **efectos añadidos** del arma (sistema 0.15.175 o posterior): al tirar el daño sale una tarjeta por efecto, con su salvación. En Crónicas,
  veneno y parálisis se salvan con CON. Se editan bajo cada ataque con «+ Efecto». Un arma del tesoro lleva el suyo si su texto lo dice junto al nombre
  («espada +1 flamígera: 1d6 adicional de fuego») o si se llama envenenada. No se supone nada: sin mención clara, el ataque queda sin efecto.
- **Objetos mágicos**: también los que tienen nombre propio («Espada de Khaboras») y los de una enumeración («una poción de volar y otra de fuerza»). Los ataques de las
  fichas de 3.5 y 5e («gran maza +8») no son objetos.
- **Tesoros**: una lista de monedas, gemas y joyas es un solo tesoro con su total. Los precios de tiendas y posadas no cuentan.
- El módulo tiene **una sola carpeta de compendios** en Foundry, con el título de la aventura. Si al reconstruirlo con un compendio más (o con otro
  título) Foundry crea una segunda carpeta con el mismo nombre, el propio módulo la junta con la primera al abrir el mundo (como narrador).
- Cada registro de **tesoros, objetos de valor, objetos y tablas** empieza por mayúscula («joya pectoral representando un águila» → «Joya pectoral…»).
  Los dados y las monedas («1d4 lobos», «mo») se dejan como están.

- Lo que sale en una tabla de encuentros y no tiene ficha ni en el módulo ni en el compendio («5d10 pirañas») se propone con valores de relleno: ponle los suyos.

Al abrir un elemento se ve debajo el **texto del PDF** del que ha salido, con su página: fichas, objetos, tablas y tesoros, y en imágenes y mapas, el texto que tienen al lado.
Lo que falte se añade a mano con «Ficha nueva», «Objeto nuevo»… Los proyectos anteriores aprovechan todo esto al **reprocesarlos**.

### Aprende de tus correcciones

Al guardar en el editor, el programa compara lo que salió del PDF con lo que has dejado, y lo tiene en cuenta en las conversiones siguientes:

- **Lo que quitas** sale sin marcar en la próxima aventura, y al abrirlo dice por qué. Nada se borra. Si está en los compendios o tiene ficha en el módulo, hace falta quitarlo en dos aventuras.
- **Lo que renombras**, cambias de carpeta o de tipo sale ya cambiado.
- **Lo que añades** se busca en el texto de las demás aventuras, con los valores que le pusiste.
- **Pistas**: si quitas muchos elementos cuyo texto comparte una palabra que no está en los que dejas (por ejemplo, los tesoros con «recompensa»), los parecidos salen sin marcar.

Si deshaces una corrección, se olvida. Las reglas están en «Ajustes → Lo aprendido de tus correcciones», donde se apagan una a una o todas. Se guardan en tu ordenador
(`~/.marca2foundry/aprendido.json`, con trozos del texto de las aventuras) y no se envían a ningún sitio. La primera vez se aprende de los proyectos que ya tenías corregidos.

### Repaso con IA (opcional)

Las reglas no lo ven todo. En «Ajustes → Repaso con IA» puedes elegir **Claude**, **Qwen** o **Nvidia** con tu propia clave, o un modelo que tengas **en este ordenador** con Ollama o LM Studio.
«Guardar y probar» comprueba la clave y carga la lista de modelos de tu cuenta. Después, en cada proyecto, «…» → «Repasar con IA…», o márcalo para todas las conversiones nuevas.

- El modelo lee la aventura ya extraída y dice qué personajes, criaturas, objetos y tesoros faltan o sobran.
- Lo que añade tiene que estar **citado literalmente** en el texto; si no, se descarta. Lo que cree que sobra solo se deja sin marcar, y nunca toca una ficha del módulo ni lo que has dado por revisado.
- Cada propuesta dice en el editor que viene del repaso. Antes de cambiar nada se guarda una copia («Copias anteriores»), y al reprocesar se conserva sin volver a pagar.
- **El texto de la aventura se envía al servicio que elijas**, que lo cobra en tu cuenta y tiene sus propias condiciones. Sin configurarlo, no se envía nada. La clave se guarda sin cifrar en `~/.marca2foundry/ia.json`.
- Las claves de Qwen dependen de la región: si la tuya no es de Singapur, cambia la dirección.
- En local hace falta un modelo capaz y una buena tarjeta gráfica. Con Ollama, sube el contexto a 8192 o más.

No hay un modelo incluido en el programa: los que caben (NER en español, GLiNER, Qwen de 2.000 millones de parámetros) se probaron con estas aventuras y daban más ruido que aciertos, a cambio de entre 300 MB y 1,3 GB.

### Reprocesar con una versión mejor

Cuando se actualizan la aplicación o los compendios del sistema, las aventuras ya convertidas pueden salir mejor. Un aviso en «Proyectos» dice cuáles se extrajeron
con una versión anterior, y se pueden **reprocesar** de una vez, de una en una (en «…») o **solas**, en «Ajustes → Aventuras ya convertidas» (viene desactivado): se hace al abrir
el programa y al actualizar los compendios.

- Se vuelve a leer el PDF y se compara con lo que salió la otra vez. **Lo que cambiaste en el editor se queda**; lo demás se renueva. Lo que borraste vuelve excluido.
- Si la versión nueva **pierde** algo (una ficha, una tabla, un tesoro, párrafos…), la aventura no se toca: se dice qué falta y tú decides si «Aplicar igualmente».
- Lo que había se guarda en «Copias anteriores». Si el módulo estaba construido y al día, se construye otra vez; instalarlo en Foundry sigue siendo cosa tuya.
- Hace falta el PDF en el ordenador. En las aventuras de antes de la 2.10 que ya editaste y de las que no queda copia sin tocar, solo se añade lo que falta y el diario no cambia.

### Copias, duplicados y otro ordenador

- **Copias anteriores** (menú «…» o Resumen del editor): el proyecto se guarda aparte al empezar a cambiarlo, como mucho cada cinco minutos, y antes de volver a
  extraer el PDF. Se conservan las 25 últimas y volver a una guarda también lo que había.
- Un proyecto **dañado** sigue en la lista, con el botón «Recuperar la última copia».
- **Duplicar** crea otro proyecto con su propio identificador, para probar cambios sin tocar el original ni su módulo.
- **Guardar una copia para otro ordenador** descarga un `.zip` (con el PDF, si quieres). Suéltalo en la página de inicio del otro ordenador para abrirlo.
- **Ajustes → Espacio en el disco** dice cuánto ocupa todo y borra vistas previas, imágenes sin usar, descargas y papelera.
- **Ajustes → Si algo falla** descarga un informe con los últimos errores (están en `~/.marca2foundry/errores.log`), sin tu nombre de usuario ni el texto de las aventuras.

### Seguridad

El programa solo escucha en tu ordenador (`127.0.0.1`) y solo obedece a su propia página: ni otra web abierta en el navegador ni otro programa web local, como Foundry,
pueden darle órdenes. El texto de los PDF, lo que pegas y los proyectos de otras personas se limpian de código antes de mostrarlos y de construir el módulo. De los `.zip` solo se sacan
los archivos esperados. Las actualizaciones del ejecutable se comprueban con la huella que publica GitHub.

### Lo que ven los jugadores

Todo se crea **oculto a los jugadores**, salvo la escena de portada. En el Resumen del editor se elige para cada tipo (diario, ilustraciones, mapas, criaturas
puestas en los mapas, fichas, objetos, tablas) si queda oculto, limitado o visible, y el **ojo** de cada fila lo cambia para un solo elemento o página. Lo que elijas en
**Ajustes** vale para todas las aventuras que no digan otra cosa. La página de tesoros y «Para el narrador» no se enseñan nunca. En un módulo, un compendio
se abre a los jugadores solo si todo lo que contiene es visible; los permisos se aplican al importar la aventura.

### Quitar el fondo de una imagen

En **Imágenes**, «…» → «Quitar el fondo…» abre la imagen ya sin él. Con «Tolerancia» y «Cerrar huecos del dibujo» (para que no se cuele dentro de una figura) se ajusta viendo
el resultado, y lo que falte se repasa con la varita, el pincel de borrar y el de restaurar. El fondo verde deja ver los restos. La rueda acerca y el botón derecho desplaza.
Para varias a la vez, elígelas y pulsa «Quitar el fondo»: solo cambia las que tienen el fondo de un color. Funciona por color, así que una escena pintada hay que recortarla
a mano. La imagen original se conserva y se puede recuperar.

### Hacer los tokens

En cada ficha, «Elegir el retrato y hacer el token» deja escoger la imagen, encuadrarla, girarla, quitarle el fondo y ponerle marco (cuatro incluidos, o uno tuyo en PNG con el centro
transparente), color de fondo y que la figura sobresalga por arriba. El token sale en Foundry tal como se ve.

«Hacer los tokens», arriba en «PNJ y criaturas», los hace **todos de una vez**, con un color de marco para personajes y otro para criaturas, y con las iniciales de quien no tiene retrato.
Las criaturas que usan la ficha del compendio y no tienen retrato conservan su icono; si les haces un token, el módulo lleva una copia de esa ficha con él.

### Unir varias imágenes en un mapa

En **Mapas**, «Unir imágenes» junta las mitades de una lámina, las plantas de una torre o los trozos de un plano en una sola escena. Se colocan en fila, en
columna, en rejilla o a mano (se pegan a los bordes), y se pueden girar y cambiar de tamaño. El mapa conserva los pines, muros, luces y criaturas de cada pieza
y sale a la mejor resolución de las originales, hasta 12.000 px. «Separar las imágenes unidas» lo deshace.

## Aventuras y Crónicas: un módulo para cada reglamento

Cualquier proyecto se puede construir para **Aventuras**, para **Crónicas** o **para los dos a la vez**: en el editor («Módulo para»), al subir el PDF
en la interfaz («Aventuras → los dos», «Crónicas → Aventuras»…) o en la línea de órdenes con `--para aventuras|cronicas|ambos`
(en `construir`, `convertir` y `lote`). Con «los dos» se crean los dos módulos y un `…-ambos.zip` que los contiene; «Instalar en Foundry» instala los dos.

Diferencias entre los dos reglamentos en las fichas:

| | Aventuras en la Marca del Este | Crónicas de la Marca |
|---|---|---|
| CA | descendente, con la ascendente entre corchetes (`6 [13]`) | ascendente (`13`) = 19 − CA de Aventuras |
| BA | la de la tabla de la clase | igual a los DG |
| Salvación | como una clase y nivel (`G1`, `Mag3`) con cinco tiradas | física o mental, con los DG como bonificador |
| Movimiento | `9 m` | `9 metros` |
| Alineamiento | Legal, Neutral, Caótico | nueve casillas (`Caótico maligno (CM)`…) |

**De Aventuras a Crónicas** (apéndice *Conversión de Aventuras en la Marca a Crónicas de la Marca*, compendios `cronicas-*`):

- **Criaturas del bestiario de Crónicas** (*Goblin*, *Rata gigante*, *Zombi*…): la ficha toma los valores de Crónicas (CA, DG, ataques, salvación…),
  conservando el nombre, el número y los PG del módulo si los DG coinciden. Las variantes que el módulo modifica se convierten.
- **Criaturas que no están**: conservan DG y ataques, **CA = 19 − CA** de Aventuras (CA 5 → 14, CA −3 → 22), BA = DG y salvación **física**
  (salvan como guerrero, ladrón, enano o halfling) o **mental** (elfo, clérigo, druida o mago) con los DG como bonificador.
- **Aventureros**: conservan el nivel; un enano pasa a enano guerrero, un mediano a mediano ladrón y un elfo a elfo mago (si lanza conjuros) o elfo guerrero.
- **Objetos y conjuros** se enlazan con su equivalente de los compendios de Crónicas (por nombre).
- Los bloques de estadísticas del diario muestran la CA y la salvación de Crónicas, y «Para el narrador» trae una página **Conversión a Crónicas**
  con la lista de criaturas tomadas del bestiario y convertidas, la equivalencia de salvaciones (parálisis → FUE, aliento → DES, veneno → CON,
  varitas → INT, conjuros → SAB, encantamiento y miedo → CAR) y la regla de las tiradas de característica (dificultad 1).

**De Crónicas a Aventuras** (el apéndice a la inversa, compendios `aventuras-*`): las criaturas del bestiario de Aventuras toman sus valores;
las demás tienen CA descendente 19 − CA y salvan como guerrero (salvación física) o mago (mental) del nivel de sus DG. Al extraer un PDF de Crónicas,
la CA se lee siempre como ascendente (también «CA 10») y «Salvación: Físicas/Mentales» como su categoría. «Para el narrador» trae **Conversión a Aventuras**.

## Robustez

- Cada etapa (tablas, fichas, objetos, imágenes) es independiente: si una falla, se avisa y el resto sigue. Todo queda en `registro.txt`.
- Mensajes claros para PDF dañados, con contraseña o vacíos, y para dependencias que faltan.
- Fichas duplicadas: se queda la más completa; si dos criaturas se llaman igual pero tienen datos distintos, se conservan las dos.
- Imágenes repetidas o vacías se descartan; los rótulos que el OCR lee dentro de un plano no pasan al diario.
- Los mapas con cuadrícula dibujada se detectan y la escena se escala para que la casilla mida 100 px (1,5 m).
- Las ilustraciones a una tinta (color directo) salen en positivo, como en el PDF.
- Se ha pasado por las 135 aventuras del Códex que se pueden convertir (de 1 a 379 páginas): todas dan un módulo para los dos reglamentos, sin enlaces rotos.
- Los libros sin títulos se parten en páginas de diario de tres en tres páginas del PDF.
- Pruebas de regresión: `python3 -m unittest discover tests`. No leen ni tocan tus ajustes, tus claves ni tu registro de errores.

## Qué reconoce

- **Fichas** en los formatos de la Marca: `CA: 7 [12]; DG: 2 (6 PG); Mov: …; Ataque: …; Daño: …; Salvación: Lad3; Moral: 7; Tesoro: …; Al: …; PX: 20`,
  la variante con comas y `ATQ`/`TS`, la compacta (`CA 8[11]; Dg 2d8 (10); Ba +1 …`), la de dos columnas (`Clase de armadura: … / Dados de golpe: …`)
  la de un campo por línea (`Clase de armadura: 4 [15]` / `Dados de golpe: 10d8 (120 pg)` / … / `Valor P.X: 600`), la de paréntesis (`CA: 6 (13); DG: 1 (8 PG)`)
  y las de PNJ con características (`FUE 15 (+1) DES …`), `Conjuros:` y `Equipo:`. También las de las aventuras de aficionados: con los DG delante
  (`DG 5; PV 50; CA 15`), con guiones, entre corchetes (`Nutria gigante [CA 4 (16); PG 5d8; …]`), con los PG de cada una (`PG: 5,4,7,4 (1DG)`),
  `Puntos de vida`, `Rango de movimiento` y maestrías. Si el módulo no da los PX, se estiman por los DG (y se avisa en la ficha).
- **Hojas de personaje** (pregenerados, PNJ de nivel alto): nombre, clase y nivel («Explorador nivel 4»), salvaciones de la hoja
  (`Veneno o muerte 13; Varitas 15; …`) y ataques cuerpo a cuerpo / a distancia.
- **Cuántos hay en cada sitio**: `(15) Zombies`, `Goblins (10)`, `3 x Orcos` o una línea `Cantidad: 2-20 (2d10)`. Si la misma criatura sale en varias zonas,
  cada zona conserva su número en el diario y en los tokens de la escena.
- **Letras unidas** de fuentes decorativas que el PDF guarda en códigos propios («e▯e» por «este»): se deducen comparando con un vocabulario.
- Las fichas de **otras ediciones** que algunos módulos traen en un apéndice (5.ª edición, 3.5/OGL) se ignoran.
- **Tablas** con cabecera de dado (`1d8 Rumor`, `d20`, `Tirada 2d6`) o con título (`Tabla de encuentros en el río…`, también en dos líneas),
  de una o varias columnas (las de dos columnas «resultado | efecto» se juntan en una tabla), rangos `1`, `2-5`, `01 - 02`, `00` (= 100) y `20+`,
  filas de varias líneas con el número centrado, tablas que siguen en la otra columna o en la página siguiente, el título encima o al lado del dado,
  e incluso erratas del libro en los rangos. Las cantidades de los resultados (`1d3 Sagas cetrinas`) se tiran en Foundry al sacar el resultado,
  y los resultados que nombran una criatura u objeto del módulo (o del bestiario) enlazan con ella. También listas numeradas tras un «tira 1d6».
- **Tesoros**: monedas (también en dados: `2d20 mp`, `monedas de plata (2d20)`), objetos de valor con su precio («2 ópalos, con valor 1.000 mo cada uno»,
  «una gema de 100 mo», «un collar de perlas (500 mo)»), también con las cifras en letra («tres mil monedas de oro»), con puntos («150 m.o.») o por cantidades («6x25 mo»), gemas y joyas sin precio, probabilidades («30% de posibilidades de…») y los objetos mágicos
  que se citan junto a ellos. Se descartan listas de precios, costes de contratación y sueldos.
- **Objetos**: armas y armaduras mágicas (`espada larga +2`, `cota de malla +1`, sobre la base del compendio), objetos mágicos del compendio, pociones,
  pergaminos (con el conjuro enlazado), varitas y bastones (con sus cargas), cantidades (`poción de curación x3`, `3 dagas +1`) y el equipo de los PNJ.
- **Títulos y texto para leer**: por tipo y tamaño de letra; el texto para leer se detecta por recuadros sombreados o párrafos en cursiva.
- **Mapas**: imágenes con números de zona (OCR), con «mapa/plano/planta/nivel» cerca, páginas con planos vectoriales o escaneados, planos isométricos (muros a 30°),
  las láminas del final del módulo (página casi sin texto, con su título encima: «Aldea de hombres lagarto») y planos con los números
  de las zonas escritos como texto (entonces los pines van exactamente sobre cada número). Si el plano se llama como una sección
  («Base rastilona»), sus pines enlazan con las zonas de esa sección.

## Limitaciones

- Es una conversión automática: revisa las fichas raras (atributos fuera de lo normal, ataques sin daño claro) y los objetos detectados.
- Las escenas se crean sin muros ni luces: se ponen en el editor de mapas (los muros se pueden proponer a partir del dibujo). Si no se detecta la cuadrícula, mídela ahí.
- Qué es un mapa y qué una ilustración lo decide una red pequeña incluida en el programa (`data/vision.npz`), entrenada con las 2.043 imágenes de 135 aventuras del Codex.
  En aventuras que no ha visto acierta 9 de cada 10 mapas y encuentra 9 de cada 10: revísalo en el editor. Las que ve dudosas salen en el resumen.
- Los **pines de zona** se colocan leyendo los números dibujados en el plano: funciona bien con números grandes y claros sobre fondo limpio
  (planos de mazmorra), peor con letra a mano muy pequeña, planos isométricos o escaneados. Los pines dudosos llevan «?» y «Para el narrador»
  lista las zonas sin pin: colócalos o recolócalos en el editor de mapas.
- Los **retratos** se asignan por cercanía (misma página o pie de imagen con el nombre): cámbialos en el editor desde la galería del PDF.
  Los proyectos extraídos con versiones anteriores crean la galería al abrir el editor si el PDF sigue en el mismo sitio.
- Los **tesoros** de otras divisas (dinares…) se muestran tal cual, sin convertir a mo.
- Los PDF escaneados dependen de la calidad del OCR (los títulos con letra decorativa pueden salir mal).
- Los PDF del Codex son de sus autores y de La Marca del Este: usa el módulo para tu mesa y no lo redistribuyas sin permiso.

## Actualizar la referencia del sistema

`data/referencia.json` contiene los objetos, conjuros, clases y criaturas del sistema para enlazar y copiar. Si el sistema se actualiza:

```bash
git clone https://github.com/elfonochasis/foundryvtt_marcadeleste
python3 herramientas/generar_referencia.py foundryvtt_marcadeleste
```

## Soporte y otros proyectos

- **Errores y sugerencias:** abre una [incidencia en GitHub](https://github.com/elfonochasis/marcadeleste_pdf2modulo/issues) o escribe a [elfonochasis@gmail.com](mailto:elfonochasis@gmail.com).
- **Sistemas y módulos para Foundry VTT** del mismo autor: [recopilatorio](https://github.com/elfonochasis/recopilatorio_foundryvtt).
- **Apoya el proyecto** en [Ko-fi](https://ko-fi.com/elfonochasis) si te resulta útil.
## Créditos de la interfaz

Tipografía Grenze (Omnibus-Type, SIL Open Font License 1.1) e iconos Lucide (licencia ISC), incluidos en `m2f/_recursos.py`.
Ampliación de imágenes: modelo «realesr-animevideov3» de [Real-ESRGAN](https://github.com/xinntao/Real-ESRGAN) (BSD de 3 cláusulas; `data/nitidez.npz` y `data/nitidez-LICENCIA.txt`).
Mapas y retratos: rasgos de [SqueezeNet 1.1](https://github.com/onnx/models/tree/main/validated/vision/classification/squeezenet) (Apache 2.0; `data/vision.npz` y `data/vision-LICENCIA.txt`), con clasificadores propios.

## Licencia

El código de marca2foundry tiene [licencia MIT](LICENSE). Las librerías, modelos, tipografías e iconos conservan la suya. El contenido de los juegos (`data/referencia.json`) es de sus autores y queda fuera de ella.
