@echo off
title AURORA - Qwen3.5 9B CUDA

set "LLAMA_DIR=C:\Users\Admin\Documents\smth\llama"
set "MODEL=C:\Users\Admin\Documents\smth\models\Qwen3.5-9B-Q4_K_M.gguf"

cd /d "%LLAMA_DIR%"

if not exist "llama-cli.exe" (
    echo ERROR: Khong tim thay llama-cli.exe
    pause
    exit /b 1
)

if not exist "%MODEL%" (
    echo ERROR: Khong tim thay model
    pause
    exit /b 1
)

llama-cli.exe -m "%MODEL%" -dev CUDA0 -ngl 99 -c 12288 -n 256 --jinja

pause