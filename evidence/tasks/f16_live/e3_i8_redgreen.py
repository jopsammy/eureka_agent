"""F16 E3 SubTask 3.4-I8：红先证承重四步（判据 = J3「何时上屏」口径）。

四步：
  ① GREEN    —— 正常跑（observer 注册）→ 口径断言全过。
  ② RED      —— 对 GREEN 数据做反事实断言，期望 AssertionError（证判据非恒真）。
  ③ 消融回红 —— 摘除 observer 注册（--no-observers，缓冲置空）重跑 → 「何时上屏」判据须回红
                 （A/B status=indeterminate_*；同时送显帧>0 + rAF>0 + 时钟桥一致，排除「页面静止」解释）。
  ④ 复绿     —— 还原 observer 注册重跑 → 断言全过（证还原完整）。

窗口标定（写死注释，可复算）：
  - latency_B 下界 = block_ms × 0.9 = 540ms：注入同步阻塞 600ms，t_paint 必 ≥ t0+600，
    减时钟量化余量取 0.9 安全系数。
  - latency 上界 = 5000ms：阻塞时长 ×8 调度余量（本实例实测 B=612.2ms）。
  - latency_A 上界 = 500ms：刷新预算 8.33ms × 60（实测 33.8ms ≈ 4 帧，×15 安全系数覆盖主线程繁忙）。

产出：e3_i8_redgreen.json + e3_i8_redgreen.md；复用 green 数据文件 e3_onscreen_i8*.json。
"""
import asyncio
import json
import time

from e1_cdp_lib import log
from e3_onscreen_criterion import main as criterion_main

BLOCK_MS = 600


def expect_assert(fn, name, evidence):
    try:
        fn()
    except AssertionError as e:
        evidence.append({"step": name, "expected": "AssertionError", "got": "AssertionError",
                         "detail": str(e), "verdict": "PASS"})
        log(f"  [{name}] AssertionError as expected: {e}")
        return True
    evidence.append({"step": name, "expected": "AssertionError", "got": "no error",
                     "verdict": "FAIL"})
    log(f"  [{name}] FAIL: no AssertionError")
    return False


def green_assertions(out, tag, evidence, step):
    c, i7 = out["criterion"], out["i7_selfcheck"]
    A, B = c["markers"]["A"], c["markers"]["B"]
    checks = [
        ("i7_pass", i7["pass"]),
        ("bridge_consistent", c["clock_bridge"]["consistent"]),
        ("A_status_ok", A.get("status") == "ok"),
        ("B_status_ok", B.get("status") == "ok"),
        ("A_latency_bounds", A.get("latency_ms") is not None and 0 <= A["latency_ms"] < 500),
        ("B_latency_bounds", B.get("latency_ms") is not None and BLOCK_MS * 0.9 <= B["latency_ms"] < 5000),
        ("B_distinction_evidence", len(B.get("frames_initiated_not_painted", [])) >= 1),
        ("presented>0", c["presented"]["count"] > 0),
    ]
    ok = all(v for _, v in checks)
    evidence.append({"step": step, "tag": tag, "checks": [{"k": k, "pass": bool(v)} for k, v in checks],
                     "verdict": "PASS" if ok else "FAIL",
                     "key_numbers": {"A_latency_ms": A.get("latency_ms"), "B_latency_ms": B.get("latency_ms"),
                                     "A_paint_delay_ms": A.get("paint_delay_ms"),
                                     "B_paint_delay_ms": B.get("paint_delay_ms"),
                                     "presented": c["presented"]["count"],
                                     "offsets": c["clock_bridge"]["offsets"]}})
    log(f"  [{step}] verdict={'PASS' if ok else 'FAIL'} checks={[(k, bool(v)) for k, v in checks]}")
    return ok


def _assert(cond, msg):
    if not cond:
        raise AssertionError(msg)


def red_counterfactual(out, evidence):
    c = out["criterion"]
    A, B = c["markers"]["A"], c["markers"]["B"]
    ok = True
    ok &= expect_assert(lambda: _assert(A["latency_ms"] < 0, "counterfactual held: A latency NOT < 0"),
                        "RED1_A_latency<0", evidence)
    ok &= expect_assert(lambda: _assert(B["latency_ms"] < 100, "counterfactual held: B latency NOT < 100ms"),
                        "RED2_B_latency<100ms", evidence)
    ok &= expect_assert(lambda: _assert(c["presented"]["count"] == 0, "counterfactual held: presented NOT == 0"),
                        "RED3_presented==0", evidence)
    ok &= expect_assert(lambda: _assert(not c["clock_bridge"]["consistent"], "counterfactual held: bridge consistent"),
                        "RED4_bridge_inconsistent", evidence)
    return ok


def ablation_assertions(out, tag, evidence):
    c = out["criterion"]
    A, B = c["markers"]["A"], c["markers"]["B"]
    checks = [
        ("A_back_red", str(A.get("status", "")).startswith("indeterminate")),
        ("B_back_red", str(B.get("status", "")).startswith("indeterminate")),
        ("presented_still>0", c["presented"]["count"] > 0),
        ("raf_still>0", (out["i7_selfcheck"]["numbers"].get("raf") or 0) > 0),
        ("bridge_still_consistent", c["clock_bridge"]["consistent"]),
    ]
    ok = all(v for _, v in checks)
    evidence.append({"step": "③消融回红", "tag": tag,
                     "checks": [{"k": k, "pass": bool(v)} for k, v in checks],
                     "verdict": "PASS" if ok else "FAIL",
                     "A_status": A.get("status"), "B_status": B.get("status"),
                     "attribution": "送显帧与时钟桥仍在 ⇒ 回红归因于 observer 注册摘除（承重点），非页面静止"})
    log(f"  [③消融] verdict={'PASS' if ok else 'FAIL'} A={A.get('status')} B={B.get('status')}")
    return ok


async def run():
    import sys
    evidence = []
    log("=== I8 step ① GREEN ===")
    sys.argv = ["e3_onscreen_criterion.py", "--dur", "9", "--tag", "i8green"]
    g = await criterion_main()
    r1 = green_assertions(g, "i8green", evidence, "①GREEN")

    log("=== I8 step ② RED（反事实断言，期望 AssertionError）===")
    r2 = red_counterfactual(g, evidence)

    log("=== I8 step ③ 消融回红（摘除 observer 注册）===")
    sys.argv = ["e3_onscreen_criterion.py", "--dur", "9", "--tag", "i8ablation", "--no-observers"]
    ab = await criterion_main()
    r3 = ablation_assertions(ab, "i8ablation", evidence)

    log("=== I8 step ④ 复绿（还原 observer 注册）===")
    sys.argv = ["e3_onscreen_criterion.py", "--dur", "9", "--tag", "i8restore"]
    rs = await criterion_main()
    r4 = green_assertions(rs, "i8restore", evidence, "④复绿")

    overall = all([r1, r2, r3, r4])
    doc = {"ts": time.strftime("%Y-%m-%d %H:%M:%S"), "block_ms": BLOCK_MS,
           "four_steps": {"green": r1, "red": r2, "ablation_back_red": r3, "restore_green": r4},
           "overall": overall, "evidence": evidence,
           "calibration": {
               "B_latency_lower": "block_ms×0.9=540ms（注入同步阻塞600ms；t_paint≥t0+600减时钟量化余量）",
               "latency_upper": "5000ms（阻塞×8调度余量）",
               "A_latency_upper": "500ms=刷新预算8.33ms×60（实测~34ms，×15安全系数）"}}
    with open("e3_i8_redgreen.json", "w", encoding="utf-8") as f:
        json.dump(doc, f, ensure_ascii=False, indent=1)

    lines = ["# E3 I8 红先证承重四步（判据 = J3「何时上屏」口径）", "",
             f"- 日期：{doc['ts']}　block_ms={BLOCK_MS}", f"- **总结论：{'四步全成立' if overall else '存在失败步'}**", ""]
    for ev in evidence:
        lines.append(f"## {ev.get('step')}（{ev.get('tag', '')}）verdict={ev['verdict']}")
        if "checks" in ev:
            for chk in ev["checks"]:
                lines.append(f"- [{'PASS' if chk['pass'] else 'FAIL'}] {chk['k']}")
        if "detail" in ev:
            lines.append(f"- 反事实断言如期 AssertionError：{ev['detail']}")
        if "key_numbers" in ev:
            lines.append(f"- 关键数字：{json.dumps(ev['key_numbers'], ensure_ascii=False)}")
        if "attribution" in ev:
            lines.append(f"- 归因：{ev['attribution']}")
        lines.append("")
    lines.append("## 窗口标定")
    for k, v in doc["calibration"].items():
        lines.append(f"- {k}：{v}")
    lines.append("")
    lines.append("## 复算命令")
    lines.append("```")
    lines.append("cd test_reports/f16_live && python e3_i8_redgreen.py")
    lines.append("```")
    with open("e3_i8_redgreen.md", "w", encoding="utf-8") as f:
        f.write("\n".join(lines))
    log(f"overall={overall}; written e3_i8_redgreen.json/.md")
    return overall


if __name__ == "__main__":
    ok = asyncio.run(run())
    raise SystemExit(0 if ok else 1)
