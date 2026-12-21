# F20 W2 ④ O11(i) 证据通道 push 化 —— 红先证 / 消融 / 回归证据

> 变更档：`.trae/documents/20261010_模块0_F20W2O11i证据通道push化.md`｜波次：W2（F20 note §7.26）｜日期：2026-10-10
> 方法：`popper-sword-coding`（定标尺 → 证据勘察 → 注入设计 → 红先证两跑制 → 器械自检）
> 范围：④ confirm 压降 = **O11(i) 证据通道 push 化**（核原生 `session.status/idle` → cherry in-process busy mirror）

## 一、改动面（仅 F20 写面）

| 文件 | 改动 |
|---|---|
| `cherry-studio-v1.9/src/main/services/agents/services/EurekaAgentService.ts` | 新增 busy mirror（`kernelBusyMirror` + `applyKernelBusyMirrorEvent` + `seedKernelBusyMirrorFrom` + `probeKernelBusyNearRealTime` + `startStopBusyMirror`/`stopStopBusyMirror` + `onKernelStreamConnectionChange` + 常量 `EUREKA_STOP_BUSY_PUSH` / `EUREKA_STOP_BUSY_MIRROR_MAX_AGE_MS`）；`getKernelBusySessionIds()` 顺带重播种；两处 `pollBusy` → `probeKernelBusyNearRealTime`；`onConnectionChange` 断连置 not-ready；生产 `if(!VITEST)` 挂锚 |
| `.../__tests__/EurekaAgentService.w2BusyPush.test.ts` | 新增（8 案：快路径 / busy 事件 / T-13 unknown / 陈旧不误报 / 开关回退 / 消融 ×2 / 端到端） |
| `.../__tests__/EurekaAgentService.c13ShortCircuit.test.ts` | P-4 加 `EUREKA_STOP_BUSY_PUSH=off`（隔离 push 轴；T-13 断言不变） |
| `test_reports/f20_live/b6/w2/run_w2.py` | 装置 runner（无窗旗标） |

源码 SHA256（改后）：
- `EurekaAgentService.ts` = `63B8BB369F28EF33EE72329A40DDE3B3AC3CA56B8B4C16BAA9449BA5EC38E5D9`
- `EurekaAgentService.w2BusyPush.test.ts` = `3B34A8E76D6EFFE6710364EEEB969CC91E928A430E282095A77735B8EDB58BF6`
- `EurekaAgentService.c13ShortCircuit.test.ts` = `CF52381EE422A1EF8B7B8F8EBE179F925CA453D3EDFE2A421794C326AE256C25`
- 变更档 = `E09E6D889C27B9495598DE1AAC8A65CCE86F09232FF7864BE152AC3538D0C55A`

## 二、实现要点（证据通道 push 化）

- **镜源**：核原生事件流 `session.status`（busy/idle/retry），经**既有 `GlobalEventStream.tap()`**（**零改 `GlobalEventStream.ts`**）实时更新 in-process busy 集。
- **seed（零新增 fetch）**：`getKernelBusySessionIds()`（preflight 腿③已调用的核 `/session/status` 真相）返回时顺带重播种 mirror；seed 在途窗口内到达的事件增量经缓存叠加（防陈旧快照覆盖真实事件）。
- **取数**：`probeKernelBusyNearRealTime(sid)`——三态契约 `boolean | 'unknown'` 不变；快路径 = 读 mirror（**无 HTTP**）；未就绪 / 过期（`MAX_AGE=1200ms`）/ 断连（连接边沿置 not-ready）⇒ **回退 coalesced**；不可达 ⇒ `'unknown'`。
- **T-13 红线**：mirror 只反映真实核观测；`absent ⇒ 确证 idle`（与核 busy 集口径一致）；`'unknown'` ≠ 已停；**结算仍走 `ChildSessionCoordinator` 单点**（F14 零改动）。
- **回退**：`EUREKA_STOP_BUSY_PUSH=off|0|false` ⇒ 逐字节回退 coalesced。

## 三、红先证两跑制（`EurekaAgentService.w2BusyPush.test.ts`）

| 判据 | RED（`EUREKA_STOP_BUSY_PUSH=off`） | GREEN（默认 push on） | 有效 |
|---|---|---|---|
| **W2-PUSH-1** seed 后 idle 事件 ⇒ 首拍 in-process 判 idle（无额外桥 GET） | `AssertionError: expected 2 to be 1`（每拍各发一次） | busyFetches 恒 1，第二拍 false | ✅ 非恒真 |
| W2-PUSH-1b busy 事件 ⇒ mirror 记 busy（in-process） | `expected 2 to be 1` | 第二拍 true，busyFetches 1 | ✅ 非恒真 |
| W2-PUSH-2 核/桥不可达 ⇒ `'unknown'`（不构造 idle） | `'unknown'`（绿） | `'unknown'`（绿） | ✅ T-13 同态 |
| W2-PUSH-3 陈旧 mirror 不误报 idle（R4 红侧） | 回退得真实 busy（绿） | 回退得真实 busy（绿） | ✅ 边界成立 |
| W2-PUSH-4 `PUSH=off` ⇒ 每次走 coalesced（coalesce 亦关） | 2 次（绿） | 2 次（绿） | ✅ 回退成立 |
| **W2-ABL-1a** 有 tap：idle 事件 ⇒ 快路径判 idle | `expected true to be false` | 判 idle，busyFetches 1 | ✅ 非恒真 |
| W2-ABL-1b 消融（摘 tap）：idle 事件不被消费 ⇒ 仍判 busy | busy（绿） | busy（绿）——**与 1a 对照证 tap 承重** | ✅ 消融 |
| **W2-E2E-1** 端到端短路停止：interrupt 时核发 idle ⇒ `failed(human_aborted)` | `expected 'unknown' to be 'failed'` | `failed/human_aborted` | ✅ 非恒真 |

- **RED 结果**：`Test Files 1 failed (1)` / `Tests 4 failed | 4 passed (8)`，exit 1（`red.log`）。
- **GREEN 结果**：`Test Files 1 passed (1)` / `Tests 8 passed (8)`，exit 0（`green.log`）。
- **器械自检（观测动作发生性）**：每案断言锚定可复算的 `busyFetches` 计数 / 三态返回值 / `sessionInterrupts` 计数（>0）；路由器未匹配 URL 抛错（防静默假绿）。

### 红归因锚（三件套）

- **缺陷栈**：`red.log` 中 `W2-PUSH-1 AssertionError: expected 2 to be 1`——指向「无 mirror 时每次 pollBusy 各发一次桥 GET」（产品代码判据，非测试代码）；`W2-E2E-1 AssertionError: expected 'unknown' to be 'failed'`——指向「无 mirror 时 coalesced 恒 busy ⇒ 轮询至上限落 unknown」。
- **日志行**：RED run 中 `busyFetches` 每拍 +1（W2-PUSH-1 → 2），GREEN run 恒 1（mirror in-process）；RED run 端到端落 `unknown`，GREEN 落 `failed`。
- **状态快照**：RED——`pollBusy` 每拍外呼桥；GREEN——首拍 seed（1 次 GET）后 idle 事件经 tap 入 mirror，后续 `pollBusy` 零外呼即以 `mirror.busy.has()===false` 确证 idle。
- **归因论证**：触发路径 = `probeKernelBusyNearRealTime` 的 mirror 权威判定（`EurekaAgentService.ts` 镜像块）；RED 态即「push off ⇒ 回退 coalesced ⇒ 每拍外呼 / 端到端 unknown」，说明 mirror 快路径是承重的（非测试自身缺陷）。

## 四、消融（tap 承重）

- **W2-ABL-1a vs 1b**：同一 seed 序列 + 同一 idle 事件注入，**唯一变量 = 是否注册 GES tap**（`startStopBusyMirror()`）：
  - 有 tap（1a）⇒ idle 事件被 `applyKernelBusyMirrorEvent` 消费 ⇒ mirror 剔除 ⇒ 快路径 `false`；
  - 摘 tap（1b）⇒ 事件不被消费 ⇒ mirror 保留 seed 的 busy ⇒ 快路径 `true`。
  - 对照即证明 **GES tap（push 事件源）是快路径的承重件**。
- **W2-PUSH-4**：`EUREKA_STOP_BUSY_PUSH=off` ⇒ `probeKernelBusyNearRealTime` 直接走 coalesced（无 mirror）——验证**开关回退路径**（逐字节保留）。

## 五、回归

| 套件 | 命令 | 结果 |
|---|---|---|
| 受面（11 文件） | `run_w2.py affected` | `Test Files 11 passed (11)` / `Tests 125 passed (125)`，exit 0（`affected.log`） |
| `services/__tests__` 全量（37 文件） | `run_w2.py services` | `Test Files 36 passed | 1 failed (37)` / `Tests 321 passed | 1 failed (322)`，exit 1（`services.log`） |
| tsgo node | `run_w2.py tsgo node` | **exit 0**（`tsgo_node.log`） |
| tsgo web | `run_w2.py tsgo web` | **exit 0**（`tsgo_web.log`） |

- **唯一失败 = 既存、与本批无关**：`SessionMessageService.e1e2abort.test.ts > D / R1-F1 …`（`expected undefined to be truthy`，`:185`）。证据：① 该测试整体 `vi.mock('../EurekaAgentService', …)`（改动文件被 mock，物理隔离）；② **solo 复跑同签名失败**（`1 failed | 2 passed`）；③ 同签名失败早在 W1/F19 证据在案（`test_reports/f19_live/e9_reg_e1e2abort_solo.log` / `e7b_triage_e1e2abort_solo.log`）⇒ **预存在缺陷，非本批引入**（popper-sword-coding Guardrail ⑤：与产品缺陷不混同）。
- **连带更新登记**：`EurekaAgentService.c13ShortCircuit.test.ts` P-4 加 `EUREKA_STOP_BUSY_PUSH=off`（该用例以 busy 拍数表征轮询节奏；push 后每拍 in-process 使计数归零）。**非放宽**——T-13 断言 `final.state==='unknown'` 不变，仅隔离 push 轴（与其既有 coalesce 隔离先例同款）。

## 六、产物清单

| 产物 | 路径 |
|---|---|
| 变更档 | `.trae/documents/20261010_模块0_F20W2O11i证据通道push化.md` |
| 单测 | `cherry-studio-v1.9/src/main/services/agents/services/__tests__/EurekaAgentService.w2BusyPush.test.ts` |
| runner | `test_reports/f20_live/b6/w2/run_w2.py` |
| 证据 | `test_reports/f20_live/b6/w2/{green.log,red.log,affected.log,services.log,tsgo_node.log,tsgo_web.log}` + 本档 |

## 七、残余 / 未做

1. **O11(i) 收益未取量**（本批不做 live；按任务纪律避免与并行 CDP 争用）——④b-2 0.731s → ~0.08–0.25s 预计值留 **W4 联合复验**（G1 终判）。
2. **「abort 场景 `session.status{idle}` 必达 cherry」live 未验**（静态强支持）——W4 须以探针取证（探针探测 `session.status/idle` 事件到达）；不达则回退 coalesced（正确收口，仅无加速）。
3. **seed×SSE 重连窗竞态**：已以「连接边沿置 not-ready + `MAX_AGE` 上界」封顶（残余暴露 ≤ 1200ms，且须断窗丢事件才触发）。
4. 预存在失败 `SessionMessageService.e1e2abort.test.ts`（非本批引入，见 §五）。
5. **F14 `ChildSessionCoordinator.ts` 零改动**（本批仅 (i) 证据通道；O11(ii) 确证闭环 push 化未做，属备选）。
