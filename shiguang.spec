# PyInstaller spec: pyinstaller shiguang.spec
import os

datas = [('rules.json', '.'), ('logo.ico', '.')]
for name in ('ffmpeg.exe', 'ffprobe.exe'):
    path = os.path.join('tools', name)
    if os.path.exists(path):
        datas.append((path, 'tools'))

a = Analysis(
    ['app.py'],
    pathex=[],
    binaries=[],
    datas=datas,
    hiddenimports=[],
    hookspath=[],
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
)
pyz = PYZ(a.pure)
exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name='ShiguangMedia',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    console=False,
    icon='logo.ico',
)
coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=False,
    name='ShiguangMedia',
)
