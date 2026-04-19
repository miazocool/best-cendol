@echo off
setlocal enabledelayedexpansion

echo.
echo  ============================================
echo    PayrollPro  ^|  Build ^& Package Script
echo  ============================================
echo.

REM ── Step 1: Build Angular frontend ─────────────────────────────────────────
echo [1/5] Building Angular frontend (production)...
cd frontend
call npm run build -- --configuration production
if %errorlevel% neq 0 (
    echo.
    echo  ERROR: Angular build failed. Check the output above.
    pause
    exit /b 1
)
cd ..
echo  Done.
echo.

REM ── Step 2: Copy dist to static folder ─────────────────────────────────────
echo [2/5] Copying dist into static\...
if exist static (
    rmdir /s /q static
)

REM Angular 17 with browser builder outputs directly to dist/best-cendol
xcopy /e /i /q frontend\dist\best-cendol static
if %errorlevel% neq 0 (
    echo.
    echo  ERROR: Failed to copy Angular dist. Ensure the build succeeded.
    pause
    exit /b 1
)
echo  Done.
echo.

REM ── Step 3: Install Python dependencies ────────────────────────────────────
echo [3/5] Installing Python dependencies...
pip install -r requirements.txt -q
if %errorlevel% neq 0 (
    echo.
    echo  ERROR: pip install failed.
    pause
    exit /b 1
)
echo  Done.
echo.

REM ── Step 4: Clean previous PyInstaller build ────────────────────────────────
echo [4/5] Cleaning previous build...
if exist build   rmdir /s /q build
if exist dist    rmdir /s /q dist
echo  Done.
echo.

REM ── Step 5: Run PyInstaller ─────────────────────────────────────────────────
echo [5/5] Packaging with PyInstaller...
pyinstaller payroll.spec --clean --noconfirm
if %errorlevel% neq 0 (
    echo.
    echo  ERROR: PyInstaller failed. Check the output above.
    pause
    exit /b 1
)

echo.
echo  ============================================
echo    Build COMPLETE!
echo.
echo    Executable : dist\PayrollPro.exe
echo    Database   : created in data\ on first run
echo  ============================================
echo.
pause
