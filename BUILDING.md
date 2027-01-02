# Building the PROJ Windows installer

PROJ is packaged as a Windows desktop app with **PyInstaller** and wrapped into a
standard per-user Windows installer (`PROJ-Setup-<version>.exe`) with **Inno Setup 6**.

What the installed app does:
- Runs Django locally on `127.0.0.1` (localhost only — not reachable from the network).
- Opens in a native desktop window (pywebview / Edge WebView2, preinstalled on Windows 10/11), falling back to the default browser if a native window cannot be opened.
- Stores its SQLite database, uploaded images and logs per user in `%LOCALAPPDATA%\PROJ` (outside `Program Files`, so no admin rights or write-permission problems).
- Preserves user data across upgrades; uninstalling removes the program files and shortcuts.

> **Note on PyInstaller:** PyInstaller does not cross-compile. A Windows `.exe` must be built **on Windows** (either on a Windows PC or on GitHub's `windows-latest` runner).

## Option 1 — Get the installer from GitHub Actions (no Windows PC setup needed)

A workflow is included at `.github/workflows/build-windows.yml`.

Push the code to GitHub from a machine with network access:

```bash
git add .
git commit -m "Add PyInstaller Windows desktop packaging"
git push origin main
```

Then on GitHub:
1. Open the repository → **Actions** tab → **Build Windows Installer**.
2. Open the latest run and download the artifact **`PROJ-Windows-Installer`**.
   (Or push a version tag, e.g. `git tag v1.0.0 && git push origin v1.0.0`, to attach `PROJ-Setup-1.0.0.exe` directly to a GitHub Release.)
3. Unzip the artifact — inside is **`PROJ-Setup-1.0.0.exe`**. Give that file to Windows users.

## Option 2 — Build locally on Windows 10/11 (x64)

Prerequisites:
- Python 3.13 x64 installed from python.org ("Add python.exe to PATH" checked).

Steps:
1. Copy this repository to the Windows PC.
2. Double-click **`build_windows.bat`** (or run it in Command Prompt).
   It creates `.venv`, installs dependencies, finds or installs Inno Setup 6 via `winget`, collects static files, builds with PyInstaller, runs a self-test of the built `PROJ.exe` in a temp folder, and compiles the installer.
3. Find the installer at:

   ```
   dist_installer\PROJ-Setup-1.0.0.exe
   ```

### Command-line equivalent

```powershell
py -3.13 -m venv .venv
.venv\Scripts\python -m pip install -r requirements-desktop.txt
.venv\Scripts\python scripts\build_desktop.py --skip-install --installer --clean
```

Useful flags for `scripts/build_desktop.py`:
- `--onefile` — build a single-file `PROJ.exe` instead of a folder (slower startup; installer packs it with `/DOneFile=1` automatically).
- `--skip-install` — skip `pip install` (already installed).
- `--skip-test` — skip running the frozen `--self-test`.

### Manual installer compilation (if PyInstaller is already built)

```powershell
& "C:\Program Files (x86)\Inno Setup 6\ISCC.exe" /DAppVersion=1.0.0 /DOneFile=0 packaging\PROJ.iss
```

## Running modes of `PROJ.exe`

- `PROJ.exe` — native desktop window (default).
- `PROJ.exe --browser` — open in system browser.
- `PROJ.exe --self-test` — run automated checks and exit with code 0 on success (exit 1 on failure; logs in `%LOCALAPPDATA%\PROJ\logs\desktop.log`).

## Versioning

Version is defined in `base/__init__.py` (`__version__ = "1.0.0"`). It is embedded into the `.exe` metadata and into the installer filename `PROJ-Setup-<version>.exe`. Bump it before tagging a release.
