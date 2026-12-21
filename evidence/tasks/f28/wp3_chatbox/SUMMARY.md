# f28 WP3（chatbox 消息菜单融汇）执行记录

- **批次**：f28 WP3 执行叶（渲染层 chatbox 能力融汇）
- **日期**：2026-11-02
- **上游依据**：`f28-capability-fusion/spec.md`（f28-C4 / I5）、`test_reports/f28/w0/f28_w0_capability_matrix.md`（caps revert/compact/fork 为缺口）、`modules/模块0_核适配层/u0_http_bridge.py:2741-2744,3200-3219`
- **状态**：**未闭合**（渲染层接线完成 + 通道 A 局部绿；真机路径受共享桥未重启与 compact payload 依赖阻断 → 「当前不可判定」）

## 一、写面（严格命中，未越界）

| 文件 | 变更 |
|---|---|
| `cherry-studio-v1.9/src/renderer/src/hooks/useMessageOperations.ts` | 新增 `EurekaCapability` / `EurekaCapabilityTarget` / `EurekaCapabilityResult` / `normalizeEurekaBridgeBaseUrl` / `capabilityPath` / `callEurekaCapability` / `useEurekaCapabilityActions`；仅增 import（`resolveKernelIdHint`、agentSession 两函数、`useMemo`） |
| `cherry-studio-v1.9/src/renderer/src/pages/home/Messages/MessageMenubar.tsx` | 消息菜单追加 divider + 回滚/压缩/分叉三项；新增 `bridgeBaseURL` 判据与 `useEurekaCapabilityActions(message.topicId)`；既有项零改动 |
| `.../i18n/locales/zh-cn.json`、`en-us.json`、`zh-tw.json` | 仅追加顶层 `messageMenubar.eureka.{revert,compact,fork,failed}`（4 key/语，key 集一致） |
| `.../pages/home/Messages/__tests__/messageMenubar.f28.test.ts`（新） | 静态断言 6 例 |
| `.../hooks/__tests__/useMessageOperations.f28.test.ts`（新） | 纯函数 10 例 |
| `test_reports/f28/wp3_chatbox/**` | 本记录与证据 |

## 二、导出签名

```ts
export type EurekaCapability = 'revert' | 'unrevert' | 'compact' | 'fork'
export type EurekaCapabilityTarget = { messageId?: string }
export type EurekaCapabilityResult = { ok: boolean; status: number; data?: unknown }
export function normalizeEurekaBridgeBaseUrl(baseUrl: string | null | undefined): string
export function capabilityPath(cap: EurekaCapability, sessionId: string, target?: EurekaCapabilityTarget): string
export async function callEurekaCapability(
  baseUrl: string,
  cap: EurekaCapability,
  sessionId: string,
  target?: EurekaCapabilityTarget,
  fetchImpl?: typeof fetch
): Promise<EurekaCapabilityResult>
export function useEurekaCapabilityActions(topicId?: string): {
  revert: (messageId: string) => Promise<EurekaCapabilityResult>
  unrevert: () => Promise<EurekaCapabilityResult>
  compact: () => Promise<EurekaCapabilityResult>
  fork: (messageId: string) => Promise<EurekaCapabilityResult>
}
```

映射：`compact → /summarize`（核同构名）；`revert/unrevert/fork` 同名；`revert/fork` 强制要求 `messageId`，body = `{ messageID }`（核 `RevertPayload` 形状）；`compact` **不带伪造 body**（核 `SummarizePayload` 需 providerID/modelID，属 f26/桥层门控范畴）。

## 三、菜单项与机判锚

| 菜单 key | 文案 key | 机判锚 | 触发 |
|---|---|---|---|
| `eureka-revert` | `messageMenubar.eureka.revert` | `data-eureka-capability="revert"` | `eurekaActions.revert(message.id)` |
| `eureka-compact` | `messageMenubar.eureka.compact` | `data-eureka-capability="compact"` | `eurekaActions.compact()` |
| `eureka-fork` | `messageMenubar.eureka.fork` | `data-eureka-capability="fork"` | `eurekaActions.fork(message.id)` |
| （失败提示） | `messageMenubar.eureka.failed` | — | `ok=false` 时 `window.toast.error` |

**可见性判据（明确登记）**：无 `isEureka` prop / 无可靠 agent 类型判据可用，故按任务允许的降级口径实现 —— **三项始终并入菜单**（独立于既有 `dropdownRootAllowKeys` scope 白名单，不改既有项可达性），**`bridgeBaseURL` 为空时 `disabled`**。会话 id 解析：`message.topicId` 命中 `agent-session:` 前缀时取 `resolveKernelIdHint`（与 loading 守卫同源缓存），否则按 `topicId` 直用；解析不到 → `{ok:false,status:0}` 并 toast。既有「more-menu 仅助手消息可见」行为保持不变（零回归）。

## 四、测试证据

| 项 | 命令 | 结果 |
|---|---|---|
| 新测试 RED（反事实） | `python run_pnpm_full.py red_first_RED.txt vitest run --project renderer <两测试文件>`（`F28_WP3_RED=1`） | **16 例中 2 例 AssertionError 失败**，`EXIT_CODE = 1` → `red_first_RED.txt` |
| 新测试 GREEN | 同命令（无 env） | **2 files / 16 tests passed**，`EXIT_CODE = 0` → `pytest.txt` |
| 回归（MessageMenubar 既有邻域） | `vitest run --project renderer src/renderer/src/pages/home/Messages/__tests__/MessageGroup.test.tsx` | **1 file / 4 tests passed**，`EXIT_CODE = 0` → `regression_messagegroup.txt` |
| L0 web typecheck | `run typecheck:web` | `EXIT_CODE = 2`，**2 条既有错误均在 `R2C1DetailSafe.r2c1.test.tsx`（clusterIso 未导出 ISO_DEPTH_FACTOR/ISO_SLOT_FACTOR，f27 邻域，非本次改动）** → `typecheck_web.txt`；本次新增/改动文件 0 错误 |

### 器械自检（§4.13）

| 自检项 | 证据 | 判定 |
|---|---|---|
| 观测动作确实发生（RED） | RED 文件含 2 条 `AssertionError` + `EXIT_CODE = 1`；GREEN 同一判据 `EXIT_CODE = 0` | 成立（判据非常真） |
| 静态锚可观测 | 静态测试 `readFileSync` 读真实 `MessageMenubar.tsx` 并命中三锚（非 0 命中） | 成立 |
| 注入/进程类 | 本批不启 dev、不连 CDP、不碰共享核/桥 → 无注入/进程观测 | 不适用 |

## 五、未闭合项

1. **真机 404（登记「当前不可判定」）**：桥 handler（`/api/session/:sid/{revert,unrevert,summarize,fork}`）已存在于 `u0_http_bridge.py` 源，但**共享桥未重启**，dev 运行期仍为旧路由表 → 真机调用必 404；本批按禁区不重启共享桥。
2. **compact 真路径参数缺口**：核 `SummarizePayload` 要求 `providerID` / `modelID`，渲染层不得自造（I5），当前 `compact()` 无 body；需桥层/ f26 `self_compaction_gate` 提供模型参数或服务端补齐。
3. **eureka 会话可见性判据未强化**：当前仅以 `bridgeBaseURL` 判据（无 base → disabled），非「是否 eureka 会话」的强判据；chat 会话在 eureka dev 实例下也会显示三项（点击将返回失败 toast）。待 f26 提供稳定 `isEureka` 来源后可收窄。
4. **kernel session id 依赖 hint 缓存**：`resolveKernelIdHint` 由 agent 会话 mount 探针写入；缓存 miss 时四项返回 `ok=false`（不抛），未做主动反查。
5. **通道 B（MDLT）未执行**：按任务禁止启 dev / 连 CDP，端到端行为链（提示词注入 → 菜单点击 → 桥 → 核）留待 WP7/合并批。

## 六、禁区未触碰声明

本叶**未**修改/写入：`Topics.tsx`、`useTopic.ts`、`config/agent.ts`、`EurekaToggle*`、`public/**`、`modules/**`（仅只读消费）、cherry 主进程/preload、alias 三文件、`.trae/**`。未启 dev、未连 CDP、未触碰共享核/桥。唯一越出清单的动作 = 既有邻域回归测试运行（只读）。
