@echo off
cd /d "%~dp0"
where py >nul 2>nul
if errorlevel 1 (python DigiMarket.pyz) else (py -3 DigiMarket.pyz)
if errorlevel 1 pause
