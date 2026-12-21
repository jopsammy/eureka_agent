# A-6 资源门口径（PL 裁决 2026-11-15，MB 留痕）

> 性质：**测量执行口径**（非产品契约）。依据：`AGENTS §4.13`（1GB 门针对探针/装置）+ `§4.16`（单实例 ≈2.6GB 预算）。

## 1. 裁决原文要点

- **硬门（任一不满足即 BLOCKED）**
  1. `avail ≥ 6144MB`（全程，任一时点跌破即 `BLOCKED(resource)`）；
  2. **测量装置 / 适配器 / 探针进程 RSS ≤ 1024MB**（F40 适配器口径 `--rss-limit-mb 1024`，作用于 case 进程树）。
- **非门（只报告，不作 BLOCKED 依据）**
  - dev 实例（DUT：electron / vite / electron-vite node）自身 RSS、单进程峰值、整树 RSS；
  - 必须如实记入 `resources.json` / 证据：`dut_rss_mb`、`tree_rss_mb`、`avail_mb`。
- **禁止**：把 DUT 峰值写成器械缺陷；删墙；以「DUT 太大」判 BLOCKED。
- 若仍需 DUT 级门 → **写提案给 PL**，不自改判据。

## 2. 本仓实现（已落地）

| 位置 | 实现 |
|---|---|
| `test_reports/f701a/mb/dev/dev_preflight_54.py` / `dev_preflight_55.py` | `resource_gate(avail, bd, probe_rss)`：`avail≥6144` + `probe_process_rss≤1024` 为硬门；`dut_rss_report_only` 记录 electron max/total、node、tree |
| 门自检 | `--gate-self-test`：`bad_avail_pass=False / bad_probe_pass=False / heavy_dut_pass=True`（能红能绿；DUT 再大也不拦） |
| env manifest | `resource_gate` 字段带 `a6_ref`、`probe_process_rss_mb`、`report_only{dut_electron_max_mb,dut_electron_total_mb,node_toolchain_mb,tree_total_mb}` |
| 各 case | F40 `--rss-limit-mb 1024`（适配器自身墙）；`resources.json` 记录 adapter/child RSS |

## 3. 本批实测（dev-55，6 档 × 2 臂）

- 装置（adapter/child）RSS：**adapter ≤27.6MB / child ≤45.2MB**（≪1024）。
- `avail` 最低 **8369.8MB**（≥6144）。
- DUT（只报告）：单进程峰值 **1.47–1.62GB**；整树 **1.9–2.7GB**（与 §4.16 的 ~2.6GB 预算同量级）。
- 结论：**全程无 BLOCKED**；此前 `electron_max>1024` 触发的 BLOCKED 依据已按 A-6 作废（见 `INCIDENT_20261115_db_crosswrite.md` D-T3-2/D-T3-3）。

## 4. 与事故档的关系

- `D-T3-2`（装置作者把 DUT 当门）→ A-6 明确纠正；
- `D-T3-3`（env manifest 内 1536 字段漂移）→ 新 env（dev-55 / `36e34907`）已按 A-6 结构生成，无 1536 字段；旧 env 保留不动（证据链）。
