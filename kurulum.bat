@echo off
chcp 65001 >nul
cd /d "%~dp0"
title Yuki kurulum

where python >nul 2>nul
if errorlevel 1 (
  echo [HATA] Python bulunamadi. https://www.python.org/downloads/ adresinden kur.
  echo Kurarken "Add Python to PATH" kutusunu isaretlemeyi unutma.
  pause
  exit /b 1
)

where ollama >nul 2>nul
if errorlevel 1 (
  echo [HATA] Ollama bulunamadi. https://ollama.com/download adresinden kur.
  pause
  exit /b 1
)

echo ==^> Python kutuphaneleri kuruluyor...
python -m pip install -r requirements.txt
if errorlevel 1 (
  echo [HATA] Kutuphaneler kurulamadi.
  pause
  exit /b 1
)

echo ==^> Model indiriliyor: qwen3.5:0.8b (yaklasik 1 GB)...
ollama pull qwen3.5:0.8b
if errorlevel 1 (
  echo [HATA] Model indirilemedi. Ollama uygulamasi acik mi?
  pause
  exit /b 1
)

echo.
echo Kurulum tamam! Yuki'yi baslatmak icin yuki.bat dosyasina cift tikla.
pause
