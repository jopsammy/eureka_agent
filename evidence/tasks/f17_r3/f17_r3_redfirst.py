# -*- coding: utf-8 -*-
"""F17 R3 红先证两跑制（检出器判据区分力；器械自检 I7 配套）。

两跑制（AGENTS.md §4.13 红先证全案强制 + popper-sword 先红后绿）：
  RED   = 反事实断言（故意断言错的期望）→ 期望 AssertionError（exit=1）——证判据能红非恒真
  GREEN = 正向断言 → 期望全过（exit=0）——证判据在真实数据上的区分力

RED 断言集（每条都必须 AssertionError；任何一条未抛 = 判据恒真/失效 = 红）：
  R1  注入轮 X*.r4 不检出悬挂（反事实）
  R2  A5-r4（R1 自然悬挂轮）不检出（反事实）
  R3  B2-r3（R1 实测 4821 帧翻涌轮）不触发 F1（反事实）
  R4  A5-r1（R2 判塌缩轮，57 deltas→1 送显极值族）不触发 F2（反事实）
GREEN 断言集：
  G1  全部注入轮（X* r4，inject 在场）hang_detected == True（检出率 100%）
  G2  A5-r4 hang_detected == True（降级口径，R2 已定性外部参照）
  G3  全部正常完成轮（done 非 None）hang_detected == False（误报 = 0）
  G4  B2-r3 F1 触发 ∧ A1-A3 全轮 F1 不触发（翻涌分离）
  G5  F2 触发轮数 == 8（与 R2 独立分析「8/75 轮塌缩」双源一致）
  G6  X*.r4 snap_hist 内 processing 持续段 ≥ 60s（强形态本身可复算——非仅检出器自说）
"""
import sys
from pathlib import Path

HERE = Path(r"d:\eureka_agent\test_reports\f17_r3")
sys.path.insert(0, str(HERE))
import f17_r3_detector as det  # noqa: E402


def rows_by(results, tag, rnd):
    for r in results:
        if r["tag"] == tag and r["round"] == rnd:
            return r
    return None


def _cf_is_false(v, label):
    """反事实断言：断言 v is False（错误的期望）。v 为 True ⇒ AssertionError = 判据能红（期望）。"""
    assert v is False, f"{label}: counterfactual expected False, got True (判据有区分力)"


def _cf_is_true(v, label):
    """反事实断言：断言 v is True（错误的期望）。v 为 False ⇒ AssertionError = 判据能红（期望）。"""
    assert v is True, f"{label}: counterfactual expected True, got False (判据有区分力)"


def run_red(results):
    errs = []

    def expect_assert(fn, label):
        try:
            fn()
            errs.append(f"{label}: 反事实断言未抛 AssertionError（判据恒真/漏检——红先证不成立）")
        except AssertionError:
            pass  # 期望路径：反事实被真实数据击败 = 判据能红

    inj_rows = [r for r in results if r["injected"]]
    for r in inj_rows:
        expect_assert(lambda rr=r: _cf_is_false(rr["hang_detected"], f"{rr['tag']}r{rr['round']}"),
                      f"R1 {r['tag']}r{r['round']} 注入轮反查不检出")
    a5r4 = rows_by(results, "A5", 4)
    if a5r4 is not None:
        expect_assert(lambda: _cf_is_false(a5r4["hang_detected"], "A5-r4"), "R2 A5-r4")
    b2r3 = rows_by(results, "B2", 3)
    if b2r3 is not None:
        expect_assert(lambda: _cf_is_false((b2r3["f1"] or {}).get("trigger"), "B2-r3-F1"), "R3 B2-r3-F1")
    a5r1 = rows_by(results, "A5", 1)
    if a5r1 is not None:
        expect_assert(lambda: _cf_is_false((a5r1.get("f2") or {}).get("trigger"), "A5-r1-F2"), "R4 A5-r1-F2")
    if not inj_rows:
        errs.append("R1: 无注入轮数据（X run 未完成？）——红先证无法执行")
    return errs


def run_green(results):
    errs = []
    # G1 注入轮全检出
    inj = [r for r in results if r["injected"]]
    for r in inj:
        if not r["hang_detected"]:
            errs.append(f"G1: 注入轮 {r['tag']}r{r['round']} 未检出（漏报）")
    if not inj:
        errs.append("G1: 无注入轮数据")
    # G2 A5-r4
    a5r4 = rows_by(results, "A5", 4)
    if a5r4 is None or not a5r4["hang_detected"]:
        errs.append("G2: A5-r4 未检出（降级口径失效）")
    # G3 正常轮零误报
    for r in results:
        if r["done"] and r["hang_detected"]:
            errs.append(f"G3: 正常轮误报 {r['tag']}r{r['round']}（D 判据假红）")
    # G4 B2-r3 F1 ∧ A1-A3 全轮无 F1
    b2r3 = rows_by(results, "B2", 3)
    if b2r3 is None or not (b2r3["f1"] or {}).get("trigger"):
        errs.append("G4a: B2-r3 F1 未触发（翻涌漏检）")
    for r in results:
        if r["tag"] in ("A1", "A2", "A3") and (r["f1"] or {}).get("trigger"):
            errs.append(f"G4b: A 臂正常轮 F1 误报 {r['tag']}r{r['round']}")
    # G5 F2 == 8
    f2n = sum(1 for r in results if r.get("f2") and r["f2"].get("eval") and r["f2"].get("trigger"))
    if f2n != 8:
        errs.append(f"G5: F2 触发 {f2n} 轮 ≠ R2 独立结论 8 轮（双源不一致）")
    # G6 注入轮 processing 持续 ≥ 60s（直接从 run json 复算，不经检出器 D 判据）
    import json
    for p in sorted(HERE.glob("run_X*.json")):
        d = json.loads(p.read_text(encoding="utf-8"))
        for rrec in d.get("rounds", []):
            if not rrec.get("inject"):
                continue
            sh = rrec.get("snap_hist") or []
            proc = [x["t"] for x in sh if x.get("st") == "processing"]
            dur = (max(proc) - min(proc)) if len(proc) >= 2 else 0
            if dur < 60:
                errs.append(f"G6: {p.stem} r{rrec['i']} processing 段仅 {dur:.1f}s（<60s，强形态未成立）")
    return errs


def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else "GREEN"
    results = det.detect()
    if mode == "RED":
        errs = run_red(results)
        print(f"[RED] 反事实断言 {len(errs)} 条未按期望失败" if errs else "[RED] 全部反事实断言按期望 AssertionError ✓")
        for e in errs:
            print("  -", e)
        return 1 if errs else 0
    errs = run_green(results)
    print(f"[GREEN] {len(errs)} 条失败" if errs else "[GREEN] 全部正向断言通过 ✓")
    for e in errs:
        print("  -", e)
    return 1 if errs else 0


if __name__ == "__main__":
    sys.exit(main())
