# skill-agent

一个跟随 Codex 桌面输入框的 Windows 浮窗。点开 **Skill** 小圆球，就能分别查看技能和 MCP 服务。独立社区项目，与 OpenAI 没有隶属关系。

## 快速安装

适用于 Windows 10/11 和安装在 WindowsApps 的 Codex 桌面端。请先打开一次 Codex。Skill Agent 是独立浮窗，需要在电脑上运行，不能通过输入 `$skill-agent` 安装。

### 1. AI 自动安装（推荐）

把下面整段复制给能在你电脑上执行命令的 Codex 或其他编程助手。

```text
请帮我在 Windows 上安装并启动 https://github.com/murongenci/skill-agent 。
先检查 Codex 桌面端和 Python 3.12 或 3.11。缺少 Python 时请提示我确认安装。
将仓库下载到我的用户目录下的 skill-agent 文件夹。已有同名目录时先检查，不要覆盖已有文件。
阅读 README.md 和 Start.cmd，使用项目内的 .venv 安装依赖并启动 manager.py。
请确认程序在运行，检查输入框上方是否出现 Skill 圆球。不能看到桌面时请说明验证范围。
告诉我安装位置和下次如何启动。不要更改系统执行策略、技能开关或登录启动设置。
```

### 2. 手动安装（无需 Git）

1. 安装 [Python 3.12](https://www.python.org/downloads/windows/) 或 3.11，安装时勾选 **Add Python to PATH**。已有对应版本可跳过。
2. [下载 skill-agent ZIP](https://github.com/murongenci/skill-agent/archive/refs/heads/main.zip)，解压到有写入权限的文件夹。
3. 打开解压后的文件夹，双击 **Start.cmd**。首次运行需要联网下载依赖，请等安装结束。以后双击同一文件即可启动。

**安装成功的标志**是切回 Codex 的对话页面后，输入框右上方出现 **Skill** 圆球。点击展开管理条。在设置里可自选「登录时自动运行」。

<details>
<summary>可选：使用 Git 和 PowerShell 手动安装</summary>

```powershell
git clone https://github.com/murongenci/skill-agent.git
Set-Location skill-agent
.\Start.cmd
```

</details>

![示例数据下的技能管理面板](docs/panel.png)

## 拖动与后台运行

- 按住小球或管理条左侧的 Skill Agent 标题拖动。松开后记住屏幕位置，单击仍然展开。右键小球、托盘菜单或设置中选「恢复默认位置」，也可在浮窗获得焦点后按 Ctrl+Home。
- Windows 默认跟随 Codex 输入框右上角。拖到原位附近（52 像素内）会自动吸附，松手后退出独立悬浮并恢复跟随，拖出范围即可自由放置。切到其他应用时隐藏，后台保留托盘图标。开启「独立悬浮」可跨应用使用，点击技能名只复制指令。恢复默认位置会退出独立悬浮。
- 技能和 MCP 搜索只匹配本地清单、名称、说明、分类与配置中的工具名，不请求网络服务。首次安装依赖仍需要网络或本地安装包。

## Linux 独立浮窗（实验性）

在带图形界面的 Linux 桌面使用 Python 3.11+，建议 X11。依次运行：

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python manager.py
```

Linux 默认在屏幕右下方独立显示，可拖动和复制技能指令。托盘取决于桌面环境。未提供 Windows 专用的输入框跟随、自动粘贴和登录启动。Wayland 可能限制窗口定位和置顶。尚未在真实 Linux 桌面验证。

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

## 没看到圆球？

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

Skill Agent is a compact, independent Windows overlay for the Codex desktop app. Expand the small Skill button to browse skills and MCP servers separately, search, filter, favorite items and edit supported global switches. The screenshots show synthetic examples. On Windows with Python 3.12 or 3.11 installed, download and extract the ZIP, double-click Start.cmd and return to a Codex conversation. It uses Windows UI Automation to locate the composer. Clicking a skill replaces clipboard contents and may paste its command into the composer without submitting it. Switches edit your global Codex configuration and refresh a local inventory. Configured availability does not indicate actual use or a live MCP connection.

The first orb follows the composer color using a single padding pixel. Ten additional themes are available in Settings. Click a theme to apply it and preview the roll. Random rolls and hops are off by default.
