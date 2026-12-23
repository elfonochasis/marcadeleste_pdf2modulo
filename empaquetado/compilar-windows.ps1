# Compila marca2foundry en Windows de principio a fin. Se lanza con «compilar-windows.bat», en la raíz del proyecto.
# Python y Node se descargan en «build\win», sin instalarlos en el sistema. Compatible con Windows PowerShell 5.1.
param([switch]$SinOCR, [switch]$SinPruebas, [switch]$Limpio)

$ErrorActionPreference = 'Stop'
$ProgressPreference = 'SilentlyContinue'        # con la barra de progreso, las descargas de PowerShell 5.1 van lentísimas
[Net.ServicePointManager]::SecurityProtocol = [Net.ServicePointManager]::SecurityProtocol -bor [Net.SecurityProtocolType]::Tls12
try { [Console]::OutputEncoding = New-Object System.Text.UTF8Encoding $false } catch { }
$env:PYTHONUTF8 = '1'; $env:PIP_DISABLE_PIP_VERSION_CHECK = '1'; $env:PYTHONHOME = $null; $env:PYTHONPATH = $null; $env:PYTHONNOUSERSITE = '1'

$VersionPython = '3.12.10'
$VersionNode = '22.12.0'
$Raiz = Split-Path -Parent $PSScriptRoot
$Util = Join-Path $Raiz 'build\win'
$Vendor = Join-Path $Raiz 'vendor'
$Salida = Join-Path $Raiz 'dist\marca2foundry'
$Avisos = New-Object System.Collections.ArrayList
$script:Paso = 0

function Paso($t) { $script:Paso++; Write-Host ''; Write-Host "[$($script:Paso)/8] $t" -ForegroundColor Cyan }
function Nota($t) { Write-Host "      $t" -ForegroundColor DarkGray }
function Aviso($t) { [void]$Avisos.Add($t); Write-Host "      Aviso: $t" -ForegroundColor Yellow }
function Carpeta($c) { New-Item -ItemType Directory -Force -Path $c | Out-Null }
function Ejecuta($que, [scriptblock]$orden) {
    & $orden | Out-Host
    if ($LASTEXITCODE -ne 0) { throw "$que ha fallado (código $LASTEXITCODE). El motivo está en las líneas de arriba." }
}
function Descarga($url, $destino) {
    $tmp = "$destino.parcial"
    for ($i = 1; ; $i++) {
        try { Invoke-WebRequest -Uri $url -OutFile $tmp -UseBasicParsing; break }
        catch {
            if ($i -ge 3) { throw "No se ha podido descargar $url. Comprueba la conexión a internet. ($($_.Exception.Message))" }
            Nota "La descarga ha fallado; se intenta otra vez."; Start-Sleep -Seconds (3 * $i)
        }
    }
    Move-Item -Force -LiteralPath $tmp -Destination $destino
}
function Extrae($zip, $destino) {
    if (Test-Path -LiteralPath $destino) { Remove-Item -Recurse -Force -LiteralPath $destino }
    Add-Type -AssemblyName System.IO.Compression.FileSystem
    [IO.Compression.ZipFile]::ExtractToDirectory($zip, $destino)
}
function BuscaTesseract {
    $sitios = @()
    foreach ($r in 'HKLM:\SOFTWARE\Tesseract-OCR', 'HKCU:\SOFTWARE\Tesseract-OCR') {
        $p = Get-ItemProperty -Path $r -ErrorAction SilentlyContinue
        if ($p) { $sitios += $p.InstallDir; $sitios += $p.Path }
    }
    $sitios += "$env:ProgramFiles\Tesseract-OCR", "$env:LOCALAPPDATA\Programs\Tesseract-OCR", "$env:LOCALAPPDATA\Tesseract-OCR"
    foreach ($s in $sitios) { if ($s -and (Test-Path -LiteralPath (Join-Path $s 'tesseract.exe'))) { return $s } }
    return $null
}

$Inicio = Get-Date
try {
    Set-Location -LiteralPath $Raiz
    Write-Host 'Compilar marca2foundry para Windows' -ForegroundColor White
    Write-Host 'La primera vez descarga unos cientos de MB. Puedes dejarlo trabajando.'

    Paso 'Comprobar el equipo'
    if (-not [Environment]::Is64BitOperatingSystem) { throw 'Hace falta Windows de 64 bits.' }
    if ($Raiz.Length -gt 90) { Aviso "La ruta de la carpeta es muy larga. Si algo falla, mueve el proyecto a un sitio corto, como C:\marca2foundry." }
    $abierto = Get-Process -Name 'marca2foundry' -ErrorAction SilentlyContinue | Where-Object { $_.Path -and $_.Path.StartsWith($Salida, [StringComparison]::OrdinalIgnoreCase) }
    if ($abierto) { throw 'marca2foundry está abierto. Ciérralo (Ajustes, «Cerrar marca2foundry») y vuelve a ejecutar esto.' }
    if ($Limpio) {
        foreach ($c in 'build', 'dist', 'vendor', 'node_modules') { $p = Join-Path $Raiz $c; if (Test-Path -LiteralPath $p) { Nota "Borrando $c"; Remove-Item -Recurse -Force -LiteralPath $p } }
    }
    Carpeta $Util; Nota $Raiz

    Paso "Python $VersionPython"
    $Python = Join-Path $Util "python-$VersionPython\tools\python.exe"
    if (Test-Path -LiteralPath $Python) { Nota 'Ya estaba descargado.' }
    else {
        $zip = Join-Path $Util 'python.zip'
        Descarga "https://www.nuget.org/api/v2/package/python/$VersionPython" $zip
        Extrae $zip (Join-Path $Util "python-$VersionPython"); Remove-Item -LiteralPath $zip
    }
    Ejecuta 'Python' { & $Python --version }

    Paso 'Librerías de Python'
    & $Python -m pip --version | Out-Null
    if ($LASTEXITCODE -ne 0) { Ejecuta 'La preparación de pip' { & $Python -m ensurepip --upgrade } }
    Ejecuta 'La instalación de las librerías' { & $Python -m pip install --quiet --no-warn-script-location --only-binary=:all: pyinstaller -r requirements.txt }
    Nota 'Listas.'

    Paso "Node.js $VersionNode y la CLI de Foundry"
    $NombreNode = "node-v$VersionNode-win-x64"
    $Node = Join-Path $Util $NombreNode
    if (Test-Path -LiteralPath (Join-Path $Node 'node.exe')) { Nota 'Node ya estaba descargado.' }
    else {
        $zip = Join-Path $Util "$NombreNode.zip"
        Descarga "https://nodejs.org/dist/v$VersionNode/$NombreNode.zip" $zip
        Descarga "https://nodejs.org/dist/v$VersionNode/SHASUMS256.txt" (Join-Path $Util 'node-sumas.txt')
        $linea = Get-Content -LiteralPath (Join-Path $Util 'node-sumas.txt') | Where-Object { $_ -match "\s$([regex]::Escape("$NombreNode.zip"))$" } | Select-Object -First 1
        $suma = (Get-FileHash -Algorithm SHA256 -LiteralPath $zip).Hash
        if (-not $linea -or ($linea -split '\s+')[0] -ne $suma) { Remove-Item -LiteralPath $zip; throw 'La descarga de Node.js está dañada. Vuelve a ejecutar el script.' }
        $tmp = Join-Path $Util 'node-tmp'
        Extrae $zip $tmp
        if (Test-Path -LiteralPath $Node) { Remove-Item -Recurse -Force -LiteralPath $Node }
        Move-Item -LiteralPath (Join-Path $tmp $NombreNode) -Destination $Node
        Remove-Item -Recurse -Force -LiteralPath $tmp; Remove-Item -LiteralPath $zip
    }
    $env:PATH = "$Node;$env:PATH"
    Carpeta (Join-Path $Vendor 'node')
    Copy-Item -Force -LiteralPath (Join-Path $Node 'node.exe') -Destination (Join-Path $Vendor 'node\node.exe')
    Ejecuta 'npm install' { & (Join-Path $Node 'npm.cmd') install --omit=dev --no-audit --no-fund }

    Paso 'Tesseract, para los PDF escaneados'
    $VTess = Join-Path $Vendor 'tesseract'
    if ($SinOCR) {
        Nota 'Omitido (-SinOCR).'
        if (Test-Path -LiteralPath $VTess) { Remove-Item -Recurse -Force -LiteralPath $VTess }
    }
    else {
        # es opcional: si algo falla aquí, se compila sin él
        try {
            if (-not (Test-Path -LiteralPath (Join-Path $VTess 'tesseract.exe'))) {
                $origen = BuscaTesseract
                if (-not $origen) {
                    if (-not (Get-Command winget.exe -ErrorAction SilentlyContinue)) { throw 'Tesseract no está instalado y este Windows no tiene winget para instalarlo.' }
                    Nota 'Se instala con winget. Windows puede pedirte permiso: acéptalo.'
                    & winget.exe install --id UB-Mannheim.TesseractOCR --exact --source winget --silent --accept-package-agreements --accept-source-agreements | Out-Host
                    $origen = BuscaTesseract
                    if (-not $origen) { throw 'no se ha podido instalar.' }
                }
                Nota "Copiando desde $origen"
                if (Test-Path -LiteralPath $VTess) { Remove-Item -Recurse -Force -LiteralPath $VTess }
                Carpeta $Vendor
                Copy-Item -Recurse -Force -LiteralPath $origen -Destination $VTess
            }
            else { Nota 'Ya estaba copiado.' }
            $datos = Join-Path $VTess 'tessdata'; Carpeta $datos
            $spa = Join-Path $datos 'spa.traineddata'
            if (-not (Test-Path -LiteralPath $spa)) { Nota 'Descargando el idioma español'; Descarga 'https://github.com/tesseract-ocr/tessdata_fast/raw/main/spa.traineddata' $spa }
        }
        catch {
            if (Test-Path -LiteralPath $VTess) { Remove-Item -Recurse -Force -LiteralPath $VTess -ErrorAction SilentlyContinue }
            Aviso "El programa sale sin OCR: no leerá PDF escaneados ni los números de los mapas. Motivo: $($_.Exception.Message) Puedes instalar Tesseract a mano y volver a ejecutar el script."
        }
    }

    Paso 'Pruebas'
    if ($SinPruebas) { Nota 'Omitidas (-SinPruebas).' }
    else {
        & $Python -W ignore -m unittest discover -s tests | Out-Host
        if ($LASTEXITCODE -ne 0) { Aviso 'Alguna prueba ha fallado. Se compila igualmente, pero puede haber errores: copia el texto de arriba si vas a avisar del fallo.' }
    }

    Paso 'Crear el ejecutable'
    Ejecuta 'PyInstaller' { & $Python -m PyInstaller --noconfirm --log-level WARN --distpath (Join-Path $Raiz 'dist') --workpath (Join-Path $Raiz 'build') (Join-Path $Raiz 'empaquetado\marca2foundry.spec') }
    $Exe = Join-Path $Salida 'marca2foundry.exe'
    if (-not (Test-Path -LiteralPath $Exe)) { throw 'PyInstaller ha terminado sin crear el ejecutable.' }

    Paso 'Comprobarlo y empaquetarlo'
    Ejecuta 'La comprobación del ejecutable' { & $Exe diagnostico }
    $Zip = Join-Path $Raiz 'dist\marca2foundry-windows.zip'
    Ejecuta 'La creación del .zip' { & $Python -c "import shutil, sys; shutil.make_archive(sys.argv[1], 'zip', sys.argv[2], 'marca2foundry')" ($Zip -replace '\.zip$', '') (Join-Path $Raiz 'dist') }

    $min = [math]::Ceiling(((Get-Date) - $Inicio).TotalMinutes)
    Write-Host ''; Write-Host "Terminado en $min min." -ForegroundColor Green
    Write-Host "  Programa:      $Exe"
    Write-Host "  Para repartir: $Zip"
    foreach ($a in $Avisos) { Write-Host "  Aviso: $a" -ForegroundColor Yellow }
    if (-not $env:CI) { Start-Process explorer.exe "/select,`"$Exe`"" }
    exit 0
}
catch {
    Write-Host ''; Write-Host "No se ha podido compilar: $($_.Exception.Message)" -ForegroundColor Red
    Write-Host 'Al volver a ejecutar el script se aprovecha lo ya descargado. Con «compilar-windows.bat -Limpio» se empieza de cero.'
    exit 1
}
