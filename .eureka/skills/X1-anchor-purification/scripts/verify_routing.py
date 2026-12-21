#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
verify_routing.py — 归档路由可达性校验（SKILL §六 步骤 9 / write-safety §2.7 配套器械）

用途
----
沿归档链接**逐跳遍历**，校验目标是否存在，输出：
  resolved / broken 计数 + broken 明细（并区分「真断链」与「命名模板占位符」）+ 分跳统计。
**M > 0（真断链）→ 不得宣告闭合。**

设计原则
--------
- **不硬编码工程路径**：根目录、归档根、待检锚点集全部由参数给出（跨项目可用）。
- **沿链遍历（v2）**：从待检集出发做 BFS —— 链接目标若仍是 `.md` 就入队继续解析，
  直到无新目标。`visited` 用 realpath 去重（天然防环 A→B→A），`--depth` 封顶防病态深链。
  为什么必须如此：原实现只对「扫描面内每个文件」查它自己的**一跳**链接，**不沿链下行**；
  于是 A→B→C 中「B→C」能否被覆盖，取决于 B 是否**恰好也在扫描面内**——实测 live 只有 A 时，
  C 缺失仍报 `OK / exit 0`（静默漏检）。
- 区分真断链与模板占位符：路径含 `<` `>` `{` `}` 者判为**模板占位符**，单列不计入真断链。
- 与 purify_scan.py 分工：后者量测 + 互打扫描；本脚本专责可达性。

用法
----
  # 最小：指定工程根 + 归档根（默认扫常见锚点 + specs/skills 下全部 md）
  python verify_routing.py --root d:/proj --docs d:/proj/docs

  # 显式指定待检文件（可多次）
  python verify_routing.py --root d:/proj --docs d:/proj/docs --live d:/proj/note.md --live d:/proj/AGENTS.md

  # 沿链深度上限（默认 3 跳；跳数 = 从待检文件出发的第几跳链接）
  python verify_routing.py --root d:/proj --docs d:/proj/docs --depth 5

  # 机读产物
  python verify_routing.py --root d:/proj --docs d:/proj/docs --json out.json

退出码：0 = 无真断链；2 = 存在真断链；1 = 参数错误。

控制台编码口径：**不覆盖** stdout/stderr 的编码，只放宽 `errors="replace"`。
理由：stdout 走管道 / 重定向时，字节由**下游**按本机 ANSI 代码页解码（中文 Windows = GBK），
强写 UTF-8 字节会被按 GBK 解码 → 中文乱码。保留原生编码则直连控制台与管道两路各自正确。
故 subprocess 调用方**不要**显式指定 `encoding="utf-8"`——两侧同取
`locale.getpreferredencoding(False)` 才一致。控制台文本另守纪律：只用 GBK 可编码字符。

控制台版式：三层视觉语言——`=` 重线（横幅 / 结论）→ `-` 轻线 + 空行（分节）→ 5 空格缩进
（数据行）。分节编号**固定**，空节显式标 `0 项（跳过）`，故编号不跳号。颜色**默认关**：
仅当环境变量 `AP_COLOR` ∈ {1,on,yes,true} **且** `sys.stdout.isatty()` 时启用，且只着
「结论状态词」（OK 绿 / ERROR 红）。管道 / 捕获路径 `isatty()=False` → 不出现任何 ANSI 转义。
"""

import argparse
import json
import os
import re
import sys


def _setup_console():
    """控制台编码策略：**不覆盖**编码，只放宽 errors（详见模块 docstring）。"""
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

# 匹配归档类链接（可自定义 --pattern）
# 前置否定断言：避免把 `note_archive/…`、`debug_archive/…` 中的子串当成链接（曾致假断链）
DEFAULT_LINK_RE = r"(?<![A-Za-z0-9_])archive/[^)\s|`\"']*?\.md"
# 默认探测的常见锚点文件名（在 --root 下直接查找）
DEFAULT_LIVE_NAMES = [
    "current-note.md", "AGENTS.md", "README.md", "CLAUDE.md",
    "STARTUP.md", "ROADMAP.md", "CHANGELOG.md",
]
# 默认递归扫描的子目录（相对 --root）
DEFAULT_LIVE_DIRS = [".eureka/specs", ".eureka/skills", ".eureka/documents"]
# 模板占位符特征
PLACEHOLDER_CHARS = set("<>{}")


def is_placeholder(p):
    return any(c in PLACEHOLDER_CHARS for c in p)


def collect_live(root, live_args, live_dirs, extra_names):
    files = []
    if live_args:
        return [p for p in live_args if os.path.isfile(p)]
    for n in DEFAULT_LIVE_NAMES + list(extra_names or []):
        p = os.path.join(root, n)
        if os.path.isfile(p):
            files.append(p)
    for d in live_dirs:
        base = os.path.join(root, d)
        if not os.path.isdir(base):
            continue
        for dp, dn, fn in os.walk(base):
            dn[:] = [x for x in dn if x not in {"node_modules", "__pycache__", "tmp_leveldb"}]
            for f in fn:
                if f.lower().endswith(".md"):
                    files.append(os.path.join(dp, f))
    return sorted(set(files))


def main():
    ap = argparse.ArgumentParser(description="归档路由可达性校验")
    ap.add_argument("--root", required=True, help="工程根（用于定位默认锚点集）")
    ap.add_argument("--docs", required=True, help="归档根目录（链接的解析基）")
    ap.add_argument("--live", action="append", default=[], help="待检锚点文件（可多次；给定则不扫默认集）")
    ap.add_argument("--live-dir", action="append", default=[], help="额外递归扫描目录（可多次）")
    ap.add_argument("--pattern", default=DEFAULT_LINK_RE, help="链接匹配正则（默认 archive/**.md）")
    ap.add_argument("--depth", type=int, default=3,
                    help="最大检查跳数（默认 3；第 1 跳 = 待检文件自身的链接）")
    ap.add_argument("--json", help="输出 JSON 路径")
    args = ap.parse_args()
    if args.depth < 1:              # 跳数下界：--depth 0/-1 视为 1，避免与 help 口径不符
        args.depth = 1

    root = args.root
    docs = args.docs
    if not os.path.isdir(root) or not os.path.isdir(docs):
        print("[ERROR] --root 或 --docs 不是有效目录", file=sys.stderr)
        return 1

    link_re = re.compile(args.pattern)
    live = collect_live(root, args.live, DEFAULT_LIVE_DIRS + args.live_dir, [])

    # ---------------- 沿链遍历（BFS）：不再是「扫描面 × 一跳」 ----------------
    # 原实现只对 live 集内每个文件查它自己的链接、**不沿链下行**，于是 A→B→C 中
    # 「B→C」能否被覆盖取决于 B 是否恰好在扫描面内（实测 live 只有 A 时漏检且报 OK）。
    # 现改为：链接目标若仍是 .md 就入队继续解析；visited 用 realpath 去重（防环）；
    # depth 封顶防病态深链。
    resolved, broken_real, broken_tpl = 0, [], []
    seen = set()                      # (源文件键, 链接文本) 去重
    visited = set()                   # 已解析文件（realpath 键）
    hop_stat = {}                     # {跳数: {"files"/"resolved"/"broken"}}
    queue = [(f, 0) for f in live]
    while queue:
        f, depth = queue.pop(0)
        fkey = os.path.normcase(os.path.realpath(f))
        if fkey in visited:
            continue
        visited.add(fkey)
        try:
            text = open(f, encoding="utf-8", errors="replace").read()
        except OSError:
            continue
        stat = hop_stat.setdefault(depth + 1, {"files": 0, "resolved": 0, "broken": 0})
        stat["files"] += 1
        for m in set(link_re.findall(text)):
            key = (fkey, m)
            if key in seen:
                continue
            seen.add(key)
            target = os.path.join(docs, m)
            if os.path.exists(target):
                resolved += 1
                stat["resolved"] += 1
                # 跳数口径：live 集自身的链接 = 第 1 跳；层 k 文件的链接 = 第 k+1 跳。
                # 故「最多检查第 N 跳」⇒ 只解析层 0..N-1 的文件 ⇒ 入队条件 depth+1 < N。
                # 入队白名单宽于默认 pattern（含 .markdown）：默认下不可达，但 --pattern 可自定义。
                if (depth + 1 < args.depth and os.path.isfile(target)
                        and target.lower().endswith((".md", ".markdown"))):
                    queue.append((target, depth + 1))
            elif is_placeholder(m):
                broken_tpl.append((f, m, depth + 1))
            else:
                broken_real.append((f, m, depth + 1))
                stat["broken"] += 1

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

    print(heavy)
    print(" verify_routing · 归档路由可达性校验（沿链遍历）")
    print(" docs  = %s" % docs)
    print(" live  = %d    traversed = %d    depth <= %d"
          % (len(live), len(visited), args.depth))

    _sec(1, "计数")
    _data("resolved=%d  broken_real=%d  broken_placeholder=%d"
          % (resolved, len(broken_real), len(broken_tpl)))
    for h in sorted(hop_stat):
        s = hop_stat[h]
        _data("hop%-2d  源文件=%-4d resolved=%-4d broken=%d"
              % (h, s["files"], s["resolved"], s["broken"]))

    _sec(2, "真断链（M>0 → 不得宣告闭合）",
         ("%d 项" % len(broken_real)) if broken_real else "0 项（跳过）")
    for f, m, hop in broken_real:
        _data("- [BROKEN] hop=%d  %s  ->  %s" % (hop, f, m))

    _sec(3, "模板占位符（命名模板，不计真断链）",
         ("%d 项" % len(broken_tpl)) if broken_tpl else "0 项（跳过）")
    for f, m, hop in broken_tpl:
        _data("- [TPL]    hop=%d  %s  ->  %s" % (hop, f, m))

    if args.json:
        with open(args.json, "w", encoding="utf-8") as fh:
            json.dump({
                "scanned_files": len(live),
                "traversed_files": len(visited),
                "max_depth": args.depth,
                "by_hop": {str(h): hop_stat[h] for h in sorted(hop_stat)},
                "resolved": resolved,
                "broken_real": [{"file": a, "target": b, "hop": h}
                                for a, b, h in broken_real],
                "broken_placeholder": [{"file": a, "target": b, "hop": h}
                                       for a, b, h in broken_tpl],
            }, fh, ensure_ascii=False, indent=2)
        print("")
        print("[out] JSON -> %s" % args.json)

    # 结论块：最后打印，作为「一眼结论」。状态词仅在 AP_COLOR + isatty 时着色（默认不着色）。
    if broken_real:
        status, scol, code = "ERROR", C_ERR, 2
    else:
        status, scol, code = "OK", C_OK, 0
    print("")
    print(heavy)
    print(" 结论  %s%s%s" % (scol, status, C_OFF))
    print("   resolved=%d  broken_real=%d  broken_placeholder=%d  exit=%d"
          % (resolved, len(broken_real), len(broken_tpl), code))
    print(heavy)

    return code


if __name__ == "__main__":
    sys.exit(main())
