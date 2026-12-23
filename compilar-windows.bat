@echo off
rem Compila marca2foundry en Windows: haz doble clic. No hace falta instalar nada antes.
rem Opciones: -SinOCR (sin Tesseract)  -SinPruebas  -Limpio (empieza de cero)
setlocal
title Compilar marca2foundry
pushd "%~dp0"
if not exist "empaquetado\compilar-windows.ps1" goto :suelto
powershell.exe -NoLogo -NoProfile -ExecutionPolicy Bypass -File "empaquetado\compilar-windows.ps1" %*
set "CODIGO=%ERRORLEVEL%"
goto :fin
:suelto
echo.
echo   Faltan archivos del proyecto. Si lo has descargado en un .zip, extraelo entero
echo   (clic derecho, Extraer todo) y vuelve a abrir este archivo desde la carpeta extraida.
set "CODIGO=1"
:fin
popd
echo.
if not defined CI pause
exit /b %CODIGO%
