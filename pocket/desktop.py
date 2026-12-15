"""Small, keyboard-first Wayland desktop for the Cardputer Zero LCD."""
import math
import os
import random
import re
import time
from pathlib import Path

import cairo
import gi

gi.require_version("Gtk", "3.0")
gi.require_version("Gdk", "3.0")
gi.require_version("GtkLayerShell", "0.1")
from gi.repository import Gdk, Gio, GLib, Gtk, GtkLayerShell as Layer


def color(cr, hex_rgb):
    cr.set_source_rgb(*(int(hex_rgb[i:i+2], 16) / 255 for i in (0, 2, 4)))


def box(cr, x, y, width, height, fill):
    color(cr, fill)
    cr.rectangle(x, y, width, height)
    cr.fill()


def label(cr, text, x, y, size, fill, bold=False):
    cr.select_font_face("DejaVu Sans Mono", cairo.FONT_SLANT_NORMAL,
                        cairo.FONT_WEIGHT_BOLD if bold else cairo.FONT_WEIGHT_NORMAL)
    cr.set_font_size(size)
    color(cr, fill)
    cr.move_to(x, y)
    cr.show_text(text)


def scenery(_, cr):
    rng = random.Random(7)
    sky = cairo.LinearGradient(0, 18, 0, 117)
    sky.add_color_stop_rgb(0, .09, .10, .22)
    sky.add_color_stop_rgb(.58, .35, .28, .52)
    sky.add_color_stop_rgb(1, .99, .51, .52)
    cr.set_source(sky)
    cr.paint()
    for _ in range(70):
        box(cr, rng.randrange(320), rng.randrange(18, 80), 1, 1, rng.choice(["b4bee6", "777aa6"]))
    color(cr, "ffbc87")
    cr.arc(226, 72, 26, 0, math.tau)
    cr.fill()
    for x, y, width in [(196, 84, 70), (177, 77, 45), (222, 67, 60), (249, 70, 16)]:
        box(cr, x, y, width, 1, "bb738e")
    for fill, ridge in [
        ("5b4e86", [96, 89, 80, 94, 82, 70, 80, 91, 98, 87, 96, 89, 70, 83]),
        ("363665", [87, 72, 86, 99, 93, 86, 97, 101, 105, 97, 88, 94, 85, 74]),
        ("22264b", [80, 87, 96, 101, 107, 104, 109, 111, 115, 110, 107, 101, 98, 91]),
    ]:
        for x in range(320):
            idx, frac = divmod(x, 25)
            y = round(ridge[idx] + frac / 25 * (ridge[idx+1] - ridge[idx]) + rng.uniform(-1, 1))
            box(cr, x, y, 1, 116 - y, fill)
    box(cr, 0, 116, 320, 54, "2a3059")
    for y in range(116, 150):
        for _ in range(6):
            box(cr, rng.randrange(320), y, rng.randrange(3, 27), 1, "414678")
        box(cr, 209 + rng.randrange(-14, 14), y, rng.randrange(3, 36), 1,
            rng.choice(["e49491", "a76e92", "765888"]))
    for side, count in [(0, 42), (319, 24)]:
        for i in range(count):
            x = side + (1 if side == 0 else -1) * i * 3
            height = int((1 - i/count) * rng.randrange(30, 80)) + 14
            for step in range(height):
                radius = int(step * .13 * (1 - (step % 8) * .04))
                box(cr, x-radius, 150-height+step, radius*2+1, 1, "101321")
    label(cr, "OMARCHY", 13, 53, 20, "f0efff", True)
    label(cr, "CARDPUTER ZERO", 15, 68, 10, "d4cefc")
    box(cr, 0, 149, 320, 21, "13141c")
    label(cr, "Alt Space", 9, 163, 11, "7aa2f7", True)
    label(cr, "Apps", 80, 163, 11, "c0caf5")
    label(cr, "Alt Enter", 156, 163, 11, "7aa2f7", True)
    label(cr, "Terminal", 227, 163, 11, "c0caf5")


def read(path, default):
    try:
        return path.read_text().strip() or default
    except OSError:
        return default


runtime = Path(os.environ["XDG_RUNTIME_DIR"])
battery = Path("/sys/class/power_supply/bq27220-0")
workspace = runtime / "cz-workspace"
vpn_notice = runtime / "cz-vpn"
vpn_interface = Path("/sys/class/net/wg0")
cellular_unknown = ("4G ?", "a9b1d6")
cellular = cellular_unknown
cellular_query = None


def cellular_label(output):
    """Distinguish an established backup link from the selected IPv4 route."""
    lines = output.splitlines()
    if not lines:
        return cellular_unknown
    if lines[0] == "4G off":
        return "4G OFF", "a9b1d6"
    if lines[0] == "4G failed":
        return "4G ERR", "f7768e"
    if lines[0].startswith("4G waiting"):
        return "4G ...", "e0af68"
    link = re.fullmatch(r"4G online \((ppp\d+)\)", lines[0])
    if link and len(lines) > 1 and lines[1].startswith("Internet via "):
        if lines[1] == "Internet via " + link[1]:
            return "4G LIVE", "9ece6a"
        return "4G RDY", "7aa2f7"
    return cellular_unknown


def cellular_done(proc, result, *_):
    global cellular, cellular_query
    if proc != cellular_query:
        return
    cellular_query = None
    try:
        _, output, _ = proc.communicate_utf8_finish(result)
        cellular = cellular_label(output) if proc.get_successful() else cellular_unknown
    except GLib.Error:
        cellular = cellular_unknown
    bar.queue_draw()


def refresh_cellular(*_):
    global cellular, cellular_query
    if cellular_query is not None:
        return True
    flags = Gio.SubprocessFlags.STDOUT_PIPE | Gio.SubprocessFlags.STDERR_SILENCE
    try:
        cellular_query = Gio.Subprocess.new(
            ["/usr/bin/timeout", "3", "/usr/local/bin/4g", "status"], flags)
        cellular_query.communicate_utf8_async(None, None, cellular_done)
    except GLib.Error:
        cellular_query = None
        cellular = cellular_unknown
        bar.queue_draw()
    return True


def status(_, cr):
    box(cr, 0, 0, 320, 18, "13141c")
    current = read(workspace, "1")
    for n in range(1, 4):
        active = str(n) == current
        x = 4 + (n-1)*21
        if active:
            box(cr, x, 2, 18, 14, "7aa2f7")
        label(cr, str(n), x+5, 13, 11, "13141c" if active else "a9b1d6", True)
    # This is the local switch, not a claim that a remote peer has replied.
    active = vpn_interface.is_dir()
    label(cr, "VPN ON" if active else "VPN OFF", 73, 13, 10,
          "73daca" if active else "a9b1d6", True)
    label(cr, time.strftime("%H:%M"), 133, 13, 11, "c0caf5", True)
    if read(Path("/sys/class/net/wlan0/operstate"), "") == "up":
        label(cr, "WiFi", 184, 13, 10, "9ece6a")
    label(cr, cellular[0], 221, 13, 10, cellular[1], True)
    charging = read(battery / "status", "") == "Charging"
    level = read(battery / "capacity", "--")
    label(cr, ("+" if charging else "") + level + "%", 275, 13, 11, "e0af68" if charging else "c0caf5")


def surface(layer, draw):
    win = Gtk.Window()
    Layer.init_for_window(win)
    Layer.set_layer(win, layer)
    Layer.set_keyboard_mode(win, Layer.KeyboardMode.NONE)
    for edge in (Layer.Edge.TOP, Layer.Edge.LEFT, Layer.Edge.RIGHT):
        Layer.set_anchor(win, edge, True)
    if layer == Layer.Layer.BACKGROUND:
        Layer.set_anchor(win, Layer.Edge.BOTTOM, True)
        Layer.set_exclusive_zone(win, -1)
    else:
        win.set_size_request(-1, 18)
        Layer.set_exclusive_zone(win, 18)
    win.connect_after("draw", draw)
    win.show_all()
    cursor = Gdk.Cursor.new_for_display(win.get_display(), Gdk.CursorType.BLANK_CURSOR)
    win.get_window().set_cursor(cursor)
    return win


background = surface(Layer.Layer.BACKGROUND, scenery)
bar = surface(Layer.Layer.TOP, status)

messages = {
    "starting": ("VPN   Starting...", "7aa2f7"),
    "stopping": ("VPN   Stopping...", "7aa2f7"),
    "on": ("VPN   ON", "73daca"),
    "off": ("VPN   OFF", "e0af68"),
    "pending": ("VPN   Waiting for network", "e0af68"),
    "error": ("VPN   Switch failed", "f7768e"),
}
toast = Gtk.Window()
Layer.init_for_window(toast)
Layer.set_layer(toast, Layer.Layer.OVERLAY)
Layer.set_keyboard_mode(toast, Layer.KeyboardMode.NONE)
Layer.set_anchor(toast, Layer.Edge.TOP, True)
Layer.set_exclusive_zone(toast, -1)
Layer.set_margin(toast, Layer.Edge.TOP, 23)
toast.set_size_request(196, 26)
toast_timer = None
toast_state = ""


def draw_notice(_, cr):
    text, accent = messages[toast_state]
    box(cr, 0, 0, 196, 26, accent)
    box(cr, 1, 1, 194, 24, "13141c")
    label(cr, text, round(98 - len(text)*3.3), 17, 11, accent, True)


def hide_notice():
    global toast_timer
    toast_timer = None
    toast.hide()
    bar.queue_draw()
    return False


def show_notice(*_):
    global toast_timer, toast_state
    state = read(vpn_notice, "")
    if state not in messages:
        return
    if toast_timer:
        GLib.source_remove(toast_timer)
    toast_state = state
    toast.show_all()
    toast.queue_draw()
    bar.queue_draw()
    toast_timer = GLib.timeout_add(1800, hide_notice)


toast.connect_after("draw", draw_notice)
vpn_watch = Gio.File.new_for_path(str(vpn_notice)).monitor_file(Gio.FileMonitorFlags.NONE, None)
vpn_watch.connect("changed", show_notice)


def update():
    bar.queue_draw()
    return True


GLib.timeout_add_seconds(10, update)
network = Gio.NetworkMonitor.get_default()
network.connect("network-changed", refresh_cellular)
GLib.timeout_add_seconds(5, refresh_cellular)
refresh_cellular()

watch = Gio.File.new_for_path(str(workspace)).monitor_file(Gio.FileMonitorFlags.NONE, None)
watch.connect("changed", lambda *_: bar.queue_draw())
Gtk.main()
