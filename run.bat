@echo off
set "PROJECT_DIR=C:\Users\Admin\Documents\smth"

if not exist "%PROJECT_DIR%\.venv\Scripts\Activate.ps1" (
    echo [ERROR] Khong tim thay moi truong .venv tai:
    echo "%PROJECT_DIR%\.venv"
    echo.
    echo Hay kiem tra lai duong dan PROJECT_DIR trong file BAT.
    pause
    exit /b 1
)

cd /d "%PROJECT_DIR%"
echo Dang kich hoat moi truong ao....
powershell.exe -NoLogo -NoExit -ExecutionPolicy Bypass -Command "& { . '.\.venv\Scripts\Activate.ps1' }"
