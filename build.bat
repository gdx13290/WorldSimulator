@echo off
setlocal
python -m pip install --upgrade pip
python -m pip install -r requirements-build.txt
python -m py_compile app.py core.py worldgen.py
pyinstaller --noconfirm --clean WorldSimulator.spec
if errorlevel 1 (
  echo Build failed.
  pause
  exit /b 1
)
echo Build complete: dist\WorldSimulator\WorldSimulator.exe
pause
