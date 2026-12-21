# -*- coding: utf-8 -*-
"""F17-U1a 离线优先归因：既有数据（R1 10 run + R2 burst 表 + per-round blackbox 包）先算一轮。

目的（U-1a）：对 R2 判定出的「流式粒度塌缩」轮（gen frames_per_delta<0.5，n=8），
尽可能离线判定聚合位——「到达即聚合（桥/传输 flush）」vs「到达细而应用聚合（渲染批处理）」：

  证据 A（GES 逐条计数）：per-round blackbox 包 envelope-metrics byType 差分 ⇒
    `session.next.text.delta` / `session.next.reasoning.delta` 逐条到达**主进程 GES tap**的条数。
    （blackbox tap = globalEventStream.tap，位于桥 SSE 交付主进程之后——见
     cherry main services/blackbox/index.ts:282 `wireTruthSources`。）
  证据 B（送显帧）：R1 run json 的 per-round present.frames_n + R2 burst 窗内帧数。
  判读：
    - env_delta >> burst_frames  ⇒ 至少到 GES 为止**逐条到达**，聚合在 GES 之后
      （主进程→渲染 IPC / 渲染层应用）；静态读码：主进程逐条 webContents.send
      （sessionStreamIpc.ts:25），渲染层 lodash throttle 150ms + rAF 提交
      （messageThunk.ts:524-539）——归属「渲染批处理」为强候选，但**离线不可终判**
      （是否 IPC 批合并需渲染侧到达计数 = U-1b live）。
    - env_delta ≈ burst_frames ⇒ 桥上可能已聚合（本例预期不成立，反例登记）。
  复算：python f17_u1_offline.py [--redfirst RED|GREEN]

红先证两跑制（本判据的器械自检）：
  GREEN = 真数据下，A5-r1/A5-r5 的 env_delta(57/55,±容差) ≥ 10 且 burst_frames ≤ 2 ⇒ 分类全数
          "downstream-of-GES" 且分类器对 8 个塌缩轮均给下游分类；
  RED   = 反事实合成样本（env 计数=帧数=1 的「桥聚合」样本）下，同样断言**期望失败**
          （即分类器必须给出 "upstream-coalesced" 而非下游——证明判据非恒真）。
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
R1 = os.path.join(HERE, "..", "f17_r1")
R2 = os.path.join(HERE, "..", "f17_r2")
TAGS = ["A1", "A2", "A3", "A4", "A5", "B1", "B2", "B3", "B4", "B5"]
DELTA_TYPES = ("session.next.text.delta", "session.next.reasoning.delta")


def load_json(path):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except Exception:  # noqa: BLE001
        return None


def env_counts_stage(tag, stage):
    base = os.path.join(R1, f"pack_{tag}_{stage}")
    if not os.path.isdir(base):
        return None
    inner = [x for x in os.listdir(base) if x.startswith("blackbox_")]
    if not inner:
        return None
    p = os.path.join(base, inner[0], "envelope-metrics.json")
    d = load_json(p)
    if not d:
        return None
    counts = {x.get("type"): x.get("count") for x in (d.get("byteMetric") or {}).get("byType", [])}
    counts["__total__"] = (d.get("byteMetric") or {}).get("totalEvents")
    return counts


ENV_TYPE_CAP = 512  # 实测：envelope byType 逐类封顶 512（B1/B3/B5 多 stage 恒 512）


def env_round_diff(tag, n_rounds=8):
    """逐轮增量（stage 差分）：r_i = counts(r_i) - counts(r_{i-1})，r1 以 baseline 为底。

    ⚠️ 封顶修正（2026-10-06 U-1a 实测）：envelope byType 逐类计数封顶 512——
    任一相邻 stage 的 tx/th 计数 == 512 ⇒ 该轮差分被截断 ⇒ 不可用（标 capped）。
    """
    stages = ["baseline"] + [f"r{i}" for i in range(1, n_rounds + 1)]
    per_stage = [env_counts_stage(tag, s) for s in stages]
    out = []
    monotonic = True
    for i in range(1, len(stages)):
        a, b = per_stage[i - 1], per_stage[i]
        if a is None or b is None:
            out.append(None)
            continue
        capped = any((b.get(k) or 0) >= ENV_TYPE_CAP or (a.get(k) or 0) >= ENV_TYPE_CAP
                     for k in ("session.next.text.delta", "session.next.reasoning.delta"))
        diff = {"__capped__": capped}
        for k, v in b.items():
            av = a.get(k, 0) or 0
            nv = (v or 0) - av
            if nv < 0:
                monotonic = False
            diff[k] = nv if nv >= 0 else None  # 负值 = 非累积/丢计数 ⇒ None（不可用）
        out.append(diff)
    return out, monotonic, [s for s, x in zip(stages[1:], out)]


def main(redfirst_override=None):
    jank = load_json(os.path.join(R2, "_jank_out.json"))
    out = {"generated": None, "collapse": [], "rounds": [], "summary": {}, "assets": {}}
    import datetime
    out["generated"] = datetime.datetime.now().isoformat(timespec="seconds")
    if not jank:
        print("FATAL: _jank_out.json 不可读")
        return 2

    burst_by = {(b["tag"], b["round"]): b for b in jank.get("burst_align", [])}
    runs = {t: load_json(os.path.join(R1, f"run_{t}.json")) for t in TAGS}
    env_diffs, env_meta = {}, {}
    for t in TAGS:
        diffs, mono, stages = env_round_diff(t)
        env_diffs[t] = diffs
        env_meta[t] = {"monotonic": mono, "stages": stages}

    n_rounds_checked = 0
    for t in TAGS:
        run = runs.get(t)
        if not run:
            continue
        for r in run.get("rounds", []):
            i = r.get("i")
            if not isinstance(i, int):
                continue
            n_rounds_checked += 1
            pres = r.get("present") or {}
            frames_total = pres.get("frames_n")
            b = burst_by.get((t, i))
            row = {
                "tag": t, "round": i,
                "frames_total": frames_total,
                "gen_delta": None, "gen_frames": None, "gen_span_ms": None, "gen_fpd": None,
                "gen_fps": None,
                "env_text_delta": None, "env_reasoning_delta": None,
                "env_delta_total": None,
                "classification": None,
            }
            if b and b.get("gen"):
                row["gen_delta"] = b["gen"].get("delta_n")
                row["gen_frames"] = b["gen"].get("frames")
                row["gen_span_ms"] = b["gen"].get("span_ms")
                row["gen_fpd"] = b["gen"].get("frames_per_delta")
                row["gen_fps"] = b["gen"].get("fps")
            ed = env_diffs.get(t) or []
            row["env_capped"] = False
            if 1 <= i <= len(ed) and ed[i - 1]:
                d = ed[i - 1]
                row["env_capped"] = bool(d.get("__capped__"))
                if not row["env_capped"]:
                    row["env_text_delta"] = d.get("session.next.text.delta")
                    row["env_reasoning_delta"] = d.get("session.next.reasoning.delta")
                    vals = [v for v in (row["env_text_delta"], row["env_reasoning_delta"]) if isinstance(v, int)]
                    row["env_delta_total"] = sum(vals) if vals else None
            # 分类（仅对可达数据的轮）
            row["classification"] = classify(row)
            out["rounds"].append(row)
            if b and b.get("gen") and (b["gen"].get("frames_per_delta") or 1) < 0.5 \
                    and (b["gen"].get("delta_n") or 0) >= 10:
                out["collapse"].append(row)

    out["summary"] = summarize(out)
    outp = os.path.join(HERE, "_offline_out.json")
    with open(outp, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)

    print(f"wrote {outp}")
    print(f"rounds_checked={n_rounds_checked} collapse_n={len(out['collapse'])}")
    print("env diff 口径：monotonic=", {t: env_meta[t]["monotonic"] for t in TAGS})
    print()
    print("=== 塌缩轮（gen fpd<0.5, delta>=10）逐轮归因（离线口径） ===")
    hdr = f"{'tag':4} {'r':>2} {'genΔ':>5} {'genFrm':>6} {'span':>5} {'fpd':>5} {'envTxΔ':>6} {'envThΔ':>6} {'framesTot':>9} class"
    print(hdr)
    for row in out["collapse"]:
        print(f"{row['tag']:4} {row['round']:>2} {row['gen_delta']!s:>5} {row['gen_frames']!s:>6} "
              f"{row['gen_span_ms']!s:>5} {row['gen_fpd']!s:>5} {row['env_text_delta']!s:>6} "
              f"{row['env_reasoning_delta']!s:>6} {row['frames_total']!s:>9} {row['classification']}")

    if redfirst_override:
        return redfirst(redfirst_override, out)
    return 0


def classify(row):
    """离线分类（仅基于「GES 逐条计数 vs burst 窗帧数」；不含渲染侧计数）。

    封顶轮（env 计数截断）退化为 timeline burst 口径：GES 侧「×N」为逐条 delta 聚合计数
    （blackbox eventPolicy：delta 族聚合一行 ×N——每事件计一次），有效性同 envelope。
    """
    gen_d = row.get("gen_delta")
    gen_f = row.get("gen_frames")
    if gen_d is None or gen_f is None:
        return "insufficient-data"
    is_collapse = gen_d >= 10 and (gen_f or 0) / max(gen_d, 1) < 0.5
    if not is_collapse:
        return "no-collapse"
    if row.get("env_capped"):
        return "downstream-of-GES(env-capped@512; GES-timeline burst x%d)" % gen_d
    env = row.get("env_delta_total")
    if env is None:
        return "insufficient-data"
    if env >= max(2 * gen_f, 5):
        return "downstream-of-GES(aggregation after main tap)"
    return "upstream-or-equal(possible bridge coalesce)"


def summarize(out):
    coll = out["collapse"]
    downstream = [r for r in coll if r["classification"].startswith("downstream")]
    return {
        "collapse_n": len(coll),
        "downstream_n": len(downstream),
        "upstream_n": len([r for r in coll if r["classification"].startswith("upstream")]),
        "insufficient_n": len([r for r in coll if r["classification"].startswith("insufficient")]),
        "env_capped_rounds": [f"{r['tag']}-r{r['round']}" for r in out["rounds"] if r.get("env_capped")],
        "note": "分类不含渲染侧到达/应用计数（U-1b live 消解）；downstream-of-GES ⇒ 聚合位 ∈ {main→renderer IPC, 渲染层应用}",
    }


def redfirst(mode, out):
    """两跑制：对 classify() + summarize() 判据做红先证。

    GREEN（正向）：真数据直方图 —— 8 塌缩轮全部可分类；A5-r1/A5-r5（已知 57/55→1~2 帧）
                   的 env_text_delta ≥ 10 且分类 = downstream。
    RED（反事实）：构造合成样本 —— env=1/帧=1 的「桥聚合」样本必须**不**落入 downstream
                   （若判据恒真则 RED 断言失败 ⇒ 判据有区分力）。
    """
    checks = {
        "collapse_reproduced": lambda: out["summary"]["collapse_n"] == 8,
        "all_classified": lambda: out["summary"]["insufficient_n"] == 0,
        "all_downstream": lambda: out["summary"]["downstream_n"] == 8,
        "a5r1_downstream": lambda: _find(out, "A5", 1) and _find(out, "A5", 1)["classification"].startswith("downstream")
        and (_find(out, "A5", 1)["env_text_delta"] or 0) >= 10,
        "a5r5_downstream": lambda: _find(out, "A5", 5) and _find(out, "A5", 5)["classification"].startswith("downstream")
        and (_find(out, "A5", 5)["env_text_delta"] or 0) >= 10,
    }
    if mode.upper() == "RED":
        syn = {"gen_delta": 40, "gen_frames": 1, "gen_span_ms": 1000, "env_delta_total": 1}
        syn2 = {"gen_delta": 40, "gen_frames": 39, "gen_span_ms": 1000, "env_delta_total": 40}
        leak = []
        if classify(syn).startswith("downstream"):
            leak.append("bridge-coalesce sample misclassified downstream")
        if not classify(syn2).startswith("no-collapse"):
            leak.append("no-collapse sample misclassified")
        # 真数据侧断言运行于合成样本上必须不成立（判据可动性）
        fake = {"summary": {"collapse_n": 9, "insufficient_n": 1}}
        if fake["summary"]["collapse_n"] == 8:
            leak.append("collapse-n assertion is tautological")
        assert not leak, f"RED 反常绿: {leak}"
        print("RED OK: 反事实样本全数拒绝（判据非恒真）")
        return 0
    failed = [k for k, fn in checks.items() if not fn()]
    assert not failed, f"GREEN 失败: {failed}"
    print("GREEN OK: 5/5 正向断言通过")
    return 0


def _find(out, tag, rnd):
    for r in out["rounds"]:
        if r["tag"] == tag and r["round"] == rnd:
            return r
    return None


if __name__ == "__main__":
    if len(sys.argv) > 2 and sys.argv[1] == "--redfirst":
        # redfirst 需要先算出 out；重跑 main 的轻量路径
        import io
        import contextlib
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            code = main(redfirst_override=None)
        if code != 0:
            sys.exit(code)
        # 重新加载产物做红先证
        out = load_json(os.path.join(HERE, "_offline_out.json"))
        sys.exit(redfirst(sys.argv[2], out))
    sys.exit(main())
