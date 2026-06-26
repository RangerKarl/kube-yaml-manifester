# PyInstaller spec for GUI Manifester (Windows portable .exe).
# Build: pyinstaller gui-manifester.spec --noconfirm
# Or:    .\scripts\build.ps1

from pathlib import Path

from PyInstaller.utils.hooks import collect_data_files, collect_dynamic_libs

block_cipher = None
root = Path(SPECPATH)

# Widgets-only app: avoid collect_all(PySide6) which pulls WebEngine, 3D, etc.
datas = collect_data_files(
    "PySide6",
    includes=[
        "**/plugins/platforms/**",
        "**/plugins/styles/**",
        "**/plugins/imageformats/**",
        "**/plugins/iconengines/**",
        "**/translations/**",
    ],
)
binaries = collect_dynamic_libs("PySide6")

hiddenimports = [
    "gui_manifester",
    "gui_manifester.models",
    "gui_manifester.models.app_config",
    "gui_manifester.generators",
    "gui_manifester.generators.resources",
    "gui_manifester.ui",
    "gui_manifester.ui.main_window",
    "gui_manifester.ui.widgets",
]

a = Analysis(
    [str(root / "src" / "gui_manifester" / "main.py")],
    pathex=[str(root / "src")],
    binaries=binaries,
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[
        "PySide6.QtWebEngine",
        "PySide6.QtWebEngineCore",
        "PySide6.QtWebEngineWidgets",
        "PySide6.QtWebEngineQuick",
        "PySide6.Qt3DAnimation",
        "PySide6.Qt3DCore",
        "PySide6.Qt3DExtras",
        "PySide6.Qt3DInput",
        "PySide6.Qt3DLogic",
        "PySide6.Qt3DRender",
        "PySide6.QtCharts",
        "PySide6.QtDataVisualization",
        "PySide6.QtGraphs",
        "PySide6.QtGraphsWidgets",
        "PySide6.QtMultimedia",
        "PySide6.QtMultimediaWidgets",
        "PySide6.QtLocation",
        "PySide6.QtPositioning",
        "PySide6.QtBluetooth",
        "PySide6.QtNfc",
        "PySide6.QtPdf",
        "PySide6.QtPdfWidgets",
        "PySide6.QtQuick",
        "PySide6.QtQuickWidgets",
        "PySide6.QtQml",
        "PySide6.QtDesigner",
        "PySide6.QtHelp",
        "PySide6.QtSql",
        "PySide6.QtTest",
        "PySide6.QtSvg",
        "PySide6.QtSvgWidgets",
        "PySide6.QtSerialPort",
        "PySide6.QtSerialBus",
        "PySide6.QtSensors",
        "PySide6.QtRemoteObjects",
        "PySide6.QtScxml",
        "PySide6.QtStateMachine",
        "PySide6.QtTextToSpeech",
        "PySide6.QtWebSockets",
        "PySide6.QtWebChannel",
        "PySide6.QtWebView",
        "PySide6.QtHttpServer",
        "PySide6.QtNetworkAuth",
        "PySide6.QtAxContainer",
        "PySide6.QtOpenGL",
        "PySide6.QtOpenGLWidgets",
        "PySide6.QtUiTools",
        "PySide6.QtXml",
        "PySide6.QtSpatialAudio",
        "PySide6.QtCanvasPainter",
    ],
    cipher=block_cipher,
    noarchive=False,
)

pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.zipfiles,
    a.datas,
    [],
    name="GUI-Manifester",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
)
