@echo off
rem Dynamite | Framework -- lancement en DEVELOPPEMENT, mode reseau (D-B-091). Jamais pour la production.
rem Partage avec un collegue du reseau local : https://<adresse de ce poste>:8443.
cd /d "%~dp0"
set "PY="
for %%P in ("%USERPROFILE%\anaconda3\python.exe" "%LOCALAPPDATA%\anaconda3\python.exe" "%ProgramData%\anaconda3\python.exe" "%USERPROFILE%\miniconda3\python.exe" "%LOCALAPPDATA%\miniconda3\python.exe") do (
  if not defined PY if exist %%P set "PY=%%~P"
)
if not defined PY (
  for /f "delims=" %%P in ('where python 2^>nul ^| findstr /v /i "WindowsApps"') do if not defined PY set "PY=%%P"
)
if not defined PY (
  rem The launcher of python.org: there even when "Add to PATH" was left unticked
  for /f "delims=" %%P in ('py -3 -c "import sys; print(sys.executable)" 2^>nul') do if not defined PY set "PY=%%P"
)
if not defined PY (
  echo Python introuvable. Correctif : installez Python 3.10 ou plus recent, de https://www.python.org/downloads/ , puis relancez ce fichier.
  echo Avec Spyder : ouvrez lancer_dev.py et appuyez sur F5, MODE = "reseau".
  pause
  exit /b 1
)
echo Python : %PY%
"%PY%" lancer_dev.py reseau %*
pause
