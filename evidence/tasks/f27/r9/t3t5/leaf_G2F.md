# 叶报告 G2-F：f34_t3 只读诊断 + f27 孙辈子树刷新单点修复

> **⚠ 已被 G2_FIX.md §六 取代（GN-004 r7 P1-1 更正）**：本文件所述「丢失点 = SUBAGENT_MANIFESTED 只认 root」仅为**消费侧谓词**；r7 证据（app.2026-10-28.1.log + DB join）证明孙辈帧在**投递层**即被丢弃（只 publish 到父（子会话）频道；root 视图只订阅 root 频道；总线 listenerCount=0 丢帧）。最终因果与修复（核镜像登记边沿 onSessionsListChanged）见 G2_FIX.md §六与 §二。本文件保留为过程记录，**不得据此再次归因**。


- 角色：W1-β R9 / G2-FIX / 子叶 G2-F
- 时间：2026-10-28
- 自述边界：**未宣称** f34_t3 闭合；**未宣称** R9 / W1-β 闭合；未触碰 f34 探针/核、devi/live/baseline/共享核/桥。

---

## 1. 诊断结论（详见 `G2_F34_DIAG.md`）

**丢失层 = 第 1 层（ID 来源的刷新时机），不是层级上限。**

| 层 | 判定 | 关键证据 |
|---|---|---|
| 1. ID 来源 / 刷新时机（`useChildSessions`） | **丢失点** | `SUBAGENT_MANIFESTED` 修复前仅 `parent===root`；B/C 的 parent 是 A/B ⇒ 事件丢弃。尝试 2：B(+24s) 出现在一次成功 reload 后、C(+36s) 缺席；尝试 3：B/C 均出生在 A 的 reload 之后 ⇒ 03:28 仍 maxDepth=1 |
| 2. 装配（`buildHostClusterTree` / `buildClusterTree`） | 无丢失 | 父键直接取 DB `parent_session_id`；`forest` 无深度上限；尝试 1 已装配 depth 2 |
| 3. current-turn 过滤（`planTurnTimeline` / `currentTreeChildIdSet`） | 无丢失 | A/B/C `created_at`（+11/+23/+38s）均晚于当前回合 user 边界；未进 `delegatedSessions` 才是缺席原因 |
| 4. view 渲染 | 无丢失、无层级上限 | `ClusterTreeCanvas.tsx:401-403` 渲染全量 `vm.order`；`maxDepth` 只用于布局宽度/HUD；尝试 1 已渲染 depth 0/1/2 |

**不是层级上限**：尝试 1 `v4_f34_t3_20261028_030644.json` 的 after_snapshot = root(0)+A(1)+两个 depth 2（三层），且 domain/view 无任何深度闸门。

**定性**：
- f34_t3 `undecidable` = ① **f27 既有单点缺口**（孙辈注册不触发 root 子树刷新，已修）+ ② **f34 器械侧**（`DEFAULT_WINDOW=45s` 对四层链只剩 5-9s；前置要求 depth≥2 且 running 且有 DOM 后代 = 硬抬 4 层 DOM）+ ③ 仪器未区分「DB 有 / DOM 无」。
- **f34 语义不是失败**：三次均 `target=null`，终止侧效应从未执行 ⇒ 不能判红/绿，保持未评估。
- **f27 是真 bug（小、单点、已修）**：事件链本身在工作（A 即时出现），是判据把 parent≠root 全丢弃。

---

## 2. 改动文件

| 文件 | 改动 | SHA256 |
|---|---|---|
| `d:/eureka_agent/cherry-studio-v1.9/src/renderer/src/hooks/agents/useChildSessions.ts` | `SUBAGENT_MANIFESTED` 命中口径：root 精确匹配 **或** parent ∈ 最近一次成功 reload 的子树 id 集（`subtreeRef` 含 rootId 归属校验，避免 effect 依赖抖动/跨根串用）；`applyEmpty` 清空；`DELEGATION_SUBTREE_REFRESH` 零改动；无定时器/无界循环 | `41C7848EE11BE1F6E99C0816A140202A24D4A47E374F9A0C88567558B2437228` |
| `d:/eureka_agent/cherry-studio-v1.9/src/renderer/src/hooks/agents/__tests__/useChildSessions.test.tsx` | 保留原 8 例；新增 2 例（子树内 parent 触发 reload；两级真实 `listChildSessions` mock 下 `childSessions` 变 2） | `32D4D48F75367710BAF66BCA7292C87D5BF37D22DB097839F33964FBBBB08882` |
| `d:/eureka_agent/.trae/documents/20261028_模块0_F27孙辈子树刷新缺口修复.md` | rules-6 变更档（元数据 + 四章） | 见文件 |

未改动：f34 探针/核、`public/**`、`.trae/rules/**`、根 `AGENTS.md`、`current-note.md`、
`modules/**/src/domain/**`、module12 build、devi/live/baseline/共享核/桥。

---

## 3. RED → GREEN（红先证）

运行（`cherry-studio-v1.9` cwd，Node 经 Python）：
`python D:\eureka_agent\run_pnpm.py exec vitest run --project renderer-browser src/renderer/src/hooks/agents/__tests__/useChildSessions.test.tsx --reporter=default`
（该文件在 `vitest.config.ts` 的 `renderer-browser` include 列表中，非 jsdom `renderer`。）

### RED（只加测试、未改实现）

`EXIT_CODE = 1`；`Test Files 1 failed (1)` / `Tests 2 failed | 8 passed (10)`。

失败原文：

```
 FAIL  ... > SUBAGENT_MANIFESTED（parent = 已收集子树内节点）触发 reload——孙辈登记可见
AssertionError: expected 2 to be greater than 2
 FAIL  ... > SUBAGENT_MANIFESTED（孙辈）：两级 listChildSessions 数据下 childSessions 变 2
AssertionError: expected 1 to be 2 // Object.is equality
```

（形成 `childSessions.length` 等待超时处 `toBe` 报 `expected 1 to be 2`；调用数差分处 `expected 2 to be greater than 2`）
日志：`C:\Users\jopsa\AppData\Local\Temp\opencode\g2f_red.log`、`g2f_red_full.log`

### GREEN（改实现后）

`EXIT_CODE = 0`；`Test Files 1 passed (1)` / **`Tests 10 passed (10)`**（原 8 例全保留通过）。
日志：`C:\Users\jopsa\AppData\Local\Temp\opencode\g2f_green.log`、`g2f_green_full.log`。

（Green 输出有一条 React `act(...)` warn，来自 emit 后异步 reload 的既有测试写法，非失败项。）

---

## 4. 残余

1. **f34_t3 探针侧（未实施，交 C-CLOSE）**：
   - `DEFAULT_WINDOW["f34_t3"]` 45s → 70s（deadline 110s 内，单次 <5min）；
   - `_pick` 的 `depth>=2` 前置把语义硬抬成 4 层 DOM；建议放宽为「depth≥1 父 + DOM 后代含 depth≥2」，
     或保留 depth≥2 但放大窗口；
   - 前置失败时区分「DB 无链」与「DB 有链 / DOM 未刷新」（后者单列 instrument 侧 `visibility_gap` 提示）。
2. **f27 修复覆盖边界**：若孙辈在 renderer 侧根本没有 `SUBAGENT_MANIFESTED`（历史「块未到场」形态），
   本次修复不生效，仍需 `DELEGATION_SUBTREE_REFRESH`（15s 节流、块结算即停）或 focus 补偿；
   该路径「结算后停发」是否延长，属 f27 后续议题，本叶不裁。
3. **live 复测未做**：本叶只到单测层（通道 A）；修复在真实 dev 上的效果需 C-CLOSE 走通道 B 复测，
   并确认孙辈 manifest 事件是否实际到达 renderer。
4. f34_t3 保持 **undecidable / 未评估**，不得据此宣称语义通过或失败。
