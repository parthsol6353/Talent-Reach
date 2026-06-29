# -*- mode: python ; coding: utf-8 -*-
import os
import sys

from PyInstaller.utils.hooks import collect_all

python_base = sys.base_prefix
python_dlls = os.path.join(python_base, 'DLLs')
python_tcl = os.path.join(python_base, 'tcl')
python_tkinter = os.path.join(python_base, 'Lib', 'tkinter')

datas = []
binaries = []
hiddenimports = []
tmp_ret = collect_all('selenium')
datas += tmp_ret[0]; binaries += tmp_ret[1]; hiddenimports += tmp_ret[2]

hiddenimports += [
    '_tkinter',
    'tkinter',
    'tkinter.ttk',
    'tkinter.messagebox',
    'tkinter.filedialog',
]

datas += [
    (os.path.join(python_tcl, 'tcl8.6'), '_tcl_data'),
    (os.path.join(python_tcl, 'tk8.6'), '_tk_data'),
    (python_tkinter, 'tkinter'),
]

binaries += [
    (os.path.join(python_dlls, '_tkinter.pyd'), '.'),
    (os.path.join(python_dlls, 'tcl86t.dll'), '.'),
    (os.path.join(python_dlls, 'tk86t.dll'), '.'),
]


a = Analysis(
    ['launcher.py'],
    pathex=[],
    binaries=binaries,
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[
        'matplotlib',
        'scipy',
        'torch',
        'torchvision',
        'torchaudio',
        'lightning',
        'pytorch_lightning',
        'tensorflow',
        'numba',
        'llvmlite',
        'sqlalchemy',
        'sympy',
        'sklearn',
    ],
    noarchive=False,
    optimize=0,
)
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name='Talent Reach Debug',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    console=True,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
)
coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=True,
    upx_exclude=[],
    name='Talent Reach Debug',
)


