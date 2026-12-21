# WP-09 · L3 探针/证据叶 · 交接（写于 2026-11-14）

> 角色：GL-A/WP-09 · L3（叶）。本回合**只写探针与运行手册**；正式执行由 GL-A 经 F40 发起。
> **不宣称任何 PASS / GREEN 闭合**。下面「本地接线自检」只是探针自身可运行性检查，不是 F40 证据。

## (1) 工程过程（已完成）

1. 读 `GROUP_CONTRACT.md` §1/§3/§4、变更档 `20261113_模块14_WP09_Delta100优化.md`。
2. 复用 WP-02 探针资产：复制 `probes/common.py` 并追加 WP-09 tree flag 辅助
   （`set_tree_env` / `tree_env_view` / `tree_mode_from_argv` / `load_tree`）。
3. 写 4 个探针 + RUNBOOK：
   - `probes/wp09_delta_f.py`（`--mode compact|legacy`）
   - `probes/wp09_tree_contract.py`（父进程 + 3 个无窗 child，JSON fixture 交接）
   - `probes/wp09_f38_regression.py`
   - `probes/wp09_flag_rollback.py`
   - `probes/RUNBOOK.md`
4. 本地接线自检（非 F40、非证据）：
   - `python -m py_compile` 5 文件 → OK；
   - 小规模 RootTree+MemoryCas smoke（12 条）→ `verify_ok=True`、`proof_depth=(13,13)`、
     `gc_control.aborted=False`、collision set 3 条共享 shard；
   - 小型 runtime smoke（5 条）→ `checkpoint_seq=1`、`root_oid` 可解析、`entries=5`、`verify_ok=True`、
     `written_nodes=105`；
   - `python wp09_tree_contract.py` 接线自检 → `status=GREEN`（≈6.6s；`proof_depths`
     compact=`[2,2,2]`、legacy=`[13,13,13]`；`cross_mode_root_hash_equal` 1/2=true、64/500=false 属预期）。
     **该次仅验证探针可运行；不得作为证据引用。**

## (2) 交接状态

- 状态：**探针与 RUNBOOK 已完成；2026-11-15 已执行 final F40（A2+B），结果为产品红（见 §4）**。
- 未闭合项：
  1. **WP-09 字面目标未达**（Δ100 compact median 55.40ms > 50ms）→ 交 GL-A / 人类裁决后续选项。
  2. `delta_f_legacy_red` 已建立（191.24ms >50）；`ABLATION` 成立。
  3. f38 已复跑：`103 passed, 37 subtests passed in 8.59s`。
  4. 若 L1/L2 继续变更内部计数器（`_written_nodes`）或 proof 头部，需复核
     `_written_nodes()` / `proof_depths()` 兼容性。
- 接续入口：`probes/RUNBOOK.md` §2（F40 命令）+ `evidence/RESULTS.md`（final 结论）。

## (3) 最终结果（本叶）

- 交付物：
  - `probes/common.py`、`probes/wp09_delta_f.py`、`probes/wp09_tree_contract.py`、
    `probes/wp09_f38_regression.py`、`probes/wp09_flag_rollback.py`、`probes/RUNBOOK.md`
  - 本交接文件。
- 每探针判据 / RED / GREEN 映射：见 `RUNBOOK.md` §3。
- 窗口标定依据：见 `RUNBOOK.md` §4。
- 风险与陷阱：见 `RUNBOOK.md` §5（flag import 时序、`rt.tree._tree`、`entries(global_root_hash)` 202、
  proof 层数解析、pytest 目录副作用、无窗、禁 PIPE、临时目录清理、器械自检先于结论）。
- **未产生任何 PASS/GREEN 证据；未修改产品代码、`public/**`、`.trae/**`、测试文件。**

## (4) 2026-11-15 续接：final F40 执行结果（红）

- 执行：F40 两轮，`--approved-overrun --approval-ref GL_A_WP09_L3_final{A2,B}_20261115_whole300`。
  - 轮 A2（5 case）：`run_id=20261115T022113Z_7308`，PASS 4 / **FAIL 1（产品红）**，wall 195.881s。
  - 轮 B（4 case）：`run_id=20261115T022454Z_12964`，PASS 4，wall 26.735s。
  - 被取代：`final_A`（preflight BLOCKED + 外部终止 + f38 D-T2），保留 + `ATTEMPT_NOTE.md`，不作证据。
- **Δ100 compact：6 轮中位 55.4012ms（51.63–57.74；后 5 轮 56.26）> 50ms → 产品红**。
  构成：checkpoint 38.11–43.04ms（71.6–74.6%）+ ingest 13.52–16.32ms；`written_nodes=650`/轮。
  波动：55.40（A2）/ 60.05（A，被取代）/ 66.56（GL-A dry-run）。
- Δ100 legacy（消融）：191.243ms（178.70–225.96），`ABLATION_ESTABLISHED`。
- P：15.648ms（≤50）；F（persistence 探针）：56.7585ms（>50）。
- tree 契约：父 17 项 checks 全 true；proof 层数 compact `[2,2,2]` / legacy `[13,13,13]`；
  GC/篡改红先证成立。
- f38：`103 passed, 37 subtests passed in 8.59s`（exit 0）。
- flag rollback：GREEN；proof 层数 13；Δ100 中位 191.94ms。
- baseline：3.1285s；读回 10000/10000/10000。crash green：1000/1000、`integrity=ok`、
  `last_seq=1`；crash red：`RED_ESTABLISHED`（`last_seq=0`）。
- **D-T2 器械缺陷（已修并留痕）**：f38 首次因 Popen 缺 `cwd` 在仓库根跑 pytest → `ERROR: file or
  directory not found`（0.79s，UNDECIDABLE）。修 instrumentation（`spawn_no_window(..., cwd=...)`），
  **未改阈值/断言**。
- 结论：**`can_close_wp09=false`**；与 50ms 差距 +5.40ms（+10.8%）；后续选项（契约级 / 格式几何级 /
  重基线阈值 / 维持红）见 `evidence/RESULTS.md` §10，由 GL-A / 人类裁决。
- 写面：`evidence/**`（新增 final 轮）、`probes/{common.py,wp09_f38_regression.py}`（仅 D-T2
  instrumentation）、`probes/RUNBOOK.md`（更新实测数字/陷阱）、本文件。未改产品代码/测试/`public/**`。
