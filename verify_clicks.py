import manager as m
from PyQt5.QtTest import QTest
from PyQt5.QtCore import QPoint, Qt

app = m.QApplication([])
m.anchor = (m.win32gui.GetDesktopWindow(), 1100, 820)
w = m.Manager()
w.timer.stop()
w.poll.stop()
w.theme_timer.stop()
w.opt.update(motion=True, idle_motion=False)
w.place(0)
w.show()
QTest.qWait(60)
fixed = w.geometry()
w.rescan = lambda: None
m.scan = lambda *_: []
for cycle in range(5):
    QTest.mouseClick(w.dot, Qt.LeftButton)
    for k in range(45):
        if k in (3, 6, 9):
            w.reveal()
        if k == 23:
            QTest.mouseClick(w.arrow, Qt.LeftButton)
        QTest.qWait(18)
        assert w.geometry() == fixed, (fixed, w.geometry())
        assert w.dot.mapToGlobal(QPoint(0, 0)) == QPoint(1056, 766)
    assert w.mini and w.dot.isVisible() and not w.busy
print("PASS: 5 repeated open/close cycles, stationary native bounds and orb origin")
