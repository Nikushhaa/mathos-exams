# PyInstaller spec — one-folder build (fast start-up, reliable with WebView2).
# Run from the project root:  pyinstaller build/mathos.spec --noconfirm
# Output: dist/MathOS/MathOS.exe

from pathlib import Path

ROOT = Path(SPECPATH).parent

a = Analysis(
    [str(ROOT / "mathos" / "__main__.py")],
    pathex=[str(ROOT)],
    datas=[
        (str(ROOT / "content"), "content"),
        (str(ROOT / "ui"), "ui"),
    ],
    hiddenimports=[
        "webview.platforms.edgechromium",
        "webview.platforms.winforms",
        "clr",
    ],
    excludes=["tkinter", "matplotlib", "PyQt5", "PyQt6", "PySide2", "PySide6", "pytest", "playwright"],
    noarchive=False,
)

pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="MathOS",
    icon=str(ROOT / "build" / "assets" / "mathos.ico"),
    console=False,          # windowed app — logs go to %APPDATA%\MathOS\logs
    upx=False,
)

coll = COLLECT(exe, a.binaries, a.datas, strip=False, upx=False, name="MathOS")
