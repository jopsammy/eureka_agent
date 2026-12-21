# F701-a INT-W14 HOST · kernel `ses_*` → cherry `childSessionId` 映射腿 + completed 策略

> 叶：INT-HOST（W14 续接 W13）。日期：2026-11-16。
> 角色：叶；**未自闭合**（INT / FC5 / F701-a 未闭合；R14 未跑）。
> 边界：**未跑 live / MDLT / 通道 B**；**未启动 dev**；**未重启共享核/桥**；
> **未写** `public/**`、`modules/模块0_核适配层/**`、`modules/模块i_EurekaProkaryon/**`、
> `modules/模块12_集群树可视化/src/**`（仅只读 import `@eureka/cluster-tree`）。
> task_id：本会话未见自身 `task_id` → **当前不可判定**（不伪造）。

## 一、映射腿落点（file:line）

| 项 | 落点 | 说明 |
|---|---|---|
| 映射 API（真实源） | `EurekaAgentService.ts:3328` `sessionRelay.resolveParentRelay()` | 覆盖 `sessions ∪ childRelays ∪ kernelToCherry`（任意 depth 子会话可解） |
| 父会话表（仅父） | 同文件 `:3185` `getRelay()` → `sessions` | **未采用**：子会话登记在 `childRelays`，只用 getRelay 会让真实子会话恒 `null` |
| 子会话登记 | 同文件 `:3340` `registerChildRelay()` → `childRelays` + `kernelToCherry` | 真实子会话（终止事实主要对象）的登记路径 |
| `/state` 附加映射 | 同文件 `:4483` `getKernelSessionState()` | 成功后 `cherry_session_id = resolveParentRelay(view.session_id)?.cherryId ?? null`；现取现用、不缓存 |
| 消费 key | `useClusterTerminalFacts.ts:98` `pickV2FactKey()`；`:299` 轮询取 key；`:313` `next[key]` | 仅 `cherry_session_id` 非空串；否则**不合并**（核 id 不冒充） |
| 诊断 | 同文件 `:107` `V2FactKeyDiagnostics`；`:122` `__getV2FactKeyDiagnosticsForTests()`；`:301-311` 统计 + 变化时 `console.debug` | 不改 `ClusterTerminalFacts` 公共形态 |

> **与指令字面的偏差（有证据）**：任务书写 `sessionRelay.getRelay(sessionId)`；实测 `getRelay` 只查 `sessions`（`:3185`），而子会话经 `registerChildRelay` 写入 `childRelays`（`:3340-3353`）。若按字面实现，W14-M3（子会话）必红、真实终止事实对象永远无 key。故采用公开的 `resolveParentRelay`（`:3328-3333`，三表合并），语义仍是「只读真实 relay，不伪造」。

## 二、completed 策略（明确文档化，行为不变）

- `applyTerminalViewToFact`（`modules/模块12_集群树可视化/src/domain/terminalViewFact.ts:95`）仅映射：
  - `reason=failed → state=failed`
  - `reason=interrupted → state=cancelled`
  - `reason=completed` / `null` / 其他 ⇒ **扣留**（`reasonToState` :80-84；返回 `fact_withheld:reason:completed`，:117-124），`snapshot` 不推进。
- 语义：**completed 是正常完成，不是 f39 `cancelled`/`failed` 终止事实**；是否映射为 UI「完成」由 owner 决策（当前**不映射**；禁止静默伪装成 cancelled/failed）。
- 既有测试：`modules/模块12_集群树可视化/src/__tests__/terminalViewFact.test.ts:217-228`（G7：completed/null ⇒ `accepted=false`、`fact=null`、`reason` 明确）。
- W14 F40 复跑（`id_map/g7_m12/`，run `20261116T140532Z_29456`）：**G7 PASS**；同文件 E1 失败（`readFileSync(new URL(..., import.meta.url))` 在 jsdom 下 URL scheme 非 file）= 既有测试环境缺陷 `D-T2`，**非产品红**，未改 module12。

## 三、测试（红先证 + 绿 + 回归）

| 项 | 入口 / run_id | 结果 |
|---|---|---|
| RED · main 映射 | F40 `id_map/red_no_map` / `20261116T140212Z_26392` | **4 failed / 2 passed**：M1/M2/M3/M4 因无 `cherry_session_id` 失败（`expected undefined to be 'cherry_a'` 等）；M5/M6 fail-closed 已成立 |
| RED · hook key | `id_map/red_hook_key_direct.log`（F40 同文件 `red_hook_key` 先被 RSS 1798MB >1536 BLOCKED） | **4/4 failed**：`pickV2FactKey is not a function`（import undefined） |
| GREEN · main 映射 | F40 `id_map/green_main_final` / `20261116T140522Z_20984` | **PASS 6/6** |
| GREEN · hook key | `id_map/green_hook_key_direct.log`（现有测试入口，二级墙 100s） | **PASS 4/4**（F40 因 jsdom 峰值 RSS 1798MB 触 1536 资源墙，**不记 F40 PASS**） |
| 回归 · W13 main | F40 `id_map/regression_w13_main_final` / `20261116T140641Z_21208` | **PASS 15/15** |
| 回归 · hook r7 | F40 `id_map/regression_hook_r7` / `20261116T140418Z_3372` | **PASS 14/14** |
| RED · SOFT-1 reducer | `id_map/red_soft1_reducer.log`（现有测试入口；F40 jsdom 资源墙） | **7 failed / 4 passed**：S1..S7 `mergeV2Facts is not a function` |
| GREEN · SOFT-1 reducer | `id_map/green_soft1_reducer_final.log`（现有测试入口，二级墙 100s；终版 reducer） | **PASS 11/11**（K1-K4 key + S1-S7 持久合并） |
| 回归 · W13 main（SOFT-1 后） | F40 `id_map/regression_w13_main_soft1` / `20261116T143053Z_32132` | **PASS 15/15** |
| 回归 · W14 main（SOFT-1 后） | F40 `id_map/regression_w14_main_soft1` / `20261116T143108Z_16804` | **PASS 6/6** |
| 回归 · hook r7（SOFT-1 后） | F40 `id_map/regression_hook_r7_soft1` / `20261116T143054Z_28548` | **PASS 14/14** |
| 类型检查（SOFT-1 后） | `tsgo --noEmit -p tsconfig.node.json` / `tsconfig.web.json` | **PASS**（均无输出） |

红先证映射（两跑对照）：
- main：同文件修复前 `cherry_session_id === undefined`（M1/M3 断言失败）→ 修复后 `'cherry_a'` / `'cherry_child_a'`。
- hook key：修复前 `pickV2FactKey` 不存在（4/4 红）→ 修复后 4/4 绿。
- SOFT-1：修复前 `mergeV2Facts` 不存在（S1-S7 7/7 红）→ 修复后 reducer 11/11 绿；H14-S2/S4/S5 钉的是**新 reducer 契约**（duplicate/离开 active 保留、不删），不是旧实现的行为红。旧「每轮 `next={}` 重建」由静态 diff + 新契约支撑；独立复核判 SOFT-R1（红先证类型偏弱，建议后续补消融型行为红或修正措辞）。
- 器械自检：fetch 路由器未匹配 URL 抛错；main 用例断言 `stateFetches > 0`（M1）。
- 窗口常量：无新增时间窗；轮询/请求墙沿用 W13 的 5s/5s（无拍脑袋新常量）。

## 三-补、SOFT-1 修复（W14 独立复核缺陷）

| 项 | 内容 |
|---|---|
| 缺陷 | 旧轮询每轮 `next={}` 重建；同 `terminal_id` 第二轮被 K-11 判 `idempotent_duplicate`（accepted=false）⇒ 即使会话仍在 `/active`，confirmed fact 第二轮即消失（不是 active 消失） |
| 修复 | `useClusterTerminalFacts.ts:139` `mergeV2Facts(prev, updates)` 纯 reducer；`:333` `setV2Facts(prev => mergeV2Facts(prev, updates))` |
| 语义 | `prev` 保留（duplicate / 离开 active / 无 terminal 均不删）；accepted 新 fact 覆盖同 cherry key；invalid 不加入不删除；updates 空 ⇒ 原引用返回；纯函数不改输入；root 切换 `reset()` 清空（原有） |
| fail-closed | pending/failed/unverified/bridge_compat 仍在 `applyTerminalViewToFact` 接受门被拒，不进入 updates |
| 测试 | H14-S1 首轮进入；S2 duplicate 保留；S3 新 terminal_id 覆盖；S4 invalid 不删；S5 离开 active 不删；S6 跨会话不互相删除；S7 不改输入 |
| 结论 | **SOFT-1 关闭**（缺陷路径有红 → 修复后有绿；无放宽） |
| 独立复核 | `ses_e1b4753f3ffeDuznuSjwna0C32` 重读原文：**PASS_WITH_RESIDUALS**；SOFT-1 本体关闭；SOFT-R1 = 红先证为符号缺失型（非旧行为消融）；INFO = v2Facts 无上限 / reducer 依赖 callsite accepted 门 / tsgo 无持久日志 / F40 审批 ref 未落 |


## 四、sha256（W14 后）

| 文件 | sha256 |
|---|---|
| `cherry-studio-v1.9/src/main/services/agents/services/EurekaAgentService.ts` | `CE867B06A1B6A611C669A5B1E9A8DE86A0992A4C511456F1C80EA4CC7529F8CC` |
| `cherry-studio-v1.9/src/renderer/src/pages/agents/hooks/useClusterTerminalFacts.ts` | `54584FAE84B1236848226AD5D4A316EC4BDB7ED66C9A6DE745B7497AE435C777` |
| `.../__tests__/EurekaAgentService.w14IdMap.test.ts` | `2EC1F6ED96945CC24699D8BAEF3792AB21CF9678E1757A7E43EAAF3AB3881838` |
| `.../hooks/__tests__/useClusterTerminalFacts.v2key.test.ts` | `84EC5DC34306EF2E59744AA969F36990CCC0F5E0C1CDDE05B74001DB6CC87AF1` |

**未写**：public / 模块0 / 模块i / 模块12 源码 / ClusterTreeTrigger / `.eureka` / `.trae` / current-note。
**是否触碰禁止写面：否。** 未跑 live、未 spawn dev、未重启共享面。

## 五、残余

1. **未映射会话**：桥直驱回合 / relay 重启后未回填 / 已注销的 kernel 会话 `cherry_session_id=null` ⇒ hook **不合并**（设计如此），诊断 `__getV2FactKeyDiagnosticsForTests().unmapped/unmappedKernelIds` 可观测。真实覆盖率需 live/通道 B。
2. **`/active` 时序 + 持久事实**：SOFT-1 修复后 V2 confirmed fact **跨轮持久**；terminal 会话是否留在 active 不再决定 fact 存活（这是修复目标）。但 V2 fact 无 run 维度（`runStartedAt/runId` 均为 null）：同一 cherry `childSessionId` 被**重新委派新 run** 时，旧 V2 fact 可能继续压制新 run（hook 直接合并绕过 f39 `isTerminalFactActiveForRun` 门）。新 run 结束后若有新 `terminal_id` 会覆盖；期间展示 = 保守「已终止」。真实重派场景需 live/通道 B；后续 owner 可考虑为 V2 fact 补 run 门。
3. **completed 不映射**：如上，owner 决策项；当前 fail-closed 扣留，不是产品缺陷。
4. **hook key 正式 F40**：jsdom 峰值 RSS 1798MB > 1536 上限，F40 记 `BLOCKED(resource)`；绿证仅来自现有测试入口（二级墙 100s），不加盖 F40 PASS。
5. **未跑 live / 真实 bridge / 真实 Chromium**；rules-6 变更档不在本叶写面。
6. **独立复核**：W13 GN-004 `execution_failed`（当前不可判定）；W14 已完成独立只读复核 `ses_e1b4753f3ffeDuznuSjwna0C32` = `PASS_WITH_RESIDUALS`（SOFT-1 关闭，SOFT-R1/INFO 已登记）。
7. **未自闭合**：仅证明映射腿/失败关闭/key 选择与 completed 策略有证据，不证明 F701-a 端到端闭合。
