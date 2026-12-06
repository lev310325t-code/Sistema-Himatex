@echo off
cd /d "%~dp0backend"
py -3.13 -m venv .venv
if errorlevel 1 goto error
.venv\Scripts\python.exe -m pip install -r requirements-lock.txt
if errorlevel 1 goto error
.venv\Scripts\python.exe configure.py
if errorlevel 1 goto error
.venv\Scripts\alembic.exe upgrade head
if errorlevel 1 goto error
.venv\Scripts\python.exe -m app.create_admin
pause
exit /b
:error
echo No se completo la instalacion. Revisa el mensaje anterior. No borres tu base anterior.
pause
