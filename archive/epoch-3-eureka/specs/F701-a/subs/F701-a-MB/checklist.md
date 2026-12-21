# F701-a-MB · 证据面（checklist.md）

> **共用** `../../note.md` / `../../topology.md`。

## 一、判据 → 证据映射

| 判据 | 工作包 | 独立证据 | 复算方式 | 不可判定条件 |
|---|---|---|---|---|
| FC-MB-1 | MB-1 | `env_manifest.json`、`n_scan_N{10,20,50,100,160,200}.json`、`n_scan_summary.json`、`n_scan.csv` | 固定环境复跑；`analyze_n_scan.py` 从 `samples[]` 重算 p50/p95/max | 档位缺 / 有效样本 <7 / `env_id` 不一致 / 器械自检不过 |
| FC-MB-2 | MB-2 | Profiler trace ×N（≥1）、`segment_map.md`、`segment_sum_check` | trace 复核；段和 vs 总耗时 `abs_err ≤1ms` | 无法区分 render/commit/layout / trace 损坏 |
| FC-MB-3 | MB-3 | `bridge_probe.json`、原始响应 + `raw_sha256` | HTTP 只读复算；字段存在性断言 | 超时且无独立源确证 / 桥不可达 |
| FC-MB-4 | MB-4 | `slo_baseline.json`、`slo_table.md`、`compute_slo.py` | 统计复算；`source_run_ids` 回链 | 阈值未冻结（V4）→ `judgement=pending`；指标无来源样本 |
| FC-MB-5 | MB-5 | `redfirst.json`（≥3 类）、`instrument_self_check.json` | RED 期望 `AssertionError` + GREEN 通过，两跑留证 | 断言恒真/恒假 → 判据作废（`D-T1`） |


## 二、闭合信号（三值）

| 点 | 闭合信号 | 三值 | 证据 | 不可判定条件 |
|---|---|---|---|---|
| MB-1 | N 档位全；环境固定；数据可复算 | `未闭合` | `n_scan/**` | 环境不可固定 / 样本 <7 / env 漂移 |
| MB-2 | trace 能区分 render/commit/layout | `未闭合` | `profiler/**` | 段不可区分 / 无 mark |
| MB-3 | 五类探针均有明确可用/不可用结论 | `未闭合` | `bridge_probe/**` | 超时未确证 / 桥不可达 |
| MB-4 | SLO 基线表完整（阈值 `pending`） | `未闭合` | `slo/**` | 阈值未冻结 / 无来源样本 |
| MB-5 | 红/绿两跑成立；自检可复现 | `未闭合` | `redfirst/**` | 断言恒真/恒假 |

## 三、检查点

| 检查点 | 判据 | 状态 |
|---|---|---|
| **MB-CP0** 前置冻结 | `env_manifest` 可用；schema 五类落盘；采样脚本可经 F40 入口跑通 1 次 dry-run；资源门满足 | `未闭合` |
| MB-CP1 | MB-1/2/3 完成 | `未闭合` |
| MB-CP2 | MB-4/5 完成 | `未闭合` |
| MB-CP3 | 基线报告可被 TX/BP/IS 消费 | `未闭合` |

> MB-CP0 未过**不阻断** TX/BP/IS 设计起步（MB 不是 gate），但**阻断 MB 自身采样**；缺装置窗口时如实 `当前不可判定`。

## 四、重开条件

| 触发 | 动作 |
|---|---|
| 固定环境不可用 | 重选环境；记录差异；新 `env_id`，旧样本不合并 |
| N 扫描偏离假设 | 重评 IS 底座 |
| 桥探针能力不符 | 回 BP 设计；不阻塞 TX |
| build/开关/负载变化跨越对比组 | 重跑该组；不得跨 env 拼表 |
| 阈值口径变化（V4 裁决） | 重算 `judgement`，保留旧 `threshold_ref` 记录 |

## 五、双通道 / 证据落点

- 通道 A：N 扫描/Profiler/只读探针/红先证——全部经 `test_reports/_harness/test_entry_adapter.py`；单案 ≤120s、整片 ≤5min；九件套齐。
- 通道 B：终止提示词注入 → terminal frame → UI；逐环机判（事件流行、`terminal_event_id`、最小终态可见、采集窗口指标）；**不得以 UI 点选代替**。
- 证据落点：`test_reports/f701a/mb/**`；第二落点 `tasks.md` + `checklist.md`（`note.md` 由 PL 汇总，子支线不直接写）。
- 复算命令模板见 `spec.md §3.4`；报告中引用时只写 manifest key + 命令，不重复粘贴数字。

## 六、红先证与器械自检登记（必填）

| 断言 id | 类型 | RED（期望 `AssertionError`） | GREEN | 器械自检证据 | 状态 |
|---|---|---|---|---|---|
| `RF-MB-1` | 采样完整性 | 样本数断言 3≠7 必红 | 完整组 7/7 通过 | 样本目录计数 + `run_id` | `未开始` |
| `RF-MB-2` | 段可区分性 | 合并 commit/layout 后断言「可区分」必红 | 真实 trace 通过 | trace mark 列表 + `segment_sum_check` | `未开始` |
| `RF-MB-3` | 超时≠不存在 | 断言 `status=="unavailable"` 必红 | 断言 `UNDECIDABLE(timeout)` 通过 | 超时日志 + 独立确证记录 | `未开始` |
| `IS-MB-1` | 观测发生性 | reload：`timeOrigin` 未变时断言「已 reload」必红 | 真实 reload 通过 | `nav_type` + `timeOrigin` 前后值 | `未开始` |
| `IS-MB-2` | DOM 观测性 | 锚点命中 0 时断言「命中>0」必红 | 真实命中通过 | `querySelectorAll().length` | `未开始` |
| `IS-MB-3` | 注入可达性 | 注入文本核侧检索不到时断言「已达核」必红 | 真实注入通过 | 核侧检索结果 | `未开始` |

## 七、交付包与 manifest 切片（MB → final）

MB 对 `test_reports/f701a/final/evidence_manifest.json` 的最小贡献（字段契约见主 `checklist.md §十二`）：

| manifest 字段 | MB 提供 |
|---|---|
| `claims[].evidence[].path` | `mb/**` 下具体文件（相对仓根） |
| `claims[].evidence[].sha256` | 每份产物 sha256 |
| `claims[].evidence[].recompute.cmd` | `spec.md §3.4` 的实参命令 |
| `claims[].residual` | 不可判定/未覆盖项（引 `spec.md §3.5` 判读名） |
| `env` | `env_manifest.json` 的 `git_rev/build_hash/kernel/bridge/dev_offset/provider/model` |

**交付判定**：基线交付包齐 + 5 条 FC 均可回链 + 三类红先证成立 → MB 可交 PL 汇总；**不因此宣称 F701-a 闭合**。

## 八、失败 / 不可判定判定（速查）

| 情形 | 判读 | 动作 |
|---|---|---|
| 审批缺失 / 资源不足 / 实例归属不符 | `BLOCKED` | 不采、不补、清理自身实例 |
| 锚点 0 / 注入不可达 / trace 不可区分 / 样本不足 / env 漂移 / 超时 | `UNDECIDABLE` | 登记原因，不写绿 |
| 自检成立 + env 一致 + 指标不成立 | `FAIL` | 报产品红，附复算 |
| 阈值未由 V4 冻结 | `judgement=pending` | 只报基线 |

> 连续 2 个检查点 `当前不可判定` → 按 `rules-5 §2.4` 升级请示。

## 九、交接

- **(1) 工程过程**：已建 FC-MB-1..5 → 证据 → 复算映射；已建 MB-CP0..CP3、六项红先证/自检登记、manifest 切片与失败判读。
- **(2) 交接状态**：MB 证据面草案（v1.1）· 三值 = `未闭合`；MB-CP0 未过；W1 未启动。
- **(3) 最终结果**：证据面骨架成立；未闭合项 = 基线交付包未产出、5 条 FC 无证据、红先证未跑、阈值待 V4。

## 十、W1 执行记录（append-only，2026-11-15）

> 环境：共享核 4096 DOWN、共享桥 8770 DOWN、仅人类 Cherry 23333(pid 27940)、无 dev 实例、avail≈8.1–10.0GB；`env_id=483ce87b`（`measurement_scope=fixture`）。
> 一切执行经 `test_entry_adapter.py`；`case=120s / whole=120s / step=30s / stall=30s`；九件套齐（lead 独立扫描 63 个 case 目录，`incomplete=[]`）。

### 10.1 检查点（更新）

| 检查点 | 判据 | 状态 | 证据 / 日期 |
|---|---|---|---|
| **MB-CP0** | env manifest + 五类 schema + dry-run + 资源门 | **`已闭合`** | `cp0/cp0_result.json`（PASS，21/21）、`env/env_manifest.json`、`schema/*.schema.json`、`bundle/baseline_manifest.json`；2026-11-15 |
| MB-CP1 | MB-1/2/3 完成 | `未闭合` | live 轴 `BLOCKED`（no_dev_instance / bridge_unreachable）；fixture/夹具面已成 |
| MB-CP2 | MB-4/5 完成 | `未闭合` | MB-5 产物面达成；MB-4 live `UNDECIDABLE(insufficient_samples)` |
| MB-CP3 | 基线报告可被 TX/BP/IS 消费 | `未闭合` | 交付包已出，但 live 基线缺；仅可作为「输入不可判定」消费 |

### 10.2 FC-MB-1..5 证据索引（本轮）

| FC | 状态 | 独立证据 | 复算 |
|---|---|---|---|
| FC-MB-1 | **`未闭合`** | `n_scan/n_scan_summary.json`（fixture，6×7=42，`n_scan_summary.csv`）；`n_scan/n_scan_result.json`（live `BLOCKED(no_dev_instance)`） | `n_scan/analyze_n_scan.py`（lead 独立复跑：72 metric 重算 mismatch=0） |
| FC-MB-2 | **`未闭合`** | `profiler/profiler_terminal.json`（fixture，`abs_err=0.0ms`，11/11 mark）、`segment_map.md`；live 3/3 `BLOCKED` | `profiler/analyze_trace.py`（lead 独立复跑同值） |
| FC-MB-3 | **`未闭合`** | `bridge_probe/bridge_probe.json`（五类三态；`BLOCKED(bridge_unreachable)`）+ `raw/*`（sha256） | `bridge_probe/probe_bridge.py`；夹具 `fixtures/offline_result.json` |
| FC-MB-4 | **`未闭合`** | `slo/slo_baseline.json`（`UNDECIDABLE(insufficient_samples)`，metrics=[]，5 指标剔除登记）+ `slo/slo_fixture_selftest.json`（scope=fixture） | `slo/compute_slo.py`（lead 独立复跑 live 同判） |
| FC-MB-5 | **产物面达成**；叶 `未闭合` | `redfirst/redfirst.json`（三类，schema 0 问题）、`redfirst/instrument_self_check.json` | 6 次 RED/GREEN 经适配器 + `aggregate_redfirst.py` |

### 10.3 红先证 / 器械自检登记（更新，附实测）

| 断言 id | RED 实测 | GREEN 实测 | 器械自检（观测发生性） | 状态 | 证据 |
|---|---|---|---|---|---|
| `RF-MB-1` | `AssertionError: tier N=10 requires 7 samples, got 3`，exit 1；**lead 独立复跑同结果** | 6 档 × 7=42，exit 0 | 样本文件计数 `sample_count_total=42`、`tier_counts` 各 7 | **已跑** | `runs/*rf_mb5_sampling_*`、`runs/*lead_nscan_*` |
| `RF-MB-2` | `AssertionError: segment_not_distinguishable: layout_ms=8.710 != boundary_diff(1.688)`，exit 1；**lead 独立复跑同结果** | 11/11 mark 齐、`abs_err=0.0≤1.0`，exit 0 | mark 列表 11 项 + `segment_sum_check` | **已跑** | `runs/*rf_mb5_distinguish_*`、`runs/*lead_profiler_*` |
| `RF-MB-3` | `AssertionError: expected status == "unavailable" … observed 'need_confirm'`，exit 1；**lead 独立复跑同结果** | 同输入断言 `need_confirm` 通过，exit 0 | 本地 socket 真 accept + 真 timeout（attempts=3，`elapsed_ms≈15s`），`LISTEN` 独立确认 | **已跑** | `runs/*rf_mb5_timeout_*`、`runs/*lead_rf_timeout_*` |
| `IS-MB-1` | 未跑（需 dev reload） | 未跑 | 未取得（无 dev） | `当前不可判定` | — |
| `IS-MB-2` | 未跑（需 dev DOM） | 未跑 | 未取得（无 dev） | `当前不可判定` | — |
| `IS-MB-3` | 未跑（需 dev 注入） | 未跑 | 未取得（无 dev） | `当前不可判定` | — |

> 期望形态说明：RED 的 adapter `FAIL`（exit 1）是**期望红**，但已机判 stderr 末异常必须为 `AssertionError`（排除 SyntaxError/ImportError/FileNotFoundError 假红）。

### 10.4 独立复核（producer ≠ verifier）

| 项 | 做法 | 结果 |
|---|---|---|
| 统计复算 | `verify/verify_mb.py` 从 `samples[]` 独立重算 72 个 metric（nearest-rank），不 import 叶实现 | `mismatch=0` |
| schema | 五类 artifact 对五类 schema 独立 `Draft7Validator` | 0 errors |
| 九件套 | 遍历 63 个 case 目录（排除 `approval_required` 拒绝 case） | `incomplete=[]` |
| 环境一致 | 五类 artifact `env_id` vs manifest | 全部 `483ce87b` |
| 红先证 | lead 亲自复跑 MB-1/MB-2/MB-5 的 RED+GREEN | 3 RED 实际红 / 3 GREEN 实际绿 |
| 嵌套盲复算 | MB-3 `ses_e21cd9fe6ffeWY2UHrhTju5I07`；MB-4 `ses_e21c2aacfffebtqMXG2dSVh8lR` | 均报 MATCH |

### 10.5 未证明 / 不可判定登记（本轮）

| id | 项 | 类型 | 影响 | 解除条件 |
|---|---|---|---|---|
| `U-MB-1` | live N 扫描无数据 | 环境缺失 | FC-MB-1 | dev 实例 + 核/桥可用 |
| `U-MB-2` | live Profiler 无 trace | 环境缺失 | FC-MB-2 | dev 实例 |
| `U-MB-3` | 桥运行期五类语义未闭合 | 环境缺失 | FC-MB-3 | 桥 8770 可用后带真实 session 重跑 |
| `U-MB-4` | SLO 无 live 来源样本；阈值未冻结 | 判据未冻结 / 环境缺失 | FC-MB-4、`VC-IS-N` | V4 裁决 + live 样本 |
| `U-MB-5` | live 采样只读钩子缺失（结构性） | 依赖未到 | FC-MB-1 / 双通道 B | IS/PL 接口裁决（E3 闸门包） |
| `U-MB-6` | `IS-MB-1/2/3` 器械自检需 dev | 环境缺失 | FC-MB-5 完整度 | dev 实例 |
| `U-MB-7` | GN-004 独立复核未执行 | 流程未到 | MB 收口 | 提交 GN-004 |

> 未闭合项显式登记，不作为「失败」；`BLOCKED`/`UNDECIDABLE` 一律未写入 SLO `met`。

### 10.6 基线交付包（唯一对外形态）

- `bundle/baseline_manifest.json`：10 claims（含 sha256 + recompute + status + residual）、5 schema sha256、`closure_state=未闭合`、`is_gate=false`、`unresolved[]`。
- `bundle/reproduce.md`：8 节复算命令（env/CP0、N 扫描、Profiler、桥、SLO、红先证、lead 复核、不能说什么）。
- 消费纪律：下游只消费该包；fixture 结果不得当 live；`BLOCKED/UNDECIDABLE` 不得写「基本可用」。
### 10.7 追加修正（append-only，2026-11-15）

- 基线交付包重生成至 v4：11 claims + canonical_artifacts（live 槽与 fixture 槽分列）。
- measurement_scope 逐 claim 显式（live/fixture/env_facts/offline/derived）；MB.NSCAN.LIVE.ANALYSIS 增补残余「0 条 live 样本」。
- §10.6 的「10 claims」以 v4 为准；旧 bundle 与旧 case 目录均保留，未删除、未择优。

## 十一、W1-live 证据索引（append-only，2026-11-15 晚）

> live env：env_id=594cc592（env/env_manifest_live.json）；fixture/CP0 仍为 483ce87b。两组不合并。

### 11.1 检查点与 FC 更新

| 项 | 状态 | 证据 |
|---|---|---|
| MB-CP0 | 已闭合 | cp0/cp0_result.json（21/21） |
| MB-CP1（live 面） | 部分达成 | dev/preflight_52.json（PASS）、n_scan/live、profiler/live、bridge_probe/live |
| FC-MB-1 | 未闭合（N>65 结构不可达；VM/label/commit 不可得） | n_scan/live/n_scan_live_summary.json |
| FC-MB-2 | 未闭合（仅 noop；无 terminal/state_only trace） | profiler/live/profiler_live_noop.json + *.blocked.json |
| FC-MB-3 | 臂达成，能力缺口已定量 | bridge_probe/live/bridge_probe.json（4 unavailable + 1 need_confirm） |
| FC-MB-4 | 未闭合（2/5 指标有 live 样本；6/6 档 undecidable） | slo/live/slo_live.json |
| FC-MB-5 | live 增量达成 | redfirst/live/redfirst_live.json（3 类 red/green 实跑） |

### 11.2 红先证登记（live 追加）

| id | RED 实测 | GREEN 实测 | 器械自检 | 证据 |
|---|---|---|---|---|
| RF-LIVE-1 渲染映射 | AssertionError: rendered_nodes(65) != seed N(200)，exit 1 | mapping=min(N,65)，exit 0 | rendered_nodes 实测 6 档 + 种子行数 | redfirst/live/runs/*rf_live_1* |
| RF-LIVE-2 reload 发生性 | AssertionError: timeOrigin unchanged，exit 1 | timeOrigin_changed=true 6/6，exit 0 | timeOrigin 前后值 | redfirst/live/runs/*rf_live_2* |
| RF-LIVE-3 noop commit=0 | AssertionError: tampered commit_count=1 != 0，exit 1 | commit_count=0，exit 0 | noop trace + marks 0/11 | redfirst/live/runs/*rf_live_3* |

### 11.3 独立复核

- lead 复核：verify/independent_verify_live.json = PASS（57/57），24 个统计量从 samples[] 独立重算 mismatch=0；渲染映射 min(N,65) 复核通过。
- 叶级外置盲复算：MB-1 ses_e214005ecffe5LQDkqBVyJ6hZy；MB-4 ses_e2128b959ffeHwFjUN5LUF5Yv2。

### 11.4 清理与共享面

- dev/cleanup_52.json = PASS；5225/9385/23385 释放；共享 4096/8770/23333 owner 前后一致。
- 资源事件：实例树 RSS 曾达 ~1.9GB（>1GB 参考），已如实登记并随即清理。

### 11.5 未证明 / 不可判定（live）

| id | 项 | 类型 | 解除条件 |
|---|---|---|---|
| U-MB-L1 | N=100/160/200 被 MAX_SUBTREE_NODES=64 封顶 | 产品上限 | IS/V4 裁决（提限或改基 min(N,65)） |
| U-MB-L2 | FPS 与面板刷新耦合（>=100Hz） | 装置 | 60Hz 装置或归一化规则 |
| U-MB-L3 | terminal / state_only trace 缺失 | 依赖未到 | TX/BP 终止窗口 + IS 只读注入面 |
| U-MB-L4 | 桥 /state、active set、after_seq、SSE replay 未暴露 | 依赖未到 | BP 落地后重测 |
| U-MB-L5 | commit_count / VM rebuild / label solve 计数不可得 | 器械不足 | 产品计数器或 IS 只读钩子 |
| U-MB-L6 | SLO 3/5 指标无 live 来源 | 未观测 | 上述解除后重跑 |
| U-MB-L7 | dev-52 实例树 RSS 曾 1.9GB | 环境 | 复测归因（渲染进程/大库） |
| U-MB-L8 | GN-004 未审 | 流程未到 | 提交 GN-004 |

> 未闭合项显式登记；BLOCKED/UNDECIDABLE 未写入 SLO met。

## 十二、事故修复与 probe 计数轮证据（append-only，2026-11-15 夜）

### 12.1 装置事故与修复（D-T3 跨实例写）

| 项 | 证据 / 结果 |
|---|---|
| 事故档 | `test_reports/f701a/mb/dev/INCIDENT_20261115_db_crosswrite.md` |
| 根因 | `seed_sessions.py` L47 写死 `dev-52`；备份路径同写死；无归属门 |
| 修复 | `resolve_targets()` 硬门 + 每实例备份名 + `SEED_TARGET` 打印 |
| RED-1 | exit 1；`AssertionError: refuse_cross_instance_db: --db-path … is not this instance's DB (…dev-54…)` |
| RED-2 | exit 1；`AssertionError: refuse_cross_instance_db: runtime_ports tag='dev-52' != own tag='dev-54'` |
| GREEN | exit 0；`SEED_TARGET {"instance_tag":"dev-54"}` + `SEED_STATUS OK` |
| dev-52 复核 | 8430 行 / seed_rows=0（只读） |

### 12.2 红先证登记（本轮追加）

| id | 类型 | RED 实测 | GREEN 实测 | 证据 |
|---|---|---|---|---|
| `RF-XINST-1` | 跨实例写拒绝（DB 路径） | 实际红（exit 1，refuse_cross_instance_db） | 自有实例 status 通过 | `runs/*_rf_cross_red|green/` |
| `RF-XINST-2` | 跨实例写拒绝（runtime_ports） | 实际红（exit 1，tag 不符） | 同上 | 同上 |
| `RF-GATE-1` | 资源门可红 | `synthetic_bad_pass=False` | `synthetic_good_pass=True` | `dev_preflight_54.py --gate-self-test` |
| `RF-PROBE-1/2` | probe 同一性 / 封顶 | **未执行**（同受资源门） | **未执行** | 记「未执行」，不写通过 |

### 12.3 probe 计数轮（BLOCKED）

- 阻断：挂载后 `electron_max=1316.7MB > 1024MB`（spec）、整树 4889.7MB > 4096 → `BLOCKED(resource)`；未注入、未伪造。
- 已打通面：CDP `import(structureState.ts)` 同实例（15 导出）；flags 可置位。
- seed 可控性：N=10 → 10 行 / visible_roots=1 / rendered_nodes=10（mirror 未复现）。
- 交付：`n_scan/live/probe/**`（summary `BLOCKED`，缺档 `MISSING`/n=0/百分位空）。
- DB 还原：7930 行 / seed_rows=0 / visible_roots=1。

### 12.4 环境与清理

- dev-54：vite 5227 / cdp 9387 / api 23387；preflight `PASS`（env_id `3bbf8de4`）；启动 24.1s。
- 清理 `dev/cleanup_54.json` = PASS；三端口释放；共享 4096/8770/23333 owner 前后一致。
- 资源门更正：`avail≥6144` + 单进程 <1024 + 整树 ≤4096；`electron_total` 仅报告（D-T3-2）；env 内 1536 字段为已知漂移（D-T3-3）。

### 12.5 未证明 / 不可判定（追加）

| id | 项 | 类型 | 解除条件 |
|---|---|---|---|
| U-MB-P1 | probe 计数器 6 档 × 两臂 | 环境（挂载峰值 RSS >1GB） | 人类重标定 / 分档重启后即采 |
| U-MB-P2 | RF-PROBE-1/2 两跑 | 同上 | 同上 |
| U-MB-P3 | mirror 回填（D-T3-4）非确定性 | 环境/产品行为 | 产品口径或运行期开关 |
| U-MB-P4 | env manifest 1536 字段漂移（D-T3-3） | 文档 | 下轮重生成 env 移除 |

> MB 仍未闭合；probe 计数缺失不等于 0；BLOCKED 未写成产品红/绿。

## 十三、probe 计数证据索引（dev-55，A-6；append-only，2026-11-15）

### 13.1 证据索引

| 内容 | 路径 |
|---|---|
| A-6 口径留痕 | `test_reports/f701a/mb/dev/A6_resource_gate_scope.md` |
| dev-55 前置门 | `test_reports/f701a/mb/dev/preflight_55.json`（PASS；env_id `36e34907`） |
| 12 artifact | `n_scan/live/probe/n_scan_probe_{off,on}_N{10,20,50,100,160,200}.json` |
| 汇总 | `n_scan/live/probe/n_scan_probe_summary.{json,csv}`（PASS，168 行） |
| 器械自检 | `n_scan/live/probe/instrument_self_check_probe.json` |
| 红先证 | `n_scan/live/probe/redfirst_probe_{identity,cap}_{red,green}.json` + `runs/` |
| lead 复核 | `test_reports/f701a/mb/verify/independent_verify_probe.json`（PASS 114/114） |
| 清理 | `test_reports/f701a/mb/dev/cleanup_55.json`（PASS；共享面 owner 不变） |
| bundle | `test_reports/f701a/mb/bundle/baseline_manifest.json`（21 claims，含 `MB.NSCAN.PROBE` / `MB.LEAD.VERIFY.PROBE`） |

### 13.2 FC 更新（仅 probe 维度）

| 项 | 状态 | 说明 |
|---|---|---|
| probe 计数（8 项 × 6 档 × 2 臂） | **已交付**（观测） | 每格 n=7、p50/p95 可复算；N≥100 标 `rendered_capped_at_65` |
| 状态-only 20 tick | `UNDECIDABLE(no_state_only_injection_surface)` | 无只读注入面；未点击冒充、未写 0 |
| 「增量已证明」 | **未证明**（不属 MB） | 计数只作观测；判据归 IS |
| DUT RSS 门 | **不适用（A-6）** | 只报告；硬门 = avail + 探针 RSS |

### 13.3 红先证登记（追加）

| id | RED | GREEN | 证据 |
|---|---|---|---|
| `RF-PROBE-1` | 坏模块 URL → delta 0 → `AssertionError`（exit 1） | 真实 URL → delta 271（exit 0） | `redfirst_probe_identity_{red,green}.json` |
| `RF-PROBE-2` | `rendered(N=200)==200` → 实测 65 → `AssertionError`（exit 1） | `==min(N,65)` → 65（exit 0） | `redfirst_probe_cap_{red,green}.json` |
| `RF-A6-1` | avail 6000 → 门红；probe RSS 2000 → 门红 | DUT 重（tree 5200/e 2600/max 1400）仍绿 | `dev_preflight_55.py --gate-self-test` |

### 13.4 未证明 / 不可判定（追加）

| id | 项 | 类型 | 解除条件 |
|---|---|---|---|
| U-MB-P5 | state-only 注入面 | 依赖未到 | IS 只读 tick 面 |
| U-MB-P6 | N≥100 大 N 真值 | 产品上限 | `MAX_SUBTREE_NODES` 提限或改基 |
| U-MB-P7 | 「OFF 恒 0」 | 已被实测否定（非零） | 无需解除；口径已更正 |
| U-MB-P8 | GN-004 | 流程未到 | 提交 GN-004 |

> 本轮全部 case 九件套齐（含 probe/verify/cleanup）；BLOCKED=0（A-6 后）；未写产品红/绿。
