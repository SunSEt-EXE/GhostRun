@echo off
setlocal
chcp 65001 >nul
cd /d "%~dp0"
set VER=1.0.0
title GhostRun %VER% - release build

where python >nul 2>nul || goto :fail
if not exist "GhostRun.py" goto :fail
if not exist "GhostRun.spec" goto :fail

where upx >nul 2>nul
if errorlevel 1 echo [!] UPX не найден в PATH - exe будет крупнее

if not exist ".venv" python -m venv .venv
call .venv\Scripts\activate.bat

echo [1/4] Зависимости...
python -m pip install --upgrade pip
python -m pip install --upgrade pyinstaller customtkinter keyboard
if errorlevel 1 goto :fail
python -m pip uninstall -y pillow >nul 2>nul

echo [2/4] Сборка...
taskkill /f /im GhostRun.exe >nul 2>nul
python -m PyInstaller --noconfirm --clean GhostRun.spec
if errorlevel 1 goto :fail
if not exist "dist\GhostRun.exe" goto :fail

echo [3/4] Комплект релиза...
python make_release.py %VER%
if errorlevel 1 goto :fail

for %%A in ("dist\GhostRun.exe") do set /a MB=%%~zA/1048576
echo.
echo [4/4] ГОТОВО: dist\GhostRun.exe  (%MB% МБ)
echo   release\GhostRun.exe + GhostRun.exe.sha256   - ассеты для автообновления
echo   release\GhostRun-%VER%-win64.zip + .sha256   - архив для ручной установки
pause
exit /b 0

:fail
echo СБОРКА НЕ УДАЛАСЬ - смотри вывод выше
pause
exit /b 1