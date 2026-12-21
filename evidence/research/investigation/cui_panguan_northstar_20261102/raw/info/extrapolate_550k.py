"""M2-c: 550k extrapolation table, integrating M2-a SA, M2-d RTO, L-CORE/L-GIT flatness.
Every cell carries an explicit assumption + evidence grade. Deadline 30s; stdlib only.
"""
import json, os, time
T0 = time.time()
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "extrapolate_550k.json")
SCALE = 550_000 / 70_000.0          # 7.857

anchors = {
    "W_70k_bytes": 2.228e9,          # M2-a working set
    "checkpoint_d0_ms": 6.39,        # L-CORE
    "checkpoint_d1_ms": 18.56,
    "checkpoint_d3_ms": 21.63,
    "checkpoint_d10_ms": 37.86,
    "checkpoint_d100_ms": 253.74,
    "checkpoint_d100_2k_ms": 204.87,
    "diff_d1_ms": 0.54, "diff_d10_ms": 1.02, "diff_d100_ms": 8.35,
    "rto_path_d200_ms": 63.628,      # M2-d pure delta D=200
    "rto_path_k7_ms": 4.127,
    "rto_delta100_d200_serial_s": 8.0277,
    "rto_delta100_k7_serial_s": 0.4263,
    "lookup_70k_ms": 0.0586,
    "cold_build_70k_s": 191.4247,
    "nodes_70k": 1_855_505,
    "db_70k_bytes": 312_705_024,
    "rss_cold_70k_mb": 965.4,
    "sa_extra_n7": 0.00821, "sa_extra_n30": 0.01327, "sa_extra_n90": 0.01622,
    "tree_walk_70k_s": 3_786.8 / 1000.0,
}
W550 = anchors["W_70k_bytes"] * SCALE
rows = []
def row(metric, v70, v550, method, assumptions, grade, conf):
    rows.append({"metric": metric, "70k_measured": v70, "550k_extrapolated": v550,
                 "method": method, "assumptions": assumptions, "grade": grade,
                 "confidence": conf})

row("工作集 W (GB)", round(anchors["W_70k_bytes"]/1e9, 3), round(W550/1e9, 2),
    "linear in F", "file-size distribution stationary", "[推断]", "medium")
row("checkpoint Δ=0 publish (ms)", 6.39, "6.4–9",
    "O(1) root + fixed fsync; +DB page cache", "root 32B; sqlite open cost flat",
    "[推断]", "high")
row("checkpoint Δ≤10 (ms)", "18.6–37.9", "19–45",
    "O(Δ) flat (2k vs 70k measured <=2.8ms)", "per-change blob+node cost unchanged; +page cache",
    "[推断]", "high")
row("checkpoint Δ=100 (ms)", 253.74, "260–450",
    "Δ=100 = 204.9(2k)->253.7(70k) (+23.9%); DB 2.46GB at 550k -> page reads",
    "DB page-cache hit rate degrades; worst case = cold cache",
    "[推断]", "medium-low")
row("checkpoint Δ=100 下界 (native+group-commit) (ms)", "50–150 (est)", "50–180 (est)",
    "L-CORE 下界推算 + blob 写受每文件 ~2ms 约束", "16-thread blob write, batch fsync",
    "[推断]", "low")
row("diff Δ=1/10/100 (ms)", "0.54 / 1.02 / 8.35", "0.6–1.2 / 1.2–2 / 9–14",
    "prune by node-id; +tree depth (12–17 vs 9–13)", "changed dirs only",
    "[推断]", "medium")
row("单路径 RTO 纯 delta D=200 (ms)", 63.63, "64–75",
    "RTO ∝ patch count, not F; +lookup 1 level", "patch read dominated (86%); warm page cache",
    "[推断]", "high")
row("单路径 RTO K=7 最坏 (ms)", 3.70, "3.8–20",
    "replay <=6 steps; +lookup depth", "warm cache", "[推断]", "medium")
row("Δ=100 / D=200 串行重放 (s)", 8.03, "8.0–8.3",
    "patch-count bound", "same delta chain, 100 paths", "[推断]", "high")
row("Δ=100 / K=7 串行 (s)", 0.426, "0.43–0.47",
    "patch-count bound", "same", "[推断]", "high")
row("tree lookup / path (ms)", 0.0586, "<=0.2",
    "O(log16 width); narrow 550k depth 12–17", "radix16 per directory",
    "[推断]", "medium")
row("cold build 全树 (s)", 191.42, "~1504 (25.1 min)",
    "linear x7.857 (per-file blob write dominated)", "same per-file latency; **exceeds 5min rule, not run**",
    "[推断]", "medium-low")
row("cold build 峰值 RSS (MB)", 965.4, "~7,600",
    "linear x7.857 (in-memory node build)", "same build strategy; **memory risk on 28GB host**",
    "[推断]", "low")
row("树节点行数", 1_855_505, "~14,580,000",
    "26.5 nodes/file x F", "same path depth/fanout", "[推断]", "medium")
row("DB 体积 (GB)", 0.313, "~2.46",
    "312.7MB x7.857", "node size unchanged", "[推断]", "medium")
row("SA_extra N=7 (%)", 0.821, "1.008 (保守) / 1.001 (乐观)",
    "M2-a two-scenario (吞吐恒定 vs 随 F 增长)", "改动吞吐隨 F 或恒定", "[推断]", "medium")
row("SA_extra N=30 (%)", 1.327, "1.013 (保守) / 1.002 (乐观)",
    "same", "same", "[推断]", "medium")
row("SA_extra N=90 (%)", 1.622, "1.016 (保守) / 1.002 (乐观)",
    "same", "same", "[推断]", "medium")
sa90 = 0.01622
row("90d 历史字节 N=90 (MB)", round(anchors["W_70k_bytes"]*sa90/1e6, 1),
    round(W550*sa90/1e6, 1), "W550 x SA", "conservative scenario", "[推断]", "medium")
row("90d 历史字节 zstd/lzma 压缩后 (MB)", None,
    "%.1f (lzma 5.43x) / %.1f (zstd9 4.73x)" % (W550*sa90/1e6/5.43, W550*sa90/1e6/4.73),
    "ratio from M2-c entropy bench (history_mix)", "stationary content mix", "[推断]", "medium")
row("watcher 事件率 (path/s)", "~2.2k sustained", "~2.2k (F-independent)",
    "path-level, not F", "same event rate per active path", "[推断]", "high")
row("全树遍历 (s)", 3.79, "~29.8", "linear x7.857", "same walk", "[推断]", "medium")
row("真实灾后冷缓存 RTO", "未测", "不可判定",
    "本测全为热页缓存", "power-cut + cold cache not tested", "[不可判定]", "-")

assumptions = [
    "O(Δ) 平坦：2k vs 70k 的 Δ<=10 checkpoint 差 <=2.8ms [实证 B2]，外推到 550k 假设每变更成本不变。",
    "目录扇出：550k 窄树 = 7,182 目录 / 深度 12–17（L-GIT）；radix16 每目录深度 O(log16 width)，故路径查找只增常数级。",
    "DB 页缓存：70k DB 312.7MB 常驻；550k DB ~2.46GB 仍可常驻 28GB 主机的页缓存，但 Δ=100 的节点页读取已见 +23.9%（2k→70k）。",
    "内存：cold build RSS 线性 x7.857 → ~7.6GB；若实机内存不足则需分片 bootstrap（未设计）。",
    "内容分布平稳：压缩比不随规模变化（entropy bench 的 corpus-scaling 显示比值随语料增大而升，故此处为保守）。",
    "所有 550k 数字均为 [推断]；未构建 550k 树（cold build >5min 纪律，L-CORE §7.1 已登记不可判定）。",
]
out = {"leaf": "M2-c", "generated": time.strftime("%Y-%m-%d %H:%M:%S"),
       "scale_factor": round(SCALE, 4), "anchors": anchors,
       "rows": rows, "assumptions": assumptions,
       "counts": {"rows": len(rows),
                  "inferred": sum(1 for r in rows if r["grade"] == "[推断]"),
                  "undecidable": sum(1 for r in rows if r["grade"] == "[不可判定]")},
       "elapsed_s": round(time.time()-T0, 3)}
json.dump(out, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
print("OK", OUT, out["counts"])
