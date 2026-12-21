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

## 七、W1 执行记录（append-only，2026-11-15）

> 本批只写证据域 `test_reports/f701a/mb/**` 与本第二落点；未写产品 / `public/` / `.anchors` / 根锚点。
> 环境事实：共享核 4096 DOWN、共享桥 8770 DOWN、仅人类 Cherry 23333(pid 27940)、无 dev 实例、avail≈8.1–10.0GB。

### 7.1 叶级 brief 门核对（七项 + `time_wall`）

| 叶 | ① 七项齐 | ② 写面白名单/禁止面 | ③ `time_wall` | ④ FC 可机判 | ⑤ 第二落点 | ⑥ 回退锚点 | ⑦ 消费者字段 | 结论 |
|---|---|---|---|---|---|---|---|---|
| MB-1 | 是（`spec §3.6`） | 是（`n_scan/**`） | case120/片120/stall30/RSS1024/avail6144/finally/证据目录 | 是（FC-MB-1） | tasks+checklist（lead 写） | 只读现状 | N/p95/分布 | 可派发 |
| MB-2 | 是 | 是（`profiler/**`） | 同上 | 是（FC-MB-2） | 同上 | 只读现状 | 段归属/commit | 可派发 |
| MB-3 | 是 | 是（`bridge_probe/**`） | 同上 | 是（FC-MB-3） | 同上 | 只读现状 | 五类能力三态 | 可派发 |
| MB-4 | 是 | 是（`slo/**`） | 同上 | 是（FC-MB-4） | 同上 | 只读现状 | n/p50/p95/max + threshold | 可派发 |
| MB-5 | 是 | 是（`redfirst/**`） | RED/GREEN 各 ≤120s | 是（FC-MB-5） | 同上 | 判据作废并登记 `D-T1` | 断言可行性 | 可派发 |

> 修正记录：`spec §3.4` 模板示例中的 `--whole-timeout-s 300` 在本批实际不可直接用——适配器对 `>120s` 要求 `--approved-overrun + --approval-ref`，本批无审批，故统一 `case=120 / whole=120`（墙未删除，仅不越门）。属执行口径修正，不改 MB 契约。

### 7.2 组级基线（MB-CP0）——`已闭合`

- 执行者：MB lead 内联（非 subagent）。
- 交付：`env/env_manifest.json`（`env_id=483ce87b`，`measurement_scope=fixture`，kernel/bridge down 与 null 原因逐项登记）、`env/preflight_snapshot.json`、`schema/{n_scan,profiler,bridge_probe,slo,redfirst}.schema.json`、`cp0/collect_env.py`、`cp0/validate_cp0.py`、`cp0/cp0_result.json`。
- 证据：`cp0_result.json` = `PASS`、`checks_total=21`、`checks_failed=[]`（manifest 字段/null-reason/资源门/env_id/scope + 五类 schema 合法 + 每类正例接受 + 每类反例拒绝）。
- 运行证据（九件套齐）：`test_reports/f701a/mb/runs/20261115T072204Z_cp0_env/`、`.../20261115T072218Z_cp0_validate/`。
- 基线交付包：`bundle/baseline_manifest.json`（10 claims + sha256 + recompute）+ `bundle/reproduce.md`。

### 7.3 委派台账（实际启动；`task_id` 逐字）

| 阶段标签 | [P]组 | subagent_type | 任务包 | actual agent id | 状态 | 三值（叶） | 备注 |
|---|---|---|---|---|---|---|---|
| `MB-CP0` | P-MB-0 | 主线程内联（非 subagent） | 环境 + schema + dry-run + 资源门 | `当前不可判定（lead 内联执行，无 task 工具返回 ID）` | 已完成 | `已闭合`（CP0 判据 21/21） | — |
| MB-1 | P-MB-1 | general | N 扫描 | `ses_e21e95cdfffeW4leBvDzDemiFh` | 已完成（本轮） | `未闭合` | live 臂 `BLOCKED(no_dev_instance)` |
| MB-2 | P-MB-2 | general | Profiler | `ses_e21e92376ffesS98h5M1aVXC6X` | 已完成（本轮） | `未闭合` | live 臂 `BLOCKED(no_dev_instance)` |
| MB-3 | P-MB-2 | general | 桥探针 | `ses_e21d7d24fffe4hju0iYjMFnJlY` | 已完成（本轮） | `未闭合` | `BLOCKED(bridge_unreachable)` |
| MB-4 | P-MB-3 | general | SLO | `ses_e21cb1262ffeLPCzUggSFAWOgX` | 已完成（本轮） | `未闭合` | live `UNDECIDABLE(insufficient_samples)` |
| MB-5 | P-MB-3 | general | 红先证 | `ses_e21cae05cffez1orpnvfPeK4AN` | 已完成（本轮） | `未闭合` | 产物面达成；欠 GN-004 + live 器械自检 |

**嵌套登记（由各叶轮自行拉起并逐字上报；lead 未见原始 task 结果，标注来源）**：

| 拉起方 | 用途 | actual agent id | 来源 |
|---|---|---|---|
| MB-3 | 桥探针盲复算（外置独立复核） | `ses_e21cd9fe6ffeWY2UHrhTju5I07` | MB-3 上报（launcher-captured） |
| MB-4 | SLO 统计独立复算（不 import 本脚本） | `ses_e21c2aacfffebtqMXG2dSVh8lR` | MB-4 上报（launcher-captured） |

**lead 独立复核（非 subagent 自证）**：`verify/verify_mb.py` → `verify/independent_verify.json` = `PASS`、`checks_total=34`、`checks_failed=[]`、`case_dirs_scanned=63`；其中 72 个 metric 从 `samples[]` 独立重算（nearest-rank），`mismatch=0`；并独立复跑 3 个 GREEN + 3 个 RED（见 `checklist.md §十`）。

### 7.4 叶结果与残余

| 叶 | adapter 状态（代表 case） | artifact 状态 | 残余 / 阻塞门 |
|---|---|---|---|
| MB-1 | PASS（green/selfcheck）、FAIL（RED 期望形态）、PASS（live 脚本按设计完成） | fixture `PASS`；live `BLOCKED(no_dev_instance)` | 结构性：live 采样需只读测量面（`window.__eureka_nscan` 类钩子）→ `UNDECIDABLE(live_injection_surface_unavailable)`，需 IS/PL 接口裁决（E3 闸门包） |
| MB-2 | PASS（3 green）、FAIL（RED 期望形态）、PASS（live 3/3 按设计完成） | fixture `PASS`（`abs_err=0.0ms`）；live 3/3 `BLOCKED(no_dev_instance)` | live `frame_emit` 依赖 dev log；>50MB 分段拼接未实现（硬门）；noop 段和 null（无 mark，非 0） |
| MB-3 | PASS（bridge + offline 夹具） | `BLOCKED(bridge_unreachable)`；五探针 `unavailable`（拒绝=独立确证） | 桥运行期能力未闭合；`need_confirm` 仅在夹具间接覆盖；真机未触发「超时+无 LISTEN」组合 |
| MB-4 | PASS（live/fixture）、FAIL（RED×2 期望形态） | live `UNDECIDABLE(insufficient_samples)`（metrics=[]，5 指标剔除登记）；fixture `PASS`（scope=fixture） | 阈值 `V4-pending` → `judgement=pending`；`terminal_feedback_ms` 用 `commit` 作锚（无 literal `probe_flip` mark） |
| MB-5 | 3×FAIL（RED 期望形态）+ 4×PASS | `redfirst.json` = `PASS`（三类 RED 实际红 / GREEN 实际绿，schema 0 问题） | `IS-MB-1/2/3`（timeOrigin/DOM 命中/注入可达）需 dev → `当前不可判定`；GN-004 未审 |

### 7.5 判读

- **MB 未闭合**；MB-CP0 `已闭合`，MB-CP1/CP2/CP3 `未闭合`。
- **不是 gate**：不阻断 TX/BP/IS 设计起步；状态只以「输入可用 / 不可判定」出现。
- 全部 fixture 产物标 `measurement_scope=fixture`，**不得当 live 产品基线消费**；未写产品红/绿。
- 阻塞门：`BLOCKED(no_dev_instance)`（MB-1/MB-2 live）、`BLOCKED(bridge_unreachable)`（MB-3）、`UNDECIDABLE(insufficient_samples)`（MB-4 live）、`UNDECIDABLE(live_injection_surface_unavailable)`（MB-1 结构性，需 PL/IS 裁决）。
### 7.6 追加修正（append-only，2026-11-15）

- 基线交付包重生成至 v4：`bundle/baseline_manifest.json` = 11 claims（新增 MB.NSCAN.LIVE.ANALYSIS），并补 canonical_artifacts.live / fixture_selftest 两槽与消费规则；§7.2 的「10 claims」以 v4 为准（旧 bundle 未删除，仅重生成）。
- 每 claim 带 measurement_scope（live / fixture / env_facts / offline / derived）与 residual[]；UNDECIDABLE / BLOCKED 项均有显式残余。
- 修正未改动任何叶数字；旧 case 证据目录全部保留（不删不择优）。

## 八、W1-live 执行记录（append-only，2026-11-15 晚）

> 人类授权：MB live 三臂解阻，120/300 墙（--approved-overrun --approval-ref human-20261115-MB-live-300）。
> 环境：共享核 4096(pid 13844)、共享桥 8770(pid 13364) 健康 200；人类 Cherry 23333(pid 27940) 未触碰。

### 8.1 dev 实例（offset 52）与前置门

| 项 | 值 |
|---|---|
| 领用登记 | OFFSET_REGISTRY.md append 领用/释放行（计划面） |
| 端口 | vite 5225 / cdp 9385 / api 23385（起前实测 FREE） |
| owner | runtime_ports pid=30016（electron main）；cdp/api owner=30016；vite owner=28604 |
| 三源一致 | expected(offset) == runtime_ports == 实际 LISTEN owner：一致 |
| API/CDP | API / 200；CDP /json/version 200（Chrome/146.0.7680.188） |
| 资源门 | avail 14.6GB（>=6144）；实例树 RSS 起后一段 ~0.9GB，后段观察到 ~1.9GB（见 8.7） |
| 结果 | PASS（dev/preflight_52.json，env_id_live=594cc592） |
| 启动耗时 | 30.0s（dev/dev52_boot.json） |

### 8.2 live env manifest（新 env，不合并）

- env/env_manifest_live.json：env_id=594cc592、measurement_scope=live、dev_offset=52、kernel/bridge reachable=true。
- fixture/CP0 artifacts 仍用 483ce87b；live artifacts 用 594cc592。两组禁止合并统计（bundle 双 env 已写明）。

### 8.3 委派台账（live 增量；task_id 逐字）

| 叶 | 任务包 | actual agent id | 状态 |
|---|---|---|---|
| MB-3-live（首跑 + env2 修正，同一会话续接） | 桥只读五类探针 live | ses_e215d214affeDm3s22uQOTrdxv | 已完成（arm PASS） |
| MB-1-live | N 扫描 live（seeding + CDP 仪表） | ses_e215832ccffeiFqTxjHeYRKG2f | 已完成（arm 达成，叶未闭合） |
| MB-2-live | Profiler live 三臂 | ses_e213d7fa5ffexWSWuztqPyy2v6 | 已完成（仅 noop；叶未闭合） |
| MB-4-live | SLO 派生 live + V4 比较 | ses_e212bb8c0ffeUjSkRcSyDsZB8R | 已完成（叶未闭合） |
| MB-5-live | 器械自检 + live 红先证汇总 | ses_e212ba1e3ffeg86aVL81fvn4ED | 已完成（增量达成） |

嵌套（各叶自行拉起、逐字上报；lead 未见原始 task 结果）：MB-1 盲复算 ses_e214005ecffe5LQDkqBVyJ6hZy；MB-4 盲复算 ses_e2128b959ffeHwFjUN5LUF5Yv2。

### 8.4 叶结果（live）

| 叶 | adapter（代表） | artifact | 关键结论 |
|---|---|---|---|
| MB-1 | 6 档各 PASS（墙 50–58s）；render red FAIL（期望）；render/analyze green PASS | n_scan/live/n_scan_live_summary.json（6x7=42） | rendered_nodes=min(N,65)：10/20/50 档为 10/20/50；100/160/200 档为 65（产品 MAX_SUBTREE_NODES=64）；path 全 iso，fallback-large live 不可达；VM rebuild/label solve/commit_count = null+reason |
| MB-2 | PASS（12.5s） | profiler/live/profiler_live_noop.json | noop commit_count=0（trace 取得）；terminal=UNDECIDABLE(no_terminal_event_available)；state_only=UNDECIDABLE(no_injection_surface)；idle 窗口 mark 0/11 |
| MB-3 | PASS（5.7s） | bridge_probe/live/bridge_probe.json（env 594cc592） | 4 unavailable + 1 need_confirm（sse_replay）；/state、active set、after_seq、terminal 字段在现桥不存在/不生效（附 file:line）；顶层 status=PASS（arm 完成）+ not_product_verdict=true |
| MB-4 | PASS（0.53s x 7） | slo/live/slo_live.json | fps/long_task 有 live 样本；6/6 档 judgement=undecidable（10/20/50 = display_refresh_coupling；100/160/200 = rendered_capped_at_65）；met 计数 0；3 指标剔除登记 |
| MB-5 | PASS（8 case） | redfirst/live/redfirst_live.json | RF-LIVE-1/2/3 均 RED 实际红（exit 1 + AssertionError）/ GREEN 实际绿（exit 0）；4 臂器械自检 observed=true |

### 8.5 关键实测（供下游读）

- FPS（rAF，1440x900/dpr1）p50：N10 118.42 / N20 117.62 / N50 113.74 / N65(100) 110.74 / N65(160) 110.63 / N65(200) 110.48。
- long task（>50ms）次数：N10 p95=1；N20 6；N50 12；N65 各 14。
- DOM 节点：1199 -> 1725（N=10 -> 65）。
- FPS 110–119 说明面板 >=100Hz，与 V4 的 60Hz 基线假设不可比：一律 undecidable，未用裸值判 met。

### 8.6 红先证 / 器械自检（live）

- RF-LIVE-1 渲染映射：RED AssertionError: rendered_nodes(65) != seed N(200)；GREEN mapping=min(N,65) 通过。
- RF-LIVE-2 reload 发生性：RED timeOrigin unchanged 必红；GREEN 6/6 timeOrigin_changed=true。
- RF-LIVE-3 noop commit=0：RED 篡改 commit=1 必红；GREEN commit_count=0。
- 器械自检：CDP 连接、reload 前后 timeOrigin、rendered_nodes 实测、种子库行数 10->10 / 10->20 / 20->50 / 50->100 / 100->160 / 160->200、__eureka_f02_instrument 置位生效、五探针 attempts/latency/raw sha256。

### 8.7 清理与资源事件

- 清理 PASS（dev/cleanup_52.json）：按自有 launcher/main PID taskkill /T /F；5225/9385/23385 全部释放；4096(13844)/8770(13364)/23333(27940) owner 前后不变；未按名杀。
- 资源事件（如实登记）：MB-5 捕获时 dev-52 实例树 RSS 约 1.9GB（初测 897MB），超 MB 1GB 参考上限；测量已完成，随后立即清理。归因未定；后续 live 注入应先判 BLOCKED(resource_rss)。
- DB 卫生：MB-1 已备份并还原实例 DB（8430 行、seed rows=0、sha256 一致）。

### 8.8 判读与闸门包（不私裁）

- MB 未闭合；MB-CP0 已闭合；MB-CP1 live 面部分达成；CP2/CP3 未闭合。
- E2/V4 闸门包 #1（N 上限）：证据 n_scan/live/n_scan_live_summary.json（rendered=min(N,65)）+ MB-5 RF-LIVE-1。选项：(a) IS 提升 MAX_SUBTREE_NODES 并重测；(b) V4 改基为 min(N,65) 并把 100/160/200 标为不可达；(c) 接受三档 undecidable 并只对 10/20/50 出结论。
- E2/V4 闸门包 #2（FPS 可比性）：证据 slo/live/slo_live.json（fps_measurement=coupled_to_display_refresh）。选项：(a) 60Hz 装置/限帧复测；(b) 定义归一化规则；(c) 永久标 undecidable。
- E3 闸门包 #3（终止/状态注入面）：证据 profiler/live/*。需 TX/BP 提供可观测终止窗口 + IS 提供只读 state-only 注入面（不得由 MB 写产品）。
- BP 能力缺口：桥 4 类契约面未暴露 + SSE 无重放（bridge_probe/live/bridge_probe.json，附 file:line），属 BP 落地范围，MB 只报可用性。

## 九、事故修复与 probe 计数轮（append-only，2026-11-15 夜）

### 9.1 装置事故（D-T3 跨实例写）——已修，红先证已跑

- 事故档：`test_reports/f701a/mb/dev/INCIDENT_20261115_db_crosswrite.md`（现象/根因 file:line/影响/修复/红先证/复发防护 + 相邻缺陷 D-T3-2/3/4）。
- 根因：`seed_sessions.py` L47 `DB_PATH` 写死 `dev-52`，备份路径同写死；`do_seed()` 无归属门。
- 修复：`resolve_targets(own_offset, db_path, runtime_ports)` + 硬门（`dev-<offset>` 逐字匹配、runtime_ports tag/offset/vite 交叉、禁 human profile、offset>0、缺失即拒）；备份改按实例命名；运行先打印 `SEED_TARGET`。
- 红先证（实际两跑，`redfirst/live/rf_cross_instance.py`）：
  - RED-1 `--db-path <dev-52 DB>` → exit 1，`AssertionError: refuse_cross_instance_db: --db-path … is not this instance's DB (…dev-54…); cross-instance write refused`
  - RED-2 `--runtime-ports runtime_ports_dev-52.json` → exit 1，`AssertionError: refuse_cross_instance_db: runtime_ports tag='dev-52' != own tag='dev-54'`
  - GREEN `--own-offset 54 --runtime-ports dev-54` → exit 0，`SEED_STATUS OK`
- dev-52 目标库复核：**8430 行 / seed_rows=0**（IS 已还原，本轮只读复核一致）。

### 9.2 dev-54（offset 54）与前置门

| 项 | 值 |
|---|---|
| 端口 | vite **5227** / cdp **9387** / api **23387**（起前 FREE） |
| owner | runtime_ports pid=1796（electron main）；cdp/api owner=1796；vite 子进程 |
| 启动 | 24.1s（`dev/dev54_boot.json`）；领用/释放已 append 注册表 |
| 前置门 | **PASS**（`dev/preflight_54.json`；r1 曾 `BLOCKED(resource)`：整树 3.6GB/electron 总 3.6GB——见 D-T3-2） |
| live env | `env/env_manifest_live54.json`，**env_id `3bbf8de4`**（r1/r2 中间值 cdf486f3/97c82795 已被取代；旧件保留） |

### 9.3 资源门更正（D-T3-2 / D-T3-3，装置面，已留痕）

- 原门把「整棵 launcher 树」与「Electron 多进程总量」当 1GB 门 → 正常 dev 栈几乎必拦。
- 更正为 spec 语义：`avail≥6144`、**最大单实例进程 <1024MB**、整树 ≤4096MB（硬安全线）；`electron_total` **仅报告**。
- 门本身有红先证：`dev_preflight_54.py --gate-self-test` → `synthetic_bad_pass=False / synthetic_good_pass=True`（能红能绿）。
- **未放宽** spec 的 1GB 判据；`env_manifest_live54.json` 内 `dut_electron_total_limit_mb=1536` 字段为**已知文档漂移**（D-T3-3），下一轮重生成 env 时移除。

### 9.4 probe 计数轮（BLOCKED，未伪造）

- 目标：IS 产品探针计数器（`isoNodeRenders/railRebuilds/labelSolves/labelSolveReuses/cameraApplies/fitCalls/panelRenders/panelCompares`）× 6 档 × (warmup2+7) × OFF/ON 两臂。
- 已打通：CDP `import(<已加载 structureState.ts URL>)` 可取得同一模块命名空间（15 导出符号齐全）；`__eureka_is_probe` / `__eureka_is_incremental` 可置位（产品既有开关）。
- **seed 可控性已验证**：N=10 → `sessions_total=10 / seed_rows=10 / visible_roots=1`，`rendered_nodes=10`，quiet 4.06s ⇒ 本轮 **mirror 回填未复现**（D-T3-4 非确定性）。
- **阻断**：挂载后 `electron_max=1316.7MB > 1024MB`（spec 判据）、整树 4889.7MB > 4096 → `BLOCKED(resource)`，**未 reset/未采样**；红先证 RF-PROBE-1/2 因同门未执行（**记「未执行」，不写通过**）。
- 交付：`n_scan/live/probe/{probe_arm.py,probe_cdp.py,recon_probe.py,redfirst_probe.py,build_probe_summary.py,minimal_probe.json,n_scan_probe_summary.{json,csv},report_probe.md}`；summary `BLOCKED`，缺档 `MISSING`、`n=0`、百分位空。
- DB 已还原：`sessions_total=7930 / seed_rows=0 / visible_roots=1`（backup sha `22452f37…c63ea`）。

### 9.5 MB-2 / MB-3 复核（未改结论）

| 叶 | 结论 | 依据 |
|---|---|---|
| MB-2 | terminal `UNDECIDABLE(no_terminal_event_available)`；state_only `UNDECIDABLE(no_injection_surface)`；noop `commit_count=0` | `profiler/live/*`（env 594cc592）；依赖 TX/BP 终止窗口 + IS 只读注入面 |
| MB-3 | 4 类 `unavailable` + 1 类 `need_confirm`（sse_replay）；`/state`/terminal/after_seq/active_set 缺；顶层 PASS（arm 完成）+ `not_product_verdict=true` | `bridge_probe/live/bridge_probe.json`（env 594cc592） |

### 9.6 清理与共享面

- `dev/cleanup_54.json` = **PASS**：按自有 launcher/main PID `taskkill /T /F`；5227/9387/23387 全释放；4096(13844)/8770(13364)/23333(27940) owner 前后一致；未按名杀。

### 9.7 裁定请求（不私裁）

- **#1 资源门 vs 挂载峰值**：dev 实例挂载 module12 后单进程可达 1.0–1.3GB，贴/越 1024MB。选项：(a) 人类重标定「本实例 RSS」口径（如 1536 单进程，留痕）；(b) 允许分档重启实例后立即采样（降 RSS）；(c) 维持 1024 → probe 计数永久 `BLOCKED(resource)`。
- **#2 N 上限**（承 §8.8）：`MAX_SUBTREE_NODES=64` 使 N≥100 不可达。
- **#3 FPS 可比性**（承 §8.8）：面板 ≥100Hz。
- **#4 终止/状态注入面**（承 §8.8）：需 TX/BP + IS 提供。
- **#5 mirror 回填**：D-T3-4 非确定性；若复现会污染 N 控制，需产品侧口径或运行期开关（不在 MB 写面）。

### 9.8 委派台账（本轮；`task_id` 逐字）

| 叶 | 任务包 | actual agent id | 状态 |
|---|---|---|---|
| MB-1-probe（两轮续接同一会话） | probe 计数 + 红先证 | `ses_e21105609ffe256NRqyVzM7Vov` | 装置打通、采样 BLOCKED(resource) |
| 跨实例红先证 | 装置反事实 | lead 内联（脚本 `rf_cross_instance.py`） | RED×2 实际红 / GREEN 通过 |
| 事故修复 | seed 装置 | lead 内联 | 已修 + 留痕 |

## 十、probe 计数补齐（dev-55，A-6 生效；append-only，2026-11-15）

### 10.1 A-6 资源门口径（PL 裁决，留痕）

- 硬门：`avail≥6144MB` + **探针/适配器进程 RSS ≤1024MB**（F40 `--rss-limit-mb 1024`）。
- 只报告：dev 实例（DUT）单进程/总量/整树 RSS（§4.16 ≈2.6GB 预算），**不作 BLOCKED 依据**。
- 留痕：`test_reports/f701a/mb/dev/A6_resource_gate_scope.md`；门自检 `bad_avail_pass=False / bad_probe_pass=False / heavy_dut_pass=True`。
- 旧 1536 DUT 门作废（承 D-T3-2/3）；新 env 无该字段。

### 10.2 dev-55 与前置门

| 项 | 值 |
|---|---|
| 端口 | vite **5228** / cdp **9388** / api **23388**（起前 FREE） |
| owner | runtime_ports pid=1796→(本实例 electron main)；cdp/api owner 同源 |
| 启动 | 24.0s；registry 领用/释放行已 append |
| 前置门 | **PASS**（`dev/preflight_55.json`；A-6 硬门全过） |
| live env | `env/env_manifest_live55.json` = **`36e34907`** |
| seed | `--own-offset 55 --runtime-ports runtime_ports_dev-55.json`（硬门）；backup→restore 核验 **8168 行 / seed_rows=0** |

### 10.3 6 档 × 2 臂（p50 / p95，7 有效样本；`rendered` 括号为 capped）

| N | arm | rendered | isoNodeRenders | railRebuilds | labelSolves | labelSolveReuses | cameraApplies | fitCalls | panelRenders | panelCompares |
|---|---|---|---|---|---|---|---|---|---|---|
| 10 | off | 10 | 53/53 | 4/4 | 5/5 | 0/0 | 4/4 | 4/4 | 0/0 | 0/0 |
| 10 | on | 10 | 39/39 | 2/2 | 4/4 | 2/2 | 2/2 | 2/2 | 3/3 | 3/3 |
| 20 | off | 20 | 103/103 | 4/4 | 5/5 | 0/0 | 4/4 | 4/4 | 0/0 | 0/0 |
| 20 | on | 20 | 59/79 | 2/2 | 4/4 | 1/2 | 2/2 | 2/2 | 2/3 | 2/3 |
| 50 | off | 50 | 153/255 | 3/5 | 4/6 | 0/0 | 3/5 | 3/5 | 0/0 | 0/0 |
| 50 | on | 50 | 149/199 | 2/2 | 4/4 | 1/3 | 2/2 | 2/2 | 2/4 | 2/4 |
| 100 | off | **65** | 198/330 | 3/5 | 4/6 | 0/0 | 3/5 | 3/5 | 0/0 | 0/0 |
| 100 | on | **65** | 194/259 | 2/2 | 4/4 | 1/3 | 2/2 | 2/2 | 2/4 | 2/4 |
| 160 | off | **65** | 198/330 | 3/5 | 4/6 | 0/0 | 3/5 | 3/5 | 0/0 | 0/0 |
| 160 | on | **65** | 259/259 | 2/2 | 4/4 | 2/3 | 2/2 | 2/2 | 3/4 | 3/4 |
| 200 | off | **65** | 200/330 | 4/5 | 5/6 | 0/0 | 4/5 | 4/5 | 0/0 | 0/0 |
| 200 | on | **65** | 195/259 | 2/2 | 4/4 | 2/3 | 2/2 | 2/2 | 3/4 | 3/4 |

- 其余：`terminalCommits/retreeCommits/labelItemRenders` 全档 `0/0`；`isoRebuilds`/`pointsRebuilds` 与 `railRebuilds` 同值同形。
- `visible_roots=1`（全部档，无 mirror 污染）；`path=iso`（全档）；N≥100 标 `rendered_capped_at_65`。
- **观测口径（非增量判据）**：OFF 臂计数**非零**（产品计数器始终自增，`isProbeBump` 无 `isIsProbeEnabled()` 门控）；`labelSolveReuses/panelRenders/panelCompares` OFF 恒 0、ON 非 0；ON 的重建类计数恒 2、OFF 3–5。**不写「增量已证明」。**

### 10.4 resources（A-6 分类）

| N | 装置 RSS（硬门） | DUT 单进程 max（只报告） | tree（只报告） | avail（硬门） |
|---|---|---|---|---|
| 10 | 36.9–37.1MB | 1132–1262MB | 2200–2308MB | 8971–9041MB |
| 20 | 37.3–37.5MB | 1469–1618MB | 2500–2661MB | 9521–9997MB |
| 50 | 36.9–37.1MB | 1151–1167MB | 2143–2290MB | 8944–9059MB |
| 100 | 36.8–37.2MB | 1478MB | 2536–2632MB | 9404–9501MB |
| 160 | 36.9–37.2MB | 1460–1544MB | 2566–2706MB | 9516–9605MB |
| 200 | 37.4–37.5MB | 810–1116MB | 1916–2206MB | 9008–9752MB |

- 全轮 avail 最低 **8369.8MB**；adapter ≤27.6MB、child ≤45.2MB ⇒ **无 BLOCKED**。

### 10.5 红先证（实际两跑）

| id | RED 实测 | GREEN 实测 |
|---|---|---|
| `RF-PROBE-1` 同一性 | 坏模块 URL → `import_ok=false`、delta 0 → `AssertionError`（exit 1） | 真实 URL → `isoNodeRenders_delta=271`，exit 0 |
| `RF-PROBE-2` 封顶 | 断言 `rendered_nodes(N=200)==200` → 实测 65 → `AssertionError`（exit 1） | `==min(N,65)` → 65，exit 0 |

- `未证明`：①「OFF 臂恒 0」——实测非零，**未做假断言**；② state-only 20 tick = `UNDECIDABLE(no_state_only_injection_surface)`（无只读注入面，未点击冒充、未写 0）。

### 10.6 复核 / 清理 / 台账

- lead 独立复核：`verify/independent_verify_probe.json` = **PASS 114/114**（96 个 counter 统计量从 `samples[]` 独立重算，mismatch=0；12 artifact env/rendered/capped/warmup2/valid7 全过）。
- 汇总：`n_scan/live/probe/n_scan_probe_summary.json` = **PASS**（168 行 = 12 artifact × 14 counter）；缺档 0。
- 清理 `dev/cleanup_55.json` = **PASS**：5228/9388/23388 释放；4096(13844)/8770(13364)/23333(27940) owner 前后一致。
- 委派：MB-1-probe（含两轮补档续接）`ses_e21105609ffe256NRqyVzM7Vov`；A-6 门/装置/清理 lead 内联。

### 10.7 状态

- **MB-1 = `未闭合`**：live N 扫描与 probe 计数已交付；仍欠 N>65 的上限裁决（N≥100 为封顶值）、state-only 注入面、GN-004。
- **MB 子支线 = `未闭合`**；不是 gate；未写产品红/绿；未写「增量已证明」。
