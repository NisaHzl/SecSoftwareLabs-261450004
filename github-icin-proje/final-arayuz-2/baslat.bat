@echo off
chcp 65001 >nul
title Hibrit Network IDS
cd /d "%~dp0"

rem baslat.bat - Arayüzü çift tıklayınca açar (Windows)
rem   1. İlk açılışta gerekli paketleri .venv klasörüne kurar. İnternet bir tek burada lazım.
rem   2. sunucu.py dosyasını çalıştırır, sayfa tarayıcıda kendiliğinden açılır.

rem "py" Windows'taki Python'un kendi komutu. Yoksa "python" deniyoruz.
set "PYTHON_KOMUTU=py -3"
where py >nul 2>nul
if errorlevel 1 set "PYTHON_KOMUTU=python"

if not exist ".venv\kuruldu" (
    echo.
    echo   İlk açılış: gerekli paketler kuruluyor. Birkaç dakika sürebilir, bir daha sormayacak.
    echo.
    %PYTHON_KOMUTU% -m venv .venv
    if errorlevel 1 (
        echo.
        echo   Python bulunamadı. python.org adresinden kurup yeniden deneyin.
        pause
        exit /b 1
    )
    ".venv\Scripts\python.exe" -m pip install --disable-pip-version-check -r "..\final-project\requirements.txt"
    if errorlevel 1 (
        echo.
        echo   Paketler kurulamadı. İnternet bağlantısını kontrol edip yeniden deneyin.
        pause
        exit /b 1
    )
    echo tamam> ".venv\kuruldu"
)

set "PYTHONUTF8=1"
".venv\Scripts\python.exe" sunucu.py %*
if errorlevel 1 pause
