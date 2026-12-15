@echo off
cd /d "%~dp0"
".venv\Scripts\python.exe" scripts\configure_local_database.py
if errorlevel 1 echo.
if errorlevel 1 echo Setup failed. Read the message above, then press any key.
if errorlevel 1 pause
