@echo off
chcp 65001 >nul
cd /d "%~dp0"
title Yuki

rem Ollama arka planda calismiyorsa baslat.
curl -s http://127.0.0.1:11434 >nul 2>nul
if errorlevel 1 (
  echo Ollama baslatiliyor...
  start "" /min ollama serve
  timeout /t 5 /nobreak >nul
)

echo Yuki aciliyor. Kapatmak icin bu pencereyi kapat.
python -m yuki web
pause
