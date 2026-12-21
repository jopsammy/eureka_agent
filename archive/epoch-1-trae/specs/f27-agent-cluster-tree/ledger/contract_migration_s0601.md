# f27 · cluster IPC 契约化 s0601 适配记录（W1 裁决 b）

> **触发**：人类 2026-10-17 裁决 = **b 现在正式契约化**（f27 tasks v7；选项 a/c 否决理由见下 §一）。流程 = **s0601**（契约变更适配）。
> **性质**：**首轮契约冻结（新增契约面）**——cluster IPC 载荷此前无 `public/schema` 定义（F20 D2-main 先例：就地实现 + 偏差登记）；本次将其权威定义落 `public/schema/subagent/cluster_actions.schema.json`（1.0.0）。
> **H2=E 覆盖（2026-10-23）**：本档中的 `cluster-send-parent-message` / `ClusterParentMessageRequest/Result` 为 **legacy 冲突面**（父 `/prompt` 与 V10.3 零父 user message 冲突）；R0-3 登记 s0601 删除/废弃，R2 前不得作为生产通道。终止帧字段以 `20261023…md §五` 与 f27 spec I6 为准。

## 一、差异摘要（新增契约面）

| 项 | 说明 |
|---|---|
| 新增文件 | `public/schema/subagent/subagent_cluster_actions.schema.json`（家族前缀对齐〔GN-004 O-6〕；**草案 = `ledger/draft_subagent_cluster_actions.schema.json`，逐字为拟发布内容**） |
| 契约面 | 2 条 invoke 通道（`agent-session-stream:cluster-terminate` / `…:cluster-send-parent-message`）+ 2 请求载荷 + 2 结果载荷 + 越权错误码（`MISSING_ACTOR` / `FORBIDDEN`） |
| 版本 | **1.0.0（新增）**——首轮冻结（非「旧新差异」型变更；无既有 public 依赖方被破坏） |
| 依据 | f27 spec §六 输出契约 4；topology §6.1 C3（2026-10-17 主线程冻结）；WP-D 变更档（`actorSessionId` 偏差 → 主线程 2026-10-17 裁定接受）; `AGENTS.md §4.12`（eureka 独有契约落 `public/schema/`） |
| 实现现状 | 已就地实现且有证据（cherry：`sessionStreamIpc.ts` / `EurekaAgentService.ts` / `preload/index.ts` / `useClusterTreeActions.ts`；`test_reports/f27/wp-d/**` 全绿）；自本裁决起转「**待迁移态**」——实现保留有效，契约权威定义以 `public/schema` 落定为准 |

**未选路线（记录）**：a) 维持就地（否决——人类选 b，正式化）；c) 兜底收缩（否决——功能收缩不可取）。

## 二、影响面分级（s0601：崩溃半径控制）

- **必须立即阻断**：**f27 IS2（WP-B/C/E）**——待契约落定（GN-004 审查 → contract 上交 → 人类批准 → Geass 写入）后方可启动（随裁决口径）。
- **必须同步（契约落定批）**：cherry 侧**投影锁定**——① 投影契约测试（以 schema 为准钉 TS 类型 / 通道常量；`preloadActorForward.test.ts` 已钉字面，落定后扩为 schema 投影断言）；② 通道常量集中登记（`packages/shared/IpcChannel.ts`）为可选后续（同 D2-main 残余口径）。
- **可延后复核（无本批动作）**：命名空间其余既有通道（subscribe / abort / interrupt / lifecycle 等）不在本契约范围——若后续纳入，另案。
- **Mock / 规则模板 / 模块拆分**：无影响（IPC 契约不承载 Mock 面；无规则模板依赖；无模块边界变化）。

## 三、阻断项 / 可继续项 / 重审节点

- **阻断**：IS2（唯一）。
- **可继续**：f30 R1、f24 B1、f31 B1（与 f27 写面不相交）；f27 WP-F 真栈 MDLT（不受阻，排序在 IS2 后）。
- **重新审查节点**：本适配记录 + 草案 schema → **GN-004 独立审查**（主线程拉起，本包）→ 通过后走 contract 上交。

## 四、同步顺序

1. 本记录 + 草案落盘（已完成，主线程）
2. ~~GN-004 独立审查（本包）~~ **已完成 = 警示放行（CAUTION-PASS，无 HARD/SOFT_BLOCK）**（`ses_eb64cbec0ffek6NYoI5O5I1o66`，2026-10-17）——O-1（NO_FOREST 补入）/O-2（线级传输形态声明）/O-4（级联 best-effort）/O-5（措辞两处）/O-6（命名前缀）已就地修正（草案 v2）；O-3（state 可达值集）/O-7（跨锚同步）→ 落定批
3. contract 上交（`governance_submit`；schema 1.0.0 + CHANGELOG 登记 + 人类批准）
4. Geass 写入 `public/schema/subagent/`（批准后）
5. 投影测试补强（cherry 常量 / 类型 ↔ schema 对照）
6. **IS2 解冻**

## 五、回退锚点

- 契约未落定前：回退 = 删除本草案与记录（无资损）。
- 落定后：新增文件型回退 = 撤回 `public/schema/subagent/cluster_actions.schema.json` + CHANGELOG 条目（**须人类授权，不得单方执行**）。
- 实现侧：WP-D 已留改前快照（`test_reports/f27/wp-d/snapshots/pre/` + SHA256 MANIFEST）。

## 六、未闭合项 / 接续入口

- **未闭合**：契约尚未落定（GN-004 已过〔警示放行〕→ contract 上交中 → 人类批准 → 写入）；投影测试补强待落定后；IS2 阻断中；O-3 / O-7 → 落定批。
- **接续入口**：`governance_submit(contract)`（上交中）→ 落定后 IS2 + 投影补强。
