#!/usr/bin/env python3
"""产品面 opencode 名词扫描器（A0-COMPAT · F701）。

用途
----
FC-09「产品面扫描 0 命中」的机判工具。扫描**产品面**（渲染层 / i18n / 设置页 /
eureka 自有前端模块）中是否残留 opencode 名词；**排除**注释、文档与只读参考仓。

输出（stdout，纯 JSON）
-----------------------
    {"hits": [...], "count": int, "scanned_paths": [...], "timed_out": bool, "elapsed_ms": int}

hits 元素：{"path", "line", "column", "term", "category", "snippet"}

退出码
------
默认 0（信息性；便于在自检里如实记录 count）。加 ``--fail-on-hit`` 时
count > 0 返回 1，可直接作为 FC-09 闸门。

约束
----
- 不启实例、不发网络请求、只读文件。
- 代码级时间墙：默认整轮 ≤ 120s（``--deadline-s``），单文件 ≤ 2MB。
- 默认 scope 不含参考仓 ``opencode/``、node_modules、dist、测试与文档。
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
import time
from pathlib import Path
from typing import Iterable

# ---------------------------------------------------------------------------
# 词表：opencode / OpenCode / OPENCODE 及契约中列出的具体名词
# 顺序有意义：长词优先（非重叠最长匹配），避免 "opencode.json" 被拆成 "opencode"
# ---------------------------------------------------------------------------
TERM_PATTERN = re.compile(
    r"("
    r"\.local/share/opencode"
    r"|opencode-dev\.db"
    r"|opencode\.jsonc?"
    r"|OPENCODE_[A-Z0-9_]+"
    r"|@opencode-ai"
    r"|OpenCode"
    r"|OPENCODE"
    r"|opencode"
    r")"
)

CODE_EXTS = {".ts", ".tsx", ".js", ".jsx", ".mjs", ".cjs", ".vue", ".css", ".scss", ".html"}
JSON_EXTS = {".json"}
JSONC_EXTS = {".jsonc"}

EXCLUDED_DIR_PARTS = {
    "node_modules",
    "dist",
    "build",
    "out",
    ".git",
    "__tests__",
    "coverage",
}
EXCLUDED_FILE_SUFFIXES = (
    ".test.ts",
    ".test.tsx",
    ".test.js",
    ".spec.ts",
    ".spec.tsx",
    ".spec.js",
    ".d.ts",
    ".map",
    ".snap",
)
EXCLUDED_FILE_EXTS = {".md", ".mdx", ".txt", ".log", ".pyc"}

DEFAULT_DEADLINE_S = 120.0
MAX_FILE_BYTES = 2 * 1024 * 1024

REPO_ROOT = Path(__file__).resolve().parents[3]  # .../modules/<mod>/compat/scan_*.py -> repo root

DEFAULT_ROOTS = [
    "cherry-studio-v1.9/src/renderer/src",
    "modules/模块8_IDE协同面/src",
    "modules/模块12_集群树可视化/src",
]


class DeadlineExceeded(RuntimeError):
    pass


def _category(text: str) -> str:
    if text.startswith(".") or text.startswith("opencode.") or text.startswith("opencode-") or text.startswith("@"):
        # 具体名词（契约列举），归入其大小写形态
        if "OPENCODE" in text:
            return "OPENCODE"
        return "opencode"
    if text.isupper():
        return "OPENCODE"
    if text.startswith("OpenCode"):
        return "OpenCode"
    return "opencode"


def strip_c_like_comments(text: str) -> str:
    """移除 // 与 /* */ 注释，保留字符串字面量内容。

    保守实现：状态机跟踪 ' " ` 三种引号；模板字符串整体视为字符串
    （${} 内部的注释不会被剥离，属可接受的保守偏差——多报不漏报）。
    """
    out: list[str] = []
    i = 0
    n = len(text)
    quote: str | None = None
    while i < n:
        ch = text[i]
        nxt = text[i + 1] if i + 1 < n else ""
        if quote is not None:
            out.append(ch)
            if ch == "\\" and nxt:
                out.append(nxt)
                i += 2
                continue
            if ch == quote:
                quote = None
            i += 1
            continue
        if ch in ("'", '"', "`"):
            quote = ch
            out.append(ch)
            i += 1
            continue
        if ch == "/" and nxt == "/":
            while i < n and text[i] not in "\r\n":
                i += 1
            continue
        if ch == "/" and nxt == "*":
            i += 2
            while i < n and not (text[i] == "*" and i + 1 < n and text[i + 1] == "/"):
                if text[i] in "\r\n":
                    out.append(text[i])
                i += 1
            i += 2
            continue
        out.append(ch)
        i += 1
    return "".join(out)


def prepare_text(raw: str, ext: str) -> str:
    if ext in JSON_EXTS:
        return raw
    if ext in JSONC_EXTS or ext in CODE_EXTS:
        return strip_c_like_comments(raw)
    return raw


def iter_files(roots: Iterable[Path]) -> Iterable[Path]:
    for root in roots:
        if not root.exists():
            continue
        if root.is_file():
            yield root
            continue
        for dirpath, dirnames, filenames in os.walk(root):
            dirnames[:] = [d for d in dirnames if d not in EXCLUDED_DIR_PARTS]
            for name in filenames:
                p = Path(dirpath) / name
                if any(part in EXCLUDED_DIR_PARTS for part in p.parts):
                    continue
                if name.lower().endswith(EXCLUDED_FILE_SUFFIXES):
                    continue
                if p.suffix.lower() in EXCLUDED_FILE_EXTS:
                    continue
                if p.suffix.lower() not in CODE_EXTS | JSON_EXTS | JSONC_EXTS:
                    continue
                # 只读参考仓 opencode/ 永不入扫描面
                try:
                    rel_parts = p.resolve().relative_to(REPO_ROOT).parts
                except ValueError:
                    rel_parts = p.parts
                if rel_parts and rel_parts[0] == "opencode":
                    continue
                yield p


def scan(
    roots: list[Path],
    deadline_s: float = DEFAULT_DEADLINE_S,
) -> dict:
    start = time.monotonic()
    deadline = start + deadline_s
    hits: list[dict] = []
    scanned: list[str] = []
    timed_out = False

    for path in iter_files(roots):
        if time.monotonic() > deadline:
            timed_out = True
            break
        try:
            size = path.stat().st_size
        except OSError:
            continue
        if size > MAX_FILE_BYTES:
            continue
        try:
            raw = path.read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        text = prepare_text(raw, path.suffix.lower())
        scanned.append(str(path))
        line_starts = [0]
        for idx, ch in enumerate(text):
            if ch == "\n":
                line_starts.append(idx + 1)
        for m in TERM_PATTERN.finditer(text):
            pos = m.start()
            # 定位行/列
            lo, hi = 0, len(line_starts) - 1
            while lo < hi:
                mid = (lo + hi + 1) // 2
                if line_starts[mid] <= pos:
                    lo = mid
                else:
                    hi = mid - 1
            line_no = lo + 1
            col = pos - line_starts[lo] + 1
            line_end = text.find("\n", pos)
            if line_end == -1:
                line_end = min(len(text), pos + 200)
            snippet = text[max(0, pos - 40) : min(line_end, pos + 120)].strip()
            hits.append(
                {
                    "path": str(path),
                    "line": line_no,
                    "column": col,
                    "term": m.group(0),
                    "category": _category(m.group(0)),
                    "snippet": snippet,
                }
            )

    elapsed_ms = int((time.monotonic() - start) * 1000)
    hits.sort(key=lambda h: (h["path"], h["line"], h["column"]))
    return {
        "hits": hits,
        "count": len(hits),
        "scanned_paths": scanned,
        "timed_out": timed_out,
        "elapsed_ms": elapsed_ms,
    }


def main(argv: list[str] | None = None) -> int:
    # 统一 stdout 为 UTF-8：Windows 控制台默认 cp936，会让中文路径在
    # 下游以 utf-8 解析时解码失败（实测 UnicodeDecodeError）。
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except (AttributeError, OSError):
        pass

    ap = argparse.ArgumentParser(description="产品面 opencode 名词扫描器（A0-COMPAT / FC-09）")
    ap.add_argument("--root", action="append", default=None, help="扫描根（可重复；缺省 = 默认产品面三根）")
    ap.add_argument("--deadline-s", type=float, default=DEFAULT_DEADLINE_S, help="整轮时间墙秒（默认 120）")
    ap.add_argument("--fail-on-hit", action="store_true", help="count>0 时返回 1（FC-09 闸门用法）")
    ap.add_argument("--pretty", action="store_true", help="缩进输出")
    args = ap.parse_args(argv)

    roots = [Path(r) if os.path.isabs(r) else (REPO_ROOT / r) for r in (args.root or DEFAULT_ROOTS)]
    result = scan(roots, deadline_s=args.deadline_s)
    # ensure_ascii=True：输出恒为纯 ASCII JSON，避免 Windows 控制台代码页
    # （cp936）与下游 utf-8 解析之间的编码歧义。
    print(json.dumps(result, ensure_ascii=True, indent=2 if args.pretty else None))
    if args.fail_on_hit and result["count"] > 0:
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
