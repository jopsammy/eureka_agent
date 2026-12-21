#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
purify_scan.py — 锚点净化：机械化量测 + 互打扫描 + 档位初判

用途
----
替代「徒手量测 + 凭印象判档」。一条命令产出：
  (1) 硬指标（可机械测定，可信）：字节数 S / 行数 / 最长单行 L_max（含行号与片段）/ 哈希 / VCS 可用性 V
  (2) 启发式估算（低置信，须结合证据人工复核）：历史层占比 R̂ / 不可改区占比 F̂
  (3) 互打扫描：同原子跨锚点状态极性矛盾（cross-anchor）+ 单文件不同行极性对立（self-contradiction）
  (4) 锚点族归类（经典族特征 + 未归类候选 → 提示私有族可能）
  (5) 档位初判（MUST / SHOULD / MAYBE / SKIP）— 仅为初判，最终以人判为准

**闸门顺序（v4，结构性，非数值）**：
  量测 → **锚点资格闸门**（`eligibility()`）→ 互打扫描 → 档位初判。
  只有 `eligibility == "anchor"` 的文件进入四档；资产 / 模板 / 归档副本 / 永久排除 / 未归类
  单列为「非锚点」，档位记 `N/A`。**族归类（glob）不等于锚点资格**。

**v4 关键变更——由「排除法 + 兜底 anchor」反转为「正向资格法」**：锚点须**归属某个任务单元**，
  三选一：① `--root` **直属层**的 md（全局入口）；② `<root>/.eureka/specs/` **之下**的 md
  （锚点地带：spec 三件套**整体** + 同目录 note/缝接表/拓扑，按位置收、不依赖命名）；
  ③ `.eureka/` 下 note 族**且**含接续断面标记（挂载 note）。未命中者 → `unclassified`，
  不进四档、单列可见（不静默丢弃）。**L3 否决优先**：`CLAUDE.md`（永久排除，人类裁决 2026-09-13）·
  `/archive/` 归档副本 · 资产/产物路径 · 文件名含 template/模板 · 状态图例 + 未填 ⬜ 且无断面标记 ·
  族 kind（asset/misc）。为什么反转：v3 兜底使旧版文档区留痕 95.9%、归档区 95.3%
  被收编为锚点（1015/1308）。**闸门不含计数阈值**（人类原则：不固化具体数值），
  **也不引入命名合规判据**（文件名叫什么不构成锚点资格）。

**本脚本不覆盖（勿误以为已做）**：
  - 跨文件重复度 D̂ —— **本脚本不测 D，且 D 不得跨工程比对**。同一脚手架被部署 N 次（N 份逐字相同）
    不是「重复度问题」；只有**同一事实在同工程内、由同一写者多处各自维护**才构成 D 问题。
    若确需 D，按唯一串 Grep 自写，并先确认「同源同写者」前提。
  - 路由可达性校验 —— 由同目录配套器械 `verify_routing.py` 覆盖。
另注意：**本脚本产物（`--md`/`--json`）勿落在被扫描目录内**——其路径清单含 `archive/…md` 文本，
会被 `verify_routing.py` 当成链接而污染可达性计数（本轮实测踩过：44 vs 真实 29）。

设计原则
--------
- 口径唯一：字节数一律 len(open(p,'rb').read())；字符数一律 len(str)。
  （教训：不同工具口径差异可达 2.3 倍，导致体量对账表失真。）
- 诚实降级：启发式一律带 `_hat` 后缀与置信标注；硬指标与估算分开输出，禁止混同。
- 族可扩展：经典族模式内置；私有族通过 --families 注入，或由脚本报「未归类候选」交人确认。
- 档位初判口径与 SKILL §三 对齐：命中 cross-anchor 直接 MUST；命中 self-contradiction 时**不得判 SKIP**（至少 MAYBE）；`L_max ≥ 1500` 判 SHOULD 并附「若该行承载现状声明则升 MUST」提示（脚本无法判断语义，故不代判）。

用法
----
  python purify_scan.py --root <dir> [--root <dir> ...] [--json out.json] [--md out.md]
  python purify_scan.py --root d:/proj --families fam.json
  python purify_scan.py --root d:/proj --config cfg.json      # 覆盖素材标记/历史词表/区间护栏
  python purify_scan.py --root d:/proj --include-archive      # 恢复扫描 archive/（默认剪枝）

fam.json 形如（**glob 必须是数组**，字符串会逐字符迭代导致静默归为 unclassified）：
  {"families": [{"name": "roadmap", "glob": ["**/ROADMAP.md"], "kind": "anchor", "note": "私有族"}]}

cfg.json 形如（全部键可选；**项目专有词只写在这里，不写进技能本体**）：
  {"asset_path_markers": ["/skills/", "核文件/"],
   "hist_head_terms": "(归档|历史|...)", "hist_strong_head_terms": "(归档|更新日志|...)",
   "hist_line_terms": "(已归档|~~)", "obj_range_span_max": 50}

退出码：0 = 正常；1 = 参数/路径错误。

程序化捕获注意：**本脚本不覆盖** stdout/stderr 的编码，只放宽 `errors="replace"`。
为什么不强写 UTF-8：stdout 走管道 / 重定向时，字节由**下游**按本机 ANSI 代码页解码
（中文 Windows = GBK），强写 UTF-8 字节会被按 GBK 解码 → 中文乱码（实测 `重叠` → `閲嶅彔`）。
保留原生编码则两路各自正确：直连控制台走 `WriteConsoleW`（Unicode 无损）；管道写本机
ANSI 字节，下游按同一代码页解码。为此控制台文本另守一条纪律——**只用 GBK 可编码字符**
（`R~` / `F~` 等 ASCII 记号），故 `errors="replace"` 的降级实际不会触发；精确记号
`R̂` / `F̂` 只出现在 UTF-8 的 `--json` / `--md` 产物中。
故 subprocess 调用方**不要**显式指定 `encoding="utf-8"`——两侧同取
`locale.getpreferredencoding(False)` 才一致。

控制台版式：三层视觉语言——`=` 重线（横幅 / 结论）→ `-` 轻线 + 空行（分节）→ 5 空格缩进
（数据行）/ `note:`（说明行）。分节编号**固定**，空节显式标 `0 项（跳过）`，故编号不跳号。
颜色**默认关**：仅当环境变量 `AP_COLOR` ∈ {1,on,yes,true} **且** `sys.stdout.isatty()` 时启用，
且只着「结论状态词」。管道 / 捕获路径 `isatty()=False` → 不出现任何 ANSI 转义，
机器可解析输出保持干净。
"""

import argparse
import hashlib
import json
import os
import re
import subprocess
import sys

def _setup_console():
    """控制台编码策略：**不覆盖**编码，只放宽 errors（详见模块 docstring）。

    直连控制台走 WriteConsoleW（Unicode 无损）；管道 / 重定向写本机 ANSI 字节、由下游按
    同一代码页解码 → 两路皆正确。`errors="replace"` 仅作「原编码不可表示字符」的兜底，
    因控制台文本已守「只用 GBK 可编码字符」纪律，实际不会触发。
    """
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(errors="replace")
        except Exception:
            pass


_setup_console()

# ------------------------------------------------ 颜色（默认关；管道 / 捕获路径零污染）
C_OK = C_WARN = C_ERR = C_OFF = ""


def _init_color():
    """克制性着色：`AP_COLOR` 取真值 **且** stdout 为 tty 才启用；任一不满足即整体关闭。

    默认关的理由：① 管道 / 捕获路径 isatty()=False，agent 侧不应看到 ANSI 转义；
    ② Windows 下 Python 走 WriteConsoleW，VT 序列是否被解释取决于宿主，未解释时会打出
    `←[31m` 字面量（新的乱码源）。故不进默认路径，失败静默降级为零副作用。
    """
    global C_OK, C_WARN, C_ERR, C_OFF
    if os.environ.get("AP_COLOR", "").strip().lower() not in ("1", "on", "yes", "true"):
        return
    try:
        if not sys.stdout.isatty():
            return
    except Exception:
        return
    C_OK, C_WARN, C_ERR, C_OFF = "\033[32m", "\033[33m", "\033[31m", "\033[0m"


_init_color()

# ---------------------------------------------------------------- 族特征（经典族）

CLASSIC_FAMILIES = [
    # (族名, glob 模式, 资产大类, 说明)
    ("note",        ["**/current-note.md", "**/*note*.md"],                    "anchor", "状态交接类（七字段）"),
    ("spec-triple", ["**/spec.md", "**/tasks.md", "**/checklist.md"],          "anchor", "任务级三件套"),
    # CLAUDE.md 已按人类裁决（2026-09-13）**永久排除**——glob 摘除 + eligibility() L3 双保险
    ("entry",       ["**/README.md", "**/AGENTS.md"],                          "anchor", "入口锚点（人类向/AI向）"),
    ("structural",  ["**/*缝接表*.md", "**/*拓扑*.md",
                     "**/*seam*.md", "**/*topology*.md"],                      "anchor", "结构性锚点（默认 SKIP 候选）"),
    ("debug",       ["**/debug-*.md", "**/*debug*.md"],                        "misc",   "调试存档"),
    ("skill",       ["**/SKILL.md", "**/skill-canvas.md", "**/HISTORY.md"],    "asset",  "能力资产（非锚点）"),
]

# 状态极性词（用于互打扫描）
# 状态极性：见下方 POLARITY_CLOSED_RE / POLARITY_OPEN_RE（用正则以兼容副词插入）

STATUS_LINE_RE = re.compile(
    r"(spec\s*状态|规格状态|交接状态|当前状态|阶段状态|^\s*[-*>]*\s*状态\s*[:：]|^\s*status\s*[:：])",
    re.I,
)
# 极性用正则而非字面词：兼容「已正式闭合」「已完成」等副词插入形态
POLARITY_CLOSED_RE = re.compile(r"已(?:正式|经|全部|据)?(?:闭合|完成|冻结|批准|交付|吸收|转籍|归档|就位)")
POLARITY_OPEN_RE = re.compile(r"(未(?:正式|完全)?(?:闭合|开始|完成|启动)|进行中|草稿|待(?:审查|填充|启动|人类|回填))")

# ---------------- F-C：per-object 极性识别（对象键模型）----------------
# 识别面：①表格行 ②项目符号行 ③复选框行（+ 原 ④状态声明行）。
# 判据：**仅同一对象键**被同时断言为「闭合」与「开放」（跨形态/跨行）→ 疑似自相矛盾。
# **不同对象**的一闭合一开放 = 健康（如 `- [x] Phase 0` 与 `| Phase 5 | 未开始 |`）→ 不得报。
# 对象键族：Task N / Phase N / 步骤 N / Step N / 里程碑 N / REQ-NN（大小写不敏感，
# 分隔可含空格 / `-` / `_` / `#`）。
OBJ_KEY_RE = re.compile(
    r"(?<![A-Za-z0-9_\-])(task|phase|步骤|step|里程碑|req)[\s\-_#]*(\d+)", re.I)
# 区间连接符：`Task 1~10` / `Task 1-10` / `Task 1–10` / `Task 1 到 10`
OBJ_RANGE_RE = re.compile(r"^\s*(?:[~～\-–—]|到|至)\s*(\d+)")
DEFAULT_OBJ_RANGE_SPAN_MAX = 50  # 区间护栏默认值（可经 --config 覆盖，见 apply_config）
OBJ_RANGE_SPAN_MAX = DEFAULT_OBJ_RANGE_SPAN_MAX
OBJ_BULLET_RE = re.compile(r"^[-*+]\s+|^\d+[.、]\s+")
# 标签式开头（`未闭合：Task 8、Task 9 …`）。
# 词汇源**直接复用** POLARITY_CLOSED_RE / POLARITY_OPEN_RE 的 pattern，不新增也不改动极性词表。
OBJ_LABEL_RE = re.compile(
    r"^[*_`>\s]*(?:\S{0,4})?(?P<pol>"
    + POLARITY_CLOSED_RE.pattern + r"|" + POLARITY_OPEN_RE.pattern
    + r")[*_`\s]*[:：]")

# 历史层区块标题词（**宽**词表）。F-F / R10：三个历史词表均为「默认 pattern + 编译」形态，
# 可经 `--config` 覆盖（换项目改词表不必改技能本体）。
DEFAULT_HIST_HEAD_PATTERN = (
    r"(归档|历史|断面|已闭合|已被取代|旧|变更记录|修订记录|更新日志|更新记录|版本历史|版本记录|"
    r"CHANGELOG|历史审查|archive|history|路由表)")
HIST_HEAD_RE = re.compile(DEFAULT_HIST_HEAD_PATTERN, re.I)
# **强**历史层标题（供闸门 A 用）：要求语义明确指向「历史沉积物」，
# 排除「查看历史记录」这类**使用说明**型标题（实测：`### 10.5 查看历史记录` 被 HIST_HEAD_RE 误命中，
# 使一个纯说明文档被算出"存在历史层证据"→ 落 MAYBE 假阳性）
# 注：`路由表` 属**宽词**（spec R6 Scenario「必守阴性对照 B」明列 `历史`/`旧`/`路由表` 为宽词、
# 不得继承），故只保留在 HIST_HEAD_RE（宽词仅计其自身块），**不再进入**本强词表。
# 「更新日志」族（更新日志/更新记录/版本历史/版本记录）补入两个词表：changelog 型历史沉积物。
DEFAULT_HIST_STRONG_HEAD_PATTERN = (
    r"(归档|已归档|历史断面|历史审查|变更记录|修订记录|更新日志|更新记录|版本历史|版本记录|"
    r"CHANGELOG|历史存档|archive|history|"
    r"旧七字段|旧版|已被取代|已闭合记录)")
HIST_STRONG_HEAD_RE = re.compile(DEFAULT_HIST_STRONG_HEAD_PATTERN, re.I)
# 行级历史标记（补区块标题的盲区：归档路由行、删除线、快照行）
DEFAULT_HIST_LINE_PATTERN = r"(已归档|历史断面|归档路由|~~|旧七字段|快照)"
HIST_LINE_RE = re.compile(DEFAULT_HIST_LINE_PATTERN)
# 「口径更正登记」类引文：内含旧表述，必须排除，否则被误判为真矛盾
REDACT_RE = re.compile(r"(口径更正|原表述|原文为|矛盾登记|原文保留|旧表述)")
# 同原子 basename 的**结构识别**（不再硬编码单一名字）：
# spec / tasks / checklist 精确名；note 类按 `*note*.md` 家族识别（current-note / xx-current-note / xx-note）。
# 注：模板与生成回执（如 `xxx-note-template.md`）也命中本式，
# 但它们已由 eligibility() 闸门拦下，不进入互打比对。
ATOM_BASENAME_RE = re.compile(r"^(?:spec|tasks|checklist)\.md$|.*note.*\.md$", re.I)
# note 类子集：只有它的「任务契约」声明才代表原子身份（spec/tasks/checklist 的引用属依赖）
NOTE_BASENAME_RE = re.compile(r".*note.*\.md$", re.I)

# ---------------- 锚点资格闸门（结构信号；族归类 ≠ 锚点资格） ----------------
# 资产 / 产物路径特征。**默认值仅含通用词**——项目专有词（如 `核文件/`、`/frozen-examples/`）
# 不得固化进技能本体（F-F / R10），换工程时经 `--config` 注入即可覆盖。
DEFAULT_ASSET_PATH_MARKERS = (
    "/skills/", "/rules/", "/templates/", "/workspace/outputs/",
)
ASSET_PATH_MARKERS = DEFAULT_ASSET_PATH_MARKERS
# 永久排除名单（人类裁决 2026-09-13）：不属本范式锚点，**任何配置不得豁免**。
# 与族归类双保险：entry 族 glob 已摘除 CLAUDE.md，此处再按文件名硬拦。
EXCLUDED_NAMES = ("claude.md",)
# 锚点地带（相对 --root）：其下 .md 视为任务单元锚点——
# 覆盖 spec 三件套**整体**，以及同目录的 note / 缝接表 / 拓扑（按位置收，不依赖命名）。
DEFAULT_ANCHOR_ZONE_DIRS = (".eureka/specs",)
ANCHOR_ZONE_DIRS = DEFAULT_ANCHOR_ZONE_DIRS
# 模板件文件名特征
TEMPLATE_NAME_RE = re.compile(r"(template|模板)", re.I)
# 生成回执特征：状态图例行（人工维护的锚点不会有「图例」行）
STATUS_LEGEND_RE = re.compile(r"(状态图例|Status Legend|状态[:：]\s*[⬜🔄✅⚠️❌])")
# 接续落点结构标记（判断「是否会被读来恢复做到哪」）
LANDING_MARK_RE = re.compile(
    r"(做到哪|接续入口|交接状态|当前步骤|七字段|四字段|未闭合项|##\s*当前状态)", re.I
)
# 落点自称「未开始 / 未闭合」的结构标记 —— **仅供 NEEDS_DISK_CHECK 展示**，
# 不参与档位判定、不参与互打极性比对（故与 POLARITY_* 正则**彼此独立**，避免口径污染）。
UNCLOSED_MARK_RE = re.compile(
    r"(未(?:正式|完全)?(?:开始|启动|完成|闭合)|进行中|阻塞|待办|WIP|TODO|待人类)", re.I
)
UNCLOSED_ITEM_CAP = 12          # 展示上限（超出只计数，不截断为「无」）
# 契约声明：锚点里写出的 `.eureka/specs/<name>` → 用于跨目录并入同一原子组
CONTRACT_REF_RE = re.compile(r"\.eureka[/\\]specs[/\\]([^\s`/\\\)\]，。；;:：]+)")
# **声明性行**标记：只有出现在这类行上的契约引用才算「原子身份」；
# 正文里顺带提到的其它任务 spec 路径属交叉引用，不得据此合并原子（否则串成巨型原子组）
CONTRACT_DECL_RE = re.compile(r"(任务契约|本任务|本\s*note|契约声明|对应契约)", re.I)
# 不可改区区块标题词 / 行内标记
FROZEN_HEAD_RE = re.compile(
    r"(冻结|不重新裁决|人类裁决|台账|执行台账|裁决原文|防漂移|证据源|判据)", re.I
)
FROZEN_LINE_RE = re.compile(r"(@version|不重新裁决|冻结|人类裁决|原文保真)")

HEAD_RE = re.compile(r"^(#{1,6})\s+(.*)$")
CHECKBOX_RE = re.compile(r"^\s*[-*]\s*\[([ xX])\]")


# ---------------------------------------------------------------- 基础量测

def _norm_path(p):
    """路径归一：反斜杠→正斜杠、去尾斜杠（跨平台比对用）。"""
    return p.replace("\\", "/").rstrip("/")


def _norm_dir(path):
    """取路径的目录部分并归一——供原子键比对，跨平台稳定。"""
    return _norm_path(os.path.dirname(path))


def read_text(path):
    with open(path, "rb") as f:
        raw = f.read()
    try:
        text = raw.decode("utf-8")
        enc = "utf-8"
    except UnicodeDecodeError:
        text = raw.decode("utf-8", errors="replace")
        enc = "utf-8(replace)"
    return raw, text, enc


def measure(path):
    """硬指标：S / lines / L_max / 哈希 / 编码。"""
    raw, text, enc = read_text(path)
    lines = text.split("\n")
    lmax, lmax_no, lmax_txt = 0, 0, ""
    for i, ln in enumerate(lines, 1):
        if len(ln) > lmax:
            lmax, lmax_no, lmax_txt = len(ln), i, ln
    return {
        "path": path.replace("\\", "/"),
        "bytes": len(raw),
        "lines": len(lines),
        "lmax": lmax,
        "lmax_no": lmax_no,
        "lmax_snippet": lmax_txt[:80],
        "sha256_12": hashlib.sha256(raw).hexdigest()[:12],
        "encoding": enc,
    }


def detect_vcs(root):
    try:
        r = subprocess.run(["git", "rev-parse", "--is-inside-work-tree"],
                           cwd=root, capture_output=True, text=True, timeout=10, creationflags=(0x08000000 if os.name == "nt" else 0))
        return 1 if r.returncode == 0 and "true" in r.stdout else 0
    except Exception:
        return 0


# ---------------------------------------------------------------- 启发式估算

def _blocks(text):
    """按标题切块，返回 [(level, title, body_chars, ancestors)]。

    `body_chars` 仍是「本级标题与下一标题之间」的直接正文（平铺切块不变）；
    新增 `ancestors` = 该块的全部祖先标题（自根到父，按层级顺序）。
    用途：层级聚合 —— 某块若其**任一祖先**命中**强历史词**，则其整棵子树的
    字符计入历史层（此前平铺切块使整棵历史子树只算到标题那一行）。
    """
    lines = text.split("\n")
    out, buf = [], []
    stack = []                                  # 自根到当前块的标题链（含当前块）
    cur_level, cur_title = 0, "<head>"
    for ln in lines:
        m = HEAD_RE.match(ln)
        if m:
            out.append((cur_level, cur_title, len("\n".join(buf)),
                        tuple(t for _l, t in stack[:-1])))
            lv, title = len(m.group(1)), m.group(2)
            while stack and stack[-1][0] >= lv:
                stack.pop()
            stack.append((lv, title))
            cur_level, cur_title = lv, title
            buf = []
        else:
            buf.append(ln)
    out.append((cur_level, cur_title, len("\n".join(buf)),
                tuple(t for _l, t in stack[:-1])))
    return out


def _body_blocks(text):
    """按标题切块，返回 [(level, title, body_text, ancestors)]（供「已完成区块」判定用）。

    与 `_blocks` 同一层级聚合口径：`ancestors` 为该块的全部祖先标题，
    使「已完成区块」状态可继承至整棵子树（此前平铺切块下，父级已完成块
    的子标题正文不会被计入）。
    """
    lines = text.split("\n")
    out, buf = [], []
    stack = []                                  # 自根到当前块的标题链（含当前块）
    cur_level, cur_title = 0, "<head>"
    for ln in lines:
        m = HEAD_RE.match(ln)
        if m:
            out.append((cur_level, cur_title, "\n".join(buf),
                        tuple(t for _l, t in stack[:-1])))
            lv, title = len(m.group(1)), m.group(2)
            while stack and stack[-1][0] >= lv:
                stack.pop()
            stack.append((lv, title))
            cur_level, cur_title = lv, title
            buf = []
        else:
            buf.append(ln)
    out.append((cur_level, cur_title, "\n".join(buf),
                tuple(t for _l, t in stack[:-1])))
    return out


# 否定语境标记：命中则视为「提及」而非「声明」，不计极性
# （教训：否定语境命中关键字——本项目历史上也出现过同类缺陷）
NEG_MARKERS = ["不得", "不应", "不能", "不是", "禁止", "勿", "据此", "误认", "假", "并非", "并无"]


def _first_pol(regex, line):
    """返回行内首个**未被否定**的极性匹配（否定语境跳过）。"""
    start = 0
    while True:
        m = regex.search(line, start)
        if not m:
            return None
        if not any(mk in line[max(0, m.start() - 16):m.start()] for mk in NEG_MARKERS):
            return m
        start = m.end()


def _status_lines(text):
    """**声明形态**的状态行 → [(行号, 文本)]。
    只认声明（`spec 状态：`/`交接状态：`/行首 `状态：`），
    排除：①「口径更正登记」类引文行；②描述/引用他物状态的普通行
    （教训：把「文件中状态为未闭合」这类测试用例描述当成锚点自身声明）。"""
    out = []
    for i, ln in enumerate(text.split("\n"), 1):
        if REDACT_RE.search(ln):
            continue
        if STATUS_LINE_RE.search(ln):
            out.append((i, ln.strip()))
    return out


def _polarity_lines(text):
    """按**行**判定极性，返回 (closed_line_nos, open_line_nos)。
    只看**声明值**（`状态：<值>` 的首分句），不看整行——因为整行常含
    ①删除线里的旧表述（`~~…待人类批准~~`）、②括号旁注（`已批准（…进行中…）`）、
    ③描述他物状态（`检查文件中状态为未闭合`）。这三类都会造成误判。
    行内混述不计入任一集合；只有**不同行**给出对立极性才算疑似矛盾。"""
    cl, op = set(), set()
    for i, ln in _status_lines(text):
        v = _decl_value(ln)
        if v is None:
            continue
        mc = _first_pol(POLARITY_CLOSED_RE, v)
        mo = _first_pol(POLARITY_OPEN_RE, v)
        if mc and not mo:
            cl.add(i)
        elif mo and not mc:
            op.add(i)
    return cl, op


# 状态声明：捕获「状态：<值>」的值部分
_DECL_VALUE_RE = re.compile(
    r"(?:spec\s*状态|规格状态|交接状态|当前状态|阶段状态|状态|status)\s*[:：]\s*(.+)$", re.I
)


def _decl_value(line):
    """取状态声明的**值首分句**；剥离删除线（= 已作废表述）。无声明则 None。"""
    m = _DECL_VALUE_RE.search(line)
    if not m:
        return None
    v = re.sub(r"~~.*?~~", " ", m.group(1))        # 删除线 = 历史/作废，不计
    v = re.split(r"[；;。—]|\(|（", v)[0]           # 只取首分句（旁注在括号内）
    return v.strip()


def estimate_R_f(text, total_chars):
    """R̂ 历史层占比 / F̂ 不可改区占比（启发式）。
    口径：分子分母**统一用字符数**（教训：混用字节/字符会让比值失真到 0）。
    历史层三路判定：①区块标题命中历史词；②行级历史标记；③「已完成区块」
    （区块内复选框 ≥4 且勾选比 ≥0.6 —— 成片勾完的任务行 = 已闭合施工叙事）。
    置信：**低**——R̂ 仅供参考，必须结合 R_blocks 证据人工复核后修正。
    """
    r_chars = f_chars = 0
    r_blocks, f_blocks = [], []
    r_head_blocks = []          # 仅「强历史标题」的区块 = 结构性历史层证据（供闸门 A 用）
    for _lv, title, n, anc in _blocks(text):
        # 强历史标题即结构性历史层证据，**与自身正文是否为空无关**：
        # 此前 `n<=0` 提前 continue 会让「## 更新日志 / ## 变更记录」这类紧邻子标题的
        # 空体强标题漏记 → 闸门 A 误判「无历史层证据」而 SKIP（fail-open）。
        if HIST_STRONG_HEAD_RE.search(title):
            r_head_blocks.append(title[:40])
        if n <= 0:
            continue
        # 层级聚合：自身命中历史词（宽/强）**或任一祖先命中强历史词** → 计入
        # （宽词不继承：仅计其自身块）
        inherited = any(HIST_STRONG_HEAD_RE.search(a) for a in anc)
        if HIST_HEAD_RE.search(title):
            r_chars += n
            r_blocks.append(title[:40])
        elif inherited:
            r_chars += n
            r_blocks.append("(继承历史层) " + title[:30])
        if FROZEN_HEAD_RE.search(title):
            f_chars += n
            f_blocks.append(title[:40])
    lines = text.split("\n")
    # 路②：行级历史标记（归档路由行 / 删除线 / 快照行）
    r_chars += sum(len(ln) for ln in lines if HIST_LINE_RE.search(ln))
    # 路③：已完成区块（层级聚合：「已完成区块」状态继承至整棵子树）
    _stack = []                 # [(level, completed)] 当前块的祖先状态链（与 _blocks 同口径）
    for lv, title, body, _anc in _body_blocks(text):
        while _stack and _stack[-1][0] >= lv:
            _stack.pop()
        inherited_done = any(done for _l, done in _stack)
        own_done = False
        if body:
            ck = [m.group(1).lower() for m in (CHECKBOX_RE.match(x) for x in body.split("\n")) if m]
            own_done = len(ck) >= 4 and sum(1 for c in ck if c == "x") / len(ck) >= 0.6
        if lv > 0:              # 伪块 <head>（level 0）不入祖先链（与 _blocks 保持一致）
            _stack.append((lv, own_done))
        if body and (own_done or inherited_done):
            r_chars += len(body)
            if own_done:
                r_blocks.append("(已完成区块) " + title[:30])
    # F：行内标记（@version / 冻结 / 人类裁决 / 原文保真）
    f_chars += sum(len(ln) for ln in lines if FROZEN_LINE_RE.search(ln))
    denom = max(total_chars, 1)
    return {
        "R_hat": round(min(r_chars / denom, 1.0), 3),
        "F_hat": round(min(f_chars / denom, 1.0), 3),
        "R_blocks": r_blocks[:8],
        "R_head_blocks": r_head_blocks[:8],
        "F_blocks": f_blocks[:8],
        "confidence": "low-heuristic",
    }


def progress_ratio(text):
    """勾选比例：全未勾 = 0，全勾 = 1，混合 = 比例值；无复选框 = None。"""
    ck = [m.group(1).lower() for m in (CHECKBOX_RE.match(ln) for ln in text.split("\n")) if m]
    if not ck:
        return None, 0
    done = sum(1 for c in ck if c == "x")
    return round(done / len(ck), 3), len(ck)


def status_polarity(text, family=None, both_evidence=None):
    """(极性, 证据)：0 开放 / 1 闭合 / -1 未知或混合。

    **R9 优先级（复选框由「第一优先」降为「兜底」）**：
      ① 状态**声明行**极性（`_polarity_lines`）：闭合行与开放行并存 → -1；单一极性 → 生效；
      ② **对象级 / 声明级对立信号**（F-C，由 `self_polarity_both` 汇总）→ -1（指向 self-contradiction）；
      ③ **复选框比例**——**仅当 ①② 均无信号时兜底**；存在声明行/对象级信号时不得以其单独决定极性。
         **note 族**更严：不得由复选框折叠为「闭合」（其勾选列表与文件级状态无关，整个兜底路径跳过）。
    混合/未知（-1）不参与跨锚点比较，避免把「部分完成」误判为互打。
    `both_evidence` 允许调用方复用已算出的 `self_polarity_both` 结果（避免二次遍历）。
    """
    ev = [e[:110] for _i, e in _status_lines(text)[:4]]
    cl, op = _polarity_lines(text)
    if cl and op:
        return -1, ev + ["[mixed: 声明行闭合/开放并存 → 见 self-contradiction]"]
    # ② 文件内极性对立（对象键路径 / 声明行路径）——先于复选框
    both = self_polarity_both(text) if both_evidence is None else both_evidence
    if both:
        return -1, ev + ["[mixed: 文件内极性对立 → 见 self-contradiction]"]
    if cl:
        return 1, ev
    if op:
        return 0, ev
    # ③ 兜底：复选框比例
    if family == "note":
        return -1, ev + ["[R9] note 族：复选框比例不得折叠为文件级极性"]
    ratio, n = progress_ratio(text)
    if ratio is not None and n >= 4:
        if ratio >= 0.9:
            return 1, [f"checkbox {ratio} (n={n}) [兜底]"]
        if ratio <= 0.1:
            return 0, [f"checkbox {ratio} (n={n}) [兜底]"]
    return -1, ev


def _obj_key_matches(segment):
    """对象键的**原始匹配**（区间未展开）：[(span_start, span_end, fam, lo, hi)]。

    `hi > lo` 表示命中区间写法（`Task 1~10` → lo=1, hi=10）。
    """
    out = []
    for m in OBJ_KEY_RE.finditer(segment):
        fam, lo, end = m.group(1).lower(), int(m.group(2)), m.end()
        hi = lo
        rm = OBJ_RANGE_RE.match(segment[end:])
        if rm:
            cand = int(rm.group(1))
            if lo < cand <= lo + OBJ_RANGE_SPAN_MAX:
                hi, end = cand, end + rm.end()
            else:
                # 连接符后数字疑似日期/编号（跨度越护栏，如 `Task 1-2026`）→ 整个 token 不计，
                # 既避免误扩为 1..2026，也避免把该串误当作 `Task 1` 的断言。
                continue
        out.append((m.start(), end, fam, lo, hi))
    return out


def _obj_keys_in(segment):
    """提取 segment 内的对象键（含区间展开）。返回 [(key, span_start, span_end)]。

    key 形如 `task1` / `phase0` / `步骤3` / `step2` / `里程碑1` / `req12`（族名小写 + 整数）。
    **完整数字 token**：`Task 1` ≠ `Task 10`（`\\d+` 贪婪取全数字段，非前缀匹配）；`REQ-12` ≠ `REQ-120`。
    区间写法 `Task 1~10` / `Task 1-10` / `Task 1–10` / `Task 1 到 10` → 展开为 1..10，
    跨度护栏 `OBJ_RANGE_SPAN_MAX`（超过则视为非区间，避免 `Task 1-2026` 之类误扩）。
    """
    out = []
    for a, b, fam, lo, hi in _obj_key_matches(segment):
        for n in range(lo, hi + 1):
            out.append(("%s%d" % (fam, n), a, b))
    return out


def _row_cells(line):
    return [c.strip() for c in line.strip().strip("|").split("|")]


def _row_is_separator(cells):
    return bool(cells) and all(re.fullmatch(r":?-{2,}:?", c or "-") for c in cells)


def _obj_assertion_of_line(s):
    """单行 → (kind, keys)。kind ∈ {"closed","open"}；非「对象键极性断言」返回 (None, [])。

    四类识别面的**结构**口径：
      ①复选框行  ：状态即极性（`[x]`=闭合 / `[ ]`=开放），对象键取复选框后**首个**键（主语位）；
      ②表格行    ：极性取整行首个未被否定的极性词；对象键取**首格**（事项列），首格无键则退取整行；
                   分隔行跳过；行内同时出现闭合与开放词 = 混述，不计（同 `_polarity_lines` 纪律）；
      ③项目符号行：a) 标签式 `未闭合：Task 8、Task 9 …` → 取「：」后、首个括号/分号前的键；
                   b) 主语式 → 取极性词**之前**的键（防止「已完成：…（…Task 9…）」这类旁注被误当主语）；
      ④状态声明行：由 `self_polarity_both` 的文件级路径承接（保持既有语义不变）。
    """
    m = CHECKBOX_RE.match(s)
    if m is not None:
        keys = [k for k, _a, _b in _obj_keys_in(s[m.end():])]
        if not keys:
            return None, []
        return ("closed" if m.group(1).lower() == "x" else "open"), keys[:1]

    if s.startswith("|"):
        cells = _row_cells(s)
        if _row_is_separator(cells):
            return None, []
        mc = _first_pol(POLARITY_CLOSED_RE, s)
        mo = _first_pol(POLARITY_OPEN_RE, s)
        if (mc and mo) or (not mc and not mo):
            return None, []
        first_cell = next((c for c in cells if c), "")
        keys = [k for k, _a, _b in _obj_keys_in(first_cell)]
        # 对象键只认**首格（事项列）**——说明格中的引用（如「P-3 Task 9 配平豁免」）不是该行主语，
        # 退取整行会把引用误当断言（实测假阳性来源）。
        return ("closed" if mc else "open"), keys

    if OBJ_BULLET_RE.match(s):
        body = OBJ_BULLET_RE.sub("", s, count=1)
        lm = OBJ_LABEL_RE.match(body)
        if lm is not None:
            tail = re.split(r"[（(；;]", body[lm.end():], maxsplit=1)[0]
            keys = [k for k, _a, _b in _obj_keys_in(tail)]
            if not keys:
                return None, []
            kind = "closed" if POLARITY_CLOSED_RE.fullmatch(lm.group("pol")) else "open"
            return kind, keys
        mc = _first_pol(POLARITY_CLOSED_RE, body)
        mo = _first_pol(POLARITY_OPEN_RE, body)
        if (mc and mo) or (not mc and not mo):
            return None, []
        pos = (mc or mo).start()
        km = _obj_key_matches(body)
        # 主语位收紧：首个对象键须在极性词之前，且**首个键与极性词之间不得再出现其它对象键**
        # （防止「Task 3 依赖 Task 1 …与 Task 2（块坐标已完成）」把旁注里的 `已完成` 错配给 Task 3）
        if not km or km[0][0] >= pos or (len(km) > 1 and km[1][0] < pos):
            return None, []
        _a, _b, fam, lo, hi = km[0]
        return ("closed" if mc else "open"), ["%s%d" % (fam, n) for n in range(lo, hi + 1)]

    return None, []


def object_self_contradiction(text):
    """同对象键跨形态极性对立 → 证据行列表；无则 None。

    证据行显式标注 `key=` 与 `closed/open`，使人工可直接核对「同一对象键的两种对立断言」。
    仅输出**同时具备闭合与开放断言**的对象键（不同对象键之间的对立不输出 = 健康）。
    """
    res = {}
    for i, ln in enumerate(text.split("\n"), 1):
        s = ln.strip()
        if not s or REDACT_RE.search(s) or HIST_LINE_RE.search(s):
            continue
        kind, keys = _obj_assertion_of_line(s)
        if kind is None or not keys:
            continue
        for k in keys:
            d = res.setdefault(k, {"closed": [], "open": []})
            item = (i, s[:100])
            if item not in d[kind]:
                d[kind].append(item)
    conflict = [k for k, d in res.items() if d["closed"] and d["open"]]
    if not conflict:
        return None
    conflict.sort(key=lambda k: min(i for i, _t in res[k]["closed"] + res[k]["open"]))
    ev = []
    for k in conflict[:2]:                       # 每键给「闭合 + 开放」各一条，最多 2 键（=4 行）
        c0, o0 = res[k]["closed"][0], res[k]["open"][0]
        ev.append("key=%s | L%d closed: %s" % (k, c0[0], c0[1]))
        ev.append("key=%s | L%d open: %s" % (k, o0[0], o0[1]))
    return ev


def self_polarity_both(text):
    """单文件内**不同行**分别出现闭合与开放极性 → 疑似自相矛盾（须人工确认）。

    两路判定：
      (a) 原「状态声明行」文件级判定——保持既有语义，承接**无对象键**的状态声明冲突（如 T5）；
      (b) F-C 对象键模型——**同一对象键**跨形态（表格 / 项目符号 / 复选框 / 状态声明）极性对立。
    不同对象键的一闭合一开放 = 健康，不得报（(b) 由对象键严格隔离，不退回文件级判定）。
    """
    cl, op = _polarity_lines(text)
    if cl and op:
        ev = _status_lines(text)
        return [f"L{i}: {t[:100]}" for i, t in ev if i in (cl | op)][:4]
    return object_self_contradiction(text)


def contradiction_scan(paths_meta):
    """互打扫描 Ĉ（v3：**原子键**分组，支持跨目录同工作对象）：

      A. 同原子多锚点状态极性矛盾（**high** → 可直接支撑 MUST）
      B. 单文件疑似自相矛盾（**medium** → 疑似，须人工确认权威源）

    原子键的构成（v2 只按「同目录」聚类，会漏掉跨目录真互打）：
      ① 同目录的同原子 basename 默认同组；
      ② 文件内**声明了契约目录**（`.eureka/specs/<name>`）时，把该契约目录并入同组
         —— 这样「仓库根 note ↔ 子目录 spec 三件套」的互打才能被检出。

    三道降噪：排除「口径更正登记」引文行；排除否定语境；行内混述不算矛盾。
    """
    findings = []
    parent = {}

    def find(x):
        parent.setdefault(x, x)
        root = x
        while parent[root] != root:
            root = parent[root]
        while parent[x] != root:
            parent[x], x = root, parent[x]
        return root

    def union(a, b):
        ra, rb = find(a), find(b)
        if ra != rb:
            parent[ra] = rb

    def is_atom(m):
        return bool(ATOM_BASENAME_RE.match(m["basename"]))

    def atom_keys(m):
        """原子键：
          - spec / tasks / checklist 三件套 → 以**其目录**为原子（同目录即同工作对象）；
          - note 类文件 → **各自独立成原子**（其自身路径为键）。
        为什么 note 不能按同目录聚合：同一目录常并存多个**不同任务**的 note
        （`current-note.md` / `current-note-v4.md` / `moba-current-note.md`），
        它们不属于同一工作对象——仅因同目录就判为同原子会造成**过度合并**，
        把不同任务的状态差异误报成互打（实测踩过：A 出现 12 个假 MUST）。
        note 只通过**契约声明**（`.eureka/specs/<name>`）并入其对应 spec 目录。
        """
        b = m["basename"].lower()
        if b in ("spec.md", "tasks.md", "checklist.md"):
            return [_norm_dir(m["path"])]
        return [_norm_path(m["path"])]

    for m in paths_meta:
        if is_atom(m):
            for k in atom_keys(m):
                find(k)

    # ② 契约声明 → note 与其声明的 spec 目录并入同一原子组（跨目录同工作对象）
    #    仅**note 类**的声明代表「原子身份」（"本 note 对应哪个任务契约"）；
    #    spec/tasks/checklist 里出现的其它 spec 路径属**依赖引用**（如"复用 V4.1 工程范式"），
    #    若据此合并会把不同任务串成一个巨型原子组 → 互相比较必然"分裂" → 批量假 MUST（实测踩过）。
    for m in paths_meta:
        if not is_atom(m) or not NOTE_BASENAME_RE.match(m["basename"]):
            continue
        for ref in (m.get("_contract_refs") or []):
            for k in atom_keys(m):
                union(k, ref)

    groups = {}
    for m in paths_meta:
        if is_atom(m):
            groups.setdefault(find(atom_keys(m)[0]), []).append(m)

    for gk, items in sorted(groups.items()):
        # B. 单文件自相矛盾——**必须先于组内 ≥2 守卫**，否则单文件目录永不检出
        for it in items:
            both = it["_polarity_both"]
            if both:
                findings.append({
                    "type": "self-contradiction",
                    "dir": _norm_dir(it["path"]),
                    "file": it["basename"],
                    "severity": "medium",
                    "detail": "同一文件内不同行的状态极性对立（疑似，须人工确认权威源）",
                    "sample": both[:4],
                })
        # A. 同原子互打——组内 ≥2 份且极性分裂
        if len(items) < 2:
            continue
        name_count = {}
        for it in items:
            name_count[it["basename"]] = name_count.get(it["basename"], 0) + 1

        def key_of(it):
            b = it["basename"]
            return b if name_count[b] == 1 else "%s/%s" % (_norm_dir(it["path"]), b)

        pol = {key_of(it): it["_polarity"] for it in items if it["_polarity"][0] != -1}
        if len(pol) >= 2 and len({v[0] for v in pol.values()}) == 2:
            # F-E-1（R8）：区分「承载成员」与「跟随成员」——
            # 承载 = 真正给出极性断言、构成互打的成员；跟随 = 仅因同原子组被卷入、
            # 极性未知（-1）而未参与对立的成员。**不得以组级 blanket 归属的重数冒充独立证据数**。
            carriers = sorted(pol.keys())
            followers = sorted(key_of(it) for it in items if it["_polarity"][0] == -1)
            findings.append({
                "type": "cross-anchor",
                "dir": gk,
                "group": gk,
                "severity": "high",
                "members": [it["path"] for it in items],
                "carriers": carriers,
                "followers": followers,
                "member_count": len(items),
                "detail": {k: ("closed" if v[0] == 1 else "open") for k, v in pol.items()},
                "sample": {k: (v[1][:1] or [""])[0][:100] for k, v in pol.items()},
            })
    return findings


# ---------------------------------------------------------------- 锚点资格闸门

def _path_key(p):
    """路径键（realpath + 大小写归一）——跨相对/绝对、跨分隔符拼写稳定。"""
    return os.path.normcase(os.path.realpath(os.path.abspath(p)))


def _dir_key(p):
    """路径所在目录的键（同 `_path_key` 口径）。"""
    return os.path.normcase(os.path.realpath(os.path.dirname(os.path.abspath(p))))


def _is_root_direct(path, roots):
    """是否位于某个 --root 的**直属层**（不含其子目录）。"""
    d = _dir_key(path)
    return any(d == _path_key(r) for r in (roots or ()))


def _in_anchor_zone(path, roots):
    """是否位于某 --root 的**锚点地带**（默认 `.eureka/specs`）之下。"""
    p = _path_key(path)
    for r in (roots or ()):
        for zone in ANCHOR_ZONE_DIRS:
            base = _path_key(os.path.join(r, zone))
            if p.startswith(base + os.sep):
                return True
    return False


def _under_eureka(path, roots):
    """是否位于某 --root 的 `.eureka/` 之下。"""
    p = _path_key(path)
    for r in (roots or ()):
        base = _path_key(os.path.join(r, ".eureka"))
        if p.startswith(base + os.sep):
            return True
    return False


def eligibility(path, basename, family_kind, text, roots=None, family=None):
    """锚点资格闸门（v4：**正向资格法**）→ (verdict, reason)。

    verdict ∈ {anchor, asset, artifact, excluded, unclassified}：
      - excluded     : 永久排除名单（CLAUDE.md，人类裁决）——任何配置不得豁免
      - asset        : 资产/产物目录下的能力资产
      - artifact     : 模板件 / 模板回执 / **归档副本（/archive/）**
      - anchor       : 命中**归属闸门**（全局入口 / 锚点地带 / 挂载 note）
      - unclassified : 未命中任何归属 —— **不进四档**，单列交人工

    为什么由排除法反转为资格法（v3 → v4）：
      v3 是「四道排除 + 兜底 anchor」，实测使旧版文档区留痕 95.9%（209/218）、
      归档区 95.3%（61/64）被收编为锚点（全工程 1015/1308）。锚点的定义应是
      「**归属某个任务单元**」，而不是「未被排除者」。

    顺序固定：L3 否决（最高优先）→ L1 归属 → 未命中即 unclassified。
    非锚点**不静默丢弃**：单列可见（附 reason），人类可随时推翻本闸门。

    ⚠️ 调用口径：`roots` 是 L1 归属的必要输入——**不传 `roots` 时任何文件都不可能返回 anchor**
    （只可能返回 excluded / asset / artifact / unclassified）。函数级调用方须自行负责归属判定。
    """
    p = _norm_path(path).lower()
    b = basename.lower()

    # ---------------- L3 否决（优先级最高） ----------------
    if b in EXCLUDED_NAMES:
        return "excluded", "永久排除名单（CLAUDE.md 不属本范式锚点；人类裁决 2026-09-13）"
    if "/archive/" in p:
        return "artifact", "位于归档区（/archive/）→ 归档副本，不承载断面"
    for mk in ASSET_PATH_MARKERS:
        if mk in p:
            return "asset", "位于资产/产物目录（%s）" % mk.strip("/")
    if TEMPLATE_NAME_RE.search(basename):
        return "artifact", "文件名含 template/模板 → 模板件"
    # 模板生成回执/骨架：含状态图例行 + 存在未填 ⬜，**且本身不承载断面状态**
    # 加「非接续落点」守卫：真锚点即使含图例行与未填格，也不得被移出四档
    if (STATUS_LEGEND_RE.search(text) and "⬜" in text
            and not LANDING_MARK_RE.search(text)):
        return "artifact", "含状态图例行 + 存在未填方格 且无断面状态标记 → 模板生成回执/骨架"
    if family_kind == "asset":
        return "asset", "族归类为 asset（能力资产）"
    if family_kind == "misc":
        return "artifact", "族归类为 misc（调试存档）"
    # 注：**不再**用「占位符密度」类计数判据（人类原则：技能不固化具体数值）。

    # ---------------- L1 归属（正向；不中即 unclassified） ----------------
    if _is_root_direct(path, roots):
        return "anchor", "全局入口（位于 --root 直属层）"
    if _in_anchor_zone(path, roots):
        return "anchor", "锚点地带（%s 之下）" % "/".join(ANCHOR_ZONE_DIRS)
    if (family == "note" and _under_eureka(path, roots)
            and LANDING_MARK_RE.search(text)):
        return "anchor", "挂载 note（.eureka 下 note 族且含接续断面标记）"
    return "unclassified", "未命中锚点归属（非 root 直属 / 非锚点地带 / 非挂载 note）"


def is_landing_point(family, text):
    """是否「接续第一落点」（**结构标记，非数值**）。
    note 族恒为落点（其定义即跨断面状态传递）；spec 三件套 / 入口锚点须含交接·状态段。"""
    if family == "note":
        return True
    if family in ("spec-triple", "entry"):
        return bool(LANDING_MARK_RE.search(text))
    return False


def unclosed_self_items(text, cap=UNCLOSED_ITEM_CAP):
    """提取本文件**自称**的「未开始 / 未闭合」项（供落点 `NEEDS_DISK_CHECK` 展示）。

    **仅供展示**：不参与档位判定、不参与互打极性比对（故与 `POLARITY_*` 彼此独立）。
    三类**结构**来源（避免把普通散文当自称）：
      ① 表格行（取单元格文本，去首尾竖线）
      ② 列表项 / 未勾选复选框（`- [ ]` = 结构上的「未开始」）
      ③ 状态声明行（`状态：进行中` 等取值首分句）
    排除：删除线行 / 「口径更正登记」类引文行（`REDACT_RE` / `HIST_LINE_RE`）、否定语境（`NEG_MARKERS`）。
    返回 `(items, total)`：`items` 截断至 `cap` 条，`total` 为未截断总数（=0 才是真「未检出自称未闭合项」）。
    """
    items, total = [], 0
    for i, ln in enumerate(text.split("\n"), 1):
        s = ln.strip()
        if not s or REDACT_RE.search(s) or HIST_LINE_RE.search(s):
            continue
        m = CHECKBOX_RE.match(s)
        if m is not None:
            hit = (m.group(1) == " ")                 # 未勾选
        elif s.startswith("|"):
            probe = " ".join(c for c in s.split("|") if c.strip())
            hit = _first_pol(UNCLOSED_MARK_RE, probe) is not None
        elif re.match(r"^[-*+]\s|^\d+[.、]\s", s):
            hit = _first_pol(UNCLOSED_MARK_RE, s) is not None
        else:
            v = _decl_value(s)                        # 只有状态声明行才进入
            if v is None:
                continue
            hit = _first_pol(UNCLOSED_MARK_RE, v) is not None
        if hit:
            total += 1
            if len(items) < cap:
                items.append(f"L{i}: {s[:100]}")
    return items, total


def resolve_contract_refs(path, text):
    """把锚点声明的 `.eureka/specs/<name>` 解析为**归一目录路径**（供跨目录原子关联）。

    只取**声明性行**（含「任务契约 / 本任务 / 本 note / 契约声明 / 对应契约」）上的引用——
    正文里顺带提到的其它任务 spec 路径属**交叉引用**，若一并采纳会把多个不同任务
    串成一个巨型原子组，互相比较必然"极性分裂"→ 批量假 MUST（实测踩过）。
    解析基准：自文件目录**逐级上溯**，取第一个含 `.eureka` 的目录为工程根。"""
    names = []
    for ln in text.split("\n"):
        if CONTRACT_DECL_RE.search(ln):
            names.extend(CONTRACT_REF_RE.findall(ln))
    if not names:
        return []
    cur = os.path.dirname(os.path.abspath(path))
    base = None
    for _ in range(8):
        if os.path.isdir(os.path.join(cur, ".eureka")):
            base = cur
            break
        parent = os.path.dirname(cur)
        if parent == cur:
            break
        cur = parent
    if base is None:
        base = os.path.dirname(os.path.abspath(path))
    return [_norm_path(os.path.join(base, ".eureka", "specs", n)) for n in names]


# ---------------------------------------------------------------- 族归类

def classify_family(path, families):
    p = path.replace("\\", "/")
    for name, globs, kind, note in families:
        for g in globs:
            rx = re.escape(g).replace(r"\*\*", ".*").replace(r"\*", "[^/]*")
            if re.search(rx + "$", p):
                return name, kind, note
    return "unclassified", "unknown", "未归类（可能是私有锚点族；请人工确认后写入 families）"


def build_families(extra_json):
    fams = list(CLASSIC_FAMILIES)
    if extra_json and os.path.exists(extra_json):
        with open(extra_json, encoding="utf-8") as f:
            data = json.load(f)
        for it in data.get("families", []):
            g = it.get("glob", [])
            if isinstance(g, str):          # 容错：字符串会被逐字符迭代 → 静默归类失败
                g = [g]
                print("[WARN] family '%s' 的 glob 是字符串，已按单元素数组处理；"
                      "建议改为数组" % it.get("name"))
            fams.insert(0, (it["name"], g, it.get("kind", "anchor"),
                            it.get("note", "私有族（注入）")))
    return fams


def apply_config(path):
    """F-F（R10）：从 JSON **覆盖**模块级可注入项；缺失键保持默认（部分覆盖）。

    设计动机：`ASSET_PATH_MARKERS` 与三个历史词表原为硬编码常量，其中含**项目专有词**
    （`核文件/`、`/frozen-examples/`）——技能是可移植资产，不得固化某工程的私有约定。
    默认值只留通用词；换工程时经本函数注入覆盖，无需改技能本体。

    支持键（全部可选）：
      asset_path_markers     : [str] —— 覆盖资产/产物目录标记（默认不含项目专有词）
      anchor_zone_dirs       : [str] —— 覆盖**锚点地带**（默认 [".eureka/specs"]；其下 .md 视为任务单元锚点）
      hist_head_terms        : str   —— 覆盖历史层**宽**词表正则（re.I）
      hist_strong_head_terms : str   —— 覆盖历史层**强**词表正则（re.I）
      hist_line_terms        : str   —— 覆盖行级历史标记正则（区分大小写）
      obj_range_span_max     : int   —— 覆盖对象键区间跨度护栏（默认 50）

    返回实际生效的键名列表（供调用方回显；空列表 = 无匹配键）。
    """
    global ASSET_PATH_MARKERS, HIST_HEAD_RE, HIST_STRONG_HEAD_RE, HIST_LINE_RE
    global OBJ_RANGE_SPAN_MAX, ANCHOR_ZONE_DIRS
    with open(path, encoding="utf-8") as f:
        cfg = json.load(f)
    applied = []
    if "asset_path_markers" in cfg:
        mk = cfg["asset_path_markers"]
        ASSET_PATH_MARKERS = tuple([mk] if isinstance(mk, str) else mk)
        applied.append("asset_path_markers")
    if "anchor_zone_dirs" in cfg:
        az = cfg["anchor_zone_dirs"]
        ANCHOR_ZONE_DIRS = tuple([az] if isinstance(az, str) else az)
        applied.append("anchor_zone_dirs")
    if "hist_head_terms" in cfg:
        HIST_HEAD_RE = re.compile(cfg["hist_head_terms"], re.I)
        applied.append("hist_head_terms")
    if "hist_strong_head_terms" in cfg:
        HIST_STRONG_HEAD_RE = re.compile(cfg["hist_strong_head_terms"], re.I)
        applied.append("hist_strong_head_terms")
    if "hist_line_terms" in cfg:
        HIST_LINE_RE = re.compile(cfg["hist_line_terms"])
        applied.append("hist_line_terms")
    if "obj_range_span_max" in cfg:
        OBJ_RANGE_SPAN_MAX = int(cfg["obj_range_span_max"])
        applied.append("obj_range_span_max")
    return applied


# ---------------------------------------------------------------- 档位初判

# ---------------- v7：收敛线索（线索级，只出线索不改档位） ----------------
CONV_SCOUT_CORR_RE = re.compile(r"口径更正登记")
CONV_SCOUT_OPEN_RE = re.compile(r"(待回填|待填充)")


def convergence_scout(text):
    """v7 收敛线索（**线索级**）：更正登记链层数 + 悬置标记数。

    返回 ``{"corr_chain": int, "open_marks": int}``。
    **只出线索、不判、不改档位**——是否走收敛评估（SKILL §一.5 病态 5）由人裁定；
    「没夹到」≠「没沉积」（散文型沉积不在本函数能力内）。
    """
    return {
        "corr_chain": len(CONV_SCOUT_CORR_RE.findall(text)),
        "open_marks": len(CONV_SCOUT_OPEN_RE.findall(text)),
    }


def grade(meta, est, has_cross, has_self, elig="anchor", landing=False, family=None):
    """档位初判（v4）。**结构闸门优先；体量从不单独构成净化理由。**
      - 闸门 0：`elig != "anchor"` → `N/A`（非锚点不参与四档）
      - cross-anchor（high）→ 直接 MUST；
      - 闸门 S（**结构性锚点**）：`family == "structural"`（缝接表 / 拓扑）→ 默认 `SKIP`。
        人类裁决 H-6：能识别，也要能判断**不需要动手**。此前该意图只写在族注释里；
        实测其 SKIP 靠的是闸门 A 的内容运气（4 例 F̂ 仅 0.028/0.241/0.24/0.35，
        远低于 F̂≥0.70 兜底线——缝接表是**结构性**冻结而非**文本性**冻结，词表认不出）。
      - self-contradiction（medium，疑似）→ **不得判 SKIP**（至少 MAYBE，并提示人工确认权威源）；
      - 闸门 A（大而干净）：`零腐败（无互打、无自相矛盾）且 无强历史层标题证据（R_head_blocks 为空）`
        → 直接 `SKIP`。专治「大而干净」文件被兜底成 MAYBE 的假阳性。
      - L_max≥1500 → SHOULD，并提示「若该行承载现状声明则按 SKILL MUST③ 升档」（语义脚本不代判）。
    """
    S, Lmax = meta["bytes"], meta["lmax"]
    R, F = est["R_hat"], est["F_hat"]
    reasons, flags = [], []

    # 闸门 0：非锚点不参与四档（资产 / 模板 / 生成物 / 存档）
    if elig != "anchor":
        return "N/A", ["非锚点（%s）→ 不参与四档判定" % elig], \
               [r for r in [meta.get("elig_reason", "")] if r]

    if has_cross:
        reasons.append("C≥1 同原子跨锚点互打（high，病态 4）")
        return "MUST", reasons, ["互打为机械检出，但权威源须人工裁定"]

    # 闸门 S：结构性锚点（缝接表 / 拓扑）——识别为锚点，但**默认冻结、不构成净化理由**
    # （人类裁决 H-6：能识别，也能判断不需要动手；仅互打可升级）
    if family == "structural":
        return "SKIP", ["结构性锚点（缝接表/拓扑）：默认冻结，仅互打可升级"], \
               flags + ["本档位来自族的结构约定，不依赖内容启发式"]

    if has_self:
        flags.append("疑似文件内自相矛盾（medium，须人工确认权威源；按闸门不得 SKIP）"
                     + ("；且本文件为**接续第一落点**，陈旧代价更高" if landing else ""))

    # v7：L_max 长行检查**前移**——形态危害信号（整节压一行）不是体量理由，
    # 不得被闸门 A 的 SKIP 短路（旧次序下 125KB/4783 字符行文件被判 SKIP 且无提示；
    # 本修复兑现 HISTORY §10.2 行 7「长行升 SHOULD 并提示」的承诺）。
    if Lmax >= 1500:
        reasons.append(f"L_max={Lmax} ≥1500 长行（形态危害信号；v7 起不被闸门 A 短路）")
        flags.append("若该长行承载现状声明 → 按 SKILL §3.2 MUST③ 升档（脚本不代判语义）")

    # 闸门 A：大而干净 —— 零腐败 + 无**结构性**历史层证据 ⇒ 体量不是理由
    # （证据取「标题命中历史词」的区块，不含复选框启发式——后者太松，会把任何含勾选段的文档判为有历史层）
    # v7：命中 L_max 长行信号时闸门 A 不再直接 SKIP（长行是形态危害、非体量理由）。
    if (not has_self) and (not est.get("R_head_blocks")) and (not reasons):
        return "SKIP", ["零腐败（C=0）且无结构性历史层证据（无历史/归档/断面类区块标题）"
                        " → 体量不构成净化理由"], \
               flags + ["本闸门基于「无历史层区块标题」，与某个 R 数值无关",
                        "残差风险：『陈旧但脚本不可自测』者，须靠互打扫描 + 磁盘实体交叉核对，"
                        "不靠把全部大文件推入 MAYBE"]
    if S >= 50 * 1024 and R >= 0.30 and (1 - F) >= 0.30:
        reasons.append(f"S={S}B ≥50KB 且 R̂={R} ≥30% 且 1−F̂={round(1-F,3)} ≥30%")
    if reasons:
        return "SHOULD", reasons, flags + ["R̂/F̂ 为低置信启发式，须人工复核"]

    # 以下为 SKIP / MAYBE 区：命中 has_self 时按闸门禁止 SKIP
    if F >= 0.70:
        if has_self:
            return "MAYBE", [f"F̂={F} ≥70% 本可 SKIP，但存在疑似自相矛盾"], flags
        return "SKIP", [f"F̂={F} ≥70%（不可改区占比高）"], flags + ["F̂ 为低置信启发式"]
    if S < 20 * 1024 and R < 0.30 and Lmax < 500:
        if has_self:
            return "MAYBE", [f"S={S}B <20KB 且 R̂={R} <30% 且 L_max={Lmax} <500 本可 SKIP，"
                             f"但存在疑似自相矛盾"], flags
        return "SKIP", [f"S={S}B <20KB 且 R̂={R} <30% 且 L_max={Lmax} <500"], flags + ["R̂ 为低置信启发式"]
    if (20 * 1024 <= S < 50 * 1024) or (0.30 <= R < 0.50):
        return "MAYBE", [f"S={S}B / R̂={R} 落入模糊带（且存在可分离历史层证据）"], \
               flags + ["需两面清单快算或请示"]
    return "MAYBE", ["有历史层证据但收益/成本不明朗 → 建议人工两面快算（§3.3）"], flags


# ---------------------------------------------------------------- 主流程

# 默认跳过的目录名（**通用**词；项目专有词经 `--skip` 追加，勿固化进技能本体）。
# 注：`archive/` 属历史归档——`eligibility()` 对其判 `artifact`、**永不进四档**，
# 故默认剪枝省时；需覆盖时用 `--include-archive` 恢复扫描（或 `--skip` 追加其它目录）。
DEFAULT_SKIP = {".git", "node_modules", ".pytest_cache", "__pycache__", ".venv",
                "dist", "build", ".idea", ".vscode-test", "tmp_leveldb",
                "archive", "out", "coverage", ".next"}


def collect_files(roots, families, min_bytes, skip_names):
    """收集 md 文件。返回 `(files, dropped)`。

    F-D（R4 可审计）：`dropped` = 被 `--min-bytes` 丢弃者 `[(归一路径, 字节数)]`。
    **丢弃不得静默**——小体量锚点（如 1022B 的 `current-note.md`）正是最需要被看见的一类。
    """
    files, dropped, seen = [], [], set()
    for root in roots:
        for dp, dn, fn in os.walk(root):
            dn[:] = [d for d in dn if d not in skip_names]
            for f in fn:
                if not f.lower().endswith((".md", ".markdown")):
                    continue
                p = os.path.join(dp, f)
                # 去重键用「归一绝对路径」：重叠 --root（如同时给 `.` 与 `./.eureka/specs`）
                # 会让同一文件以两种相对形式各出现一次 → 重复计数 + 重复报互打
                key = os.path.normcase(os.path.realpath(p))
                if key in seen:
                    continue
                seen.add(key)
                try:
                    size = os.path.getsize(p)
                except OSError:
                    continue
                if size < min_bytes:
                    dropped.append((_norm_path(p), size))
                    continue
                files.append(p)
    return sorted(files), sorted(dropped, key=lambda x: (-x[1], x[0]))


def main():
    ap = argparse.ArgumentParser(description="锚点净化：量测 + 互打扫描 + 档位初判")
    ap.add_argument("--root", action="append", required=True, help="扫描根目录（可多次）")
    ap.add_argument("--families", help="私有锚点族定义 JSON")
    ap.add_argument("--config", help="可注入配置 JSON（覆盖素材路径标记 / 历史词表 / 区间护栏，见 apply_config）")
    ap.add_argument("--min-bytes", type=int, default=1024, help="忽略小于该字节数的 md（默认 1024）")
    ap.add_argument("--skip", default="", help="额外跳过的目录名，逗号分隔（如参考仓/第三方目录）")
    ap.add_argument("--include-archive", action="store_true",
                    help="把 archive 从默认跳过集合中移除（恢复扫描归档目录；其文件仍判 artifact、不进四档）")
    ap.add_argument("--json", help="输出 JSON 路径")
    ap.add_argument("--md", help="输出 Markdown 报告路径")
    args = ap.parse_args()

    roots = [r for r in args.root if os.path.isdir(r)]
    if not roots:
        print("[ERROR] 无有效 --root 目录", file=sys.stderr)
        return 1

    skip_names = set(DEFAULT_SKIP)
    if args.include_archive:                 # 显式开启：把 archive 移出默认跳过集合（恢复扫描归档）
        skip_names.discard("archive")        # 注：`--skip` 仍是**追加**语义，不受影响
    if args.skip:
        skip_names |= {s.strip() for s in args.skip.split(",") if s.strip()}

    families = build_families(args.families)
    applied_cfg = []
    if args.config:
        # F-F（R10）：注入覆盖必须在 collect_files / 任何读数之前生效
        applied_cfg = apply_config(args.config)
        print("[cfg] 已注入配置项：%s  <- %s"
              % (", ".join(applied_cfg) if applied_cfg else "（无匹配键）", args.config))
    V = detect_vcs(roots[0])
    paths, dropped = collect_files(roots, families, args.min_bytes, skip_names)

    metas = []
    for p in paths:
        m = measure(p)
        _, text, _ = read_text(p)
        m["basename"] = os.path.basename(p)
        m["family"], m["family_kind"], m["family_note"] = classify_family(p, families)
        m["est"] = estimate_R_f(text, len(text))  # 口径：分子分母同为字符数
        # R9：先算「文件内极性对立」（both），再算文件级极性——both 复用为 status_polarity 的输入，
        # 并让「声明行/对象级信号」优先于复选框兜底。
        m["_polarity_both"] = self_polarity_both(text)
        m["_polarity"] = status_polarity(text, m["family"], m["_polarity_both"])
        m["progress"] = progress_ratio(text)
        m["_conv_scout"] = convergence_scout(text)   # v7 收敛线索（线索级；不改档位）
        # 闸门①⑤：锚点资格（v4 正向资格法）——族归类 ≠ 锚点资格
        m["elig"], m["elig_reason"] = eligibility(
            p, m["basename"], m["family_kind"], text, roots=roots, family=m["family"])
        m["landing"] = is_landing_point(m["family"], text)
        # F-B 落点出口：仅落点文件提取自称「未开始/未闭合」项（T3；**不改档位**）
        m["_unclosed_items"], m["_unclosed_total"] = (
            unclosed_self_items(text) if m["landing"] else ([], 0))
        # 闸门③：契约声明 → 跨目录并入同一原子组
        m["_contract_refs"] = resolve_contract_refs(p, text)
        metas.append(m)

    contras = contradiction_scan(metas)
    cross_members = set()
    for c in contras:
        if c["type"] == "cross-anchor":
            cross_members.update(c.get("members", []))
    # 用 (目录, basename) 元组，跨平台稳定（勿用 os.path.join 拼绝对路径比对）
    self_contra_keys = {(c["dir"], c.get("file", ""))
                        for c in contras if c["type"] == "self-contradiction"}

    rows = []
    for m in metas:
        has_cross = m["path"] in cross_members
        # 用归一 (目录, basename) 元组比对——避免 Windows 下反斜杠致比对永不相等
        has_self = (_norm_dir(m["path"]), m["basename"]) in self_contra_keys
        step, reasons, flags = grade(m, m["est"], has_cross, has_self,
                                     elig=m["elig"], landing=m["landing"],
                                     family=m["family"])
        # F-B：接续第一落点且无互打证据（C=0）→ 显式失败关闭标记。
        # **不改档位**（纯增量提示）：防止「无互打 ⇒ 静默 SKIP ⇒ 读来恢复做到哪时被误导」。
        # 口径收窄：**非锚点**（模板/生成回执/资产）虽有 note 族 landing 结构，但不参与四档（闸门 0），
        # 也不承担「读来恢复做到哪」的职责 → 不输出该标记（否则 `*-note-template` 类噪声）。
        needs_disk = bool(m["landing"]) and not has_cross and m["elig"] == "anchor"
        if needs_disk:
            flags = flags + [
                "NEEDS_DISK_CHECK：本文件为接续第一落点且无可检出的互打证据；"
                "档位不可据此免检——须与**磁盘实体**交叉核对下列自称「未开始/未闭合」项"
            ]
        # v7：收敛线索（观察初值：anchor ∧ S≥50KB ∧〔更正链≥3 或 悬置标记≥5〕）
        # **不改档位**——只出线索；是否走收敛评估（SKILL §一.5 病态 5）由人裁定。
        conv = m["_conv_scout"]
        if (m["elig"] == "anchor" and m["bytes"] >= 50 * 1024
                and (conv["corr_chain"] >= 3 or conv["open_marks"] >= 5)):
            flags = flags + [
                "疑似未收敛沉积（**线索，非判定**；观察初值）：S≥50KB 且〔更正链 %d 层 / 悬置标记 %d 处〕"
                "——建议按 SKILL §一.5 病态 5 走收敛评估（线索 ≠ 结论）"
                % (conv["corr_chain"], conv["open_marks"])
            ]
        rows.append({
            "path": m["path"], "family": m["family"], "kind": m["family_kind"],
            "eligibility": m["elig"], "elig_reason": m["elig_reason"],
            "S": m["bytes"], "lines": m["lines"], "lmax": m["lmax"], "lmax_no": m["lmax_no"],
            "lmax_snippet": m["lmax_snippet"], "sha256_12": m["sha256_12"],
            "R_hat": m["est"]["R_hat"], "F_hat": m["est"]["F_hat"],
            "polarity": m["_polarity"][0], "progress": m["progress"],
            "grade": step, "reasons": reasons, "flags": flags,
            "needs_disk_check": needs_disk,
            "conv_scout": m["_conv_scout"],
            "unclosed_items": m["_unclosed_items"] if needs_disk else [],
            "unclosed_total": m["_unclosed_total"] if needs_disk else 0,
        })

    anchors = [r for r in rows if r["eligibility"] == "anchor"]
    non_anchors = [r for r in rows if r["eligibility"] != "anchor"]
    elig_counts = {}
    for r in rows:
        elig_counts[r["eligibility"]] = elig_counts.get(r["eligibility"], 0) + 1
    buckets = {}
    for r in anchors:
        buckets[r["grade"]] = buckets.get(r["grade"], 0) + 1
    # F-B：落点显式失败关闭清单（**不并入档位分布**——纯增量提示，保 D3 零档位回归）
    disk_check = [r for r in rows if r["needs_disk_check"]]
    # v7：收敛线索命中清单（**不并入档位分布**——线索级，不改档位）
    conv_hits = [r for r in rows if any("疑似未收敛沉积" in fl for fl in r["flags"])]

    # F-E-1（R8）：互打计数口径 —— 组数 / 承载成员 / 跟随成员
    cross_findings = [c for c in contras if c["type"] == "cross-anchor"]
    cross_summary = {
        "groups": len(cross_findings),
        "members_total": sum(len(c.get("members", [])) for c in cross_findings),
        "carriers_total": sum(len(c.get("carriers", [])) for c in cross_findings),
        "followers_total": sum(len(c.get("followers", [])) for c in cross_findings),
    }

    report = {
        "generated_at": __import__("datetime").datetime.now().isoformat(timespec="seconds"),
        "roots": roots, "vcs_available": V,
        "file_count": len(rows), "anchor_count": len(anchors),
        "total_bytes": sum(r["S"] for r in rows),
        "min_bytes": args.min_bytes,
        "dropped_count": len(dropped),
        "dropped_by_min_bytes": [{"path": p, "bytes": b} for p, b in dropped],
        "config_path": args.config,
        "config_applied": applied_cfg,
        "grade_distribution": buckets,
        "contradictions": contras,
        "cross_anchor_summary": cross_summary,
        "disk_check_required": [
            {"path": r["path"], "family": r["family"], "grade": r["grade"],
             "unclosed_total": r["unclosed_total"], "unclosed_items": r["unclosed_items"]}
            for r in disk_check
        ],
        "eligibility_counts": elig_counts,
        "conv_scout_hits": [
            {"path": r["path"], "grade": r["grade"], "S": r["S"],
             "corr_chain": r["conv_scout"]["corr_chain"], "open_marks": r["conv_scout"]["open_marks"]}
            for r in conv_hits
        ],
        "unclassified": sorted(r["path"] for r in rows if r["eligibility"] == "unclassified"),
        "non_anchors": [{"path": r["path"], "eligibility": r["eligibility"],
                         "family": r["family"], "reason": r["elig_reason"]} for r in non_anchors],
        "rows": rows,
    }

    # ---------------- 控制台摘要（三层线 + 固定编号分节；只用 GBK 可编码字符，见模块 docstring） ----------------
    heavy = "=" * 68
    light = "-" * 68

    def _sec(no, name, summary=""):
        """分节标题：编号固定，空节也打印（避免跳号误导）。"""
        print("")
        print(light)
        print(("[%s] %s" % (no, name)) + (("  " + summary) if summary else ""))

    def _data(msg):
        print("     " + msg)

    def _note(msg):
        print("     note: %s" % msg)

    print(heavy)
    print(" purify_scan · 锚点净化器械（量测 + 互打扫描 + 档位初判）")
    print(" root  = %s" % ", ".join(roots))
    print(" files = %d    anchor = %d    non_anchor = %d"
          % (len(rows), len(anchors), len(non_anchors)))
    print(" elig  = %s"
          % "  ".join("%s=%d" % (k, elig_counts[k]) for k in
                      ("anchor", "asset", "artifact", "excluded", "unclassified")
                      if elig_counts.get(k)))
    print(" bytes = %d    vcs = %s" % (report["total_bytes"], V))

    _sec(1, "档位分布")
    dist = "  ".join("%s=%d" % (k, buckets[k]) for k in ("MUST", "SHOULD", "MAYBE", "SKIP")
                     if buckets.get(k))
    _data(dist or "（无）")
    _note("四档为脚本初判，最终以人判为准")

    _sec(2, "互打扫描", "contradictions=%d" % len(contras))
    if cross_findings:
        _data("计数口径(R8)：groups=%d  members=%d  carriers=%d  followers=%d"
              % (cross_summary["groups"], cross_summary["members_total"],
                 cross_summary["carriers_total"], cross_summary["followers_total"]))
    for c in contras[:10]:
        if c["type"] == "cross-anchor":
            _data("- [cross-anchor] group=%s  承载=%s  跟随=%s"
                  % (c.get("group"), " + ".join(c["detail"].keys()),
                     c.get("followers") or "-"))
        else:
            _data("- [self-contradiction] %s/%s  %s"
                  % (c["dir"], c.get("file", ""), c["detail"]))
    if len(contras) > 10:
        _data("... 其余 %d 项见 --json 的 contradictions" % (len(contras) - 10))
    if contras:
        _note("命中须人工裁定权威源；证据数按「承载成员」计，不按组级成员总数计"
              if cross_findings else "命中须人工裁定权威源")

    _sec(3, "NEEDS_DISK_CHECK（接续第一落点）",
         ("%d 项" % len(disk_check)) if disk_check else "0 项（跳过）")
    if disk_check:
        for r in disk_check[:10]:
            _data("- %-6s  自称未闭合=%3d  %s"
                  % (r["grade"], r["unclosed_total"], r["path"]))
            for it in r["unclosed_items"][:5]:
                _data("    . %s" % it)
        if len(disk_check) > 10:
            _data("... 其余 %d 项见 --json 的 disk_check_required" % (len(disk_check) - 10))
        _note("档位不可据此免检，须与磁盘实体交叉核对下列自称「未开始/未闭合」项")

    _sec(4, "体量 top 15（仅锚点，按 S 降序）",
         ("%d 项" % len(anchors)) if anchors else "0 项（跳过）")
    if anchors:
        _data("%-6s  %8s  %6s  %-6s  %-6s  %-13s  %s"
              % ("GRADE", "S(B)", "L_max", "R~", "F~", "FAMILY", "PATH"))
        _data("%-6s  %8s  %6s  %-6s  %-6s  %-13s  %s"
              % ("-" * 6, "-" * 8, "-" * 6, "-" * 6, "-" * 6, "-" * 13, "-" * 18))
        for r in sorted(anchors, key=lambda x: -x["S"])[:15]:
            _data("%-6s  %8d  %6d  %-6s  %-6s  %-13s  %s"
                  % (r["grade"], r["S"], r["lmax"], r["R_hat"], r["F_hat"],
                     r["family"], r["path"]))
        _note("完整判据（reasons / flags / R_blocks / F_blocks）见 --json")

    _sec(5, "非锚点（资产/模板/归档/永久排除/未归类；不参与四档）",
         ("%d 项" % len(non_anchors)) if non_anchors else "0 项（跳过）")
    if non_anchors:
        _data("分类计数：" + "  ".join(
            "%s=%d" % (k, elig_counts[k]) for k in
            ("asset", "artifact", "excluded", "unclassified") if elig_counts.get(k)))
        for na in non_anchors[:5]:
            _data("- [%s] %s" % (na["eligibility"], na["path"]))
            _data("    <- %s" % na["elig_reason"])
        if len(non_anchors) > 5:
            _data("... 其余 %d 项见 --json 的 non_anchors" % (len(non_anchors) - 5))

    _sec(6, "未归类（未命中锚点归属；不进四档）",
         ("%d 项" % len(report["unclassified"])) if report["unclassified"] else "0 项（跳过）")
    if report["unclassified"]:
        for u in report["unclassified"][:10]:
            _data("- %s" % u)
        if len(report["unclassified"]) > 10:
            _data("... 其余 %d 项见 --json 的 unclassified"
                  % (len(report["unclassified"]) - 10))
        _note("判据：非 --root 直属 / 非锚点地带(.eureka/specs) / 非挂载 note；"
              "人工确认属锚点后经 --families 注入")

    _sec(7, "被 --min-bytes(%d) 丢弃" % args.min_bytes,
         ("%d 项" % len(dropped)) if dropped else "0 项（跳过）")
    if dropped:
        _note("小体量锚点常在此列，勿静默忽略；清单可审计")
        for p, b in dropped[:15]:
            _data("- %7dB  %s" % (b, p))
        if len(dropped) > 15:
            _data("... 其余 %d 项见 --json 的 dropped_by_min_bytes" % (len(dropped) - 15))

    _sec(8, "收敛线索 conv_scout（线索级·不改档位）",
         ("%d 项" % len(conv_hits)) if conv_hits else "0 项（未命中；『没夹到』≠『没沉积』）")
    if conv_hits:
        for r in conv_hits[:10]:
            _data("- %-6s  链=%d 悬置=%d  S=%d  %s"
                  % (r["grade"], r["conv_scout"]["corr_chain"], r["conv_scout"]["open_marks"],
                     r["S"], r["path"]))
        if len(conv_hits) > 10:
            _data("... 其余 %d 项见 --json 的 conv_scout_hits" % (len(conv_hits) - 10))
        _note("线索 ≠ 结论；是否走收敛评估（SKILL §一.5 病态 5）由人裁定")

    if len(rows) > 300:
        _note("文件数偏多，建议把 --root 收窄到锚点所在目录，并用 --skip 排除参考仓/第三方目录")

    if args.json:
        with open(args.json, "w", encoding="utf-8") as f:
            json.dump(report, f, ensure_ascii=False, indent=2)
        print("")
        print("[out] JSON -> %s" % args.json)

    if args.md:
        with open(args.md, "w", encoding="utf-8") as f:
            f.write(f"# 锚点净化扫描报告\n\n生成：{report['generated_at']}｜文件数 {len(rows)}"
                    f"（锚点 {len(anchors)} / 非锚点 {len(non_anchors)}）"
                    f"｜合计 {report['total_bytes']} B｜VCS 可用性 {V}\n\n")
            f.write("> 硬指标：S / lines / L_max / sha256。启发式（标注 h，须人工复核）：R̂ / F̂。"
                    "档位为初判，最终以人判为准。\n"
                    "> **闸门顺序**：锚点资格闸门 → 互打扫描 → 档位初判；"
                    "**仅 `anchor` 进入四档**，资产/模板/生成物/存档单列末节，档位记 `N/A`。\n\n")
            f.write("## 一、锚点（参与四档）\n\n")
            f.write("| 档 | 族 | S(B) | 行 | L_max | R̂ | F̂ | 路径 |\n|---|---|---|---|---|---|---|---|\n")
            for r in sorted(anchors, key=lambda x: -x["S"]):
                f.write(f"| {r['grade']} | {r['family']} | {r['S']} | {r['lines']} | "
                        f"{r['lmax']} | {r['R_hat']} | {r['F_hat']} | `{r['path']}` |\n")
            if conv_hits:
                f.write(f"\n> **收敛线索（v7·观察）**：{len(conv_hits)} 项疑似未收敛沉积"
                        f"（**线索级，不改档位**）——见 `--json` 的 `conv_scout_hits`。\n")
            if contras:
                f.write("\n## 二、互打扫描（须人工确认权威源）\n\n")
                if cross_findings:
                    f.write(f"> **R8 计数口径**：组数 {cross_summary['groups']}｜"
                            f"成员合计 {cross_summary['members_total']} "
                            f"（承载 {cross_summary['carriers_total']} / "
                            f"跟随 {cross_summary['followers_total']}）。"
                            f"证据数按承载成员计。\n\n")
                for c in contras:
                    if c["type"] == "cross-anchor":
                        f.write(f"- [high/cross-anchor] 同原子组 `{c.get('group')}`："
                                f"承载 {c['detail']}｜跟随 {c.get('followers') or '—'}"
                                f"｜成员数 {c.get('member_count', len(c.get('members', [])))}\n")
                    else:
                        f.write(f"- [medium/self-contradiction] `{c['dir']}/{c.get('file', '')}`："
                                f"{c['detail']}\n")
            if report["unclassified"]:
                f.write("\n## 三、未归类候选（**仅锚点内**，疑似私有锚点族）\n\n")
                for u in report["unclassified"]:
                    f.write(f"- `{u}`\n")
            if non_anchors:
                f.write("\n## 四、非锚点（不参与四档；闸门理由可见，可人工推翻）\n\n")
                for na in sorted(non_anchors, key=lambda x: -x["S"]):
                    f.write(f"- [{na['eligibility']}] `{na['path']}` —— {na['elig_reason']}\n")
            if dropped:
                f.write(f"\n## 五、被 `--min-bytes`（{args.min_bytes}）丢弃清单（**可审计**）\n\n")
                f.write("> 丢弃≠不存在。小体量锚点（如 1022B 的 `current-note.md`）"
                        "常落此列，须人工判断是否属于扫描面。\n\n")
                for p, b in dropped:
                    f.write(f"- `{p}`（{b} B）\n")
        print("[out] Markdown -> %s" % args.md)

    # 结论块：最后打印，作为「一眼结论」。状态词仅在 AP_COLOR + isatty 时着色（默认不着色）。
    if contras or disk_check:
        status, scol = "WARN", C_WARN
    else:
        status, scol = "OK", C_OK
    code = 0        # 与末尾 `return` 绑定，避免结论行自述 exit 与真值脱钩
    print("")
    print(heavy)
    print(" 结论  %s%s%s" % (scol, status, C_OFF))
    print("   files=%d  anchor=%d  MUST=%d  contradictions=%d  needs_disk=%d  conv_scout=%d"
          % (len(rows), len(anchors), buckets.get("MUST", 0), len(contras), len(disk_check),
             len(conv_hits)))
    print("   exit=%d" % code)
    print("   note: 档位 / R~ / F~ 为低置信初判，须结合 --json 的 R_blocks / F_blocks 人工复核；"
          "互打命中须人工裁定权威源")
    print(heavy)

    return code


if __name__ == "__main__":
    sys.exit(main())
