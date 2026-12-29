import manager as m
from PyQt5.QtTest import QTest

app = m.QApplication([])
h = m.win32gui.GetDesktopWindow()
m.anchor = (h, 1150, 900)
w = m.Manager()
w.timer.stop()
w.poll.stop()
w.menu = True
w.opt["motion"] = True
w.tick()
QTest.qWait(40)
for target in (715, 900):
    start = w.dot.mapToGlobal(m.QPoint()).y()
    m.anchor = (h, 1150, target)
    w.tick()
    trace = [start]
    for _ in range(27):
        QTest.qWait(10)
        trace.append(w.dot.mapToGlobal(m.QPoint()).y())
    print("distinct positions", len(set(trace)), trace)
    assert len(set(trace)) >= 6
    assert trace[-1] == target - 54
    assert trace == sorted(trace, reverse=start > trace[-1])
m.anchor = (h, 1150, 700)
w.tick()
QTest.qWait(60)
mid = w.dot.mapToGlobal(m.QPoint()).y()
m.anchor = (h, 1150, 855)
w.tick()
assert abs(w.dot.mapToGlobal(m.QPoint()).y() - mid) < 3
QTest.qWait(260)
assert w.dot.mapToGlobal(m.QPoint()).y() == 801
w.opt["motion"] = False
m.anchor = (h, 1150, 900)
w.tick()
assert w.dot.mapToGlobal(m.QPoint()).y() == 846
w.dot.click()
w.choose(0)
QTest.qWait(40)
w.opt["motion"] = True
m.anchor = (h, 1150, 720)
w.tick()
QTest.qWait(65)
assert 708 < w.geometry().bottom() - 1 < 888
QTest.qWait(200)
assert w.geometry().bottom() - 1 == 708
print("PASS follow, reverse, reduced motion, expanded panel")
