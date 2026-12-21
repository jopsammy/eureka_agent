# 03 · 「传输：连接异常」只读根因审计（bridge ↔ kernel 传输健康）

- 角色：叶（只读根因审计；未改业务代码 / 未改锚点；仅写本报告）
- 审计时间：2026-12-16 21:0x（本地 +08:00）
- 现场：bridge `8770`（pid 40472）/ kernel `23336`（pid 12816）/ f34 guard pid 36016 / Electron 33472；无 CDP
- 结论口径：三值（已闭合 / 未闭合 / 当前不可判定）；本报告只给根因与候选修法，**不宣称已修**

## 0. 三值摘要

| 项 | 结论 | 三值 |
|---|---|---|
| live 现象来源定位（UI 标签 → 数据来源） | 两个独立上游同时产出 `abnormal`：① bridge `/healthz.comm`（unwired→合成 unknown→映射 abnormal）；② kernel `/state` `axes.transport` 恒 `abnormal/no_transport_sample`（每个 tick 覆盖 UI 的 comm 聚合结果）；另加 ③ 渲染层初始值/fail-soft 恒留 `abnormal` | **已闭合**（代码+live 响应；无 CDP，未读真实渲染像素） |
| 是「桥/核传输真异常」还是假警 | **假警（观测未接线 + 把"未观测"按冻结映射翻成 abnormal/连接异常）**；真实桥↔核功能路径可达（证据见 §3）。但注意：当前没有任何真实采样，所以也不能反过来声称"实测健康" | **已闭合**（对"不是功能故障"）；对"实际 RTT 健康度"**当前不可判定**（无采样数据） |
| 为何之前测试没发现 | 单测只测了 registry/映射/schema 合法值/`f34_to_kernel`（guard 进程），关键处 mock 掉 `comm_healthz_block`；无 transportHealthz/useSessionStatusView IPC/跨层 e2e；模块12 测试把 unknown→abnormal→「连接异常」编码为期望 | **已闭合** |
| f34 guard 自己的 `f34_to_kernel` live 也是 `abnormal` | guard heartbeat `transportWired:true, transportHealth.f34_to_kernel:"abnormal", transportState:"disconnected_suspected"`；与 UI 数据源无关（不同进程 registry、也不在默认聚合通道内），成因**未查** | **当前不可判定**（另行跟踪） |
| 最优修法 | 推荐混合：A（桥进程内真实采样/上报）+ C（渲染层不让 kernel 的 `no_transport_sample` 覆盖 comm 观察 + 初始/失败不直接显示异常）；不建议 B（伪造健康）；改映射/枚举须 Geass/s0601 裁决 | **未闭合**（方案取舍待主线程/人类裁决） |

---

## 1. live 响应与 UI 代码路径（问题 1）

### 1.1 live 证据（2026-12-16 约 21:00）

`GET http://127.0.0.1:8770/healthz`（连续 3 次，间隔 500ms）稳定为：

```json
"kernelChannel": "up",
"kernelChannelAgeMs": 126, "kernelChannelSource": "kernel_channel",
"kernel_backend": {"backend":"prokaryon","health":true,"strict":true,"state":"up"},
"comm": {
  "threshold_version": "comm-health/1",
  "asOfMs": 1797426171569,
  "channels": {
    "bridge_to_kernel": {
      "channel_id": "bridge_to_kernel", "state": "unknown",
      "reason": "kernel_channel:up;unwired", "sampled_at_ms": null,
      "kernel_channel": "up"
    }
  },
  "transport_health": {
    "channel_id": "bridge_to_kernel", "state": "abnormal",
    "reason": "no_transport_sample",
    "channels": {"bridge_to_kernel": "abnormal"}
  }
}
```

三次读数 `sampled_at_ms` 恒 `null`、`reason` 恒 `kernel_channel:up;unwired`（healthz 读面禁止采样，不推进样本）。`comm.channels` 里除合成的 `bridge_to_kernel` 外无任何通道（`cherry_to_bridge` / `f34_to_kernel` / `sse` / `guardian_to_kernel` 均不存在）。

内核直查（`http://127.0.0.1:23336`）：
- `GET /healthz` → 200 `{ok:true, role:"executor", pid:12816, ready:true, instance_id:"inst-12816"}`；
- `GET /api/health` → 200（同上，ready true）；
- `GET /session/status` → 200（多个会话）；
- `GET /session/{id}/state` → 200；**4 个不同会话（completed / starting / starting / interrupted）全部**：
  `axes.transport="abnormal"`, `axes.transport_health={channel_id:"unknown", state:"abnormal", reason:"no_transport_sample", channels:{}}`，`axes.observer.source="module17.build_envelope"`。

### 1.2 「连接异常」的渲染链（唯一 UI 出口）

1. `cherry-studio-v1.9/src/main/services/agents/services/transportHealthz.ts:47-103`
   `getTransportHealthView()`：`GET {bridge}/healthz` → 取 `envelope.comm.channels` 的 `{state, reason}`；非 2xx/超时/缺 `comm` 抛 `TransportHealthzError`（失败关闭）。
2. `cherry-studio-v1.9/src/main/services/agents/services/channels/sessionStreamIpc.ts:727-738`
   IPC `agent-session-stream:get-transport-health`：成功 `{ok:true,data}`；失败 `{ok:false,error,code}`。
3. `cherry-studio-v1.9/src/renderer/src/pages/agents/hooks/useSessionStatusView.ts`
   - `:340-349` **初始快照 `transport: 'abnormal'`**；
   - `:381-391` `readTransport()` 仅在 `res?.ok` 时 `aggregateTransportHealth(extractCommChannels(res.data))`；**失败/异常直接忽略，保留上一帧（初始即 abnormal）**；
   - `:393-425` 再读 kernel `/state`（经 bridge `/api/session/:id/state`）：`:415-416` **`if (derived.transport) next.transport = derived.transport`** —— `axes.transport` 在场即权威，**覆盖** `/healthz.comm` 的聚合结果；
   - `:432` 合并后 `SessionStatusSnapshot.transport` 恒为 4 值之一。
4. `modules/模块12_集群树可视化/src/domain/sessionStatusView.ts`
   - `:119-131` `mapCommStateToTransport`：`unknown`/越域 → `abnormal`；`:93-96` 默认主通道 `cherry_to_bridge`、`bridge_to_kernel`；
   - `:140-153` `aggregateTransportHealth`：取在场通道最坏值；**全部缺席/无输入 → `abnormal`**；
   - `:183-195` `transportLabel('abnormal') = '连接异常'`；`:379-389` banner `连接异常，正在恢复…`。
5. `modules/模块12_集群树可视化/src/view/SessionStatusStrip.tsx:96-98` `传输：{view.transportLabel}` **无条件渲染**（与 lifecycle 是否终态无关）；`:105-109` 非终态时附带 banner。
6. `cherry-studio-v1.9/src/renderer/src/pages/agents/components/AgentSessionMessages.tsx:307` `useSessionStatusView(sessionId,{enabled:!readOnly})`；`:1488-1512` `{!readOnly && <SessionStatusStrip .../>}`。`readOnly` 仅用于子会话可视化（默认 `false`，见 `:289-296`），因此**所有正常用户会话（新会话与既有会话、含 completed 会话）都显示该徽标与传输标签**。

### 1.3 结论（问题 1）

- **不是单一来源**：live 同时存在 3 条都会导致「连接异常」的路径：
  1. `/healthz.comm.channels.bridge_to_kernel.state=unknown` → `aggregateTransportHealth` → `abnormal`；
  2. kernel `/state.axes.transport="abnormal"`（`no_transport_sample`）→ `useSessionStatusView:416` 每 6s tick **覆盖**为 `abnormal`（**即使 ① 修好，此项仍会单独造成连接异常**）；
  3. 渲染层初始 `transport='abnormal'` + IPC 读失败 fail-soft 保留上一帧 → **首次渲染与任意读失败都显示「连接异常」**（读失败路径为代码级事实，本机无 CDP 未做 UI 实测）。
- `transportHealthz.ts` / `sessionStreamIpc.ts` 本身只是透传与失败关闭；它们不"改写"为异常，但失败时调用方默认值就是 `abnormal`，等价于把"读不到"显示成"连接异常"。
- 新会话是否独有：**否**。初始态即 abnormal、kernel axes 对所有会话恒 abnormal、Strip 对所有非 readOnly 会话无条件渲染 → 新会话首屏立刻显示；稳态 6s 轮询保持；子会话只读视图不渲染。completed 会话的传输标签也仍在（banner 被终态抑制）。

---

## 2. 根因分解（问题 2）

### 2.1 桥 `/healthz.comm` 的 `unwired` / `no_transport_sample` 如何产出

- `modules/模块0_核适配层/comm_health.py:231-237` canonical 五通道：`cherry_to_bridge / bridge_to_kernel / f34_to_kernel / sse / guardian_to_kernel`。
- `comm_health.py:818` 全局 `_DEFAULT_REGISTRY = Registry()`（**进程内内存对象**；全文件无跨进程共享/落盘）。
- 桥 `u0_http_bridge.py:10813-10815` 每次 `/healthz` 调 `comm_healthz_block({**channel,"status":effective["status"]})`。
- `u0_http_bridge.py:4508-4509` → `comm_health.healthz_block()`（`comm_health.py:623-650`，**纯缓存读**，断言不触发采样器）。
- bridge 进程 registry 里**没有任何已注册通道** → `snapshot()` 返回 `channels={}`。
- `comm_health.py:643-645` 调 `transport_health_axis(channel_id="bridge_to_kernel")`：`snapshot={}` → `mapped={}` → 调模块17 `map_transport_health(raw_view={}, channel_id="bridge_to_kernel")`；`modules/模块17_anyaforger-system/state_envelope.py:450-460` 找不到该通道 → `state="abnormal"`, `reason="no_transport_sample"`, `channels={}`。
- 回到 `u0_http_bridge.py:4472-4493` `_fill()`：发现 `"bridge_to_kernel" not in channels` 且 `status="up"` → 合成
  `{channel_id:"bridge_to_kernel", state:"unknown", reason:"kernel_channel:up;unwired", sampled_at_ms:null, ...}`，并把 `transport_health.channels.bridge_to_kernel` 补成 `"abnormal"`（顶层 `transport_health.state/reason` 保持 provider 产出的 `abnormal/no_transport_sample`）。
- 即：**`unwired` 是 `u0_http_bridge.comm_healthz_block` 根据"registry 无该通道 + kernelChannel 状态"合成出来的显式占位；`no_transport_sample` 是模块17 `map_transport_health` 对空通道集合的确定性输出；二者叠加成 live 响应。**

### 2.2 `wire_samplers` / `collect_once` 调用位置与进程边界

对 `modules/模块0_核适配层` 生产源码检索（排除 `test_*`）：
- `wire_samplers(` 仅在 `f34_eureka_guard.py:1874`（`EurekaHangGuard.wire_kernel_transport`）与 `comm_health.py` 定义/文档；`wire_kernel_transport()` 在 guard 启动路径 `f34_eureka_guard.py:2653` 调用 → 注册通道为 `f34_to_kernel`（`:788-891` 采样器，`/healthz` 失败 404/405 回退 `/session/status?busy_only=1`）。
- `collect_once(` 调用仅见 `f34_eureka_guard.py:1896`（guard 自行节奏，见 `test_f34e...` 的 `guard.tick()` 驱动）与测试。
- `kernel_guardian.py:2102` 在**其所在进程** `report_rtt("guardian_to_kernel", rtt_ms)`（另一独立 registry）。
- **`u0_http_bridge.py` / `u0_kernel_adapter.py` 中不存在任何 `comm_health.wire_samplers` / `collect_once` / `report_rtt("bridge_to_kernel", ...)` 调用**；只有 `u0_http_bridge.py:4455,4509` 的 `healthz_block()` 读面与 `:10815` 调用。
- 设计文档明确列为 **TODO**：`.trae/documents/20261212_模块0_通信健康面_foundation.md:141-160`「P3/P4 接入点清单（本 foundation 不接真实端点，留 TODO）」#2 = 桥核请求包装每次往返 `report_rtt("bridge_to_kernel", rtt, write_block)`；#5 = `cherry_to_bridge`；#7 = 消费方自有节奏线程 `collect_once()`；未闭合项 2「真实采样接入未做：桥/守护/F34/cherry/SSE 的真实 sampler 均未接」。#3（f34）已落，**#2（桥→核）与 #5（cherry↔桥）未落**。

live 进程树（`Get-CimInstance Win32_Process`）：
- bridge：`pid 40472` ← parent `39788` = `python -m 模块0_核适配层.u0_bridge_standalone --port 8770 ...`；b7 worker `pid 32728` ← parent 40472。
- f34 guard：`pid 36016` ← parent `20296` = `f34_eureka_guard_standalone.py --supervise ...`（独立进程树）。
- 结论：**guard 的 `wire_kernel_transport()` 在 guard 进程（36016）内，写的是该进程自己的 `comm_health._DEFAULT_REGISTRY`；bridge 进程（40472）的 `/healthz.comm` 只读 bridge 进程自己的 registry**。Python 模块全局不跨进程；bridge 也从未调用 `wire_samplers/collect_once/report_*`，因此 bridge 进程 registry 恒为空 → 恒 `unwired`。
- 命名分裂：`bridge_to_kernel` 与 `f34_to_kernel` 是**设计上并列的两条 canonical 观测通道**（不同观察者/进程，各自采样），本身不是命名 bug；但 UI 默认聚合只取 `cherry_to_bridge + bridge_to_kernel`（`sessionStatusView.ts:93-96`），而 bridge `/healthz.comm` 只暴露 bridge 进程 registry（既无 `f34_to_kernel`，也无 `cherry_to_bridge`），因此 guard 已接线的 `f34_to_kernel` 对 UI 完全不可见；同时 `bridge_to_kernel` 的真实接入一直缺失。
- 另：bridge 的本地 kernel 通道 read 面 `effective_kernel_channel_block` 输出 `kernelChannel=up`，但 `_fill()` 把 `up` 仅映射成 `unknown/reason=...;unwired`（不伪造 healthy）；未被"读作健康"，于是被后续 frozen 映射翻成 `abnormal`。

### 2.3 kernel `/state.axes.transport` 恒 `abnormal` 的独立根因（此前线索未提及，关键）

- `modules/模块i_EurekaProkaryon/session/execution.py:61-70` 单例 provider 构造固定
  `{"transport_health_view": None, "transport_channel": None, "kernel_client": None}`。
- `execution.py:73-87` `build_canonical_axes(frame)` 直接 `provider.build_envelope(frame)`（**未传 transport_health_view**；frame 也不含 `transport_health_view`/`transport_health`/`transport`）。
- `state_envelope.py:507-543` `_transport_axis_for_frame` 无任何来源 → 末尾 `map_transport_health(None, channel_id=None)` → `channel_id="unknown", state="abnormal", reason="no_transport_sample", channels={}`。
- `execution.py:1345`（`frame`）与 `:1459`（list row）把该 `axes` 附加到会话状态帧；bridge `/api/session/:id/state` 透传；live 4 个会话全部 `axes.transport=abnormal` 验证。
- `useSessionStatusView.ts:415-416`：`axes.transport` 为合法四值（`abnormal`）→ **每 6s 覆盖** `/healthz.comm` 的聚合值。故即使桥侧 comm 采样修好，只要 kernel `/state` 仍带 `no_transport_sample` 的 `abnormal`，UI 仍显示「连接异常」。这是**第二根因 / 必修项**。
- 该设计本身称"TransportHealth 由观察者旁路采样产生；SessionLifecycle 由核 authoritative"（`20261212_模块17_波动非死亡_连接韧性架构.md:67`），但 kernel 会话状态帧在无 observer 输入时仍产出 `abnormal`，并在渲染层被当成"观测真值"覆盖真正的 observer 读面。

### 2.4 为什么之前测试/复核未发现

| 测试/文件 | 覆盖内容 | 漏检原因 |
|---|---|---|
| `modules/模块0_核适配层/test_comm_health_transport.py:231-266` | 手动 `wire_samplers({"bridge_to_kernel": lambda...})` 后断言 normal；未接线通道 → abnormal | 只测 Registry 纯逻辑；**不检查生产 bridge 进程是否真的调用了 wire/report**（且它自己手动注入 sampler，模拟了不存在的接线） |
| `test_m17_comm_healthz_block.py:86-155` | healthy 用例先手动 `register_channel + report_rtt` 再调 healthz；unwired 用例明确断言 `unknown` 且 `transport_health.channels.bridge_to_kernel=="abnormal"` | 把"未接线→unknown→abnormal"显式断言为**期望行为**；从未测试"生产 bridge 启动后 registry 实际为空"的 live 组合与其 UI 后果 |
| `test_healthz_channel_truth.py:200-237, 765-799` | 多数 healthz 测试用 `_fake_comm`/lambda **mock 掉 `comm_healthz_block`** 返回空 `channels:{}`；唯一未接线用例（`:359-401`）断言 unknown+abnormal | 关键路径 mock 掉 `comm_healthz_block`（甚至绕开真实 `_fill`/模块17 映射）；断言同样把 abnormal 当正确 |
| `test_u0_module17_wiring.py:59-83, 131-147` | 源码字符串包含 `provider.build_envelope(`/`create_provider`，bridge 构造 provider 时 `transport_channel=="bridge_to_kernel"` | **只查源码文本/构造参数**，不验证任何采样或 `healthz.comm` 输出值；`init_anyforger_provider()` 与 comm 采样是两回事 |
| `test_f34e_transport_wiring_and_root_strict.py:261-392` | guard 进程 `f34_to_kernel` 在 fake kernel 下 `tick()` 后 normal | 测的是 **guard 进程的 registry 与 `f34_to_kernel`**；不涉及 bridge 进程，也不涉及 UI 默认聚合的 `bridge_to_kernel` |
| `test_u0_kernel_guardian_p3_deep_health.py:206-275` | 深健康消费注入 `comm_health` 快照（healthy/slow/unknown） | 注入假快照，不验证真实 registry 接线 |
| `modules/模块i_EurekaProkaryon/session/test_k1a_state_read_four_axes.py` | 断言 `axes` 通过 1.4.0 schema 校验、与 `canonical_axes` 一致 | **只校验枚举合法**（`abnormal` 合法），从未断言 transport 语义值（normal/reconnecting 等）或 `reason`；live `no_transport_sample` 照样合法通过 |
| `modules/模块12_集群树可视化/src/__tests__/sessionStatusView.anyaforger.test.tsx:59-67` | 断言 `{}`/undefined → abnormal；仅 `cherry_to_bridge healthy`（缺席 `bridge_to_kernel`）→ normal；unknown→abnormal→「连接异常」 | 编码了冻结映射；「缺席通道跳过」用例基于有 healthy 通道；live 是 `bridge_to_kernel` **以合成 unknown 在场**（非缺席）→ 必然 abnormal；没有任何用例覆盖 `reason=unwired` 或区分"未观测"与"降级" |
| `cherry-studio-v1.9/src/renderer/src/pages/agents/hooks/__tests__/useSessionStatusView.*.test.ts` | 仅 `deriveSessionStatusAxes`/`extractCommChannels` 纯函数测试 | **无 transportHealthz.ts 测试、无 getTransportHealth IPC 测试、无 hook 级初值/失败/tick 覆盖测试**：初始 `abnormal` 与 `axes.transport` 覆盖 `/healthz.comm` 的逻辑无红先证 |
| 全仓检索 | `transportHealthz.ts` / `getTransportHealthView` 仅被 `sessionStreamIpc.ts` 引用；无任何 `*.test.ts(x)` 命中 | `/healthz.comm → main → IPC → renderer → Strip` 整条链**零自动化测试**；也无真实 bridge 进程 + kernel 的该断言 e2e |

### 2.5 根因判定（问题 3 前半）

- 功能面：**不是桥/核传输真异常**。
  - bridge `/healthz` 200，`kernelChannel=up`，`kernelChannelAgeMs≈126ms`，`kernel_backend.health=true/state=up`；
  - kernel `23336` `/healthz` & `/api/health` 200 `ready:true` pid 12816；`/session/status` 200；`/session/{id}/state` 200；
  - `modules/模块0_核适配层/data/logs/bridge.log` 近期：`POST /api/session` 200、`POST /api/session/.../prompt` 200、`POST /api/session/.../agent` 200、`GET /api/session/status` 200、`GET /api/session/.../state` 200（`ERROR` 仅来自历史 `e35-errsem-invalid` 负例探针的 400/404/502，与本链路无关）；
  - `bridgeCounters`：`accepted=833, rejected=0, queueDepth=0, sseWriteFailures=0, sseWriteDrops=0, sseDeltaDrops=0, sseRejected=0, files.upstream_errors=0`；`f34_guard` enabled/alive/fresh/running pid 36016；
  - 与用户活测「对话和 agent 能力正常」一致。
- 但 **"健康"也未被证明**：当前没有任何真实 `bridge_to_kernel` 采样（`sampled_at_ms:null`），故"RTT/成功率是否健康"三值为**当前不可判定**；正确表述是「未观测被误标为异常」，不是「实测正常却显示异常」。
- 是否所有新会话：**所有非只读会话（新/旧、含 completed）**均受影响；首屏即显示（初始 abnormal），稳态由 kernel `axes.transport=abnormal` 持续覆盖。子会话只读视图不渲染 Strip（`readOnly`）。

---

## 3. 契约 / 设计审视（问题 4）

### 3.1 现有契约与设计口径

- `public/schema/module17/state_envelope.schema.json` 1.0.0：`transport` 枚举四值 `normal/reconnecting/abnormal/disconnected_confirmed`（强制），`transport_health` 可选；x-invariants：`unknown≠dead / slow≠dead / transport-never-terminal`。
- `public/schema/terminal/session_state_view.schema.json` 1.4.0：`axes` 可选但**在场时 `required` 含 `transport`**（四值枚举），`transport_health` 可选（`channel_id/state/reason/channels` 结构，`reason` 允许字符串如 `no_transport_sample`）。
- `public/interface_stub/anyaforger_api.pyi`：模块17 `map_transport_health` 文档「非法/缺失→abnormal，绝不 disconnected_confirmed」。
- `public/schema/**` **不存在** `/healthz.comm` 的独立 schema（通信健康面 foundation 未闭合项 #1：契约化须另开 Geass/s0601，见 `.trae/documents/20261212_模块0_通信健康面_foundation.md:155-158`）；`comm` 块目前是 add-only 读面。
- 设计冻结口径（`20261212_模块17_波动非死亡_连接韧性架构.md:69-103, 140-148`）：
  - `comm unknown → TransportHealth abnormal`（冻结映射）；A1 `unknown≠dead`；A2 healthz 纯缓存读；A3 阈值单点；
  - 状态转移：`normal→abnormal` 触发=「RTT 持续超阈或超过 UNKNOWN_AFTER_MS 无样本」；`abnormal→normal`=「观测恢复（成功采样）」；联合显示表：`starting/running × abnormal` = 「连接异常，正在恢复…」；
  - 写者分离：`TransportHealth` 由观察者旁路采样产生，SessionLifecycle 由核 authoritative。
- 结论：**当前 live 的 `abnormal` 在代码层完全符合冻结映射**；问题是上游"没有观察者"却被当成"观察到了 unknown"送进映射，而 kernel 侧又凭空造了一个 `no_transport_sample` 的 abnormal 并占了 UI 的权威优先级。单靠改 UI 文案或把 unknown 改成 normal 会违背 A1/A3/冻结映射与 schema 枚举。

### 3.2 候选修法对比

> 所有方案都只是审计建议，**未实现**；涉及 `public/**` 变更必须走 Geass / G1-geass-contract-forge（旧名 s0601）+ 人类裁决，不得自行修改。`modules/**` 修改也须按 rules-6 先写变更档。

| 方案 | 需改文件（估计） | 契约影响 | 风险 | 测试点 | 是否无契约变更最小修 |
|---|---|---|---|---|---|
| **A. 桥进程真实采样** | `modules/模块0_核适配层/u0_kernel_adapter.py`（或 `u0_http_bridge.py` 的核请求包装）：每次真实核往返 `comm_health.report_rtt("bridge_to_kernel", rtt, write_block_ms=...)`、拒绝 `refusal=True`、异常 `report_unobservable`；并在 bridge 启动处（`create_bridge_server/run_bridge` 或 standalone）起自有节奏短周期轻量采样（非 healthz 读触发）调 `collect_once()`，避免 >UNKNOWN_AFTER_MS(5s) 无流量时转 unknown；必要时补 `sse`/`cherry_to_bridge`（UI 默认只聚合 cherry_to_bridge+bridge_to_kernel，缺席跳过，故 bridge_to_kernel 为必需，cherry_to_bridge 可选） | **无 public 契约变更**（`/healthz.comm` 无 schema；不改枚举/映射） | 1) 5s 窗口：无流量时仍会 unknown→abnormal，需周期探针保活；2) 采样必须自带超时、不在 healthz 读面触发（A2）；3) 额外探针有负载，须用轻量 `/healthz` 或复用已有 status 轮询；4) 只修 A 不够：kernel `axes.transport=abnormal` 仍覆盖 UI | 单元：假核成功/拒绝/超时/不可观测；bridge 启动后真实 registry 出现 `bridge_to_kernel` 且 `sampled_at_ms` 自行推进（读 healthz 不改变 sampled_at）；live：`/healthz.comm.channels.bridge_to_kernel.state=="healthy"`、`transport_health.state=="normal"`；断核→slow/unknown 且**不** disconnected_confirmed；恢复→normal | 是（仅 `modules/**`；但**单独不能消除 UI 异常**，见 B/C） |
| **B. 桥 healthz 把有效 `kernelChannel=up` 投影为 healthy/normal** | `u0_http_bridge.py:4472-4493` | 表面无 schema 变更 | **不可接受**：无真实往返样本伪造 `healthy/normal` 违背 A2「healthz 纯缓存读」与现有测试意图（`test_m17...:143-155`「不得 fake health」）；把"可达"当"及时/happy"混淆 RTT 维度 | — | 否（设计禁止） |
| **C. 分离"未观测/未接线"与"异常"（渲染层/投影侧）** | ① `useSessionStatusView.ts`：kernel `axes.transport` 仅在其 `transport_health` 为真实 observer 样本时覆盖 comm 聚合（`reason==="no_transport_sample"` / `channel_id==="unknown"` / `channels:{}` 视为未观测，不覆盖）；初始 `transport` 不直接取 `abnormal`（如增加内部 pending/未观测态或首个成功观察前不渲染传输 chip/显示中性占位）——不改 TransportHealth 四值与 `transportLabel`；② 可选：`modules/模块12` 不改映射，仅在 UI 层区分"未观测"提示（需产品/设计确认，因冻结 join 表规定 abnormal→「连接异常，正在恢复…」）；③ 可选：`u0_http_bridge.py:_fill` 不把 `unwired` 合成成普通通道条目（但 `aggregateTransportHealth({})` 仍 abnormal，**单独无效**） | 不改 `comm` 四态→TransportHealth 冻结映射、不改 schema 枚举则**无 public 契约变更**；若要把 `TransportHealth` 增加 `unknown`/`not_observed` 值或改冻结 join 表/文案口径 → **触及 `public/schema/terminal/session_state_view.schema.json` / `module17/state_envelope.schema.json` / 模块12 冻结契约，须 Geass/s0601 + 人类裁决** | 1) "未观测" 与 "已观测到 unknown（过期/失败）" 的判据须精确，避免 swallowing 真实异常；2) 与设计 §2.1「unknown→abnormal」表面张力：需人类确认"合成 `unwired` 不是一次 comm 观察"或走设计修订；3) 初始 pending 会改变首屏行为（测试需同步）；4) 若仅改 UI，`/state` 的 `axes.transport` 对其他消费者仍 abnormal（一致性债） | 单元：kernel `axes` 仅含 `no_transport_sample` 时不覆盖 comm；comm healthy → view=normal/连接正常；真实 axes.transport=reconnecting/abnormal 时覆盖生效；初始未观测不显示"连接异常"；IPC 失败/超时保留上一帧且首帧不误报；模块12 冻结映射保持不变 | 是（不改 public；但需人类/设计确认与设计文档口径，且需 A 配合才有真实 normal 来源；单独 C 仍因 comm 合成 unknown 得到 abnormal） |
| **D. 混合（推荐）** | **A + C**（+ 视裁决补 kernel/B 侧 transport 观测一致性：`execution.py` 不再把无输入伪造为 `abnormal` 并让 bridge/核状态帧携带真实 observer 结果，或明确 kernel `axes.transport` 仅观察者注入时才填；若变更 schema required 语义须 Geass/s0601） | A+C 无 public schema 变更；若改 kernel `axes` 生成/必填语义涉及 schema/change 需 GN-004/Geass | 改动跨模块0 / 模块i / cherry renderer；需一次架构口径裁决（谁拥有 TransportHealth 真值：观察者 side；kernel 仅透传/缺失不伪造）；其它 `/state` 消费者同步 | A 的全部 + C 的全部 + 端到端：真实 bridge+kernel → healthz.comm healthy → IPC → hook → Strip 显示「连接正常」；停止 bridge 采样/断核 → 降级显示且不判死；新会话首帧不先闪「连接异常」 | 是（A+C 可做到不碰 public schema；推荐作为最小可落地路线，前提是人类批准 C 对初始/未观测态的呈现口径） |

补充：**不存在"只改一处"且不违反现有测试/契约的完整修法**——只做 A 会被 kernel axes 覆盖；只做 C 因 bridge 合成 unknown/空聚合仍 abnormal；只做 B 是伪造数据；只改 `_fill` 无效（空聚合仍 abnormal）。最小正确闭环 = **A（真实观测源）+ C（未观测不冒充异常 + 不让 kernel no-sample 覆盖 observer）** 或补 kernel 侧真实 observer 注入（走设计/契约评审）。

---

## 4. 可复现反事实 / 单测建议（未实际改代码）

1. **桥 registry 接线反事实（A）**：起真实 bridge（无 mock）→ `GET /healthz` 断言 `comm.channels.bridge_to_kernel.state=="healthy"` 且空载间隔两秒后 `sampled_at_ms` 前进；反事实：未接线实现 → 当前 `unknown/reason=...;unwired`（可红）。
2. **healthz 纯缓存反事实（A2）**：`sampler_invocations` 前后差为 0、`sampled_at_ms` 不因 healthz 读推进；采样由自有节奏线程推进。
3. **跨层红先证（A+C）**：真 live 栈数据（healthz comm + kernel /state）注入 `transportHealthz.getTransportHealthView` → IPC → `useSessionStatusView`（renderHook，mock `window.api.agentSessionStream`）。
   - 现状必红：`transport==='abnormal'`（kernel axes 覆盖）→ 期望 `'normal'`（comm healthy 时）；
   - 期望：`axes.transport_health.reason==='no_transport_sample'` 不覆盖 comm；真实 `axes.transport='reconnecting'/'abnormal'`（带真实采样）仍覆盖；
   - 初始态：IPC 未返回前不显示「连接异常」；IPC 返回 `{ok:false,code:'timeout'|'shape'}` 保留上一帧且不制造首帧异常。
4. **kernel axes 语义反事实**：`execution.build_canonical_axes(frame)` 在无 transport 输入时，不应产出会被 UI 当作"真实异常"的 `abnormal`（或应带可区分字段被消费方忽略）；对 `test_k1a_state_read_four_axes.py` 增加 transport 语义断言（当前只过 schema）。
5. **模块12 区分未观测**：为 `aggregateTransportHealth`/`computeSessionStatusView` 增 `reason==='...;unwired'` 或独立 pending 输入的用例；保留冻结 unknown→abnormal 映射不可被静默改写（红先证证明旧映射测试仍绿）。
6. **真 bridge + 真 kernel 集成**（非 mock `comm_healthz_block`）：一条 e2e 断言 `/healthz.comm` + `/api/session/{id}/state` + IPC 组合下 UI 标签为「连接正常」；故障注入（kernel 停/慢/拒连）→ 正确降级且不 `disconnected_confirmed`（除非独立死亡证据）。
7. **f34 guard 独立观察复核（另单）**：live guard heartbeat `transportHealth.f34_to_kernel=abnormal` / `transportState=disconnected_suspected` 与 guard 日志 `wired channel=f34_to_kernel` 并存，需在 guard 进程内复核采样结果/时钟/客户端；不纳入本因（其 registry 不供 bridge healthz，也不在 UI 默认通道）。

---

## 5. 未闭合 / 限制（诚实边界）

- **无 CDP**：未能读取 Electron renderer 真实 DOM/IPC 调用；UI 标签「传输：连接异常」由 live `/healthz` + live kernel `/state` + 逐行代码路径闭合推断，非像素级取证（**未做 live UI 实测**）。
- **无真实采样**：无法判定 bridge↔kernel 实际 RTT/slow/healthy；只能判定"当前不可观测、未接线被映射为 abnormal"，不能判定"传输实测健康"。
- **f34 guard 自身 `f34_to_kernel=abnormal`** 为另发现，未在本次审计中归因（**当前不可判定**）。
- 本报告未改任何业务代码 / 未改 `public/` / 未重启或触碰 live 栈；临时查询仅只读 HTTP 与 PowerShell 进程读取。
- 待主线程裁决：是否采用 **A + C**（无 public 契约变更）、是否同步修正 kernel `axes.transport` 的 no-sample 语义（涉及模块17/核状态帧一致性），以及如需新增 `TransportHealth` 枚举/未观测语义时的 Geass/s0601 流程。
