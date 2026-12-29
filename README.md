# skill-agent

一个跟随 Codex 桌面输入框的 Windows 浮窗。点开 **Skill** 小圆球，就能分别查看技能和 MCP 服务。独立社区项目，与 OpenAI 没有隶属关系。

![示例数据下的技能管理面板](docs/panel.png)

## 圆球外观与动效

打开设置，点击缩略图即可保存外观并预览滚动。第一格「默认 · Codex」使用输入框上边缘的背景色，在亮色和暗色下自动调整文字对比度。另有 10 款独立配色。程序在圆球可见时定期读取输入框内边距的一个像素，不保存屏幕图像。

「圆球小动作」默认关闭。开启后，空闲时每隔 18–42 秒随机滚动或轻跳。球面与文字同步旋转，水平位移按球半径和转角计算，最后回到原位。鼠标靠近或输入框移动时暂停。下图为加快间隔的演示。

![默认款及十种圆球的滚动预览](docs/rolling-orbs.gif)

## 使用

- 点 Skill 或 MCP 切换列表。数字表示配置中启用的数量，不能证明当前对话使用过它们。
- 点击分类时，高亮胶囊会滑到目标。鼠标放在分类栏上滚动可浏览更多分类，也可以点右边的三个点打开[圆角菜单](docs/menu.png)。
- 点击星标收藏，点击圆形信息按钮查看说明。右键修改分类、复制名称或打开目录。
- 点击技能名会覆盖剪贴板并尝试向唯一可见且没有选中文本的 Codex 输入框粘贴指令，不会发送。无法确认焦点时只复制。MCP 名称只复制。
- 在设置中选择项目目录，控制动画、透明度、登录启动以及内置项目的显示。按 Esc 逐级收起，点退出关闭。
- 从桌面端的分享或复制按钮识别简体中文和英文，识别不到时沿用上次识别结果或系统语言。技能原文、自定义分类及部分工具提示保留原语言。

## 安装

需要 Windows 10/11、Python 3.11 或 3.12、Windows PowerShell，以及安装在 WindowsApps 的 Codex 桌面应用。将仓库放在可写目录，在 PowerShell 中运行以下命令。

```powershell
git clone https://github.com/murongenci/skill-agent.git
Set-Location skill-agent
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\pythonw.exe manager.py
```

切回 Codex，打开有输入框的对话。浮窗仅在对应窗口或自身位于前台时显示。若未出现，请检查本机 PowerShell 脚本执行策略和 ui-error.log。桌面应用更新可能改变进程名或 UI Automation 控件结构，导致定位失效。此版本主要适配单个桌面主窗口。

## 配置和限制

程序读取用户目录中的 .codex/skills、.agents/skills、.codex/plugins/cache、.codex/config.toml 和可选的 .codex/startup-skills.md。项目目录默认取程序目录的上一级，可在设置中更改。仅选择你信任的项目。未启用、未知和只读项目会分别标注。未发现配置文件时部分开关不可写。程序不会主动连接 MCP 服务，无法验证服务在线状态。

切换可写开关会修改全局 config.toml、保留上一次备份 config.skill-agent.bak，并更新本地 startup-skills.md 清单。建议在新对话验证。收藏及偏好保存在本地 settings.json。登录启动通过 Windows 启动目录中的快捷方式实现。退出前先在设置中取消登录启动即可移除自启动。项目不包含任何个人设置、技能包或对话规则。

## 测试

在 Windows 桌面会话、仓库根目录中运行以下命令。测试使用临时示例配置，刷新 docs 下的两张示例图。

```powershell
.\.venv\Scripts\python.exe smoke_test.py
```

## English

Skill Agent is a compact, independent Windows overlay for the Codex desktop app. Expand the small Skill button to browse skills and MCP servers separately, search, filter, favorite items and edit supported global switches. The screenshots show synthetic examples. Follow the PowerShell installation steps above and return to a Codex conversation. It uses Windows UI Automation to locate the composer. Clicking a skill replaces clipboard contents and may paste its command into the composer without submitting it. Switches edit your global Codex configuration and refresh a local inventory. Configured availability does not indicate actual use or a live MCP connection.

The first orb follows the composer color using a single padding pixel. Ten additional themes are available in Settings. Click a theme to apply it and preview the roll. Random rolls and hops are off by default.
