# f39 · S-D3c · W1 机器残余叶 brief

> **身份**：S-D3c（f39 W1 机器残余叶）· 2026-11-07
> **性质**：静态 / 适配器 / 证据整理；**不跑 live、不改产品码**。
> **结论**：**f39 未闭合、W1 未闭合、V2/V1 治理账本未签收、GN-004 / 人类 [V] 未取得**。本 brief 只报告本轮静态核查与缺口。
> **四锚已读**：`spec.md` / `topology.md` / `tasks.md` / `checklist.md` 相关原文 + `note.md`（2026-11-07，只读）。
> **写面**：f39 `ledger/**`、`note.md`、`test_reports/f39/**`。未写 `current-note.md` / `public/**` / 产品码 / rules / 根 AGENTS；未碰共享核 4096 / 桥 8770。

---

## 一、逐项三值

| 项 | 三值 | 判据 | 证据 / 现状 | 残余 / 缺口 |
|---|---|---|---|---|
| **T9 同帧**（frameId 相等 + ≤200ms） | **当前不可判定** | record.frameId == terminal frame.frameId 且时间差 ≤200ms | 历史 `case_t9_timing.json` = UNDECIDABLE(`modal_not_open`)；`results.json` T9-frame = UNDECIDABLE（O1 器械异常）。静态：`ClusterTreeNode.tsx:145-151` 无 frameId；`ReceiptDrawer.tsx:196-199` 有 `data-frame-id`；`terminalFacts.ts:24,149,261` 有 frameId（服务层） | DOM-only 不能判 frameId 相等；需增强 probe 读渲染层 fact/IPC 帧，并经 F40；前置 = offset dev + 稳定 panel/root 绑定 + modal 可达 + receipt 自动消失前读取 |
| **S3 root human record** | **核停止已证 / record 投递未闭合** | 主会话 + 运行中下级停止；会话保留；renderer 收到 root human record | 历史 `case_s3_s5.json`：`S3_root_run_stopped=true`、`S3_descendant_run_stopped=true`、`sessions_retained=true`、`root_record_delivered=false`。静态：`finalizeHumanGlobalStop` 生产 `rootTerminalRecords`（`EurekaAgentService.ts:6675-6693`），但全 src 无 preload/IPC 投递给 renderer（`getRootTerminalRecord` 仅测试导出） | renderer 投递通道缺失（W2/W3，AUTH-CH）；本叶不改产品码。**不得写 S3 整条 PASS** |
| **S5 全局停止 root human record** | **核停止已证 / record 投递未闭合** | 所有运行中 run 停止；root human record 投递 | 同 S3；`sessionStreamIpc.ts:380-401` 只返回 `{success:aborted}` | 同 S3 |
| **S4 子会话视图停止** | **当前不可判定** | child run + 运行中下级停止；会话保留；非 root 产 `TerminalRecord(scope=subtree)` | live 未执行（历史窗口亦未执行）。静态：stop 按钮 → `agentSessionStream.abort` → `finalizeHumanGlobalStop`；非根在 `EurekaAgentService.ts:6655` 直接 `return null`（不产 record）；`terminateClusterNode` 可产非根 record 但该按钮不调用它 | 观测动作未发生 → 不判红/绿；静态提示 S4 record 子项可能缺口（与 spec S4 不一致嫌疑），需 live + 可能产品修改 |
| **T10 旧 record 查询** | **未闭合 / 当前不可判定** | `terminalRecordStore.get/list` 可查旧 record、不被新 run 覆盖 | 静态 grep：`terminalRecordStore` 在 `cherry-studio-v1.9/src`、`modules/` 均 **0**；`getByFrameId` / `recordHistory` 无实现。现存仅 `clusterTerminateResults`（256 幂等表）与 `rootTerminalRecords`（根停止 Map） | 外部依赖 **WP8-R / W5-R**（AUTH-CH + G-RUN + JOINT-F34 + 人类）；主键 `(sessionId,runId)`、`get/list/getByFrameId`、retention 256 + renderer history 8。**不伪造** |

---

## 二、T9 详细（可观测面 + 最小补齐）

**现有探针 oracle 仅为**（`probe_case_t9_timing.py:167`）：

```python
ok = bool(t9.get("frameId")) and t9.get("deltaMs") is not None and t9["deltaMs"] <= 200
```

未断言 record.frameId 与 terminal frame.frameId 相等、未断言 root 帧、未做 registry/record 对账。

**可观测面（静态）**：

- 节点：`data-cluster-node` / `data-cluster-state` / `data-cluster-terminated` —— **无 frameId**。
- 收据：`data-terminal-record="true"` + **`data-frame-id={record.frameId}`**。
- 渲染层服务：`terminalFacts.ts` 的 `frameId` —— 非 DOM，服务层可读。

**main 侧同帧载体链（结构性静态证据，非运行判据）**：`frameId` 生成（`EurekaAgentService.ts:6303`）→ `terminalContext.frameId`（`:6351-6359`）→ `terminalProjection.frameId`（`:5546-5562`）→ record 同值（`:6487/6525`）。即 main 侧按构造同源；**运行期交付是否同帧、≤200ms 未被观测**。

**最小补齐（不改产品码）**：增强 probe ① MutationObserver 时间差；② 从渲染层 `terminalFactOf(leaf)` / IPC 终态帧读 frameId，与 receipt `data-frame-id` 比较；③ 断言 root 帧；④ F40 唯一入口，case≤120s、step/stall 30s。

**前置缺口**：可用 offset dev 实例；稳定 panel/root 绑定（历史 O1 异常）；终止弹窗可达；receipt 自动消失前读取。

---

## 三、S3 / S5 详细（生产有、投递无）

- **生产**：`finalizeHumanGlobalStop`（`EurekaAgentService.ts:6589-6708`）→ `buildRootTerminalRecord`（`:6675`）→ `rootTerminalRecords.set(frameId, record)`（`:6693`）。
- **投递**：全 `cherry-studio-v1.9/src` 无 preload / IPC handler 把 root record 推给 renderer；`getRootTerminalRecord`（`:6568`）注释即「测试/诊断查询」。
- **Abort IPC**：`channels/sessionStreamIpc.ts:380-401` fire-and-forget `finalizeHumanGlobalStop`，只回 `{success: aborted}`。
- **判读**：历史 `root_record_delivered=false` 与静态一致 —— 不是「只是没观测到」，而是**无投递路径**。归 W2/W3（AUTH-CH），本叶不改。

---

## 四、S4 详细（静态路径）

- 触发：`AgentSessionInputbar.tsx:408` / `AgentSessionMessages.tsx:416,537` → `window.api.agentSessionStream.abort(sessionId)`。
- main：`sessionStreamIpc.ts:380-401` → `finalizeHumanGlobalStop`；非根 `EurekaAgentService.ts:6655` `return null`（cascade 已做、record 不产）。
- 对比：`terminateClusterNode`（`:6287-6540`）产非根 `buildHumanTerminalRecord`，但由 ClusterActions IPC（`sessionStreamIpc.ts:541`）调用，**不是该 stop 按钮**。
- 判读：live 未执行 = 当前不可判定；静态提示「S4 record 子项可能缺口」；不得判红/绿。

---

## 五、T10 旧 record 详细

| 检查 | 结果 |
|---|---|
| `terminalRecordStore` in `cherry-studio-v1.9/src` | 0 |
| `terminalRecordStore` in `modules/` | 0 |
| `getByFrameId` 实现 | 无 |
| 现存载体 | `clusterTerminateResults`（`:5652-5663`，256 幂等表）、`rootTerminalRecords`（`:6565`，根停止 Map） |

**外部依赖**：WP8-R / W5-R；AUTH-CH + G-RUN + JOINT-F34 + 人类；spec §5.2/§5.3。**本叶不新增、不冒充。**

---

## 六、Heavy 残余（保持）

| Shard | 六值 | 关键值 |
|---|---|---|
| R4-7 | **BLOCKED(resource)** | child 1526.918MB + adapter 27.539MB > 1536；wall 24.047s；avail min 9540.8MB |
| typecheck web | **BLOCKED（未复跑）** | 历史 5 组 child 1513.1–1744.3MB；无 1536/≤300s 分段通过证据 |

**未申 2G；未改 1536 口径；未把 BLOCKED 写成 PASS。**

---

## 七、Wall / 资源 / 清理

- **本叶 wall**：2026-11-07 约 11:08–11:15（静态读 + 写文档，约 7min）。
- **单案/整轮 wall**：无 live 执行（wall 不适用）；未 spawn 任何测试装置。
- **资源门**：起始系统 avail ≈ 10788.6MB（≥6144MB）；未叠加负载；未触发资源断言。
- **清理**：无自起进程 / 无端口占用 / 无共享面重启。

---

## 八、残余 / 接续

1. **T9**：增强 probe（读渲染层 fact / IPC 帧 frameId）→ F40 复跑；不得以 DOM 不可观测判红。
2. **S3/S5**：renderer root record 投递通道（W2/W3，AUTH-CH）落地后再 live；当前只登记「生产有、投递无」。
3. **S4**：live 子会话视图停止；先确认 record 子项与 spec 映射（可能需产品修改）。
4. **T10 旧 record**：等 WP8-R / W5-R `terminalRecordStore`；本叶不伪造。
5. **heavy**：R4-7 需测试 owner 拆分/优化；typecheck web 需分段方案或人类另行裁定。
6. **治理/审查**：V1/V2 治理终态、GN-004、人类 [V]、G2 仍归主线程 / 人类。

**再次声明**：本 brief 不宣称 f39 / W1 / S5 闭合。

**证据索引**：`test_reports/f39/w1/s_d3c_static_20261107/observability_and_gaps.md`。
