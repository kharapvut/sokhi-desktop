# -*- coding: utf-8 -*-
"""
Sokhi App Launcher — Desktop Sokhi-র আসল app-রূপ (Windows .exe)
================================================================
এই launcher-টাই PyInstaller দিয়ে Sokhi.exe হয়। v2.12 emergency
safe path: চালুর প্রতিটি ধাপ (mutex → server child → health →
WebView2 → page load) বাংলা splash checklist + BOOT log-এ সময়সহ;
WebView2 জানালা ২০ সেকেন্ডে সাড়া না দিলে/ব্যর্থ হলে watchdog
thread নিজে থেকে default browser-এ http://127.0.0.1:8765 খোলে
(pywebview start main thread-এই থাকে, জোর করে মারা হয় না);
launcher diagnostic data/launcher-diag.json-এ (key/PIN ছাড়া) আর
server child-এর env-এ; data/safe-mode.flag বা --safe-mode থাকলে
server child পায় SOKHI_SAFE_MODE=1, splash-এ "Safe mode" দেখায়।
v2.11 থেকে UI আর
সার্ভার আলাদা process — সার্ভার আটকে গেলেও জানালা/tray বেঁচে থাকে:

  ১. UI process পাশে থাকা বর্তমান sokhi.py-কে আলাদা server child
     process-এ চালায় (নিজেকেই "--sokhi-server" mode-এ ডেকে; সেই
     mode runpy দিয়ে sokhi.py চালায়, env SOKHI_SERVER_CHILD=1) —
     sokhi.py exe-র ভেতরে বন্দি নয়, আলাদা ফাইল হিসেবেই থাকে, তাই
     GitHub থেকে "আপগ্রেড চেক করো" দিলে নতুন sokhi.py নেমে আসে আর
     পরের চালুতে সেটাই চলে। Self-update অক্ষত। Child-এর
     stdout/stderr যায় data/sokhi-server.log-এ।
  ২. Supervisor thread child-এর poll + /api/healthz (না থাকলে socket
     fallback) প্রতি ~২ সেকেন্ডে দেখে; child মরলে বা health পরপর
     ব্যর্থ হলে (শুরুর ৪৫ সেকেন্ড grace, তারপর ৩ বার) backoff দিয়ে
     নিজে restart করে, ঘণ্টায় সর্বোচ্চ ৫ বার। অবস্থা জানালায় বাংলা
     splash step + উপরে banner-এ দেখায়।
  ৩. Sokhi-র নিজের উইন্ডো খোলে (pywebview) — browser-এর ট্যাব/
     অ্যাড্রেস বার নেই। pywebview না থাকলে Edge/Chrome --app মোড,
     তাও না থাকলে সাধারণ browser (keep-alive supervisor/quit ভিত্তিক)।
  ৪. সার্ভার আগেই চলমান থাকলে (port busy, আমাদের child নয়) দ্বিতীয়
     spawn নয় — supervisor শুধু health দেখে, সেটা মরলে নিজের child
     চালু করে।
  ৫. Tray quit / quit flag-এ restart নয়; child terminate→wait→kill
     করে সুন্দরভাবে বন্ধ হয়। কোনো কালো console উইন্ডো নয়
     (exe --windowed মোডে বানানো, child-এ CREATE_NO_WINDOW)।

যোগ হওয়া launcher-ফিচার (সবই optional/lazy — pystray/PIL না থাকলে
app আগের মতোই চলে, শুধু log-এ নোট থাকে; প্রতিটি অংশ আলাদা
try/except-এ মোড়া, একটা ভাঙলে পুরোটা ভাঙে না):
  * System tray (pystray) + toast notification + toast_queue watcher
  * Main window close/minimize = tray-তে hide; quit শুধু tray মেনু থেকে
  * ভাসমান ছোট্ট mini window, js_api (show_main/fullscreen)
  * Global hotkey Ctrl+Alt+S (শুধু Windows), PC health নজরদারি,
    চোখের বিরতি (20-20-20), clipboard নজরদারি (শুধু Windows)
  * Auto-update যাচাই (শুধু toast — নিজে কিছু download/install করে না)
  * --explain <file>: ফাইল Sokhi-কে দিয়ে সহজ বাংলায় বোঝানো

Python-মতো ডাক (mux): sokhi.py ভেতর থেকে মাঝে মাঝে
  [sys.executable, "-m", "edge_tts", ...], ["-m", "py_compile", ...],
  ["-c", "..."] চালায়। Frozen exe-তে sys.executable মানে Sokhi.exe
নিজেই — তাই launcher শুরুতে argv দেখে: "-m <module>" বা "-c <code>"
থাকলে সে app না খুলে ঠিক Python-এর মতো সেই কাজটা করে বেরিয়ে যায়।
"""
import base64
import ctypes
import faulthandler
import hashlib
import json
import os
import runpy
import shutil
import socket
import subprocess
import sys
import threading
import time
import traceback
import urllib.error
import urllib.request
import webbrowser
from pathlib import Path

def _pyinstaller_hidden_imports():
    """v2.13: sokhi.py runpy দিয়ে চলে বলে PyInstaller ওর import
    দেখতে পায় না — html.parser missing হয়ে server মরছিল। এখানে
    sokhi.py-র সব stdlib/third-party import লিখে রাখা হলো যাতে
    frozen exe-তে সব bundle হয়। এই function ডাকা হয় না।"""
    import base64, collections, copy, csv, ctypes, datetime, gzip
    import hashlib, hmac, html, html.entities
    import html.parser
    import http.client, http.server, importlib.util, io, ipaddress
    import json, math, os, pathlib, platform, random, re, secrets
    import shutil, socket, struct, subprocess, sys, threading, time
    import unicodedata, urllib.error, urllib.parse, urllib.request
    import wave, webbrowser, xml.etree.ElementTree, zlib
    try:
        import winreg  # Windows-only
    except Exception:
        pass
    try:
        import PIL, PIL.Image, segno, edge_tts, edge_tts.__main__
    except Exception:
        pass

# v2.6 startup: edge_tts এখানে import নয় (frozen exe-তে ভারী) —
# build-sokhi-exe.bat-এ --hidden-import edge_tts আছে, bundle-এ
# ঠিকই ঢুকবে; দরকার হলে sokhi.py নিজে খুঁজে নেয়।
edge_tts = None

_BOOT_T0 = time.time()
PORT = 8765
URL = f"http://127.0.0.1:{PORT}"  # v2.5: secure context + mic origin
APP_NAME = "Sokhi"


def app_dir() -> Path:
    """exe (frozen) হলে exe-র পাশের ফোল্ডার; নইলে এই ফাইলের ফোল্ডার।"""
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parent


APP_DIR = app_dir()
SOKHI_PY = APP_DIR / "sokhi.py"
DATA_DIR = APP_DIR / "data"
LOG_FILE = DATA_DIR / "sokhi-app.log"
SERVER_LOG_FILE = DATA_DIR / "sokhi-server.log"
ICON_FILE = APP_DIR / "sokhi.ico"
PNG_FILE = APP_DIR / "sokhi.png"

# launcher-এর নিজের ফাইলগুলো (সবই data/-র ভেতরে)
SETTINGS_FILE = DATA_DIR / "app-settings.json"
STATE_FILE = DATA_DIR / "app-state.json"
TOAST_QUEUE_DIR = DATA_DIR / "toast_queue"
CLIPBOARD_FILE = DATA_DIR / "clipboard_last.txt"
PIN_FILE = DATA_DIR / "pin.txt"
CONFIG_FILE = DATA_DIR / "config.json"
VERSION_FILE = DATA_DIR / "version.json"
SAFE_MODE_FLAG = DATA_DIR / "safe-mode.flag"      # v2.12 safe mode
LAUNCHER_DIAG_FILE = DATA_DIR / "launcher-diag.json"  # v2.12 diagnostic
LAUNCHER_VERSION = "2.14"


def _detect_safe_mode() -> tuple:
    """(safe_mode, source)। --safe-mode arg / data/safe-mode.flag /
    আগে থেকে বসানো env — যেকোনো একটা থাকলেই safe mode।"""
    try:
        if "--safe-mode" in sys.argv[1:]:
            return (True, "--safe-mode arg")
    except Exception:
        pass
    try:
        if SAFE_MODE_FLAG.exists():
            return (True, "data/safe-mode.flag")
    except Exception:
        pass
    try:
        if os.environ.get("SOKHI_SAFE_MODE") == "1":
            return (True, "SOKHI_SAFE_MODE env")
    except Exception:
        pass
    return (False, "")


_SAFE_MODE, _SAFE_MODE_SOURCE = _detect_safe_mode()

_IS_WINDOWS = os.name == "nt" or sys.platform.startswith("win")


_log_lock = threading.Lock()
_log_ready = [False]


def _log_prepare() -> None:
    """Once: mkdir + rotate a bloated log (keep the last ~200KB)."""
    if _log_ready[0]:
        return
    _log_ready[0] = True
    try:
        DATA_DIR.mkdir(parents=True, exist_ok=True)
        if LOG_FILE.exists() and LOG_FILE.stat().st_size > 1024 * 1024:
            tail = LOG_FILE.read_bytes()[-200 * 1024:]
            LOG_FILE.write_bytes(tail)
    except Exception:
        pass


def _log(msg: str) -> None:
    line = f"[{time.strftime('%Y-%m-%d %H:%M:%S')}] {msg}"
    try:
        print(line, flush=True)
    except Exception:
        pass
    try:
        with _log_lock:
            _log_prepare()
            with LOG_FILE.open("a", encoding="utf-8") as fh:
                fh.write(line + "\n")
    except Exception:
        pass


def _boot_log(step: str) -> None:
    """Boot timing per step (ms since launcher start) in sokhi-app.log."""
    _log(f"BOOT +{int((time.time() - _BOOT_T0) * 1000)}ms {step}")


# ------------------------------------------- v2.12 boot steps / diag
# চালুর ধাপগুলো এক জায়গায়: প্রতিটি ধাপ BOOT log-এ (ms + বাংলা নাম)
# আর splash checklist-এ (জানালা তৈরি হওয়ার আগের ধাপও পরে replay
# হয়)। কোনো ধাপের log/splash ব্যর্থ হলে app থামে না।
_boot_steps_lock = threading.Lock()
_boot_steps = [
    {"key": "mutex", "label": "একটাই Sokhi চলছে কিনা যাচাই (mutex)",
     "state": "pending", "text": ""},
    {"key": "server", "label": "সার্ভার চালু করা (server child)",
     "state": "pending", "text": ""},
    {"key": "health", "label": "সার্ভারের সাড়া পাওয়া (health check)",
     "state": "pending", "text": ""},
    {"key": "webview", "label": "WebView2 জানালা খোলা",
     "state": "pending", "text": ""},
    {"key": "page", "label": "Sokhi-র পেজ লোড করা",
     "state": "pending", "text": ""},
]
_boot_current_text = ["Sokhi চালু হচ্ছে…"]
_splash_push_lock = threading.Lock()

# WebView2 watchdog-এর milestone (v2.12 safe path)
_gui_loop_running = threading.Event()
_page_loaded = threading.Event()  # load_url নির্দেশ দেওয়া হয়েছে
_page_loaded_real = threading.Event()  # v2.14: navigation সত্যিই শেষ
_page_load_issued_at = [0.0]
_webview_watchdog_cancel = threading.Event()
_browser_fallback_opened = threading.Event()
_webview_failed = [False]     # start ব্যর্থ/timeout হয়েছে কি না
_health_ok_at = [0.0]         # প্রথম health সফল হওয়ার সময়
_WEBVIEW_TIMEOUT_S = 12.0     # জানালা সাড়া না দিলে browser fallback
_WEBVIEW_WATCH_S = 300.0      # watchdog শুধু চালুর প্রথম ৫ মিনিট

_diag_extra = {}
_diag_lock = threading.Lock()


def _boot_step(key: str, text: str, done: bool = False) -> None:
    """একটা চালুর ধাপ log + splash-এ দেখাও। একই ধাপ/লেখা বারবার
    এলে log-এ spam নয় (supervisor প্রতি loop-এ ডাকতে পারে)।"""
    try:
        changed = False
        with _boot_steps_lock:
            for step in _boot_steps:
                if step["key"] == key:
                    state = "done" if done else "current"
                    if step["state"] == "done" and not done:
                        state = "done"  # হয়ে যাওয়া ধাপ পেছনে ফেরে না,
                        # তবে নতুন বার্তা (fallback) splash-এ যাক
                    if step["state"] != state or step["text"] != text:
                        step["state"] = state
                        step["text"] = text
                        changed = True
                    break
            else:
                _boot_steps.append(
                    {"key": key, "label": text,
                     "state": "done" if done else "current",
                     "text": text})
                changed = True
            if _boot_current_text[0] != text:
                _boot_current_text[0] = text
                changed = True
        if not changed:
            return
        _boot_log(f"[ধাপ:{key}] {'✓ ' if done else ''}{text}")
        _push_splash_steps_async()
    except Exception:
        pass


def _splash_steps_html_locked() -> str:
    """Checklist-এর <li> গুলো (_boot_steps_lock ধরে ডাকতে হয়)।"""
    marks = {"done": "✓", "current": "◐", "pending": "○"}
    items = []
    for step in _boot_steps:
        label = step["label"]
        items.append(
            '<li style="opacity:%s">%s %s</li>' % (
                "1" if step["state"] != "pending" else ".45",
                marks.get(step["state"], "○"),
                label.replace("&", "&amp;").replace("<", "&lt;")))
    return "".join(items)


def _push_splash_steps_async() -> None:
    """Splash checklist আপডেট আলাদা thread-এ — UI আটকে থাকলে
    evaluate_js ব্লক করলেও boot/supervisor আটকায় না। আগের push
    চললে নতুনটা বাদ (পরের ধাপে পুরো তালিকাই আবার যায়)।"""
    if not _splash_push_lock.acquire(blocking=False):
        return

    def _run() -> None:
        try:
            win = _main_window
            if win is None:
                return
            with _boot_steps_lock:
                steps_html = _splash_steps_html_locked()
                current = _boot_current_text[0]
            js = (
                "(function(){var s=document.getElementById('step');"
                "if(s)s.textContent=%s;"
                "var u=document.getElementById('steps');"
                "if(u)u.innerHTML=%s;"
                "var b=document.getElementById('safe-mode');"
                "if(b)b.style.display=%s;})()"
                % (json.dumps(current, ensure_ascii=False),
                   json.dumps(steps_html, ensure_ascii=False),
                   json.dumps("block" if _SAFE_MODE else "none")))
            win.evaluate_js(js)
        except Exception:
            pass  # জানালা এখনো তৈরি নয়/আটকে আছে — চুপ
        finally:
            _splash_push_lock.release()

    try:
        threading.Thread(target=_run, name="sokhi-splash-steps",
                         daemon=True).start()
    except Exception:
        _splash_push_lock.release()


def _write_launcher_diag(extra: dict | None = None) -> None:
    """Launcher diagnostic data/launcher-diag.json-এ — server এটা
    পড়ে নিজের status-এ দেখাতে পারে। key/PIN/secret কিচ্ছু নয়:
    শুধু exe পথ, _internal আছে কিনা, version, safe mode জাতীয় তথ্য।
    Atomic লেখা (tmp + replace), ব্যর্থ হলে শুধু log।"""
    try:
        with _diag_lock:
            if extra:
                _diag_extra.update(extra)
            app_version = ""
            try:
                if VERSION_FILE.exists():
                    vraw = json.loads(
                        VERSION_FILE.read_text(encoding="utf-8"))
                    if isinstance(vraw, dict):
                        app_version = str(vraw.get("version") or "")
            except Exception:
                pass
            meipass = getattr(sys, "_MEIPASS", "") or ""
            diag = {
                "launcher_version": LAUNCHER_VERSION,
                "app_version": app_version,
                "exe_path": str(sys.executable),
                "app_dir": str(APP_DIR),
                "frozen": bool(getattr(sys, "frozen", False)),
                "internal_dir_exists": bool(
                    (APP_DIR / "_internal").is_dir()),
                "meipass": str(meipass),
                "meipass_exists": bool(meipass and Path(meipass).is_dir()),
                "sokhi_py_exists": bool(SOKHI_PY.exists()),
                "safe_mode": bool(_SAFE_MODE),
                "safe_mode_source": _SAFE_MODE_SOURCE,
                "pid": os.getpid(),
                "platform": sys.platform,
                "python_version": sys.version.split()[0],
                "port": PORT,
                "url": URL,
                "started_at": time.strftime(
                    "%Y-%m-%d %H:%M:%S", time.localtime(_BOOT_T0)),
            }
            diag.update(_diag_extra)
            DATA_DIR.mkdir(parents=True, exist_ok=True)
            tmp = LAUNCHER_DIAG_FILE.with_suffix(".json.tmp")
            tmp.write_text(json.dumps(diag, ensure_ascii=False,
                                      indent=2), encoding="utf-8")
            os.replace(tmp, LAUNCHER_DIAG_FILE)
    except Exception as e:
        try:
            _log(f"launcher-diag.json লেখা গেল না — app চলবে: {e!r}")
        except Exception:
            pass


# ------------------------------------------------------- shared state
_quit_event = threading.Event()   # fallback keep-alive loop এই flag দেখে
_quit_started = threading.Event()  # tray quit sequence শুরু হয়েছে
_quit_child_stopped = threading.Event()  # quit sequence child থামিয়েছে
_tray_icon = None                 # pystray Icon (থাকলে)
_main_window = None               # pywebview main window (থাকলে)
_mini_window = None               # pywebview mini window (থাকলে)
_webview_mod = None               # import করা webview module (থাকলে)
_first_hide_toasted = False       # "tray-তে চলছে" toast একবারই
_is_fullscreen = False            # js_api exit_fullscreen-এর হিসাব
_settings = None                  # app-settings.json cache
_settings_lock = threading.Lock()
_state_lock = threading.Lock()
_last_clipboard_hash = ""
_last_clipboard_toast_at = 0.0


# ------------------------------------------------------------------ stdio
def _stdio_to_log() -> None:
    """--windowed exe-তে sys.stdout/stderr থাকে না (None) — sokhi.py-র
    print() তাহলে crash করত। None থাকলে log ফাইলে পাঠিয়ে দিই।"""
    if sys.stdout is not None and sys.stderr is not None:
        return
    try:
        DATA_DIR.mkdir(parents=True, exist_ok=True)
        fh = open(LOG_FILE, "a", encoding="utf-8", buffering=1)
    except Exception:
        fh = open(os.devnull, "w")
    if sys.stdout is None:
        sys.stdout = fh
    if sys.stderr is None:
        sys.stderr = fh


def _stdio_to_pipes() -> None:
    """Mux (subprocess) মোডে: বাবা-process (sokhi.py) capture_output দিয়ে
    ডাকে — আসল pipe-গুলোই (fd 1/2) জোড়া দেওয়ার চেষ্টা; না পারলে devnull।"""
    for fd, name in ((1, "stdout"), (2, "stderr")):
        if getattr(sys, name) is None:
            stream = None
            try:
                stream = os.fdopen(fd, "w", closefd=False)
            except Exception:
                stream = None
            if stream is None:
                stream = open(os.devnull, "w")
            setattr(sys, name, stream)


# -------------------------------------------------------------------- mux
def _mux_if_needed() -> bool:
    """argv-তে "-m <module>" বা "-c <code>" থাকলে Python-এর মতো আচরণ।
    True ফেরত দিলে caller-এর আর কিছু করার নেই (process exit হবে)।"""
    args = sys.argv[1:]
    if not args:
        return False
    if args[0] == "-m" and len(args) >= 2:
        _stdio_to_pipes()
        module = args[1]
        if module == "pip":
            print("এই app-এর ভেতরে pip নেই — edge-tts আগে থেকেই বসানো আছে।",
                  file=sys.stderr)
            sys.exit(3)
        sys.argv = [module] + args[2:]
        try:
            runpy.run_module(module, run_name="__main__", alter_sys=True)
        except SystemExit as e:
            sys.exit(e.code if isinstance(e.code, int) else 0)
        except ImportError as e:
            print(str(e), file=sys.stderr)
            sys.exit(1)
        sys.exit(0)
    if args[0] == "-c" and len(args) >= 2:
        _stdio_to_pipes()
        code = args[1]
        sys.argv = ["-c"] + args[2:]
        try:
            exec(compile(code, "<string>", "exec"),
                 {"__name__": "__main__", "__file__": "<string>",
                  "__builtins__": __builtins__})
        except SystemExit as e:
            sys.exit(e.code if isinstance(e.code, int) else 0)
        sys.exit(0)
    return False


# ------------------------------------------------- v2.10 single instance
# A second double-click used to open a second window on the same
# WebView2 profile; close=tray-hide piled instances up until Windows
# said "not responding". Now: named mutex (Windows) / lock file
# (elsewhere); the second launch just asks the first to come forward
# (data/show-main.flag, watched by the first) and exits.
_mutex_handle = None
SHOW_FLAG = DATA_DIR / "show-main.flag"
QUIT_FLAG = DATA_DIR / ".sokhi-quit"


def _acquire_single_instance() -> bool:
    """True = we are the one instance. False = another is running."""
    global _mutex_handle
    if _IS_WINDOWS:
        try:
            kernel32 = ctypes.windll.kernel32  # type: ignore[attr-defined]
            kernel32.CreateMutexW.restype = ctypes.c_void_p
            handle = kernel32.CreateMutexW(
                None, False, "Local\\SokhiDesktopSingleInstance")
            err = ctypes.get_last_error()
            if handle and err != 183:  # ERROR_ALREADY_EXISTS
                _mutex_handle = handle
                return True
            if handle:
                kernel32.CloseHandle(handle)
            return False
        except Exception as e:
            _log(f"single-instance mutex ব্যর্থ, lock file পথে যাচ্ছি: {e!r}")
    # Lock-file fallback (also used on Linux tests)
    try:
        DATA_DIR.mkdir(parents=True, exist_ok=True)
        lock = DATA_DIR / "sokhi-instance.lock"
        if lock.exists():
            try:
                pid = int(lock.read_text(encoding="utf-8").strip() or 0)
            except Exception:
                pid = 0
            if pid and pid != os.getpid() and _pid_alive(pid):
                return False
        lock.write_text(str(os.getpid()), encoding="utf-8")
        return True
    except Exception:
        return True


def _pid_alive(pid: int) -> bool:
    try:
        if _IS_WINDOWS:
            kernel32 = ctypes.windll.kernel32  # type: ignore[attr-defined]
            handle = kernel32.OpenProcess(0x1000, False, int(pid))
            if not handle:
                return ctypes.get_last_error() == 5
            code = ctypes.c_ulong(0)
            ok = kernel32.GetExitCodeProcess(handle, ctypes.byref(code))
            kernel32.CloseHandle(handle)
            return bool(ok and code.value == 259)
        os.kill(int(pid), 0)
        return True
    except Exception:
        return False


def _request_show_main() -> None:
    try:
        DATA_DIR.mkdir(parents=True, exist_ok=True)
        SHOW_FLAG.write_text(str(time.time()), encoding="utf-8")
    except Exception:
        pass


def _show_flag_watcher() -> None:
    while not _quit_event.is_set():
        try:
            if SHOW_FLAG.exists():
                SHOW_FLAG.unlink()
                _log("দ্বিতীয় চালু ধরা পড়ল — চলমান জানালাটাই সামনে আনছি।")
                show_main()
        except Exception:
            pass
        _quit_event.wait(1.0)


def _light_watchdog_main(pid: int, port: int) -> int:
    """Tiny watchdog inside the launcher exe (no sokhi.py compile).
    Restarts Sokhi.exe if the main process dies unexpectedly;
    respects the quit flag, tray-quit log line and 3/hour limit."""
    _log(f"light watchdog পাহারা শুরু: pid={pid} port={port}")
    try:
        log_size0 = LOG_FILE.stat().st_size if LOG_FILE.exists() else 0
    except Exception:
        log_size0 = 0
    ledger = DATA_DIR / "v28_restarts.json"
    while True:
        if QUIT_FLAG.exists():
            _log("light watchdog: quit flag — পুনরায় চালু নয়, শেষ।")
            return 0
        if _pid_alive(pid):
            time.sleep(5)
            continue
        if QUIT_FLAG.exists():
            return 0
        try:  # tray quit leaves this line in the log
            if LOG_FILE.exists():
                with LOG_FILE.open("rb") as fh:
                    fh.seek(log_size0)
                    if "সম্পূর্ণ বন্ধ করা হচ্ছে".encode("utf-8") in fh.read(262144):
                        _log("light watchdog: tray থেকে বন্ধ — শেষ।")
                        return 0
        except Exception:
            pass
        if server_up(1.0):
            _log("light watchdog: আরেকটা Sokhi সাড়া দিচ্ছে — শেষ।")
            return 0
        try:
            stamps = []
            if ledger.exists():
                raw = json.loads(ledger.read_text(encoding="utf-8"))
                stamps = [float(x) for x in (raw.get("restarts") or [])
                          if time.time() - float(x) < 3600]
            if len(stamps) >= 3:
                _log("light watchdog: ঘণ্টায় ৩ বার সীমা শেষ — হাতে চালাও।")
                return 0
            stamps.append(time.time())
            ledger.write_text(json.dumps({"restarts": stamps}),
                              encoding="utf-8")
        except Exception:
            pass
        try:
            kwargs = {"cwd": str(APP_DIR),
                      "stdout": subprocess.DEVNULL,
                      "stderr": subprocess.DEVNULL,
                      "stdin": subprocess.DEVNULL}
            if _IS_WINDOWS:
                kwargs["creationflags"] = getattr(
                    subprocess, "CREATE_NO_WINDOW", 0)
            proc = subprocess.Popen([sys.executable], **kwargs)
            _log(f"light watchdog: Sokhi পুনরায় চালু (pid={proc.pid})")
            pid = proc.pid
            log_size0 = LOG_FILE.stat().st_size if LOG_FILE.exists() else 0
        except Exception as e:
            _log(f"light watchdog: পুনরায় চালু ব্যর্থ {e!r}")
            return 1
        time.sleep(10)


# UI heartbeat: if the main thread stalls >5s, dump all stacks to log
_heartbeat = {"ts": time.time(), "dumped": False, "armed": False}


def _heartbeat_pump() -> None:
    _heartbeat["ts"] = time.time()
    _heartbeat["dumped"] = False


def _ui_ping_loop(window) -> None:
    """evaluate_js round-trip = UI thread alive. If the UI hangs this
    thread blocks inside evaluate_js and the heartbeat goes stale."""
    # v2.14: পেজ সত্যিই লোড হওয়ার আগে evaluate_js ping নয় —
    # লোডের মাঝে UI queue-তে চাপ পড়ে জানালা সাদা/আটকে যেত।
    while not _quit_event.is_set() and not _page_loaded_real.is_set():
        _quit_event.wait(1.0)
    _heartbeat["armed"] = True
    _heartbeat_pump()
    while not _quit_event.is_set():
        try:
            window.evaluate_js("1")
        except Exception:
            return
        _heartbeat_pump()
        _quit_event.wait(5.0)


def _heartbeat_watcher() -> None:
    while not _quit_event.is_set():
        time.sleep(2.0)
        if not _heartbeat["armed"]:
            continue
        stall = time.time() - _heartbeat["ts"]
        if stall > 5 and not _heartbeat["dumped"]:
            _heartbeat["dumped"] = True
            _log(f"HEARTBEAT: UI {stall:.0f}s আটকে আছে — stack dump নিচে "
                 "(এই log-টা Sokhi-কে পাঠাও)")
            try:
                _log_prepare()
                with LOG_FILE.open("a", encoding="utf-8") as fh:
                    faulthandler.dump_traceback(file=fh, all_threads=True)
            except Exception as e:
                _log(f"stack dump ব্যর্থ: {e!r}")


# ------------------------------------------------------- settings / state
_DEFAULT_SETTINGS = {"clipboard_on": True, "eye_break_on": True,
                     "mini_on": True}


def _load_settings() -> dict:
    """data/app-settings.json পড়ে (না থাকলে/ভাঙা হলে default)।"""
    global _settings
    with _settings_lock:
        if _settings is not None:
            return _settings
        data = dict(_DEFAULT_SETTINGS)
        try:
            if SETTINGS_FILE.exists():
                raw = json.loads(SETTINGS_FILE.read_text(encoding="utf-8"))
                if isinstance(raw, dict):
                    for key in data:
                        if key in raw:
                            data[key] = bool(raw[key])
        except Exception as e:
            _log(f"app-settings.json পড়া গেল না, default নিলাম: {e!r}")
        _settings = data
        return _settings


def _save_settings() -> None:
    try:
        DATA_DIR.mkdir(parents=True, exist_ok=True)
        with _settings_lock:
            SETTINGS_FILE.write_text(
                json.dumps(_settings or _DEFAULT_SETTINGS,
                           ensure_ascii=False, indent=2),
                encoding="utf-8")
    except Exception as e:
        _log(f"app-settings.json লেখা গেল না: {e!r}")


def _setting(key: str) -> bool:
    try:
        return bool(_load_settings().get(key, _DEFAULT_SETTINGS.get(key)))
    except Exception:
        return bool(_DEFAULT_SETTINGS.get(key, False))


def _set_setting(key: str, value: bool) -> None:
    try:
        _load_settings()[key] = bool(value)
        _save_settings()
    except Exception as e:
        _log(f"সেটিং বদলানো গেল না ({key}): {e!r}")


def _load_state() -> dict:
    try:
        if STATE_FILE.exists():
            raw = json.loads(STATE_FILE.read_text(encoding="utf-8"))
            if isinstance(raw, dict):
                return raw
    except Exception as e:
        _log(f"app-state.json পড়া গেল না: {e!r}")
    return {}


def _save_state(state: dict) -> None:
    try:
        DATA_DIR.mkdir(parents=True, exist_ok=True)
        STATE_FILE.write_text(json.dumps(state, ensure_ascii=False,
                                         indent=2), encoding="utf-8")
    except Exception as e:
        _log(f"app-state.json লেখা গেল না: {e!r}")


def _warned_today(key: str) -> bool:
    """আজ এই সতর্কতাটা ইতিমধ্যে দেওয়া হয়েছে কি না (দিনে একবার)।"""
    with _state_lock:
        state = _load_state()
        today = time.strftime("%Y-%m-%d")
        return (state.get("date") == today
                and key in (state.get("daily_keys") or []))


def _mark_warned_today(key: str) -> None:
    with _state_lock:
        state = _load_state()
        today = time.strftime("%Y-%m-%d")
        if state.get("date") != today:
            state["date"] = today
            state["daily_keys"] = []
        keys = state.setdefault("daily_keys", [])
        if key not in keys:
            keys.append(key)
        _save_state(state)


def _warn_once_per_day(key: str, title: str, message: str) -> None:
    try:
        if _warned_today(key):
            return
        _mark_warned_today(key)
        show_toast(title, message)
    except Exception as e:
        _log(f"দৈনিক সতর্কতা ব্যর্থ ({key}): {e!r}")


def _once_ever(key: str) -> bool:
    """এই key আগে চিহ্নিত হলে True; না হলে এখনই চিহ্নিত করে False।"""
    with _state_lock:
        state = _load_state()
        keys = state.setdefault("once_keys", [])
        if key in keys:
            return True
        keys.append(key)
        _save_state(state)
        return False


# ------------------------------------------------------------------- toast
def show_toast(title: str, msg: str) -> None:
    """Tray icon থাকলে pystray notify(), নইলে শুধু log। কখনো crash নয়।"""
    try:
        icon = _tray_icon
        if icon is not None:
            try:
                icon.notify(msg, title)
                return
            except Exception as e:
                _log(f"tray notify ব্যর্থ, log-এ রাখছি: {e!r}")
        _log(f"TOAST [{title}] {msg}")
    except Exception as e:
        try:
            _log(f"TOAST ব্যর্থ [{title}] {msg}: {e!r}")
        except Exception:
            pass


def _toast_watcher_loop() -> None:
    """data/toast_queue/*.json প্রতি ২ সেকেন্ডে পড়ে toast করে মোছে।
    sokhi.py (বা অন্য অংশ) ফাইল ফেললেই launcher toast দেখায়। নষ্ট
    ফাইলও মোছে — সারি যেন আটকে না থাকে।"""
    while not _quit_event.is_set():
        try:
            TOAST_QUEUE_DIR.mkdir(parents=True, exist_ok=True)
            for path in sorted(TOAST_QUEUE_DIR.glob("*.json")):
                try:
                    raw = json.loads(path.read_text(encoding="utf-8"))
                    if isinstance(raw, dict):
                        title = str(raw.get("title") or "Sokhi")
                        message = str(raw.get("message")
                                      or raw.get("msg") or "")
                        if message:
                            show_toast(title, message)
                except Exception as e:
                    _log(f"toast_queue-র নষ্ট ফাইল মুছছি "
                         f"({path.name}): {e!r}")
                finally:
                    try:
                        path.unlink()
                    except Exception:
                        pass
        except Exception as e:
            _log(f"toast watcher-এ ভুল: {e!r}")
        _quit_event.wait(2.0)


# -------------------------------------------------------------------- tray
def _target_exe() -> Path:
    """Auto-start shortcut-এর TargetPath: frozen হলে আসল exe, নইলে
    পাশের Sokhi.exe (না থাকলেও নামটাই — shortcut তখন exe এলে কাজ করবে)।"""
    if getattr(sys, "frozen", False):
        return Path(sys.executable)
    return APP_DIR / "Sokhi.exe"


def _startup_lnk_path():
    try:
        appdata = os.environ.get("APPDATA", "")
        if not appdata:
            return None
        return (Path(appdata) / "Microsoft" / "Windows" / "Start Menu"
                / "Programs" / "Startup" / "Sokhi.lnk")
    except Exception:
        return None


def _autostart_on() -> bool:
    try:
        lnk = _startup_lnk_path()
        return bool(lnk and lnk.exists())
    except Exception:
        return False


def _set_autostart(on: bool) -> None:
    """Startup shortcut বানানো/মোছা — PowerShell (WScript.Shell) দিয়ে।"""
    try:
        lnk = _startup_lnk_path()
        if lnk is None:
            _log("auto-start: APPDATA পাওয়া গেল না।")
            return
        if not on:
            try:
                if lnk.exists():
                    lnk.unlink()
                    _log("auto-start বন্ধ: Startup shortcut মোছা হলো।")
            except Exception as e:
                _log(f"auto-start shortcut মোছা গেল না: {e!r}")
            return
        lnk.parent.mkdir(parents=True, exist_ok=True)

        def _psq(p) -> str:  # PowerShell single-quote escaping
            return str(p).replace("'", "''")

        target = _target_exe()
        icon_loc = ICON_FILE if ICON_FILE.exists() else target
        script = (
            "$ws = New-Object -ComObject WScript.Shell; "
            f"$sc = $ws.CreateShortcut('{_psq(lnk)}'); "
            f"$sc.TargetPath = '{_psq(target)}'; "
            f"$sc.WorkingDirectory = '{_psq(APP_DIR)}'; "
            f"$sc.IconLocation = '{_psq(icon_loc)}'; "
            "$sc.Save()"
        )
        kwargs = {}
        if _IS_WINDOWS:
            kwargs["creationflags"] = getattr(
                subprocess, "CREATE_NO_WINDOW", 0)
        res = subprocess.run(
            ["powershell", "-NoProfile", "-NonInteractive",
             "-Command", script],
            capture_output=True, text=True, timeout=30, **kwargs)
        if res.returncode == 0 and lnk.exists():
            _log("auto-start চালু: Startup shortcut বানানো হলো।")
        else:
            _log(f"auto-start shortcut বানানো গেল না "
                 f"(rc={res.returncode}): {(res.stderr or '')[:300]}")
    except Exception as e:
        _log(f"auto-start বদলাতে ভুল: {e!r}")


def _tray_image():
    """sokhi.png → sokhi.ico → PIL দিয়ে আঁকা সরল orb (এই ক্রমে)।"""
    from PIL import Image, ImageDraw
    for cand in (PNG_FILE, ICON_FILE):
        try:
            if cand.exists():
                img = Image.open(cand)
                img.load()
                return img.convert("RGBA")
        except Exception as e:
            _log(f"tray icon ছবি পড়া গেল না ({cand.name}): {e!r}")
    # সরল orb: গাঢ় নীল পটে আকাশি-বেগুনি গোলক + ছোট্ট highlight
    img = Image.new("RGBA", (64, 64), (13, 19, 48, 255))
    d = ImageDraw.Draw(img)
    d.ellipse([10, 10, 54, 54], fill=(56, 189, 248, 255))
    d.ellipse([26, 30, 54, 54], fill=(139, 92, 246, 255))
    d.ellipse([10, 10, 54, 34], fill=(165, 243, 252, 255))
    d.ellipse([18, 14, 30, 26], fill=(255, 255, 255, 220))
    return img


def _quit_app(icon=None, item=None) -> None:
    """সম্পূর্ণ বন্ধ — শুধু tray মেনু থেকেই ডাকা হয়। Graceful: quit
    flag (watchdog/supervisor ফিরবে না), server child
    terminate→wait→kill, window destroy, mutex ছাড়া; শেষ ভরসা
    হিসেবেই শুধু os._exit (WebView2 profile lock আটকে না থাকে)।
    Child থামতে সময় লাগতে পারে বলে আসল কাজটা আলাদা thread-এ —
    tray callback আটকে থাকে না, আর os._exit child থামার আগেই
    UI মেরে orphan রেখে যায় না।"""
    if _quit_started.is_set():
        return
    _quit_started.set()
    _log("tray মেনু থেকে সম্পূর্ণ বন্ধ করা হচ্ছে।")
    _quit_event.set()
    try:
        DATA_DIR.mkdir(parents=True, exist_ok=True)
        QUIT_FLAG.write_text(time.strftime("%Y-%m-%d %H:%M:%S"),
                             encoding="utf-8")
    except Exception:
        pass
    try:
        tray = icon if icon is not None else _tray_icon
        if tray is not None:
            tray.stop()
    except Exception:
        pass

    def _quit_sequence() -> None:
        try:
            _set_server_status("Sokhi বন্ধ করা হচ্ছে…", "failed")
        except Exception:
            pass
        _stop_server_child("tray quit")
        _quit_child_stopped.set()
        for win in (_main_window, _mini_window):
            try:
                if win is not None:
                    win.destroy()
            except Exception:
                pass
        try:
            lock = DATA_DIR / "sokhi-instance.lock"
            if lock.exists() and lock.read_text(
                    encoding="utf-8").strip() == str(os.getpid()):
                lock.unlink()
        except Exception:
            pass
        # Give WebView2 a moment to release the profile, then exit.
        time.sleep(0.8)
        os._exit(0)

    threading.Thread(target=_quit_sequence, name="sokhi-quit",
                     daemon=True).start()


def _start_tray() -> None:
    """pystray tray icon — না থাকলে log-এ নোট দিয়ে চুপচাপ এগিয়ে যাই।"""
    global _tray_icon
    try:
        import pystray
        from PIL import Image  # noqa: F401  (থাকা নিশ্চিত করা)
    except Exception as e:
        _log(f"tray পাওয়া যাচ্ছে না (pystray/PIL নেই) — app tray ছাড়াই "
             f"চলবে: {e!r}")
        return
    try:
        def _refresh(icon):
            try:
                icon.update_menu()
            except Exception:
                pass

        def _on_open(icon, item):
            show_main()

        def _on_mini(icon, item):
            new_val = not _setting("mini_on")
            _set_mini_visible(new_val)
            _refresh(icon)

        def _on_autostart(icon, item):
            _set_autostart(not _autostart_on())
            _refresh(icon)

        def _on_clipboard(icon, item):
            _set_setting("clipboard_on", not _setting("clipboard_on"))
            _refresh(icon)

        def _on_eye(icon, item):
            _set_setting("eye_break_on", not _setting("eye_break_on"))
            _refresh(icon)

        menu = pystray.Menu(
            pystray.MenuItem("Sokhi খোলো", _on_open, default=True),
            pystray.MenuItem(
                "ভাসমান ছোট্ট Sokhi", _on_mini,
                checked=lambda item: _setting("mini_on")),
            pystray.MenuItem(
                "PC চালু হলে auto-start", _on_autostart,
                checked=lambda item: _autostart_on()),
            pystray.MenuItem(
                "ক্লিপবোর্ড-নজর", _on_clipboard,
                checked=lambda item: _setting("clipboard_on")),
            pystray.MenuItem(
                "চোখের বিরতি মনে করানো", _on_eye,
                checked=lambda item: _setting("eye_break_on")),
            pystray.MenuItem("সম্পূর্ণ বন্ধ করো", _quit_app),
        )
        icon = pystray.Icon("sokhi", _tray_image(), "Sokhi", menu)
        _tray_icon = icon
        if hasattr(icon, "run_detached"):
            icon.run_detached()
        else:
            threading.Thread(target=icon.run, name="sokhi-tray",
                             daemon=True).start()
        _log("tray icon চালু হলো।")
    except Exception as e:
        _tray_icon = None
        _log(f"tray চালু করা গেল না — app tray ছাড়াই চলবে: {e!r}")


# ------------------------------------------------------- window helpers
def show_main() -> None:
    """Main window সামনে আনা (tray মেনু / mini ক্লিক / hotkey থেকে)।"""
    _heartbeat_pump()
    try:
        win = _main_window
        if win is not None:
            try:
                win.show()
            except Exception:
                pass
            try:
                win.restore()
            except Exception:
                pass
            return
        # pywebview window নেই (fallback browser মোড) — browser-এ খুলি
        _log("show_main: কোনো app window নেই, browser-এ খুলছি।")
        try:
            _orig_browser_open(URL)
        except Exception as e:
            _log(f"show_main browser খোলা ব্যর্থ: {e!r}")
    except Exception as e:
        _log(f"show_main ব্যর্থ: {e!r}")


def _set_mini_visible(visible: bool) -> None:
    """Mini window দেখানো/লুকানো + সেটিং সংরক্ষণ।"""
    try:
        _set_setting("mini_on", bool(visible))
        win = _mini_window
        if win is not None:
            try:
                if visible:
                    win.show()
                else:
                    win.hide()
            except Exception as e:
                _log(f"mini window show/hide ব্যর্থ: {e!r}")
        elif visible:
            # window এখনো বানানো হয়নি (আগে mini_on=false ছিল) —
            # সম্ভব হলে এখন বানাই, নইলে পরের চালুতে আসবে।
            try:
                _create_mini_window()
            except Exception as e:
                _log(f"mini window এখন বানানো গেল না — পরের চালুতে "
                     f"আসবে: {e!r}")
    except Exception as e:
        _log(f"mini toggle ব্যর্থ: {e!r}")


def _on_main_closing(*args, **kwargs):
    """Close চাপলে বন্ধ নয় — tray-তে লুকিয়ে থাকে। False = veto।"""
    global _first_hide_toasted
    try:
        if _main_window is not None:
            _main_window.hide()
    except Exception as e:
        _log(f"main window hide ব্যর্থ: {e!r}")
    try:
        if not _first_hide_toasted:
            _first_hide_toasted = True
            show_toast("Sokhi",
                       "Sokhi tray-তে চলছে — tray আইকন থেকে আবার "
                       "খোলা যাবে, পুরোপুরি বন্ধ tray মেনু থেকে।")
    except Exception:
        pass
    return False


def _on_main_minimized(*args, **kwargs):
    try:
        if _main_window is not None:
            _main_window.hide()
    except Exception as e:
        _log(f"minimize-এ hide ব্যর্থ: {e!r}")
    return None


class Api:
    """pywebview js_api — একটাই অবজেক্ট, দুই window-তেই দেওয়া হয়।
    পেজ থেকে: window.pywebview.api.show_main() ইত্যাদি।"""

    def show_main(self):
        show_main()

    def open_browser(self):
        # v2.14: splash-এর বোতাম — জানালা আটকালে browser-এ খোলো।
        threading.Thread(
            target=lambda: _open_browser_fallback("splash বোতাম"),
            name="sokhi-open-browser", daemon=True).start()

    def toggle_fullscreen(self):
        global _is_fullscreen
        try:
            if _main_window is not None:
                _main_window.toggle_fullscreen()
                _is_fullscreen = not _is_fullscreen
        except Exception as e:
            _log(f"toggle_fullscreen ব্যর্থ: {e!r}")

    def exit_fullscreen(self):
        global _is_fullscreen
        try:
            if _main_window is not None and _is_fullscreen:
                _main_window.toggle_fullscreen()
                _is_fullscreen = False
        except Exception as e:
            _log(f"exit_fullscreen ব্যর্থ: {e!r}")


_api = Api()


MINI_HTML = """<!doctype html>
<html lang="bn"><head><meta charset="utf-8"><title>Sokhi</title>
<style>
  html,body{margin:0;height:100%;overflow:hidden;cursor:pointer;
       background:#0d1330;color:#e8ecff;user-select:none;
       font-family:'Hind Siliguri','Nirmala UI',sans-serif}
  body{display:flex;flex-direction:column;gap:8px;align-items:center;
       justify-content:center}
  .orb{width:74px;height:74px;border-radius:50%;
       background:radial-gradient(circle at 35% 30%,#a5f3fc,#38bdf8 45%,#8b5cf6 100%);
       box-shadow:0 0 34px #38bdf888;animation:p 1.8s ease-in-out infinite}
  @keyframes p{0%,100%{transform:scale(1)}50%{transform:scale(1.06)}}
  div.name{font-size:16px;font-weight:600}
  div.hint{font-size:11px;opacity:.65}
</style></head>
<body onclick="window.pywebview && window.pywebview.api && window.pywebview.api.show_main()">
  <div class="orb"></div><div class="name">Sokhi</div>
  <div class="hint">খুলতে ক্লিক করো</div>
</body></html>"""


def _mini_position():
    """ডান-নিচ কোণ (Windows-এ আসল screen মাপ), নইলে (100, 100)।"""
    try:
        if _IS_WINDOWS:
            user32 = ctypes.windll.user32  # type: ignore[attr-defined]
            w = int(user32.GetSystemMetrics(0))
            h = int(user32.GetSystemMetrics(1))
            if w > 200 and h > 220:
                return (w - 150 - 16, h - 170 - 48)
    except Exception as e:
        _log(f"mini position হিসাব ব্যর্থ: {e!r}")
    return (100, 100)


def _create_mini_window():
    """ভাসমান ছোট্ট Sokhi — frameless, সবসময় উপরে, ডান-নিচ কোণে।"""
    global _mini_window
    if _mini_window is not None or _webview_mod is None:
        return _mini_window
    x, y = _mini_position()
    _mini_window = _webview_mod.create_window(
        "Sokhi mini", html=MINI_HTML, js_api=_api,
        width=150, height=170, x=x, y=y,
        frameless=True, on_top=True, resizable=False)
    return _mini_window


# ------------------------------------------------------------- hotkey
def _hotkey_loop() -> None:
    """Ctrl+Alt+S — শুধু Windows (ctypes user32 RegisterHotKey)।"""
    try:
        if not _IS_WINDOWS:
            _log("hotkey শুধু Windows-এ — এই সিস্টেমে skip করা হলো।")
            return
        user32 = ctypes.windll.user32  # type: ignore[attr-defined]
        MOD_ALT = 0x0001
        MOD_CONTROL = 0x0002
        MOD_NOREPEAT = 0x4000
        WM_HOTKEY = 0x0312
        VK_S = 0x53

        class _POINT(ctypes.Structure):
            _fields_ = [("x", ctypes.c_long), ("y", ctypes.c_long)]

        class _MSG(ctypes.Structure):
            _fields_ = [("hwnd", ctypes.c_void_p),
                        ("message", ctypes.c_uint),
                        ("wParam", ctypes.c_size_t),
                        ("lParam", ctypes.c_ssize_t),
                        ("time", ctypes.c_ulong),
                        ("pt", _POINT)]

        try:
            user32.RegisterHotKey.restype = ctypes.c_bool
        except Exception:
            pass
        if not user32.RegisterHotKey(
                None, 1, MOD_CONTROL | MOD_ALT | MOD_NOREPEAT, VK_S):
            _log("Ctrl+Alt+S hotkey নিবন্ধন করা গেল না "
                 "(হয়তো অন্য app ধরে রেখেছে)।")
            return
        _log("hotkey চালু: Ctrl+Alt+S চাপলে Sokhi সামনে আসবে।")
        try:
            msg = _MSG()
            while not _quit_event.is_set():
                ret = user32.GetMessageW(ctypes.byref(msg), None, 0, 0)
                if ret <= 0:  # WM_QUIT বা ভুল
                    break
                if msg.message == WM_HOTKEY:
                    show_main()
                try:
                    user32.TranslateMessage(ctypes.byref(msg))
                    user32.DispatchMessageW(ctypes.byref(msg))
                except Exception:
                    pass
        finally:
            try:
                user32.UnregisterHotKey(None, 1)
            except Exception:
                pass
    except Exception as e:
        _log(f"hotkey thread ব্যর্থ — বাকি app চলবে: {e!r}")


# --------------------------------------------------------- PC health
def _check_disk_health() -> None:
    try:
        usage = shutil.disk_usage(str(APP_DIR))
        if usage.total > 0:
            free_pct = usage.free / usage.total * 100.0
            if free_pct < 10.0:
                _warn_once_per_day(
                    "disk_low", "ডিস্ক প্রায় ভরে গেছে 💾",
                    f"ডিস্কে মাত্র {free_pct:.0f}% জায়গা খালি আছে — "
                    "কিছু পুরনো ফাইল মুছে জায়গা করলে ভালো হয়।")
    except Exception as e:
        _log(f"disk health যাচাই ব্যর্থ: {e!r}")


def _check_memory_health() -> None:
    if not _IS_WINDOWS:
        return
    try:
        class _MEMORYSTATUSEX(ctypes.Structure):
            _fields_ = [("dwLength", ctypes.c_ulong),
                        ("dwMemoryLoad", ctypes.c_ulong),
                        ("ullTotalPhys", ctypes.c_ulonglong),
                        ("ullAvailPhys", ctypes.c_ulonglong),
                        ("ullTotalPageFile", ctypes.c_ulonglong),
                        ("ullAvailPageFile", ctypes.c_ulonglong),
                        ("ullTotalVirtual", ctypes.c_ulonglong),
                        ("ullAvailVirtual", ctypes.c_ulonglong),
                        ("ullAvailExtendedVirtual", ctypes.c_ulonglong)]

        stat = _MEMORYSTATUSEX()
        stat.dwLength = ctypes.sizeof(_MEMORYSTATUSEX)
        kernel32 = ctypes.windll.kernel32  # type: ignore[attr-defined]
        if kernel32.GlobalMemoryStatusEx(ctypes.byref(stat)):
            if int(stat.dwMemoryLoad) > 90:
                _warn_once_per_day(
                    "memory_high", "মেমরি প্রায় শেষ ⚠️",
                    f"RAM ব্যবহার {int(stat.dwMemoryLoad)}% — "
                    "ব্যবহার-না-করা app বন্ধ করলে PC হালকা হবে।")
    except Exception as e:
        _log(f"memory health যাচাই ব্যর্থ: {e!r}")


def _check_battery_health() -> None:
    if not _IS_WINDOWS:
        return
    try:
        class _SYSTEM_POWER_STATUS(ctypes.Structure):
            _fields_ = [("ACLineStatus", ctypes.c_byte),
                        ("BatteryFlag", ctypes.c_byte),
                        ("BatteryLifePercent", ctypes.c_byte),
                        ("SystemStatusFlag", ctypes.c_byte),
                        ("BatteryLifeTime", ctypes.c_ulong),
                        ("BatteryFullLifeTime", ctypes.c_ulong)]

        status = _SYSTEM_POWER_STATUS()
        kernel32 = ctypes.windll.kernel32  # type: ignore[attr-defined]
        if kernel32.GetSystemPowerStatus(ctypes.byref(status)):
            ac_off = int(status.ACLineStatus) == 0
            pct = int(status.BatteryLifePercent)
            if ac_off and 0 <= pct <= 20:
                _warn_once_per_day(
                    "battery_low", "ব্যাটারি কম 🔋",
                    f"ব্যাটারি মাত্র {pct}% আর চার্জার লাগানো নেই — "
                    "এখনই চার্জার লাগাও, নইলে কাজ হারাতে পারে।")
    except Exception as e:
        _log(f"battery health যাচাই ব্যর্থ: {e!r}")


def _health_loop() -> None:
    """প্রতি ৬০ সেকেন্ডে disk / RAM / battery যাচাই (সতর্কতা দিনে একবার)।"""
    while not _quit_event.is_set():
        if _quit_event.wait(60.0):
            break
        for check in (_check_disk_health, _check_memory_health,
                      _check_battery_health):
            try:
                check()
            except Exception as e:
                _log(f"health check ব্যর্থ: {e!r}")


# --------------------------------------------------------- eye break
def _eye_break_loop() -> None:
    """প্রতি ১২০০ সেকেন্ডে (২০ মিনিট) চোখের বিরতির মনে করানো।"""
    while not _quit_event.is_set():
        if _quit_event.wait(1200.0):
            break
        try:
            if _setting("eye_break_on"):
                show_toast("চোখের বিরতি 👀",
                           "২০ সেকেন্ড দূরের কিছুতে তাকাও — "
                           "20-20-20 নিয়ম।")
        except Exception as e:
            _log(f"eye break toast ব্যর্থ: {e!r}")


# --------------------------------------------------------- clipboard
def _read_clipboard_text_windows():
    """CF_UNICODETEXT পড়া (ctypes) — Windows ছাড়া/ব্যর্থ হলে None।"""
    if not _IS_WINDOWS:
        return None
    user32 = ctypes.windll.user32      # type: ignore[attr-defined]
    kernel32 = ctypes.windll.kernel32  # type: ignore[attr-defined]
    CF_UNICODETEXT = 13
    try:
        user32.GetClipboardData.restype = ctypes.c_void_p
        kernel32.GlobalLock.restype = ctypes.c_void_p
        kernel32.GlobalSize.restype = ctypes.c_size_t
    except Exception:
        pass
    opened = False
    handle = None
    ptr = None
    try:
        if not user32.OpenClipboard(None):
            return None
        opened = True
        handle = user32.GetClipboardData(CF_UNICODETEXT)
        if not handle:
            return None
        ptr = kernel32.GlobalLock(handle)
        if not ptr:
            return None
        try:
            size = int(kernel32.GlobalSize(handle))
        except Exception:
            size = 0
        if size > 400000:  # >200K UTF-16 chars: skip, do not copy
            return None
        if size and size >= 2:
            raw = ctypes.string_at(ptr, size)
            text = raw.decode("utf-16le", errors="ignore")
            return text.rstrip("\x00")
        return ctypes.wstring_at(ptr)
    except Exception as e:
        _log(f"clipboard পড়া ব্যর্থ: {e!r}")
        return None
    finally:
        try:
            if ptr and handle:
                kernel32.GlobalUnlock(handle)
        except Exception:
            pass
        try:
            if opened:
                user32.CloseClipboard()
        except Exception:
            pass


def _clipboard_loop() -> None:
    """শুধু Windows: লম্বা নতুন লেখা কপি হলে (সর্বোচ্চ ১০ মিনিটে একবার)
    সেভ + toast। Poll প্রতি ১.৫ সেকেন্ড।"""
    global _last_clipboard_hash, _last_clipboard_toast_at
    if not _IS_WINDOWS:
        _log("clipboard-নজর শুধু Windows-এ — এই সিস্টেমে skip।")
        return
    while not _quit_event.is_set():
        if _quit_event.wait(4.0):
            break
        try:
            if not _setting("clipboard_on"):
                continue
            text = _read_clipboard_text_windows()
            if not text or len(text) > 200000:
                continue
            if len(text) < 40 or " " not in text:
                continue
            digest = hashlib.sha256(text.encode("utf-8")).hexdigest()
            if digest == _last_clipboard_hash:
                continue
            _last_clipboard_hash = digest
            now = time.time()
            if now - _last_clipboard_toast_at < 600.0:
                continue
            _last_clipboard_toast_at = now
            try:
                DATA_DIR.mkdir(parents=True, exist_ok=True)
                CLIPBOARD_FILE.write_text(text, encoding="utf-8")
            except Exception as e:
                _log(f"clipboard_last.txt লেখা গেল না: {e!r}")
            show_toast("ক্লিপবোর্ড 📋",
                       "নতুন লেখা কপি হয়েছে — Sokhi-তে বলো "
                       "'ক্লিপবোর্ড বুঝাও'")
        except Exception as e:
            _log(f"clipboard watcher-এ ভুল: {e!r}")


# --------------------------------------------------------- auto-update
def _version_tuple(value) -> tuple:
    parts = []
    try:
        for piece in str(value or "0").strip().lstrip("vV").split("."):
            num = ""
            for ch in piece:
                if ch.isdigit():
                    num += ch
                else:
                    break
            parts.append(int(num) if num else 0)
    except Exception:
        return (0,)
    return tuple(parts) or (0,)


def _update_check_once() -> None:
    """চালুর ~৫ সেকেন্ড পর একবার manifest যাচাই — নতুন version থাকলে
    শুধু toast; নিজে কখনো কিছু download/install করে না।"""
    try:
        if _quit_event.wait(0.5):
            return
        update_url = ""
        try:
            if CONFIG_FILE.exists():
                cfg = json.loads(CONFIG_FILE.read_text(encoding="utf-8"))
                if isinstance(cfg, dict):
                    update_url = str(cfg.get("update_url") or "").strip()
        except Exception as e:
            _log(f"update যাচাই: config.json পড়া গেল না: {e!r}")
            return
        if not update_url:
            _log("update যাচাই: config.json-এ update_url নেই — skip।")
            return
        local_version = "0"
        try:
            if VERSION_FILE.exists():
                vraw = json.loads(VERSION_FILE.read_text(encoding="utf-8"))
                if isinstance(vraw, dict):
                    local_version = str(vraw.get("version") or "0")
        except Exception as e:
            _log(f"update যাচাই: version.json পড়া গেল না: {e!r}")
        try:
            req = urllib.request.Request(
                update_url, headers={"User-Agent": "Sokhi-Launcher"})
            with urllib.request.urlopen(req, timeout=10) as resp:
                manifest = json.loads(
                    resp.read().decode("utf-8", errors="replace"))
        except Exception as e:
            _log(f"update যাচাই: manifest আনা গেল না: {e!r}")
            return
        remote_version = ""
        if isinstance(manifest, dict):
            remote_version = str(manifest.get("version") or "").strip()
        if not remote_version:
            _log("update যাচাই: manifest-এ version নেই — skip।")
            return
        if _version_tuple(remote_version) > _version_tuple(local_version):
            if not _once_ever(f"update_notified:{remote_version}"):
                show_toast(
                    "নতুন আপডেট 🎉",
                    f"Sokhi v{remote_version} এসেছে — নিতে চাইলে "
                    "Sokhi-তে বলো 'আপগ্রেড চেক করো'। তোমার সম্মতি "
                    "ছাড়া কিছু বসবে না।")
            else:
                _log(f"update v{remote_version}-এর toast আগেই দেওয়া "
                     "হয়েছে — আবার নয়।")
        else:
            _log(f"update যাচাই: Sokhi হালনাগাদ আছে "
                 f"(local={local_version}, remote={remote_version})।")
    except Exception as e:
        _log(f"update যাচাই ব্যর্থ — বাকি app চলবে: {e!r}")


# -------------------------------------------------------------- explain
_EXPLAIN_SUFFIXES = {".txt", ".md", ".py", ".json", ".csv", ".log",
                     ".html"}
_EXPLAIN_MAX_BYTES = 200 * 1024
_EXPLAIN_MAX_CHARS = 4000


def _parse_explain_arg():
    """argv-তে --explain <path> থাকলে path, নইলে None।"""
    try:
        args = sys.argv[1:]
        if "--explain" in args:
            idx = args.index("--explain")
            if idx + 1 < len(args):
                return args[idx + 1]
            _log("--explain দেওয়া হয়েছে কিন্তু ফাইলের পথ নেই।")
    except Exception as e:
        _log(f"--explain খোঁজা ব্যর্থ: {e!r}")
    return None


def _do_explain(path_str: str) -> None:
    """ফাইলটা সার্ভারের /api/chat-এ পাঠিয়ে সহজ বাংলায় বোঝাতে বলা।
    এখানে শুধু অনুরোধ পাঠানো হয় — উত্তর Sokhi নিজে chat-এ দেখায়/
    বলে (উইন্ডো এর পরেই খোলে)। ভুল হলে log; app থামে না।"""
    try:
        path = Path(path_str)
        if not path.exists() or not path.is_file():
            msg = f"--explain: ফাইল পাওয়া গেল না: {path_str}"
            _log(msg)
            show_toast("Sokhi — ফাইল বোঝানো", msg)
            return
        try:
            size = path.stat().st_size
        except Exception:
            size = 0
        if path.suffix.lower() not in _EXPLAIN_SUFFIXES or \
                size >= _EXPLAIN_MAX_BYTES:
            msg = (f"এই ফাইলটা বোঝানো যাবে না (ধরন "
                   f"{path.suffix or 'অজানা'}, সাইজ {size} bytes) — "
                   "শুধু .txt/.md/.py/.json/.csv/.log/.html আর "
                   "200KB-র ছোট ফাইল হয়।")
            _log(f"--explain অসমর্থিত ফাইল: {path} — {msg}")
            show_toast("Sokhi — ফাইল বোঝানো", msg)
            return
        try:
            text = path.read_text(encoding="utf-8",
                                  errors="replace")[:_EXPLAIN_MAX_CHARS]
        except Exception as e:
            _log(f"--explain: ফাইল পড়া গেল না: {e!r}")
            return
        pin = ""
        try:
            if PIN_FILE.exists():
                pin = PIN_FILE.read_text(encoding="utf-8").strip()
        except Exception as e:
            _log(f"--explain: pin.txt পড়া গেল না: {e!r}")
        payload = json.dumps(
            {"message": "এই ফাইলটা সহজ বাংলায় বুঝিয়ে দাও:\n\n" + text},
            ensure_ascii=False).encode("utf-8")
        headers = {"Content-Type": "application/json"}
        if pin:
            headers["X-PIN"] = pin
        req = urllib.request.Request(URL + "/api/chat", data=payload,
                                     headers=headers, method="POST")
        try:
            with urllib.request.urlopen(req, timeout=60) as resp:
                body = resp.read().decode("utf-8", errors="replace")
            _log(f"--explain পাঠানো হলো ({path.name}) — সার্ভারের জবাব: "
                 f"{body[:300]}")
        except Exception as e:
            _log(f"--explain: /api/chat-এ পাঠানো ব্যর্থ: {e!r}")
    except Exception as e:
        _log(f"--explain ব্যর্থ — উইন্ডো স্বাভাবিকভাবেই খুলবে: {e!r}")


# ------------------------------------------------- background services
def _start_background_services() -> None:
    """v2.10 boot stagger: tray+hotkey+toast first, the rest spread
    over 15/30/60s so boot never piles everything into one second."""
    def _thread(name, fn):
        return lambda: threading.Thread(target=fn, name=name,
                                        daemon=True).start()
    # v2.14: tray/hotkey/toast পেজ লোডের সঙ্গে একই সেকেন্ডে নয় —
    # _bg_services পেজ লোডের পর ডাকে, তার ওপর এখানেও stagger।
    # Safe mode-এ শুধু heartbeat/show-flag/toast, বাকি সব বন্ধ।
    if _SAFE_MODE:
        plan = [
            (0, "heartbeat", _thread("sokhi-heartbeat",
                                     _heartbeat_watcher)),
            (2, "show-flag", _thread("sokhi-showflag",
                                     _show_flag_watcher)),
            (5, "toast watcher", _thread("sokhi-toast",
                                         _toast_watcher_loop)),
        ]
    else:
        plan = [
            (0, "heartbeat", _thread("sokhi-heartbeat",
                                     _heartbeat_watcher)),
            (3, "toast watcher", _thread("sokhi-toast",
                                         _toast_watcher_loop)),
            (6, "tray", _start_tray),
            (9, "hotkey", _thread("sokhi-hotkey", _hotkey_loop)),
            (9, "show-flag", _thread("sokhi-showflag",
                                     _show_flag_watcher)),
            (20, "clipboard", _thread("sokhi-clipboard",
                                      _clipboard_loop)),
            (35, "update check", _thread("sokhi-update",
                                         _update_check_once)),
            (60, "PC health", _thread("sokhi-health", _health_loop)),
            (60, "eye break", _thread("sokhi-eye", _eye_break_loop)),
        ]

    def _run_plan():
        t0 = time.time()
        for at, name, starter in plan:
            wait = at - (time.time() - t0)
            if wait > 0 and _quit_event.wait(wait):
                return
            try:
                starter()
                _boot_log(f"background service: {name}")
            except Exception as e:
                _log(f"background সেবা চালু ব্যর্থ ({name}) — বাকিগুলো "
                     f"চলবে: {e!r}")
    threading.Thread(target=_run_plan, name="sokhi-bg-plan",
                     daemon=True).start()


# ----------------------------------------------------------------- server
# v2.11: UI process আর server আলাদা process। UI supervisor thread
# দিয়ে server child পাহারা দেয়; "--sokhi-server" mode-এ এই একই
# launcher sokhi.py runpy চালায় (tray/window/single-instance নয়)।
_orig_browser_open = webbrowser.open
HEALTH_URL = URL + "/api/healthz"
_SERVER_STARTUP_GRACE_S = 45.0
_SERVER_HEALTH_FAIL_LIMIT = 3
_SERVER_MAX_RESTARTS_PER_HOUR = 5

_server_child = None                # আমাদের spawn করা Popen (থাকলে)
_server_child_lock = threading.Lock()
_server_healthy = threading.Event()
_supervisor_exhausted = threading.Event()
_server_status_lock = threading.Lock()
_server_status = {"text": "সার্ভার জাগছে…", "kind": "starting",
                  "since": time.time(), "show_check": False}
_banner_inflight = threading.Lock()


def server_up(timeout: float = 0.6) -> bool:
    try:
        with socket.create_connection(("127.0.0.1", PORT), timeout=timeout):
            return True
    except OSError:
        return False


def _health_check(timeout: float = 1.5) -> tuple:
    """(healthy, port_busy)। /api/healthz 2xx = সুস্থ; 5xx = অসুস্থ
    কিন্তু port ব্যস্ত; endpoint না থাকলে (404/405/501) socket
    fallback — port জবাব দিলেই সুস্থ ধরা হয়। অন্য 4xx (যেমন PIN
    401) মানে সার্ভার সাড়া দিচ্ছে — restart করে লাভ নেই, সুস্থ ধরি।
    সাড়া না পেলে socket দিয়ে দেখি port ব্যস্ত কি না (ব্যস্ত হলে
    দ্বিতীয় spawn নয়)।"""
    try:
        req = urllib.request.Request(
            HEALTH_URL, headers={"User-Agent": "Sokhi-Launcher",
                                 "Cache-Control": "no-cache"})
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            code = int(getattr(resp, "status", 200) or 200)
            body = resp.read(4096)
        if 200 <= code < 300:
            try:  # {"ok": false} জাতীয় জবাব এলে অসুস্থ ধরো
                data = json.loads(body.decode("utf-8", errors="replace"))
                if isinstance(data, dict) and (
                        data.get("ok") is False
                        or str(data.get("status") or "").lower()
                        in ("down", "error", "unhealthy")):
                    return (False, True)
            except Exception:
                pass
            return (True, True)
        if code >= 500:
            return (False, True)
        return (True, True)
    except urllib.error.HTTPError as e:
        try:
            e.close()
        except Exception:
            pass
        if e.code in (404, 405, 501):  # healthz এখনো নেই — socket fallback
            busy = server_up(0.5)
            return (busy, busy)
        if e.code >= 500:
            return (False, True)
        return (True, True)
    except Exception:
        busy = server_up(0.4)
        return (False, busy)


def wait_for_server(timeout_s: float = 90.0) -> bool:
    deadline = time.time() + timeout_s
    while time.time() < deadline:
        if _quit_event.is_set() or _supervisor_exhausted.is_set():
            return _health_check(1.0)[0]
        if _health_check(1.0)[0]:
            return True
        _quit_event.wait(0.5)
    return _health_check(1.0)[0]


# ------------------------------------------- server অবস্থা জানালায়
def _set_server_status(text: str, kind: str) -> None:
    """kind: starting/restarting/stuck/failed/ok। Splash step আর
    পেজ লোডের পরের banner — দুটোই এই এক অবস্থা থেকে যায়।"""
    with _server_status_lock:
        if (_server_status["text"] == text
                and _server_status["kind"] == kind):
            return
        prev_kind = _server_status["kind"]
        _server_status.update(
            text=text, kind=kind, since=time.time(),
            show_check=(kind == "ok" and prev_kind != "ok"))
    _log(f"সার্ভার অবস্থা: {text}")
    # v2.12: supervisor-এর অবস্থাই boot ধাপে (splash checklist) যাক
    try:
        if kind == "ok":
            if not _health_ok_at[0]:
                _health_ok_at[0] = time.time()
            _boot_step("server", "সার্ভার চালু আছে", done=True)
            _boot_step("health", "সার্ভার সাড়া দিচ্ছে ✓", done=True)
        elif kind in ("starting", "restarting"):
            _boot_step("health", text)
    except Exception:
        pass
    _apply_server_banner_async()


def _apply_server_banner_async() -> None:
    """Banner বসানো আলাদা thread-এ — UI আটকে থাকলে evaluate_js
    ব্লক করলেও supervisor-এর restart আটকায় না। আগেরটা চললে
    নতুনটা বাদ; supervisor প্রতি loop-এ আবার ডাকে, তাই সর্বশেষ
    অবস্থাটাই শেষে পৌঁছায় (পেজ বদলালেও banner ফিরে আসে)।"""
    if not _banner_inflight.acquire(blocking=False):
        return

    def _run() -> None:
        try:
            _apply_server_banner()
        except Exception:
            pass
        finally:
            _banner_inflight.release()

    try:
        threading.Thread(target=_run, name="sokhi-banner",
                         daemon=True).start()
    except Exception:
        _banner_inflight.release()


def _apply_server_banner() -> None:
    win = _main_window
    if win is None:
        return
    with _server_status_lock:
        text = _server_status["text"]
        kind = _server_status["kind"]
        since = _server_status["since"]
        show_check = _server_status["show_check"]
    # সুস্থ হলে banner সরে যায়; শুধু সেরে ওঠার মুহূর্তে ✓ অল্পক্ষণ।
    if kind == "ok" and not (show_check and time.time() - since < 2.5):
        js = ("var e=document.getElementById('sokhi-server-banner');"
              "if(e)e.remove();")
    else:
        js = (
            "(function(){var t=%s;"
            "var s=document.getElementById('step');"
            "if(s){s.textContent=t;return;}"  # splash-এ step-ই যথেষ্ট
            "var e=document.getElementById('sokhi-server-banner');"
            "if(!e){e=document.createElement('div');"
            "e.id='sokhi-server-banner';"
            "e.style.cssText='position:fixed;top:14px;left:50%%;"
            "transform:translateX(-50%%);z-index:2147483647;"
            "background:rgba(13,19,48,.94);color:#e8ecff;"
            "padding:10px 18px;border-radius:18px;line-height:1.5;"
            "font:600 14px \"Hind Siliguri\",\"Nirmala UI\",sans-serif;"
            "box-shadow:0 8px 30px rgba(0,0,0,.35);"
            "pointer-events:none;max-width:92vw;text-align:center';"
            "document.body.appendChild(e);}"
            "e.textContent=t;})()"
            % json.dumps(text, ensure_ascii=False))
    try:
        win.evaluate_js(js)
    except Exception:
        pass  # জানালা এখনো তৈরি নয়/বন্ধ — চুপ; পরের loop-এ আবার হবে


# ------------------------------------------- server child spawn/stop
def _rotate_server_log() -> None:
    """হালকা rotation: 1MB ছাড়ালে শেষ ~200KB রেখে বাকিটা ফেলো।
    শুধু spawn-এর আগে ডাকা হয়, যখন আমাদের child চলছে না।"""
    try:
        if (SERVER_LOG_FILE.exists()
                and SERVER_LOG_FILE.stat().st_size > 1024 * 1024):
            tail = SERVER_LOG_FILE.read_bytes()[-200 * 1024:]
            SERVER_LOG_FILE.write_bytes(tail)
    except Exception:
        pass


def _spawn_server_child():
    """Server child চালু করে Popen ফেরত দেয়; ব্যর্থ হলে None।
    Frozen হলে নিজের exe-ই --sokhi-server mode-এ, dev হলে এই
    ফাইলটাই। stdout/stderr data/sokhi-server.log-এ append।"""
    global _server_child
    if _quit_event.is_set():
        return None
    with _server_child_lock:
        if _server_child is not None and _server_child.poll() is None:
            return _server_child
        try:
            DATA_DIR.mkdir(parents=True, exist_ok=True)
            _rotate_server_log()
            if getattr(sys, "frozen", False):
                cmd = [sys.executable, "--sokhi-server"]
            else:
                cmd = [sys.executable,
                       str(Path(__file__).resolve()), "--sokhi-server"]
            env = dict(os.environ)
            env["SOKHI_SERVER_CHILD"] = "1"
            # v2.12: safe mode + launcher diagnostic server-কে জানাও
            # (শুধু পথ/version — key/PIN কখনো env-এ নয়)।
            if _SAFE_MODE:
                env["SOKHI_SAFE_MODE"] = "1"
            env["SOKHI_LAUNCHER_VERSION"] = LAUNCHER_VERSION
            env["SOKHI_LAUNCHER_DIAG"] = str(LAUNCHER_DIAG_FILE)
            env["SOKHI_EXE_PATH"] = str(sys.executable)
            env["PYTHONIOENCODING"] = "utf-8"
            env.setdefault("PYTHONUTF8", "1")
            kwargs = {"cwd": str(APP_DIR), "env": env,
                      "stdin": subprocess.DEVNULL,
                      "stderr": subprocess.STDOUT}
            if _IS_WINDOWS:
                kwargs["creationflags"] = getattr(
                    subprocess, "CREATE_NO_WINDOW", 0)
            fh = open(SERVER_LOG_FILE, "ab")
            try:
                fh.write(("\n=== [%s] server child চালু হচ্ছে "
                          "(UI pid=%d) ===\n"
                          % (time.strftime("%Y-%m-%d %H:%M:%S"),
                             os.getpid())).encode("utf-8"))
                fh.flush()
                proc = subprocess.Popen(cmd, stdout=fh, **kwargs)
            finally:
                fh.close()  # child নিজের copy ধরে রেখেছে
            _server_child = proc
        except Exception as e:
            _log(f"server child চালু করা গেল না: {e!r}")
            return None
    _log(f"server child চালু: pid={proc.pid}")
    _boot_step("server",
               "সার্ভার চালু করা হয়েছে — সাড়ার অপেক্ষা করছি…",
               done=True)
    _boot_step("health", "সার্ভারের সাড়ার অপেক্ষা করছি (health check)…")
    return proc


def _get_server_child():
    with _server_child_lock:
        return _server_child


def _clear_server_child(child) -> None:
    global _server_child
    with _server_child_lock:
        if _server_child is child:
            _server_child = None


def _stop_server_child(reason: str = "") -> None:
    """আমাদের child থাকলে terminate→wait→kill। বাইরের (external)
    সার্ভার কখনো ছোঁয়া হয় না — সেটা আমাদের নয়।"""
    global _server_child
    with _server_child_lock:
        child = _server_child
        _server_child = None
    if child is None:
        return
    try:
        rc = child.poll()
        if rc is not None:
            _log(f"server child আগেই বন্ধ (pid={child.pid}, rc={rc})।")
            return
        _log(f"server child থামাচ্ছি (pid={child.pid}"
             f"{', ' + reason if reason else ''})…")
        child.terminate()
        try:
            child.wait(timeout=5)
        except subprocess.TimeoutExpired:
            _log("server child terminate-এ থামল না — kill করছি।")
            child.kill()
            child.wait(timeout=3)
        _log(f"server child থেমেছে (pid={child.pid}, "
             f"rc={child.poll()})।")
    except Exception as e:
        _log(f"server child থামাতে ভুল: {e!r}")


def _quit_flag_active() -> bool:
    """এই session চলাকালে লেখা quit flag-ই আসল quit সংকেত; আগের
    session-এর পুরনো flag (tray quit-এর পর রয়ে যাওয়া) নতুন চালুতে
    supervisor থামাবে না।"""
    try:
        return (QUIT_FLAG.exists()
                and QUIT_FLAG.stat().st_mtime > _BOOT_T0)
    except Exception:
        return False


def _server_child_error_text() -> str:
    """Server child মরলে log-এর শেষ থেকে স্পষ্ট Bangla কারণ।
    Import error হলে module-এর নাম + করণীয় — চুপচাপ ঝুলবে না।"""
    try:
        tail = SERVER_LOG_FILE.read_bytes()[-20000:].decode(
            "utf-8", errors="replace")
    except Exception:
        return ""
    import re as _re
    m = None
    for m in _re.finditer(r"No module named '([^']+)'", tail):
        pass
    if m:
        return ("সার্ভার চালু হয়নি বাবু — ভেতরের অংশ '%s' পাওয়া "
                "যায়নি। করণীয়: Sokhi-Update-One-Click.bat চালাও, "
                "build চাইলে Y দাও, তারপর Desktop আইকন থেকে চালাও।"
                % m.group(1))
    if "Traceback" in tail:
        lines = [ln.strip() for ln in tail.splitlines() if ln.strip()]
        last = lines[-1][:160] if lines else ""
        if last:
            return ("সার্ভার চালু হয়নি বাবু — কারণ: %s। করণীয়: "
                    "updater চালিয়ে build-এ Y দাও, তবু হলে "
                    "data/sokhi-server.log পাঠাও।" % last)
    return ""


# ------------------------------------------- supervisor
def _supervisor_loop() -> None:
    """Server পাহারা: প্রতি ~২ সেকেন্ডে child poll + health।
    Child মরলে / health পরপর ৩ বার ব্যর্থ হলে (শুরুর grace ৪৫
    সেকেন্ড বাদে) backoff দিয়ে restart, ঘণ্টায় সর্বোচ্চ ৫ বার।
    Port আগেই ব্যস্ত থাকলে (external সার্ভার) spawn নয় — শুধু
    নজর; সেটা মরলে (port ফাঁকা হলে) নিজের child চালু হয়।"""
    stamps = []            # এই ঘণ্টায় restart-এর সময়গুলো
    streak = 0             # পরপর restart (backoff-এর জন্য)
    fails = 0              # পরপর health ব্যর্থতা
    down_checks = 0        # পরপর port-ফাঁকা দেখা (external মৃত্যু)
    grace_until = 0.0
    ever_healthy = False   # এই child একবার সুস্থ হয়েছিল কি না
    healthy_since = None
    next_spawn_at = None
    pending_text = "সার্ভার আটকে গেছে — নিজে আবার চালু করছি বাবু…"
    initial = True
    external_logged = False
    exhausted_text = ("সার্ভার বারবার আটকে যাচ্ছে বাবু — এক ঘণ্টায় "
                      "৫ বার চেষ্টা শেষ, data/sokhi-server.log দেখো")

    def _schedule_restart(text: str) -> None:
        nonlocal streak, next_spawn_at, pending_text
        now = time.time()
        stamps[:] = [t for t in stamps if now - t < 3600]
        pending_text = text
        if len(stamps) >= _SERVER_MAX_RESTARTS_PER_HOUR:
            _supervisor_exhausted.set()
            next_spawn_at = stamps[0] + 3600  # ঘণ্টা ঘুরলে আবার চেষ্টা
            _log("supervisor: ঘণ্টায় ৫ বার restart সীমা শেষ — "
                 "আপাতত থামছি, log দেখো (data/sokhi-server.log)।")
            _set_server_status(text if "করণীয়" in text else exhausted_text, "failed")
            show_toast("Sokhi সার্ভার", text if "করণীয়" in text else exhausted_text)
            return
        streak += 1
        delay = min(30.0, float(2 ** streak))  # 2,4,8,16,30…
        next_spawn_at = now + delay
        _log(f"supervisor: {delay:.0f} সেকেন্ড পর server restart "
             f"(পরপর {streak} বার, এই ঘণ্টায় {len(stamps)} বার হয়েছে)।")
        _set_server_status(text, "restarting")

    def _do_spawn(is_restart: bool) -> None:
        nonlocal grace_until, ever_healthy, fails, down_checks
        nonlocal next_spawn_at, initial
        if _quit_event.is_set():
            return
        if server_up(0.3):  # এর মধ্যে কেউ port নিয়ে নিয়েছে
            _log("supervisor: port এখন ব্যস্ত — spawn বাদ, "
                 "external সার্ভার হিসেবে নজর রাখছি।")
            next_spawn_at = None
            initial = False
            return
        proc = _spawn_server_child()
        initial = False
        if proc is None:
            # Spawn ব্যর্থতাও restart চেষ্টা হিসেবে গোনা হয়, নইলে
            # quota কখনো শেষ না হয়ে চিরকাল চেষ্টা চলত।
            stamps.append(time.time())
            _schedule_restart(
                "সার্ভার চালু করা গেল না — আবার চেষ্টা করছি বাবু…")
            return
        if is_restart:
            stamps.append(time.time())
        _supervisor_exhausted.clear()
        grace_until = time.time() + _SERVER_STARTUP_GRACE_S
        ever_healthy = False
        fails = 0
        down_checks = 0
        next_spawn_at = None
        _set_server_status("সার্ভার জাগছে…", "starting")

    _log("supervisor চালু — server child/health পাহারা দিচ্ছি।")
    while not _quit_event.is_set():
        try:
            if _quit_flag_active():
                _log("supervisor: quit flag — restart নয়, "
                     "child থামিয়ে শেষ করছি।")
                _quit_event.set()
                _set_server_status("Sokhi বন্ধ করা হচ্ছে…", "failed")
                _stop_server_child("quit flag")
                break
            now = time.time()
            child = _get_server_child()
            if child is not None:
                rc = child.poll()
                if rc is not None:
                    _clear_server_child(child)
                    _server_healthy.clear()
                    healthy_since = None
                    fails = 0
                    ever_healthy = False
                    _log(f"server child মরে গেছে (pid={child.pid}, "
                         f"rc={rc})।")
                    if _quit_event.is_set():
                        break
                    healthy, busy = _health_check()
                    if healthy:
                        initial = False
                        _server_healthy.set()
                        _log("অন্য সার্ভার সাড়া দিচ্ছে — external "
                             "হিসেবে নজর রাখছি, spawn নয়।")
                        _set_server_status("সার্ভার চালু হয়েছে ✓", "ok")
                    elif busy:
                        initial = False
                        _set_server_status(
                            "পুরোনো Sokhi আটকে থাকতে পারে বাবু — tray থেকে Quit করে আবার চালাও…",
                            "stuck")
                    else:
                        _err = _server_child_error_text()
                        if _err:
                            _log("server child error: " + _err)
                            show_toast("Sokhi সার্ভার", _err)
                        _schedule_restart(
                            _err or "সার্ভার বন্ধ হয়ে গেছে — নিজে আবার "
                            "চালু করছি বাবু…")
                else:
                    healthy, _busy = _health_check()
                    if healthy:
                        if not ever_healthy:
                            ever_healthy = True
                            _log(f"সার্ভার চালু: {URL} "
                                 f"({time.time() - _BOOT_T0:.1f}s)")
                        fails = 0
                        _server_healthy.set()
                        if healthy_since is None:
                            healthy_since = now
                        elif now - healthy_since >= 60:
                            streak = 0  # অনেকক্ষণ সুস্থ — backoff reset
                        _supervisor_exhausted.clear()
                        _set_server_status("সার্ভার চালু হয়েছে ✓", "ok")
                    else:
                        _server_healthy.clear()
                        healthy_since = None
                        if not ever_healthy and now < grace_until:
                            _set_server_status("সার্ভার জাগছে…",
                                               "starting")
                        else:
                            fails += 1
                            _log(f"supervisor: health ব্যর্থ "
                                 f"({fails}/{_SERVER_HEALTH_FAIL_LIMIT})")
                            if fails >= _SERVER_HEALTH_FAIL_LIMIT:
                                _set_server_status(
                                    "সার্ভার আটকে গেছে — নিজে আবার "
                                    "চালু করছি বাবু…", "restarting")
                                _stop_server_child("health ব্যর্থ")
                                fails = 0
                                ever_healthy = False
                                _schedule_restart(
                                    "সার্ভার আটকে গেছে — নিজে আবার "
                                    "চালু করছি বাবু…")
                            else:
                                _set_server_status(
                                    "সার্ভার সাড়া দিচ্ছে না বাবু — "
                                    "দেখছি…", "stuck")
            else:
                healthy, busy = _health_check()
                if healthy:
                    if not external_logged:
                        external_logged = True
                        _log("সার্ভার আগেই চলছে (আমাদের child নয়) — "
                             "দ্বিতীয় spawn নয়, supervisor শুধু "
                             "health দেখবে।")
                    initial = False
                    fails = 0
                    down_checks = 0
                    next_spawn_at = None
                    streak = 0
                    stamps.clear()
                    _server_healthy.set()
                    _supervisor_exhausted.clear()
                    _set_server_status("সার্ভার চালু হয়েছে ✓", "ok")
                elif busy:
                    # External সার্ভার port ধরে আছে কিন্তু সাড়া নেই —
                    # আমাদের নয় বলে মারতে পারি না, spawn-ও নয়
                    # (port ব্যস্ত); port ফাঁকা হলেই নিজের child যাবে।
                    _server_healthy.clear()
                    down_checks = 0
                    fails += 1
                    if initial and now - _BOOT_T0 < _SERVER_STARTUP_GRACE_S:
                        _set_server_status("সার্ভার জাগছে…", "starting")
                    else:
                        if fails == _SERVER_HEALTH_FAIL_LIMIT:
                            _log("supervisor: external সার্ভার সাড়া "
                                 "দিচ্ছে না, port ব্যস্ত — অপেক্ষা "
                                 "করছি, port ফাঁকা হলে নিজের child "
                                 "চালু করব।")
                        _set_server_status(
                            "পুরোনো Sokhi আটকে থাকতে পারে বাবু — tray থেকে Quit করে আবার চালাও…",
                            "stuck")
                else:
                    _server_healthy.clear()
                    fails = 0
                    down_checks += 1
                    if initial:
                        _do_spawn(is_restart=False)
                    elif next_spawn_at is not None:
                        if now >= next_spawn_at:
                            stamps[:] = [t for t in stamps
                                         if now - t < 3600]
                            if len(stamps) >= _SERVER_MAX_RESTARTS_PER_HOUR:
                                _set_server_status(exhausted_text,
                                                   "failed")
                            else:
                                _do_spawn(is_restart=True)
                        elif _supervisor_exhausted.is_set():
                            _set_server_status(exhausted_text, "failed")
                        else:
                            _set_server_status(pending_text,
                                               "restarting")
                    elif down_checks >= 2:
                        # External সার্ভার মরে গেছে — নিজের child যাক।
                        _log("supervisor: external সার্ভার আর নেই — "
                             "নিজের server child চালু করছি।")
                        external_logged = False
                        _schedule_restart(
                            "সার্ভার বন্ধ হয়ে গেছে — নিজে আবার "
                            "চালু করছি বাবু…")
                    else:
                        _set_server_status(
                            "সার্ভার বন্ধ হয়ে গেছে — নিজে আবার "
                            "চালু করছি বাবু…", "restarting")
        except Exception as e:
            _log(f"supervisor loop-এ ভুল — পাহারা চলবে: {e!r}")
        _apply_server_banner_async()
        _quit_event.wait(2.0)
    _log("supervisor শেষ।")


# ------------------------------------------- --sokhi-server mode
def _stdio_for_server_child() -> None:
    """Windowed exe-তে sys.stdout/stderr None থাকতে পারে — বাবা
    process fd 1/2 sokhi-server.log-এ জুড়ে দিয়েছে, সেখানেই ফেরত
    জোড়া দিই (না পারলে সরাসরি log ফাইল)।"""
    for fd, name in ((1, "stdout"), (2, "stderr")):
        if getattr(sys, name) is None:
            stream = None
            try:
                stream = os.fdopen(fd, "w", encoding="utf-8",
                                   errors="replace", closefd=False,
                                   buffering=1)
            except Exception:
                stream = None
            if stream is None:
                try:
                    DATA_DIR.mkdir(parents=True, exist_ok=True)
                    stream = open(SERVER_LOG_FILE, "a",
                                  encoding="utf-8", errors="replace",
                                  buffering=1)
                except Exception:
                    stream = open(os.devnull, "w")
            setattr(sys, name, stream)
        try:
            getattr(sys, name).reconfigure(encoding="utf-8",
                                           errors="replace",
                                           line_buffering=True)
        except Exception:
            pass


def _run_server_child() -> int:
    """--sokhi-server: শুধু sokhi.py runpy — tray/window/
    single-instance কিছুই নয়। Env SOKHI_SERVER_CHILD=1 বসানো হয়
    (spawn-এর সময়ও দেওয়া হয়) যাতে sokhi.py বুঝতে পারে সে UI-র
    child, নিজে browser/watchdog খুলবে না। তবু পুরনো sokhi.py
    শুরুতেই webbrowser.open() ডাকলে সেটা সার্ভার ওঠা পর্যন্ত চুপ
    রাখি; পরে chat-এর 'YouTube খোলো' জাতীয় কমান্ডে আসলটা ফেরত।"""
    os.environ["SOKHI_SERVER_CHILD"] = "1"
    # v2.12: পুরনো launcher/হাতে চালু হলেও flag/arg থেকে safe mode
    # ধরো; diagnostic পথটাও server-এর জানা থাকুক।
    if _SAFE_MODE:
        os.environ["SOKHI_SAFE_MODE"] = "1"
    os.environ.setdefault("SOKHI_LAUNCHER_VERSION", LAUNCHER_VERSION)
    os.environ.setdefault("SOKHI_LAUNCHER_DIAG", str(LAUNCHER_DIAG_FILE))
    os.environ.setdefault("SOKHI_EXE_PATH", str(sys.executable))
    _stdio_for_server_child()
    if _SAFE_MODE:
        print(f"Safe mode চালু ({_SAFE_MODE_SOURCE}) — "
              "SOKHI_SAFE_MODE=1", flush=True)
    try:
        faulthandler.enable(file=sys.stderr)
    except Exception:
        pass
    try:
        os.chdir(APP_DIR)
    except Exception:
        pass
    if not SOKHI_PY.exists():
        print(f"sokhi.py পাওয়া যাচ্ছে না: {SOKHI_PY}", file=sys.stderr,
              flush=True)
        return 2
    print(f"[{time.strftime('%Y-%m-%d %H:%M:%S')}] server child শুরু "
          f"(pid={os.getpid()}, sokhi.py={SOKHI_PY})", flush=True)
    sys.argv = [str(SOKHI_PY)]

    def _swallow(*a, **k):
        return True

    webbrowser.open = _swallow

    def _restore_browser_open() -> None:
        deadline = time.time() + 180
        while time.time() < deadline:
            if server_up(0.5):
                break
            time.sleep(0.5)
        webbrowser.open = _orig_browser_open

    threading.Thread(target=_restore_browser_open, daemon=True,
                     name="sokhi-server-browser-restore").start()
    try:
        runpy.run_path(str(SOKHI_PY), run_name="__main__")
    except SystemExit as e:
        code = e.code if isinstance(e.code, int) else 0
        print(f"server child exit: {code}", flush=True)
        return code
    except ModuleNotFoundError as e:
        print("সার্ভার চালু হয়নি বাবু — ভেতরের অংশ '%s' পাওয়া "
              "যায়নি। করণীয়: Sokhi-Update-One-Click.bat চালাও, "
              "build চাইলে Y দাও, তারপর Desktop আইকন থেকে চালাও।"
              % (getattr(e, "name", "") or e), file=sys.stderr,
              flush=True)
        traceback.print_exc()
        return 1
    except BaseException:
        traceback.print_exc()
        return 1
    return 0


# ----------------------------------------------------------------- window
def _splash_logo_html() -> str:
    """sokhi.png (APP_DIR বা frozen হলে sys._MEIPASS) পেলে base64 <img>,
    নইলে CSS orb। বড় ছবি (>300KB) হলে orb — splash হালকা থাকুক।"""
    try:
        candidates = [PNG_FILE]
        meipass = getattr(sys, "_MEIPASS", None)
        if meipass:
            candidates.insert(0, Path(meipass) / "sokhi.png")
        for cand in candidates:
            try:
                if cand.exists() and cand.stat().st_size <= 300 * 1024:
                    b64 = base64.b64encode(cand.read_bytes()).decode("ascii")
                    return (f'<img src="data:image/png;base64,{b64}" '
                            'alt="Sokhi" style="width:110px;height:110px;'
                            'object-fit:contain;animation:p 1.6s '
                            'ease-in-out infinite">')
            except Exception as e:
                _log(f"splash-এর জন্য sokhi.png পড়া গেল না: {e!r}")
    except Exception as e:
        _log(f"splash logo বানানো ব্যর্থ, CSS orb যাচ্ছে: {e!r}")
    return '<div class="orb"></div>'


def _build_splash_html() -> str:
    logo = '<div class="orb"></div>'  # v2.14: base64 ছবি নয়, হালকা splash
    # v2.12: জানালা খোলার আগের ধাপগুলোও checklist-এ দেখাও
    try:
        with _boot_steps_lock:
            steps_html = _splash_steps_html_locked()
            current = _boot_current_text[0]
    except Exception:
        steps_html, current = "", "Sokhi চালু হচ্ছে…"
    safe_display = "block" if _SAFE_MODE else "none"
    return f"""<!doctype html>
<html lang="bn"><head><meta charset="utf-8">
<title>Sokhi</title>
<style>
  body{{margin:0;height:100vh;display:flex;flex-direction:column;gap:14px;
       align-items:center;justify-content:center;background:#0d1330;
       color:#e8ecff;font-family:'Hind Siliguri','Nirmala UI',sans-serif}}
  .orb{{width:92px;height:92px;border-radius:50%;
       background:radial-gradient(circle at 35% 30%,#a5f3fc,#38bdf8 45%,#8b5cf6 100%);
       box-shadow:0 0 44px #38bdf888;animation:p 1.6s ease-in-out infinite}}
  @keyframes p{{0%,100%{{transform:scale(1)}}50%{{transform:scale(1.07)}}}}
  h1{{font-size:22px;margin:0;font-weight:600}}
  p{{margin:0;opacity:.75;font-size:15px;text-align:center;padding:0 24px}}
  p.small{{font-size:13px;opacity:.55}}
  p.safe{{display:{safe_display};background:#7c2d12;color:#fed7aa;
       padding:5px 16px;border-radius:999px;font-size:14px;opacity:1}}
  ul#steps{{margin:4px 0 0;padding:0;list-style:none;font-size:14px;
       line-height:1.9;text-align:left}}
</style></head>
<body>{logo}<h1>Sokhi</h1>
<p>তোমার নিজের AI সঙ্গী — সম্পূর্ণ ফ্রি, তোমার PC-তেই</p>
<p class="safe" id="safe-mode">Safe mode চালু আছে বাবু</p>
<p class="small" id="step">{current}</p>
<ul id="steps">{steps_html}</ul><button onclick="window.pywebview&&window.pywebview.api&&window.pywebview.api.open_browser()" style="margin-top:10px;padding:10px 22px;border:0;border-radius:999px;background:#38bdf8;color:#082f49;font:600 15px sans-serif;cursor:pointer">জানালা আটকালে browser-এ খোলো</button></body></html>"""


# v2.11: splash HTML import-এর সময় বানানো নয় (logo base64 পড়া
# ভারী কাজ) — জানালা খোলার সময় একবার বানিয়ে cache। Server
# child/mux/watchdog process-এ এই খরচ একদমই পড়ে না।
_splash_html_cache = [None]


def _get_splash_html() -> str:
    if _splash_html_cache[0] is None:
        try:
            _splash_html_cache[0] = _build_splash_html()
        except Exception:
            _splash_html_cache[0] = _SPLASH_FALLBACK_HTML
    return _splash_html_cache[0]


_SPLASH_FALLBACK_HTML = """<!doctype html>
<html lang="bn"><head><meta charset="utf-8">
<title>Sokhi</title>
<style>
  body{margin:0;height:100vh;display:flex;flex-direction:column;gap:14px;
       align-items:center;justify-content:center;background:#0d1330;
       color:#e8ecff;font-family:'Hind Siliguri','Nirmala UI',sans-serif}
  .orb{width:92px;height:92px;border-radius:50%;
       background:radial-gradient(circle at 35% 30%,#a5f3fc,#38bdf8 45%,#8b5cf6 100%);
       box-shadow:0 0 44px #38bdf888;animation:p 1.6s ease-in-out infinite}
  @keyframes p{0%,100%{transform:scale(1)}50%{transform:scale(1.07)}}
  h1{font-size:22px;margin:0;font-weight:600}
  p{margin:0;opacity:.75;font-size:15px}
  p.safe{display:none;background:#7c2d12;color:#fed7aa;
       padding:5px 16px;border-radius:999px;font-size:14px;opacity:1}
  ul#steps{margin:4px 0 0;padding:0;list-style:none;font-size:14px;
       line-height:1.9;text-align:left}
</style></head>
<body><div class="orb"></div><h1>Sokhi</h1>
<p>তোমার নিজের AI সঙ্গী — সম্পূর্ণ ফ্রি, তোমার PC-তেই</p>
<p class="safe" id="safe-mode">Safe mode চালু আছে বাবু</p>
<p id="step">Sokhi চালু হচ্ছে…</p>
<ul id="steps"></ul></body></html>"""


_splash_last = [""]


def _splash_step(window, text: str) -> None:
    if text == _splash_last[0]:
        return
    _splash_last[0] = text
    try:
        window.evaluate_js(
            "var e=document.getElementById('step');"
            "if(e)e.textContent=%r;" % text)
    except Exception:
        pass


def _load_when_ready(window) -> None:
    """সার্ভার সুস্থ হলেই splash থেকে আসল পেজে যাও। মাঝখানের
    অবস্থা (জাগছে/আটকে গেছে/restart) supervisor-এর status-ই
    splash step-এ দেখায়; সার্ভার সেরে উঠতে দেরি হলেও এখানে
    হাল ছাড়া হয় না — সুস্থ হলেই পেজ খুলবে। পেজ লোডের পর
    সার্ভার আটকালে banner supervisor-ই বসায়/সরায়।"""
    _t0 = time.time()
    _apply_server_banner_async()
    while not _quit_event.is_set():
        if _health_check(1.0)[0]:
            break
        _quit_event.wait(1.0)
    if _quit_event.is_set():
        return
    if not _health_ok_at[0]:
        _health_ok_at[0] = time.time()
    _boot_step("health", "সার্ভার সাড়া দিচ্ছে ✓", done=True)
    _boot_step("page", "Sokhi-র পেজ খুলছি…")
    _splash_step(window, "পেজ খুলছি…")
    try:
        _page_load_issued_at[0] = time.time()
        window.load_url(URL)
        _page_loaded.set()
        _boot_step("page", "পেজ খোলার নির্দেশ দেওয়া হয়েছে ✓",
                   done=True)
    except Exception as e:
        _log(f"উইন্ডোতে পেজ লোড ব্যর্থ: {e!r}")
        _boot_step("page",
                   "পেজ খুলতে সমস্যা হলো — browser-এ খুলে দিচ্ছি বাবু…")
        _open_browser_fallback("পেজ লোড ব্যর্থ")
    _log(f"জানালায় পেজ লোড: {time.time() - _t0:.1f}s")
    # Navigation শেষ হলে বর্তমান অবস্থা আবার বসাও (banner থাকলে
    # থাকুক, সুস্থ হলে ✓ দেখিয়ে সরে যাক)।
    for delay in (1.0, 3.0):
        if _quit_event.wait(delay):
            return
        _apply_server_banner_async()



# ------------------------------------------------- v2.5 mic permission
# কারণ (গবেষণা, 12 Dec 2026): pywebview-এর public API-তে mic
# permission option নেই; WebView2 default-এ prompt অনিশ্চিত, কখনো
# নীরবে deny করে, private_mode=True হলে grant persist হয় না।
# তাই: (১) CoreWebView2 PermissionRequested handler-এ শুধু নিজের
# origin (127.0.0.1/localhost:8765)-এর Microphone Allow,
# (২) private_mode=False + নির্দিষ্ট storage_path,
# (৩) autoplay unlock-এর জন্য browser argument (শুধু নিজের app)।
# সবই try/except — ব্যর্থ হলে app ভাঙবে না, log-এ নোট থাকবে।

def _webview2_storage() -> str:
    # v2.11: আগের চালুতে profile lock-এ জানালা আটকে থাকলে flag থাকে,
    # তখন বিকল্প profile — পুরোনো profile মোছা হয় না, শুধু পাশ কাটানো।
    alt = (DATA_DIR / "webview2-use-alt.flag").exists()
    # v2.14: safe/normal আলাদা profile — একই folder দুই process
    # ধরলে দ্বিতীয় জানালা সাদা হয়ে ঝুলে থাকে।
    base = "webview2-safe" if _SAFE_MODE else "webview2"
    path = DATA_DIR / (base + "-alt" if alt else base)
    try:
        path.mkdir(parents=True, exist_ok=True)
    except Exception:
        pass
    return str(path)


def _set_autoplay_arg() -> None:
    try:
        key = "WEBVIEW2_ADDITIONAL_BROWSER_ARGUMENTS"
        cur = os.environ.get(key, "")
        flag = ("--autoplay-policy=no-user-gesture-required "
                "--disable-gpu")  # v2.14: সাদা জানালা/GPU hang এড়াতে
        if flag not in cur:
            os.environ[key] = (cur + " " + flag).strip()
    except Exception as e:
        _log(f"autoplay argument বসানো গেল না: {e!r}")


def _core_webview2(window):
    """window.native থেকে CoreWebView2 বের করার সব পরিচিত পথ।"""
    native = getattr(window, "native", None)
    if native is None:
        return None
    candidates = []
    for attr in ("webview", "browser", "control", "_webview"):
        obj = getattr(native, attr, None)
        if obj is not None:
            candidates.append(obj)
    candidates.append(native)
    for obj in candidates:
        for attr in ("CoreWebView2", "core_webview2", "coreWebView2"):
            core = getattr(obj, attr, None)
            if core is not None:
                return core
    return None


def _attach_mic_permission(window) -> bool:
    core = _core_webview2(window)
    if core is None:
        return False

    def _on_permission(sender, args):
        try:
            uri = str(getattr(args, "Uri", "") or "")
            kind = str(getattr(args, "PermissionKind", "") or "")
            own = ("127.0.0.1" in uri or "localhost" in uri)
            if own and "Microphone" in kind:
                state = None
                try:
                    from Microsoft.Web.WebView2.Core import \
                        CoreWebView2PermissionState
                    state = CoreWebView2PermissionState.Allow
                except Exception:
                    try:
                        state = type(args.State).Allow
                    except Exception:
                        state = 1  # Allow enum-এর মান
                args.State = state
                _log("mic permission: নিজের origin-এ Allow দেওয়া হলো")
        except Exception as e:
            _log(f"mic permission handler-এ ভুল: {e!r}")

    try:
        core.PermissionRequested += _on_permission
    except Exception:
        try:
            core.add_PermissionRequested(_on_permission)
        except Exception as e:
            _log(f"PermissionRequested handler বাঁধা গেল না: {e!r}")
            return False
    _log("mic permission handler বসানো হয়েছে (শুধু নিজের origin)")
    return True


def _mic_permission_watcher(window) -> None:
    """CoreWebView2 তৈরি হতে দেরি হলে কিছুক্ষণ অপেক্ষা করে বাঁধে।"""
    for _ in range(120):  # সর্বোচ্চ ~30 সেকেন্ড
        try:
            if _attach_mic_permission(window):
                return
        except Exception:
            pass
        time.sleep(0.25)
    _log("mic permission handler বসানো গেল না — Windows Privacy "
         "settings ও Settings-এর মাইক টেস্ট দেখো")


def _open_browser_fallback(reason: str) -> bool:
    """v2.12 safe path: WebView2 আটকে গেলে/ব্যর্থ হলে default
    browser-এ Sokhi খোলো (একবারই)। জানালা জোর করে মারা হয় না —
    সেটা পরে সেরে উঠলে দুটোই চলবে, supervisor/tray আগের মতোই।
    সার্ভার তখনো না উঠলে সুস্থ হওয়া পর্যন্ত অল্প অপেক্ষা (সর্বোচ্চ
    ৩০ সেকেন্ড) করে খোলো, যাতে browser-এ error পেজ না আসে।"""
    if _browser_fallback_opened.is_set() or _quit_event.is_set():
        return False
    _browser_fallback_opened.set()
    _webview_failed[0] = True
    msg = (f"জানালা সাড়া দিচ্ছে না বাবু ({reason}) — ঝুলে না থেকে "
           f"default browser-এ Sokhi খুলে দিচ্ছি: {URL}")
    _log(msg)
    _boot_step("webview", msg)
    _write_launcher_diag({"webview_fallback": reason,
                          "webview_fallback_at":
                          time.strftime("%Y-%m-%d %H:%M:%S")})
    try:
        show_toast("Sokhi", msg)
    except Exception:
        pass
    try:
        deadline = time.time() + 30.0
        while (time.time() < deadline and not _quit_event.is_set()
               and not _health_check(1.0)[0]):
            _quit_event.wait(1.0)
        if _quit_event.is_set():
            return False
        ok = bool(_orig_browser_open(URL))
        _log("default browser-এ Sokhi খোলা হলো ✓" if ok else
             f"default browser খোলা গেল না — নিজে {URL} খোলো বাবু।")
        return ok
    except Exception as e:
        _log(f"default browser fallback ব্যর্থ: {e!r} — "
             f"নিজে {URL} খোলো বাবু।")
        return False


def _webview_watchdog() -> None:
    """WebView2 পাহারা (শুধু চালুর প্রথম ৫ মিনিট, আলাদা thread):
    GUI loop ২০ সেকেন্ডে না উঠলে, health-এর ২০ সেকেন্ড পরেও পেজ
    না খুললে, বা UI heartbeat ২০ সেকেন্ড আটকে থাকলে default
    browser fallback। pywebview start main thread-এই থাকে — এই
    thread শুধু পাশ থেকে browser খোলে, কিছু kill করে না।"""
    try:
        t0 = time.time()
        gui_deadline = t0 + _WEBVIEW_TIMEOUT_S
        while not _quit_event.is_set() \
                and not _webview_watchdog_cancel.is_set():
            now = time.time()
            if now - t0 > _WEBVIEW_WATCH_S:
                return
            if not _gui_loop_running.is_set():
                if now >= gui_deadline:
                    _open_browser_fallback(
                        f"WebView2 জানালা {_WEBVIEW_TIMEOUT_S:.0f} "
                        "সেকেন্ডে সাড়া দেয়নি")
                    return
            elif not _page_loaded.is_set():
                # সার্ভার সুস্থ অথচ পেজ খুলছে না = জানালার সমস্যা।
                # সার্ভারই না উঠলে browser-এও কিছু আসবে না —
                # তখন supervisor-এর banner/restart-ই পথ।
                if (_health_ok_at[0]
                        and now - _health_ok_at[0] > _WEBVIEW_TIMEOUT_S):
                    _open_browser_fallback(
                        "সার্ভার ঠিক আছে কিন্তু জানালায় পেজ খুলছে না")
                    return
            elif (_page_load_issued_at[0]
                    and not _page_loaded_real.is_set()
                    and now - _page_load_issued_at[0]
                    > _WEBVIEW_TIMEOUT_S):
                # v2.14: load_url ডাকা মানেই পেজ আসা নয় — navigation
                # শেষ না হলে browser fallback, সাদা জানালায় ঝোলা নয়।
                _open_browser_fallback(
                    "পেজ লোড শেষ হচ্ছে না, জানালা সাদা")
                return
            elif _heartbeat["armed"]:
                stall = now - _heartbeat["ts"]
                if stall > _WEBVIEW_TIMEOUT_S:
                    _open_browser_fallback(
                        f"জানালা {stall:.0f} সেকেন্ড আটকে আছে")
                    return
            _quit_event.wait(1.0)
    except Exception as e:
        try:
            _log(f"WebView2 watchdog-এ ভুল — app চলবে: {e!r}")
        except Exception:
            pass


def _open_pywebview() -> bool:
    global _main_window, _webview_mod
    _boot_step("webview", "WebView2 জানালা খুলছি…")
    # Watchdog import/create_window-এর আগেই — ওগুলো আটকালেও
    # ২০ সেকেন্ডে browser fallback আসবে, ঝুলে থাকা নয়।
    try:
        threading.Thread(target=_webview_watchdog,
                         name="sokhi-webview-watchdog",
                         daemon=True).start()
    except Exception as e:
        _log(f"WebView2 watchdog চালু করা গেল না: {e!r}")
    try:
        import webview
    except Exception:
        _webview_watchdog_cancel.set()
        return False
    _webview_mod = webview
    _set_autoplay_arg()  # v2.10: env BEFORE any window is created
    try:
        window = webview.create_window(
            APP_NAME, html=_get_splash_html(), js_api=_api, width=1280,
            height=860, min_size=(900, 600))
        _main_window = window
        # Close/Minimize = বন্ধ নয়, tray-তে hide (quit শুধু tray থেকে)
        try:
            window.events.closing += _on_main_closing
        except Exception as e:
            _log(f"closing event বাঁধা গেল না: {e!r}")
        try:
            window.events.minimized += _on_main_minimized
        except Exception as e:
            _log(f"minimized event বাঁধা গেল না: {e!r}")
        def _on_loaded(*a, **k):
            _page_loaded_real.set()
            _boot_step("page", "পেজ সত্যিই খুলেছে ✓", done=True)
            _log("পেজ navigation শেষ (loaded event) ✓")
        try:
            window.events.loaded += _on_loaded
        except Exception as e:
            _log(f"loaded event বাঁধা গেল না: {e!r}")
            _page_loaded_real.set()  # watchdog ভুল fallback না দিক
        threading.Thread(target=_load_when_ready, args=(window,),
                         daemon=True).start()
        threading.Thread(target=_mic_permission_watcher, args=(window,),
                         daemon=True).start()

        def _after_start():
            # mini window only after the GUI loop is running (creating
            # it before start() was a cross-thread UI call)
            _gui_loop_running.set()
            _boot_step("webview", "WebView2 জানালা খুলেছে ✓", done=True)
            _push_splash_steps_async()  # আগের ধাপগুলো replay
            _heartbeat_pump()
            threading.Thread(target=_ui_ping_loop, args=(window,),
                             name="sokhi-ui-ping", daemon=True).start()
            # v2.14: mini (দ্বিতীয় WebView2) পেজ লোডের ২০ সেকেন্ড
            # পরে, safe mode-এ একদম নয় — boot-এ UI চাপ নয়।
            def _mini_later():
                if _SAFE_MODE:
                    return
                for _ in range(60):
                    if _quit_event.is_set():
                        return
                    if _page_loaded_real.is_set():
                        break
                    _quit_event.wait(1.0)
                if _quit_event.wait(20):
                    return
                try:
                    if _setting("mini_on"):
                        _create_mini_window()
                except Exception as e:
                    _log(f"mini window বানানো গেল না — main চলবে: {e!r}")
            threading.Thread(target=_mini_later, name="sokhi-mini-later",
                             daemon=True).start()
            _boot_log("gui loop running, mini window ready")
        try:
            # v2.10: force EdgeChromium (no silent MSHTML fallback),
            # private_mode=False + storage: mic grant persists.
            webview.start(_after_start, gui="edgechromium",
                          private_mode=False,
                          storage_path=_webview2_storage())
            _log("renderer: edgechromium (WebView2)")
        except TypeError:
            try:
                webview.start(_after_start, private_mode=False,
                              storage_path=_webview2_storage())
                _log("renderer: pywebview default (edgechromium arg "
                     "সমর্থিত নয় এই সংস্করণে)")
            except TypeError:
                # _after_start ছাড়া start — GUI চলছে ধরে watchdog-কে
                # ভুল fallback থেকে আটকাও (heartbeat armed নয়)।
                _gui_loop_running.set()
                _boot_step("webview", "WebView2 জানালা খুলেছে ✓",
                           done=True)
                webview.start()
        except Exception as e:
            # WebView2 profile lock / Defender প্রথম scan জাতীয় বাধা:
            # পরের চালুতে বিকল্প profile, এবার default browser-এ
            # খুলুক — "not responding" হয়ে ঝুলে থাকা নয়।
            _webview_failed[0] = True
            _webview_watchdog_cancel.set()
            _log(f"WebView2 জানালা আটকে গেছে ({e!r}) — পরের চালুতে "
                 "বিকল্প profile ব্যবহার হবে, এবার default browser-এ "
                 "খুলছি বাবু।")
            _boot_step("webview",
                       "WebView2 জানালা খুলল না — default browser-এ "
                       "খুলছি বাবু…")
            _write_launcher_diag({"webview_fallback": f"start ব্যর্থ: {e!r}"})
            try:
                (DATA_DIR / "webview2-use-alt.flag").write_text(
                    time.strftime("%Y-%m-%d %H:%M:%S"), encoding="utf-8")
            except Exception:
                pass
            return False
        # উইন্ডো (লুকানো হলেও) চলা পর্যন্ত এখানেই থাকে
        _webview_watchdog_cancel.set()
        return True
    except Exception as e:
        _webview_failed[0] = True
        _webview_watchdog_cancel.set()
        _log(f"pywebview উইন্ডো ব্যর্থ, default browser fallback-এ "
             f"যাচ্ছি: {e!r}")
        _boot_step("webview",
                   "জানালা বানানো গেল না — default browser-এ খুলছি বাবু…")
        _write_launcher_diag({"webview_fallback": f"window ব্যর্থ: {e!r}"})
        return False


def _find_app_browser() -> str | None:
    """Edge/Chrome-এর exe খোঁজে (--app মোডের জন্য)।"""
    for name in ("msedge", "msedge.exe", "chrome", "chrome.exe",
                 "google-chrome", "chromium"):
        p = shutil.which(name)
        if p:
            return p
    pf = os.environ.get("ProgramFiles", r"C:\Program Files")
    pfx = os.environ.get("ProgramFiles(x86)", r"C:\Program Files (x86)")
    for base in (pfx, pf):
        for rel in (r"Microsoft\Edge\Application\msedge.exe",
                    r"Google\Chrome\Application\chrome.exe"):
            cand = Path(base) / rel
            if cand.exists():
                return str(cand)
    local = os.environ.get("LOCALAPPDATA", "")
    if local:
        cand = Path(local) / r"Google\Chrome\Application\chrome.exe"
        if cand.exists():
            return str(cand)
    return None


def _keep_alive(supervisor_thread: threading.Thread | None) -> None:
    """Browser-fallback মোডে launcher বেঁচে না থাকলে supervisor-ও
    নেই, server child অনাথ হয়ে যাবে। তাই keep-alive এখন
    supervisor/quit ভিত্তিক: quit (tray/quit flag/Ctrl+C) না এলে
    আর supervisor চললে অপেক্ষা — child সাময়িক মরে restart
    হলেও launcher থাকে। (pywebview মোডে এই পথ লাগে না।)"""
    try:
        while not _quit_event.is_set():
            if (supervisor_thread is not None
                    and not supervisor_thread.is_alive()):
                break
            _quit_event.wait(1.0)
    except KeyboardInterrupt:
        _quit_event.set()


def open_window(supervisor_thread: threading.Thread | None) -> bool:
    # ১) নিজের আসল উইন্ডো (pywebview)
    if _open_pywebview():
        return True
    # v2.12 safe path: WebView2 ব্যর্থ হলে সরাসরি default browser
    # (watchdog আগেই খুলে থাকলে once-guard দ্বিতীয়বার খুলবে না)।
    if _webview_failed[0]:
        _open_browser_fallback("WebView2 জানালা ব্যর্থ")
        _keep_alive(supervisor_thread)
        return True
    # Fallback মোডেও tray/supervisor চলতে থাকে — keep-alive
    # _quit_event দেখে, tray থেকে "সম্পূর্ণ বন্ধ করো" দিলেই থামে।
    # ২) Edge/Chrome --app মোড (ট্যাব/অ্যাড্রেস বার ছাড়া)
    exe = _find_app_browser()
    if exe:
        try:
            subprocess.Popen([exe, f"--app={URL}",
                              "--window-size=1280,860"])
            _log(f"browser --app মোডে খোলা হলো: {exe}")
            _keep_alive(supervisor_thread)
            return True
        except Exception as e:
            _log(f"--app মোড ব্যর্থ: {e!r}")
    # ৩) সাধারণ browser
    try:
        if _orig_browser_open(URL):
            _log("সাধারণ browser-এ খোলা হলো")
            _keep_alive(supervisor_thread)
            return True
    except Exception as e:
        _log(f"browser খোলা ব্যর্থ: {e!r}")
    return False


# ------------------------------------------------------------------- main
def main() -> int:
    _stdio_to_log()
    _boot_log(f"launcher start (v{LAUNCHER_VERSION})")
    if _SAFE_MODE:
        _log(f"Safe mode চালু আছে বাবু ({_SAFE_MODE_SOURCE}) — "
             "server child SOKHI_SAFE_MODE=1 পাবে।")
    _boot_step("mutex", "একটাই Sokhi চলছে কিনা যাচাই করছি (mutex)…")
    if not _acquire_single_instance():
        _log("Sokhi আগেই চলছে — দ্বিতীয় জানালা নয়, চলমানটাই সামনে "
             "আনছি।")
        _request_show_main()
        # পুরোনো instance আটকে থাকলে চুপচাপ exit নয় — স্পষ্ট বার্তা।
        time.sleep(3)
        if not _health_check(1.5)[0]:
            msg = ("আগের Sokhi আটকে আছে বাবু — tray আইকনে right-click "
                   "করে Quit করো, না হলে Task Manager থেকে Sokhi "
                   "End task করে আবার চালাও।")
            _log(msg)
            if _IS_WINDOWS:
                try:
                    ctypes.windll.user32.MessageBoxW(  # type: ignore
                        None, msg, "Sokhi", 0x40)
                except Exception:
                    pass
        return 0
    _boot_step("mutex", "যাচাই শেষ — এই Sokhi-টাই চলবে ✓", done=True)
    _boot_log("single-instance acquired")
    # v2.12: diagnostic ফাইল আগেই লিখে রাখো — server ওঠার আগেই
    # আটকালেও exe/_internal/version-এর তথ্য log-এর পাশে থাকবে।
    _write_launcher_diag()
    _log(f"launcher diagnostic: {LAUNCHER_DIAG_FILE} "
         f"(exe={sys.executable}, "
         f"_internal={'আছে' if (APP_DIR / '_internal').is_dir() else 'নেই'}, "
         f"version={LAUNCHER_VERSION}, "
         f"safe_mode={'হ্যাঁ' if _SAFE_MODE else 'না'})")
    # --explain <path>: mux-এর বাইরে, main-এর একদম শুরুতে ধরা হয়;
    # আসল কাজটা সার্ভার ওঠার পর (_do_explain)।
    explain_path = _parse_explain_arg()
    try:
        _load_settings()
    except Exception as e:
        _log(f"settings লোড ব্যর্থ — default দিয়ে চলছি: {e!r}")

    if not SOKHI_PY.exists():
        _log(f"sokhi.py পাওয়া যাচ্ছে না: {SOKHI_PY} — "
             "Sokhi.exe অবশ্যই sokhi.py-র পাশের ফোল্ডারেই থাকতে হবে।")
        return 2

    # v2.11 startup: supervisor আগে ছাড়ো (সে-ই দরকার হলে server
    # child spawn করে, external সার্ভার থাকলে শুধু নজর রাখে),
    # জানালা (splash) সঙ্গে সঙ্গে খোলো — সার্ভারের জন্য অপেক্ষা করে
    # বসে থাকা নয়, UI process-এ ভারী কাজও নয়। tray/hotkey/health
    # জাতীয় background সেবা আগের মতোই stagger-এ, boot আটকায় না।
    supervisor_thread = threading.Thread(
        target=_supervisor_loop, name="sokhi-supervisor", daemon=True)
    supervisor_thread.start()
    _boot_log("supervisor started")
    _boot_step("server", "সার্ভার চালু করছি (supervisor পাহারায়)…")

    def _bg_services():
        # v2.14: পেজ সত্যিই লোড হওয়ার পর background সেবা —
        # সর্বোচ্চ ২৫ সেকেন্ড অপেক্ষা, তারপর যাই হোক চালু।
        for _ in range(25):
            if _quit_event.is_set() or _page_loaded_real.is_set():
                break
            _quit_event.wait(1.0)
        _quit_event.wait(2)
        try:
            _start_background_services()
        except Exception as e:
            _log(f"background সেবা চালুতে ভুল — মূল app চলবে: {e!r}")

    threading.Thread(target=_bg_services, daemon=True,
                     name="sokhi-bg-services").start()

    if explain_path:
        def _explain_when_ready():
            try:
                if wait_for_server():
                    _do_explain(explain_path)
                else:
                    _log("--explain: সার্ভার সুস্থ হলো না, পাঠানো হলো না।")
            except Exception as e:
                _log(f"--explain সামলাতে ভুল: {e!r}")

        threading.Thread(target=_explain_when_ready, daemon=True,
                         name="sokhi-explain").start()

    _boot_log("opening window")
    _boot_step("webview", "জানালা খুলছি…")
    try:
        ok = open_window(supervisor_thread)
    except KeyboardInterrupt:
        ok = True
    if not ok:
        _log("কোনো উইন্ডোই খোলা গেল না — supervisor চালু রেখে "
             f"অপেক্ষা করছি; browser-এ {URL} খুললেই Sokhi পাবে। "
             "বন্ধ করতে tray মেনু থেকে 'সম্পূর্ণ বন্ধ করো'।")
        _keep_alive(supervisor_thread)
        _quit_event.set()
        _stop_server_child("উইন্ডো খোলা যায়নি, quit")
        return 4
    # জানালা শেষ / fallback keep-alive শেষ (quit) — child অনাথ
    # রেখে যাওয়া নয়; external সার্ভার হলে _stop কিছুই করে না।
    # Tray quit sequence চললে সে child থামানো পর্যন্ত অপেক্ষা করো,
    # নইলে main আগেই ফিরে os._exit করে orphan রেখে যেতে পারে।
    if _quit_started.is_set():
        _quit_child_stopped.wait(10)
    _quit_event.set()
    _stop_server_child("উইন্ডো বন্ধ")
    _log("উইন্ডো বন্ধ — Sokhi বন্ধ হচ্ছে।")
    return 0


if __name__ == "__main__":
    if len(sys.argv) >= 4 and sys.argv[1] == "--sokhi-watchdog":
        _stdio_to_log()
        sys.exit(_light_watchdog_main(int(sys.argv[2]),
                                      int(sys.argv[3])))
    # mux আগে: server child-এর ভেতর থেকে আসা "-m/-c" ডাকগুলো
    # env SOKHI_SERVER_CHILD উত্তরাধিকার পেলেও Python-এর মতোই চলবে।
    if _mux_if_needed():
        sys.exit(0)  # mux ভেতরেই exit করেছে; এখানে পৌঁছানোর কথা নয়
    if len(sys.argv) >= 2 and sys.argv[1] == "--sokhi-server":
        # Server child: tray/window/single-instance কিছুই নয়।
        sys.exit(_run_server_child())
    code = 0
    try:
        code = main()
    except KeyboardInterrupt:
        code = 130
    except Exception as e:
        _log(f"অপ্রত্যাশিত ভুল: {e!r}")
        code = 1
    # Server child অনাথ রেখে process শেষ নয় (external হলে no-op)।
    if _quit_started.is_set():
        _quit_child_stopped.wait(10)
    _quit_event.set()
    _stop_server_child("launcher শেষ")
    os._exit(code)
