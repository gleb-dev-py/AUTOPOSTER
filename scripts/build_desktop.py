#!/usr/bin/env python3
"""Cross-platform build script for the PROJ desktop app.

Steps:
  1. (optional) Install requirements from requirements-desktop.txt
  2. Collect static assets for WhiteNoise (staticfiles/staticfiles.json)
  3. Write Windows version-info resource from base.__version__
  4. Build with PyInstaller (PROJ.spec)
  5. Smoke-test the frozen binary with --self-test in a temporary data dir
  6. On Windows (or when Inno Setup is available), build the .exe installer
"""
from __future__ import annotations

import argparse
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from base import __version__  # noqa: E402


def run(cmd: list[str], env: dict[str, str] | None = None) -> None:
    print("+", " ".join(str(c) for c in cmd), flush=True)
    subprocess.run([str(c) for c in cmd], cwd=ROOT, env=env, check=True)


def write_version_info(version: str) -> Path:
    parts = (version.split(".") + ["0", "0", "0", "0"])[:4]
    nums = tuple(int("".join(ch for ch in p if ch.isdigit()) or 0) for p in parts)
    build_dir = ROOT / "build"
    build_dir.mkdir(parents=True, exist_ok=True)
    out = build_dir / "version_info.txt"
    out.write_text(
        f"""# UTF-8
VSVersionInfo(
  ffi=FixedFileInfo(
    filevers={nums},
    prodvers={nums},
    mask=0x3f,
    flags=0x0,
    OS=0x40004,
    fileType=0x1,
    subtype=0x0,
    date=(0, 0)
  ),
  kids=[
    StringFileInfo([
      StringTable(
        '040904B0',
        [
          StringStruct('CompanyName', 'PROJ'),
          StringStruct('FileDescription', 'PROJ Desktop Application'),
          StringStruct('FileVersion', '{version}'),
          StringStruct('InternalName', 'PROJ'),
          StringStruct('OriginalFilename', 'PROJ.exe'),
          StringStruct('ProductName', 'PROJ'),
          StringStruct('ProductVersion', '{version}')
        ]
      )
    ]),
    VarFileInfo([VarStruct('Translation', [1033, 1200])])
  ]
)
""",
        encoding="utf-8",
    )
    return out


def find_frozen_executable(onefile: bool) -> Path:
    if sys.platform == "win32":
        exe = ROOT / "dist" / "PROJ.exe" if onefile else ROOT / "dist" / "PROJ" / "PROJ.exe"
    elif sys.platform == "darwin" and not onefile:
        app_bin = ROOT / "dist" / "PROJ.app" / "Contents" / "MacOS" / "PROJ"
        exe = app_bin if app_bin.exists() else ROOT / "dist" / "PROJ" / "PROJ"
    elif sys.platform == "darwin" and onefile:
        app_bin = ROOT / "dist" / "PROJ.app" / "Contents" / "MacOS" / "PROJ"
        exe = app_bin if app_bin.exists() else ROOT / "dist" / "PROJ"
    else:
        exe = ROOT / "dist" / ("PROJ" if onefile else "PROJ/PROJ")
    if not exe.exists():
        raise FileNotFoundError(f"Built executable not found: {exe}")
    return exe


def find_iscc() -> str | None:
    found = shutil.which("ISCC") or shutil.which("iscc")
    if found:
        return found
    if sys.platform == "win32":
        for env_key in ("ProgramFiles(x86)", "ProgramFiles", "LOCALAPPDATA"):
            pf = os.environ.get(env_key)
            if pf:
                candidate = Path(pf) / "Inno Setup 6" / "ISCC.exe"
                if candidate.exists():
                    return str(candidate)
    return None


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--onefile", action="store_true", help="Build a single-file executable")
    parser.add_argument("--skip-install", action="store_true", help="Do not run pip install")
    parser.add_argument("--skip-test", action="store_true", help="Skip running frozen --self-test")
    parser.add_argument("--installer", action="store_true", help="Also build Inno Setup installer (.exe)")
    parser.add_argument("--clean", action="store_true", help="Remove dist/ and build/ before building")
    args = parser.parse_args()

    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "base.settings")
    os.environ["PROJ_VERSION"] = __version__
    os.environ["PROJ_ONEFILE"] = "1" if args.onefile else "0"

    if args.clean:
        for folder in ("dist", "build", "dist_installer"):
            shutil.rmtree(ROOT / folder, ignore_errors=True)

    py = sys.executable
    if not args.skip_install:
        run([py, "-m", "pip", "install", "-r", "requirements-desktop.txt"])

    # Icons are committed to the repo; regenerate if missing.
    if not (ROOT / "packaging" / "icons" / "PROJ.ico").exists():
        run([py, "scripts/make_icons.py"])

    # Static files are collected into staticfiles/ and bundled by PROJ.spec.
    if (ROOT / "staticfiles").exists():
        shutil.rmtree(ROOT / "staticfiles")
    env = os.environ.copy()
    env["DJANGO_DEBUG"] = "0"
    run([py, "manage.py", "collectstatic", "--noinput"], env=env)

    write_version_info(__version__)

    run([py, "-m", "PyInstaller", "--noconfirm", "--clean", "PROJ.spec"], env=env)

    exe = find_frozen_executable(args.onefile)
    print(f"Built executable: {exe}", flush=True)

    if not args.skip_test:
        with tempfile.TemporaryDirectory(prefix="proj-selftest-") as tmp:
            run([str(exe), "--self-test", "--data-dir", tmp])
        print("Frozen executable self-test PASSED.", flush=True)

    if args.installer:
        iscc = find_iscc()
        if not iscc:
            if sys.platform == "win32":
                raise SystemExit("Inno Setup 6 (ISCC.exe) not found. Install it: choco install innosetup")
            print("ISCC not found: skipping installer (available on Windows builds).")
        else:
            iss = ROOT / "packaging" / "PROJ.iss"
            run([iscc, f"/DAppVersion={__version__}", f"/DOneFile={'1' if args.onefile else '0'}", str(iss)])
            print(f"Installer written to {ROOT / 'dist_installer'}", flush=True)

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
