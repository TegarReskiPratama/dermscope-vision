@echo off
chcp 65001 >nul
setlocal
cd /d "%~dp0"
title Pasang bobot DermScope Vision

if "%~1"=="" (
    echo Seret 01_da4ec591c01c_penuh.zip atau folder run ke ikon pasang_bobot.bat.
    pause
    exit /b 1
)
if not exist ".venv\siap.txt" (
    echo Jalankan jalankan.bat satu kali lebih dahulu supaya pustakanya terpasang.
    pause
    exit /b 1
)

echo [1/3] Memeriksa dan memasang bobot dari:
echo       "%~1"
".venv\Scripts\python.exe" tools\prepare_assets.py --source "%~1" --rilis
if errorlevel 2 goto gagal

echo.
echo [2/3] Mengalibrasi penolakan gambar. Langkah ini mengunduh sekitar 450 MB foto berlisensi terbuka.
".venv\Scripts\python.exe" tools\calibrate_ood.py --data-terbuka
if errorlevel 1 goto gagal

echo.
echo [3/3] Memeriksa seluruh proyek.
".venv\Scripts\python.exe" tools\verify_project.py
if errorlevel 1 goto gagal

echo.
echo Bobot siap. Jalankan jalankan.bat untuk membuka aplikasi.
echo Salinan bobot untuk GitHub Release ada di folder rilis.
pause
exit /b 0

:gagal
echo.
echo Ada langkah yang belum berhasil. Baca pesan di atas. Tidak ada bobot pengganti yang dipasang.
pause
exit /b 1
