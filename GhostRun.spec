# -*- mode: python ; coding: utf-8 -*-
import os
from PyInstaller.utils.hooks import collect_data_files

datas = collect_data_files("customtkinter")
if os.path.isfile("icon.ico"):
    datas += [("icon.ico", ".")]

a = Analysis(
    ["GhostRun.py"],
    pathex=[], binaries=[], datas=datas,
    hiddenimports=[], hookspath=[], runtime_hooks=[],
    excludes=["PIL", "Pillow", "numpy", "pandas", "matplotlib", "scipy",
              "PyQt5", "PyQt6", "PySide2", "PySide6", "wx", "pytest", "IPython"],
    noarchive=False,
)
pyz = PYZ(a.pure)
exe = EXE(
    pyz, a.scripts, a.binaries, getattr(a, "zipfiles", []), a.datas, [],
    name="GhostRun",
    debug=False, strip=False, upx=False,
    upx_exclude=["vcruntime140.dll", "python3*.dll"],
    runtime_tmpdir=None,
    console=False,
    icon="icon.ico" if os.path.isfile("icon.ico") else None,
    version="version_info.txt" if os.path.isfile("version_info.txt") else None,
)
