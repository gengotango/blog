@echo off
cd /d "%~dp0"
py -3 cms_server.py
if errorlevel 1 python cms_server.py
pause
