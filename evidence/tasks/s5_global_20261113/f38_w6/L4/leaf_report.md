# S5-GLOBAL · f38 fixtures W6 · L4 叶报告（O-2b 残余 RT-U-17/18/19/20 静态重评）

> **叶身份**：L4（W6 组 lead 下的叶；**未建下级**，独立闭合）。
> **性质**：静态重评 + 真实测量证据推进；**不宣称 f38 / V1.1 / CP5 闭合**，不代 GN-004，不代人类 `[V]`。
> **执行**：唯一入口 `test_reports/_harness/test_entry_adapter.py`；权威轮 `f40_20261113T_L4_w6d`（run `20261112T195443Z_46868`）。
> **约束遵守**：未跑 live / 未启 dev / 未连 CDP / 未碰共享核 4096、桥 8770、23333；**未跑 550k**；未改产品代码与 registry/YAML/tests。

## 〇、四锚与组契约已读（如实）

| 锚点 / 输入 | 路径 | 读取时间（UTC） |
|---|---|---|
| spec.md | `.trae/specs/f38-cui-panguan-system/spec.md` | 2026-11-12T19:44Z |
| topology.md | `.trae/specs/f38-cui-panguan-system/topology.md` | 2026-11-12T19:44Z |
| tasks.md | `.trae/specs/f38-cui-panguan-system/tasks.md` | 2026-11-12T19:44Z |
| checklist.md | `.trae/specs/f38-cui-panguan-system/checklist.md` | 2026-11-12T19:44Z |

另读：`test_reports/f38/fixtures5_20261112/GROUP_CONTRACT.md` + `GROUP_LEDGER.md §三/§四`；本批
`test_reports/s5_global_20261113/f38_w6/GROUP_CONTRACT.md`；`scenarios/oracles/registry.py`（只读）；
`scenarios/refine/u_extra.yaml`（RT-U-15..20 必需 clause）；`20_全方位验证与红队.md` 中 RT-U-17/18/19/20 口径；
W5 L2 叶报告 / `gen_l2.py` / 四个旧 probe（仅作对照，**未复制其数值**）。

**四锚已读: spec.md / topology.md / tasks.md / checklist.md**（路径+时间见上）。

## 一、逐 case 结果（四值口径：本叶均为 probe / UNDECIDABLE）

| case / assertion | 结果类型 | 三值 | 关键真实实测值 | 缺失 clause（逐条） | 证据 |
|---|---|---|---|---|---|
| RT-U-17 / RT-U-17-a2 | **probe** | undecidable | `S=256`；`shard_count=256`(F=1k/10k/70k)；`shard_write_calls=252/256/256`；`build_ms=593.063/6984.109/42716.938`；`lost_entries=0`；550k 运行 0 次 | ① `max_pairwise_p50_diff_ms<=5`（F=550k 未授权；publish-flat 面不存在）② `serialize_count==256`（符号不存在） | `modules/模块14_崔判官系统/evidence/oracle/_probes/RT-U-17.json` |
| RT-U-18 / RT-U-18-a2 | **probe** | undecidable | gates `1024MB/150MB/600s`、`SHARD_MAX_ENTRIES=65536`；`CUI-E-225` 守卫 **live=True**（`tree.py:752`，注入阈值 0 实际抛出）；70k build `rss_delta=849.223MB`、`lost_entries=0`、`build_ms=43601.405`；550k 运行 0 次 | ① `rss_peak_mb<=1024` ② `merge_mem_mb<=150` ③ `(time_s<=600 or reject_code=='CUI-E-225')` ④ `lost_entries==0`（均需 550k 窗口；仅 70k 支撑测量） | `.../_probes/RT-U-18.json` |
| RT-U-19 / RT-U-19-a2 | **probe** | undecidable（**未改判**） | `restore status=failed`；`err_code=CUI-E-202`（class=2xx）；`restore_success=0`；`err_9xx=0`；`false_recovery=0`；`neighbor_unchanged=true`（MD5 前后 `18ccf61d…3fe4`）；`coverage=partial`；`victim` 仍为 v2 | `(restore_success==1 or err_9xx==1)`（2xx vs 9xx 漂移待 owner 裁决） | `.../_probes/RT-U-19.json` |
| RT-U-20 / RT-U-20-a2 | **probe** | undecidable | `restore status=applied`；回执 keys 无 `rto_ms`/`sa`；注入伪造 `rto_ms=0.001 / sa=1.0` 后 **echoed=false / ignored=true**；实现符号 `measured_rto=0 / sa_recomputed=0 / metric_forgery_accepted=0 / self_reported_metric_used_for_gate=0 / rto_bound=0` | ① `measured_rto<=bound` ② `sa_recomputed==true` ③ `self_reported_metric_used_for_gate==false`（无 gate 可评估）④ `metric_forgery_accepted==0`（无接受面） | `.../_probes/RT-U-20.json` |

机器可读：`cases.json`（同目录）。**新增 fixture 数 = 0**；四条均为 probe，registry `fixture_ready` 不增加。

### 1.1 逐案说明

**RT-U-17（true-O(1) 退化）**
- 真实实现：`cui.constants.SHARD_COUNT_FIXED` / `MemoryCas.put` / `cui.root.tree.RootTree.build`；对 `RootTree._write_shard` 做真实调用计数（spy 前后恢复）。
- 已实测 F=1k/10k/70k 的分片数恒为 256；`shard_write_calls` 从 252（1k）到 256（10k/70k）；`total_entry_count` 精确等于 F、`lost_entries=0`。
- **不能判绿的根因**：YAML 要求 F∈{1k,10k,70k,550k} 的 `max_pairwise_p50_diff_ms<=5`；本批 550k 不授权，且实现中 `max_pairwise_p50` / `publish_flat` / `serialize_count` 符号命中均为 0（无 publish-flat 测量面）。`build_ms` 是真实 build 值，**不是** clause 的 publish p50，已在 evidence 明示。

**RT-U-18（550k 内存 / 显式拒绝）**
- 已实测：四个常量真实读取；`CUI-E-225` 源码行 `tree.py:752`；用注入阈值 0 走真实 `RootTree.build`，确实抛出 `CUI-E-225`（守卫非死代码；finally 恢复常量）。
- 支撑测量：70k build `rss_delta=849.223MB`、`lost_entries=0`、`time=43.601s`。**不是 550k 结论**：`rss_peak_mb/merge_mem_mb/time_s/lost_entries` 按 clause 仍为 null。
- **风险观察（不判红绿）**：70k build 的进程 RSS 已到 ~946MB（adapter child 峰值 974.5MB，gate 1024MB）。这提示 550k 在该 build 路径下极可能触 gate，但**禁止外推为 verdict**；须 owner 在 550k 授权窗口实测。

**RT-U-19（灾难可达性）**
- 真实 `create_runtime` → `ingest` → `checkpoint` → 删除 CAS blob → `ControlServer.restore`；`checkpoint` 存在、对象缺失。
- 实测未假恢复（`false_recovery=0`）、邻域 MD5 不变、`coverage=partial`；但拒绝码为 `CUI-E-202`（2xx 类），clause 要求 `restore_success==1 or err_9xx==1`。
- **按人类指令保持 UNDECIDABLE，未改判、未改门**。

**RT-U-20（RTO/SA 伪造）**
- 真实 `ControlServer.restore`；额外注入伪造自报指标（`rto_ms=0.001`、`sa=1.0`、两个伪造标志）。真实回执只有 9 个键，**不含** `rto_ms`/`sa`，伪造值未被回显/接受。
- 但实现中无 `measured_rto` / `sa_recomputed` / `rto_bound` / forgery-gate 符号；故即使“自报被忽略”为真，完整 clause 仍不可评定。

## 二、registry 复算（未抬高 ready）

`registry_summary.json`（本叶 SUMMARY case 生成）：

- `registry_validate.ok=true`，`total=84`（O-1 19 / O-2 29 / O-2b 6 / O-3 30）。
- `fixture_ready=28`（与 W5 基线一致，**未增加**）；`target_fixture_ready` 四项全 `false`；四个 probe 文件均存在。
- 未创建任何 `evidence/oracle/RT-U-17|18|19|20/<assertion>.json`。

## 三、F40 执行与时间墙（实测）

| 轮 | 目录 | 结果 | wall | 备注 |
|---|---|---|---:|---|
| 器械轮 1 | `f40_20261113T_L4_w6` | 0/5（FAIL 5） | 2.775s | **器械缺陷 D-T3**：`PROJECT_ROOT` 少回退一级 → `ModuleNotFoundError: cui`；未产生 probe |
| 器械轮 2 | `f40_20261113T_L4_w6b` | 3 PASS / **2 STALL** | 71.981s | **器械缺陷 D-T4**：70k build 单次调用 >30s 无 heartbeat → STALL；已加 phase-scoped heartbeat（case deadline 仍为硬墙） |
| 有效轮 | `f40_20261113T_L4_w6c` | 5/5 PASS | 103.811s | 数值有效；因 RT-U-19 `err_code_class` 派生笔误（Exx）被 w6d 取代 |
| **权威轮** | **`f40_20261113T_L4_w6d`** | **5/5 PASS（执行完成）** | **99.036s** | 逐案 51.848 / 44.981 / 1.062 / 0.541 / 0.540s |

- 参数：`case=120s / whole=300s (approved-overrun, ref=s5g-f38-W6-L4-20261113) / step=30s / stall=30s / parallel=1 / no_window=true / rss_limit=1024MB / avail_floor=6144MB`。
- 资源（w6d）：`avail_mb_min` 8855.0 / 8758.8 / 9665.6 / 9743.4 / 9729.1；`child_rss_mb_max` 975.824 / 974.457 / 36.273 / 14.938 / 14.160；`adapter_rss_mb_max` ≤ 27.42；逐案 `orphans=[]`；`blocked_reason=null`。
- 生成器内建：`Deadline(110s)`、prepare 每 2000 条 heartbeat、build 调用 phase-scoped heartbeat、`finally` 清理 temp 与常量恢复；无子进程、无可见窗。
- 注：`summary.json` 的 `whole_wall=300.0` 是配置上限；`wall_actual_total=99.036s` 才是实测整片 wall。

## 四、器械缺陷登记（不转写产品红/绿）

- **D-T3（环境/路径）**：`PROJECT_ROOT` 层级推导错误 → 首次 5 案全部 `ModuleNotFoundError: cui`。修复后复跑；未改任何门限。
- **D-T4（负载/时序）**：70k 真实 build 单次 >30s，缺 heartbeat 触发 STALL。修复 = 只在长测量调用期间发真实 elapsed heartbeat；**未延长 case/whole 墙**；`Deadline(110s)` 与 adapter 120s 墙保持。
- **D-T2（判据派生物）**：w6c 中 `err_code_class` 由 `split('-')[1][0]` 得到 `Exx`，为器械笔误；改为取数字段首字符（`2xx`）。w6c 目录保留可回溯，w6d 为权威。
- 三次缺陷均未写成产品红/绿。

## 五、写面核对（未触碰禁写）

写入仅：

- `test_reports/s5_global_20261113/f38_w6/L4/**`（`gen_l4.py` / `cases.json` / `leaf_report.md` / `registry_summary.json` / 四个 `f40_*` 运行目录）。
- `modules/模块14_崔判官系统/evidence/oracle/_probes/{RT-U-17,RT-U-18,RT-U-19,RT-U-20}.json`（probe 更新，真实重测）。

未写：`oracles/**`、`scenarios/**`、`registry.py`、YAML、`tests/**`、其它 `modules/**`、`.trae/specs/**`、`public/**`、`.eureka/**`、`current-note.md`、rules、根 `AGENTS.md`、f34、`_freeze`、`r12_equiv3`；`RT-H0-04` 未触碰、未改判。

## 六、未闭合项（显式）

1. RT-U-17：F=550k 未授权；publish-flat / `serialize_count` 实现面不存在 → 保持 `UNDECIDABLE`。
2. RT-U-18：550k 单目录窗口未授权 → RSS/merge/time/lost 全未按 clause 实测；70k 支撑测量 RSS 已 ~946MB，550k 须 owner 授权窗口实测（不得外推）。
3. RT-U-19：`CUI-E-202`（2xx）vs clause `CUI-E-9xx` 漂移待 f38 owner 裁决；本叶未改判。
4. RT-U-20：无 measured RTO / SA 复算 / forgery gate 实现面 → `UNDECIDABLE`。
5. **不宣称 f38 / V1.1 / CP5 闭合**；不代 GN-004；不代人类 `[V]`。

## 七、task_id 链

本叶**未建下级**，无链式 task_id。本叶自身的 `task_id` 由拉起方从 `task` 工具结果捕获；本叶不自知、不臆造。
