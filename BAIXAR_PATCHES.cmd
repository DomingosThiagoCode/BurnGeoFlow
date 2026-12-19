@echo off
setlocal
cd /d "%~dp0"
set PYTHONUTF8=1
if exist ".venv-patches\Scripts\python.exe" goto deps
where py >nul 2>nul
if errorlevel 1 goto python
py -3 -m venv .venv-patches
if not errorlevel 1 goto deps
:python
python -m venv .venv-patches || goto erro
:deps
set "PY=.venv-patches\Scripts\python.exe"
"%PY%" -c "import sys;sys.exit(sys.version_info[:2] < (3,11))" || goto erro
"%PY%" -m pip install --disable-pip-version-check -r requirements-patches.txt || goto erro
"%PY%" baixar_patches.py
if errorlevel 1 goto erro
exit /b 0
:erro
echo Verifique Python 3.11 ou superior, internet e o erro mostrado acima.
pause
exit /b 1
