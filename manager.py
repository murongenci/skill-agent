import orbs
from wording import tr
import wording
from controls import RoundMenu, Status, Info, Rail
from PyQt5.QtCore import *
from PyQt5.QtGui import *
from PyQt5.QtWidgets import *
from inventory import base, cfg, prefs, load, save, scan, toggle, snapshot, rules
from pathlib import Path
import os, re, random, math
import subprocess, sys, traceback, threading

WINDOWS = sys.platform == "win32"
if WINDOWS:
    import win32api, win32gui, win32event, win32com.client
from functools import partial

appdir = base
project = base.parent
startup = (
    Path(os.environ.get("APPDATA", str(Path.home())))
    / "Microsoft/Windows/Start Menu/Programs/Startup/Skill Agent.lnk"
)
helper = None
ui_lang = None
anchor = (0, 0, 0)


def desktop_rect(point):
    screen = QApplication.screenAt(point) or QApplication.primaryScreen()
    box = screen.availableGeometry()
    return box.x(), box.y(), box.x() + box.width(), box.y() + box.height()


def workarea(hwnd):
    if not WINDOWS or not hwnd:
        return desktop_rect(QCursor.pos())
    try:
        return win32api.GetMonitorInfo(win32api.MonitorFromWindow(hwnd, 2))["Work"]
    except win32api.error:
        screen = (
            QApplication.screenAt(QPoint(*anchor[1:])) or QApplication.primaryScreen()
        )
        return screen.availableGeometry().getCoords()


def watch(notify):
    import time

    while not QApplication.closingDown():
        try:
            watch_once(notify)
        except (OSError, RuntimeError):
            pass
        if QApplication.closingDown():
            return
        time.sleep(2)


def watch_once(notify):
    global helper, anchor, ui_lang
    helper = subprocess.Popen(
        [
            "powershell.exe",
            "-NoProfile",
            "-NonInteractive",
            "-File",
            str(base / "anchor.ps1"),
        ],
        creationflags=subprocess.CREATE_NO_WINDOW,
        stdout=subprocess.PIPE,
    )
    for line in helper.stdout:
        try:
            parts = line.split()
            if len(parts) > 3 and parts[3] in (b"en", b"zh"):
                ui_lang = parts[3].decode()
            a = tuple(map(int, parts[:3]))
            if len(a) == 3:
                anchor = a
                notify.emit()
        except ValueError:
            pass


def layout(w, h=False, gap=6, m=0):
    v = (QHBoxLayout if h else QVBoxLayout)(w)
    v.setContentsMargins(m, m, m, m)
    v.setSpacing(gap)
    return v


def btn(text, fn, style="", tip=""):
    b = QPushButton(text)
    b.setCursor(Qt.PointingHandCursor)
    b.setObjectName(style)
    b.clicked.connect(lambda checked=False: fn())
    b.setToolTip(tip)
    return b


def label(text, style=""):
    b = QLabel(text)
    b.setTextFormat(Qt.PlainText)
    b.setObjectName(style)
    return b


def anim(obj, key, a, b, ms, done=None):
    old = getattr(obj, "ani", None)
    if old:
        try:
            old.stop()
        except RuntimeError:
            pass
    t = QVariantAnimation(obj)
    obj.ani = t
    t.setStartValue(float(a))
    t.setEndValue(float(b))
    t.setDuration(ms)
    t.setEasingCurve(QEasingCurve.InOutCubic)
    t.valueChanged.connect(key)
    if done:
        t.finished.connect(done)
    t.finished.connect(lambda: setattr(obj, "ani", None))
    if not ms:
        key(float(b))
    t.start(QAbstractAnimation.DeleteWhenStopped)


class Collapse(QAbstractButton):
    def __init__(self, owner):
        super().__init__()
        self.setFixedSize(40, 44)
        self.setAccessibleName(tr("收起一级"))
        self.setToolTip(tr("收起一级 · Esc"))
        self.setCursor(Qt.PointingHandCursor)
        self.clicked.connect(owner.back)

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setPen(QPen(QColor("#b5c7ff"), 1.5) if self.hasFocus() else Qt.NoPen)
        p.setBrush(
            QColor(
                "#686e83"
                if self.isDown()
                else "#595e72"
                if self.underMouse()
                else "#45495b"
            )
        )
        p.drawEllipse(QPointF(20, 22), 13, 13)
        p.setPen(QPen(QColor("#f3f5ff"), 2, Qt.SolidLine, Qt.RoundCap))
        p.drawLine(QPointF(14.5, 22), QPointF(25.5, 22))


class Tabs(QWidget):
    def __init__(self, owner):
        super().__init__()
        self.o = owner
        self.setFixedSize(214, 44)
        self.x = 0
        self.hover = -1
        self.setMouseTracking(True)
        self.setCursor(Qt.PointingHandCursor)
        self.setFocusPolicy(Qt.StrongFocus)
        self.setAccessibleName(tr("Skill 和 MCP 分类"))

    def paintEvent(self, e):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setPen(Qt.NoPen)
        p.setBrush(QColor("#252735"))
        p.drawRoundedRect(0, 2, 214, 40, 20, 20)
        if self.hover >= 0:
            p.setBrush(QColor("#404354"))
            p.drawRoundedRect(4 + 104 * self.hover, 6, 102, 32, 16, 16)
        if self.o.opened:
            p.setBrush(QColor("#595d74"))
            p.drawRoundedRect(QRectF(4 + self.x, 6, 102, 32), 16, 16)
        p.setPen(QColor("white"))
        f = QFont("Segoe UI Semibold")
        f.setPixelSize(16)
        p.setFont(f)
        for i, name in enumerate(("Skill", "MCP")):
            p.drawText(
                QRect(i * 105 + 2, 0, 105, 44),
                Qt.AlignCenter,
                name
                + "  "
                + (str(self.o.counts[i]) if self.o.last is not None else "…"),
            )

    def select(self, i):
        def slide(x):
            self.x = x
            self.update()

        anim(self, slide, self.x, i * 104, self.o.ms(240))

    def mouseMoveEvent(self, e):
        self.hover = int(e.x() >= 107)
        self.update()

    def leaveEvent(self, e):
        self.hover = -1
        self.update()

    def mousePressEvent(self, e):
        self.o.choose(int(e.x() >= 107))

    def keyPressEvent(self, e):
        if e.key() in (Qt.Key_Right, Qt.Key_Left, Qt.Key_Space, Qt.Key_Return):
            self.o.choose(1 - self.o.kind)


class Switch(QAbstractButton):
    def __init__(self, o, item):
        super().__init__()
        self.setFixedSize(54, 44)
        self.setCursor(Qt.PointingHandCursor)
        self.x = float(bool(item.state))
        self.setAccessibleName(item.name + tr(" 配置开关"))
        self.setToolTip(tr("修改全局配置，新会话生效"))

        def flip():
            try:
                toggle(item, not bool(item.state))
            except Exception as ex:
                o.note(str(ex))
                return
            item.state = not bool(item.state)

            def slide(v):
                self.x = v
                self.update()

            self.setEnabled(False)
            anim(
                self, slide, self.x, int(item.state), o.ms(180), lambda: o.changed(item)
            )

        self.clicked.connect(flip)

    def paintEvent(self, e):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setPen(Qt.NoPen)
        p.setBrush(
            QColor(
                *[
                    int(a + (b - a) * self.x)
                    for a, b in zip((106, 109, 125), (66, 202, 145))
                ]
            )
        )
        p.drawRoundedRect(3, 9, 48, 26, 13, 13)
        p.setBrush(Qt.white)
        p.drawEllipse(QRectF(6 + 22 * self.x, 12, 20, 20))
        if self.hasFocus():
            p.setPen(QColor("#bfcbff"))
            p.setBrush(Qt.NoBrush)
            p.drawRoundedRect(1, 7, 52, 30, 15, 15)


css = """
QWidget{background:transparent;color:white;font:16px "Microsoft YaHei UI";}
QFrame#shell{background:#343645;border:1px solid #424556;border-radius:25px}
QLabel#small,QPushButton#quiet{color:#c9cddd;font-size:14px}
QLabel#title{font: bold 19px "Microsoft YaHei UI"}
QPushButton{border:none;padding:4px 7px;min-height:25px;border-radius:12px}
QPushButton:hover,QPushButton#quiet:hover{background:#474b5f;color:white}
QPushButton:focus,QLineEdit:focus,QComboBox:focus{border:1px solid #acbfff}
QPushButton#brand,QPushButton#name{font: bold 17px "Segoe UI";text-align:left}
QPushButton#name{padding:0}
QPushButton#selected{background:#595d72;color:white}
QPushButton#star{font:22px "Segoe UI Symbol";color:#ffda85}
QPushButton#icon{font:20px "Segoe UI Symbol";color:#d5d9ea}
QLineEdit,QComboBox{background:#272937;border:1px solid #414455;border-radius:14px;padding:6px 10px;min-height:24px}
QComboBox::drop-down{border:none;width:8px}
QMenu,QComboBox QAbstractItemView,QToolTip{background:#303343;color:white;border:1px solid #52556b;padding:5px}
QMenu::item:selected,QComboBox QAbstractItemView::item:selected{background:#51566b}
QSlider::groove:horizontal{height:5px;background:#585e74;border-radius:2px}
QSlider::sub-page:horizontal{background:#b9c6f9;border-radius:2px}
QSlider::handle:horizontal{background:white;width:16px;margin:-6px 0;border-radius:8px}
QScrollArea{border:0}
QScrollBar:vertical{background:transparent;width:8px}
QScrollBar::handle:vertical{background:#696d82;border-radius:4px;min-height:30px}
QScrollBar::handle:vertical:hover{background:#9499b2}
QScrollBar::add-line:vertical,QScrollBar::sub-line:vertical{height:0}
QScrollBar::add-page:vertical,QScrollBar::sub-page:vertical{background:transparent}
QFrame#entry{border-bottom:1px solid #454859}
QFrame#entry:hover{background:#3a3d4e;border-radius:10px}
QFrame#details{background:#2b2e3c;border-radius:12px}
QCheckBox{spacing:12px;padding:5px}
QCheckBox::indicator{width:18px;height:18px;border-radius:7px;background:#62667a}
QCheckBox::indicator:checked{background:#55d19a;border:3px solid #42465a;width:12px;height:12px}
"""


class Manager(QFrame):
    anchor_changed = pyqtSignal()
    loaded = pyqtSignal(int, object, object)

    def __init__(self):
        super().__init__(
            None, Qt.Tool | Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint
        )
        self.setWindowTitle("Skill Agent")
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setAttribute(Qt.WA_ShowWithoutActivating)
        self.opt = load(prefs)
        self.floating = not WINDOWS or self.opt.get("floating", False)
        self.opened = False
        self.settings = False
        self.menu = False
        self.drag_start = None
        self.dragging = False
        self.pin = None
        self.tray = None
        self.kind = 0
        self.terms = ["", ""]
        self.cats = ["全部", "全部"]
        self.states = [0, 0]
        self.counts = [0, 0]
        self.pages = {}
        self.page_key = None
        self.epoch = 0
        self.loaded.connect(self.loaded_items)
        self.mini = True
        self.height_now = 0
        self.items = []
        self.busy = False
        self.last = None
        self.setStyleSheet(css)
        self.shell = QFrame(self)
        self.shell.setObjectName("shell")
        self.body = QWidget(self.shell)
        self.body.hide()
        self.fade = QGraphicsOpacityEffect(self.body)
        self.body.setGraphicsEffect(self.fade)
        self.fade.setOpacity(1)
        v = layout(self.body, False, 7, 14)
        v.setContentsMargins(17, 14, 17, 3)
        title = QHBoxLayout()
        v.addLayout(title)
        self.title = label(tr("技能"), "title")
        title.addWidget(self.title)
        title.addStretch()
        self.total = label("", "small")
        title.addWidget(self.total)
        title.addWidget(btn("↻", self.rescan, "icon", tr("重新扫描")))
        self.gear = btn("⚙", self.preferences, "icon", tr("设置"))
        title.addWidget(self.gear)
        self.filters = QWidget()
        f = layout(self.filters)
        searchrow = QHBoxLayout()
        f.addLayout(searchrow)
        self.search = QLineEdit()
        self.search.setToolTip(tr("仅搜索本地清单，不联网"))
        self.search.setClearButtonEnabled(False)
        self.search.textChanged.connect(self.find)
        searchrow.addWidget(self.search, 1)
        self.state = Status()
        self.state.currentIndexChanged.connect(self.filter_state)
        searchrow.addWidget(self.state)
        self.chips = Rail(self)
        f.addWidget(self.chips)
        v.addWidget(self.filters)
        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        v.addWidget(self.scroll, 1)
        footer = QHBoxLayout()
        v.addLayout(footer)
        self.msg = label(tr("开关修改全局配置，新会话生效"), "small")
        footer.addWidget(self.msg, 1)
        self.quit_btn = btn(tr("退出"), QApplication.quit, "quiet", tr("退出技能经理"))
        footer.addWidget(self.quit_btn)
        self.bar = QWidget(self.shell)
        h = layout(self.bar, True, 3)
        h.setContentsMargins(12, 0, 8, 0)
        self.brand = btn(
            "Skill Agent", self.expand, "brand", tr("拖动调整位置，右键归位")
        )
        h.addWidget(self.brand)
        h.addStretch()
        self.tabs = Tabs(self)
        h.addWidget(self.tabs)
        self.arrow = Collapse(self)
        h.addWidget(self.arrow)
        self.dot = orbs.Orb(self)
        self.dot.setToolTip(tr("拖动调整位置，右键归位"))
        for grip in (self.brand, self.bar):
            grip.installEventFilter(self)
        self.bar.setCursor(Qt.OpenHandCursor)
        self.dot_color = None
        self.tint_dot(QColor("#343647"))
        self.idle_offset = QPoint()
        self.idle_timer = QTimer(self)
        self.idle_timer.setSingleShot(True)
        self.idle_timer.timeout.connect(self.play_idle)
        self.idle_motion = QVariantAnimation(self)
        self.idle_motion.setStartValue(0.0)
        self.idle_motion.setEndValue(1.0)
        self.idle_motion.valueChanged.connect(self.idle_step)
        self.idle_motion.finished.connect(self.schedule_idle)
        self.dot.installEventFilter(self)
        self.theme_timer = QTimer(self)
        self.theme_timer.timeout.connect(self.sample_composer)
        self.theme_timer.start(3000)
        self.dot.setGeometry(0, 0, 44, 44)
        self.shell.hide()
        self.shortcuts = []
        for key, fn in [
            ("Esc", self.back),
            ("Ctrl+Tab", lambda: self.choose(1 - self.kind)),
            ("Ctrl+F", self.search.setFocus),
            ("F5", self.rescan),
        ]:
            self.shortcuts.append(QShortcut(QKeySequence(key), self, activated=fn))
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.tick)
        self.follow = QVariantAnimation(self)
        self.follow.setEasingCurve(QEasingCurve.OutSine)
        self.follow.valueChanged.connect(self.follow_frame)
        self.follow_pos = None
        self.anchor_changed.connect(self.tick, Qt.QueuedConnection)
        self.timer.start(100)
        self.poll = QTimer(self)
        self.poll.timeout.connect(self.check)
        self.poll.start(3500)
        saved = self.opt.get("orb_center")
        if (
            isinstance(saved, list)
            and len(saved) == 2
            and all(isinstance(x, int) and abs(x) < 100000 for x in saved)
        ):
            self.pin = QPoint(*saved)
        QShortcut(QKeySequence("Ctrl+Home"), self, activated=self.reset_position)

    def ms(self, n):
        return n if self.opt.get("motion", True) else 0

    def store(self):
        save(prefs, self.opt)

    def note(self, s):
        self.msg.setText(self.msg.fontMetrics().elidedText(s, Qt.ElideRight, 405))
        self.msg.setToolTip(s)

    def tint_dot(self, color):
        if color == self.dot_color:
            return
        self.dot_color = color

        def linear(c):
            return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4

        light = sum(
            weight * linear(c)
            for weight, c in zip((0.2126, 0.7152, 0.0722), color.getRgbF()[:3])
        )
        self.dot_text = QColor("#fff1dc" if light < 0.16 else "#25180f")
        self.dot_edge = QColor("#ffffff" if light < 0.16 else "#442c17")
        self.dot_edge.setAlpha(43)
        self.dot.update()

    def orb_palette(self):
        return self.dot_color, self.dot_text, self.dot_edge

    def sample_composer(self):
        if not WINDOWS or self.floating or self.pin is not None:
            return
        # Only read the color of the upper padding, never save screen contents.
        h, x, y = anchor
        if (
            not h
            or not self.mini
            or not self.isVisible()
            or self.follow.state() == QAbstractAnimation.Running
        ):
            return
        try:
            pt = (x - 68, y + 8)
            owner = win32gui.WindowFromPoint(pt)
            if owner != h and not win32gui.IsChild(h, owner):
                return
            dc = win32gui.GetDC(0)
            try:
                rgb = win32gui.GetPixel(dc, *pt)
            finally:
                win32gui.ReleaseDC(0, dc)
            if 0 <= rgb <= 0xFFFFFF:
                self.tint_dot(QColor(rgb & 255, (rgb >> 8) & 255, (rgb >> 16) & 255))
        except win32gui.error:
            pass

    def schedule_idle(self):
        self.idle_timer.stop()
        if self.opt.get("idle_motion", False) and self.mini and self.isVisible():
            self.idle_timer.start(random.randint(18000, 42000))

    def stop_idle(self):
        self.idle_timer.stop()
        self.idle_motion.stop()
        self.dot.angle = 0
        self.dot.update()
        if not self.idle_offset.isNull():
            self.idle_offset = QPoint()
            self.place(self.height_now)

    def setup_tray(self):
        if not QSystemTrayIcon.isSystemTrayAvailable():
            return
        image = QPixmap(64, 64)
        image.fill(Qt.transparent)
        painter = QPainter(image)
        orbs.draw(painter, "auto", QRectF(0, 0, 64, 64))
        painter.end()
        self.tray = QSystemTrayIcon(QIcon(image), self)
        self.tray.setToolTip("Skill Agent")
        menu = RoundMenu(self)
        menu.aboutToShow.connect(lambda: self.fill_menu(menu))
        self.tray.setContextMenu(menu)
        self.tray.activated.connect(
            lambda reason: self.popup_position()
            if reason == QSystemTrayIcon.Trigger
            else None
        )
        self.tray.show()

    def fill_menu(self, menu):
        menu.clear()
        menu.addAction(tr("恢复默认位置"), self.reset_position)
        if WINDOWS:
            action = menu.addAction(tr("独立悬浮 · 切换应用仍显示"))
            action.setCheckable(True)
            action.setChecked(self.floating)
            action.triggered.connect(self.set_floating)
        menu.addAction(tr("重新扫描"), self.rescan)
        menu.addSeparator()
        menu.addAction(tr("退出技能经理"), QApplication.quit)

    def popup_position(self):
        menu = RoundMenu(self)
        self.fill_menu(menu)
        menu.exec_(QCursor.pos())
        menu.deleteLater()

    def set_floating(self, enabled):
        if enabled and self.pin is None and self.isVisible():
            self.pin = self.dot.mapToGlobal(QPoint(22, 22))
            self.opt["orb_center"] = [self.pin.x(), self.pin.y()]
        self.floating = bool(enabled) or not WINDOWS
        self.opt["floating"] = self.floating
        self.store()
        self.target = None
        self.tick()

    def reset_position(self):
        self.pin = None
        self.opt.pop("orb_center", None)
        self.opt["floating"] = self.floating = not WINDOWS
        self.store()
        self.target = None
        self.follow.stop()
        self.follow_pos = None
        self.tick()
        if self.settings:
            self.render()

    def near_home(self, point):
        h, x, y = anchor
        if not WINDOWS or not h:
            return False
        # Use the same orb center as the normal composer-following layout.
        return (point.x() - (x - 22)) ** 2 + (point.y() - (y - 32)) ** 2 <= 52**2

    def eventFilter(self, obj, event):
        if obj in (
            getattr(self, "dot", None),
            getattr(self, "brand", None),
            getattr(self, "bar", None),
        ):
            kind = event.type()
            if kind == QEvent.UngrabMouse and self.drag_start is not None:
                self.drag_start = None
                self.dragging = False
            if kind == QEvent.Enter and obj is self.dot:
                self.stop_idle()
                self.schedule_idle()
            if kind == QEvent.MouseButtonPress and not self.busy:
                if event.button() == Qt.RightButton:
                    self.popup_position()
                    return True
                if event.button() == Qt.LeftButton:
                    self.stop_idle()
                    self.drag_start = event.globalPos()
                    self.drag_origin = self.dot.mapToGlobal(QPoint(22, 22))
                    if not self.mini:
                        self.drag_origin = self.bar.mapToGlobal(
                            QPoint(self.bar.width() - 22, 34)
                        )
                    self.dragging = False
            if self.drag_start is not None and kind in (
                QEvent.MouseMove,
                QEvent.MouseButtonRelease,
            ):
                delta = event.globalPos() - self.drag_start
                if event.buttons() & Qt.LeftButton or kind == QEvent.MouseButtonRelease:
                    if (
                        self.dragging
                        or delta.manhattanLength() >= QApplication.startDragDistance()
                    ):
                        self.dragging = True
                        self.follow.stop()
                        raw = self.drag_origin + delta
                        snap = self.near_home(raw)
                        self.follow_pos = None
                        self.pin = (
                            QPoint(anchor[1] - 22, anchor[2] - 32) if snap else raw
                        )
                        self.place(self.height_now)
                        if isinstance(obj, QAbstractButton):
                            obj.setDown(False)
                        if kind == QEvent.MouseButtonRelease:
                            self.drag_start = None
                            self.dragging = False
                            if snap:
                                self.reset_position()
                                self.schedule_idle()
                                return True
                            self.pin = self.dot.mapToGlobal(QPoint(22, 22))
                            self.opt["orb_center"] = [self.pin.x(), self.pin.y()]
                            self.store()
                            self.schedule_idle()
                        return True
                if kind == QEvent.MouseButtonRelease:
                    self.drag_start = None
        return super().eventFilter(obj, event)

    def play_idle(self, kind=None):
        if (
            not self.opt.get("idle_motion", False)
            or not self.mini
            or not self.isVisible()
        ):
            return
        if (
            self.busy
            or self.follow.state() == QAbstractAnimation.Running
            or self.dot.rect()
            .adjusted(-32, -32, 32, 32)
            .contains(self.dot.mapFromGlobal(QCursor.pos()))
        ):
            self.schedule_idle()
            return
        self.idle_kind = kind or random.choice(("sway", "hop"))
        self.idle_motion.setDuration(1150 if self.idle_kind == "sway" else 680)
        self.idle_motion.start()

    def idle_step(self, t):
        if self.idle_kind == "sway":
            self.dot.angle = orbs.tilt(t)
            self.dot.update()
            dx = round(orbs.travel(self.dot.angle, 22))
            dy = 0
        else:
            dx = 0
            dy = -round(
                9 * math.sin(math.pi * t / 0.68) ** 2
                if t < 0.68
                else 2 * math.sin(math.pi * (t - 0.68) / 0.32) ** 2
            )
        self.idle_offset = QPoint(dx, dy)
        self.place(self.height_now)

    def paintEvent(self, event):
        progress = getattr(self, "morph", None)
        if progress is None:
            return
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        start = self.dot.pos() - QPoint(346, 8)
        painter.translate(
            start.x() + (self.shell.x() - start.x()) * progress,
            start.y() + (self.shell.y() - start.y()) * progress,
        )
        width = 44 + 346 * progress
        height = 44 + 10 * progress
        rect = QRectF(
            390 - width + 0.5, (1 - progress) * 8 + 0.5, width - 1, height - 1
        )

        def mix(start, end):
            u = min(1, progress * 2)
            return QColor(
                *(
                    round(a + (b - a) * u)
                    for a, b in zip(start.getRgb(), QColor(end).getRgb())
                )
            )

        painter.setBrush(mix(self.dot_color, "#343645"))
        painter.setPen(mix(self.dot_edge, "#484b5e"))
        painter.drawRoundedRect(rect, rect.height() / 2, rect.height() / 2)
        painter.setOpacity(max(0, 1 - progress / 0.64))
        center = rect.center()
        orbs.draw(
            painter,
            self.opt.get("orb", "auto"),
            QRectF(center.x() - 22, center.y() - 22, 44, 44),
            0,
            self.orb_palette(),
        )
        if progress > 0.72:
            painter.setOpacity(min(1, (progress - 0.72) / 0.28))
            painter.setRenderHint(QPainter.SmoothPixmapTransform)
            scale = 0.88 + 0.12 * progress
            clip = QPainterPath()
            clip.addRoundedRect(rect, rect.height() / 2, rect.height() / 2)
            painter.setClipPath(clip)
            painter.translate(
                390 * (1 - scale) + max(0, 390 * scale - width), 27 * (1 - scale)
            )
            painter.scale(scale, scale)
            painter.drawPixmap(0, 0, self.bar_image)

    def morph_bar(self, opening):
        self.stop_idle()
        self.busy = True
        self.mini = False
        self.dot.hide()
        self.place(0)
        self.bar.layout().activate()
        self.bar_image = self.bar.grab()
        self.shell.hide()

        def step(t):
            self.morph = t
            self.update()

        def finish():
            self.morph = None
            self.mini = not opening
            self.place(0)
            self.shell.setVisible(opening)
            self.dot.setVisible(not opening)
            if not opening:
                self.sample_composer()
                self.schedule_idle()
            self.busy = False
            self.update()
            pending = getattr(self, "pending_tab", None)
            self.pending_tab = None
            if opening and pending is not None:
                self.choose(pending)

        step(0 if opening else 1)
        duration = self.ms(340 if opening else 265)
        if duration:
            anim(self, step, self.morph, 1 - self.morph, duration, finish)
        else:
            finish()

    def reveal(self):
        if not self.mini or self.busy:
            return
        if not self.ms(340):
            self.rescan()
            self.morph_bar(True)
            return
        self.epoch += 1
        ticket = self.epoch
        directory = self.opt.get("project", str(project))

        def background():
            try:
                stamp = cfg.stat().st_mtime_ns if cfg.exists() else 0
                result = scan(directory)
            except Exception as ex:
                result, stamp = ex, None
            if not QApplication.closingDown():
                try:
                    self.loaded.emit(ticket, result, stamp)
                except RuntimeError:
                    pass

        self.morph_bar(True)
        threading.Thread(target=background, daemon=True).start()

    def loaded_items(self, ticket, result, stamp):
        if ticket != self.epoch:
            return
        if stamp is None:
            self.note(str(result))
            return
        self.items = result
        self.last = stamp
        self.recount()
        if self.opened:
            if self.busy:
                self.refresh_pending = True
            else:
                self.render()

    def back(self):
        if self.busy or self.mini:
            return
        if self.opened:
            self.expand()
            return
        self.morph_bar(False)

    def check(self):
        if self.mini:
            return
        if not self.busy and cfg.exists() and cfg.stat().st_mtime_ns != self.last:
            self.rescan()

    def rescan(self):
        self.epoch += 1
        try:
            self.items = scan(self.opt.get("project", str(project)))
            self.last = cfg.stat().st_mtime_ns if cfg.exists() else 0
        except Exception as ex:
            self.note(tr("扫描失败 ") + str(ex))
            return
        self.recount()
        if self.opened:
            if self.busy:
                self.refresh_pending = True
            else:
                self.render()

    def recount(self):
        for _, widget, _ in self.pages.values():
            widget.deleteLater()
        self.pages.clear()
        self.page_key = None
        self.pool = [
            i
            for i in self.items
            if (not i.builtin or self.opt.get("internal"))
            and (self.opt.get("disabled", True) or i.state is not False)
        ]
        self.counts = [
            sum(i.kind == k and i.state is True for i in self.pool) for k in (0, 1)
        ]
        self.tabs.update()

    def changed(self, item):
        self.last = cfg.stat().st_mtime_ns if cfg.exists() else 0
        self.recount()
        self.render()
        self.note(
            (tr("已启用 ") if item.state else tr("已关闭 "))
            + item.name
            + tr(" · 新会话生效")
        )
        try:
            snapshot(self.items)
        except OSError:
            self.note(tr("配置已保存，清单文件写入失败"))

    def tick(self):
        if ui_lang and ui_lang != wording.language and not self.busy and not self.menu:
            wording.language = ui_lang
            self.recount()
            self.note(tr("开关修改全局配置，新会话生效"))
            if self.opened:
                self.render()
        h, x, y = anchor
        if self.drag_start is not None:
            return
        if (
            not self.floating
            and not self.menu
            and (
                not h
                or win32gui.GetForegroundWindow() not in (h, int(self.winId()))
                and not QApplication.activePopupWidget()
            )
        ):
            self.stop_idle()
            self.follow.stop()
            self.follow_pos = None
            self.hide()
            return
        if not h and not self.floating:
            return
        if (
            self.pin is not None
            and not self.floating
            and self.near_home(self.pin)
            and not getattr(self, "checked_home", False)
        ):
            self.checked_home = True
            self.reset_position()
            return
        self.checked_home = True
        if self.pin is not None or self.floating:
            self.follow.stop()
            self.follow_pos = None
            self.place(self.height_now)
            if not self.isVisible():
                self.show()
            return
        previous = getattr(self, "target", None)
        target = (h, x, y, self.opt.get("alpha", 100))
        if previous != target or self.follow_pos is None:
            self.stop_idle()
            self.schedule_idle()
            self.target = target
            self.follow.stop()
            end = QPoint(x, y)
            start = self.follow_pos
            distance = (end - start).manhattanLength() if start is not None else 0
            duration = self.ms(min(220, 100 + distance // 2))
            if (
                not self.isVisible()
                or not previous
                or h != previous[0]
                or distance < 3
                or distance > 900
                or not duration
            ):
                self.follow_frame(end)
            else:
                with QSignalBlocker(self.follow):
                    self.follow.setDuration(duration)
                    self.follow.setStartValue(start)
                    self.follow.setEndValue(end)
                    self.follow.setCurrentTime(0)
                self.follow.start()
        if not self.isVisible():
            self.show()
            self.sample_composer()
            self.schedule_idle()

    def follow_frame(self, point):
        self.follow_pos = point
        self.place(self.height_now)

    def place(self, value):
        self.height_now = value
        h, x, y = anchor
        if not h and not self.floating:
            return
        if self.follow_pos is not None:
            x, y = self.follow_pos.x(), self.follow_pos.y()
        w = 390 + int(158 * min(1, value / 190))
        height = 54 + int(value)
        manual = self.pin is not None or self.floating
        if manual:
            l, t, r, b = desktop_rect(
                self.pin
                if self.pin is not None
                else QApplication.primaryScreen().availableGeometry().center()
            )
            point = self.pin if self.pin is not None else QPoint(r - 56, b - 100)
            x = max(l + 44, min(point.x() + 22, r))
            y = max(t + 54, min(point.y() + 32, b + 10))
        else:
            l, t, r, b = workarea(h)
        # Keep a single native surface for both the orb and the expanded panel.
        # The transparent margins allow rolling without moving the backing store.
        canvas_h = min(626, max(318, y - t - 12))
        right = max(l + 548, min(x, r))
        bottom = max(t + canvas_h, y - 12)
        if manual:
            canvas_h = min(626, b - t)
            bottom = max(t + canvas_h, min(b, y - 12))
        bounds = QRect(right - 548, bottom - canvas_h, 560, canvas_h + 2)
        if self.geometry() != bounds:
            self.setGeometry(bounds)
        dot_x = (x if manual else right) - 44 - bounds.x()
        dot_y = (y - 54 - bounds.y()) if manual else canvas_h - 42
        self.dot.move(dot_x + self.idle_offset.x(), dot_y + self.idle_offset.y())
        self.shell.setGeometry(
            max(0, dot_x + 44 - w), max(0, dot_y + 42 - height), w, height
        )
        self.bar.setGeometry(0, height - 54, w, 54)
        self.body.setGeometry(0, 0, w, max(1, height - 54))
        self.bar.raise_()
        opacity = self.opt.get("alpha", 100) / 100
        if abs(self.windowOpacity() - opacity) > 0.004:
            self.setWindowOpacity(opacity)

    def resize_body(self, ms=190, done=None):
        goal = (
            0
            if not self.opened
            else 570
            if self.settings
            else min(572, 218 + max(1, self.group_size) * 83)
        )
        if self.opened and anchor[0] and not self.floating and self.pin is None:
            screen = workarea(anchor[0])
            goal = min(goal, max(264, anchor[2] - screen[1] - 74))
        if abs(goal - self.height_now) < 1 or not self.ms(ms):
            self.place(goal)
            if done:
                done()
            return
        anim(self.shell, self.place, self.height_now, goal, self.ms(ms), done)

    def settled(self):
        self.busy = False
        if getattr(self, "refresh_pending", False):
            self.refresh_pending = False
            if self.opened:
                self.render()
        k = getattr(self, "queued_kind", None)
        self.queued_kind = None
        if k is not None and (not self.opened or k != self.kind):
            self.choose(k)

    def fade_to(self, target, duration, done):
        if not self.ms(duration):
            self.fade.setOpacity(target)
            done()
            return
        anim(
            self.body, self.fade.setOpacity, self.fade.opacity(), target, duration, done
        )

    def expand(self):
        if self.busy:
            return
        if not self.opened:
            self.choose(self.kind)
            return
        self.busy = True

        def shrink():
            self.body.hide()
            self.opened = False
            self.tabs.update()
            self.resize_body(155, self.settled)

        self.fade_to(0, 85, shrink)

    def transition(self, change):
        if self.busy:
            return
        self.busy = True

        def reveal_page():
            self.body.layout().activate()
            self.body.show()
            self.fade_to(1, 145, self.settled)

        def resize_page():
            self.fade.setOpacity(0)
            self.body.hide()
            change()
            self.opened = True
            self.tabs.update()
            self.render(reveal_page)

        if self.opened:
            self.fade_to(0, 85, resize_page)
        else:
            resize_page()

    def choose(self, k):
        if self.busy:
            self.queued_kind = k
            return
        if self.mini:
            self.pending_tab = k
            self.reveal()
            return
        self.tabs.select(k)

        def change():
            self.kind = k
            self.settings = False
            with QSignalBlocker(self.search):
                self.search.setText(self.terms[k])
            self.search.setClearButtonEnabled(bool(self.terms[k]))
            self.state.blockSignals(True)
            self.state.setCurrentIndex(self.states[k])
            self.state.blockSignals(False)
            self.note(tr("开关修改全局配置，新会话生效"))

        if not self.opened or self.kind != k or self.settings:
            self.transition(change)

    def preferences(self):
        self.transition(lambda: setattr(self, "settings", not self.settings))

    def find(self, q):
        self.search.setClearButtonEnabled(bool(q))
        self.terms[self.kind] = q
        self.listing()

    def filter_state(self, i):
        self.states[self.kind] = i
        self.listing()

    def setcat(self, c):
        if self.busy:
            self.chips.select(self.cats[self.kind])
            return
        self.chips.select(c)
        if c != self.cats[self.kind]:
            self.cats[self.kind] = c
            self.listing()

    def categories(self):
        return list(
            dict.fromkeys([*rules[self.kind], *self.opt.get("custom", []), "其他"])
        )

    def render(self, done=None):
        self.quit_btn.setText(tr("退出"))
        self.gear.setText(tr("完成") if self.settings else "⚙")
        self.filters.setVisible(not self.settings)
        self.title.setText(
            tr("设置") if self.settings else (tr("技能"), tr("MCP 服务"))[self.kind]
        )
        self.group_size = sum(i.kind == self.kind for i in self.pool)
        self.total.setText(
            ""
            if self.settings
            else tr("已启用 ") + f"{self.counts[self.kind]} / {self.group_size}"
        )
        self.search.setPlaceholderText(
            (tr("搜索技能、用途或分类"), tr("搜索服务或工具"))[self.kind]
        )
        self.chips.populate(
            list(dict.fromkeys(["全部", "收藏"] + self.categories())),
            self.cats[self.kind],
        )
        self.listing()
        self.resize_body(done=done)

    def more(self):
        m = RoundMenu(self)
        for c in self.categories():
            m.addAction(tr(c), partial(self.setcat, c))
        m.exec_(QCursor.pos())

    def listing(self):
        key = (
            None
            if self.settings
            else (
                self.kind,
                self.terms[self.kind],
                self.cats[self.kind],
                self.states[self.kind],
                tuple(self.opt.get("fav", [])),
                str(self.opt.get("tags", {})),
            )
        )
        if key and self.page_key == key:
            return
        old_pos = self.scroll.verticalScrollBar().value()
        previous = self.scroll.takeWidget()
        if previous is not None:
            previous.hide()
            if self.page_key and self.page_key[0] != self.kind and not self.settings:
                self.pages[self.page_key[0]] = (self.page_key, previous, old_pos)
            else:
                previous.deleteLater()
        self.page_key = key
        if key and self.kind in self.pages:
            cached, page, pos = self.pages.pop(self.kind)
            if cached == key:
                self.scroll.setWidget(page)
                page.show()
                self.scroll.verticalScrollBar().setValue(pos)
                return
            page.deleteLater()
        content = QWidget()
        v = layout(content, False, 0)
        v.setAlignment(Qt.AlignTop)
        if self.settings:
            self.settings_ui(v)
        else:
            fav = self.opt.get("fav", [])
            k = self.kind
            c = self.cats[k]
            q = self.terms[k]
            state = self.states[k]
            items = []
            for i in self.pool:
                if (
                    i.kind != k
                    or state
                    and i.state is not [0, True, False, None][state]
                ):
                    continue
                if (
                    c == "收藏"
                    and i.uid not in fav
                    or c not in ("全部", "收藏")
                    and c not in i.tags(self.opt)
                ):
                    continue
                if (
                    i.matches(q, self.opt)
                    or q.lower()
                    in " ".join(tr(tag) for tag in i.tags(self.opt)).lower()
                ):
                    items.append(i)
            for i in sorted(
                items,
                key=lambda i: (
                    i.uid not in fav,
                    i.name != "skill-agent",
                    i.name.lower(),
                ),
            ):
                self.entry(v, i)
            if not items:
                blank = label(tr("没有符合条件的项目"), "small")
                blank.setAlignment(Qt.AlignCenter)
                blank.setMinimumHeight(66)
                v.addWidget(blank)
        self.scroll.setWidget(content)
        content.show()

    def entry(self, v, i):
        card = QFrame()
        card.setObjectName("entry")
        v.addWidget(card)
        outer = layout(card, False, 0)
        outer.setContentsMargins(2, 7, 4, 7)
        line = QHBoxLayout()
        line.setSpacing(4)
        outer.addLayout(line)
        saved = i.uid in self.opt.get("fav", [])
        star = btn(
            "★" if saved else "☆",
            partial(self.favorite, i),
            "star" if saved else "icon",
            tr("取消收藏") if saved else tr("收藏"),
        )
        star.setFixedWidth(36)
        line.addWidget(star)
        text = QVBoxLayout()
        text.setSpacing(0)
        line.addLayout(text, 1)
        title = btn(i.name, partial(self.use, i), "name", i.name + " · " + i.source)
        title.setText(title.fontMetrics().elidedText(i.name, Qt.ElideMiddle, 305))
        title.setMinimumWidth(0)
        title.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Fixed)
        text.addWidget(title)
        short = label("", "small")
        short.setToolTip(i.brief)
        brief = (
            tr("状态未知 · ")
            if i.state is None
            else tr("未启用 · ")
            if not i.state
            else ""
        ) + (i.detail if wording.language == "en" and i.detail else i.brief)
        short.setText(short.fontMetrics().elidedText(brief, Qt.ElideRight, 317))
        short.setFixedHeight(25)
        short.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Fixed)
        text.addWidget(short)
        detail = QFrame()
        detail.setObjectName("details")
        detail.hide()
        outer.addWidget(detail)

        def expand_detail():
            if not detail.layout():
                self.details(detail, i)
            on = detail.isHidden()
            arrow.mark(on)
            if on:
                detail.setMaximumHeight(0)
                detail.show()
            end = detail.layout().sizeHint().height()
            if detail.layout().hasHeightForWidth():
                end = detail.layout().heightForWidth(max(440, card.width() - 8))

            def finish():
                if on:
                    detail.setMaximumHeight(16777215)
                    self.scroll.ensureWidgetVisible(detail, 0, 4)
                else:
                    detail.hide()

            anim(
                detail,
                lambda x: detail.setMaximumHeight(int(x)),
                0 if on else detail.height(),
                end if on else 0,
                self.ms(180),
                finish,
            )

        arrow = Info(expand_detail)
        line.addWidget(arrow)
        if i.editable:
            line.addWidget(Switch(self, i))
        else:
            status = btn(
                tr("未知")
                if i.state is None
                else tr("已开")
                if i.state
                else tr("已关"),
                expand_detail,
                "quiet",
                tr("由来源管理，点击了解详情"),
            )
            status.setFixedWidth(56)
            line.addWidget(status)
        for widget in (title, card, short):
            widget.setContextMenuPolicy(Qt.CustomContextMenu)
            widget.customContextMenuRequested.connect(lambda pt: self.context(i))

    def details(self, w, i):
        v = layout(w, False, 5, 12)

        def add(s):
            line = label(s, "small")
            line.setWordWrap(True)
            line.setTextInteractionFlags(Qt.TextSelectableByMouse)
            v.addWidget(line)

        add(tr("分类   ") + "  ·  ".join(tr(tag) for tag in i.tags(self.opt)))
        add(tr("来源   ") + tr(i.source) + (tr("  ·  只读") if not i.editable else ""))
        if i.state is None:
            add(tr("仅发现本地文件，当前会话是否可用尚未确认。"))
        if i.kind:
            add(
                tr("连接   ")
                + (
                    tr("配置已关闭")
                    if i.state is False
                    else tr("无法从配置确认实时连接")
                )
            )
            add(tr("配置中的工具   ") + ("、".join(i.tools) or tr("未提供列表")))
        else:
            add(i.detail or i.brief)
            add(tr("示例   $") + i.name + "  " + i.brief[:42])
        row = QHBoxLayout()
        v.addLayout(row)
        row.addWidget(
            btn(
                tr("复制名称") if i.kind else tr("使用技能"),
                partial(self.use, i),
                "selected",
            )
        )
        row.addWidget(btn(tr("修改分类"), partial(self.edit_tags, i)))
        row.addWidget(
            btn(
                tr("打开目录"),
                lambda: QDesktopServices.openUrl(
                    QUrl.fromLocalFile(str(i.path.parent))
                ),
            )
        )
        if i.kind:
            row.itemAt(0).widget().setText(tr("复制名称"))

    def favorite(self, i):
        fav = self.opt.setdefault("fav", [])
        if i.uid in fav:
            fav.remove(i.uid)
        else:
            fav.append(i.uid)
        self.store()
        self.listing()

    def context(self, i):
        m = RoundMenu(self)
        m.addAction(tr("修改分类"), partial(self.edit_tags, i))
        m.addAction(tr("复制名称"), lambda: self.copy(i))
        m.addAction(
            tr("打开目录"),
            lambda: QDesktopServices.openUrl(QUrl.fromLocalFile(str(i.path.parent))),
        )
        m.exec_(QCursor.pos())

    def edit_tags(self, i):
        self.menu = True
        try:
            t, ok = QInputDialog.getText(
                self,
                tr("分类"),
                tr("多个分类用逗号分隔，留空恢复自动分类"),
                text="，".join(i.tags(self.opt)),
            )
            if ok:
                tags = [c.strip()[:16] for c in re.split("[,，、]", t) if c.strip()]
                self.opt.setdefault("tags", {})[i.uid] = tags
                self.opt["custom"] = list(
                    dict.fromkeys(
                        self.opt.get("custom", [])
                        + [c for c in tags if c not in self.categories()]
                    )
                )
                self.store()
                self.render()
        finally:
            self.menu = False

    def copy(self, i):
        QApplication.clipboard().setText(("" if i.kind else "$") + i.name + " ")
        self.note(tr("已复制 ") + i.name)

    def use(self, i):
        self.copy(i)
        if i.kind or not WINDOWS or self.floating:
            return
        if i.state is False:
            self.note(tr("技能未启用，已复制指令"))
            return
        h = anchor[0]
        if not h or not re.fullmatch(r"[\w.:-]+", i.name):
            return
        self.note(tr("已复制指令，正在定位输入框"))
        try:
            win32gui.SetForegroundWindow(h)
        except Exception:
            self.note(tr("已复制指令，请粘贴到输入框"))
            return
        proc = QProcess(self)
        proc.setProgram("powershell.exe")
        proc.setArguments(
            [
                "-NoProfile",
                "-NonInteractive",
                "-WindowStyle",
                "Hidden",
                "-File",
                str(base / "insert.ps1"),
                str(h),
            ]
        )

        def finish(*_):
            if (
                bytes(proc.readAllStandardOutput()).strip() == b"OK"
                and win32gui.GetForegroundWindow() == h
                and QApplication.clipboard().text() == "$" + i.name + " "
                and anchor[0] == h
            ):
                for key, flag in [(17, 0), (86, 0), (86, 2), (17, 2)]:
                    win32api.keybd_event(key, 0, flag, 0)
                self.note(tr("已向输入框粘贴指令，未发送"))
                if self.opened:
                    self.expand()
            else:
                self.note(tr("已复制指令，请粘贴到输入框"))
            proc.deleteLater()

        proc.finished.connect(finish)
        proc.start()

    def settings_ui(self, v):
        title = label(tr("圆球风格 · 点击试戴并预览滚动"), "small")
        position = QHBoxLayout()
        position.addWidget(btn(tr("恢复默认位置"), self.reset_position, "selected"))
        if WINDOWS:
            floating = QCheckBox(tr("独立悬浮 · 切换应用仍显示"))
            floating.setChecked(self.floating)
            floating.toggled.connect(self.set_floating)
            position.addWidget(floating)
        v.addLayout(position)
        v.addWidget(title)
        grid = QGridLayout()
        grid.setSpacing(3)
        tiles = QButtonGroup(title)
        tiles.setExclusive(True)
        for i, key in enumerate(orbs.THEMES):
            tile = orbs.ThemeTile(self, key)
            tiles.addButton(tile)
            grid.addWidget(
                tile, 0 if not i else 1 + (i - 1) // 5, 0 if not i else (i - 1) % 5
            )
        idle = QCheckBox(tr("圆球小动作 · 偶尔滚动或跳跃"))
        idle.setChecked(self.opt.get("idle_motion", False))
        idle.toggled.connect(partial(self.setting, "idle_motion"))
        grid.addWidget(idle, 0, 1, 1, 4)
        v.addLayout(grid)

        for key, name, default in [
            ("internal", tr("显示内置及官方插件"), False),
            ("disabled", tr("显示未启用项目"), True),
            ("motion", tr("过渡动画"), True),
            ("startup", tr("登录时自动运行"), startup.exists()),
        ]:
            if key == "startup" and not WINDOWS:
                continue
            control = QCheckBox(name)
            control.setChecked(
                default if key == "startup" else self.opt.get(key, default)
            )
            control.toggled.connect(partial(self.setting, key))
            v.addWidget(control)
        row = QHBoxLayout()
        v.addLayout(row)
        opacity_label = label(tr("面板透明度"))
        opacity_label.setMinimumWidth(110)
        row.addWidget(opacity_label)
        row.setSpacing(12)
        slider = QSlider(Qt.Horizontal)
        slider.setMinimumHeight(36)
        slider.setRange(75, 100)
        slider.setValue(self.opt.get("alpha", 100))
        slider.valueChanged.connect(lambda n: self.setting("alpha", n))
        row.addWidget(slider)
        v.addWidget(btn(tr("自定义分类"), self.custom, "selected"))
        v.addWidget(
            btn(
                tr("项目目录 · ") + Path(self.opt.get("project", str(project))).name,
                self.directory,
            )
        )
        v.addWidget(btn(tr("重新扫描技能和 MCP"), self.rescan))
        v.addWidget(
            label(tr("右键项目可单独修改分类。来源不明的配置仅供查看。"), "small")
        )

    def setting(self, key, value):
        if key == "startup":
            try:
                if value:
                    lnk = win32com.client.Dispatch("WScript.Shell").CreateShortcut(
                        str(startup)
                    )
                    lnk.TargetPath = str(Path(sys.executable).with_name("pythonw.exe"))
                    lnk.Arguments = '"' + str(base / "manager.py") + '"'
                    lnk.WorkingDirectory = str(base)
                    lnk.Save()
                elif startup.exists():
                    startup.rename(
                        base / "startup-backup.lnk"
                    ) if startup.drive == base.drive else startup.replace(
                        startup.with_suffix(".disabled")
                    )
            except Exception as e:
                self.note(str(e))
            return
        self.opt[key] = value
        self.store()
        self.recount()
        if key == "idle_motion":
            self.stop_idle()
            self.schedule_idle()
        if key == "alpha":
            self.setWindowOpacity(value / 100)

    def custom(self):
        self.menu = True
        try:
            t, ok = QInputDialog.getText(
                self,
                tr("自定义分类"),
                tr("添加分类，用逗号分隔"),
                text="，".join(self.opt.get("custom", [])),
            )
            if ok:
                self.setting(
                    "custom",
                    [x.strip()[:16] for x in re.split("[,，、]", t) if x.strip()],
                )
        finally:
            self.menu = False

    def directory(self):
        self.menu = True
        try:
            d = QFileDialog.getExistingDirectory(
                self,
                tr("选择需要扫描的项目目录"),
                self.opt.get("project", str(project)),
            )
            if d:
                self.setting("project", d)
                self.rescan()
        finally:
            self.menu = False


def main():
    if WINDOWS:
        lock = win32event.CreateMutex(None, False, "Local\\SkillAgentUI1")
        if win32api.GetLastError() == 183:
            return
    else:
        lock = QLockFile(
            str(
                Path(QStandardPaths.writableLocation(QStandardPaths.TempLocation))
                / f"skill-agent-{os.getuid()}.lock"
            )
        )
        if not lock.tryLock(50):
            return
    QApplication.setAttribute(Qt.AA_DisableHighDpiScaling)
    app = QApplication(sys.argv)
    app.setQuitOnLastWindowClosed(False)
    w = Manager()
    w.setup_tray()
    if WINDOWS:
        threading.Thread(target=watch, args=(w.anchor_changed,), daemon=True).start()
    else:
        w.tick()
    try:
        app.exec_()
    finally:
        if helper:
            helper.terminate()


if __name__ == "__main__":

    def errors(*exc):
        with (base / "ui-error.log").open("a", encoding="utf8") as f:
            traceback.print_exception(*exc, file=f)

    sys.excepthook = errors
    main()
