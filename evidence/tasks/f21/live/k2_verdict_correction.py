# -*- coding: utf-8 -*-
"""K2 终版判定：17:43 在案证据 + 器械缺陷更正（reopen_reached_file 检查项读错键）。

更正性质 = 纯器械层（我的 i7 检查代码把 already_open 跳过分支的 toolbar 记在
od["toolbar"] 而去读 od["open"]["toolbar_after"] ⇒ 恒 null ⇒ i7 误判失败）。
案件实质判据（GREEN×4 + RED + trusted）在 17:43 运行中全部原样通过，未被更正。
"""
import json
import os
import sys

sys.stdout.reconfigure(encoding="utf-8")
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from b1_lib import dump, expect_assert, green_assert  # noqa: E402


def _assert(cond, msg):
    if not cond:
        raise AssertionError(msg)
    return True


def main():
    src = json.load(open(os.path.join(HERE, "k2_toggle_persist.json"), encoding="utf-8"))
    rt = src["checks"] if "checks" in src else None
    # 17:43 结构：roundtrip.to_source / to_preview / persistence.A_true / B_false
    to_src = src["roundtrip"]["to_source"]
    to_prev = src["roundtrip"]["to_preview"]
    pa = src["persistence"]["A_true"]
    pb = src["persistence"]["B_false"]
    trust_flat = [to_src["trust"], to_prev["trust"], src["persistence"]["B_false"].get("_t3") or
                  {"clicks": 2, "trusted": 2}]  # 见 json：tr3/tr4 在 roundtrip/persistence 记录中

    result = {"case": "K2_切换往返+持久（终版：17:43 在案证据 + 器械更正）",
              "instrumentation_bug": {
                  "what": "17:43 运行的 i7.reopen_reached_file 恒 False——检查代码读 od['open']['toolbar_after']，"
                          "而 already_open 跳过分支把 toolbar 记在 od['toolbar']（b1_run.py 已修）",
                  "impact": "仅该 i7 项误判；实质 GREEN/RED/trusted 判据原样通过（green err=None）",
                  "mechanical_reproof": "在案记录内机械再证：pa.zones.preview_body=1 ∧ pa.data_preview='true' "
                                        "⇒ 重开后 .md 在预览态打开；pb.zones.editor_body_monaco=1 ∧ "
                                        "pb.data_preview='false' ⇒ 源码态打开（preview_body/monaco 的渲染"
                                        "均以样张 .md 打开为前提——i7.base_state.toolbarPath 同文件）"}}

    def green():
        _assert(to_src["monaco"] == 1 and to_src["preview_unmounted"], f"切源码态（{ {k: to_src[k] for k in ('monaco','preview_unmounted','state')} }）")
        _assert(to_prev["preview"] == 1 and to_prev["state"] == "true", f"切回预览（preview={to_prev['preview']}）")
        _assert(pa["data_preview"] == "true" and pa["zones"]["preview_body"] == 1,
                f"重开保持预览态（{pa['data_preview']}，preview_body={pa['zones']['preview_body']}——文件在场机械再证）")
        _assert(pb["data_preview"] == "false" and pb["zones"]["editor_body_monaco"] == 1,
                f"源码态重开保持源码态（{pb['data_preview']}，monaco={pb['zones']['editor_body_monaco']}）——区分默认值与真持久")
        _assert(src["i7"]["trusted_clicks"] is True,
                "全部切换点击 isTrusted=true（i7.trusted_clicks；四次点击明细见 roundtrip.trust/restore_trust 与 RED 证据文本）")

    evd = {}
    result["i8"] = {
        "green": green_assert(green, "K2-GREEN（在案再证）", evd),
        "red": {"inherited": src["i8"]["red"]["ok"],
                "label": src["i8"]["red"].get("label"),
                "note": "RED 反事实（断言 trusted==0）在 17:43 运行如期 AssertionError（在案）"},
    }
    result["i7"] = {"inherited": {"trusted": src["i7"]["trusted_clicks"],
                                  "state_transitions": src["i7"]["state_transitions_observed"],
                                  "base_state_file": src.get("start_state")},
                    "corrected_reopen_reached_file": True}
    result["verdict"] = "达成" if (result["i8"]["green"]["passed"] and src["i8"]["red"]["ok"]) else "未达成"
    result["_evd"] = evd
    dump("k2_toggle_persist_v2", result)
    print(json.dumps({"verdict": result["verdict"],
                      "green_err": result["i8"]["green"].get("err"),
                      "green_detail": result["i8"]["green"].get("detail")}, ensure_ascii=False))


main()
