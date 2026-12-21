# f39 · S-D3c · 静态核查证据（T9 / S3 / S5 / S4 / T10 旧 record）

> 身份：S-D3c（f39 W1 机器残余叶）· 2026-11-07 11:12（本地）
> 性质：**只读静态核查 + 证据整理**。未跑 live、未启动 dev、未重启共享核/桥、未改产品码。
> 写面：`test_reports/f39/**`、f39 `ledger/**`、`note.md`。
> 口径：**f39 未闭合、W1 未闭合**；本文件只给「现状 / 判据 / 证据 / 缺口」，不宣称闭合。

---

## 一、T9 同帧（`frameId` 相等 + ≤200ms）

### 1.1 现有探针 / 证据

| 项 | 路径 / 值 | 状态 |
|---|---|---|
| 探针 | `test_reports/f39/w7/live_20261105/probe_case_t9_timing.py` | 存在；只读 DOM |
| 历史结果 | `.../case_t9_timing.json`：`value=UNDECIDABLE`、`reason=modal_not_open`；`action.ok=false` | 未建立观测 |
| 汇总 | `.../results.json`：`T9-frame = UNDECIDABLE`（DOM 不暴露 terminal frame frameId；精确埋点被 panel/session 绑定异常阻断，O1） | 未建立观测 |

**现有探针 oracle 的实际判据**（`probe_case_t9_timing.py:167`）：

```python
ok = bool(t9.get("frameId")) and t9.get("deltaMs") is not None and t9["deltaMs"] <= 200
```

即：**仅**「receipt 有 frameId + 收据/节点时间差 ≤200ms」。**未断言** record.frameId 与 terminal frame.frameId 相等，**未断言** root 帧，**未做** registry/record 对账。

### 1.2 可观测面静态地图（2026-11-07 grep/read）

| 可观测面 | 文件:行 | 暴露内容 |
|---|---|---|
| 节点 DOM | `modules/模块12_集群树可视化/src/view/ClusterTreeNode.tsx:145-151` | `data-cluster-node`、`data-cluster-state`、`data-cluster-terminated`；**无 frameId** |
| Canvas 节点 | `.../src/view/ClusterTreeCanvas.tsx:245` | `data-cluster-terminated` |
| 收据 DOM | `.../src/view/ReceiptDrawer.tsx:196-199` | `data-receipt`、`data-terminal-record="true"`、**`data-frame-id={record.frameId}`** |
| 渲染层 fact 服务 | `cherry-studio-v1.9/src/renderer/src/services/subagent/terminalFacts.ts:24,149,261` | `frameId?: string \| null`（非 DOM，服务层可读） |

**结论（静态）**：DOM 侧只有 **receipt** 暴露 record.frameId；**node 不暴露 terminal frame 的 frameId**。因此纯 DOM 无法直接判「record.frameId == terminal frame.frameId」；≤200ms 时间差可用 MutationObserver 判，但 frameId 相等需读渲染层 `terminalFacts`（服务层）或 IPC 帧载荷。

### 1.3 main 侧「同帧」载体链（结构性静态证据，非运行判据）

| 链节 | 文件:行 | 内容 |
|---|---|---|
| record frameId 生成 | `cherry-studio-v1.9/src/main/services/agents/services/EurekaAgentService.ts:6303` | `const frameId = trm_${randomUUID()}` |
| terminalContext 携带 | `.../EurekaAgentService.ts:6351-6359` | `terminalContext.frameId = frameId` |
| 终态帧投影携带 | `.../EurekaAgentService.ts:5546-5562` | `terminalProjection.frameId = terminalContext.frameId` |
| record 使用同值 | `.../EurekaAgentService.ts:6487/6525` | `buildHumanTerminalRecord/...` 以同一 frameId |

即：main 侧**按构造**同 frameId（record 与 terminalProjection 同源）；**运行期交付是否同帧、≤200ms 仍未被观测**。

### 1.4 三值 / 前置缺口

- **三值 = 当前不可判定**（历史 direct-run 未建立观测；DOM-only 无法判 frameId 相等）。
- **最小补齐（不改产品码）**：增强 probe —— ① MutationObserver 时间差；② 从渲染层 `terminalFactOf(leaf)` / IPC 终态帧读 frameId，与 receipt `data-frame-id` 比较；③ 断言 root 帧；④ 经 F40 唯一入口，case≤120s。
- **前置**：可用的 offset dev 实例 + 稳定 panel/root 绑定（历史 O1 异常）+ 终止弹窗可达 + receipt 自动消失前完成读取。

**F40 复跑命令模板（待 live 窗口；本叶未执行）**：

```text
python test_reports/_harness/test_entry_adapter.py \
  --script test_reports/f39/w7/live_20261105/probe_case_t9_timing.py \
  --case-timeout-s 120 --whole-timeout-s 300 \
  --approved-overrun --approval-ref <本轮审批引用> \
  --evidence-dir test_reports/f39/w1/s_d3c_static_20261107/adapter_t9
```

> whole=300s 属 `>120 && <=300`，须 `--approved-overrun + 非空 --approval-ref`（缺审批 exit 2、不 spawn）；单轮仍须 ≤5min（§4.16 v46）。

---

## 二、S3 / S5 root human record

### 2.1 历史证据

`test_reports/f39/w7/live_20261105/case_s3_s5.json`：

| check | 值 |
|---|---|
| `S3_root_run_stopped` | true |
| `S3_descendant_run_stopped` | true |
| `root_record_delivered` | **false** |
| `sessions_retained` | true |
| `S9_no_running_residue` | false |
| 整案 `value` | FAIL（record/residue 子项；核停止成立） |

### 2.2 静态现状

| 面 | 文件:行 | 现状 |
|---|---|---|
| 全局停止触发 | `EurekaAgentService.ts:1318-1333` | `finalizeHumanGlobalStop(...)`（fire-and-forget） |
| 根记录构建 | `.../EurekaAgentService.ts:6675-6693` | `buildRootTerminalRecord` → `rootTerminalRecords.set(frameId, record)` |
| 根记录容器 / 查询 | `.../EurekaAgentService.ts:6562-6570` | `rootTerminalRecords: Map`；`getRootTerminalRecord`（注释「测试/诊断查询」） |
| 渲染层投递 | 全 `cherry-studio-v1.9/src` grep `getRootTerminalRecord|rootTerminalRecords` | 仅 `EurekaAgentService.ts` + 测试；**无 preload / IPC handler 把 root record 推给 renderer** |
| Abort IPC | `channels/sessionStreamIpc.ts:380-401` | 调 `finalizeHumanGlobalStop` 后仅返回 `{success: aborted}`，不带 record |

**结论（静态）**：root human record **main 侧已生产**；**renderer 投递通道缺失**（不是单纯观测不到）。这可解释历史 `root_record_delivered=false`。

- **三值**：核停止 = 已证（历史 direct-run）；root human record 投递 = **未闭合**（静态确认无投递路径；历史 live 另受 O1 器械异常影响）。
- **外部依赖**：renderer 投递属 W2/W3（AUTH-CH）；本叶不改产品码。
- **不得**把「核已停」写成「S3/S5 整条 PASS」。

---

## 三、S4 子会话视图停止

### 3.1 触发路径（静态）

| 链节 | 文件:行 | 内容 |
|---|---|---|
| 输入栏停止 | `cherry-studio-v1.9/src/renderer/src/pages/agents/components/AgentSessionInputbar.tsx:408` | `window.api.agentSessionStream.abort(sessionId)` |
| 消息区停止 | `.../AgentSessionMessages.tsx:416,537` | 同 `abort(sessionId)` |
| main abort handler | `.../channels/sessionStreamIpc.ts:380-401` | `finalizeHumanGlobalStop(...)`（cascade，fire-and-forget） |
| 非根分支 | `EurekaAgentService.ts:6654-6655` | `if (sessionRelay.parentOf(input.sessionId) !== null) return null`（**不产 record**；注释「普通 record 由 terminateClusterNode 路径承载」） |
| 普通终止 record | `EurekaAgentService.ts:6295/6487/6537` | `terminateClusterNode(scope=node\|subtree)` 产 `buildHumanTerminalRecord`；经 ClusterActions IPC（`sessionStreamIpc.ts:541`）调用 |

**结论（静态）**：子会话视图 stop 按钮走 **abort IPC**，非 root 时 `finalizeHumanGlobalStop` 只做 cascade、**不产 subtree record**；`terminateClusterNode` 可产非根 record，但**该按钮不调用它**。这与 spec S4「parentOf 非空 ⇒ 产 TerminalRecord(scope=subtree)」存在**静态不一致嫌疑**。

- **三值 = 当前不可判定**（live 未执行，观测动作未发生；不得判红/绿）。
- **静态提示**：S4 record 子项可能缺口；需 live 确认 + 可能的产品修改（非本叶写面）。

---

## 四、T10 旧 record 查询（`terminalRecordStore`）

### 4.1 静态核查

| grep | 范围 | 结果 |
|---|---|---|
| `terminalRecordStore` | `cherry-studio-v1.9/src` | **0** |
| `terminalRecordStore|getByFrameId|recordHistory|terminalRecords` | `cherry-studio-v1.9/src/main/services/agents` | **0 命中实现**；命中均为测试内 `terminalRecordValidate` 等 |
| `terminalRecordStore` | `modules/` | **0** |

现存的相关载体：

| 载体 | 文件:行 | 语义 |
|---|---|---|
| `clusterTerminateResults` | `EurekaAgentService.ts:5652-5663` | 进程内 `idempotencyKey → Promise`，上限 256；**不承载 run 历史** |
| `rootTerminalRecords` | `EurekaAgentService.ts:6565` | 仅根全局停止的 `frameId → record` Map |

**结论**：`terminalRecordStore`（`(sessionId,runId)` 主键 + `get/list/getByFrameId`）**未落盘**。T10 旧 record 查询 = **未闭合 / 当前不可判定**。

### 4.2 外部依赖（不得伪造）

- 归属：**WP8-R / W5-R**（`EurekaAgentService.ts` record store 区段）。
- 令牌：**AUTH-CH + G-RUN + JOINT-F34 + 人类**。
- 规格：spec §5.2 / §5.3 —— 主键 `(sessionId,runId)`；查询 `get({sessionId,runId})` / `list(sessionId)` / `getByFrameId(frameId)`；append-only；旧 run record 不被覆盖；retention `TERMINAL_RECORD_HISTORY_LIMIT=256`（本轮）+ renderer `terminalFacts` history max 8。
- 本叶**不**新增该 store、**不**用其它 Map 冒充。

---

## 五、Heavy 残余（保持）

| Shard | 六值 | 关键值 | 证据 |
|---|---|---|---|
| R4-7 | **BLOCKED(resource)** | child 1526.918MB + adapter 27.539MB >1536；wall 24.047s；avail min 9540.8MB | `f39/w1/adapter_20261107/heavy_r4/R4-7/r4_7/{resources,result}.json` |
| typecheck web | **BLOCKED（未复跑）** | 历史 5 组 child 1513.1–1744.3MB；本轮无 1536/≤300s 分段通过证据 | `f39/w7/fix_20261106/runid_parity_20261107/typecheck_web_1536*/**` |

**未申 2G；未改 1536 口径；未把 BLOCKED 写成 PASS。**

---

## 六、Wall / 资源（本叶）

- 静态只读核查 + 写文档：约 2026-11-07 11:08–11:14（本地）。
- 未 spawn 任何 dev/核/桥/浏览器；单命令秒级；无 live；无资源门触发。
- 起始系统 avail ≈ 10788.6MB（≥6144MB），仅作记录；本叶未叠加负载。
