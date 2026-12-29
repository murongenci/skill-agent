"""Scalable, locally drawn themes for the Skill button."""

import math
from functools import lru_cache
from PyQt5.QtCore import Qt, QRectF, QPointF, QVariantAnimation
from PyQt5.QtGui import (
    QPainter,
    QColor,
    QFont,
    QPainterPath,
    QPen,
    QPolygonF,
    QLinearGradient,
)
from PyQt5.QtWidgets import QAbstractButton
import wording

# Chinese name, English name, field, type, accent, font
THEMES = {
    "auto": (
        "默认 · Codex",
        "Default",
        "#343647",
        "#fff1dc",
        "#707384",
        "Segoe UI Semibold",
    ),
    "construct": (
        "苏联构成",
        "Constructivist",
        "#1d2022",
        "#ffedcb",
        "#ed432b",
        "Impact",
    ),
    "chapel": ("北欧教堂", "Nordic chapel", "#142d42", "#ffeac2", "#d9b574", "Georgia"),
    "print": (
        "七十年代中国",
        "1970s China",
        "#aa241c",
        "#fff1c3",
        "#ffd36d",
        "Arial Black",
    ),
    "varsity": (
        "新式美国",
        "New Americana",
        "#112949",
        "#fff8df",
        "#ff5849",
        "Georgia",
    ),
    "deco": (
        "鎏金装饰",
        "Art Deco",
        "#102f2d",
        "#ffeac1",
        "#e3b969",
        "Palatino Linotype",
    ),
    "blueprint": ("工程蓝图", "Blueprint", "#174886", "#f5fbff", "#8ad9fc", "Consolas"),
    "waves": ("浮世青海波", "Seigaiha", "#f6e7cc", "#162b48", "#204a69", "Georgia"),
    "bauhaus": ("包豪斯", "Bauhaus", "#f5e9d4", "#15191f", "#16191f", "Arial"),
    "neon": ("霓虹落日", "Synthwave", "#221746", "#fcf4ff", "#ff78d2", "Arial"),
    "porcelain": (
        "青花瓷",
        "Porcelain",
        "#eff6fc",
        "#103772",
        "#20579c",
        "Times New Roman",
    ),
}


def name(key):
    return THEMES[key][int(wording.language == "en")]


def travel(angle, radius):
    """Match horizontal travel to arc length for rolling without slipping."""
    return radius * math.radians(angle)


def tilt(t):
    # Turn left, right, then settle without snapping back.
    keys = [(0, 0), (0.22, -30), (0.52, 30), (0.77, -11), (0.91, 3), (1, 0)]
    for (start, a), (end, b) in zip(keys, keys[1:]):
        if t <= end:
            return a + (b - a) * (
                0.5 - 0.5 * math.cos(math.pi * (t - start) / (end - start))
            )
    return 0


@lru_cache(None)
def letters(key):
    f = QFont(THEMES[key][5])
    f.setPixelSize(96)
    f.setBold(key not in ("auto", "construct"))
    f.setItalic(key in ("varsity", "neon", "waves"))
    path = QPainterPath()
    path.addText(0, 0, f, "Skill")
    return path


def draw(p, key, rect, angle=0, auto=None):
    if key not in THEMES:
        key = "auto"
    _, _, base, ink, accent, _ = THEMES[key]
    if key == "auto" and auto:
        base, ink, accent = auto
    p.save()
    p.setRenderHint(QPainter.Antialiasing)
    p.translate(rect.left(), rect.top())
    p.scale(rect.width() / 100, rect.height() / 100)
    p.translate(50, 50)
    p.rotate(angle)
    p.translate(-50, -50)
    circle = QPainterPath()
    circle.addEllipse(QRectF(1, 1, 98, 98))
    p.setClipPath(circle, Qt.IntersectClip)
    p.fillPath(circle, QColor(base))

    def line(c, w, *coords):
        p.setPen(QPen(QColor(c), w, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
        p.setBrush(Qt.NoBrush)
        p.drawPolyline(QPolygonF([QPointF(*v) for v in coords]))

    def poly(c, *coords):
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(c))
        p.drawPolygon(QPolygonF([QPointF(*v) for v in coords]))

    def disk(c, x, y, r, stroke=0):
        p.setPen(QPen(QColor(c), stroke) if stroke else Qt.NoPen)
        p.setBrush(Qt.NoBrush if stroke else QColor(c))
        p.drawEllipse(QPointF(x, y), r, r)

    def box(c, x, y, w, h):
        p.fillRect(QRectF(x, y, w, h), QColor(c))

    def star(c, x, y, r):
        poly(
            c,
            *[
                (
                    x + math.sin(i * math.pi / 5) * r * (0.43 if i % 2 else 1),
                    y - math.cos(i * math.pi / 5) * r * (0.43 if i % 2 else 1),
                )
                for i in range(10)
            ],
        )

    if key == "construct":
        poly(accent, (0, 0), (100, 0), (0, 41))
        poly(accent, (0, 100), (100, 60), (100, 100))
        disk(ink, 34, 18, 10)
        line(ink, 4, (42, 95), (103, 70))
        line(ink, 2, (60, 95), (98, 79))
        poly(ink, (5, 66), (30, 66), (5, 77))
    elif key == "chapel":
        for side in [0, 1]:
            p.save()
            if side:
                p.translate(0, 100)
                p.scale(1, -1)
            for j, (x, top) in enumerate(
                [(14, 20), (32, 11), (50, 4), (68, 11), (86, 20)]
            ):
                path = QPainterPath(QPointF(x - 7, 34))
                path.lineTo(x - 7, top + 10)
                path.quadTo(x - 7, top + 5, x, top)
                path.quadTo(x + 7, top + 5, x + 7, top + 10)
                path.lineTo(x + 7, 34)
                path.closeSubpath()
                p.fillPath(
                    path,
                    QColor(["#457bb4", "#40a8a7", "#df885a", "#40a8a7", "#457bb4"][j]),
                )
                p.strokePath(path, QPen(QColor(accent), 1.3))
                line(ink, 1, (x, top + 4), (x, 34))
            p.restore()
        disk(accent, 50, 50, 46, 1.6)
    elif key == "print":
        for i in range(24):
            a = i * math.pi / 12
            poly(
                "#e95124",
                (50, 43),
                (50 + 68 * math.cos(a), 43 + 68 * math.sin(a)),
                (50 + 68 * math.cos(a + 0.13), 43 + 68 * math.sin(a + 0.13)),
            )
        disk(accent, 50, 33, 16)
        box(base, 0, 32, 100, 35)
        for i in range(3):
            y = 71 + i * 8
            line(accent, 3, (9, y - 3), (50, y + 3), (91, y - 3))
        star(ink, 50, 82, 8)
    elif key == "varsity":
        disk(ink, 50, 50, 45, 2.6)
        disk(accent, 50, 50, 40, 2)
        for i in [-1, 0, 1]:
            star(ink, 50 + i * 16, 21 + abs(i) * 4, 7 if i == 0 else 4.3)
        for i in range(3):
            box(accent if i != 1 else ink, 24 + 5 * i, 70 + i * 6, 52 - 10 * i, 4)
    elif key == "deco":
        for a in [0, 180]:
            p.save()
            p.translate(50, 50)
            p.rotate(a)
            for x in range(-4, 5):
                line(accent, 1.8, (0, -14), (x * 10, -50))
            line(accent, 2, (-43, -25), (-22, -25), (0, -14), (22, -25), (43, -25))
            p.restore()
        disk(accent, 50, 50, 46, 1.6)
    elif key == "blueprint":
        for i in range(0, 101, 10):
            line("#30659a", 1, (0, i), (100, i))
            line("#30659a", 1, (i, 0), (i, 100))
        disk(accent, 50, 50, 42, 1.6)
        for i in range(32):
            a = i * math.pi / 16
            u, v = math.cos(a), math.sin(a)
            r = 34 if i % 4 == 0 else 40
            line(accent, 1.7, (50 + r * u, 50 + r * v), (50 + 46 * u, 50 + 46 * v))
        line(ink, 2, (43, 24), (57, 24))
        line(ink, 2, (50, 17), (50, 30))
    elif key == "waves":
        disk("#dd5036", 50, 22, 12)
        for row in range(4):
            for x in range(-12 + row % 2 * 12, 124, 24):
                y = 80 + row * 9
                disk(base, x, y, 15)
                for r in [14, 9, 4]:
                    disk(accent, x, y, r, 2.5)
    elif key == "bauhaus":
        disk("#df462e", 28, 14, 19)
        box("#2761a6", 50, 0, 22, 32)
        poly("#f6b32b", (70, 32), (95, 6), (95, 32))
        box(ink, 6, 69, 36, 10)
        disk("#fbbc29", 61, 86, 17)
        poly("#235ba3", (0, 100), (36, 73), (36, 100))
        box("#df462e", 79, 68, 20, 27)
    elif key == "neon":
        grad = QLinearGradient(0, 5, 0, 37)
        grad.setColorAt(0, QColor("#ffcf59"))
        grad.setColorAt(1, QColor("#fc478e"))
        p.setBrush(grad)
        p.setPen(Qt.NoPen)
        p.drawEllipse(QPointF(50, 32), 25, 25)
        for y in (21, 27, 32):
            box(base, 21, y, 58, 2)
        box(base, 0, 35, 100, 31)
        for i in range(-4, 5):
            line("#67b5f8", 1.5, (50 + i * 6, 68), (50 + i * 22, 101))
        for y in (68, 73, 81, 93):
            line(accent, 1.6, (0, y), (100, y))
    elif key == "porcelain":
        disk(accent, 50, 50, 46, 1.6)
        for a in (0, 180):
            p.save()
            p.translate(50, 50)
            p.rotate(a)
            for j in range(-2, 3):
                p.save()
                p.rotate(j * 21)
                p.setBrush(QColor(accent if j % 2 else "#5891c3"))
                p.setPen(Qt.NoPen)
                path = QPainterPath(QPointF(0, -43))
                path.quadTo(10, -33, 0, -25)
                path.quadTo(-10, -33, 0, -43)
                p.drawPath(path)
                p.restore()
            disk(accent, 0, -21, 3)
            p.restore()
    p.setClipping(False)
    disk(accent, 50, 50, 49, 2 if key == "auto" else 1.3)
    p.translate(50, 50)
    text = letters(key)
    bounds = text.boundingRect()
    scale = min((66 if key == "auto" else 68) / bounds.width(), 26 / bounds.height())
    p.scale(scale, scale)
    p.translate(-bounds.center())
    p.fillPath(text, QColor(ink))
    p.restore()


class Orb(QAbstractButton):
    def __init__(self, owner):
        super().__init__(owner)
        self.owner = owner
        self.angle = 0
        self.setAccessibleName("Skill")
        self.setCursor(Qt.PointingHandCursor)
        self.clicked.connect(owner.reveal)

    def paintEvent(self, event):
        p = QPainter(self)
        draw(
            p,
            self.owner.opt.get("orb", "auto"),
            QRectF(self.rect()),
            self.angle,
            self.owner.orb_palette(),
        )
        if self.underMouse() or self.hasFocus():
            p.setRenderHint(QPainter.Antialiasing)
            p.setPen(QPen(QColor("#b6ffffff"), 1.4))
            p.drawEllipse(QRectF(1, 1, 42, 42))


class ThemeTile(QAbstractButton):
    def __init__(self, owner, key):
        super().__init__()
        self.owner = owner
        self.key = key
        self.angle = 0
        self.setAccessibleName(name(key))
        self.setToolTip(name(key))
        self.setCursor(Qt.PointingHandCursor)
        self.setFixedSize(94, 82)
        self.setCheckable(True)
        self.setChecked(owner.opt.get("orb", "auto") == key)
        self.anim = QVariantAnimation(self)
        self.anim.setStartValue(0.0)
        self.anim.setEndValue(1.0)
        self.anim.setDuration(1150)
        self.anim.valueChanged.connect(self.frame)
        self.clicked.connect(self.select)

    def select(self):
        self.owner.opt["orb"] = self.key
        self.owner.store()
        self.owner.dot.update()
        self.anim.stop()
        self.anim.start()

    def frame(self, t):
        self.angle = tilt(t)
        self.update()

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setPen(
            QPen(QColor("#b4c8fc"), 1.4)
            if self.isChecked() or self.hasFocus()
            else Qt.NoPen
        )
        p.setBrush(
            QColor("#494d61" if self.isChecked() or self.underMouse() else "#2c2f3e")
        )
        p.drawRoundedRect(QRectF(1, 1, 92, 80), 14, 14)
        draw(
            p,
            self.key,
            QRectF(24 + travel(self.angle, 23), 7, 46, 46),
            self.angle,
            self.owner.orb_palette(),
        )
        f = QFont("Microsoft YaHei UI")
        f.setPixelSize(12)
        p.setFont(f)
        p.setPen(QColor("#f4f2f0"))
        p.drawText(QRectF(1, 55, 92, 22), Qt.AlignCenter, name(self.key))
