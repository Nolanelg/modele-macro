@echo off
setlocal
cd /d "%~dp0"
title Remanence
chcp 65001 >nul
set "PYTHONUTF8=1"
set "VPY=.venv\Scripts\python.exe"

if exist "%VPY%" goto verifier

set "PY="
py -3 -c "import sys; sys.exit(sys.version_info < (3, 10))" >nul 2>nul
if not errorlevel 1 set "PY=py -3"
if defined PY goto creer
python -c "import sys; sys.exit(sys.version_info < (3, 10))" >nul 2>nul
if not errorlevel 1 set "PY=python"
if not defined PY goto lecture

:creer
echo.
echo   Premiere ouverture : installation dans le dossier .venv, une a deux minutes.
echo.
%PY% -m venv .venv
if errorlevel 1 goto lecture

:verifier
"%VPY%" -c "import numpy, pandas, requests, openpyxl, tzdata" >nul 2>nul
if not errorlevel 1 goto lancer
"%VPY%" -m pip install --disable-pip-version-check -q -r requirements.txt
if errorlevel 1 goto lecture

:lancer
"%VPY%" -m remanence ouvrir
if errorlevel 1 pause
goto fin

:lecture
echo.
echo   Python 3.10 ou plus recent est introuvable, ou l'installation a echoue.
echo   L'application s'ouvre en lecture seule, avec les dernieres donnees enregistrees.
echo   Pour pouvoir mettre a jour : https://www.python.org/downloads/
echo.
start "" "application\index.html"
pause

:fin
endlocal
