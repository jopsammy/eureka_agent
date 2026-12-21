# 面-B · 核心执行与事件链面 · face-topology（结构面，派生）

> **派生**：派生自 F702 v2.2 topology §一（工作图）/§三（矩阵）/§四（冲突图）/§五（MIS 12）/§六（令牌）。

## 一、面内工作图（D 投影到本面 S_f）

```mermaid
flowchart TD
  E1["①E1 契约"] --> E2["⑤E2 增量投影"]
  A1["②A1 投递"] --> A2["A2 终态"]
  A2 --> C4B["③C4b 入口护栏"]
  C4B --> A3["A3 桥映射"]
  A2 --> A5["A5 去扇出"]
  A2 --> A6["A6 错误帧"]
  A3 --> D5["④D5 主进程映射"]
  A3 -.-> A4["A4 delta 分类"]
  E2 --> A4
  C2["③C2 catch_up"] --> C1["C1 定向 busy"]
  A1 --> C2
  A1 --> D1["④D1 无 4096"]
  E2 --> B8["⑥B8 tool_intent"]
  A2 --> B1["⑥B1 安全阀"]
  B1 --> B3["⑥B3 lease"]
  B3 --> B9["⑥B9 淘汰"]
  B9 --> E2
  D5 --> D2["④D2 热扫"] --> D3["④D3 看门狗"] --> D4["④D4 语义"]
  A3 -.-> RD["→ 面-D D6/D8（消费 canonical/busy）"]
  D5 --> RE["→ 面-E F1/F2"]
```

- **实线=严格/顺序依赖；虚线=接口/消费边（跨面仅接口，无写面共享）。** execution.py 全段 T-exec `A2→B1→B3→B9→E2→B8` 在**本面内**串行。

## 二、点级矩阵（面内）

| 点 | 写面 | 装置 | 依赖 | 独立闭合判据 |
|---|---|---|---|---|
| E1 | contracts+public(s0601) | STATIC | V2 已批+s0601 | 契约允许 delta+测试同步+版本/CHANGELOG |
| A1 | event_port/http_api/router | ISO-KB | R15 E9/E10 | 端口速率≈0；无 10048；21/21；ledger_but_not_live=0 |
| A2 | event_port/execution/adapter/bridge | ISO-KB | A1；V1=A；s0601(若) | `/state` 200+≤5ms+14/14 |
| A3 | bridge | ISO-KB | A2 | part.text→session.next.text.* 三态无重复 |
| A4 | bridge | ISO-KB | E2/A3 | 新核 delta 名覆盖；G06 后无丢文本 |
| A5 | router | ISO-KB | A1 | S=50 O(1)；1.49s 断连消失 |
| A6 | event_port/http_api+s0601 | ISO-KB | A2/C4b | 错误码不误标；EOF 前 error 帧 |
| C1 | adapter/router | ISO-KB | C2 | N=103 定向 1.739ms/374B |
| C2 | router+readmodel | ISO-KB | A1 | catch_up≤350ms；热读≤1ms |
| C3 | bridge+public additive | ISO-KB | A2 | 采信 run_start_seq；12/12 非 null |
| C4b | http_api | ISO-KB | C4a/A1 | 入口护栏 503+Retry-After；A1 不回归 |
| C5 | bridge+cherry-main | ISO-KB | A4/D5 | fresh=1；500ms 缓存保留 |
| D1 | EAS/OCM | STATIC/SI | R15 E2/E3/E11 | 无 4096；fail-closed；≥5 点统一 |
| D2 | EAS | STATIC/SI | D1 | 无 1 req/s；200 行→增量 |
| D3 | EAS | STATIC/SI | D2 | 不重放 /message；失败关闭 |
| D4 | EAS | STATIC | D3 | 1200ms 语义澄清；1820ms 文档化 |
| D5 | EAS | STATIC/SI | A3 | TYPE_MAPPERS 识别；store≠unknown；H1/H2 可采 |
| E2 | model_runner/execution | ISO-KB | E1；B9（T-exec 本面） | 首可见 p50≤424.5ms；写放大≤+10% |
| B1 | config/execution | ISO-KB | 门；A2（T-exec） | 5 步 5/5；无固定轮次上限；四类安全阀注入通过 |
| B3 | execution+aep | ISO-KB | B1；R15 E12 | lease active→released；无 FENCING_STALE |
| B8 | execution+tool_intent | ISO-KB | E2；V5=A | 默认给工具；`tools=None`=0 |
| B9 | execution | ISO-KB | B3 | `_sessions` 有界；读面回落 |

## 三、冲突图 + 独立集

- **同文件串行边（面内）**：
  - T-exec **全段（本面内）**：A2 → B1 → B3 → B9 → E2 → B8
  - T-event：A1 → A2 → A6；T-http：A1 → C4b → A6；T-router：A1 → A5 → C2 → C1
  - T-bridge：A2 → A3 → C3 → A4 → C5；T-adapter：A2 → C1
  - T-cherry-main：D5 → D1 → D2 → D3 → D4 → C5
  - T-contract-event：E1
- **面内 [P] 候选**：仅 `{A4, C2}`（W5，bridge ≠ router）与 `{C3, C1}`（W6，bridge ≠ adapter/router）两组（文件互异、无组内严格依赖）；**execution.py 全段（A2→B1→B3→B9→E2→B8）与 cherry-main EAS（D5→D1→D2→D3→D4→C5）为单写者串行车道，不入 [P]**；实际并发按 3 收窄。
- **装置**：ISO-KB 可共存（offset 隔离）；DEV-SI（D1–D5）与面-A F3、面-D 渲染测量错峰。
- **跨面**：仅接口消费（面-C B2←B1 安全阀基线；面-D D6/D8←canonical/busy；面-E 测量），**无写面共享**。

## 四、锚点支线树（面内委派）

```
面-B leader（Stream A 关键）
├─ ①契约支线（E1）                              [可交子代理]
├─ ②事件链支线（A1→A2→C4b→A3→A5→A6）            [可交子代理；单车道串行]
├─ ③读面支线（C2→C1；C3；C4b；C5）               [可交子代理]
├─ ④主进程消费支线（D5→D1→D2→D3→D4→C5）         [可交子代理]
├─ ⑤增量投影支线（E2）                           [可交子代理]
└─ ⑥执行引擎支线（B1→B3→B9→B8，T-exec 全段）      [可交子代理；与②⑤同 execution.py 串行]
```

## 五、调度

- **W1**：E1（STATIC）。**W2 单车道**：A1→A2→C4b→A3→A5→A6。**W3 execution 串行车道（非 [P]）**：A2→B1→B3→B9→E2→B8。**W4 cherry-main 串行车道（非 [P]）**：D5→D1→D2→D3→D4→C5。**W5 [P]**：{A4,C2}。**W6 [P]**：{C3,C1}。实际并发 ≤3。
- **令牌**：T-contract-event→T-http→T-event→T-router→T-exec(全段)→T-config→T-modelrunner→T-toolintent→T-bridge→T-adapter→T-cherry-main→T-cherry-ocm；固定序无逆序。

## 六、回退点

| 点 | 回退 |
|---|---|
| A1 | 50ms 轮询；A2 不启动 |
| A2 | 事故临时旧读路标 compat（需人类确认） |
| A3/D5 | 旧 mapper+idle GetHistory |
| A4/E2 | delta_sink=None |
| C1 | 全表 busy（记录成本） |
| C2 | 账本读路径 |
| D1 | 旧 resolve（仅紧急） |
| B1 | 恢复原默认上限 |
| B3 | 仅保留 E12 |
| B8 | 维持硬门（仅异常） |
| B9 | 不淘汰 |

## 七、三段交接（强制）

- **(1) 工程过程**：派生自 topology §一/三/四/五/六。
- **(2) 交接状态**：**`已闭合`（人类签收 2026-11-26）**；execution 全段面内 T-exec 串行；六叶残差批 `before == 前叶 after` 串行链成立（GN-004 三审裁定）。
- **(3) 最终结果**：面内 DAG+矩阵+冲突/独立集+支线树+调度+回退在案；execution 全段面内串行，无跨面写面；实际并发峰 3（含 live 回填）。

## 八、变更区（append-only）

> v0（2026-11-24）：派生首版。
> v1（2026-11-24）：5 面重构——B1/B3/B8/B9 并入（T-exec 全段面内）；D6/D7/D8 移至面-D 渲染消费。
> v2（2026-11-26）：**面-B 已闭合（人类签收）**——三段交接更新；§九 执行基线保留（v3–v24 留痕在 `face-tasks.md §八`）。

## 九、执行基线 v1（面-B leader 冻结 · 2026-11-25 · 门后首波次）

> **历史快照声明**：本节 9.1 的逐点「未闭合/未实现」是**门后首波次开工前的勘察快照**；现行状态以 §七 三段交接 + `face-tasks.md §八 v25`（人类签收闭合）为准。本节保留作可回溯基线，不回写。

### 9.1 勘察结论（本波次计划输入；均为可复算证据，不沿用规划期假设）

| 项 | 现状（证据） | 判定 |
|---|---|---|
| 执行门 | `test_reports/f702/gate/GATE_RECORD.md` = `OPEN`（人类 2026-11-25 签收；INV-GATE-1/2/3 齐） | 门后执行可起 |
| E1 公共面 | `public/schema/prokaryon/event_envelope.schema.json` **1.1.0** 已落盘（Geass；`.trae/documents/20261125_模块0_F702E1契约delta解钉.md`） | 公共面已闭合 |
| E1 模块面 | `contracts/architecture_contract@1.json:53-55` 仍列 `part.text.delta` 为禁入生产（mtime 11/10）；S1–S16 全未同步 | `未闭合` |
| A1 | 无取证证据；`http_api.py` 有 503（EUREKA_NOT_READY）但无 `Retry-After`（Retry-After 属 C4b） | `未闭合` |
| A2 | R15 已落 TX4 terminal + `run_start_seq`（`execution.py:208-276`、`router.py:120-157`） | `未闭合`（待 `/state` 出口 4/4 取证） |
| A3 | `u0_http_bridge.py` 仅有 `DELTA_EVENT_TYPES`（2857-2862），**无 durable `part.text`/`message.assistant` → `session.next.text.*` 映射** | 未实现 |
| A4 | `DELTA_EVENT_TYPES` 仅 `text.delta`/`reasoning.delta`；新核 `session.next.text.started` 未纳分类 | 未实现 |
| B1 | `DEFAULT_MAX_TOOL_ROUNDS=None`（F701-a 已解除硬上限）；**四类非计数安全阀缺失**（无 progress/budget/stall 判据） | 部分 |
| B3 | E12 lease reclaim 在（`LEASE_RECLAIM_REASON`/`_release_lease_quietly`）；终态 active→released 未对账 | 部分 |
| B9 | `_sessions`（`execution.py:334`）无淘汰路径 | 未实现 |
| B8 | `execution.py:868-869` = `tools = TOOL_SPECS if tool_intent else None`（硬门）；V5=A 要求默认给工具 | 未实现 |
| E2 | `delta_sink` / `part.text.started` 全仓 **0 命中** | 未实现 |
| C2 | `router.py` 无 `catch_up`；readmodel `projector.catch_up` 已有（`projector.py:515`）但未接 router | 未实现 |
| C4b | `http_api.py` 无 `Retry-After` | 未实现 |
| D 组 | `EurekaAgentService.ts` 仍含 `:4096` 直连/回退痕迹（`:12/:8177/:9253/:9695`）；OCM 实路径 = `cherry-studio-v1.9/src/main/services/OpenCodeKernelManager.ts`（59.6KB） | 待逐点取证 |
| 资源 | `avail = 16.8GB`（≥6144MB）；无本面运行中叶 | 资源门通过 |

### 9.2 拓扑复核结论（本波次）

- **结构**：3 车道 —— ①T-exec 单写者（A2→B1→B3→B9→E2→B8，独占 `session/execution.py`）；②T-http+T-event+T-router（A1→C4b→A5→A6；C2→C1 后续）；③T-bridge+T-cherry-main（A3→C3→A4；D5→D1→D2→D3→D4→C5）。**实际并发 ≤3**。
- **顺序**：W1（E1 模块同步 ∥ A1）→ A2 → 三车道并行 → W5 `{A4,C2}` → W6 `{C3,C1}`。
- **嵌套**：深度 1（面 leader → 叶）；不建下级中层（各车道文件族单一、无组级产物再分发，防空壳）。
- **计划外增补（登记）**：**E1 模块同步拆两段**——S1/S2/S3/S10/S14/S15（契约 JSON/compat 文档）交「契约叶」；S4/S5/S6/S7/S8/S9（`test_a1_model.py`/`execution.py`/`projector.py`）**并入 E2 叶**由 T-exec 单写者承接（理由：execution.py 单写者纪律；避免 E1 与 E2 双写）。
- **不变**：execution.py 全段串行、EAS 串行车道、[P] 仅 `{A4,C2}`/`{C3,C1}`。

### 9.3 组级契约（每叶派发即冻结）

| 叶 | 写面（只写） | 交付物 | 消费者 | 验收 | 回退 |
|---|---|---|---|---|---|
| E1-sync | `contracts/architecture_contract@1.json`、`contracts/truth_hot_contract@0.json`、`compat/**` | S1/S2/S3/S10/S14/S15 同步 + 版本/CHANGELOG | E2 / A3 / D5 | JSON 可解析 + 契约测试 + 字面漂移消除断言 | 契约回滚（保留原值） |
| A1 | `session/http_api.py`、`event_port.py`、`router.py`（SSE 循环） | 连接复用 + 订阅唤醒 | A2/A5/C2 | 端口≈0 / 10048=0 / 21/21 / ledger_but_not_live=0 + prereg 两门 | 50ms 轮询开关 |
| A2→T-exec | `session/event_port.py`、`execution.py`、`u0_kernel_adapter.py`、`u0_http_bridge.py`（终态段） | TX4 14 字段终态 `/state` | D6（面-D） | `/state` 200 + ≤5ms + 14/14 | 旧读路 compat（须人类确认） |
| W2 尾 | `http_api.py` / `router.py` / `event_port.py` / `bridge` | C4b/A5/A6 | 面-D/面-E | 503+Retry-After；S=50 O(1)；error 帧 | 移除护栏 / fan-out / 旧错误码 |
| T-exec | `execution.py`（+`config.py`/`model_runner.py`/`tool_intent.py`/`aep/**`） | B1/B3/B9/E2/B8 | 面-C（B2 安全阀基线）/面-E | 5 步 5/5；lease released；`_sessions` 有界；p50≤424.5ms；`tools=None`=0 | 恢复上限 / 仅 E12 / 不淘汰 / delta_sink=None / 硬门 |
| bridge 尾 | `u0_http_bridge.py` | C3/A4/C5 | 面-D/面-E | 12/12 非 null；新核 delta 覆盖；fresh=1 | additive s0601 / 旧分类 / 500ms |
| cherry 车道 | `EurekaAgentService.ts`、`OpenCodeKernelManager.ts` | D5→D1→D2→D3→D4→C5 | 面-D/面-E | TYPE_MAPPERS 命中；无 4096；无 1req/s；不重放 | 旧 mapper / 旧 resolve / 低频兜底 |
| read 尾 | `router.py`、`u0_kernel_adapter.py` | C2→C1 | 面-D（D8） | catch_up≤350ms；N=103 1.739ms/374B | 账本读 / 全表 |

- **纪律复用**：每次派发必须携带 lelouch 召回块；迭代点（A1/A2/A5/B1/C1/C2/E2）必走「预注册→实施→反馈→判定」，`prereg.mtime < P1 采样 start`，fail 只开新轮；正式执行经 `test_reports/_harness/test_entry_adapter.py`；`BLOCKED/UNDECIDABLE` 不得写 PASS；单案 ≤120s、整轮 ≤300s、`avail≥6144MB`、RSS≤1GB；不重启共享核/桥、不按名清场。
