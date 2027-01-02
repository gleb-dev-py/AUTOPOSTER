#!/usr/bin/env python3
"""Desktop entry point for the PROJ PC application.

Starts Django on 127.0.0.1 (localhost only), applies database migrations and opens
a native desktop window (pywebview). If a native window cannot be opened, it falls
back to the default web browser.
"""
from __future__ import annotations

import argparse
import logging
from logging.handlers import RotatingFileHandler
import os
from pathlib import Path
import sys
import threading
import traceback
import urllib.request
import webbrowser

# In a Windows --noconsole build sys.stdout / sys.stderr are None. Several
# third-party libraries write to them unconditionally, so redirect to devnull.
if sys.stdout is None:
    sys.stdout = open(os.devnull, "w", encoding="utf-8")
if sys.stderr is None:
    sys.stderr = open(os.devnull, "w", encoding="utf-8")

APP_NAME = "PROJ"
APP_TITLE = "Кафедра «Экономика АПК и природопользования» — Мероприятия"

logger = logging.getLogger("proj.desktop")
_FAULT_LOG_HANDLE = None


def get_default_data_dir() -> Path:
    if sys.platform == "win32":
        root = os.environ.get("LOCALAPPDATA")
        base = Path(root) if root else Path.home() / "AppData" / "Local"
        return base / APP_NAME
    if sys.platform == "darwin":
        return Path.home() / "Library" / "Application Support" / APP_NAME
    return Path(os.environ.get("XDG_DATA_HOME", str(Path.home() / ".local" / "share"))) / APP_NAME


def setup_logging(data_dir: Path) -> None:
    global _FAULT_LOG_HANDLE
    log_dir = data_dir / "logs"
    log_dir.mkdir(parents=True, exist_ok=True)

    try:
        import faulthandler

        _FAULT_LOG_HANDLE = open(log_dir / "fault.log", "a", encoding="utf-8")
        faulthandler.enable(file=_FAULT_LOG_HANDLE)
    except Exception:
        pass
    handler = RotatingFileHandler(
        log_dir / "desktop.log", maxBytes=1_000_000, backupCount=3, encoding="utf-8"
    )
    formatter = logging.Formatter("%(asctime)s [%(levelname)s] %(name)s: %(message)s")
    handler.setFormatter(formatter)

    root = logging.getLogger()
    root.setLevel(logging.INFO)
    root.addHandler(handler)

    stream = logging.StreamHandler(sys.stderr)
    stream.setFormatter(formatter)
    stream.setLevel(logging.WARNING)
    root.addHandler(stream)


def show_error_dialog(message: str) -> None:
    """Best-effort native error dialog for windowless (--noconsole) builds."""
    try:
        if sys.platform == "win32":
            import ctypes

            ctypes.windll.user32.MessageBoxW(None, message, f"{APP_NAME} — ошибка запуска", 0x10)
        elif sys.platform == "darwin":
            import subprocess

            safe = " ".join(message.split()).replace("\\", "\\\\").replace('"', '\\"')[:800]
            subprocess.run(
                ["osascript", "-e", f'display alert "{APP_NAME}" message "{safe}" as critical'],
                check=False,
                timeout=30,
            )
    except Exception:
        logger.exception("Could not display error dialog")


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=f"{APP_NAME} desktop application")
    parser.add_argument("--port", type=int, default=0, help="Local port to listen on (0 = auto)")
    parser.add_argument("--data-dir", type=str, default=None, help="Directory for database/media/logs")
    parser.add_argument(
        "--browser", action="store_true", help="Open in the system browser instead of a native window"
    )
    parser.add_argument(
        "--no-window",
        action="store_true",
        help="Only run the local server (do not open a window or browser)",
    )
    parser.add_argument(
        "--self-test",
        action="store_true",
        help="Run startup + HTTP smoke checks and exit (used by automated builds)",
    )
    return parser.parse_args(argv)


def initialize_django() -> None:
    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "base.settings")
    import django

    django.setup()

    from django.core.management import call_command

    call_command("migrate", interactive=False, verbosity=0)
    try:
        call_command("seed_examples", verbosity=0)
    except Exception:
        logger.exception("Could not seed example events")

    if os.environ.get("DJANGO_SUPERUSER_PASSWORD"):
        try:
            call_command("createsuperuser", interactive=False, verbosity=0)
        except Exception:
            logger.info("Superuser was not created (it may already exist).")


def create_server(host: str, port: int):
    from socketserver import ThreadingMixIn
    from wsgiref.simple_server import WSGIRequestHandler, WSGIServer, make_server

    from base.wsgi import application

    class ThreadedWSGIServer(ThreadingMixIn, WSGIServer):
        daemon_threads = True
        block_on_close = False
        allow_reuse_address = True

    class RequestHandler(WSGIRequestHandler):
        def log_message(self, fmt, *args):
            logger.debug("%s - %s", self.address_string(), fmt % args)

        def log_exception(self, exc_info):
            logger.error("Request error: %s", "".join(traceback.format_exception(*exc_info)))

    server = make_server(host, port, application, server_class=ThreadedWSGIServer, handler_class=RequestHandler)
    thread = threading.Thread(target=server.serve_forever, name="wsgi-server", daemon=True)
    thread.start()
    return server


def fetch(url: str) -> tuple[int, bytes]:
    with urllib.request.urlopen(url, timeout=15) as response:
        return response.status, response.read()


def run_self_test(base_url: str, data_dir: Path) -> None:
    from django.conf import settings
    from django.db import connection
    from django.templatetags.static import static as static_url

    from PROJ.models import Event, PostedText

    logger.info("self-test: checking db tables")
    tables = set(connection.introspection.table_names())
    for model in (Event, PostedText):
        if model._meta.db_table not in tables:
            raise RuntimeError(f"Database table missing after migrate: {model._meta.db_table}")

    logger.info("self-test: fetching /")
    status, body = fetch(base_url + "/")
    assert status == 200, f"GET / returned {status}"
    assert "Кафедра".encode("utf-8") in body, "Main page did not render expected heading"

    logger.info("self-test: fetching /admin/login/")
    status, body = fetch(base_url + "/admin/login/")
    assert status == 200, f"GET /admin/login/ returned {status}"

    logger.info("self-test: fetching static logo")
    logo_path = static_url("PROJ/logo.png")
    status, body = fetch(base_url + logo_path)
    assert status == 200 and body.startswith(b"\x89PNG"), f"Static logo failed ({logo_path}, {status})"

    media_root = Path(settings.MEDIA_ROOT)
    media_root.mkdir(parents=True, exist_ok=True)
    probe = media_root / "_selftest_probe.txt"
    probe.write_text("media-ok", encoding="utf-8")
    try:
        status, body = fetch(base_url + settings.MEDIA_URL + probe.name)
        assert status == 200 and body == b"media-ok", f"Media serving failed ({status})"
    finally:
        probe.unlink(missing_ok=True)

    # Confirm database really lives in the chosen writable data directory.
    db_name = Path(settings.DATABASES["default"]["NAME"]).resolve()
    assert db_name.is_relative_to(data_dir.resolve()), f"DB outside data dir: {db_name}"

    # Confirm pywebview and its bundled JS/native dependencies are present.
    logger.info("self-test: checking pywebview")
    import importlib.resources
    import webview

    api_js = importlib.resources.files("webview").joinpath("js/api.js")
    assert api_js.is_file(), "pywebview js/api.js missing from bundle"
    if sys.platform == "win32":
        import clr  # noqa: F401
        from webview.util import interop_dll_path

        lib_dir = Path(webview.__file__).resolve().parent / "lib"
        assert (lib_dir / "Microsoft.Web.WebView2.Core.dll").exists(), "WebView2 DLL missing"
        loader_dir = Path(interop_dll_path("win-x64"))
        assert (loader_dir / "WebView2Loader.dll").exists(), f"WebView2Loader.dll missing in {loader_dir}"
        interop_dll_path("WebBrowserInterop.dll")
    elif sys.platform == "darwin":
        # Import PyObjC frameworks without initializing NSApplication, which
        # aborts when a binary is launched directly from a shell instead of
        # LaunchServices (open PROJ.app).
        import AppKit  # noqa: F401
        import Foundation  # noqa: F401
        import WebKit  # noqa: F401

    print(f"SELF-TEST OK: {base_url} (db={db_name}, static={logo_path})", flush=True)


def run_gui(base_url: str) -> None:
    import webview

    webview.create_window(
        APP_TITLE,
        base_url,
        width=1200,
        height=850,
        min_size=(800, 600),
        background_color="#f4f7f5",
    )
    webview.start()


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)

    data_dir = (
        Path(args.data_dir).expanduser().resolve()
        if args.data_dir
        else get_default_data_dir()
    )
    data_dir.mkdir(parents=True, exist_ok=True)
    os.environ["PROJ_DATA_DIR"] = str(data_dir)

    setup_logging(data_dir)
    logger.info("Starting %s (frozen=%s, data_dir=%s)", APP_NAME, getattr(sys, "frozen", False), data_dir)

    server = None
    try:
        initialize_django()
        server = create_server("127.0.0.1", args.port)
        base_url = f"http://127.0.0.1:{server.server_address[1]}/"
        logger.info("Server listening at %s", base_url)

        if args.self_test:
            run_self_test(base_url, data_dir)
            return 0

        if args.no_window:
            print(f"{APP_NAME} running at {base_url} (press Ctrl+C to stop)", flush=True)
            threading.Event().wait()
            return 0

        if args.browser:
            webbrowser.open(base_url)
            threading.Event().wait()
            return 0

        try:
            run_gui(base_url)
        except Exception:
            logger.exception("Native window failed; falling back to web browser")
            show_error_dialog(
                "Не удалось открыть встроенное окно. Приложение будет открыто в браузере."
            )
            webbrowser.open(base_url)
            threading.Event().wait()
        return 0
    except KeyboardInterrupt:
        return 0
    except Exception as exc:
        logger.error("Fatal startup error:\n%s", traceback.format_exc())
        show_error_dialog(f"{type(exc).__name__}: {exc}\n\nПодробности: {data_dir / 'logs' / 'desktop.log'}")
        return 1
    finally:
        if server is not None:
            try:
                server.shutdown()
                server.server_close()
            except Exception:
                pass


if __name__ == "__main__":
    code = main()
    # Ensure lingering non-daemon threads (CLR, GUI helpers) never keep a closed app alive.
    os._exit(code)
