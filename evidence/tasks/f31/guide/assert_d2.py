# -*- coding: utf-8 -*-
"""f31 D2 方案件断言（assert_d2.py）——plan_cherry_guide_cut.md 的 (a)~(f) 六检查。

用法：
  python assert_d2.py                     # GREEN：真实方案件全量断言 + 自动 RED 两跑
  python assert_d2.py --doc <path.md>     # 指定文档（GREEN 模式）
  python assert_d2.py --no-red            # 跳过内置 RED 两跑

检查集：
  (a) 文档含 §〇~§六 各节（至少 §一~§五 齐）
  (b) file:line 证据 >= 5 处，且可解析的全路径证据目标存在、行号在文件行数内
  (c) 切除方案 >= 3 档（(a)/(b)/(c) 三个三级标题）
  (d) 「不碍 MDLT」判据节存在，且含可机判条目（textarea / NO_TEXTAREA / FILLED / ENTER_SENT / 红先证）
  (e) 边界判定节存在，且给出「边界内可实施」或「需闸门」结论
  (f) 禁词命中 == 0（词面 unicode-escape 构造，防转写）；ledger 全域一并扫描
RED 两跑：副本删除 §三 后，检查必须抛 AssertionError。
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
DEF_DOC = os.path.join(ROOT, ".trae/specs/f31-architecture-audit/ledger/plan_cherry_guide_cut.md")
DEF_LEDGER = os.path.join(ROOT, ".trae/specs/f31-architecture-audit/ledger")

BAN1 = "\u672a\u5f52\u56e0"
BAN2 = "\u5f85\u5b9a"

SECTIONS = ["\u4e00", "\u4e8c", "\u4e09", "\u56db", "\u4e94"]  # 一..五

EVIDENCE_RE = re.compile(
    r"(?<![\w/])((?:[A-Za-z0-9_.-]+/)+[A-Za-z0-9_.-]+\.(?:tsx?|py|json|md)):(\d+)(?:-(\d+))?"
)

VERIFY_ROOTS = ("cherry-studio-v1.9/", "test_reports/")

OPTION_HEADS = ["### (a)", "### (b)", "### (c)"]


def resolve_path(rel):
    """把文档里的相对路径解析到工程根；仅校验已知根前缀，跳过省略号/局部相对路径。"""
    if "..." in rel or rel.startswith("/"):
        return None
    if not rel.startswith(VERIFY_ROOTS):
        return None
    return os.path.join(ROOT, rel.replace("/", os.sep))


def check_doc(txt, doc_path, scan_ledger=True):
    fails = {"a": [], "b": [], "c": [], "d": [], "e": [], "f": []}

    # (a) 节存在
    for sec in SECTIONS:
        if ("## " + sec) not in txt:
            fails["a"].append("missing section %s" % sec)

    # (b) file:line 证据
    ev = EVIDENCE_RE.findall(txt)
    uniq = sorted({(p, int(a), int(b) if b else int(a)) for p, a, b in ev})
    if len(uniq) < 5:
        fails["b"].append("evidence file:line count=%d expected>=5" % len(uniq))
    checked = 0
    for rel, start, end in uniq:
        p = resolve_path(rel)
        if p is None:
            continue
        if not os.path.isfile(p):
            fails["b"].append("evidence target missing: %s" % rel)
            continue
        try:
            n = sum(1 for _ in open(p, encoding="utf-8", errors="replace"))
        except OSError as exc:
            fails["b"].append("evidence target unreadable: %s (%s)" % (rel, exc))
            continue
        if start < 1 or end > n or end < start:
            fails["b"].append("line out of range: %s:%d-%d (file has %d)" % (rel, start, end, n))
        else:
            checked += 1

    # (c) 三档方案
    for head in OPTION_HEADS:
        if head not in txt:
            fails["c"].append("missing option head: %s" % head)
    if "\u63a8\u8350" not in txt:
        fails["c"].append("missing recommendation marker")

    # (d) 不碍 MDLT 判据节
    if "\u4e0d\u788d MDLT" not in txt:
        fails["d"].append("missing MDLT criterion section")
    for token in ["textarea", "NO_TEXTAREA", "FILLED", "ENTER_SENT", "\u7ea2\u5148\u8bc1"]:
        if token not in txt:
            fails["d"].append("missing machine-check token: %s" % token)

    # (e) 边界判定节
    if "\u8fb9\u754c\u5224\u5b9a" not in txt:
        fails["e"].append("missing boundary judgment section")
    if ("\u8fb9\u754c\u5185\u53ef\u5b9e\u65bd" not in txt) and ("\u9700\u95f8\u95e8" not in txt):
        fails["e"].append("missing boundary conclusion (inside/needs-gate)")

    # (f) 禁词
    if txt.count(BAN1) or txt.count(BAN2):
        fails["f"].append("banned words in doc: %d / %d" % (txt.count(BAN1), txt.count(BAN2)))
    if scan_ledger and os.path.isdir(DEF_LEDGER):
        for name in sorted(os.listdir(DEF_LEDGER)):
            if not name.endswith(".md"):
                continue
            p = os.path.join(DEF_LEDGER, name)
            t = open(p, encoding="utf-8", errors="replace").read()
            c1, c2 = t.count(BAN1), t.count(BAN2)
            if c1 or c2:
                fails.setdefault("f", []).append("banned words in ledger/%s: %d / %d" % (name, c1, c2))

    return fails, len(uniq), checked


def run(txt, doc_path, scan_ledger=True, verbose=True):
    fails, ev_count, checked = check_doc(txt, doc_path, scan_ledger=scan_ledger)
    if verbose:
        labels = [
            ("a", "sections §一~§五"),
            ("b", "file:line evidence (n=%d, path-verified=%d)" % (ev_count, checked)),
            ("c", "plan options (a)/(b)/(c) + recommendation"),
            ("d", "not-blocking-MDLT criteria (machine-checkable)"),
            ("e", "boundary judgment"),
            ("f", "banned words == 0"),
        ]
        for key, label in labels:
            bad = fails.get(key, [])
            print("[CHECK-%s] %s %s" % (key, label, "FAIL" if bad else "PASS"))
            for item in bad[:6]:
                print("    - %s" % item)
    for key in ("a", "b", "c", "d", "e", "f"):
        assert not fails.get(key), "FAIL[CHECK-%s]: %s" % (key, fails.get(key, [])[:6])
    return ev_count, checked


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--doc", default=DEF_DOC)
    ap.add_argument("--no-red", action="store_true")
    ap.add_argument("--no-ledger", action="store_true")
    args = ap.parse_args()

    txt = open(args.doc, encoding="utf-8").read()
    if not txt.strip():
        raise AssertionError("instrument self-check failed: doc is empty (%s)" % args.doc)

    ev_count, checked = run(txt, args.doc, scan_ledger=not args.no_ledger)
    print("[SELF-CHECK] doc=%s lines=%d evidence-hits=%d path-verified=%d (>0 = observation executed)"
          % (os.path.basename(args.doc), len(txt.splitlines()), ev_count, checked))

    if not args.no_red:
        start = txt.find("## \u4e09\u3001")
        end = txt.find("## \u56db\u3001")
        assert start >= 0 and end > start, "RED setup failed: cannot locate §三/§四"
        mutated = txt[:start] + txt[end:]
        fd, tmp = tempfile.mkstemp(prefix="d2_red_", suffix=".md", dir=HERE)
        os.close(fd)
        try:
            with open(tmp, "w", encoding="utf-8") as fh:
                fh.write(mutated)
            mut_txt = open(tmp, encoding="utf-8").read()
            mut_fails, _, _ = check_doc(mut_txt, tmp, scan_ledger=False)
            assert mut_fails.get("c"), "RED expected CHECK-c failure but copy passed"
            print("[RED] copy-minus-§三 rejected as expected: %s" % mut_fails["c"][:2])
        finally:
            try:
                os.remove(tmp)
            except OSError:
                pass

    print("ALL CHECKS PASS (a-f) + RED :: doc=%s" % args.doc)
    return 0


if __name__ == "__main__":
    sys.exit(main())
