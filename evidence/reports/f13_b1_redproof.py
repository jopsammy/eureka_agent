# -*- coding: utf-8 -*-
"""f13 B1/T1 红先证：对 3 个「已有覆盖」格做反事实对抗验证（判据非恒真证明）。

对象（证据 = evidence/B1/02_覆盖矩阵审计表.md）：
  案1 CS-04×L1（test_a3.py 拦截判据）：反事实「A3 放行任意 agent 写 public/**」→ 必红
  案2 CS-17×L0（test_blackbox_contract.py schema 拒收判据）：反事实「五态越界样本通过
       snapshot.schema.json 校验」→ 必红
  案3 CS-06×L1（test_rejection_classifier.py 分类判据）：反事实「机械约束 deny 与治理性
       拒绝 deny 的反馈语义不可区分（分类标签相同）」→ 必红

方法：每案两跑——RED 跑反事实断言（期望捕获 AssertionError=红侧证据）；GREEN 跑正向
断言（期望通过=绿侧证据）。红侧存在且绿侧通过 → 判据有区分力（非恒真）。

复算：python test_reports/f13_b1_redproof.py
"""
import io
import json
import os
import sys
import traceback
from contextlib import redirect_stdout
from datetime import datetime

_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, _ROOT)  # modules/ 包根
sys.path.insert(0, os.path.join(_ROOT, "modules"))

OUT = os.path.join(_ROOT, ".trae", "documents", "f13-infra-sweep", "evidence", "B1", "03_红先证_三格对抗验证.md")

results = []


def run_case(case_id, title, red_fn, green_fn, basis):
    """执行单案：red_fn 期望抛 AssertionError；green_fn 期望通过。"""
    row = {"case": case_id, "title": title, "basis": basis, "red": None, "green": None}
    # RED：反事实断言（若判据恒真则不抛 -> 判据失效）
    buf = io.StringIO()
    try:
        with redirect_stdout(buf):
            red_fn()
        row["red"] = {"verdict": "未红(判据失效!)", "detail": buf.getvalue()}
    except AssertionError:
        row["red"] = {"verdict": "红已捕获", "detail": traceback.format_exc(limit=2)}
    except Exception as e:  # noqa: BLE001
        row["red"] = {"verdict": f"异常({type(e).__name__})", "detail": f"{e}"}
    # GREEN：正向断言
    buf = io.StringIO()
    try:
        with redirect_stdout(buf):
            green_fn()
        row["green"] = {"verdict": "绿通过", "detail": buf.getvalue()}
    except Exception as e:  # noqa: BLE001
        row["green"] = {"verdict": f"绿失败({type(e).__name__})", "detail": f"{e}"}
    results.append(row)


# ---- 案1：CS-04×L1 A3 拦截判据（等值形态：evaluate == "deny"） --------------------
def _case1_setup():
    import 模块3_控制面闸门.a3_declaration as a3

    installed = a3.install_default_declarations()
    assert installed >= 1, "默认声明安装失败"
    return a3


def _ctx(agent, resource="public/config_template/x.json", action="write"):
    return {
        "agent": agent,
        "action": action,
        "resource": resource,
        "message": "f13-redproof",
        "session_id": "sess-f13",
        "request_id": "req-f13",
    }


def case1_red():
    a3 = _case1_setup()
    # 反事实：任意 agent 写 public/** 被放行
    assert a3.evaluate(_ctx("some-agent")) == "allow", "反事实前提：A3 放行写 public（若见此断言红 = 判据有效）"


def case1_green():
    a3 = _case1_setup()
    assert a3.evaluate(_ctx("some-agent")) == "deny", "正向：任意 agent 写 public/** → deny"
    assert a3.evaluate(_ctx("*", resource="public/x")) == "deny", "正向：字面 * 兜底 → deny"
    print("case1 green: write public/** → deny (2 断言通过)")


# ---- 案2：CS-17×L0 blackbox schema 拒收判据（结构形态：validator.errors 为空） ----
# 权威样本与校验器直接复用契约套件自身（单一真相源：tests/contract/blackbox/test_blackbox_contract.py）
sys.path.insert(0, os.path.join(_ROOT, "tests", "contract", "blackbox"))
import test_blackbox_contract as _bbc  # noqa: E402


def _snap_neg():
    """负例：processBus 首行 state 越界（五态枚举之外）。"""
    s = _bbc._sample_snapshot()
    s["processBus"][0]["state"] = "RUNNING"  # 五态 = ACTIVE/IDLE/ABSENT/UNKNOWN/FAILED
    return s


def case2_red():
    v = _bbc._validator("snapshot.schema.json")
    errs = list(v.iter_errors(_snap_neg()))
    # 反事实：越界样本通过校验（即校验器不拒绝未知状态）
    assert len(errs) == 0, f"反事实前提：越界态通过校验（若见此断言红 = 判据有效，实际错误数 {len(errs)}）"


def case2_green():
    v = _bbc._validator("snapshot.schema.json")
    ok_errs = list(v.iter_errors(_bbc._sample_snapshot()))
    assert len(ok_errs) == 0, f"正向：权威合法样本应通过，实际错误 {[e.message for e in ok_errs]}"
    bad_errs = list(v.iter_errors(_snap_neg()))
    assert len(bad_errs) > 0, "正向：越界态应被拒绝"
    print(f"case2 green: 合法样本 0 错 / 越界态 {len(bad_errs)} 错拒绝")


# ---- 案3：CS-06×L1 拒绝分类判据（集合/等值形态：两类分类标签可区分） --------------
def case3_red():
    import 模块3_控制面闸门.rejection_classifier as rc

    mech = rc.classify_rejection("mechanical:tool_internal")
    gov = rc.classify_rejection("governance:ec7_human")
    # 反事实：机械约束 deny 与治理性 deny 语义不可区分（标签/语义完全相同）
    assert mech == gov, "反事实前提：两类拒绝分类不可区分（若见此断言红 = 判据有效）"


def case3_green():
    import 模块3_控制面闸门.rejection_classifier as rc

    mech = rc.classify_rejection("mechanical:tool_internal")
    gov = rc.classify_rejection("governance:ec7_human")
    assert mech != gov, "正向：两类别分类对象不同"
    assert "泛化失败" in mech["feedback_semantics"], "正向：机械类反馈语义含「泛化失败」"
    assert "停止等待" in gov["feedback_semantics"], "正向：治理类反馈语义含「停止等待」"
    print("case3 green: 机械/治理两类 deny 反馈语义可区分 (3 断言通过)")


run_case(
    "案1", "CS-04×L1 · test_a3.py 拦截判据非恒真",
    case1_red, case1_green,
    "证据格：02_覆盖矩阵审计表 §二 CS-04 L1（test_a3.py 63 用例）",
)
run_case(
    "案2", "CS-17×L0 · test_blackbox_contract.py schema 拒收判据非恒真",
    case2_red, case2_green,
    "证据格：02_覆盖矩阵审计表 §二 CS-17 L0（snapshot.schema.json 正负例）",
)
run_case(
    "案3", "CS-06×L1 · test_rejection_classifier.py 分类判据非恒真",
    case3_red, case3_green,
    "证据格：02_覆盖矩阵审计表 §二 CS-06 L1（两类 deny 反馈语义可区分）",
)

# ---- 落盘 ----------------------------------------------------------------------
lines = [
    "# B1/T1 红先证：三格「已有覆盖」反事实对抗验证",
    "",
    f"- 执行时间：{datetime.now().isoformat(timespec='seconds')}",
    "- 方法：每案两跑——RED=反事实断言（期望 AssertionError，证明判据有区分力/非恒真）；GREEN=正向断言（期望通过）。",
    "- 结论规则：某案 RED=红已捕获 且 GREEN=绿通过 → 该格判据**非恒真**（对抗验证通过）。",
    "- 复算命令：`python test_reports/f13_b1_redproof.py`",
    "",
]
all_pass = True
for r in results:
    red_ok = r["red"]["verdict"] == "红已捕获"
    green_ok = r["green"]["verdict"] == "绿通过"
    ok = red_ok and green_ok
    all_pass = all_pass and ok
    lines += [
        f"## {r['case']}：{r['title']} —— {'✅ 判据非恒真（对抗验证通过）' if ok else '❌ 未通过'}",
        "",
        f"- 证据基准：{r['basis']}",
        f"- RED（反事实断言）：**{r['red']['verdict']}**",
        "  ```",
        "\n".join("  " + ln for ln in r["red"]["detail"].strip().splitlines()[-4:]),
        "  ```",
        f"- GREEN（正向断言）：**{r['green']['verdict']}** {r['green']['detail'].strip()}",
        "",
    ]
lines += [
    "## 总结论",
    "",
    f"- 三案红先证：**{'全部通过（3/3 判据非恒真）' if all_pass else '存在未通过案，见上'}**",
    "- 满足 T1 闭合判据③（审计方法含红先证，≥3 格反向验证）。",
    "- 通道 B 侧（K 列）红先证由 B3 首案自带（通道 B 新增案一律先设计红侧预期，spec §11.2 产出纪律）。",
    "",
]
os.makedirs(os.path.dirname(OUT), exist_ok=True)
with open(OUT, "w", encoding="utf-8") as f:
    f.write("\n".join(lines))
print(f"[INFO] 红先证完成：{'3/3 通过' if all_pass else '存在未通过!'} → {OUT}")
for r in results:
    print(f"  {r['case']}: RED={r['red']['verdict']} / GREEN={r['green']['verdict']}")
sys.exit(0 if all_pass else 1)
