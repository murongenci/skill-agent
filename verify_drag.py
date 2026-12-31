from pathlib import Path
from tempfile import TemporaryDirectory
import socket
from unittest.mock import patch
import inventory as inv
import manager as m
from PyQt5.QtTest import QTest
from PyQt5.QtCore import Qt, QPoint, QEvent
from PyQt5.QtGui import QMouseEvent


def drag(widget, delta):
    start = widget.rect().center()
    end = widget.mapToGlobal(start) + delta
    QTest.mousePress(widget, Qt.LeftButton, pos=start)
    for kind, button, buttons in [
        (QEvent.MouseMove, Qt.NoButton, Qt.LeftButton),
        (QEvent.MouseButtonRelease, Qt.LeftButton, Qt.NoButton),
    ]:
        m.QApplication.sendEvent(
            widget,
            QMouseEvent(
                kind, widget.mapFromGlobal(end), end, button, buttons, Qt.NoModifier
            ),
        )


def make():
    w = m.Manager()
    w.timer.stop()
    w.poll.stop()
    w.theme_timer.stop()
    w.opt.update(motion=False, idle_motion=False)
    w.menu = True
    w.tick()
    QTest.qWait(40)
    return w


app = m.QApplication([])
with (
    TemporaryDirectory() as d,
    patch.object(
        socket.socket, "connect", side_effect=AssertionError("network access")
    ),
):
    root = Path(d)
    m.prefs = root / "settings.json"
    m.project = root
    inv.home = root / ".codex"
    folder = inv.home / "skills" / "sample"
    folder.mkdir(parents=True)
    (folder / "SKILL.md").write_text(
        "---\nname: sample\ndescription: 测试样例\n---", encoding="utf8"
    )
    inv.cfg = m.cfg = inv.home / "config.toml"
    inv.cfg.write_text("[mcp_servers.browser]\nenabled = true\n")
    inv.catalog = root / "list.md"
    m.anchor = (m.win32gui.GetDesktopWindow() if m.WINDOWS else 0, 950, 700)
    w = make()

    def pos():
        return w.dot.mapToGlobal(QPoint(22, 22))

    origin = pos()
    delta = QPoint(-120, -80)
    drag(w.dot, delta)
    assert pos() == origin + delta and w.mini and not w.dragging, (origin, pos())
    w.hide()
    w = make()
    assert pos() == origin + delta
    QTest.mouseClick(w.dot, Qt.LeftButton)
    assert not w.mini
    drag(w.brand, QPoint(50, 40))
    assert pos() == origin + delta + QPoint(50, 40) and not w.opened
    w.choose(0)
    w.search.setText("样例")
    assert w.scroll.widget().findChild(m.Info)
    w.choose(1)
    w.search.setText("browser")
    assert w.scroll.widget().findChild(m.Info)
    w.back()
    w.back()
    w.set_floating(True)
    previous = m.anchor
    m.anchor = (0, 0, 0)
    w.menu = False
    w.tick()
    assert w.isVisible()
    drag(w.dot, QPoint(-4000, -4000))
    assert app.primaryScreen().availableGeometry().contains(pos())
    w.menu = True
    m.anchor = previous
    w.reset_position()
    assert pos() == origin and w.pin is None
    if m.WINDOWS:
        drag(w.dot, QPoint(-150, 12))
        drag(w.dot, QPoint(120, 8))
        assert pos() == origin and w.pin is None and "orb_center" not in w.opt
        m.anchor = (previous[0], 950, 600)
        w.tick()
        assert pos() == origin + QPoint(0, -100)
        drag(w.dot, QPoint(-90, 0))
        assert w.pin is not None
        w.set_floating(True)
        drag(w.dot, QPoint(86, 1))
        assert not w.floating and w.pin is None
        w.hide()
        w = make()
        assert pos() == origin + QPoint(0, -100)
    m.WINDOWS = False
    m.anchor = (0, 0, 0)
    w.hide()
    w = make()
    assert w.isVisible() and w.floating
    w.dot.click()
    w.choose(0)
    w.search.setText("sample")
    assert w.scroll.widget().findChild(m.Info)
    print("PASS drag, persistence, click, offline search, edges, reset and standalone")
