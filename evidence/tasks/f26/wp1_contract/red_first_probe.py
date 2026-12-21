"""f26 WP1 红先证两跑制探针（RED 反事实 / GREEN 正向）。

用途:
    对 U7 档位配置器的每条关键判据（T1–T9）各做两跑：
      RED   = 故意断言错误期望，必须抛 AssertionError（证明判据有区分力、非恒真）
      GREEN = 正向断言，必须通过（证明被测实现满足判据）
    任一 RED 未抛 AssertionError 或 GREEN 抛错 → 该判据判定为「器械不可信」。

运行:
    python test_reports/f26/wp1_contract/red_first_probe.py
输出:
    同目录 red_first.txt（UTF-8，含命令、逐条断言、结果、汇总）
"""

import json
import os
import pathlib
import re
import sys
import tempfile

MODULE_DIR = pathlib.Path(__file__).resolve().parent
PROJECT_ROOT = MODULE_DIR.parent.parent.parent
sys.path.insert(0, str(PROJECT_ROOT / "modules" / "模块7_档位配置器"))

import u7_mode_configurator as u7  # noqa: E402

PRESETS_PATH = (
    PROJECT_ROOT / "public" / "config_template" / "governance_mode_preset.presets.json"
)

LINES = []
RESULTS = []


def log(text=""):
    LINES.append(text)
    print(text)


def _truth():
    return json.loads(PRESETS_PATH.read_text(encoding="utf-8"))["modes"]


class Tc:
    """最小断言器（与 unittest 同源语义：失败抛 AssertionError）。"""

    def assertEqual(self, a, b, msg=""):
        if a != b:
            raise AssertionError(f"{msg} {a!r} != {b!r}")

    def assertIs(self, a, b, msg=""):
        if a is not b:
            raise AssertionError(f"{msg} {a!r} is not {b!r}")

    def assertIsNone(self, a, msg=""):
        if a is not None:
            raise AssertionError(f"{msg} 期望 None，实际 {a!r}")

    def assertIsNotNone(self, a, msg=""):
        if a is None:
            raise AssertionError(f"{msg} 期望非 None")

    def assertRaises(self, exc, fn, *args):
        try:
            fn(*args)
        except exc:
            return
        raise AssertionError(f"期望 {exc.__name__}，未抛出")


tc = Tc()


def criterion(cid, desc, red_fn, green_fn):
    log(f"\n### {cid} {desc}")
    red_status = "FAIL"
    try:
        red_fn()
        log("  RED   : 未抛 AssertionError → 判据可能恒真（器械假绿风险）")
    except AssertionError as exc:
        red_status = "PASS"
        log(f"  RED   : AssertionError（符合预期）→ {exc}")
    green_status = "FAIL"
    try:
        green_fn()
        green_status = "PASS"
        log("  GREEN : 通过")
    except Exception as exc:  # noqa: BLE001
        log(f"  GREEN : 失败 → {type(exc).__name__}: {exc}")
    RESULTS.append((cid, red_status, green_status))


def with_presets_env(document, fn):
    saved = os.environ.get(u7.ENV_PRESETS_PATH)
    try:
        with tempfile.TemporaryDirectory() as tmp:
            target = pathlib.Path(tmp) / "presets.json"
            target.write_text(json.dumps(document, ensure_ascii=False), encoding="utf-8")
            os.environ[u7.ENV_PRESETS_PATH] = str(target)
            return fn()
    finally:
        if saved is None:
            os.environ.pop(u7.ENV_PRESETS_PATH, None)
        else:
            os.environ[u7.ENV_PRESETS_PATH] = saved


log("命令: python test_reports/f26/wp1_contract/red_first_probe.py")
log(f"Python: {sys.version.split()[0]}")
log(f"真值源: {PRESETS_PATH}")

truth = _truth()


def _t1_red():
    tc.assertEqual(u7.load_preset("常规档").permission_default, "allow", "T1 反事实")


def _t1_green():
    p = u7.load_preset("常规档")
    tc.assertEqual(p.permission_default, truth["常规档"]["permission_default"], "T1")


criterion("T1", "load_preset 字段值 == presets.json", _t1_red, _t1_green)


def _t2_red():
    s = u7.compile_to_u3_strategy(u7.load_preset("狂奔档"))
    tc.assertEqual(s.default_reply, "ask", "T2 反事实")


def _t2_green():
    s = u7.compile_to_u3_strategy(u7.load_preset("狂奔档"))
    tc.assertEqual(s.default_reply, "allow", "T2")
    tc.assertIs(s.ec7_enabled, False, "T2")
    tc.assertIs(s.auto_continue, True, "T2")
    tc.assertIs(s.review_court_active, True, "T2")


criterion("T2", "狂奔档编译产物 default_reply=allow/ec7=false/auto=true/review=true",
          _t2_red, _t2_green)


def _t3_red():
    tc.assertIs(u7.self_compaction_gate("指挥档"), False, "T3 反事实")


def _t3_green():
    tc.assertIs(u7.self_compaction_gate("常规档"), False, "T3")
    tc.assertIs(u7.self_compaction_gate("指挥档"), True, "T3")
    tc.assertIs(u7.self_compaction_gate("狂奔档"), True, "T3")


criterion("T3", "self_compaction_gate 三档真值", _t3_red, _t3_green)


def _t4_red():
    entry = dict(truth["指挥档"])
    entry.pop("self_compaction_exposed")
    doc = {"modes": {t: dict(truth[t]) for t in truth}}
    doc["modes"]["指挥档"] = entry
    got = with_presets_env(doc, lambda: u7.load_preset("指挥档"))
    tc.assertIs(got.self_compaction_exposed, True, "T4 反事实")


def _t4_green():
    entry = dict(truth["指挥档"])
    entry.pop("self_compaction_exposed")
    doc = {"modes": {t: dict(truth[t]) for t in truth}}
    doc["modes"]["指挥档"] = entry
    got = with_presets_env(doc, lambda: u7.load_preset("指挥档"))
    tc.assertIs(got.self_compaction_exposed, False, "T4 归一为 False")


criterion("T4", "缺失 self_compaction_exposed 键归一 False", _t4_red, _t4_green)


def _t5_red():
    tc.assertRaises(u7.PresetNotFoundError, lambda: None)


def _t5_green():
    tc.assertRaises(u7.PresetNotFoundError, u7.load_preset, "不存在的档位")
    tc.assertRaises(u7.PresetNotFoundError, u7.self_compaction_gate, "不存在的档位")


criterion("T5", "未知档位 → PresetNotFoundError", _t5_red, _t5_green)


def _t6_red():
    bad = u7.RulesetPreset(
        mode_name="常规档",
        ec7_enabled=True,
        permission_default="allow",
        auto_continue=False,
        review_court_active=True,
        description="合法基线",
        self_compaction_exposed=False,
    )
    tc.assertRaises(u7.PresetCompileError, u7.compile_to_u3_strategy, bad)


def _t6_green():
    bad = u7.RulesetPreset(
        mode_name="常规档",
        ec7_enabled=True,
        permission_default="block",
        auto_continue=False,
        review_court_active=True,
        description="非法 permission_default",
        self_compaction_exposed=False,
    )
    tc.assertRaises(u7.PresetCompileError, u7.compile_to_u3_strategy, bad)


criterion("T6", "非法 permission_default → PresetCompileError", _t6_red, _t6_green)


def _t7_red():
    tc.assertEqual(u7.DISPLAY_TO_PRESET["贤者"], "狂奔档", "T7 反事实")


def _t7_green():
    tc.assertEqual(u7.DISPLAY_TO_PRESET["贤者"], "常规档", "T7")
    tc.assertEqual(u7.DISPLAY_TO_PRESET["指挥"], "指挥档", "T7")
    tc.assertEqual(u7.DISPLAY_TO_PRESET["疯狂"], "狂奔档", "T7")
    tc.assertEqual(u7.PRESET_TO_DISPLAY["常规档"], "贤者", "T7 反查")


criterion("T7", "DISPLAY_TO_PRESET 三映射 + 反查自洽", _t7_red, _t7_green)


def _t8_red():
    import inspect

    params = inspect.signature(u7.load_preset).parameters
    tc.assertEqual(list(params), ["mode_name"], "T8 反事实")


def _t8_green():
    import inspect

    sig = inspect.signature(u7.self_compaction_gate)
    tc.assertEqual(list(sig.parameters), ["mode_name"], "T8")
    tc.assertEqual(str(sig.return_annotation), "bool", "T8")
    tc.assertEqual(list(inspect.signature(u7.load_preset).parameters), ["preset_name"], "T8")


criterion("T8", "签名与 .pyi 对齐（参数名 + 返回注解）", _t8_red, _t8_green)

_SOURCE = pathlib.Path(u7.__file__).read_text(encoding="utf-8")
_PATTERN = re.compile(r"""["']%s["']\s*:""" % "permission_default")


def _t9_red():
    tc.assertIsNone(_PATTERN.search('{"permission_default": "ask"}'), "T9 反事实")


def _t9_green():
    tc.assertIsNone(_PATTERN.search(_SOURCE), "T9 模块实现无档位取值字面量")
    tc.assertEqual(set(truth), {"常规档", "指挥档", "狂奔档"}, "T9 键集")


criterion("T9", "真值源唯一性（键集相等 + 模块内无第二份档位字面量）", _t9_red, _t9_green)

log("\n## 汇总")
for cid, red_status, green_status in RESULTS:
    log(f"  {cid}: RED={red_status} GREEN={green_status}")
ok = all(r == "PASS" and g == "PASS" for _, r, g in RESULTS)
log(f"\n结论: {'两跑均成立（判据非恒真且实现满足）' if ok else '存在不成立项，判据不可信'}")
log(f"器械自检: 判据数={len(RESULTS)}（>0 即观测动作发生）")

_out = MODULE_DIR / "red_first.txt"
_out.write_text("\n".join(LINES) + "\n", encoding="utf-8")
sys.exit(0 if ok else 1)
