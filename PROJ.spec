# -*- mode: python ; coding: utf-8 -*-
"""PyInstaller build specification for the PROJ desktop application.

Default build is --onedir (best for Inno Setup installers: fast startup, no temp
unpacking on every launch). Set PROJ_ONEFILE=1 to build a single-file executable.
"""
import os
import sys
from pathlib import Path

from PyInstaller.building.datastruct import TOC
from PyInstaller.utils.hooks import collect_submodules

ROOT = Path(os.path.abspath(SPECPATH))
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "base.settings")

ONEFILE = os.environ.get("PROJ_ONEFILE", "0") == "1"
VERSION = os.environ.get("PROJ_VERSION", "1.0.0")

staticfiles_dir = ROOT / "staticfiles"
if not (staticfiles_dir / "staticfiles.json").exists():
    raise SystemExit(
        "Bundled static files not found (staticfiles/staticfiles.json). "
        "Run 'python manage.py collectstatic --noinput' before PyInstaller "
        "or use 'python scripts/build_desktop.py'."
    )

datas = [
    (str(ROOT / "PROJ" / "templates"), "PROJ/templates"),
    (str(ROOT / "PROJ" / "static"), "PROJ/static"),
    (str(staticfiles_dir), "staticfiles"),
]

hiddenimports = (
    collect_submodules("base")
    + collect_submodules("PROJ")
    + collect_submodules("webview.dom")
    + collect_submodules("whitenoise")
    + collect_submodules("django.middleware")
    + [
        # Middleware/storage engines referenced only by dotted-string settings.
        "whitenoise.middleware",
        "whitenoise.storage",
        "PIL.Image",
        "PIL.ImageFile",
        "PIL.PngImagePlugin",
        "PIL.JpegImagePlugin",
        "PIL.GifImagePlugin",
        "bottle",
        "proxy_tools",
        "typing_extensions",
    ]
)

if sys.platform == "win32":
    hiddenimports += [
        "webview.platforms.winforms",
        "webview.platforms.edgechromium",
        "webview.platforms.win32",
        "webview.platforms.mshtml",
        "clr",
        "clr_loader",
    ]
elif sys.platform == "darwin":
    hiddenimports += [
        "webview.platforms.cocoa",
        "PyObjCTools.AppHelper",
        "Cocoa",
        "Foundation",
        "WebKit",
        "Quartz",
        "Security",
        "UniformTypeIdentifiers",
        "objc",
    ]

excludes = [
    "tkinter",
    "PyQt5",
    "PyQt6",
    "PySide2",
    "PySide6",
    "gi",
    "IPython",
    "matplotlib",
    "pytest",
    "gunicorn",
]

a = Analysis(
    [str(ROOT / "desktop.py")],
    pathex=[str(ROOT)],
    binaries=[],
    datas=datas,
    hiddenimports=hiddenimports,
    hookpaths=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=excludes,
    noarchive=False,
    optimize=0,
)

# Do not ship the developer's local sqlite database inside the app bundle.
a.datas = TOC(
    entry for entry in a.datas
    if entry[0].replace("\\", "/") not in ("db.sqlite3", "db.sqlite3-wal", "db.sqlite3-shm")
)

pyz = PYZ(a.pure)

version_file = ROOT / "build" / "version_info.txt"
icon_ico = str(ROOT / "packaging" / "icons" / "PROJ.ico")
icon_icns = str(ROOT / "packaging" / "icons" / "PROJ.icns")

exe_kwargs = dict(
    name="PROJ",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=icon_ico if sys.platform == "win32" else icon_icns,
)
if sys.platform == "win32" and version_file.exists():
    exe_kwargs["version"] = str(version_file)

if ONEFILE:
    exe = EXE(
        pyz,
        a.scripts,
        a.binaries,
        a.datas,
        [],
        exclude_binaries=False,
        **exe_kwargs,
    )
    coll = None
else:
    exe = EXE(
        pyz,
        a.scripts,
        [],
        exclude_binaries=True,
        **exe_kwargs,
    )
    coll = COLLECT(
        exe,
        a.binaries,
        a.datas,
        strip=False,
        upx=False,
        upx_exclude=[],
        name="PROJ",
    )

if sys.platform == "darwin":
    target = exe if ONEFILE else coll
    app = BUNDLE(
        target,
        name="PROJ.app",
        icon=icon_icns,
        bundle_identifier="by.bseu.proj",
        info_plist={
            "CFBundleName": "PROJ",
            "CFBundleDisplayName": "PROJ",
            "CFBundleShortVersionString": VERSION,
            "CFBundleVersion": VERSION,
            "NSHighResolutionCapable": True,
        },
    )
