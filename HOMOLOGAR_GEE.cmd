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
echo Verificacao do catalogo e rodada 1 de 4 incendios do piloto.
echo O Earth Engine usara a conta local e o projeto do .env.
"%PY%" -m scripts.homologar_piloto --consultar --rodada 1
if errorlevel 1 goto erro
echo Relatorio em execucoes\homologacao_piloto\rodada-1.json
pause
exit /b 0
:erro
echo Rodada interrompida. Confira o erro acima, Python 3.11+, .env e OAuth local.
echo Se houver relatorio parcial, consulte execucoes\homologacao_piloto.
pause
exit /b 1
