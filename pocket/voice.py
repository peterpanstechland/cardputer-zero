"""Cardputer Zero push-to-talk. Only an explicit keypress starts capture."""
import array
import fcntl
import json
import math
import os
from pathlib import Path
import resource
import socket
import subprocess as sp
import sys
import threading
import time

RATE, LIMIT = 16000, 25
SOURCE = "alsa_input.platform-sound.stereo-fallback"
HOST = "home-ubuntu"
SSH = ["ssh", "-T", "-a", "-x", "-C", "-o", "BatchMode=yes", "-o",
       "StrictHostKeyChecking=yes", "-o", "ConnectTimeout=9", HOST]
ROOT = 'cd "$HOME/.local/share/cz-voice" && ulimit -c 0 && exec env/bin/python -B server.py '
TEST = "--test" in sys.argv
os.umask(0o077)
resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
runtime = Path(os.environ["XDG_RUNTIME_DIR"])
sockname = str(runtime / "cz-voice.sock")
lock = (runtime / "cz-voice.lock").open("a")
sock = socket.socket(socket.AF_UNIX, socket.SOCK_DGRAM)
try:
    fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
except BlockingIOError:
    try:
        sock.sendto(b"stop", sockname)
    except OSError:
        pass
    raise SystemExit(0)
Path(sockname).unlink(missing_ok=True)
sock.bind(sockname)

import cairo
import gi

gi.require_version("Gtk", "3.0")
gi.require_version("GtkLayerShell", "0.1")
gi.require_version("Pango", "1.0")
gi.require_version("PangoCairo", "1.0")
from gi.repository import Gtk, GLib, Gdk, GtkLayerShell as Layer, Pango, PangoCairo

state = "init"
pcm = bytearray()
bars = [0.] * 48
elapsed = 0.
mic = remote = None
watch = None
tail = b""
message = ""
started = time.monotonic()
BLUE, GREEN, PINK, MUTED, FG = "82aaff", "79e6ba", "ff7896", "96a7ca", "e2eaff"


def draw(win, cr):
    def color(s):
        cr.set_source_rgb(*(v / 255 for v in bytes.fromhex(s)))

    def rect(x, y, w, h, fill):
        color(fill)
        cr.rectangle(x, y, w, h)
        cr.fill()

    def label(x, y, s, size, fill=FG, width=294, lines=1, bold=False):
        layout = PangoCairo.create_layout(cr)
        font = Pango.FontDescription("Noto Sans CJK SC")
        font.set_absolute_size(size * Pango.SCALE)
        if bold:
            font.set_weight(Pango.Weight.BOLD)
        layout.set_font_description(font)
        layout.set_width(width * Pango.SCALE)
        layout.set_height(-lines)
        layout.set_wrap(Pango.WrapMode.WORD_CHAR)
        layout.set_ellipsize(Pango.EllipsizeMode.END)
        layout.set_text(s, -1)
        color(fill)
        cr.move_to(x, y)
        PangoCairo.show_layout(cr, layout)

    rect(0, 0, 320, 170, "111726")
    label(13, 6, "麦克风测试" if TEST else "Grok 语音输入", 15, BLUE, 184, bold=True)
    rec = state == "record"
    if rec:
        color(PINK)
        cr.arc(207, 18, 4, 0, math.tau)
        cr.fill()
        label(220, 7, f"{elapsed:04.1f} / {LIMIT} 秒", 13, PINK, 96)
    else:
        label(229, 7, "家中 Ubuntu", 12, MUTED, 90)
    rect(13, 35, 294, 1, "2c3751")
    if rec or state == "init":
        for i, amp in enumerate(bars):
            h = max(1, int(amp * 29))
            rect(16+i*6, 77-h, 4, 2*h, PINK if amp > .93 else GREEN if h > 3 else "394768")
        label(13, 109, "正在连接麦克风…" if not elapsed else "正在收音，停止后识别中文", 13, MUTED)
        rect(0, 137, int(320 * elapsed / LIMIT), 2, BLUE)
        hint = "Alt + V 或空格  停止          Esc  取消"
    else:
        busy = state in ("listen", "draft")
        label(13, 45, message, 15, FG if state != "error" else PINK, lines=3)
        if busy:
            rect(13, 125, 294, 2, "334363")
            rect(13+int(223*(.5+.5*math.sin(time.monotonic()*3))), 125, 71, 2, BLUE)
        hint = {"listen":"Esc  取消识别", "draft":"正在填入草稿…",
                "preview":"仅预览，未填入 Grok      Esc  关闭",
                "sent":"草稿已填入，回到 Grok 按回车发送",
                "pending":"R  打开 Grok    Tab  填入    Esc  丢弃",
                "error":"Esc  关闭"}[state]
    rect(0, 139, 320, 31, "1c273f")
    label(13, 143, hint, 13, GREEN if state == "sent" else BLUE)
    return False


def change(new, text=""):
    global state, message
    state, message = new, text
    window.queue_draw()


def fail(text):
    change("error", text)
    GLib.timeout_add_seconds(7, Gtk.main_quit)


def stop_mic():
    global mic, watch
    if watch is not None:
        GLib.source_remove(watch)
        watch = None
    if mic:
        if mic.poll() is None:
            mic.terminate()
            try:
                mic.wait(timeout=.5)
            except sp.TimeoutExpired:
                mic.kill()
                mic.wait()
        mic.stdout.close()
        mic = None


def read_mic(fd, flags):
    global elapsed, tail, watch
    raw = os.read(fd, 8192)
    if not raw:
        watch = None
        stop_mic()
        fail("麦克风不可用，请检查音频输入。")
        return False
    data = tail + raw
    n = len(data) // 4 * 4
    tail = data[n:]
    if not n:
        return True
    # ES8389 built-in microphone is wired to the left ADC.
    samples = array.array("h", data[:n])[::2]
    pcm.extend(samples.tobytes()[:2*RATE*LIMIT-len(pcm)])
    elapsed = len(pcm) / (2*RATE)
    rms = math.sqrt(sum(x*x for x in samples) / len(samples))
    bars.append(min(1., max(0., (20*math.log10(max(1.,rms)/32768)+64)/55)))
    del bars[:-48]
    if elapsed >= LIMIT:
        watch = None
        finish()
        return False
    return True


def start():
    global mic, watch, started
    try:
        mic = sp.Popen(["parec", "--raw", "-d", SOURCE, "--format=s16le",
                        "--rate=16000", "--channels=2", "--latency-msec=50"],
                       stdin=sp.DEVNULL, stdout=sp.PIPE, stderr=sp.DEVNULL)
        watch = GLib.io_add_watch(mic.stdout.fileno(), GLib.IO_IN | GLib.IO_HUP | GLib.IO_ERR, read_mic)
        started = time.monotonic()
        change("record")
    except OSError:
        fail("无法打开麦克风。")


def tick():
    if state == "record" and time.monotonic()-started > LIMIT+2:
        stop_mic()
        fail("收音超时，请重试。")
    if state in ("listen", "draft", "record"):
        window.queue_draw()
    return True


def send(op, payload):
    global remote
    change(op, "正在家中识别语音…" if op == "listen" else message)
    try:
        remote = sp.Popen(SSH+[ROOT+op], stdin=sp.PIPE, stdout=sp.PIPE, stderr=sp.DEVNULL)
    except OSError:
        fail("无法连接 Ubuntu，请检查网络。")
        return
    threading.Thread(target=worker, args=(op, payload, remote), daemon=True).start()


def worker(op, payload, child):
    try:
        data = child.communicate(input=payload, timeout=38)[0]
        result = json.loads(data) if not child.returncode else {"state":"offline"}
    except (ValueError, OSError, sp.TimeoutExpired):
        if child.poll() is None:
            child.kill()
            child.wait()
        result = {"state":"offline"}
    GLib.idle_add(receive, op, result)


def receive(op, result):
    if state != op:
        return
    status = result.get("state") if isinstance(result, dict) else None
    if op == "listen" and status == "ok" and isinstance(result.get("text"), str):
        text = result["text"]
        if TEST:
            change("preview", text)
            GLib.timeout_add_seconds(30, Gtk.main_quit)
        else:
            change("pending", text)
            send("draft", text.encode())
    elif op == "draft" and status == "pasted":
        change("sent", message)
        GLib.timeout_add(1350, Gtk.main_quit)
    elif op == "draft" and status == "no-grok":
        change("pending", message)
    else:
        fail({"quiet":"声音太小，请靠近麦克风说话。",
              "short":"这段语音太短，请重新录制。",
              "long":"内容过长，请分成两句。",
              "unsafe":"识别结果包含命令字符，未填入。",
              "offline":"连接失败，请检查网络和 WireGuard。",
              }.get(status, "识别服务不可用，请重试。"))


def finish():
    if state != "record":
        return
    stop_mic()
    if elapsed < .3:
        fail("这段语音太短，请重新录制。")
    else:
        send("listen", bytes(pcm))
    pcm.clear()


def toggle(fd, flags):
    if sock.recv(32) == b"stop":
        finish()
    return True


def key(win, event):
    k = event.keyval
    if k == Gdk.KEY_Escape or (k == Gdk.KEY_c and event.state & Gdk.ModifierType.CONTROL_MASK):
        Gtk.main_quit()
    elif state == "record":
        if k == Gdk.KEY_space or (k in (Gdk.KEY_v,Gdk.KEY_V) and event.state & Gdk.ModifierType.MOD1_MASK):
            finish()
    elif state == "pending":
        if k == Gdk.KEY_r:
            sp.Popen(["/opt/cz-pocket/pocket","remote"], start_new_session=True)
        elif k == Gdk.KEY_Tab:
            send("draft", message.encode())
    elif state in ("preview", "error") and k == Gdk.KEY_Return:
        Gtk.main_quit()
    return True


window = Gtk.Window()
Layer.init_for_window(window)
Layer.set_layer(window, Layer.Layer.OVERLAY)
Layer.set_exclusive_zone(window, -1)
Layer.set_keyboard_mode(window, Layer.KeyboardMode.EXCLUSIVE)
for edge in (Layer.Edge.TOP, Layer.Edge.BOTTOM, Layer.Edge.LEFT, Layer.Edge.RIGHT):
    Layer.set_anchor(window, edge, True)
window.connect_after("draw", draw)
window.connect("key-press-event", key)
window.connect("destroy", Gtk.main_quit)
GLib.io_add_watch(sock.fileno(), GLib.IO_IN, toggle)
GLib.timeout_add(85, tick)
window.show_all()
GLib.idle_add(start)
try:
    Gtk.main()
finally:
    stop_mic()
    if remote and remote.poll() is None:
        remote.terminate()
    pcm.clear()
    sock.close()
    Path(sockname).unlink(missing_ok=True)
