# C4a 判决（verdict）——u0_capacity_params.py 单点容量参数

- run: `test_reports/f702/c/c4a/run-20261124T135940Z_28220`
- 角色：面-A 叶（C4a / G05）；人类 V9（2026-11-24）：**保留 + 门前提早跑**
- 上游判据：`spec.md §十三-10`、`topology.md §三 C4a + §八 C4a brief`、`checklist.md §二 C4a`、`tasks.md`（C4a 行 L40 / L125 / L197）
- 执行入口：`test_reports/_harness/test_entry_adapter.py`（通道 A；`--mdlt-gate off`）
- **不宣称 C4a 闭合**；本文件只给本叶判据结论（面级/门判仍归 lead 与人类）

## A. 四优先级逐条三值 + 总三值

> 判据域 = **桥侧准入路径**（C4a 单文件职责域）。改前 = 缺省 8（RED），改后 = 缺省 48（GREEN）。证据 = `sat_test/baseline|verify/probe_result.json` + `sat_test/adapter_baseline|adapter_verify/**`。

| 优先级 | 判据（spec §十三-10） | 实测（改后） | 改变前 | 三值 |
|---|---|---|---|---|
| **P1 有效利用** | 连接复用 / 多路 / 用足容量 / `ledger_but_not_live=0` | 复用：6 次 GET 同一连接 → accepted Δ=1、keepaliveRequests Δ=5（0.833）；合流：4 并发 → leader=1/joined=3；`sseClientBusy(16) − 实测活在流(16)=0`；`sseHandoffs=16`、`sseRejected=0`（未用满不拒） | PASS | **PASS** |
| **P2 不机械约束 LLM·人类** | 不按 agent 数 / 委派深度 / 实例数设硬上限；硬件内多实例不被阻断 | 静态：14 个容量参数无 AGENT/DEPTH/INSTANCE 维度；env 可覆盖（64→64）；动态：16 并发 SSE（≈ 硬件余量内合法多实例数级）**0 拒** | **16 并发 → 8 拒**（缺口） | **PASS** |
| **P3 优雅回收** | 空闲回收 / 无泄漏 / 无僵尸 | keep-alive：置 0.4s → `keepaliveIdleClosed Δ=1`、`connectionsBusy→0`；SSE：关闭后 `sseClientBusy→0`（token 归还）；泵缓冲有界参数被 `_CoalescingWriter` 消费 | PASS | **PASS** |
| **P4 优雅墙** | 真饱和才 503+Retry-After；墙贴近实测容量；正常并行不触发 | 墙 = 48 = 上游 SSE 池 `SSE_MAX_CONNECTIONS`（每条下游 SSE 占 1 条上游流，1:1）；16 并发 → 0×503；wall+1=49 并发 → 48 admitted / **1 rejected + `Retry-After: 1`**；容量参照：worker 24 / 上游池 48 / OS 动态端口 1024+13977 | 墙=8（预算值），16 并发即 8×503；墙 << 容量 48 | **PASS** |

**总三值：`PASS`**（范围 = 桥侧准入；核侧上游池物理饱和端到端见 D-1）。

**红线自检**：本改动是把墙从「实例预算 8」抬到「实测容量 48」，不是"低墙阻断正常并行"；拒绝语义未改（仍是 `SseClientCapacityExceeded` + `Retry-After: 1`）。

## B. 产出路径清单

| 路径 | 内容 |
|---|---|
| `run-20261124T135940Z_28220/audit.md` | 14 参数清单 × 四优先级映射（改前静态审计） |
| `run-.../impl_diff.md` | 改动清单（前/后值、依据、影响面、回退值）+ 实际 sha / 单文件证明 / 回归冒烟 |
| `run-.../_snapshot_pre/u0_capacity_params.py` | 改前快照（9230B） |
| `run-.../_snapshot_pre/MANIFEST.json` | 快照元数据：`sha256=BD01A0DA…AA004`、bytes、时间 |
| `run-.../sat_test/baseline/probe_result.json` | **RED**（改前）四优先级检查（FAIL：P4-WALL / P4-NORMAL-16） |
| `run-.../sat_test/adapter_baseline/**` | F40 适配器 run（case=FAIL；time_wall/orphans/resources/phases） |
| `run-.../sat_test/verify/probe_result.json` | **GREEN**（改后）全部检查 true |
| `run-.../sat_test/adapter_verify/**` | F40 适配器 run（case=PASS；total_wall 9.868s） |
| `run-.../sat_test/README.md` | 证据索引 + 逐项取证对应 + 复算命令 |
| `run-.../sat_test/_debug/**` | 开发期直跑（**非证据**） |
| 产品文件（唯一写面） | `modules/模块0_核适配层/u0_capacity_params.py`（改后 sha256 `6A79AC47…FED3015`） |
| 探针（证据域） | `test_reports/f702/c/c4a/_probe/c4a_sat.py`（不写产品） |
| 装置登记 | `test_reports/instances/OFFSET_REGISTRY.md` 追加 offset **101**（in-process loopback；RELEASED） |

## C. 闸门包（需上级 / 人类裁）

| # | 分叉 | 选项 | 默认（若不答） | 不答后果 |
|---|---|---|---|---|
| C-1 | **MDLT recipe 未登记**：`f702_c4a` 仍 `0.0.0` skeleton，未入 `mdlt-machinery/references/recipes.yaml`（skill 资产写面，非本叶可写） | (a) G-B lead 登记 v1.0.0 + manifest 升版（门判前） (b) 本 run 作**通道 A**证据受领 (c) 另起 | (b) 默认按通道 A 受领 | 不登记 → 该 run 不能作 MDLT 正式证据（不影响 C4a 四优先级结论） |
| C-2 | **正式变更档**：rules-6 要求 `.trae/documents/YYYYMMDD_模块0_…md`；本叶写面不含该目录 | (a) 面 lead 以本 `impl_diff.md` 内容补档 (b) 直接接受证据域文档 | (a) | 合流前文档完整性检查可能拦 |
| C-3 | **ISO-KB 装配口径**：容量参数为桥侧；上游在 `connect_event_stream` 生产接缝替身化，**未起真实隔离核** | (a) 受领桥侧准入证据 (b) 面级用真隔离核补端到端 503 (c) 不接受桥侧 | (a) | P4 的「核侧上游池物理饱和」仍为 residual（D-1） |
| C-4 | **既有单测 1 失败**：`test_a2_sse_handoff_frees_worker_slot`（healthz 首调 4072.7ms > 测试 2s；测试显式设 SSE 上限=4，不读缺省） | (a) 归环境性/他支线 b7 状态，不计本改动 (b) 要求本叶修（超写面） | (a) | 不影响本改动判定；列为观察项 |

## D. 未闭合项（显式列出，非沉默）

1. **核侧端到端饱和（residual / UNDECIDABLE）**：真隔离核 + 真上游池打到 48 条 SSE 的物理饱和与 503 时点，本叶未测（替身化上游）；属面级 ISO-KB 全链。
2. **MDLT 正式证据链**：recipe 未登记、manifest 仍 `0.0.0`（C-1）。
3. **正式变更档**：`.trae/documents/` 未落（C-2，超写面）。
4. **O(n) 缓冲最坏内存**：48 × `SSE_COALESCE_MAX_BUFFER_BYTES(4MiB)` 为理论最坏（仅在客户端长期停读时逼近），本 run 未做停读注入——非判据缺口，属压测风险登记。
5. **C4a 面级闭合**：未宣称；本叶结论待 lead 与门判吸收。

## E. 元纪律自查结论（G0，role=叶）

- **角色**：叶（面-A / C4a），闭合单元 = 单文件参数 + 四优先级桥侧证据；未因"规模变大"转中层（无共享基线/无多独立子闭合）。
- **四锚已读**：`spec.md §十三-10`（386-402）、`topology.md §三 C4a L160 + §八 C4a L379`、`checklist.md §二 C4a L57`、`tasks.md` C4a 行（L40/L125/L197）——均读原文，非二手摘要。
- **拓扑复核**：本任务单写面 + 单装置（in-process loopback）+ 无跨线共享 → **保持叶，不建层**（造层=空壳）。
- **独立核对**：结论对象含自建探针/自算指标 ⇒ 已把**判据可复算性**外置为：同一探针在「改前代码」跑出 FAIL、「改后代码」跑出 PASS（红先证 + 反向对照），且 F40 适配器留痕；**未**做第三方盲复算（若需，建议面 lead 用 `sat_test/README.md` 复算命令盲跑一次）。
- **未越级**：不写 `current-note.md`、不写 `.trae/**`、不宣称 C4a 闭合、不动共享核/桥/他路进程；仅清本进程内 server（daemon 线程随进程退出）。
- **失败如实**：既有单测 1 失败、真核端到端未测、recipe 未登记——均列入 C/D，不写成 PASS。
