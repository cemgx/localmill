import os
import re
import sys
import time
import atexit
import shutil
import socket
import ctypes
import logging
import secrets
import tempfile
import threading
import subprocess
import webbrowser
from pathlib import Path

# Under pythonw.exe (no console), sys.stdout / sys.stderr are None.
# Redirecting them early prevents Flask/Werkzeug/Click/logging stalls or crashes.
if sys.stdout is None:
    sys.stdout = open(os.devnull, "w", encoding="utf-8")
if sys.stderr is None:
    sys.stderr = open(os.devnull, "w", encoding="utf-8")

from flask import Flask, render_template, request, jsonify, send_file, abort
from werkzeug.serving import make_server

import engines

APP_NAME = "Localmill"
if getattr(sys, "frozen", False):
    BASE_DIR = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(sys.executable)))
else:
    BASE_DIR = os.path.dirname(os.path.abspath(__file__))
ICON_PATH = os.path.join(BASE_DIR, "assets", "localmill.ico")
SESSION_TOKEN = secrets.token_hex(16)
TEMP_UPLOAD_DIR = tempfile.mkdtemp(prefix="localmill_")


def _get_desktop_dir() -> str:
    if os.name == "nt":
        try:
            import winreg
            with winreg.OpenKey(
                winreg.HKEY_CURRENT_USER,
                r"Software\Microsoft\Windows\CurrentVersion\Explorer\User Shell Folders",
            ) as key:
                raw, _ = winreg.QueryValueEx(key, "Desktop")
                expanded = os.path.expandvars(raw)
                if expanded and os.path.isdir(expanded):
                    return expanded
        except Exception:
            pass
    desktop = os.path.join(os.path.expanduser("~"), "Desktop")
    return desktop if os.path.isdir(desktop) else os.path.expanduser("~")


def _get_storage_dir() -> str:
    if os.name == "nt":
        base = os.environ.get("LOCALAPPDATA") or os.path.expanduser("~")
    else:
        base = os.environ.get("XDG_CACHE_HOME") or os.path.join(os.path.expanduser("~"), ".cache")
    path = os.path.join(base, APP_NAME, "webview_profile")
    os.makedirs(path, exist_ok=True)
    return path


DEFAULT_OUTPUT_DIR = os.path.join(_get_desktop_dir(), f"{APP_NAME}_Outputs")

ALLOWED_FILES: set[str] = set()
ALLOWED_DIRS: set[str] = {os.path.abspath(TEMP_UPLOAD_DIR), os.path.abspath(DEFAULT_OUTPUT_DIR)}

atexit.register(lambda: shutil.rmtree(TEMP_UPLOAD_DIR, ignore_errors=True))

logging.getLogger("werkzeug").setLevel(logging.ERROR)

app = Flask(
    __name__,
    template_folder=os.path.join(BASE_DIR, "templates"),
    static_folder=os.path.join(BASE_DIR, "static"),
)
app.config["MAX_CONTENT_LENGTH"] = 8 * 1024 * 1024 * 1024  # 8 GB local limit


def register_file(path: str):
    if path:
        ALLOWED_FILES.add(os.path.abspath(path))


def is_path_allowed(path: str) -> bool:
    abs_p = os.path.abspath(path)
    if abs_p in ALLOWED_FILES:
        return True
    for d in ALLOWED_DIRS:
        try:
            if os.path.commonpath([abs_p, d]) == d:
                return True
        except ValueError:
            continue
    return False


def require_token():
    tok = request.headers.get("X-LV-Token") or request.args.get("token")
    if tok != SESSION_TOKEN:
        abort(403)


def _reveal_path_os(path: str):
    if not path:
        return
    norm = os.path.normpath(path)
    if os.name == "nt":
        if os.path.isdir(norm):
            os.makedirs(norm, exist_ok=True)
            subprocess.Popen(["explorer", norm])
        elif os.path.isfile(norm):
            subprocess.Popen(["explorer", "/select,", norm])
        else:
            parent = os.path.dirname(norm) or norm
            if os.path.isdir(parent):
                subprocess.Popen(["explorer", parent])
            elif not os.path.splitext(norm)[1]:
                os.makedirs(norm, exist_ok=True)
                subprocess.Popen(["explorer", norm])
    elif sys.platform == "darwin":
        if os.path.isfile(norm):
            subprocess.Popen(["open", "-R", norm])
        elif os.path.isdir(norm):
            subprocess.Popen(["open", norm])
    else:
        target = norm if os.path.isdir(norm) else os.path.dirname(norm)
        if os.path.isdir(target):
            subprocess.Popen(["xdg-open", target])


def _open_file_os(path: str) -> bool:
    if not path or not os.path.exists(path):
        return False
    norm = os.path.normpath(path)
    if os.name == "nt":
        os.startfile(norm)
    elif sys.platform == "darwin":
        subprocess.Popen(["open", norm])
    else:
        subprocess.Popen(["xdg-open", norm])
    return True


def _apply_windows_titlebar_theme(window, dark: bool):
    if os.name != "nt" or not window:
        return
    try:
        native = getattr(window, "native", None)
        if not native:
            return
        hwnd = native.Handle.ToInt64() if hasattr(native.Handle, "ToInt64") else int(native.Handle)
        val = ctypes.c_int(1 if dark else 0)
        dwmapi = ctypes.windll.dwmapi
        # Attribute 20 works on Windows 10 20H1+ & Windows 11; 19 is older Win10 fallback
        res = dwmapi.DwmSetWindowAttribute(ctypes.c_void_p(hwnd), 20, ctypes.byref(val), ctypes.sizeof(val))
        if res != 0:
            dwmapi.DwmSetWindowAttribute(ctypes.c_void_p(hwnd), 19, ctypes.byref(val), ctypes.sizeof(val))
    except Exception:
        pass


@app.route("/")
def index():
    return render_template(
        "index.html",
        session_token=SESSION_TOKEN,
        default_output_dir=DEFAULT_OUTPUT_DIR,
        app_name=APP_NAME,
    )


@app.route("/api/health")
def api_health():
    return jsonify({"ok": True})


@app.route("/api/system")
def api_system():
    require_token()
    return jsonify({
        "ok": True,
        "ffmpeg": engines.has_ffmpeg(),
        "platform": sys.platform,
    })


@app.route("/api/upload", methods=["POST"])
def api_upload():
    require_token()
    if "files" not in request.files:
        return jsonify({"ok": False, "error": "No files received."}), 400
    saved = []
    for f in request.files.getlist("files"):
        if not f.filename:
            continue
        raw_name = os.path.basename(f.filename.replace("\\", "/"))
        safe_name = re.sub(r'[\\/:*?"<>|\x00-\x1f]+', "_", raw_name).strip() or "file"
        dest = os.path.join(TEMP_UPLOAD_DIR, f"{secrets.token_hex(4)}_{safe_name}")
        f.save(dest)
        register_file(dest)
        saved.append({
            "path": dest,
            "name": safe_name,
            "size": os.path.getsize(dest),
            "meta": engines.inspect_file(dest),
        })
    return jsonify({"ok": True, "files": saved})


@app.route("/api/register", methods=["POST"])
def api_register():
    """Register native local paths (e.g. from PyWebView drag-and-drop) for preview & processing."""
    require_token()
    payload = request.get_json(silent=True) or {}
    paths = payload.get("paths") or []
    items = []
    for p in paths:
        if isinstance(p, str) and os.path.isfile(p):
            register_file(p)
            items.append({
                "path": p,
                "name": os.path.basename(p),
                "size": os.path.getsize(p),
                "meta": engines.inspect_file(p),
            })
    return jsonify({"ok": True, "files": items})


@app.route("/api/stream")
def api_stream():
    require_token()
    path = request.args.get("path", "")
    if not path or not os.path.isfile(path) or not is_path_allowed(path):
        abort(404)
    return send_file(path, conditional=True)


@app.route("/api/run/<tool_id>", methods=["POST"])
def api_run(tool_id):
    require_token()
    payload = request.get_json(silent=True) or {}
    files = payload.get("files", [])
    options = payload.get("options", {})
    lang = payload.get("lang", "tr")
    out_dir = (payload.get("output_dir") or DEFAULT_OUTPUT_DIR).strip() or DEFAULT_OUTPUT_DIR

    ALLOWED_DIRS.add(os.path.abspath(out_dir))
    for f in files:
        register_file(f)

    try:
        res = engines.dispatch(tool_id, files, options, out_dir, lang=lang)
        for of in res.get("output_files", []):
            register_file(of)
        return jsonify({"ok": True, **res})
    except Exception as exc:
        return jsonify({"ok": False, "error": str(exc)}), 400


@app.route("/api/fs/reveal", methods=["POST"])
def api_reveal():
    require_token()
    path = (request.get_json(silent=True) or {}).get("path", "")
    if not path:
        return jsonify({"ok": False}), 400
    if not is_path_allowed(path) and os.path.abspath(path) != os.path.abspath(DEFAULT_OUTPUT_DIR):
        # Allow revealing the user's chosen output folder even before files exist
        if os.path.isdir(path):
            ALLOWED_DIRS.add(os.path.abspath(path))
        else:
            return jsonify({"ok": False}), 403
    _reveal_path_os(path)
    return jsonify({"ok": True})


@app.route("/api/fs/open", methods=["POST"])
def api_open():
    require_token()
    path = (request.get_json(silent=True) or {}).get("path", "")
    if path and is_path_allowed(path) and _open_file_os(path):
        return jsonify({"ok": True})
    return jsonify({"ok": False}), 404


class DesktopAPI:
    def __init__(self):
        self.window = None

    def pick_files(self, multiple=True, filter_str="All Files (*.*)", all_files_label="All Files (*.*)"):
        if not self.window:
            return []
        import webview
        dlg_enum = getattr(webview, "FileDialog", None)
        open_dlg = dlg_enum.OPEN if dlg_enum else webview.OPEN_DIALOG
        if filter_str and "(*.*)" not in filter_str:
            file_types = (filter_str, all_files_label)
        else:
            file_types = (filter_str or all_files_label,)
        result = self.window.create_file_dialog(
            open_dlg,
            directory=os.path.expanduser("~"),
            allow_multiple=bool(multiple),
            file_types=file_types,
        )
        if not result:
            return []
        items = []
        for p in result:
            if os.path.isfile(p):
                register_file(p)
                items.append({
                    "path": p,
                    "name": os.path.basename(p),
                    "size": os.path.getsize(p),
                    "meta": engines.inspect_file(p),
                })
        return items

    def pick_folder(self):
        if not self.window:
            return ""
        import webview
        dlg_enum = getattr(webview, "FileDialog", None)
        folder_dlg = dlg_enum.FOLDER if dlg_enum else webview.FOLDER_DIALOG
        init_dir = DEFAULT_OUTPUT_DIR if os.path.isdir(DEFAULT_OUTPUT_DIR) else os.path.expanduser("~")
        result = self.window.create_file_dialog(folder_dlg, directory=init_dir)
        if result and len(result) > 0:
            folder = result[0]
            ALLOWED_DIRS.add(os.path.abspath(folder))
            return folder
        return ""

    def reveal_in_explorer(self, path):
        if path:
            ALLOWED_DIRS.add(os.path.abspath(path if os.path.isdir(path) else os.path.dirname(path)))
            _reveal_path_os(path)

    def open_file(self, path):
        if path:
            _open_file_os(path)

    def set_window_theme(self, theme):
        _apply_windows_titlebar_theme(self.window, theme == "dark")

    def set_title(self, title):
        if self.window and title:
            try:
                self.window.set_title(str(title))
            except Exception:
                pass


def start_local_server():
    """Bind synchronously on an ephemeral loopback port before spawning the server thread."""
    server = make_server("127.0.0.1", 0, app, threaded=True)
    port = server.server_port
    ready = threading.Event()

    def _serve():
        ready.set()
        server.serve_forever()

    thread = threading.Thread(target=_serve, daemon=True, name="local-http-server")
    thread.start()
    ready.wait(timeout=3.0)

    # Confirm loopback socket accepts connections before opening WebView
    for _ in range(25):
        try:
            with socket.create_connection(("127.0.0.1", port), timeout=0.2):
                break
        except ConnectionRefusedError:
            time.sleep(0.02)
        except OSError:
            break
    return server, thread, port


def main():
    if os.environ.get("LV_SMOKE_TEST") == "1":
        # Internal frozen-bundle self-test (verifies templates, engines, and webview runtime)
        client = app.test_client()
        assert client.get("/").status_code == 200
        assert client.get("/api/health").status_code == 200
        engines._fitz()
        engines._pil()
        engines._qrcode()
        engines._crypto()
        import webview  # noqa: F401
        if os.name == "nt":
            from webview.platforms import edgechromium  # noqa: F401
        flag = os.environ.get("LV_SMOKE_OUT")
        if flag:
            with open(flag, "w", encoding="utf-8") as f:
                f.write("OK")
        return

    server, server_thread, port = start_local_server()
    url = f"http://127.0.0.1:{port}"

    # Support headless/browser mode via env var (useful for testing or systems without WebView)
    if os.environ.get("LV_BROWSER_ONLY") == "1":
        webbrowser.open(url)
        try:
            server_thread.join()
        except KeyboardInterrupt:
            server.shutdown()
        return

    api = DesktopAPI()
    try:
        import webview

        storage_dir = _get_storage_dir()
        window = webview.create_window(
            title=f"{APP_NAME} — 100% Offline Local Toolkit",
            url=url,
            js_api=api,
            width=1280,
            height=840,
            min_size=(920, 620),
            background_color="#0b0d11",
        )
        api.window = window

        def _on_shown():
            _apply_windows_titlebar_theme(window, True)
            # Warm up FFmpeg detection off the UI thread after window appears
            threading.Thread(target=engines.has_ffmpeg, daemon=True).start()

        def _on_closed():
            try:
                server.shutdown()
            except Exception:
                pass

        window.events.shown += _on_shown
        window.events.closed += _on_closed

        start_kwargs = {
            "private_mode": False,
            "storage_path": storage_dir,
        }
        if os.path.isfile(ICON_PATH):
            start_kwargs["icon"] = ICON_PATH
        if os.name == "nt":
            start_kwargs["gui"] = "edgechromium"

        webview.start(**start_kwargs)
    except Exception:
        webbrowser.open(url)
        try:
            server_thread.join()
        except KeyboardInterrupt:
            pass
    finally:
        try:
            server.shutdown()
        except Exception:
            pass


if __name__ == "__main__":
    main()
