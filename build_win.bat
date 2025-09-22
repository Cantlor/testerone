@echo off
setlocal

REM === конфиг ===
set APP_NAME=SmartProgrammer
set ENTRYPOINT=run.py
set ICON=icon.ico

REM Путь к проекту (папка батника)
set PROJ_DIR=%~dp0

REM === python (локальный .venv если есть) ===
set PYTHON=%PROJ_DIR%.venv\Scripts\python.exe
if not exist "%PYTHON%" set PYTHON=python

echo [i] Python: %PYTHON%
echo [i] App:    %APP_NAME% (one-file)
echo [i] Entry:  %ENTRYPOINT%

REM === deps === (НЕ глушим вывод, чтобы видеть ошибки)
"%PYTHON%" -m pip install -U pip wheel
REM ВАЖНО: в requirements.txt убери certifi==2025.7.31 или замени на:
REM certifi>=2024.8.30,<2026.0
"%PYTHON%" -m pip install -U -r "%PROJ_DIR%requirements.txt"
"%PYTHON%" -m pip install -U pyinstaller Pillow PyQt5-sip

REM === clean ===
if exist "%PROJ_DIR%build" rmdir /s /q "%PROJ_DIR%build"
if exist "%PROJ_DIR%dist"  rmdir /s /q "%PROJ_DIR%dist"
if exist "%PROJ_DIR%%APP_NAME%.spec" del /f /q "%PROJ_DIR%%APP_NAME%.spec"

REM === найти DLL miniupnpc (если установлена как отдельная DLL) ===
set MINIUPNPC_DLL=
for %%F in ("%PROJ_DIR%.venv\Lib\site-packages\miniupnpc*.dll") do (
    set MINIUPNPC_DLL=%%F
)
if not defined MINIUPNPC_DLL (
    REM иногда DLL кладут с хешем в имени
    for %%F in ("%PROJ_DIR%.venv\Lib\site-packages\miniupnpc-*.dll") do (
        set MINIUPNPC_DLL=%%F
    )
)

REM Сформировать доп. ключ для PyInstaller под DLL miniupnpc
set MINIUPNPC_FLAG=
if defined MINIUPNPC_DLL (
    set MINIUPNPC_FLAG=--add-binary "%MINIUPNPC_DLL%;."
    echo [i] miniupnpc DLL: %MINIUPNPC_DLL%
) else (
    echo [!] miniupnpc DLL не найдена. Пропускаю явное добавление.
)

REM === build (ONE-FILE) ===
pyinstaller ^
  --noconfirm --clean ^
  --onefile ^
  --windowed ^
  --name "%APP_NAME%" ^
  --icon "%ICON%" ^
  --add-data "themes;themes" ^
  --add-data "icon.ico;." ^
  %MINIUPNPC_FLAG% ^
  --collect-all PyQt5 ^
  --hidden-import utils ^
  --hidden-import stun ^
  --hidden-import serial.tools.list_ports ^
  --hidden-import pymodbus ^
  --hidden-import PyQt5.sip ^
  "%ENTRYPOINT%"

echo.
echo [✓] Готово: dist\%APP_NAME%.exe
echo.
pause
endlocal
ы