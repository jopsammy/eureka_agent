# -*- coding: utf-8 -*-
"""craft_audit · 工艺锚点净化「线索探测器」（第二类夹具，与状态锚点夹具分立）

> ⚠️ **线索只是线索（双向）**：
> 本器只输出**线索**——它**既不代表**「后续只该刺探线索指出的部分」，
> **也不代表**「线索指出的部分必须动手」。线索**仅供参考**，
> 刺探范围与处置决定权在 agent / 人。
> 反向同样成立：**「无线索」≠「无事」**（本器只吃强特征，漏很多是设计使然）。

定位：夹具 = **辅助信号工具**。本器回答一个问题——
**在大规模语料里，哪些位置"可能值得做工艺锚点净化"？**
产出 = **净化候选位置清单**（位置 + 线索类型 + 建议刺探动作），**不做判决、不产生「违规」判定**。

与状态锚点夹具 `purify_scan.py` **分立**（状态锚点真值=磁盘现状；工艺锚点真值=实践证据），不得混用。

线索族（S1，强特征 + 共现门槛 → 宁漏勿误）：
  L1 未抽离   非工艺族文件 ∧ 存在「类工艺条目块」（四要素标签 ≥2 且为列表形态）→ 疑似工艺内容未入族 → 抽离判别（k3 三问）
  L2 无据     族册条目 ∧（无「证据」标签 ∨ 证据指针不可达）      → 补指针型证据 / 复核
  L3 失效未标 族册条目 ∧ 缺「失效条件」∧ 含时效词                 → 补 失效条件
  （L4 越权效力：**词表法精度不合格，已撤下**——纯词表会把「必须先做 X」这类警示标题误判为越权；降为 S2 候选，见 HISTORY）
（语义真伪 / 失效是否触发 / k3 归属 / 重复语义 —— 本器**不机判**，属 S2 或人工。）

默认扫描面 = **工程根全域**（普通人未必懂收纳）；默认剪枝第三方 / 产物 / 归档目录，
可用 `--include-archive` / `--include-vendor` 打开；`--root` 可收窄。
（`node_modules` 等垃圾目录**恒剪**，无开关——非线索面。）

用法：
  python craft_audit.py                       # 默认：工程根全域
  python craft_audit.py --root .eureka/documents --json out.json --md out.md
  python craft_audit.py --selftest            # 自带自检（含反向守卫），退出码 0 = 全通过

控制台编码口径：**不覆盖** stdout/stderr 的编码，只放宽 `errors="replace"`。
理由：stdout 走管道 / 重定向时，字节由**下游**按本机 ANSI 代码页解码（中文 Windows = GBK），
强写 UTF-8 字节会被按 GBK 解码 → 中文乱码。为此控制台文本另守一条纪律——**只用 GBK 可编码字符**
（如 `[!]`，不得出现 `⚠️` 等 emoji/ANSI 记号）；`--json` / `--md` 产物不受此限（UTF-8）。
本纪律由自检 T14 守护。故 subprocess 调用方**不要**显式指定 `encoding="utf-8"`。
"""
import argparse
import concurrent.futures as _fut
import json
import os
import re
import sys
import tempfile
import time

# ---------------------------------------------------------------- 控制台（不覆盖编码，只放宽 errors）
def _setup_console():
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(errors="replace")  # type: ignore[attr-defined]
        except Exception:
            pass


_setup_console()

ENTRY_RE = re.compile(r"^(#{3,4})\s+(.+?)\s*$")
SECTION_RE = re.compile(r"^##\s+(.+?)\s*$")
FENCE_RE = re.compile(r"^\s*(```|~~~)")
HANDBOOK_NAME_RE = re.compile(r"^\d+_.+手册\.md$")

# —— 词表（域无关；可经 --config 注入增补）——
# L1：四要素标签（工艺条目形态判据，而非泛词命中）
CRAFT_LABELS = ("作用域标签", "失效条件", "证据", "复算命令")
BULLET_LABEL_RE = re.compile(r"^\s*[-*]\s*\**(?:作用域标签|失效条件|证据|复算命令)", re.M)
STALE = ("当前", "目前", "现阶段", "暂", "截至", "现在", "版本", "v1", "v2", "v3")

BACKTICK_RE = re.compile(r"`([^`\n]+)`")
PATH_EXT_RE = re.compile(
    r"\.(md|py|json|jsonl|ts|tsx|js|jsx|mjs|txt|log|yml|yaml|toml|bat|ps1|sh)$", re.I)
NON_DEFINITE_RE = re.compile(r"[*?{}<>…]|\.\.\.|~|\s")

# 默认剪枝（第三方 / 产物 / 归档 —— 归档是历史，不是线索面）
PRUNE_ALWAYS = {".git", "node_modules", "__pycache__", ".pytest_cache", ".venv",
                ".idea", ".vscode-test", "tmp_leveldb", ".next", "coverage"}
PRUNE_VENDOR = {"opencode", "vscode", "dist", "build", "out", ".vite"}
# 允许经环境变量增补第三方 / 产物目录（逗号分隔），如 X1_PRUNE_VENDOR="myvendor,thirdparty"
PRUNE_VENDOR |= {d.strip() for d in os.environ.get("X1_PRUNE_VENDOR", "").split(",") if d.strip()}
PRUNE_ARCHIVE = {"archive"}
# L1 排除面（能力资产 / 范式层 / 候选通道 / 族册本身 —— 都不是"工艺内容被埋"的候选面）
L1_EXCLUDE_SUBSTR = ("/.eureka/skills/", "/.eureka/rules/", "/craft/", "/工艺锚点族/")


def _read_bytes(path):
    try:
        with open(path, "rb") as f:
            return f.read()
    except OSError:
        return None


def _decode(raw):
    """→ (text|None, reason)。非 UTF-8 一律不判（拒绝在乱码上出线索）。"""
    if raw is None:
        return None, "read-error"
    if not raw.strip():
        return None, "empty"
    try:
        return raw.decode("utf-8"), ""
    except UnicodeDecodeError:
        return None, "non-utf8"


def _strip_fences(text):
    """把 ```/~~~ 围栏内容置空（保留行数）——围栏里是**举例**，不是证据。"""
    out, in_fence = [], False
    for line in text.splitlines():
        if FENCE_RE.match(line):
            in_fence = not in_fence
            out.append("")
            continue
        out.append("" if in_fence else line)
    return "\n".join(out)


def _rel(p, base):
    try:
        return os.path.relpath(p, base).replace("\\", "/")
    except Exception:
        return p.replace("\\", "/")


def is_handbook(path):
    return bool(HANDBOOK_NAME_RE.match(os.path.basename(path))) or ("工艺锚点族" in path.replace("\\", "/"))


def parse_entries(text):
    """条目 = `###`/`####` 起的块（至下一同级/更高级标题）。"""
    lines = text.splitlines()
    out, cur, i, n = [], None, 0, len(lines)
    while i < n:
        m = SECTION_RE.match(lines[i])
        if m:
            cur = m.group(1)
            i += 1
            continue
        me = ENTRY_RE.match(lines[i])
        if me:
            lv, title = len(me.group(1)), me.group(2)
            buf, j = [], i + 1
            while j < n:
                if SECTION_RE.match(lines[j]):
                    break
                mj = ENTRY_RE.match(lines[j])
                if mj and len(mj.group(1)) <= lv:
                    break
                buf.append(lines[j])
                j += 1
            out.append((title, "\n".join(buf)))
            i = j
            continue
        i += 1
    return out


# ---------------------------------------------------------------- 线索判定
def clue_unabstracted(path, text):
    """L1 未抽离：非工艺族文件里出现「类工艺条目块」（四要素标签 ≥2 且为列表形态）。"""
    p = path.replace("\\", "/")
    if is_handbook(path) or any(s in p for s in L1_EXCLUDE_SUBSTR):
        return []
    out = []
    for title, block in parse_entries(text):
        labels = [m for m in CRAFT_LABELS if m in block]
        if len(labels) >= 2 and BULLET_LABEL_RE.search(block):
            out.append({"type": "L1-未抽离", "where": title[:60],
                        "detail": "类工艺条目块（标签=%s），但文件不在工艺族" % ",".join(labels[:4]),
                        "action": "抽离判别（k3 三问：换栈还成立？做法还是约束？换同类任务还有用？）"})
    if not out:
        labels = [m for m in CRAFT_LABELS if m in text]
        if len(labels) >= 2 and BULLET_LABEL_RE.search(text):
            out.append({"type": "L1-未抽离", "where": "(文件级)",
                        "detail": "无条目块但含列表形态工艺标签=%s，且不在工艺族" % ",".join(labels[:4]),
                        "action": "抽离判别（k3 三问：换栈还成立？做法还是约束？换同类任务还有用？）"})
    return out


def entry_clues(title, block, handbook, resolve):
    """对一个条目出 L2/L3 线索（仅族册）。"""
    if not handbook:
        return []
    out = []
    # L2 无据：无「证据」标签，或证据指针不可达
    if "证据" not in block:
        out.append({"type": "L2-无据", "where": title[:60],
                    "detail": "条目无「证据」字段", "action": "补指针型证据（路径+可复算命令）"})
    else:
        bad = []
        for tok in BACKTICK_RE.findall(block):
            if NON_DEFINITE_RE.search(tok.strip()) or not PATH_EXT_RE.search(tok.strip()):
                continue
            if not resolve(tok.strip()):
                bad.append(tok.strip())
        if bad:
            out.append({"type": "L2-无据", "where": title[:60],
                        "detail": "证据指针不可达: %s" % ", ".join(bad[:4]),
                        "action": "复核证据（改为可定位的指针）"})
    # L3 失效未标：缺「失效条件」且含时效词
    if "失效条件" not in block:
        hits = [m for m in STALE if m in block]
        if hits:
            out.append({"type": "L3-失效未标", "where": title[:60],
                        "detail": "缺「失效条件」且含时效词: %s" % ",".join(hits[:4]),
                        "action": "补写 失效条件（或标注已失效→移册内归档区）"})
    # （L4 越权效力：词表法精度不合格，已撤下 → S2 候选；不在 S1 出线索）
    return out


# ---------------------------------------------------------------- 指针解析（两段式 + 定向索引 + 早停）
def collect_files(root, prune_vendor=True, prune_archive=True):
    skip = set(PRUNE_ALWAYS)
    if prune_vendor:
        skip |= PRUNE_VENDOR
    if prune_archive:
        skip |= PRUNE_ARCHIVE
    files = []
    for dp, dn, fn in os.walk(root):
        dn[:] = [d for d in dn if d not in skip]
        for f in fn:
            if f.lower().endswith(".md"):
                files.append(os.path.join(dp, f))
    return files


def build_target_index(targets, project_root):
    """只为待解析 basename 建索引；命中目标集即早停。"""
    want = set(t.lower() for t in targets)
    found = {}
    if not want:
        return found
    scopes = [os.path.join(project_root, e) for e in
              ("", ".eureka", "evidence", "tests", "public")]
    skip = set(PRUNE_ALWAYS) | PRUNE_VENDOR | PRUNE_ARCHIVE
    for sc in scopes:
        if not os.path.isdir(sc):
            continue
        for dp, dn, fn in os.walk(sc):
            dn[:] = [d for d in dn if d not in skip]
            for f in fn:
                b = f.lower()
                if b in want and b not in found:
                    found[b] = os.path.join(dp, f)
            if len(found) >= len(want):
                return found
    return found


def make_resolver(project_root, pending):
    idx = build_target_index(pending, project_root)

    def resolve(tok):
        t = tok.strip().strip("\"'")
        if not t or NON_DEFINITE_RE.search(t) or not PATH_EXT_RE.search(t):
            return True  # 非文件型 / 非确定性 → 不视为线索
        if os.path.isabs(t):
            return os.path.isfile(t)
        t2 = t.lstrip("./")
        for c in (os.path.join(project_root, t2), os.path.join(project_root, ".eureka", "documents", t2)):
            if os.path.isfile(c):
                return True
        return os.path.basename(t).lower() in idx
    return resolve


# ---------------------------------------------------------------- 主流程
def scan_file(path, project_root, resolve):
    raw = _read_bytes(path)
    text, reason = _decode(raw)
    rel = _rel(path, project_root)
    if text is None:
        if reason == "non-utf8":
            return [{"type": "INFO-编码", "where": "(文件级)",
                     "detail": "非 UTF-8 文件，本轮未判", "action": "如需覆盖请转码后重跑"}]
        return []          # 空 / 读失败 → 静默跳过（不产出假线索）
    text = _strip_fences(text)
    hb = is_handbook(path)
    clues = []
    for c1 in clue_unabstracted(path, text):
        c1["file"] = rel
        clues.append(c1)
    for title, block in parse_entries(text):
        for c in entry_clues(title, block, hb, resolve):
            c["file"] = rel
            clues.append(c)
    return clues


def run(root, project_root, jobs=1, prune_vendor=True, prune_archive=True, config=None, budget=None):
    t0 = time.time()
    files = collect_files(root, prune_vendor, prune_archive)
    # 第一段：读 + 粗筛（先不管指针）
    pending = set()
    texts = {}

    def load(p):
        raw = _read_bytes(p)
        tx, _r = _decode(raw)
        return p, tx

    if jobs and jobs > 1:
        with _fut.ThreadPoolExecutor(max_workers=jobs) as ex:
            for p, tx in ex.map(load, files):
                if tx is not None:
                    texts[p] = _strip_fences(tx)
    else:
        for p in files:
            _p, tx = load(p)
            if tx is not None:
                texts[p] = tx
    # 收集待解析指针
    for p, tx in texts.items():
        if not is_handbook(p):
            continue
        for _t, block in parse_entries(tx):
            for tok in BACKTICK_RE.findall(block):
                s = tok.strip()
                if s and not NON_DEFINITE_RE.search(s) and PATH_EXT_RE.search(s):
                    pending.add(os.path.basename(s))
    resolve = make_resolver(project_root, pending)
    # 第二段：出线索
    clues = []
    for p in files:
        if p not in texts:
            raw = _read_bytes(p)
            _tx, reason = _decode(raw)
            if reason == "non-utf8":
                clues.append({"type": "INFO-编码", "where": "(文件级)", "file": _rel(p, project_root),
                              "detail": "非 UTF-8 文件，本轮未判", "action": "如需覆盖请转码后重跑"})
            continue
        clues.extend(scan_file(p, project_root, resolve))
    elapsed = round(time.time() - t0, 2)
    by = {}
    for c in clues:
        by[c["type"]] = by.get(c["type"], 0) + 1
    return {"root": _rel(root, project_root) or ".",
            "summary": {"files": len(files), "read": len(texts), "clues": len(clues),
                        "elapsed_s": elapsed, "budget_s": budget,
                        "over_budget": bool(budget and elapsed > budget), "by_type": by},
            "clues": clues}


def _fmt(d):
    s = d["summary"]
    L = ["=" * 74,
         " craft_audit · 工艺锚点净化「线索探测器」（只出线索，不做判决）",
         "=" * 74,
         " [!] 线索只是线索：既非『只刺探这些』，亦非『必须动手』；仅供参考。",
         "    （反向：『无线索』≠『无事』——本器只吃强特征，漏掉属设计。）",
         "-" * 74,
         " root=%s  files=%d  read=%d  clues=%d  elapsed=%ss%s" % (
             d["root"], s["files"], s["read"], s["clues"], s["elapsed_s"],
             "  [OVER BUDGET %ss]" % s["budget_s"] if s["over_budget"] else ""),
         "-" * 74]
    if not d["clues"]:
        L.append(" 线索：无")
    else:
        order = ("L1-未抽离", "L2-无据", "L3-失效未标", "INFO-编码")
        by = {}
        for c in d["clues"]:
            by.setdefault(c["type"], []).append(c)
        for t in order:
            if t in by:
                L.append("[%s] %d 条" % (t, len(by[t])))
                for c in by[t][:40]:
                    L.append("  - %s | %s | %s" % (c["file"], c["where"], c["detail"]))
                    L.append("      建议刺探：%s" % c["action"])
    L += ["=" * 74,
          " 结论 QUIET（仅线索，无判决）   clues=%d" % s["clues"]]
    return "\n".join(L)


# ---------------------------------------------------------------- 自检
def selftest():
    C = []
    with tempfile.TemporaryDirectory() as td:
        os.makedirs(os.path.join(td, "evidence"), exist_ok=True)
        open(os.path.join(td, "evidence", "real.py"), "w").write("# ok\n")
        fam = os.path.join(td, "工艺锚点族")
        os.makedirs(fam, exist_ok=True)
        open(os.path.join(fam, "10_手册.md"), "w", encoding="utf-8").write(
            "# 册\n\n## §B 手法\n\n"
            "### E1 好条目\n- 作用域标签：`[实现内通用]`\n- 证据：`evidence/real.py`\n"
            "- 日期：2026-01-01\n- 失效条件：X 变则失效\n"
            "### E2 无据\n- 作用域标签：`[实现内通用]`\n- 日期：2026-01-01\n- 失效条件：Y\n"
            "### E3 指针坏\n- 作用域标签：`[实现内通用]`\n- 证据：`evidence/nope_zzz.py`\n"
            "- 日期：2026-01-01\n- 失效条件：Z\n"
            "### E4 失效未标\n- 作用域标签：`[实现内通用]`\n- 证据：`evidence/real.py`\n- 日期：2026-01-01\n"
            "- 备注：当前采用此法\n"
            "### E5 越权\n- 作用域标签：`[实现内通用]`\n- 证据：`evidence/real.py`\n"
            "- 日期：2026-01-01\n- 失效条件：W\n- 备注：必须这样做\n"
            "### E6 围栏内不算证据\n- 作用域标签：`[实现内通用]`\n- 证据：`evidence/real.py`\n"
            "- 日期：2026-01-01\n- 失效条件：V\n\n```bash\nrun `nope_in_fence.py`\n```\n"
            "### E7 命令不算证据\n- 作用域标签：`[实现内通用]`\n- 证据：`npm run dev` `evidence/*.py`\n"
            "- 日期：2026-01-01\n- 失效条件：U\n")
        # L1 正例（非族文件里埋工艺内容）
        open(os.path.join(td, "note_未抽离.md"), "w", encoding="utf-8").write(
            "# 笔记\n\n实测发现：面板 toggle 陷阱。\n- 失效条件：组件重写则失效\n- 复算命令：`python x.py`\n")
        # L1 反例（恰含 1 个 CRAFT_LABEL + 列表形态 → 共现门槛 ≥2 未达，不得出线索）
        open(os.path.join(td, "note_仅一词.md"), "w", encoding="utf-8").write(
            "# 笔记\n\n实测记录若干。\n- 证据：见某处。\n")
        # L1 条目级正例（非族文件里的 `###` 块，块内 ≥2 标签 + 列表形态 → 出线索且 where=条目标题）
        open(os.path.join(td, "note_条目块正例.md"), "w", encoding="utf-8").write(
            "# 笔记\n\n### 面板陷阱\n- 证据：`evidence/real.py`\n- 失效条件：组件重写则失效\n")
        # L1 条目级反例（`###` 块内恰含 1 标签 → 条目级共现门槛 ≥2 未达，不得出线索）
        open(os.path.join(td, "note_条目块单标签.md"), "w", encoding="utf-8").write(
            "# 笔记\n\n### 单标签块\n- 证据：见某处。\n")
        # 空 / 非 UTF-8
        open(os.path.join(fam, "30_空.md"), "w", encoding="utf-8").write("")
        open(os.path.join(fam, "31_GBK.md"), "wb").write("# 册\n\n### X\n- 作用域标签：`[实现内通用]`\n".encode("gbk"))
        # 归档默认不扫
        os.makedirs(os.path.join(td, "archive"), exist_ok=True)
        open(os.path.join(td, "archive", "old.md"), "w", encoding="utf-8").write(
            "# 旧\n\n- 失效条件：z\n- 复算命令：`y`\n")

        d = run(td, td)
        cl = d["clues"]

        def has(typ, where_kw):
            return any(c["type"] == typ and where_kw in c["where"] for c in cl)

        C.append(("T1 E1 好条目无线索", not any(c.get("where", "").startswith("E1") for c in cl)))
        C.append(("T2 L2 无据（E2 无证据字段）", has("L2-无据", "E2")))
        C.append(("T3 L2 无据（E3 指针坏）", has("L2-无据", "E3")))
        C.append(("T4 L3 失效未标（E4）", has("L3-失效未标", "E4")))
        C.append(("T5 L4 已撤下（全库不再出 L4）", not any(c["type"] == "L4-越权效力" for c in cl)))
        C.append(("T6 围栏内路径不算（E6）", not any(c.get("where", "").startswith("E6") and c["type"] == "L2-无据" for c in cl)))
        C.append(("T7 命令/glob 不算（E7）", not any(c.get("where", "").startswith("E7") and c["type"] == "L2-无据" for c in cl)))
        C.append(("T8 L1 未抽离（note_未抽离）", any(c["type"] == "L1-未抽离" and "note_未抽离" in c["file"] for c in cl)))
        C.append(("T9 L1 单标签不报（共现门槛≥2）", not any("note_仅一词" in c["file"] for c in cl)))
        C.append(("T10 空文件无线索", not any("30_空" in c["file"] for c in cl)))
        C.append(("T11 非 UTF-8 只出 INFO", any(c["type"] == "INFO-编码" and "31_GBK" in c["file"] for c in cl)
                  and not any("31_GBK" in c["file"] and c["type"].startswith("L") for c in cl)))
        C.append(("T12 归档默认不扫", not any("archive/old" in c["file"] for c in cl)))
        C.append(("T13 非空转（确出多条线索）", len(cl) >= 5))
        # 控制台编码纪律：横幅/分节/结论只含 GBK 可编码字符（与技能另两器同口径）
        try:
            _fmt(d).encode("cp936")
            _enc_ok = True
        except UnicodeEncodeError:
            _enc_ok = False
        C.append(("T14 控制台文本 GBK 可编码（横幅/分节/结论）", _enc_ok))
        # L1 条目级分支（`###` 块）：既守「条目级共现门槛 ≥2」，也守「where 归因到条目标题（非文件级兜底）」
        C.append(("T15 L1 条目级正例（### 块 ≥2 标签）→ 出线索且 where=条目标题",
                  any(c["type"] == "L1-未抽离" and "note_条目块正例" in c["file"]
                      and "面板陷阱" in c.get("where", "") for c in cl)))
        C.append(("T16 L1 条目级单标签（### 块 =1 标签）→ 不出线索",
                  not any("note_条目块单标签" in c["file"] for c in cl)))
    ok = all(v for _, v in C)
    print("=" * 74)
    print(" craft_audit selftest（线索探测器）")
    print("=" * 74)
    for n, v in C:
        print("  [%s] %s" % ("PASS" if v else "FAIL", n))
    print("-" * 74)
    print(" 结论 %s   断言 %d   失败 %d" % ("OK" if ok else "FAIL", len(C), sum(1 for _, v in C if not v)))
    return 0 if ok else 1


def main():
    ap = argparse.ArgumentParser(description="工艺锚点净化线索探测器（只出线索，不判违规）")
    ap.add_argument("--root", action="append", default=[], help="扫描根（默认=工程根全域；可多次收窄）")
    ap.add_argument("--project-root", default=".", help="工程根（指针定位用）")
    ap.add_argument("--jobs", type=int, default=1, help="读文件线程数（默认 1；I/O 密集时可调大）")
    ap.add_argument("--budget-seconds", type=float, default=60.0, help="预算秒数（超出告警，不阻断）")
    ap.add_argument("--include-archive", action="store_true", help="连归档区一起扫（默认跳）")
    ap.add_argument("--include-vendor", action="store_true", help="连第三方/产物目录一起扫（默认跳）")
    ap.add_argument("--json", help="输出 JSON")
    ap.add_argument("--md", help="输出 Markdown")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    if a.selftest:
        return selftest()
    pr = os.path.abspath(a.project_root)
    roots = [os.path.abspath(r) for r in a.root] or [pr]
    data = None
    for r in roots:
        d = run(r, pr, a.jobs, not a.include_vendor, not a.include_archive, budget=a.budget_seconds)
        data = d if data is None else _merge(data, d)
    print(_fmt(data))
    if a.json:
        with open(a.json, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=1)
    if a.md:
        with open(a.md, "w", encoding="utf-8") as f:
            f.write("# craft_audit 线索清单（仅供参考）\n\n")
            for c in data["clues"]:
                f.write("- `%s` | %s | %s | %s | 建议:%s\n" % (
                    c["type"], c["file"], c["where"], c["detail"], c["action"]))
    return 0


def _merge(a, b):
    a["clues"] += b["clues"]
    a["summary"]["files"] += b["summary"]["files"]
    a["summary"]["read"] += b["summary"]["read"]
    a["summary"]["clues"] = len(a["clues"])
    a["summary"]["elapsed_s"] = round(a["summary"]["elapsed_s"] + b["summary"]["elapsed_s"], 2)
    by = {}
    for c in a["clues"]:
        by[c["type"]] = by.get(c["type"], 0) + 1
    a["summary"]["by_type"] = by
    return a


if __name__ == "__main__":
    sys.exit(main())
