# -*- mode: python ; coding: utf-8 -*-
from pathlib import Path
from PyInstaller.utils.hooks import collect_submodules
ROOT = Path(SPECPATH); ASSETS = ROOT / 'assets'
a = Analysis([str(ROOT / 'app.py')], pathex=[str(ROOT)], binaries=[], datas=[(str(ASSETS), 'assets')], hiddenimports=collect_submodules('tkinter'), hookspath=[], hooksconfig={}, runtime_hooks=[], excludes=[], noarchive=False)
pyz = PYZ(a.pure)
exe = EXE(pyz, a.scripts, a.binaries, a.datas, [], name='WorldSimulator', debug=False, bootloader_ignore_signals=False, strip=False, upx=False, console=False)
