# -*- coding: utf-8 -*-
"""f23 B0 前置批 主线复算验证（通道 A 断言 + 器械自检 + 红先证两跑制）

用法:
  python verify_b0.py selfcheck   # 器械自检（观测动作发生性断言）—— 二跑共用
  python verify_b0.py red         # 红先证第一跑：反事实断言，期望 AssertionError
  python verify_b0.py green       # 红先证第二跑：正向断言，期望全部通过
"""
import hashlib
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")

ROOT = Path(r"d:\eureka_agent")

# ============ 器械自检（观测动作发生性断言） ============
def selfcheck():
    print("=== 器械自检（观测动作发生性断言） ===")
    pairs = [(i, ROOT / ".trae" / "rules" / f"rules-{i}.md",
              ROOT / ".opencode" / "rules" / f"rules-{i}.md") for i in range(9)]
    n_exist = sum(1 for _, a, b in pairs if a.exists() and b.exists())
    print(f"[selfcheck] rules 双本文件存在数 = {n_exist}/9 对（=18/18 文件）")
    skills_dir = ROOT / ".opencode" / "skills"
    skill_dirs = sorted(d.name for d in skills_dir.iterdir() if d.is_dir())
    print(f"[selfcheck] skills 目录枚举数 = {len(skill_dirs)}（>0: {len(skill_dirs) > 0}）")
    # 观测动作发生性：hash 实际计算非空
    h = hashlib.sha256(pairs[0][1].read_bytes()).hexdigest()
    print(f"[selfcheck] 抽样 hash 计算非空: {len(h) == 64}")
    return pairs, skill_dirs


# ============ R-00 ledger 登记值（前 12 位）+ S-00 分类清单 ============
R00_EXPECTED = {
    0: ("01A9ADFCB6EB", "3145F7F47868", "DIFF"),
    1: ("30F74BB32919", "8E5B0109B10D", "DIFF"),
    2: ("3D90CD16DBB8", "3D90CD16DBB8", "SAME"),
    3: ("658870F14AD9", "658870F14AD9", "SAME"),
    4: ("718E0B1CA755", "718E0B1CA755", "SAME"),
    5: ("36B78A232D3D", "F6A9BA42195A", "DIFF"),
    6: ("7D3DC8AA71A5", "7D3DC8AA71A5", "SAME"),
    7: ("DAADFBA88BFC", "9DD530ADC890", "DIFF"),
    8: ("EF92DF10E337", "EF92DF10E337", "SAME"),
}
S00_AC_S = [
    "s0101-requirement-closure-structuring", "s0102-generating-multiple-schemes",
    "s0103-merging-schemes", "s0201-generating-global-contracts",
    "s0202-generating-stable-mocks", "s0203-topology-based-module-splitting",
    "s0301-generating-agent-rules", "s0401-safe-file-writing",
    "s0402-frontend-triple-gate", "s0601-adapting-contract-changes",
    "s0602-scanning-technical-debt",
]
S00_AC_METHOD = [
    "acp-skill-creator-6-1", "anchor-purification", "cross-branch-coordination",
    "popper-sword", "popper-sword-agent", "popper-sword-coding",
    "trae-to-opencode-migration",
]
S00_NON_AC = [
    "gsap-core", "gsap-frameworks", "gsap-performance", "gsap-plugins", "gsap-react",
    "gsap-scrolltrigger", "gsap-timeline", "gsap-utils", "impeccable",
    "performance-lowering-meta", "technical-writing-friction-diagnostics",
]


def sha12(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest().upper()[:12]


def run_red(pairs, skill_dirs):
    print("=== RED 跑（反事实断言 · 期望 AssertionError） ===")
    ok = True
    try:
        a, b = sha12(pairs[2][1]), sha12(pairs[2][2])
        assert a != b, "RED#1 反事实：rules-2 断言为 DIFF（实际 SAME）→ 应触发 AssertionError"
        print("[RED#1] 未触发（异常！判据可能恒真）"); ok = False
    except AssertionError as e:
        print(f"[RED#1] AssertionError 如期触发 → 判据可红 ✔（{e}）")
    try:
        assert len(skill_dirs) == 30, f"RED#2 反事实：断言 skills 目录数 = 30（实际 {len(skill_dirs)}）"
        print("[RED#2] 未触发（异常！判据可能恒真）"); ok = False
    except AssertionError as e:
        print(f"[RED#2] AssertionError 如期触发 → 判据可红 ✔（{e}）")
    print(f"[RED] 判定 = {'判据非恒真（两 RED 均如期红）' if ok else '异常：存在恒真判据'}")
    return ok


def run_green(pairs, skill_dirs):
    print("=== GREEN 跑（正向断言 · 期望全绿） ===")
    failures = []
    for i, a, b in pairs:
        ha, hb = sha12(a), sha12(b)
        ea, eb, verd = R00_EXPECTED[i]
        verd_actual = "DIFF" if ha != hb else "SAME"
        ok = (ha == ea and hb == eb and verd_actual == verd)
        print(f"[GREEN] rules-{i}: {ha}|{hb}|{verd_actual}  vs ledger {ea}|{eb}|{verd} -> {'OK' if ok else 'MISMATCH'}")
        if not ok:
            failures.append(i)
    if failures:
        print(f"[GREEN] R-00 复算 MISMATCH: {failures}"); return False
    print("[GREEN] R-00 复算：9/9 与 ledger 登记一致 ✔")

    n = len(skill_dirs)
    print(f"[GREEN] S-00 目录计数 = {n}（ledger/规划 = 29）-> {'OK' if n == 29 else 'MISMATCH'}")
    if n != 29:
        return False
    missing = []
    for name in S00_AC_S + S00_AC_METHOD + S00_NON_AC:
        if name not in skill_dirs:
            missing.append(name)
    print(f"[GREEN] S-00 分类清单 29 项逐一存在 -> {'OK' if not missing else 'MISSING: ' + str(missing)}")
    extra = [d for d in skill_dirs if d not in (S00_AC_S + S00_AC_METHOD + S00_NON_AC)]
    print(f"[GREEN] S-00 无多余目录 -> {'OK' if not extra else 'EXTRA: ' + str(extra)}")
    if missing or extra:
        return False
    print("[GREEN] 全部断言通过 ✔")
    return True


if __name__ == "__main__":
    mode = sys.argv[1] if len(sys.argv) > 1 else "selfcheck"
    if mode == "selfcheck":
        selfcheck()
    elif mode == "red":
        pairs, skill_dirs = selfcheck()
        ok = run_red(pairs, skill_dirs)
        sys.exit(0 if ok else 1)
    elif mode == "green":
        pairs, skill_dirs = selfcheck()
        ok = run_green(pairs, skill_dirs)
        sys.exit(0 if ok else 1)
    else:
        print(f"unknown mode: {mode}"); sys.exit(2)
