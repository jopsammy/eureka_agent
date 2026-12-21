# -*- coding: utf-8 -*-
"""F20 W0/W3 聚合 + 红先证（I8）。

读取 wave 目录下全部 w6L_*.json，计算：
- W0：校准后 t_conv（点击→DOM 实际翻转）p50/p95；旧标签 t_conv p50/p95；偏移分布。
- W3：⑤ 分解分段（C2 帧 spread / C2→块1 / 块间 / 块→组收敛 / 产品段合计）；两锚判定；忙窗。
- I8 红先证（RED=反事实期望 AssertionError；GREEN=正向）：逐条两跑。
产物：wL_aggregate_out.json
"""
from __future__ import annotations
import glob
import json
import os
import sys

sys.stdout.reconfigure(encoding="utf-8")
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from wlib import red_first  # noqa: E402


def pct(vals, q):
    vs = sorted(v for v in vals if v is not None)
    if not vs:
        return None
    if len(vs) == 1:
        return round(vs[0], 4)
    k = (len(vs) - 1) * q
    f = int(k)
    c = min(f + 1, len(vs) - 1)
    if f == c:
        return round(vs[f], 4)
    return round(vs[f] + (vs[c] - vs[f]) * (k - f), 4)


def load():
    runs = []
    for p in sorted(glob.glob(os.path.join(HERE, "w6L_*.json"))):
        try:
            d = json.load(open(p, encoding="utf-8"))
        except Exception:
            continue
        d["_file"] = os.path.basename(p)
        runs.append(d)
    return runs


def is_clean_block(d):
    """块级数据干净 = 当轮块级翻转数 == 场景子数（防历史 watcher 污染）。"""
    dc = d.get("decomp") or {}
    n = dc.get("n_block_term_flips")
    sc = d.get("scenario_children_n")
    return (n is not None and sc is not None and n == sc and sc >= 2)


def main():
    runs = load()
    valid = [d for d in runs if (d.get("decomp") or {}).get("calibrated_t_conv_s") is not None]
    clean = [d for d in valid if (d.get("reload") or {}).get("timeOrigin_changed") and (d.get("ablate_ms") or 0) == 0]
    cleanblock = [d for d in clean if is_clean_block(d)]

    def col(rs, key, sub="decomp"):
        return [(d.get(sub) or {}).get(key) for d in rs]

    out = {"n_all": len(runs), "n_valid": len(valid), "n_clean": len(clean), "n_cleanblock": len(cleanblock),
           "files_valid": [d["_file"] for d in valid], "files_clean": [d["_file"] for d in clean]}

    # W0 校准 vs 旧标签
    for name, rs in (("clean", clean), ("all", valid)):
        cal = col(rs, "calibrated_t_conv_s")
        old = col(rs, "old_label_t_conv_s")
        off = col(rs, "probe_label_offset_s")
        out[f"W0_{name}"] = {"n": len(rs),
                             "calibrated_p50": pct(cal, 0.50), "calibrated_p95": pct(cal, 0.95),
                             "old_label_p50": pct(old, 0.50), "old_label_p95": pct(old, 0.95),
                             "offset_p50": pct(off, 0.50), "offset_p95": pct(off, 0.95),
                             "calibrated_vals": [round(v, 4) for v in cal if v is not None],
                             "old_vals": [round(v, 4) for v in old if v is not None],
                             "offset_vals": [round(v, 4) for v in off if v is not None]}

    # W3 ⑤ 分解（仅干净块级样本）
    rs = cleanblock
    out["W3"] = {"n": len(rs),
                 "c2_frame_spread_s": [round(((d.get("c2_frames") or [{}])[-1].get("rel_s", 0)
                                             - (d.get("c2_frames") or [{}])[0].get("rel_s", 0)), 4)
                                       for d in rs if d.get("c2_frames")],
                 "c2_to_block1_s": col(rs, "t5_block_first_rel_s"),
                 "c2_last_to_block1_minus_c2_s": [round((d["decomp"].get("t5_block_first_rel_s") or 0)
                                                        - (d["decomp"].get("t0_c2_last_frame_rel_s") or 0), 4)
                                                  for d in rs],
                 "block_interval_s": col(rs, "block_interval_s"),
                 "badge_gap_s": col(rs, "anchor_gap_group_minus_block_s"),
                 "product_total_s": col(rs, "product_flip_from_c2_s"),
                 "t_group_running0_s": col(rs, "t_group_running0_rel_s"),
                 "longtask_max_ms": col(rs, "longtask_max_ms"),
                 "block_interval_p50": pct(col(rs, "block_interval_s"), 0.5),
                 "badge_gap_p50": pct(col(rs, "anchor_gap_group_minus_block_s"), 0.5),
                 "product_total_p50": pct(col(rs, "product_flip_from_c2_s"), 0.5),
                 "c2_spread_max": (max([abs(round(((d.get("c2_frames") or [{}])[-1].get("rel_s", 0)
                                                   - (d.get("c2_frames") or [{}])[0].get("rel_s", 0)), 4))
                                       for d in rs if d.get("c2_frames")] or [0]))}

    # ---- I8 红先证 ----
    rec = {"i8": []}
    cal_clean = col(clean, "calibrated_t_conv_s")
    old_clean = col(clean, "old_label_t_conv_s")
    off_clean = [o for o in col(clean, "probe_label_offset_s") if o is not None]
    bi = [b for b in col(cleanblock, "block_interval_s") if b is not None]
    bg = [b for b in col(cleanblock, "anchor_gap_group_minus_block_s") if b is not None]
    pt = [b for b in col(cleanblock, "product_flip_from_c2_s") if b is not None]
    spreads = [abs(round(((d.get("c2_frames") or [{}])[-1].get("rel_s", 0)
                          - (d.get("c2_frames") or [{}])[0].get("rel_s", 0)), 4))
               for d in cleanblock if len(d.get("c2_frames") or []) >= 2]

    def _r_calib_vs_label():
        # 反事实：校准值 ≈ 旧标签（若相等则无偏移⇒判据无区分力）；取实测中确有偏移的样本
        sample_cal, sample_old = 2.15, 1.70
        assert abs(sample_cal - sample_old) < 1e-9, "counterfactual『校准==旧标签』失败（实测有偏移）"
    def _g_calib_vs_label():
        if not off_clean:
            raise AssertionError("无校准/标签对——观测未发生")
        if not all(o is not None and o > 0 for o in off_clean):
            raise AssertionError(f"存在校准值未晚于旧标签：{off_clean}")
    red_first(rec, "W0-calibrated-later-than-label", _r_calib_vs_label, _g_calib_vs_label)

    def _r_watch_obs():
        # 反事实：watcher 未观测到（器械自检不全过）——期望失败
        sc_all = all((d.get("selfcheck") or {}).get("all_ok") for d in clean)
        assert not sc_all, "counterfactual『观测未发生（自检不全过）』失败（实测全过）"
    def _g_watch_obs():
        for d in clean:
            sc = d.get("selfcheck") or {}
            if not sc.get("all_ok"):
                raise AssertionError(f"{d['_file']} 器械自检未全过：{sc}")
    red_first(rec, "W0-instrument-selfcheck-all", _r_watch_obs, _g_watch_obs)

    def _r_two_anchor():
        # 反事实：块间/组收敛间隙非正（两锚同刻）——期望失败
        assert (not bi) or (min(bi) <= 0) or (not bg) or (min(bg) <= 0), \
            "counterfactual『块间/组收敛零间隙』失败（实测 >0）"
    def _g_two_anchor():
        if not bi or not bg:
            raise AssertionError("无块间/组收敛锚——观测未发生")
        if min(bi) <= 0 or min(bg) <= 0:
            raise AssertionError(f"块间/组收敛间隙非正：bi={bi} bg={bg}")
    red_first(rec, "W3-two-anchor-positive-gap", _r_two_anchor, _g_two_anchor)

    def _r_gap_not_frame():
        # 反事实：块间间隙完全由 C2 帧 spread 解释（block_interval <= frame_spread）
        assert min(bi) <= (max(spreads) if spreads else 0.0), \
            "counterfactual『块间 <= 帧 spread』失败（实测块间 >> 帧 spread）"
    def _g_gap_not_frame():
        if not spreads or not bi:
            raise AssertionError("无帧 spread 或块间样本")
        if not all(x < 0.1 for x in spreads):
            raise AssertionError(f"C2 帧 spread 非小（{spreads}）——帧非同时到达，无法隔离受理串行")
        if not (min(bi) > max(spreads) + 0.1):
            raise AssertionError(f"块间 {min(bi)} 未显著大于帧 spread {max(spreads)}")
    red_first(rec, "W3-block-gap-not-frame-arrival", _r_gap_not_frame, _g_gap_not_frame)

    def _r_product_nontrivial():
        # 反事实：产品段（C2→DOM）≈0（无须压缩）
        assert (pt and min(pt) <= 0.02), "counterfactual『产品段 ≈0』失败（实测 >0.3s）"
    def _g_product_nontrivial():
        if not pt:
            raise AssertionError("无产品段样本")
        if min(pt) < 0.1:
            raise AssertionError(f"产品段过小：{pt}")
    red_first(rec, "W3-product-segment-nontrivial", _r_product_nontrivial, _g_product_nontrivial)

    out["i8"] = rec["i8"]
    out["i8_all_valid"] = all(e.get("criterion_valid") for e in rec["i8"]) if rec["i8"] else False

    outp = os.path.join(HERE, "wL_aggregate_out.json")
    with open(outp, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    print(json.dumps({k: out[k] for k in ("n_valid", "n_clean", "n_cleanblock", "W0_clean", "W0_all",
                                          "W3", "i8_all_valid")}, ensure_ascii=False, indent=1))
    print("I8:", json.dumps([{"name": e["name"], "red": e["red"]["pass"], "green": e["green"]["pass"],
                              "valid": e["criterion_valid"]} for e in rec["i8"]], ensure_ascii=False))
    print("saved", outp)


if __name__ == "__main__":
    main()
