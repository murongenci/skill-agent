from wording import tr
import wording
from PyQt5.QtCore import (
    Qt,
    QRectF,
    QPointF,
    QVariantAnimation,
    QEasingCurve,
    pyqtSignal,
    QPoint,
)
from PyQt5.QtWidgets import QMenu, QPushButton, QWidget, QAbstractButton
from PyQt5.QtGui import QPainter, QPen, QColor, QFont


class RoundMenu(QMenu):
    def __init__(self, parent):
        super().__init__(parent)
        self.setWindowFlags(
            self.windowFlags() | Qt.FramelessWindowHint | Qt.NoDropShadowWindowHint
        )
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setStyleSheet("""
            QMenu{background:#313443;color:#edf0fa;border:1px solid #505365;
                  border-radius:16px;padding:6px;font:15px 'Microsoft YaHei UI'}
            QMenu::item{padding:7px 19px 7px 15px;border-radius:10px;margin:1px;min-width:86px}
            QMenu::item:selected{background:#515568;color:white}
        """)


class Status(QPushButton):
    currentIndexChanged = pyqtSignal(int)

    def __init__(self):
        super().__init__()
        self.names = [tr("全部状态"), "已启用", "未启用", "未知"]
        self.idx = 0
        self.setFixedSize(113, 38)
        self.setCursor(Qt.PointingHandCursor)
        self.setAccessibleName(tr("筛选启用状态"))
        self.clicked.connect(self.popup)

    def setCurrentIndex(self, i):
        if i == self.idx:
            return
        self.idx = i
        self.update()
        self.currentIndexChanged.emit(i)

    def popup(self):
        menu = RoundMenu(self)
        for j, name in enumerate(self.names):
            a = menu.addAction(tr(name))
            a.triggered.connect(lambda _, j=j: self.setCurrentIndex(j))
            if j == self.idx:
                menu.setActiveAction(a)
        menu.exec_(self.mapToGlobal(QPoint(self.width() - menu.sizeHint().width(), 43)))

    def paintEvent(self, e):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setBrush(QColor("#484c60" if self.underMouse() else "#3d4051"))
        p.setPen(QColor("#97a7cf" if self.hasFocus() else "#515568"))
        p.drawRoundedRect(QRectF(0.5, 0.5, 112, 37), 18, 18)
        p.setPen(QPen(QColor("#c6cadd"), 1.5, Qt.SolidLine, Qt.RoundCap))
        for y, x in [(15, 20), (23, 26)]:
            p.drawLine(15, y, 31, y)
            p.drawEllipse(QPointF(x, y), 2.2, 2.2)
        f = QFont("Microsoft YaHei UI")
        f.setPixelSize(14)
        p.setFont(f)
        p.setPen(QColor("#e1e4f0"))
        p.drawText(39, 0, 68, 38, Qt.AlignCenter, tr(self.names[self.idx]))


class Info(QAbstractButton):
    def __init__(self, fn):
        super().__init__()
        self.setFixedSize(38, 44)
        self.setCursor(Qt.PointingHandCursor)
        self.setAccessibleName(tr("详情"))
        self.setToolTip(tr("展开详情"))
        self.clicked.connect(fn)
        self.expanded = False

    def mark(self, on):
        self.expanded = on
        self.setToolTip(tr("收起详情") if on else tr("展开详情"))
        self.update()

    def paintEvent(self, e):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setPen(Qt.NoPen)
        if self.underMouse() or self.hasFocus() or self.expanded:
            p.setBrush(QColor("#505469"))
            p.drawEllipse(QPointF(19, 22), 15, 15)
        p.setPen(
            QPen(
                QColor("#f5f6ff" if self.expanded or self.underMouse() else "#b3b9ce"),
                1.55,
                Qt.SolidLine,
                Qt.RoundCap,
            )
        )
        p.setBrush(Qt.NoBrush)
        p.drawEllipse(QPointF(19, 22), 8.4, 8.4)
        if self.expanded:
            p.drawLine(16, 22, 22, 22)
        else:
            p.drawLine(19, 22, 19, 26)
            p.drawPoint(19, 18)


class Rail(QWidget):
    def __init__(self, owner):
        super().__init__()
        self.owner = owner
        self.setFixedHeight(38)
        self.names = []
        self.buttons = []
        self.pos = 0
        self.indicator = QRectF()
        self.total = 0
        self.active = ""
        self.slide = QVariantAnimation(self)
        self.slide.setEasingCurve(QEasingCurve.OutCubic)
        self.slide.valueChanged.connect(self.step)
        self.more = QPushButton("•••", self)
        self.more.setToolTip(tr("更多分类"))
        self.more.setAccessibleName(tr("更多分类"))
        self.more.clicked.connect(owner.more)
        self.more.setCursor(Qt.PointingHandCursor)
        self.viewport = QWidget(self)
        self.strip = QWidget(self.viewport)
        self.pill = QWidget(self.strip)
        self.pill.setStyleSheet("background:#565a70;border-radius:16px")
        self.pill.setAttribute(Qt.WA_StyledBackground)

    def resizeEvent(self, e):
        self.viewport.setGeometry(0, 0, max(1, self.width() - 44), 38)
        self.more.setGeometry(self.width() - 40, 1, 40, 36)
        if self.names:
            self.select(self.active, False)

    def populate(self, names, current):
        if names != self.names or getattr(self, "lang", None) != wording.language:
            self.lang = wording.language
            self.slide.stop()
            for b in self.buttons:
                b.hide()
                b.deleteLater()
            self.names = names
            self.buttons = []
            x = 0
            for name in names:
                b = QPushButton(tr(name), self.strip)
                b.setCursor(Qt.PointingHandCursor)
                b.setStyleSheet(
                    "QPushButton{background:transparent;color:#cdd1e3;padding:0;font:14px 'Microsoft YaHei UI'} QPushButton:hover,QPushButton:checked{color:#fff} QPushButton:focus{border:1px solid #9faacb;border-radius:16px}"
                )
                b.setCheckable(True)
                b.setAutoExclusive(True)
                b.setFocusPolicy(Qt.TabFocus)
                b.clicked.connect(lambda _, n=name: self.owner.setcat(n))
                width = b.fontMetrics().horizontalAdvance(tr(name)) + 22
                b.setGeometry(x, 3, width, 32)
                x += width + 3
                b.show()
                self.buttons.append(b)
            self.total = x - 3
            self.strip.resize(self.total, 38)
        self.select(current, False)

    def select(self, name, motion=True):
        if name not in self.names:
            return
        self.active = name
        button = self.buttons[self.names.index(name)]
        button.setChecked(True)
        target = QRectF(button.geometry())
        width = self.viewport.width()
        offset = min(
            max(0, self.total - width), max(0, self.pos, target.right() - width)
        )
        offset = min(offset, target.left())
        self.move_to(offset, target, motion)

    def move_to(self, offset, target, motion):
        self.slide.stop()
        self.start = (self.pos, self.indicator)
        self.end = (offset, target)
        duration = self.owner.ms(230) if motion else 0
        if duration:
            self.slide.setDuration(duration)
            self.slide.setStartValue(0.0)
            self.slide.setEndValue(1.0)
            self.slide.start()
        else:
            self.step(1.0)

    def step(self, t):
        a, r = self.start
        b, s = self.end
        self.pos = round(a + (b - a) * t)
        self.indicator = QRectF(
            r.x() + (s.x() - r.x()) * t, 3, r.width() + (s.width() - r.width()) * t, 32
        )
        self.pill.setGeometry(self.indicator.toRect())
        self.strip.move(-self.pos, 0)

    def wheelEvent(self, e):
        d = e.angleDelta().x() or e.angleDelta().y()
        if d:
            self.move_to(
                max(0, min(self.total - self.viewport.width(), self.pos - d)),
                QRectF(self.buttons[self.names.index(self.active)].geometry()),
                True,
            )
            e.accept()
