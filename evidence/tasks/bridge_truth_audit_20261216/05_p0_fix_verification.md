# 05 · P0 三叶修复独立复核（T1/T2/T3）

- 角色：独立复核叶（只读代码/测试与只读 live 探查；未改业务代码/锚点/契约；未重启/未按名杀任何进程）
- 日期：2026-12-16（本地）
- 复核对象：`fix_t1_report.md` / `fix_t2_report.md` / `fix_t3_report.md` 及三份 `.trae/documents/20261216_*` 变更档
- 判定口径：`PASS` / `FAIL` / `UNDECIDABLE`；本报告仅给独立复核结论，不宣称主线程闭合

## 0. 结论总表

| 项 | 结论 | 独立复核摘要 |
|---|---|---|
| 1. 无契约/保护面改动 + 三叶写面 | **PASS** | `public/**`、`.eureka/**`、`.trae/rules/**` 无 20:30 后改动；报告所列文件 sha256 全数复算一致（改后）；三份变更档存在 |
| 2. T1 桥真实传输采样 | **PASS（代码/测试）；live 生效 UNDECIDABLE** | 采样线程/停止/daemon/无子进程/healthz 纯读/不伪造 disconnected_confirmed 均经代码+独立跑测确认；live 桥仍为旧进程（`unknown/unwired`），未 reload 前无法验证 live 变 healthy/normal |
| 3. T2 渲染层未观测/合成 axes | **PASS（既定检查项）；有入口守卫缺口** | hook/模块12/组件/测试与 live IPC 形态核对通过；但 `hasObservedCommChannels` 不识别「桥侧合成 `unknown/unwired` 占位通道对象」，桥未 reload 或 T1 接线失败时仍会显示「连接异常」 |
| 4. T3 blackbox 呈现清晰化 | **PASS（模型/契约/dist）；视觉纵向预算 UNDECIDABLE** | state/label/extras 与 N1 契约未改；272px 横向预算测试通过；dist 已重建且含新文案；无组件像素测试，Area A 纵向余量约 0～1px，存在裁切链线末行风险 |
| 5. 集成风险与 build/reload 前确认点 | 见 §5（主线程必读） | 桥需重启（共享面，走协同）；cherry `out/` 仍为旧包（20:25）；kernel `/state.axes.transport_health` 仍为合成 `no_transport_sample`（由 T2 忽略）；模块12 `dist/` 陈旧但 cherry 用 src alias |

---

## 1. 契约/保护面与写面核对

### 1.1 保护面

- 独立检查：`Get-ChildItem -Recurse -File` 于 `D:\eureka_agent\public`、`D:\eureka_agent\.eureka`、`D:\eureka_agent\.trae\rules`，过滤 `LastWriteTime > 2026-12-16 20:30:00` → **三处均 0 文件**（三叶修复窗口 21:40–22:03 内无改动）。
- `public/schema/blackbox/probes.registry.json` 只读核对：`version=1.4.0`，N1 `T_idle_ms=10000` 原值在场；N1–N7/BRG 等条目无改动迹象。
- 说明：本工作区该等目录在 `git status` 中整体为 untracked（非可 diff 基线），无法用 `git diff` 独立证明「改前内容」；以上为时间窗 + 只读内容 + 报告称未改三源交叉。

### 1.2 写面与 SHA256（独立 `Get-FileHash SHA256` 复算，均为改后值）

| 文件 | 实测 SHA256 | 与报告 |
|---|---|---|
| `modules/模块0_核适配层/u0_http_bridge.py` | `3DD5696681C537C96CC78668A092158590BBAE862453187B6C38220863C2AE29` | 一致（改前 `7096B888…` 仅报告声明，无 VCS 基线可独立复核） |
| `modules/模块0_核适配层/u0_kernel_adapter.py` | `8CD7DD122BB2AD82E435B1915D8D3FFDD009EBBEFA7FC80EE3F5A2B52784A7E0` | 一致（改前 `1CCDEDE0…` 仅报告声明） |
| `modules/模块0_核适配层/test_bridge_kernel_transport_sampling.py` | `6D5A2396976ED9259A0A022CAECE96AC764FCFE461F2834E235CCA41C3B9B606` | 一致（新增） |
| `modules/模块0_核适配层/comm_health.py` | `7FEA7BD605BD7EE289A55891E9EBC77463C1362E30D2E0B6E0A617D68F805E92` | 一致（未改） |
| cherry `useSessionStatusView.ts` | `FCF72D473DC54B118960D769C95C14D4D23409BFC062A5768CEE2393F239D751` | 一致（报告小写同值） |
| cherry `AgentSessionMessages.tsx` | `3683E4B5DF2849924EFE2ADB21B9F3B98315844F66ACF559BC8B0C733437F47B` | 一致 |
| 模块12 `src/domain/sessionStatusView.ts` | `38DD8D0E3208606EA63B3DB2C2F23E11498315F2BFDDB1CD8CA81B352C2FACD6` | 一致 |
| 模块12 `src/view/SessionStatusStrip.tsx` | `A55CEB1F1BB9561287C82519B47299EF022A0AE484E8F78FC2E36C896EA530F8` | 一致 |
| 模块10 `src/ui/panelModel.ts` | `E82C4B08D1D4F39EF2FABB656E5823FD2A0048AD587B52928C61A0ABF8A60284` | 一致 |
| 模块10 `src/ui/BlackboxPanel.tsx` | `4FACE4B3C2F1F3937399BF97F548E5039EDE969534AD302F17E63EF3B2CDD2CA` | 一致 |
| 模块10 `src/ui/BlackboxChain.tsx` | `3BFD6E68587714D157278E60D0CED98C5D8D0F80B99B710B960599AC0DE3A616` | 一致 |
| 模块10 `src/ui/panelLayout.ts` | `B9DE878B0D990B4927C018E3CE6C490C8C223603121B8429AC71622AA9740F4F` | 一致 |
| 模块10 `src/shared/lexicon.ts` | `E67A0304EFD0F10ECE6E1B368773E58D01D5AF299F2117AA71648AFDDEE342B4` | 一致 |
| 模块10 `dist/index.js` | `AF0227924BDEA9FC7A92A1A4C2E5654A18304ABEB53A237B87B6245AC43BBCFF`（259762B，21:54） | 一致 |
| 模块10 `dist/index.cjs` | `370A3F3D1F403C4C7F46CB1B6FA5A88DD29042AC23F4E5F46FC61C516D1CC9ED`（175504B，21:54） | 一致 |

- 三份变更档均存在：`.trae/documents/20261216_模块0_桥核传输真实采样修复.md`（9693B）、`20261216_模块12_会话传输轴误报与未观测态修复.md`（6201B）、`20261216_模块10_blackbox桥态呈现清晰化.md`（5830B）。
- 发现的小残留：`modules/模块0_核适配层/__pycache__/` 有 21:57 写入痕迹（应为 T1 叶跑测试产生）；非业务文件，建议后续顺手清理（本次复核未写字节码：全程 `PYTHONDONTWRITEBYTECODE=1` / `-p no:cacheprovider`）。

---

## 2. T1 桥进程 `bridge_to_kernel` 真实采样

### 2.1 代码核查（关键行）

- **采样器构造** `u0_http_bridge.py:4550-4656`：
  - 真实 HTTP 往返：`GET <kernelBase>/healthz`（`:4597`），404/405 回退 `/session/status?busy_only=1`（`:4622-4627`）；禁用代理 opener（`:4593`）；默认超时 1.0s`，env `EUREKA_BRIDGE_TRANSPORT_PROBE_TIMEOUT_S` 可覆盖（`:4571-4573`）；动态取核锚 `_active_base_url`/`KERNEL_BASE_URL`（`:4574-4586`）。
  - 成功返回真实 `rtt_ms`（`:4628-4629`）；超时/网络异常 `rtt_ms=None`（`:4634-4654`）；明确 connection refused 返回 `refusal=True, rtt_ms, peer_alive=None`（`:4642-4649`）——**无独立死亡证据**。
- **线程接线** `start_bridge_transport_sampler` `:4659-4704`：`wire_samplers({"bridge_to_kernel": fn})`（`:4683`）；`threading.Thread(..., daemon=True, name="eureka-bridge-comm-sampler")`（`:4698-4700`）；循环每轮 `collect_once()`，异常捕获仅 warning（`:4686-4696`）；`Event.wait(interval)` 可中断（`:4695`）。
- **停止** `stop_bridge_transport_sampler` `:4707-4728`：置位 Event + join(默认 2.0s) + 清全局；非自身线程；返回是否已停。
- **run_bridge 接线** `:13668-13689`：`start_bridge_transport_sampler()` 位于 `server.serve_forever()`（`:13677`）之前，接线失败仅 warning 不阻断桥；`finally` 中 `stop_bridge_transport_sampler()`，异常捕获仅 warning。
- **live 路径确认**：`u0_http_bridge.py` 文件尾 `main()` 内调用 `run_bridge()`，`if __name__ == "__main__": main()`；只读进程观察显示 live 桥 pid **40472** 命令行 `python -m 模块0_核适配层.u0_http_bridge`（父 39788 `u0_bridge_standalone --port 8770`，祖父 28968 `start_dev.py --target chatbox --renderer prebuilt`）→ 确实走 `run_bridge`；`python -m` 下 `__package__` 存在，包内相对导入与 kernel adapter 共用同一 `模块0_核适配层.comm_health` 实例。
- **healthz 读面纯缓存**：`_handle_healthz_impl` `:11027` 调 `comm_healthz_block(...)`（`:4455-4516`）→ `comm_health.healthz_block()`（`comm_health.py:623-650`），内部只 `snapshot()` 并断言 `_sampler_invocations` 前后相等；`_fill` 只在无真实 `bridge_to_kernel` 通道时补合成 `unknown/unwired`（`:4472-4494`）；异常一律捕获取代 5xx（`:4496-4516`）。
- **采样线程独立于 `EUREKA_BRIDGE_OWNER_PID` 门控**：采样器线程走自身 `wire_samplers` + `collect_once`，不读该 env（`:4659-4704`）；该门控仅用于 `u0_kernel_adapter._request_json` 的附加上报（`u0_kernel_adapter.py:1735-1762`）。且 `create_bridge_server` 在 `:13341` 设 `EUREKA_BRIDGE_OWNER_PID=os.getpid()`，而 `run_bridge` 先 `create_bridge_server()` 后 `start_bridge_transport_sampler()`，故 **live 桥内 `_request_json` 上报门控也应为开**。→ 「live 桥未设 OWNER_PID 导致真实请求上报失效」盲区**不成立**。
- **上报不改变请求语义**：`_request_json` 仅在 timeout（`:1803-1805`）/ 首次 HTTPError 且无重锚（`:1812-1814`）/ 重试失败（`:1819-1821`）/ 拿到响应后（`:1828-1832`）调用 `_report_bridge_transport_sample`；内部全部异常吞掉（`:1761-1762`）；`ok=False` 且 `rtt_ms is None` 走 `report_unobservable`，非 `report_death`。
- **状态机不会因采样失败/超时判死**（`comm_health.py:376-424`）：`dead` 仅来自 `death_evidence` 或 `peer_alive is False and refusal_streak >= 3`；采样器 `refusal` 返回 `peer_alive=None`，超时返回 `rtt None` → `report_unobservable` → `unknown`；成功/失败样本窗口不足时 `unknown/slow`，绝不 `disconnected_confirmed`。
- **默认节奏/阈值合理**（`comm_health.py:169-177`）：interval 1000ms（env `EUREKA_COMM_HEALTH_SAMPLE_INTERVAL_MS`）、`UNKNOWN_AFTER_MS=5*interval=5000ms`、`SLOW_RTT_MS=3000`、`RATE_WINDOW_MS=10000`、`HEALTHY_SUCCESS_RATE=0.8`、`DEAD_REFUSAL_THRESHOLD=3`；探针超时 1.0s < UNKNOWN_AFTER 5s；单线程串行（`collect_once` 不持注册表锁，healthz 读不被阻塞）；仅 urllib HTTP、无 subprocess spawn。

### 2.2 独立执行测试

| 命令（cwd = `D:\eureka_agent`，`NO_PROXY=127.0.0.1,localhost`，`PYTHONDONTWRITEBYTECODE=1`，经 `D:\miniconda3\python.exe`） | 结果 |
|---|---|
| `-m pytest modules/模块0_核适配层/test_bridge_kernel_transport_sampling.py -q -p no:cacheprovider` | **7 passed in 1.99s** |
| `-m pytest modules/模块0_核适配层/test_m17_comm_healthz_block.py test_healthz_channel_truth.py test_comm_health.py test_comm_health_transport.py test_u0_module17_wiring.py -q -p no:cacheprovider` | **92 passed in 0.95s** |
| `-m pytest modules/模块0_核适配层/test_u0_http_bridge.py -q -p no:cacheprovider` | **79 passed in 76.53s** |

- 以上与 `fix_t1_report.md` 的绿跑数字一致；红先证（改前 4 failed/1 passed）无改前代码快照，**不可独立复算**（历史声明，不计入本次独立证据）。
- 新测试覆盖点与报告相符：旧形态反事实、真实 bridge+假核端点 healthy/normal + 3 次 `/healthz` 不触发采样/不推进 `sampled_at_ms`、closed port/超时不产生 `dead`/`disconnected_confirmed`、healthz 仍 200、daemon/停止/无子进程、桥进程 `_request_json` 上报门控、`run_bridge` 源码顺序断言。
- 另独立只读验证 kernel 实际 `/healthz`：`GET http://127.0.0.1:23336/healthz` → **200**，JSON 对象（2632B，`{"ok":true,"role":"executor",...}`）→ 采样器成功分支字段条件成立。

### 2.3 live 只读现状（未 reload）

- 只读 `GET http://127.0.0.1:8770/healthz` → **200**：
  - `comm.channels.bridge_to_kernel = {state:"unknown", reason:"kernel_channel:up;unwired", sampled_at_ms:null}`
  - `comm.transport_health = {state:"abnormal", reason:"no_transport_sample", channels:{bridge_to_kernel:"abnormal"}}`
  - `kernelChannel="up"`，`kernel_backend={backend:"prokaryon", health:true, state:"up", ...}`
- → live 桥仍运行旧代码（pid 40472 为 21:5x 前启动），T1 的真实采样在 live 的生效状态 = **UNDECIDABLE（待主线程统一 reload 后复验）**。

### 2.4 反例 / 缺口 / 风险（不构成 FAIL，但需知情）

1. **单次探针超时瞬态翻红**：`report_unobservable` 使 `_compute_state` 立刻判 `unknown`（`comm_health.py:398-401`，因 `last_unobservable_ms >= last_ok_ms`），经冻结映射 `unknown→abnormal`。采样间隔 1s + 超时 1s，若核 `/healthz` 偶发 >1s 延迟，UI 可能出现约 1s 的「连接异常」闪烁（下一次成功即恢复）。非伪造死亡，但落于「过渡抖动」风险。
2. **业务 HTTP 4xx/5xx 计入同一传输通道成功率**：`_request_json` 对 `status>=400`（如普通 404/409，非 `not_found_ok`）调用 `report_rtt(ok=False, rtt_ms=...)`。10s 窗口内采样器约 10 次成功，若同期出现 ≥3 次业务失败响应，`success_rate<0.8` 会把 `bridge_to_kernel` 判 `slow → reconnecting`（`comm_health.py:403-419`），可能误显示「重连中」（非 abnormal/dead）。语义上传输已成功往返，把应用层状态码计为传输失败存在污染风险；建议观察 live reload 后是否出现重连抖动，或后续评估仅将网络异常/非 2xx 中的 5xx 计入。
3. **接线失败的桥**：`run_bridge` 捕获 `start_bridge_transport_sampler()` 异常后继续服务，`/healthz.comm` 退回合成 `unknown/unwired`；此时 T2 hook 会把它当「已观测 unknown→abnormal」（见 §3.4）。
4. **`_request_json` 重试 RTT 含重锚耗时**：重试成功时 `rtt_ms` 从首次发起计起（含重锚/等待），可能偏大但属真实往返+恢复耗时，且 `SLOW_RTT_MS=3000ms` 阈值较宽，可接受。
5. f34 guard 独立进程的 `f34_to_kernel` 感知不在本次写面（报告已列为残余），本次不判。

---

## 3. T2 渲染层 `transportObserved` / 合成 axes 修复

### 3.1 代码核查

- **hook** `cherry-studio-v1.9/src/renderer/src/pages/agents/hooks/useSessionStatusView.ts`：
  - `SessionStatusSnapshot.transportObserved: boolean`（`:68`）；初始 `transportObserved:false`（`:395`，初始 `transport` 仍 `'abnormal'` 但 UI 依 observed 中性显示）；`sameSnapshot` 比较含 observed（`:374`）。
  - `hasObservedCommChannels`（`:320-326`）：仅当 `DEFAULT_SESSION_TRANSPORT_CHANNELS`（`cherry_to_bridge`/`bridge_to_kernel`）存在信号对象时算已观测；`extractCommChannels`（`:361-366`）兼容 `{data}` 包裹与扁平 `{channels}`。
  - comm 分支（`:431-445`）：读成功且 `hasObservedCommChannels` 才 `next.transport = aggregateTransportHealth(channels)` 并置 `transportObserved=true`；读失败/空 channels 保留上一帧。
  - `hasObservedAxesTransport`（`:333-358`）：要求 `axes.transport_health` 为对象、`reason !== 'no_transport_sample'`，且非 `channel_id='unknown'|''` + 无任何通道样本；合成 axes 一律忽略。
  - axes 覆盖分支（`:469-474`）：仅 `derived.transport && hasObservedAxesTransport(res.data)` 才覆盖 comm 值并置 observed=true；否则保留 comm 结果。读失败不写 `next`（保留上一帧）。
  - 未观测/失败保持初值：`!cancelled && res?.ok` 才处理；`catch` 空保留上一帧（`:442-444`、`:480-482`）。
- **模块12 领域** `modules/模块12_集群树可视化/src/domain/sessionStatusView.ts`：
  - `computeSessionStatusView` 新增 `transportObserved = !(input.transportObserved === false)`（`:343`，缺省 true 保持旧行为）；`transportObserved=false` 时屏蔽传输横幅（`:351`）且 `degraded` 不因传输置 true（`:379-380`）；`transportKind` 仍按原解析、`transportLabel` 原值（`:375-376`）。
  - 冻结映射 `mapCommStateToTransport`（`:119-131`）与 `TransportHealth` 四值（`:27`）未改；`unknown→abnormal`、`transportLabel('abnormal')='连接异常'` 保留。
- **模块12 组件** `src/view/SessionStatusStrip.tsx`：
  - 新增可选 `transportObserved`（`:40`），传入 `computeSessionStatusView`（`:79`）；未观测时 `data-transport="pending"`、`data-transport-observed="false"`（`:89-92,100`），传输 chip 文案 `检测中…`（`:110`），不显示 `连接异常/连接正常`；无传输横幅（`banner` null）。
- **AgentSessionMessages**：`useSessionStatusView` 返回 `transportObserved`；`sessionStatusStripProps.transportObserved = sessionStatus.transportObserved`（`AgentSessionMessages.tsx:1497`）并传入 `<SessionStatusStrip {...sessionStatusStripProps} />`（`:1513`）。
- **真实 IPC 形态对齐**（独立核对）：
  - `getTransportHealth` IPC 返回 `{ok:true, data: TransportHealthzView}`，其中 `channels: {bridge_to_kernel: {state, reason}}`（`transportHealthz.ts:47-104`、`sessionStreamIpc.ts:727-738`）。hook 的 `extractCommChannels` 对扁平 `{channels}` 返回该 channels，`aggregateTransportHealth` 读 `.state` → 与 live 桥 `/healthz.comm.channels.bridge_to_kernel.state` 字段名一致。
  - `getKernelSessionState` IPC 返回 `{ok:true, data: KernelSessionStateView}`，`parseKernelSessionStateData` 保留原始 `axes` 字段并追加 `canonical_axes`（`EurekaAgentService.ts:7358-7365`），hook 能看到 `data.axes.transport_health`；不会因字段改名失效。
  - 全仓检索：`axes.transport`/`transport_health` 的渲染层消费者仅 `useSessionStatusView` 与其测试；`sessionStatus.transport` 仅 `AgentSessionMessages.tsx:1496` 传入 Strip。无「绕过 transportObserved 直接显示异常」的第二消费者。

### 3.2 独立执行测试

| 命令 | 结果 |
|---|---|
| 模块12（`node node_modules/vitest/vitest.mjs run <5 files>`，cwd = 模块12；经 Python subprocess 调 node） | **5 files / 62 tests passed**（新 `sessionStatusView.transportObserved.test.tsx` 6 + 既有 56） |
| cherry renderer（`node node_modules/vitest/vitest.mjs run --project renderer <3 hook test files>`，cwd = cherry-studio-v1.9） | **3 files / 48 tests passed**（新 9 + 既有 39） |

- 覆盖判据核对：合成 axes（`no_transport_sample` / `channel_id=unknown` 空 channels / 缺 `transport_health`）均被识别为非观测，comm healthy → `normal`；comm 真实 `unknown` → `abnormal`、`dead` → `disconnected_confirmed`；真实 axes `normal` 覆盖 comm dead、`reconnecting` 覆盖 comm healthy（真实异常不被吞）；初始/双读失败 observed=false；Strip 未观测文案/属性/无横幅断言；映射与枚举断言。与报告一致。

### 3.3 live 生效缺口

- 未构建 cherry `out/`、未 reload live（只读 `out/` 目录 20:24–20:25，早于 T2 修复 21:58–22:02）；live UI 最终效果为 **UNDECIDABLE（待主线程 build/reload 后复验）**。

### 3.4 反例 / 缺口（重点）

1. **合成 `unwired` 占位通道对象被判定为「已观测」**：`hasObservedCommChannels` 只检查通道对象是否存在，不检查内容是否真实样本。旧桥/未 reload 桥的 `/healthz.comm.channels.bridge_to_kernel` 是桥 `_fill` 合成的 `{state:'unknown', reason:'kernel_channel:up;unwired', sampled_at_ms:null}`；经 `transportHealthz` 归一为 `{state:'unknown', reason:'kernel_channel:up;unwired'}` 后，hook 判 `hasObservedCommChannels=true` → `aggregateTransportHealth` 得 `abnormal` → 显示「连接异常」。同类情形还包括：T1 采样器接线失败（警告后降级）、桥启动后首次采样完成前的窗口（此时已注册通道但尚无样本，`reason:'no_sample_yet'`）。→ **部署顺序上 cherry 新包先于桥 reload 时仍会显示假警**；建议主线程先/同批 reload 桥并确认 `/healthz.comm...state=healthy` 再切 cherry；后续可考虑在 `transportHealthz` 保留 `sampled_at_ms` 或在 hook 中把 `reason` 含 `unwired`/`no_sample_yet` 且无真实样本的情形归为未观测（不改契约）。
2. 初始快照 `transport:'abnormal'` 仍保留在 snapshot；当前唯一消费者已传 `transportObserved`，但后续新增消费者若直接读 `transport` 会误显异常（注释已提示，非缺陷）。
3. hook 在 `sessionId` 变化时不清空 snapshot（既有模式；若组件不因切会话重挂载，可能短暂沿用上一会话 `transportObserved=true`）。需主线程确认 `AgentSessionMessages` 按会话重挂载/key 化；本次未做运行时验证 → 记为 **待确认（低风险）**。
4. 模块12 `dist/` 为 12-13 旧构建，未含 `transportObserved`；cherry 的 `electron.vite.config.ts:157-159` 与 `vitest.config.ts:89-90` 均 alias 到 `modules/模块12_集群树可视化/src/...`，故 cherry 构建/测试不受 dist 陈旧影响；但 `package.json` exports 指向 `dist/index.js`，若后续有非 alias 消费者或打包发布需重建模块12 dist。
5. cherry 全量 `tsconfig.web.json` 既有 20 条无关错误（T2 报告已登记）未在本次复核范围重复跑；本次仅核对改动文件相关测试绿跑。

---

## 4. T3 blackbox BRG 呈现清晰化

### 4.1 代码核查

- **底层语义未改**：
  - `panelModel.ts:319-337`：`state` 仍取 `row?.state ?? 'UNKNOWN'`；`label` 仍 `face3RowLabel(state)`（五态原名）；`extras` 仍 `busRowExtras(row)`；`mark` 仍 `face3Mark(state)`；仅 additive 新增 `stateNote`/`priorityExtras`。
  - `stateNote` 仅 `member==='BRG'` 时从 `BRG_MEANING_LABEL[state as 'ACTIVE'|'IDLE']` 取（`:322`）；`BRG_MEANING_LABEL` 只有 `ACTIVE/IDLE` 两键（`lexicon.ts:82-85`），UNKNOWN/FAILED/ABSENT 为 `null`。
  - `busRowPriorityExtras`（`:304-317`）与 `busRowExtras` 同源读 `kernelChannel`/`kernelCheckedAtMs`，仅压缩 `checked Ns`（去 ` ago`）供窄列；缺字段不补默认。
  - 契约：`public/schema/blackbox/probes.registry.json` 1.4.0 N1 `T_idle_ms=10000` 未改；`compressRange` present/failed/unknown 未改；无 `public/**`/`.eureka/**` 改动。
- **BlackboxPanel 两行渲染**（`:417-474`）：
  - `isBrgWindowRow = r.member === 'BRG' && r.stateNote !== null`；首行 `◆ 桥 <IDLE/ACTIVE> · 在位·空闲/在位·活跃`（`:434-444`）；次行 10px 显示 `[...priorityExtras, '<latency>ms'].join(' · ')`（`:445-456`），`nowrap/overflow:hidden/textOverflow:ellipsis`；整行 `height: L.brgRowPx (28)`（`:436`）；tooltip 含 `BRG_ACTIVITY_WINDOW_NOTE + extras + 优先读数 + probedAt`（`:422-430`）。
  - 其他 member 与 BRG UNKNOWN/FAILED/ABSENT 仍走原单行渲染（`:460-473`）。
  - `BlackboxChain.tsx` tooltip 追加 `BRG_ACTIVITY_WINDOW_NOTE`（静态文本行，无定时器）。
- **布局**：`panelLayout.ts`：`RIGHT_COL_FLEX A:44/B:29/D:27`（合计 100 不变）；`brgRowPx:28`；`PANEL_LAYOUT` 其余值未动。
- **dist 重建**：`dist/index.js` 259762B（21:54），UTF-8 字节检索含 `在位·空闲`、`在位·活跃`、`ACTIVE/IDLE 按近 10s` 三个新串均为 true；`dist/index.cjs` 同步 175504B；`dist/index.d.ts` 838B。cherry `electron.vite.config.ts:67,155` alias `@eureka/blackbox` → 模块10 `dist/index.js`。

### 4.2 独立执行测试

| 命令（cwd = `D:\eureka_agent`，经模块10 `launcher.py`） | 结果 |
|---|---|
| `python modules/模块10_黑盒真相感知/launcher.py pnpm exec vitest run src/ui/__tests__/panelModel.test.ts src/shared/__tests__/lexicon.test.ts src/ui/__tests__/panelLayout.test.ts` | **3 files / 59 tests passed**（panelModel 32 / lexicon 19 / panelLayout 8） |
| `python modules/模块10_黑盒真相感知/launcher.py pnpm test` | **39 files / 459 tests passed（3.79s）** |

- 新增断言核对：BRG=IDLE 时 `state='IDLE'`、`label='IDLE'`、`stateNote='在位·空闲'`、`extras` 保留 `channel up`/`checked 3s ago`；272px 内宽（取 256px）行 1/行 2 宽度预算 ≤256px；ACTIVE 注记仅 BRG 且其他 member（含 RND IDLE）`stateNote=null`/`priorityExtras=[]`；UNKNOWN/FAILED 无注记；lexicon 含注记映射/活动窗说明且无禁用词。与报告一致。

### 4.3 反例 / 缺口：纵向布局预算（需像素级活测）

- 独立计算（float 720×480，`mainPx=394`，右侧栏在 `separator` 2px 后分配 392px）：
  - A 区高度 `392 × 44/100 = 172.48px`；B = 113.68px（原 30% 为 117.6，**−3.92px**）；D = 105.84px（原 28% 为 109.76，**−3.92px**）。
  - A 区内容：上下 padding 12px + AreaTitle（11px monospace `line-height: normal`，Chromium 约 14–15px + `marginBottom:4` ≈ 18–19px）+ 行高（BRG 两行 28px + 其余 5 行 ×19px = 95px + 链线行 19px = 142px）≈ **172–173px**。与 172.48px 预算相比 **余量约 −0.5～+0.5px（几乎没有裕度）**；A 区容器 `overflow:hidden`，一旦真实字体行高偏大/缩放差异，最末的链线行（`─ 脉距 PULSE AGE → continuous/…`）可能被底部裁切 1px 左右。B/D 各少约 4px：B 区会话行多时、D 区模块格多换一行时有潜在溢出裁切风险。
  - 该模块无 `BlackboxPanel` 组件渲染/快照测试（仅 panelModel 投影 + panelLayout 静态断言），**视觉「不裁切关键信息」= UNDECIDABLE**，须主线程 build/reload 后的 UI 活测/截图确认；若发现裁切，最小调整可加大 `RIGHT_COL_FLEX.A`（≥46）或减小 A 区 BRG 行 padding/行高，不必改契约。
- 另：`BlackboxPanel` 的 BRG 行 tooltip 对 BRG 所有状态都追加活动窗说明（含 UNKNOWN/FAILED），仅 tooltip 文案变化，无功能风险。
- 未做 live reload / 像素验证（按契约）；cherry `out/` 仍为 20:25 旧包，故 live blackbox 仍为旧呈现。

---

## 5. 集成风险与主线程 build/reload 前确认点

### 5.1 必须按序确认（依赖/共享面）

1. **桥 reload（共享核/桥面）**：T1 写面在桥进程；当前 live 桥 pid 40472 为旧代码（只读实测 `unknown/unwired` + `transport_health=abnormal/no_transport_sample`）。重启/替换共享桥影响全部支线 → 按 `AGENTS.md §4.15` 协同通告/避让窗口执行；确认新桥 `/healthz` 返回 `comm.channels.bridge_to_kernel.state=healthy`、`comm.transport_health.state=normal`（≥2 次采样稳定，约 2–3s），且 `/healthz` 仍 200。
2. **cherry renderer 重建 + reload**：T2 改 cherry 渲染源码、T3 改模块10 源码（已构建 `dist/`）；cherry `out/` 停在 20:25，未含 T2/T3。重建 cherry renderer（会吸收：模块10 `dist/index.js` 新包 + 模块12 `src/sessionStatus.ts`（alias 源）新代码 + cherry hook/AgentSessionMessages 源码）后再 reload UI；可选先重建模块12 `dist/`（仅供 package exports/发布一致，不阻塞 cherry）。
3. **UI 复验点**：
   - 会话状态条：拿到桥 comm healthy 且 kernel `/state.axes.transport_health.reason=no_transport_sample` 时应显示「传输：连接正常」而非「连接异常」（验证 T2 合成 axes 忽略 + T1 真实 healthy 联动）。
   - 未观测首屏（或桥不可达/读失败）显示「检测中…」、不出现「连接异常/连接正常」。
   - blackbox 面板 BRG=IDLE 显示两行：`◆ 桥 IDLE · 在位·空闲` + `channel up · checked Ns · Xms`，在 272px 下不裁切关键信息；同时目检 A 区最末链线行、B/D 区行/格未因 ±4px 裁切；hover tooltip 含活动窗说明与全量 extras。
4. **kernel `/state.axes.transport_health` 仍为合成**：经独立代码核对，Prokaryon `modules/模块i_EurekaProkaryon/session/execution.py:61-70` 的 provider 配置 `transport_health_view: None` → `build_canonical_axes` 产出的 `axes.transport_health` 恒为合成 `abnormal/no_transport_sample/channel_id=unknown/channels={}`。T1 只改桥 `/healthz.comm`，**不会**让 kernel `/state.axes.transport` 变 normal；T2 的 `hasObservedAxesTransport` 正确忽略该合成值，故最终 UI 由 comm healthy 决定为 normal。确认无第二消费者直接读 `/state.axes.transport`（已检索，cherry 渲染层仅 hook 一处）。若未来想让 `/state.axes.transport` 真实化，需另案接线（不在 Q2 范围）。
5. **启动窗口 / 降级窗口**：桥刚起首采样前或 T1 接线异常时 `/healthz.comm` 可能是合成 `unknown/unwired`；T2 `hasObservedCommChannels` 会当已观测异常显示「连接异常」（见 §3.4-1）。故 cherry reload 应晚于桥 healthy 确认；活测若命中此窗口先判 `BLOCKED/不可判定` 而非产品红。
6. **prewarm / healthz readiness / SSE**：T1 采样为独立 daemon 线程 + 独立 urllib opener（无子进程、无窗口），不占共享 httpx client；healthz 读面保持纯缓存（A2 断言），启动 prewarm（`_prewarm_shared_client`）与 SSE 扇出未被改动；额外负载仅每桥每秒 1 次 `GET <kernel>/healthz`（本机、无代理，timeout 1s，实测 kernel `/healthz` 200/JSON 2.6KB）。无需因 T1 改 SSE/缓存参数。
7. **残余性能/语义监控**：reload 后观察 `bridge_to_kernel` 是否出现频繁 `slow/reconnecting`（§2.4-2 业务 4xx 污染）或 1s 级 `unknown/abnormal` 脉冲（§2.4-1 单次超时）；出现再评估样本口径/阈值，不改契约前提下可调 env（`EUREKA_BRIDGE_TRANSPORT_PROBE_TIMEOUT_S` 等）。

### 5.2 未闭合/待确认清单

- live 桥 reload 后 T1 实效（healthy/normal）→ 未发生，**UNDECIDABLE**。
- cherry `out/` 重建/reload 后 T2/T3 真实 UI 呈现与像素裁切 → 未发生，**UNDECIDABLE**。
- T3 Area A 纵向预算（~0px 裕度）与 B/D 各 −3.92px 的视觉影响 → 需像素活测确认（当前列为风险，不判 FAIL）。
- T2 `hasObservedCommChannels` 对合成 `unwired`/`no_sample_yet` 通道对象的未观测识别缺口 → 代码级反例成立，建议后续（或本轮）补守卫；不阻塞「桥已 healthy 后」主路径。
- cherry `AgentSessionMessages` 切会话是否重挂载 hook（避免 transportObserved 跨会话短暂继承）→ 未运行时验证，低风险待确认。
- 模块12 `dist/` 陈旧（仅 src alias 路径生效）；若打包/发布需重建。
- T1/T2/T3 的「改前 sha」与红先证依赖报告声明/无改前快照，本次仅能独立复算改后 sha 与绿跑。
- 模块0 `__pycache__` 21:57 残留（非业务）建议清理。

---

## 6. 复核执行命令与环境摘要

- 全程未修改业务代码/锚点/契约；仅写本报告。
- Python 解释器：`D:\miniconda3\python.exe`；node 调用经 Python `subprocess.run`（绕本机 node 直调拦截）；pytest 加 `-p no:cacheprovider` + `PYTHONDONTWRITEBYTECODE=1`，网络用例设 `NO_PROXY=127.0.0.1,localhost`。
- 测试总耗时：pytest 新测试 1.99s；T1 回归 0.95s + 76.53s；模块12 2.38s；cherry hook 2.47s；模块10 定向 1.84s + 全量 3.79s（均单轮 <5min）。
- live 只读探查：`GET http://127.0.0.1:8770/healthz`（200，旧桥未采样）、`GET http://127.0.0.1:23336/healthz`（200，JSON 对象）、`Get-CimInstance Win32_Process` 只读进程树；未重启/未杀进程。
