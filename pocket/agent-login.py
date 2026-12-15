"""Display a remote Grok device prompt. No browser, logs or auth files on the card."""
import ctypes as c
import fcntl
import os
import re
import subprocess
import threading
from urllib.parse import urlsplit, parse_qs

import cairo
import gi

gi.require_version("Gtk", "3.0")
gi.require_version("GtkLayerShell", "0.1")
from gi.repository import Gtk, GtkLayerShell as Layer, GLib, Gdk

class QR(c.Structure):
    _fields_ = [("version", c.c_int), ("width", c.c_int), ("data", c.POINTER(c.c_ubyte))]


def encode(url):
    lib = c.CDLL("libqrencode.so.4")
    lib.QRcode_encodeString8bit.argtypes = [c.c_char_p, c.c_int, c.c_int]
    lib.QRcode_encodeString8bit.restype = c.POINTER(QR)
    lib.QRcode_free.argtypes = [c.POINTER(QR)]
    lib.QRcode_free.restype = None
    ptr = lib.QRcode_encodeString8bit(url.encode(), 0, 0)
    if not ptr:
        raise ValueError("QR")
    try:
        n = ptr.contents.width
        return n, [bit & 1 for bit in ptr.contents.data[:n*n]]
    finally:
        lib.QRcode_free(ptr)


def link(line):
    match = re.search(r'https://[^\s<>"\x1b]+', line)
    if match:
        url = match[0]
        p = urlsplit(url)
        if p.hostname and re.fullmatch(r"([a-z0-9-]+\.)*(x\.ai|grok\.com)", p.netloc):
            return url
    return None


def update(status, qr=None, domain="", code=""):
    global state
    state = status, qr, domain, code
    print("CZ_AUTH_" + status, flush=True)
    window.queue_draw()
    if status in ("SUCCESS", "ALREADY"):
        GLib.timeout_add_seconds(3, Gtk.main_quit)
    elif status in ("ERROR", "UNSUPPORTED"):
        GLib.timeout_add_seconds(30, Gtk.main_quit)


def read_prompt():
    code = url = ""
    qr = None
    pending = False
    shown = False
    try:
        for raw in proc.stdout:
            line = re.sub(r"\x1b\[[0-?]*[ -/]*[@-~]", "", raw).strip()
            if not line:
                continue
            if line == "CZ_ALREADY":
                GLib.idle_add(update, "ALREADY")
                return
            if not url and "https://" in line:
                url = link(line) or ""
                if url:
                    qr = encode(url)
                    params = parse_qs(urlsplit(url).query)
                    code = (params.get("user_code") or params.get("code") or [""])[0]
                else:
                    print("CZ_AUTH_UNRECOGNIZED_LINK", flush=True)
            elif pending and re.fullmatch(r"[A-Za-z0-9-]{4,24}", line):
                code = line
                pending = False
            elif "code" in line.lower() and ":" in line:
                pending = True
            if qr and re.fullmatch(r"[A-Za-z0-9-]{4,24}", code) and not shown:
                shown = True
                GLib.idle_add(update, "READY", qr, urlsplit(url).hostname, code)
            if "waiting for authorization" in line.lower() and not shown:
                raise ValueError("prompt")
        GLib.idle_add(update, "SUCCESS" if proc.wait() == 0 else "ERROR")
    except Exception:
        GLib.idle_add(update, "UNSUPPORTED")
        proc.terminate()


def draw(win, cr):
    status, qr, domain, code = state
    cr.set_source_rgb(.07, .09, .16)
    cr.paint()
    def label(x, y, text, size, color=(.85,.89,.99), width=144):
        cr.set_source_rgb(*color)
        cr.select_font_face("DejaVu Sans", 0, 1)
        cr.set_font_size(size)
        cr.set_font_size(min(size, size * width / max(1, cr.text_extents(text)[2])))
        cr.move_to(x, y)
        cr.show_text(text)
    blue, green = (.48,.68,1), (.55,.92,.72)
    if qr:
        n, pixels = qr
        scale = 166 // (n + 8)
        start = (170 - n * scale) // 2
        cr.save()
        cr.set_antialias(cairo.ANTIALIAS_NONE)
        cr.set_source_rgb(1,1,1)
        cr.rectangle(2,2,166,166)
        cr.fill()
        cr.set_source_rgb(0,0,0)
        for i, black in enumerate(pixels):
            if black:
                cr.rectangle(start+i%n*scale, start+i//n*scale, scale, scale)
        cr.fill()
        cr.restore()
        label(174, 23, "GROK   /   UBUNTU", 13, blue)
        label(174, 51, "Scan with phone", 14)
        label(174, 69, domain, 12, green)
        label(174, 98, "Check this code", 12)
        label(174, 121, code, 20, green)
        label(174, 154, "Esc   Cancel", 12, blue)
    else:
        title = {"CONNECT": "Connecting...", "ALREADY": "Already signed in",
                 "SUCCESS": "Signed in", "ERROR": "Sign-in failed or expired",
                 "UNSUPPORTED": "Check terminal login"}[status]
        label(18, 40, "GROK   /   UBUNTU", 15, blue, 287)
        label(18, 85, title, 21, green, 287)
        label(18, 140, "Esc   Close", 12)


def key(win, event):
    if event.keyval == Gdk.KEY_Escape or (event.keyval == Gdk.KEY_c and event.state & Gdk.ModifierType.CONTROL_MASK):
        Gtk.main_quit()
    return True


if __name__ == "__main__":
    os.umask(0o077)
    lock = open(os.path.join(os.environ["XDG_RUNTIME_DIR"], "cz-agent-login.lock"), "a")
    try:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        raise SystemExit(2)
    window = Gtk.Window()
    Layer.init_for_window(window)
    Layer.set_layer(window, Layer.Layer.OVERLAY)
    Layer.set_exclusive_zone(window, -1)
    Layer.set_keyboard_mode(window, Layer.KeyboardMode.EXCLUSIVE)
    for edge in (Layer.Edge.TOP, Layer.Edge.BOTTOM, Layer.Edge.LEFT, Layer.Edge.RIGHT):
        Layer.set_anchor(window, edge, True)
    window.connect_after("draw", draw)
    window.connect("key-press-event", key)
    update("CONNECT")
    window.show_all()
    command = """
set -eu
umask 077
if test -s "$HOME/.grok/auth.json"; then echo CZ_ALREADY; exit 0; fi
cd "$HOME"
export BROWSER=/usr/bin/true
unset DISPLAY WAYLAND_DISPLAY
exec "$HOME/.grok/bin/grok" login --device-auth
"""
    proc = subprocess.Popen(["ssh", "-a", "-x", "-n", "-T", "-o", "BatchMode=yes",
                             "-o", "StrictHostKeyChecking=yes", "-o", "ConnectTimeout=12",
                             "home-ubuntu", command], stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                            stderr=subprocess.STDOUT, text=True, errors="replace")
    threading.Thread(target=read_prompt, daemon=True).start()
    try:
        Gtk.main()
    finally:
        if proc.poll() is None:
            proc.terminate()
    raise SystemExit(0 if state[0] in ("SUCCESS", "ALREADY") else 1)
