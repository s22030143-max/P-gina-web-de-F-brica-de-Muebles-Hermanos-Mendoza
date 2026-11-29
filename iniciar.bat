@echo off
title Servidor Hermanos Mendoza - NO CIERRES ESTA VENTANA
cd /d "%~dp0"

if not exist ".venv\Scripts\python.exe" (
  echo No se encontro el entorno virtual .venv
  echo Crea el entorno con: python -m venv .venv
  pause
  exit /b 1
)

if exist "correo_config.bat" call "correo_config.bat"
set FLASK_DEBUG=1

echo Iniciando Fabrica de Muebles Hermanos Mendoza en http://127.0.0.1:5001
echo Para detener el servidor pulsa Ctrl+C.
echo.
.venv\Scripts\python.exe app.py
pause
