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

