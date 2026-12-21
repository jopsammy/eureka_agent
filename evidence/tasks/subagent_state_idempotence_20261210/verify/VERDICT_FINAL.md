# VERDICT_FINAL — subagent 运行态幂等修复（round 2：A2 回修 + A3 落地）独立复验

> 角色：独立验证叶（只读；未改任何产品代码/测试/配置；仅运行既有测试 + 只读源码勘察）。
> 元纪律：已显式加载 `G0-zero-mask-meta-discipline-ritual`（叶路由）。方法论：`popper-sword` + `popper-sword-coding`（③证据勘察 → ⑤先红+归因 → ⑥收口评审 + 归因二次验证）。
> 上一轮基线：A1 已闭合 / A2 跨源双帧 FAIL / A3 未动（见 `VERDICT_A1A2.md`）。
> 三值标注：已闭合 / 未闭合 / 当前不可判定。

## 0. 总结论

**PASS（主要不变量已闭合）+ 低风险残余 CAVEAT（非阻断）**。

- **A2 跨源单帧（round-2 回修）**：**已闭合** —— 独立重跑 A2X 正向 / 反向 / 新 run 三案全绿；改前双向各 2 帧的红证据成立且非恒真。统一 run 命名空间（per-child epoch）在**有序、不重放**的 SSE 上正确；7 个发射点（自然 + 6 个 stop/cascade）全部走缺省 epoch，命名空间已统一。
- **A3 双镜像（round-2 落地）**：**已闭合** —— 双 `mapMadokaStatus` switch 体逐字一致（sha256=`c0192755a7126e0e`）；词表外仍 fail-closed null；`human_approved/dispatching/executing→running` **不会复活已终态行**（driveTo 终态→running = no-op）；两套件红→绿独立复现。
- 越界零违规（仅 6 个 AU 登记文件被改）；回归数字全部独立复现；KB-2b 仍为改前既有。
- **残余 CAVEAT（须登记，不阻断人类活测）**：① epoch 的“新 run”判别仅靠 `session.created` / `busy|retry && 已 latch`，**无 seq/event-id 去重**；重放 / 乱序 / 重复投递下会误 bump ⇒ 同 run 双帧（有序单连接、无重放时不触发，见 §3a）。② 对称面：若某新 run **不产生 busy/created**，旧 epoch latch 会**压制新 run 的终态帧**（漏发）。③ kernel-only 子会话自然完成不观测（已登记残余）。④ A3 主进程镜像的功能效果有限（T-03 消费仅认 succeeded/failed，其余映射为表一致而 inert）。

---

## 1. 独立重跑（Python→node.exe，自拟命令）

`node.exe node_modules/vitest/vitest.mjs run --project <main|renderer> --silent=true <files>`（cwd=cherry-studio-v1.9）。

| 套件 | 我的重跑 | 实现者证据 | 一致 |
|---|---|---|---|
| `EurekaAgentService.terminalFrame.test.ts`（含 A2X 4 案） | `20 tests / 1 failed / 19 passed`（唯一 failed=KB-2b） | a2_green/final：20 案 19/1 | ✅ |
| A2X 正/反/新 run 三案（+跨源第二新 run 案） | 全 ✓（`A2X-RED`×2、`A2X-GREEN`×2） | 同 | ✅ |
| A3 主镜像 `subagentState.main.test.ts` | `12 passed` | a3_green_main：12 | ✅ |
| A3 渲染镜像 `subagentState.test.ts` | `62 passed` | a3_green_renderer：62 | ✅ |
| 渲染回归（subagentState+Wiring+subagentTerminal+Callbacks×2） | `5 files / 110 passed`（=A3 62 + 回归 48） | 48 + 62 分列 | ✅ 合并口径一致 |
| 主回归 `subagentState.main + r15MirrorTerminal + e1e2` | `3 files / 30 passed` | reg_main：3/30 | ✅ |

结论：**A2X 三案在当前实现上确实绿；A1/A2 既有案无放宽仍绿；全部声称数字独立复现。**（typecheck：我未独立重跑，见 §5。）

---

## 2. 红先证复核（是否真红、非恒真、非实现细节、非镜像 mock）

- **A2X-RED（双向）真红**：a2_red 实跑 `expected [ {channel:'main-x1',…}, … ] to have a length of 1 but got 2`（正向）；反向同（`main-x2`）。改前 `ns:<seq>` vs `__legacy__` 命名空间不相交 ⇒ 2 帧，与上一轮 §3a 判定一致。改后 a2_green 恰 1 帧。**红非恒真、断言可观测帧数与幸存帧 cause（契约字段），非实现细节。**
- **A2X 无镜像 mock**：走真实 `globalEventStream.dispatch`（按 sessionID 路由，`GlobalEventStream.ts:351-368`）+ 真实 `emitChildTerminalFrame` + 真实 `SessionStreamBus` 订阅；stop 侧直接调用真实发射函数（同子 relay 真实登记）。
- **A3-RED 真红**：改前两套件 `MADOKA_STATUS_TABLE` 循环在 `expected null not to be null`（main `subagentState.main.test.ts:146`、renderer `subagentState.test.ts:517`）；改后转绿。反恒真由 `R1-RED` 反事实（`expect(() => expect(mapMadokaStatus('succeeded')).toBeNull()).toThrow()`）保障——证明映射非“恒返 null”。

---

## 3. 对抗性证伪（新机制风险）

### (a) 同 run 误 bump（`session.status busy/retry` 迟到/重放 + 已 latch）——**有序不触发；重放/乱序会 ⇒ CAVEAT**

代码（`EurekaAgentService.ts:4344-4352`）：
```
if (event.type === 'session.status') {
  const status = asField('status')
  if ((status==='busy'||status==='retry') && emittedChildTerminalFrames.has(childCherryId)) bump...
  return
}
```
- **不触发条件（实际传输）**：`GlobalEventStream` 注释明示「SSE 不重放」（`GlobalEventStream.ts:166-168`），且单连接按序 `dispatch`（`:283-287`）。单 run 内 busy 必先于 terminal 到达 ⇒ 终态 latch 之后**不会**再有本 run 的 busy。故有序、不重放时**不会**双帧。
- **会触发条件**：若桥/传输在重连时重放旧 `busy`、或重复投递、或乱序，则「terminal latch 后到达旧 busy」⇒ `has()` 为真 ⇒ bump epoch ⇒ 之后重放的 terminal 或 stop 用新 epoch ⇒ **同 run 第二帧**。此路径**缺 seq/event-id 去重**（对照：turn 监听器已有陈旧终态 seq 守卫 `:2495-2513`，relay 新-run 观测无对应守卫）。
- 裁决：**当前不可判定 / 低风险**（依赖桥 `/api/event` 是否重放——未取证；代码注释指向不重放）。建议加固：`session.status` bump 也加 seq/单调守卫，或对 busy/created 做有界去重。

### (b) `session.created` 误 bump——**同理：重放/重连再发才会 ⇒ CAVEAT（同 a）**

`event.type==='session.created'` 无条件 bump（`:4340-4342`），无 session/run 校验。正常只在某 child 创建时一次（且常在 relay 订阅前，故可能根本不观测到给首 run）；重连若重放 session.created 且晚于 terminal ⇒ bump ⇒ 旧 run 可再发。**重放依赖 ⇒ 当前不可判定/低风险。**

### (c) epoch 与 stop/cascade 时序——**同一 epoch 读取，正常收敛；仅 mis-bump 时破**

`emitChildTerminalFrame` 在**调用时**取当前 epoch（`:7527-7539`）。六处 stop/cascade 发射点（`:7804/:7833/:9876/:9907/:9975/:9984`）与 natural（`:4363`）**均不传显式 runToken**（已逐块核对无 `runToken`）⇒ 同 epoch。若自然与 stop 之间无 bump（有序），stop 取同 epoch ⇒ 抑制（单帧）；若 (a)/(b) 误 bump 夹在中间 ⇒ stop 取新 epoch ⇒ 双帧。**裁决随 (a)。**

### (d) 新 run 语义（natural→busy→natural / natural→busy→stop = 2 帧）——**真属不同 run（真复用时）；判别依赖 busy**

- 用例 `A2X-GREEN` 以 `session.status busy` 作为“上一 run 已结束、新 run 开始”的证据 ⇒ 2 帧。
- 正确性前提：**每次新 run 都会产生 busy/created**。真实会话复用（run1 完成 → 用户再发 prompt → 状态 busy → 新 run）满足 ⇒ 2 帧正确。
- 反例风险（对称）：若新 run **无 busy/created**（如极短/缓存命中），旧 latch 同 epoch ⇒ 新 run 终态被**误压制（漏帧）**。此与 (a) 是同一判据的两面。
- 裁决：**真复用时已闭合；缺 busy 时的漏发 = 当前不可判定 / 低风险**。

### (e) A3 语义与复活风险——**不复活已终态行（已闭合）；映射语义合理；双镜像逐字一致（已闭合）**

- **不复活**：`driveTo`（`renderer/.../subagentState.ts` driveTo 段，见 `:15-27`）对终态行 `succeeded/failed/cancelled → running` **直接 `return cur`（no-op）**（非 unknown 的终态落入 else 分支）。`human_approved/dispatching/executing→running` 对已终态行 = no-op。unknown→running 走 `reopenMadokaStatus` 且仅 `useRunningDelegatedSessions.ts:172` 在 `wasUnknown` 时触发（非复活终态）。**不会把已终态行误复活。**
- **语义核对**（真实端点 = 上交状态，fix2 §一.2 取证）：`human_approved/dispatching/executing→running`（进行中）、`rejected→cancelled`（终态 rejected = 人类拒绝，cancel 语义）、`completed/done→succeeded`、`cancelled/execution_cancelled/interrupted→cancelled`（核 terminal_reason 防御映射，与 A1 `naturalSettleTerminalOf` 一致）。**语义自洽**；词表外 fail-closed null（测试钉定）。
- **双镜像逐字一致**：两 `mapMadokaStatus` 的 `switch (status){…}` 体独立提取 sha256 = `c0192755a7126e0e`（长度均 794，`IDENTICAL True`）——与实现者声称一致，**我独立复算确认**。
- **观察（非缺陷）**：主镜像唯一消费者 T-03（`EurekaAgentService.ts:4647-4657`）**只对 succeeded/failed 沉降**；`running/cancelled` 在该路为 no-op ⇒ 主镜像补的 `running/cancelled` 类映射在此路径**功能 inert**（仅保双镜像表一致）。真正的 15s/自愈消费在渲染侧（`delegationAbort.ts:176-177` isTerminal 门 + `useRunningDelegatedSessions.ts:172`）；「A3 修 main T-03 自愈」表述宜降级为「主镜像保表一致 + 渲染侧自愈实测生效」。

---

## 4. 越界 / 回归清单

- **实际改动（mtime ≥ 2026-12-10 17:00 扫描 `cherry-studio-v1.9/src`，仅 6 个）**，全部命中 AU 逐文件登记：
  1. `main/.../EurekaAgentService.ts` `61B11180F8921222` @17:20:31（在册 K/f39）
  2. `main/.../__tests__/EurekaAgentService.terminalFrame.test.ts` `8EF65C4DF2819E31` @17:19:18（在册）
  3. `main/.../channels/subagentState.ts` `B84FEEA1104DF7C1` @17:21:49（**AU 新增**）
  4. `main/.../channels/__tests__/subagentState.main.test.ts` `FC3B48B8C30D5FFE` @17:21:14（**AU 新增**）
  5. `renderer/.../subagent/subagentState.ts` `537BCD375C55AA36` @17:21:44（在册 K/S/V）
  6. `renderer/.../subagent/__tests__/subagentState.test.ts` `30389814755F6F10` @17:21:06（在册 S/R15.5g）
- **无未登记文件被改**；AU 组文字逐文件列名 6 个文件并注明“在册核对不重复”，与实测完全吻合。
- **public/**：未出现在改动集；PIN-1 用例只读真实 `public/schema/subagent/subagent_state.schema.json` 并断言精确枚举，本机重跑绿 ⇒ 契约完好。绝对字节零改无独立哈希（受 public 写保护 + pin-1 绿强间接证），标 `当前不可判定`（同上轮口径）。
- **回归数字**：主 30/30、渲染 62+48=110（本机独立复算，同实现者）。
- **KB-2b**：仍为唯一失败，失败点 `terminalFrame.test.ts:332 report.children`（`stopSessionCascade` mock 下 children 枚举空），与本轮 epoch/A3 改动无关；baseline（改前）即存在 ⇒ **改前既有，已闭合**。

---

## 5. 收口评审

| 项 | 结论 |
|---|---|
| 无放宽既有断言 | ✅ 原 A1/A2/KB-1b/KB-3a 断言未改，仍绿 |
| 无镜像 mock | ✅ 真实 GES 路由 + 真实发射函数 + 真实 bus |
| 窗口/epoch 常量 | ✅ 无时间窗口；epoch 为确定性整数计数器（非拍脑袋时间常量），无标定需要 |
| 证据最小粒度 | ✅ 本文 file:line / 输出原文 |
| 双镜像同表 | ✅ 独立 sha256 = `c0192755a7126e0e` |
| 归因二次验证 | ✅ 红来自「命名空间不相交 / 词表缺 token」目标缺陷（非测试写坏），已换视角复核 |
| 全量 typecheck | `当前不可判定`：未独立重跑；实现者 node typecheck RC=2、7 条均为既有文件错误，无一条指向本轮 6 文件 |

---

## 6. 未闭合 / 当前不可判定

| 项 | 三值 | 风险 |
|---|---|---|
| (a)(b) 重放/乱序下 `busy/created` 误 bump ⇒ 同 run 双帧（无 seq/id 去重） | 当前不可判定 | 低（依赖桥重放；代码注释指向“SSE 不重放”）→建议加固 |
| (d) 新 run 无 busy/created 时旧 epoch 压制新 run 终态（漏帧） | 当前不可判定 | 低 |
| kernel-only 子会话自然完成不观测（无 cherry relay） | 未闭合（已登记残余） | 低；不影响主症状（GUI 有 relay 的子代理） |
| A3 主镜像在 T-03 对 running/cancelled 为 inert | 已澄清（非缺陷，表一致） | 低 |
| 全量 typecheck（web+node） | 当前不可判定（未独立重跑） | 低 |
| KB-2b 测试夹具空 children | 未闭合（改前既有，非产品） | 低 |

---

## 7. 是否可进入人类活测 / 需裁决

- **建议：可进入人类活测（重启 app 加载主进程 + 渲染层新码）**。理由：A2 跨源单帧（有序不重放）已闭合且有独立红→绿；A3 双镜像同表 + 不复活 + 语义自洽 + fail-closed；回归零损；写面零违规。
- **仍需人类裁决 / 观察的残余**：
  1. 是否要求对 epoch 新-run 判别加 **seq/单调守卫**（对齐 turn 监听器 `:2495-2513` 已有守卫），以消除重放/乱序双帧与“无 busy 漏发”双风险——当前仅“依赖桥不重放”的隐式前提。
  2. kernel-only 子会话自然完成覆盖缺口：接受为残余，或另立 global-tap 覆盖（本批不做）。
  3. A3 主镜像“T-03 自愈”表述：确认降级为“表一致 + 渲染侧自愈生效”（避免过度声明）。
  4. 活测重点观测：会话复用第二 run 完成是否卡 running（(d) 漏发）、重连后日志是否有重复 terminal 帧（(a) 重放）、KB-2b 仍只见于测试夹具非产品。
