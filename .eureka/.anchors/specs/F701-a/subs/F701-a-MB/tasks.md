# F701-a-MB · 执行面（tasks.md）

> **共用** `checklist.md` / `../../topology.md`；本文件只列 MB 工作包。

## 一、工作包

| 点 | 内容 | 判据 | 交付物 | 不可判定条件 | 证据 |
|---|---|---|---|---|---|
| `MB-1` | N 扫描：N=10/20/50/100/160/200；VM/DOM/FPS/long task/commit/label/camera | FC-MB-1 | `env_manifest.json`、6 档 JSON、`n_scan_summary.{json,csv}`、脚本 | 样本<7 / env 漂移 / 档位缺 | `test_reports/f701a/mb/n_scan/**` |
| `MB-2` | 终止 React Profiler trace：render/commit/layout 分解 | FC-MB-2 | ≥1 可区分 trace、`segment_map.md`、`segment_sum_check` | 段不可区分 / trace 损坏 | `test_reports/f701a/mb/profiler/**` |
| `MB-3` | 桥只读探针：`/state`、terminal 字段、SSE replay、message after_seq、active set | FC-MB-3 | `bridge_probe.json`、原始响应、脚本 | 超时未确证 / 桥不可达 | `test_reports/f701a/mb/bridge_probe/**` |
| `MB-4` | SLO 基线：terminal feedback / full tree settled / N 档位 | FC-MB-4 | `slo_baseline.json`、`slo_table.md`、候选阈值（非裁决） | 阈值未冻结 → `pending` / 无来源样本 | `test_reports/f701a/mb/slo/**` |
| `MB-5` | 红先证 + 器械自检 | FC-MB-5 | `redfirst.json`（≥3 类）、`instrument_self_check.json` | 断言恒真/恒假 | `test_reports/f701a/mb/redfirst/**` |

> **叶点计数断言**：MB = 5 叶；与 TX 7 / BP 8 / IS 7 合计 **27**，不得增删。

## 二、[P] 组

- `P-MB-0`：`MB-CP0` 前置冻结（环境 + schema + dry-run + 资源门；单点，先于采样）
- `P-MB-1`：`MB-1`（N 扫描，只读）
- `P-MB-2`：`MB-2` + `MB-3`（Profiler 与桥探针；不同装置，可并行）
- `P-MB-3`：`MB-4` + `MB-5`（基线与自检；依赖 MB-1/2/3）

> **组门**：`P-MB-1/2/3` 派发前必须过 `MB-CP0`；未过不得采样（但不阻断 TX/BP/IS 设计起步）。

## 三、叶级派发门（七项 brief + time_wall）

派发每个 MB 叶前，逐项核对（缺一项 = 委派无效，不得 dispatch）：

| 门 | 要求 | 落点 |
|---|---|---|
| G1 角色/边界 | 叶；只读产品；写面仅 `test_reports/f701a/mb/**`；禁止改产品/契约/开关 | `spec.md §3.6` ① |
| G2 交付物 | 具体文件清单 + schema + 复算脚本 | `spec.md §3.6` ② |
| G3 消费者 | IS/MB-4/INT/final manifest（写明消费字段） | `spec.md §3.6` ③ |
| G4 验收 | FC-MB-* 可机判判据 + 红先证要求 | `spec.md §3.6` ④ |
| G5 失败回退 | 退到只读现状；不伪造样本；不阻断他支线 | `spec.md §3.6` ⑤ |
| G6 拓扑依赖 | P0；并行组；装置窗口（offset） | `spec.md §3.6` ⑥ |
| G7 成本/窗口 | 工程点 + `time_wall`（case 120s / 片 300s / stall 30s / RSS≤1GB / avail≥6144MB） | `spec.md §3.6` ⑦ |

> `actual agent id` 未启动时保持「待回填」；禁止填状态描述；主线程内联注明「主线程（非 subagent）」。


## 四、双通道测试计划

| 点 | 通道 A（机械化） | 通道 B（提示词注入 → 逐环机判） | 证据 |
|---|---|---|---|
| MB-1 | N 扫描脚本；warmup 2 + 7 样本；固定环境；统计复算；器械自检 | 终止提示词注入；抓 N 档位下的 FPS/long task/commit；逐环机判「注入达核 → 事件 → UI 帧」 | `test_reports/f701a/mb/n_scan/**` |
| MB-2 | Profiler 分析；段归属；段和校验；红先证（段不可区分必红） | 终止注入 → terminal commit 抓 trace；state-only 对照 trace | `test_reports/f701a/mb/profiler/**` |
| MB-3 | 只读 HTTP 探针；字段存在性断言；超时→UNDECIDABLE 断言 | 旧/新核终止 + 断流重连；SSE replay 逐帧对账 | `test_reports/f701a/mb/bridge_probe/**` |
| MB-4 | SLO 统计复算；`threshold_ref` 断言（未冻结必须 `pending`） | 终止注入 → 端到端分段（terminal feedback / settled） | `test_reports/f701a/mb/slo/**` |
| MB-5 | 红先证两跑制（三类最小集） | 器械自检（锚点命中/timeOrigin/注入可检索） | `test_reports/f701a/mb/redfirst/**` |

**执行纪律**：全部经 `test_entry_adapter.py`；单案 ≤120s；不得用 `PIPE`；证据九件套齐；超时不得写成「不可用」。

## 五、委派台账（占位）

| 阶段标签 | [P]组 | subagent_type | 任务包 | 上下文 brief | 预期产物 | 第二落点 | 回退 | actual agent id | 状态 |
|---|---|---|---|---|---|---|---|---|---|
| `MB-CP0` | P-MB-0 | general / 主线程 | 环境+schema+dry-run | `spec.md §3.2–§3.3` | `env_manifest` + schema | `checklist.md` | 无（前置） | 待回填 | 未开始 |
| MB-1 | P-MB-1 | general | N 扫描 | `spec.md §3.6` ①–⑦ | n_scan | `checklist.md` | 只读现状 | 待回填 | 未开始 |
| MB-2 | P-MB-2 | general | Profiler | 同上 | profiler | 同上 | 只读现状 | 待回填 | 未开始 |
| MB-3 | P-MB-2 | general | 桥探针 | 同上 | bridge_probe | 同上 | 只读现状 | 待回填 | 未开始 |
| MB-4 | P-MB-3 | general | SLO | 同上 | slo | 同上 | 只读现状 | 待回填 | 未开始 |
| MB-5 | P-MB-3 | general | 红先证 | 同上 | redfirst | 同上 | 只读现状 | 待回填 | 未开始 |

**委派契约补充（与台账同批填写；缺 `time_wall` = 委派无效）**：

| 叶 | 写面（唯一） | 消费者（字段） | `time_wall`（case/片/stall/资源） |
|---|---|---|---|
| MB-1 | `test_reports/f701a/mb/n_scan/**` | IS（N、p95）、MB-4（分布）、manifest | 120s / 300s / 30s / RSS≤1GB、avail≥6144MB |
| MB-2 | `test_reports/f701a/mb/profiler/**` | IS（段归属）、INT（归因）、manifest | 120s / 300s / 30s / 同上 |
| MB-3 | `test_reports/f701a/mb/bridge_probe/**` | BP（能力缺口）、IS（原生可用性）、manifest | 120s / 300s / 30s / 同上 |
| MB-4 | `test_reports/f701a/mb/slo/**` | IS（验收参照）、V4（候选阈值）、manifest | 120s / 300s / 30s / 同上 |
| MB-5 | `test_reports/f701a/mb/redfirst/**` | 全体（判据可信度）、GN-004、manifest | 120s（RED/GREEN 各一跑）/ 300s / 30s / 同上 |

## 六、交接

- **(1) 工程过程**：已定 MB-1..MB-5 与 MB-CP0；已冻结七项 brief 门、双通道与委派 `time_wall`；未跑。
- **(2) 交接状态**：MB 草案（v1.1）· 三值 = `未闭合`；W1 未启动。
- **(3) 最终结果**：待产出基线交付包与 5 条 FC 证据；未闭合项 = 采样未跑、红先证未跑、阈值待 V4。

