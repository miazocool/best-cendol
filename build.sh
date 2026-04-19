#!/usr/bin/env bash
# build.sh — Build Angular + copy dist to static (Linux/Mac)
# Use this to prepare the static/ folder before running PyInstaller on Windows.
set -e

echo ""
echo " ============================================"
echo "   PayrollPro  |  Build Script (Linux/Mac)"
echo " ============================================"
echo ""

# ── Step 1: Build Angular ─────────────────────────────────────────────────────
echo "[1/3] Building Angular frontend (production)..."
cd frontend
npm run build -- --configuration production
cd ..
echo " Done."
echo ""

# ── Step 2: Copy dist to static/ ─────────────────────────────────────────────
echo "[2/3] Copying dist into static/..."
rm -rf static/
cp -r frontend/dist/best-cendol/ static/
echo " Done."
echo ""

# ── Step 3: Smoke-test Flask can find static files ───────────────────────────
echo "[3/3] Verifying static/index.html exists..."
if [ ! -f static/index.html ]; then
    echo " ERROR: static/index.html not found — check Angular outputPath in angular.json"
    exit 1
fi
echo " Found: static/index.html"
echo ""
echo " ============================================"
echo "   Angular dist is ready in static/"
echo ""
echo "   To run locally:       python app.py"
echo "   To package as .exe:   run build.bat on a Windows machine"
echo " ============================================"
echo ""
