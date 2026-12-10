@echo off
chcp 65001 >nul
title Barney - servidor de voz
cd /d "%~dp0"

echo ====================================================
echo  Barney - modulo de voz
echo ====================================================

rem --- 1. Comprobar que Python esta instalado ---
py --version >nul 2>&1
if errorlevel 1 (
  echo.
  echo  No se encuentra Python. Instala Python 3.12 desde python.org
  echo  y marca la casilla "Add python.exe to PATH". Luego vuelve a abrir este archivo.
  pause
  exit /b
)

rem --- 2. Crear el entorno virtual e instalar las librerias (solo la primera vez) ---
if not exist ".venv\Scripts\python.exe" (
  echo.
  echo  Primera vez: creando el entorno virtual e instalando librerias...
  py -m venv .venv
  ".venv\Scripts\python.exe" -m pip install --upgrade pip
  ".venv\Scripts\python.exe" -m pip install -r requirements.txt
)

rem --- 3. Pedir la clave de Groq si no existe el archivo .env ---
if not exist ".env" (
  echo.
  echo  Pega tu clave de Groq ^(empieza por gsk_^) y pulsa Enter.
  echo  Puedes crear una en console.groq.com - API Keys.
  set /p CLAVE=Clave: 
  call :guardar
)

rem --- 4. Arrancar el servidor ---
echo.
echo  Arrancando el servidor. Deja esta ventana abierta mientras presentas.
echo  La primera vez descarga el modelo local, puede tardar unos minutos.
echo.
".venv\Scripts\python.exe" servidor.py
pause
exit /b

:guardar
>".env" echo GROQ_API_KEY=%CLAVE%
echo  Clave guardada en .env
exit /b
