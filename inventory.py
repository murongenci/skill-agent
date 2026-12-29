import os, json, re, tomllib, yaml
from pathlib import Path
from dataclasses import dataclass
from functools import lru_cache
from difflib import SequenceMatcher

base = Path(__file__).resolve().parent
home = Path.home() / ".codex"
cfg = home / "config.toml"
catalog = home / "startup-skills.md"
prefs = base / "settings.json"


def load(p, default=None):
    try:
        return json.loads(p.read_text("utf-8-sig"))
    except Exception:
        return default or {}


def save(p, doc):
    temp = p.with_suffix(".new")
    temp.write_text(json.dumps(doc, ensure_ascii=False, indent=2), "utf8")
    os.replace(temp, p)


rules = [
    {
        "3D设计": r"\b3d\b|blender|three\.js|webgl|三维|建模",
        "代码": r"code|coding|debug|git|develop|编程|代码|程序|deploy|开发|测试|安全|部署|playwright|cli-|脚本|调试",
        "UI设计": r"figma|ui-ux|\bui\b|\bux\b|web design|界面|交互|impeccable|awesome-design|design system",
        "通用": r"grilling|brainstorm|goal|skill|learning|writing-plans|systematic|agent|规划|方案|计划|记忆",
        "办公": r"excel|pdf|office|document|notion|obsidian|markdown|sheet|presentation|word|ppt|笔记|文档|表格|pages",
        "多媒体": r"image|video|audio|music|speech|transcribe|pet|图像|音频|视频|录音|图片",
        "自动化": r"playwright|automat|browser|firecrawl|agent|浏览器|自动化|批量|workflow",
    },
    {
        "浏览器": "browser|chrome|playwright|cua_repl",
        "文件管理": "file|drive|storage",
        "开发工具": "git|repl|code|dev|terminal",
        "设计工具": "figma|design|blender",
        "网络服务": "firecrawl|web|search|http|fetch",
    },
]
descs = {
    "firecrawl": "搜索网页，提取内容并整理资料。",
    "awesome-design-md": "为界面设计提供风格参考和设计规范。",
    "hatch-pet": "孵化自定义桌面宠物。",
    "playwright": "自动操作浏览器并检查网页。",
    "node_repl": "运行 JavaScript 代码。",
    "cua_repl": "与桌面应用和浏览器交互。",
    "codex_app": "管理 Codex 对话及桌面功能。",
}


@lru_cache(2048)
def metadata(p, stamp):
    s = p.read_text("utf-8-sig", errors="replace")
    try:
        v = yaml.safe_load(s.split("---", 2)[1]) or {}
    except Exception:
        v = {}
    if not isinstance(v, dict):
        v = {}
    return str(v.get("name") or p.parent.name), " ".join(
        str(v.get("description", "")).split()
    )


@dataclass
class Item:
    name: str
    kind: int
    source: str
    path: Path
    state: object
    builtin: bool
    editable: bool
    brief: str
    detail: str
    tools: tuple = ()

    @property
    def uid(self):
        return str(self.path) + "|" + self.name

    def tags(self, settings):
        text = " ".join([self.name, self.brief, self.detail[:400]]).lower()
        auto = [k for k, rx in rules[self.kind].items() if re.search(rx, text)]
        if self.name == "ui-ux-pro-max":
            auto = ["代码", "UI设计"]
        return settings.get("tags", {}).get(self.uid) or auto or ["其他"]

    def matches(self, q, settings):
        norm = lambda x: re.sub(r"[\s_$.:/-]", "", x.lower())
        text = norm(
            " ".join(
                [
                    self.name,
                    self.source,
                    self.brief,
                    self.detail,
                    *self.tags(settings),
                    *self.tools,
                ]
            )
        )

        def match(w):
            if w in text:
                return True
            if len(w) < 3:
                return False
            name = norm(self.name)
            it = iter(name)
            return (
                all(ch in it for ch in w)
                or SequenceMatcher(None, w, name).ratio() >= 0.72
            )

        return all(match(norm(w)) for w in q.split())


def scan(project):
    conf = tomllib.loads(cfg.read_text("utf-8-sig")) if cfg.exists() else {}
    desc = (
        dict(re.findall(r"^- [*][*](.*?)\*\* — (.*)$", catalog.read_text("utf8"), re.M))
        if catalog.exists()
        else {}
    )
    for k, v in descs.items():
        desc.setdefault(k, v)
    out = []
    seen = set()
    paths = {
        Path(i["path"]).resolve(): i.get("enabled", True)
        for i in conf.get("skills", {}).get("config", [])
        if "path" in i
    }

    def skills(folder, source, internal=False, plugin=False, flag=True):
        if not folder.is_dir():
            return
        for p in folder.rglob("SKILL.md"):
            if not p.is_file() or p.resolve() in seen:
                continue
            seen.add(p.resolve())
            sys = ".system" in p.parts
            name, detail = metadata(p, p.stat().st_mtime_ns)
            if plugin and ":" not in name:
                name = source.split("@")[0] + ":" + name
            state = paths.get(p.resolve(), flag)
            if flag is False:
                state = False
            brief = desc.get(name, detail or "暂无简介").removesuffix("（已关闭）")
            out.append(
                Item(
                    name,
                    0,
                    "系统" if sys else source,
                    p,
                    state,
                    internal or sys,
                    cfg.exists() and not (sys or plugin),
                    brief,
                    detail,
                )
            )

    def servers(doc, path, source, internal=False, plugin=False, flag=True):
        for name, v in doc.items():
            if not isinstance(v, dict):
                continue
            builtin = internal or name == "node_repl"
            tools = v.get("enabled_tools") or list(v.get("tools", {}))
            if not isinstance(tools, list):
                tools = []
            state = False if flag is False or not v.get("enabled", True) else flag
            out.append(
                Item(
                    name,
                    1,
                    source,
                    path,
                    state,
                    builtin,
                    path == cfg and not builtin,
                    descs.get(name, v.get("description", "外接 MCP 服务")),
                    "",
                    tuple(str(t) for t in tools),
                )
            )

    skills(home / "skills", "用户")
    skills(home.parent / ".agents/skills", "用户")
    servers(conf.get("mcp_servers", {}), cfg, "用户")
    if project:
        project = Path(project)
        for directory in [project, *project.parents]:
            for sub in [".agents/skills", ".codex/skills"]:
                skills(directory / sub, "项目 · " + directory.name, flag=None)
            path = directory / ".codex/config.toml"
            if path.exists() and path != cfg:
                try:
                    servers(
                        tomllib.loads(path.read_text("utf-8-sig")).get(
                            "mcp_servers", {}
                        ),
                        path,
                        "项目",
                        flag=None,
                    )
                except ValueError:
                    pass
            if (directory / ".git").exists():
                break
    for pkg in (home / "plugins/cache").glob("*/*"):
        versions = (
            [p for p in pkg.iterdir() if (p / ".codex-plugin/plugin.json").exists()]
            if pkg.is_dir()
            else []
        )
        if not versions:
            continue
        ver = max(versions, key=lambda p: p.stat().st_mtime_ns)
        source = pkg.name + "@" + pkg.parent.name
        internal = pkg.parent.name.startswith("openai-")
        flag = conf.get("plugins", {}).get(source, {}).get("enabled")
        manifest = load(ver / ".codex-plugin/plugin.json")
        skills(ver, source, internal, True, False if flag is False else None)
        path = ver / ".mcp.json"
        spec = manifest.get("mcpServers", {})
        if isinstance(spec, str):
            path = ver / spec
        if path.is_file():
            spec = load(path)
        if isinstance(spec, dict):
            servers(
                spec.get("mcpServers", spec),
                path if path.exists() else ver / ".codex-plugin/plugin.json",
                source,
                internal,
                True,
                False if flag is False else None,
            )
    return out


def toggle(item, on):
    if not item.editable:
        raise ValueError("此来源由 Codex 管理")
    old = cfg.read_bytes()
    src = old.decode("utf-8-sig")
    doc = tomllib.loads(src)
    nl = "\r\n" if "\r\n" in src else "\n"
    if item.kind:
        target = doc["mcp_servers"][item.name]
        header = "[mcp_servers." + item.name + "]"
        index = 0
    else:
        rows = doc.setdefault("skills", {}).setdefault("config", [])
        index = next(
            (
                j
                for j, r in enumerate(rows)
                if "path" in r and Path(r["path"]).resolve() == item.path.resolve()
            ),
            len(rows),
        )
        header = "[[skills.config]]"
        if index == len(rows):
            rows.append({"path": str(item.path)})
            src += (
                nl
                + header
                + nl
                + "path = "
                + json.dumps(str(item.path), ensure_ascii=False)
                + nl
            )
        target = rows[index]
    target["enabled"] = on
    blocks = re.split(r"(?m)(?=^[ \t]*\[)", src)
    ids = [
        j
        for j, block in enumerate(blocks)
        if block and block.splitlines()[0].split("#")[0].strip() == header
    ]
    if index >= len(ids):
        raise ValueError("无法安全定位配置项")
    j = ids[index]
    val = str(on).lower()
    block, count = re.subn(
        r"(?m)^([ \t]*enabled[ \t]*=[ \t]*)(true|false)",
        lambda m: m[1] + val,
        blocks[j],
    )
    if not count:
        block = block.rstrip("\r\n") + nl + "enabled = " + val + nl + nl
    blocks[j] = block
    text = "".join(blocks)
    if tomllib.loads(text) != doc:
        raise ValueError("检测到其他配置变化，已取消写入")
    new = text.encode(
        "utf-8-sig" if old.startswith(bytes.fromhex("efbbbf")) else "utf8"
    )
    if cfg.read_bytes() != old:
        raise RuntimeError("配置已更新，请重试")
    cfg.with_suffix(".skill-agent.bak").write_bytes(old)
    tmp = cfg.with_suffix(".skill-agent.tmp")
    tmp.write_bytes(new)
    os.replace(tmp, cfg)


def snapshot(items):
    lines = [
        "# Skill Agent · 技能经理",
        "",
        "用户目录配置快照。项目、插件和内置项目请在浮窗查看。",
    ]
    for kind in (1, 0):
        group = sorted(
            (
                i
                for i in items
                if i.kind == kind and not i.builtin and i.source == "用户"
            ),
            key=lambda i: i.name,
        )
        lines += [
            "",
            "## "
            + ("MCP" if kind else "Skill")
            + " · "
            + str(sum(i.state is True for i in group)),
            "",
        ]
        lines += [
            "- **" + i.name + "** — " + i.brief + ("" if i.state else "（已关闭）")
            for i in group
        ]
    catalog.write_text("\n".join(lines) + "\n", "utf8")
