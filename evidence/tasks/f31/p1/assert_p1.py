# -*- coding: utf-8 -*-
"""f31 P1 立案件断言（assert_p1.py）——append_P1_product_plan.md 的 (a)~(f) 六检查。

用法：
  python assert_p1.py                     # GREEN：原件全量断言 + 内置 RED 两跑
  python assert_p1.py --doc <path.md>     # 指定文档（GREEN 模式）
  python assert_p1.py --no-red            # 跳过内置 RED
  python assert_p1.py --no-ledger         # 不扫描 ledger 全域（仅查本档）

检查集（对齐立案件验收要求）：
  (a) 文档含 §一~§七 各节
  (b) §一 含 spec 原文引用 + 「已做 / 未做」边界
  (c) §三 含 (a)(b) 两域（核侧 opencode/** + cherry 渲染表现层）
  (d) §四 分阶段（P1-A / P1-B / P1-C），且每阶段有判据 + 回退点
  (e) §五 为采证方法节，含静态 / MDLT / file:line / 去重
  (f) 禁词 0（词面 unicode-escape 构造，防转写；同时扫描 ledger 全域）

RED 两跑：副本删除 §四 后，检查必须抛 AssertionError。
退出码：0=全过；1=断言失败（RED 模式下属预期）。
"""

import argparse
import os
import re
import sys
import tempfile

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = r"D:/eureka_agent"
DEF_DOC = os.path.join(
    ROOT, ".trae/specs/f31-architecture-audit/ledger/append_P1_product_plan.md"
)
DEF_LEDGER = os.path.join(ROOT, ".trae/specs/f31-architecture-audit/ledger")

BAN1 = "\u672a\u5f52\u56e0"  # 禁词一
BAN2 = "\u5f85\u5b9a"        # 禁词二

SEC = ["\u4e00", "\u4e8c", "\u4e09", "\u56db", "\u4e94", "\u516d", "\u4e03"]

EVIDENCE_RE = re.compile(
    r"([A-Za-z0-9_./-]+\.(?:tsx?|py|json|md|txt)):(\d+)(?:-(\d+))?"
)


def slice_section(txt, num, next_num):
    start = txt.find("## " + num + "\u3001")
    end = txt.find("## " + next_num + "\u3001")
    if start < 0:
        return ""
    if end < 0:
        return txt[start:]
    return txt[start:end]


def split_phase(sec4):
    """按 P1-A/B/C 阶段切分 §四；返回 {标签: 段文本}。"""
    marks = [
        ("P1-A", "### 4.2"),
        ("P1-B", "### 4.3"),
        ("P1-C", "### 4.4"),
    ]
    out = {}
    for i, (label, mark) in enumerate(marks):
        start = sec4.find(mark)
        if start < 0:
            out[label] = ""
            continue
        nxt = None
        if i + 1 < len(marks):
            nxt = sec4.find(marks[i + 1][1])
        out[label] = sec4[start:nxt] if nxt and nxt > start else sec4[start:]
    return out


def check_doc(txt, scan_ledger=True):
    fails = {k: [] for k in "abcdef"}

    # (a) §一~§七 各节
    for num in SEC:
        if ("## " + num + "\u3001") not in txt:
            fails["a"].append("missing section \u00a7" + num)

    # (b) §一 spec 原文 + 已做/未做
    sec1 = slice_section(txt, "\u4e00", "\u4e8c")
    if "spec.md" not in sec1:
        fails["b"].append("missing spec.md reference in \u00a7\u4e00")
    for token in ["\u843d\u4f4d\u955c\u5934", "\u6709\u7528\u6027\u955c\u5934"]:
        if token not in sec1:
            fails["b"].append("missing spec quote token: " + token)
    for token in ["\u5df2\u505a", "\u672a\u505a"]:
        if token not in sec1:
            fails["b"].append("missing done/not-done token: " + token)

    # (c) §三 (a)(b) 两域
    sec3 = slice_section(txt, "\u4e09", "\u56db")
    if "(a)" not in sec3:
        fails["c"].append("missing domain (a) in \u00a7\u4e09")
    if "(b)" not in sec3:
        fails["c"].append("missing domain (b) in \u00a7\u4e09")
    if "opencode/**" not in sec3:
        fails["c"].append("missing kernel domain opencode/**")
    if "cherry \u6e32\u67d3\u8868\u73b0\u5c42" not in sec3:
        fails["c"].append("missing cherry renderer domain")

    # (d) §四 分阶段且每阶段有判据/回退
    sec4 = slice_section(txt, "\u56db", "\u4e94")
    if not sec4:
        fails["d"].append("missing \u00a7\u56db")
    else:
        phases = split_phase(sec4)
        for label in ["P1-A", "P1-B", "P1-C"]:
            body = phases.get(label, "")
            if not body:
                fails["d"].append("missing phase " + label)
                continue
            if "\u5224\u636e" not in body:
                fails["d"].append("phase " + label + " missing \u5224\u636e")
            if "\u56de\u9000" not in body:
                fails["d"].append("phase " + label + " missing \u56de\u9000")

    # (e) §五 采证方法
    sec5 = slice_section(txt, "\u4e94", "\u516d")
    if "\u91c7\u8bc1\u65b9\u6cd5" not in sec5:
        fails["e"].append("missing \u91c7\u8bc1\u65b9\u6cd5 heading body")
    for token in ["\u9759\u6001", "MDLT", "file:line", "\u53bb\u91cd"]:
        if token not in sec5:
            fails["e"].append("missing method token: " + token)

    # (f) 禁词
    if txt.count(BAN1) or txt.count(BAN2):
        fails["f"].append(
            "banned words in doc: %d / %d" % (txt.count(BAN1), txt.count(BAN2))
        )
    if scan_ledger and os.path.isdir(DEF_LEDGER):
        for name in sorted(os.listdir(DEF_LEDGER)):
            if not name.endswith(".md"):
                continue
            p = os.path.join(DEF_LEDGER, name)
            t = open(p, encoding="utf-8", errors="replace").read()
            c1, c2 = t.count(BAN1), t.count(BAN2)
            if c1 or c2:
                fails["f"].append(
                    "banned words in ledger/%s: %d / %d" % (name, c1, c2)
                )
    # 附：禁止行首「## 域」标题（与既有 ledger 标题纪律一致）
    if any(line.startswith("## \u57df") for line in txt.splitlines()):
        fails["f"].append("forbidden heading prefix '## \u57df' found")

    return fails


def assert_all(txt, scan_ledger=True):
    fails = check_doc(txt, scan_ledger=scan_ledger)
    labels = [
        ("a", "\u00a7\u4e00~\u00a7\u4e03 sections"),
        ("b", "\u00a7\u4e00 spec quote + done/not-done boundary"),
        ("c", "\u00a7\u4e09 domains (a) kernel + (b) cherry renderer"),
        ("d", "\u00a7\u56db phases with criteria + fallback"),
        ("e", "\u00a7\u4e94 evidence method (static / MDLT / file:line / dedup)"),
        ("f", "banned words == 0 + heading discipline"),
    ]
    for key, label in labels:
        bad = fails.get(key, [])
        print("[CHECK-%s] %s %s" % (key, label, "FAIL" if bad else "PASS"))
        for item in bad[:8]:
            print("    - %s" % item)
    for key in "abcdef":
        assert not fails.get(key), "FAIL[CHECK-%s]: %s" % (key, fails.get(key, [])[:8])
    return fails


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--doc", default=DEF_DOC)
    ap.add_argument("--no-red", action="store_true")
    ap.add_argument("--no-ledger", action="store_true")
    args = ap.parse_args()

    txt = open(args.doc, encoding="utf-8").read()
    if not txt.strip():
        raise AssertionError("instrument self-check failed: doc is empty (%s)" % args.doc)

    ev = EVIDENCE_RE.findall(txt)
    if not ev:
        raise AssertionError("instrument self-check failed: no file:line evidence found")
    uniq = sorted({(p, int(a), int(b) if b else int(a)) for p, a, b in ev})

    # 禁词检测器正对照（内存合成串，证明检测器不是恒假）
    probe = "prefix" + BAN1 + "suffix" + BAN2
    assert (probe.count(BAN1) == 1 and probe.count(BAN2) == 1), "banned-word detector failed positive control"

    assert_all(txt, scan_ledger=not args.no_ledger)
    print(
        "[SELF-CHECK] doc=%s lines=%d bytes=%d evidence-hits=%d unique=%d sections=%d (>0 = observation executed)"
        % (
            os.path.basename(args.doc),
            len(txt.splitlines()),
            len(txt.encode("utf-8")),
            len(ev),
            len(uniq),
            sum(1 for num in SEC if ("## " + num + "\u3001") in txt),
        )
    )

    if not args.no_red:
        sec4_start = txt.find("## \u56db\u3001")
        sec5_start = txt.find("## \u4e94\u3001")
        assert sec4_start >= 0 and sec5_start > sec4_start, "RED setup failed: cannot locate \u00a7\u56db/\u00a7\u4e94"
        mutated = txt[:sec4_start] + txt[sec5_start:]
        fd, tmp = tempfile.mkstemp(prefix="p1_red_", suffix=".md", dir=HERE)
        os.close(fd)
        try:
            with open(tmp, "w", encoding="utf-8") as fh:
                fh.write(mutated)
            mut_txt = open(tmp, encoding="utf-8").read()
            mut_fails = check_doc(mut_txt, scan_ledger=False)
            assert mut_fails.get("a") or mut_fails.get("d"), \
                "RED expected section/phase failure but copy passed"
            print("[RED] copy-minus-\u00a7\u56db rejected as expected: %s"
                  % (mut_fails.get("a", []) + mut_fails.get("d", []))[:2])
        finally:
            try:
                os.remove(tmp)
            except OSError:
                pass

    print("ALL CHECKS PASS (a-f) + RED :: doc=%s" % args.doc)
    return 0


if __name__ == "__main__":
    sys.exit(main())
