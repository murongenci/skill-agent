from pathlib import Path
from tempfile import TemporaryDirectory
import sys
import inventory
import manager as m
import wording
from PyQt5.QtTest import QTest
from PyQt5.QtCore import QPoint, Qt


def main():
    app = m.QApplication([])
    m.anchor = (m.win32gui.GetDesktopWindow() if m.WINDOWS else 0, 1100, 780)
    with TemporaryDirectory() as tmp:
        root = Path(tmp)
        inventory.home = root / ".codex"
        inventory.home.mkdir()
        inventory.cfg = m.cfg = inventory.home / "config.toml"
        inventory.cfg.write_text(
            "[mcp_servers.browser]\nenabled = true\n", encoding="utf8"
        )
        inventory.catalog = root / "catalog.md"
        m.prefs = root / "prefs.json"
        m.project = root
        for name, brief in [
            ("design-review", "检查页面层级、对比度和间距。"),
            ("debug-helper", "定位代码问题并检查修复结果。"),
            ("interface-kit", "整理 UI 组件与样式。"),
            ("project-notes", "整理项目笔记，生成文档。"),
            ("storyboard", "规划视频分镜与镜头节奏。"),
            ("web-preview", "在浏览器中预览网页。"),
        ]:
            folder = inventory.home / "skills" / name
            folder.mkdir(parents=True)
            (folder / "SKILL.md").write_text(
                f"---\nname: {name}\ndescription: {brief}\n---\n", encoding="utf8"
            )
        wording.language = "zh"
        w = m.Manager()
        w.timer.stop()
        w.poll.stop()
        w.place(0)
        w.show()
        w.opt["motion"] = False
        w.dot.click()
        w.choose(0)
        QTest.qWait(120)
        assert w.counts == [6, 1], w.counts
        w.grab(w.shell.geometry()).save("docs/panel.png")
        menu = m.RoundMenu(w)
        for name in w.categories():
            menu.addAction(name)
        menu.popup(w.mapToGlobal(QPoint(100, 100)))
        QTest.qWait(100)
        menu.grab().save("docs/menu.png")
        menu.close()
        w.opt["motion"] = True
        rail = w.chips
        x = rail.indicator.x()
        rail.buttons[3].click()
        QTest.qWait(70)
        assert x < rail.indicator.x() < rail.buttons[3].x()
        QTest.qWait(250)
        assert rail.indicator.x() == rail.buttons[3].x()
        assert w.cats[0] == "代码"
        w.state.setCurrentIndex(2)
        assert not w.scroll.widget().findChildren(m.Switch)
        w.state.setCurrentIndex(0)
        w.setcat("全部")
        w.scroll.widget().findChild(m.Info).click()
        QTest.qWait(220)
        assert w.scroll.widget().findChild(m.Info).expanded
        w.choose(1)
        QTest.qWait(600)
        assert w.kind == 1
        w.scroll.widget().findChild(m.Switch).click()
        QTest.qWait(300)
        assert w.counts[1] == 0
        wording.language = "en"
        w.recount()
        w.render()
        QTest.qWait(150)
        assert w.title.text() == "MCP servers"
        import orbs

        assert len(orbs.THEMES) == 11 and w.opt.get("orb", "auto") == "auto"
        assert not w.opt.get("idle_motion", False)
        w.opt["motion"] = False
        w.back()
        w.back()
        origin = w.dot.mapToGlobal(m.QPoint())
        w.idle_kind = "sway"
        for t, offset in ((0, 0), (0.22, -12), (0.52, 12), (1, 0)):
            w.idle_step(t)
            assert w.dot.mapToGlobal(m.QPoint()) - origin == QPoint(offset, 0)
        assert abs(w.dot.angle) < 0.001
        print("OK: sample panel, menus, sliding tabs, filters, details, MCP, language")


if __name__ == "__main__":
    main()
