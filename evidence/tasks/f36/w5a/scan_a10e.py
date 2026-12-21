# -*- coding: utf-8 -*-
"""f36 · W5a · A-10e 静态单源扫描（只读，不改 start_dev.py）。

判据（checklist §三 A-10e / O-1）：
- 正则 `range\\(\\s*base\\s*,\\s*base\\s*\\+\\s*scan_limit` 命中 0；
- 三 token `scan_limit` / `base_fallback` / `source=scan` 命中均 0（大小写不敏感）；
- 红先证：改前片段（W8 保存的 start_dev.py:357 原文）同一正则必须命中 1。

输出：`static_scan_a10e.txt`（同目录）。
"""
from __future__ import annotations

import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
_START_DEV = os.path.join(_ROOT, "start_dev.py")
_PRESNAP = os.path.join(_ROOT, "test_reports", "f36", "w8",
                        "start_dev_presnap_excerpt.txt")
_OUT = os.path.join(HERE, "static_scan_a10e.txt")

REGEX = r"range\(\s*base\s*,\s*base\s*\+\s*scan_limit"
TOKENS = ("scan_limit", "base_fallback", "source=scan")


def scan(path: str) -> dict:
    with open(path, "r", encoding="utf-8") as fh:
        text = fh.read()
    lowered = text.lower()
    return {
        "path": path,
        "bytes": len(text.encode("utf-8")),
        "regex_hits": len(re.findall(REGEX, text, re.IGNORECASE)),
        "token_hits": {token: lowered.count(token) for token in TOKENS},
    }


def main() -> int:
    current = scan(_START_DEV)
    presnap = scan(_PRESNAP)
    ok = (
        current["regex_hits"] == 0
        and all(v == 0 for v in current["token_hits"].values())
        and presnap["regex_hits"] == 1
    )
    lines = [
        "# f36 W5a · A-10e 静态单源扫描（只读）",
        "# 正则: %s" % REGEX,
        "current_path=%s" % current["path"],
        "current_bytes=%d" % current["bytes"],
        "current_regex_hits=%d" % current["regex_hits"],
    ]
    for token, hits in current["token_hits"].items():
        lines.append("current_%s_hits=%d" % (token, hits))
    lines.extend([
        "presnap_path=%s" % presnap["path"],
        "presnap_bytes=%d" % presnap["bytes"],
        "presnap_regex_hits=%d" % presnap["regex_hits"],
        "verdict=%s" % ("PASS" if ok else "FAIL"),
        "",
        "# 器械自检：两个目标文件均存在且非空（观测动作确实发生）",
        "targets_exist=%s" % (os.path.exists(_START_DEV) and os.path.exists(_PRESNAP)),
        "targets_nonempty=%s" % (current["bytes"] > 0 and presnap["bytes"] > 0),
    ])
    body = "\n".join(lines) + "\n"
    with open(_OUT, "w", encoding="utf-8") as fh:
        fh.write(body)
    print(body)
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
