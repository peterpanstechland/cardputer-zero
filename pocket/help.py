"""Keyboard-only help overlay for the 320 x 170 Cardputer Zero display."""
import math
import os
from pathlib import Path
import tempfile

# Each topic fits on one screen. The last digit key is 0.
TOPICS = (
    ("Grok 翻页", (
        ("Fn + L", "上翻一页"),
        ("Fn + M", "下翻一页，长按看最新"),
        ("Tab", "切换对话区和输入框"),
        ("Ctrl + K", "在对话区上滚一行"),
        ("Ctrl + J", "在对话区下滚一行"),
    )),
    ("Grok 会话", (
        ("Alt + R", "连接或恢复远端 Grok"),
        ("Ctrl+B 再按 D", "离开，保留远端任务"),
        ("Alt + A", "本机 Grok，单独登录"),
        ("Alt + 空格", "打开菜单，搜索下列项"),
        ("Ubuntu sign-in QR", "手机扫码登录远端"),
    )),
    ("语音输入", (
        ("Alt + V", "开始录音，最长 25 秒"),
        ("空格 / Alt + V", "停止录音，生成草稿"),
        ("Esc", "录音中取消并丢弃"),
        ("Enter", "在 Grok 核对后发送"),
        ("Voice test", "菜单中试音，只看文字"),
    )),
    ("终端阅读", (
        ("Alt + Enter", "打开本机终端"),
        ("Shift+Fn+L / M", "上翻一页 / 下翻一页"),
        ("Shift+Fn+K / N", "跳到最早 / 最新输出"),
        ("b / 空格", "在 less 中上翻 / 下翻"),
        ("Q", "退出 less 阅读器"),
    )),
    ("网络连接", (
        ("Alt + N", "选择或开关 Wi-Fi"),
        ("Alt+Shift+G", "开关 4G 蜂窝网络"),
        ("Alt + G", "开关 WireGuard 隧道"),
        ("4G LIVE", "当前正在使用 4G"),
        ("Agent Check", "菜单中检查远端连接"),
    )),
    ("安装工具", (
        ("Alt + R", "让 Grok 开发并打包"),
        ("Alt + I", "从 Ubuntu 获取列表"),
        ("编号 + Enter", "选择要安装的项目"),
        ("Y + Enter", "核对后确认，输入密码"),
        ("Alt + 空格", "搜索工具名并启动"),
    )),
    ("桌面切换", (
        ("Alt + 空格", "打开应用菜单"),
        ("Alt + 1 / 2 / 3", "切换工作区"),
        ("Alt+Shift+数字", "将窗口移到工作区"),
        ("Alt + Esc", "切换 M5 和适配桌面"),
        ("切换前", "请先保存当前工作"),
    )),
    ("窗口管理", (
        ("Alt + Tab", "切换窗口"),
        ("Alt + H / L", "靠左 / 靠右平铺"),
        ("Alt + M / F", "最大化 / 全屏"),
        ("Alt + E / T", "文件 / 系统监视器"),
        ("Alt + W", "关闭当前窗口"),
    )),
    ("键盘导航", (
        ("Fn + F / X", "方向键，上 / 下"),
        ("Fn + Z / C", "方向键，左 / 右"),
        ("Fn + K / N", "行首 / 行尾"),
        ("Fn + L / M", "上页 / 下页"),
        ("Fn + H", "打开或关闭帮助"),
    )),
    ("亮度与声音", (
        ("Fn + U", "降低屏幕亮度"),
        ("Fn + I", "提高屏幕亮度"),
        ("Fn + S", "降低音量"),
        ("Fn + D", "提高音量"),
        ("Fn + A", "静音或恢复声音"),
    )),
)
TOPICS_EN = (
    ("Grok scrolling", (
        ("Fn + L", "Page up"),
        ("Fn + M", "Page down. Hold for end"),
        ("Tab", "Chat / input focus"),
        ("Ctrl + K", "Scroll chat up one line"),
        ("Ctrl + J", "Scroll chat down one line"),
    )),
    ("Grok sessions", (
        ("Alt + R", "Open or resume Grok"),
        ("Ctrl+B then D", "Detach and keep running"),
        ("Alt + A", "Local Grok, separate login"),
        ("Alt + Space", "Search the app menu"),
        ("Ubuntu sign-in QR", "Scan for remote login"),
    )),
    ("Voice input", (
        ("Alt + V", "Record up to 25 seconds"),
        ("Space / Alt+V", "Stop and fill the draft"),
        ("Esc", "Discard while recording"),
        ("Enter", "Send after review in Grok"),
        ("Voice test", "Preview text only"),
    )),
    ("Terminal", (
        ("Alt + Enter", "Open local terminal"),
        ("Shift+Fn+L / M", "Page up / down"),
        ("Shift+Fn+K / N", "Jump to start / end"),
        ("b / Space", "Page up / down in less"),
        ("q", "Quit less"),
    )),
    ("Network", (
        ("Alt + N", "Wi-Fi menu"),
        ("Alt+Shift+G", "Toggle 4G"),
        ("Alt + G", "Toggle WireGuard"),
        ("4G LIVE", "Traffic is using 4G"),
        ("Agent Check", "Test the remote link"),
    )),
    ("Install tools", (
        ("Alt + R", "Ask Grok to build a tool"),
        ("Alt + I", "List projects on Ubuntu"),
        ("Number + Enter", "Select a project"),
        ("Y + Enter", "Confirm, then authenticate"),
        ("Alt + Space", "Find and open the tool"),
    )),
    ("Desktops", (
        ("Alt + Space", "Open app menu"),
        ("Alt + 1 / 2 / 3", "Switch workspace"),
        ("Alt+Shift+1-3", "Move to workspace"),
        ("Alt + Esc", "M5 / pocket desktop"),
        ("Before switching", "Save your work"),
    )),
    ("Windows", (
        ("Alt + Tab", "Switch windows"),
        ("Alt + H / L", "Tile left / right"),
        ("Alt + M / F", "Maximize / full screen"),
        ("Alt + E / T", "Files / system monitor"),
        ("Alt + W", "Close window"),
    )),
    ("Keyboard", (
        ("Fn + F / X", "Up / down"),
        ("Fn + Z / C", "Left / right"),
        ("Fn + K / N", "Home / End"),
        ("Fn + L / M", "Page up / down"),
        ("Fn + H", "Open or close Help"),
    )),
    ("Light & sound", (
        ("Fn + U", "Dim the screen"),
        ("Fn + I", "Brighten the screen"),
        ("Fn + S", "Volume down"),
        ("Fn + D", "Volume up"),
        ("Fn + A", "Mute / unmute"),
    )),
)
CATALOG = {"zh": TOPICS, "en": TOPICS_EN}
NUMBERS = "1234567890"
COLORS = ("86b5ff", "86b5ff", "77e4c9", "77e4c9", "eac283",
          "eac283", "c7a4ff", "c7a4ff", "f49bb6", "f49bb6")
INK, SOFT, CANVAS = "e3ecff", "a6b6d2", "101624"


def preference_path():
    base = os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config"
    return Path(base) / "cz-pocket" / "help-language"


def language():
    try:
        value = preference_path().read_text(encoding="ascii").strip()
    except (OSError, UnicodeError):
        return "zh"
    return value if value in CATALOG else "zh"


def switch_language(current):
    value = "en" if current == "zh" else "zh"
    dest = preference_path()
    try:
        dest.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=dest.parent) as tmp:
            path = Path(tmp) / "language"
            path.write_text(value + "\n", encoding="ascii")
            os.replace(path, dest)
    except OSError:
        # A read-only home must not prevent switching in the current window.
        pass
    return value


def navigate(page, cursor, key):
    """None is the directory page. A negative page asks the overlay to close."""
    if key in ("Escape", "q", "Q", "Help"):
        return -1, cursor
    if key in NUMBERS and len(key) == 1:
        page = NUMBERS.index(key)
        return page, page
    if key in ("Tab", "BackSpace", "Home", "i", "I"):
        return None, cursor
    if page is None:
        if key in ("Up", "Down", "Left", "Right"):
            delta = {"Up": -2, "Down": 2, "Left": -1, "Right": 1}[key]
            return None, (cursor + delta) % len(TOPICS)
        if key in ("Return", "KP_Enter"):
            return cursor, cursor
    if key in ("a", "A", "b", "B", "Left", "Up", "Page_Up", "Prior", "k", "K"):
        page = (page - 1) % len(TOPICS) if page is not None else len(TOPICS)-1
    elif key in ("d", "D", "space", "Right", "Down", "Page_Down", "Next", "j", "J"):
        page = (page + 1) % len(TOPICS) if page is not None else 0
    return page, page if page is not None else cursor


def render(cr, page=None, cursor=0, lang="zh"):
    from gi.repository import Pango, PangoCairo
    topics = CATALOG[lang]
    en = lang == "en"

    def color(hex_code):
        cr.set_source_rgb(*(n/255 for n in bytes.fromhex(hex_code)))

    def rect(x, y, w, h, fill, radius=0):
        # Pango leaves a current point. Start a fresh path before any arc.
        cr.new_path()
        color(fill)
        if radius:
            for i, (cx, cy) in enumerate(((x+w-radius,y+radius), (x+w-radius,y+h-radius),
                                           (x+radius,y+h-radius), (x+radius,y+radius))):
                cr.arc(cx, cy, radius, (i-1)*math.pi/2, i*math.pi/2)
            cr.close_path()
        else:
            cr.rectangle(x, y, w, h)
        cr.fill()

    def label(x, cy, text, size, fill=INK, width=300, bold=False, align="left", mono=False):
        layout = PangoCairo.create_layout(cr)
        family = "DejaVu Sans Mono" if mono else "Noto Sans CJK SC"
        font = Pango.FontDescription(family)
        if bold:
            font.set_weight(Pango.Weight.BOLD)
        layout.set_text(text, -1)
        while True:
            font.set_absolute_size(size * Pango.SCALE)
            layout.set_font_description(font)
            w, h = layout.get_pixel_size()
            if w <= width or size <= 10:
                break
            size -= 1
        dx = {"left": 0, "center": (width-w)//2, "right": width-w}[align]
        color(fill)
        cr.move_to(x+dx, round(cy-h/2))
        PangoCairo.show_layout(cr, layout)

    rect(0, 0, 320, 170, CANVAS)
    rect(0, 0, 320, 28, "192338")
    rect(0, 145, 320, 25, "192338")
    accent = COLORS[page] if page is not None else COLORS[0]
    # Advertise the other language on every page, even before the first switch.
    rect(236, 4, 76, 20, "293954", 5)
    rect(239, 6, 17, 16, accent, 3)
    label(239, 14, "L", 12, CANVAS, 17, True, "center", True)
    label(257, 14, "中文" if en else "English", 12, INK, 53, True, "center")
    if page is None:
        # Open-book mark.
        for x, side in ((10, 1), (21, -1)):
            color(accent)
            cr.move_to(x, 7 if side == 1 else 9)
            cr.rel_line_to(9, 2*side)
            cr.rel_line_to(0, 12)
            cr.rel_line_to(-9, -2*side)
            cr.close_path()
            cr.fill()
        label(38, 14, "Help" if en else "使用帮助", 16, bold=True)
        label(108, 14, "CARDPUTER ZERO", 11, SOFT, 118, True, "right", True)
        for i, (name, _) in enumerate(topics):
            x, cy = 8 + i%2*154, 41 + i//2*23
            active = i == cursor
            if active:
                rect(x-2, cy-11, 150, 22, "243858", 5)
            rect(x+2, cy-9, 20, 18, COLORS[i] if active else "212d43", 4)
            label(x+2, cy, NUMBERS[i], 13, CANVAS if active else COLORS[i], 20, True, "center", True)
            label(x+30, cy, name, 14, INK, 116, active)
        footer = ((("0-9","Open"), ("A/D","Page"), ("Esc","Close")) if en
                  else (("数字","直达"), ("A/D","翻页"), ("Esc","关闭")))
    else:
        name, rows = topics[page]
        rect(10, 5, 20, 18, accent, 4)
        label(10, 14, NUMBERS[page], 13, CANVAS, 20, True, "center", True)
        label(38, 14, name, 16, INK, 121, True)
        for i in range(len(topics)):
            rect(164+i*6, 12, 4, 4, accent if i == page else "516584", 2)
        for row, (keys, description) in enumerate(rows):
            cy = 41 + row*23
            rect(9, cy-10, 124, 20, "1d293e", 4)
            label(9, cy, keys, 13, accent, 124, True, "center", keys.isascii())
            label(142, cy, description, 14, INK, 172)
        footer = ((("A/D","Page"), ("Tab","Index"), ("Esc","Close")) if en
                  else (("A/D","翻页"), ("Tab","目录"), ("Esc","关闭")))
    for x, (key, action) in zip((12, 120, 227), footer):
        label(x, 157, key, 13, accent, 34, True, mono=key.isascii())
        label(x+36, 157, action, 13, INK, 54)


def run():
    import fcntl
    import gi

    lock = (Path(os.environ["XDG_RUNTIME_DIR"]) / "cz-help.lock").open("a")
    try:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        return
    gi.require_version("Gtk", "3.0")
    gi.require_version("GtkLayerShell", "0.1")
    gi.require_version("Pango", "1.0")
    gi.require_version("PangoCairo", "1.0")
    from gi.repository import Gtk, Gdk, GtkLayerShell as Layer

    page, cursor, lang = None, 0, language()
    def on_key(win, event):
        nonlocal page, cursor, lang
        name = Gdk.keyval_name(event.keyval) or ""
        if name in ("l", "L"):
            if event.type == Gdk.EventType.KEY_RELEASE:
                lang = switch_language(lang)
                win.queue_draw()
            return True
        # Close on Help release so the same chord won't reopen the overlay.
        if (name == "Help") != (event.type == Gdk.EventType.KEY_RELEASE):
            return True
        page, cursor = navigate(page, cursor, name)
        if page == -1:
            Gtk.main_quit()
        else:
            win.queue_draw()
        return True

    window = Gtk.Window()
    Layer.init_for_window(window)
    Layer.set_namespace(window, "cz-help")
    Layer.set_layer(window, Layer.Layer.OVERLAY)
    Layer.set_exclusive_zone(window, -1)
    Layer.set_keyboard_mode(window, Layer.KeyboardMode.EXCLUSIVE)
    for edge in (Layer.Edge.TOP, Layer.Edge.BOTTOM, Layer.Edge.LEFT, Layer.Edge.RIGHT):
        Layer.set_anchor(window, edge, True)
    window.connect_after("draw", lambda _, cr: render(cr, page, cursor, lang))
    window.connect("key-press-event", on_key)
    window.connect("key-release-event", on_key)
    window.connect("destroy", Gtk.main_quit)
    window.show_all()
    blank = Gdk.Cursor.new_for_display(window.get_display(), Gdk.CursorType.BLANK_CURSOR)
    window.get_window().set_cursor(blank)
    Gtk.main()


if __name__ == "__main__":
    run()
