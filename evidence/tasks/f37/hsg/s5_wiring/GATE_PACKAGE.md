# f37 S5 接线 · 闸门包（未写项 + 精确补丁 + 为何需要）

> 日期：2026-11-04。本批**只写模块0**；以下项未写，按 `rules-7-a §六/K7` 返回闸门包，不自裁。

## G1 · cherry `HsgEntry.tsx`（E 组，只读避让）

- 文件：`cherry-studio-v1.9/src/renderer/src/pages/agents/components/HsgEntry.tsx:10-26`
- 现状：只透传 `madokaEnabled`；不传 `loader` / `snapshot`。
- 最小补丁：在 `HsgUiEntry` 增加 `loader={async () => (await fetch('/api/hsg/snapshot')).json()}`（或宿主注入）。
- 为何需要：产品 UI 当前 bundled 静态 `ui/snapshots/live_snapshot.json`（archive 86），无 live 刷新；模块0 本批只新增**卡片**端点，不足以为 UI 提供完整 snapshot。
- 授权：`AGENTS.md §4.2.1` E 组 = 只读避让，f37 只能交片段；写入需集成叶/人类授权。

## G2 · cherry A 组 token 文件

- 文件：`cherry-studio-v1.9/electron.vite.config.ts`、`tsconfig.web.json`、`vitest.config.ts`、`R/pages/agents/AgentNavbar.tsx`
- 现状：alias/入口已存在；本轮无需改。若 G1/G3 落地需新增 alias/资源，必须由**集成叶单写**。
- 授权：`§4.2.1` A 组，f37 不得直写。

## G3 · cherry `src/renderer/src/assets/**`（未列名）

- 路径：`cherry-studio-v1.9/src/renderer/src/assets/h14_live_snapshot.json`（或同类）
- 为何需要：H-14 真实 44 active 语料进产品需静态资源；该路径**不在 §4.2.1 任何组列名**。
- 最小路径：模块13 `ui/h14_snapshot.py` 产出 → 由集成叶复制到 assets；或模块0/主进程只读端点供 loader。
- 授权：**无**；需人类单次授权或列为新组。

## G4 · 模块0 → 模块13 依赖方向（契约缺口）

- 文件：`modules/模块0_核适配层/u0_hsg_signal.py`（唯一耦合缝）
- 现状：模块0 惰性 `sys.path` 导入模块13 `signal_api.push`。`AGENTS.md §三 3.2` 要求「模块间仅允许依赖 `public/` 下契约」；模块13 `signal_api` 尚未落 `public/`（CH-HSG-2 未批）。
- 为何本批仍写：人类 2026-11-03/04 明确「模块0 接四边界 → 调 signal_api.push」；本实现把耦合限制为**单文件、惰性、可注入、fail-closed**，并保留 `set push_fn` 测试注入。
- 待裁选项：
  - A（推荐，短期）：登记为**组合根例外**（与 `u0_governance_consumer` 动态导入 U1/U2/U3 同构），CH-HSG-2 落 `public/` 后替换为契约投影。
  - B：先落 `public/` signal 契约（s0601 + Geass + 人类），再改为契约消费；本批不阻塞。
- 影响：不改变 f37 自有语义；若未来模块13 移动/改名，仅改 `u0_hsg_signal.py` 的 `_MODULE13_ROOT`。

## G5 · `pre_high_risk` 权限事件实时 agent 可见性

- 现状：核 `permission.*.asked` 高风险 tool → 模块0 push + 记录 + 入**下一轮** prompt；agent 本轮不会实时看到卡片。
- 为何未做实时：实时注入需改核 permission prompt/part 契约或桥 reply message，属核/桥契约面，未授权。
- 最小路径（待裁）：桥 `reply_permission` 的 `message` 携带卡片（人类回复通道，语义混用）；或核侧 permission part 扩展（契约变更）。
- 当前判据：四边界**确实发生**（满足 C-HSG-16 S5 的触发面）；实时注入作为增强项登记。

## G6 · 数据口径（产品 UI）

- 现状：产品 UI = archive 86（as-of 2026-10-31）；H-14 = 44 active；当前 `.anchors` 92。
- 待裁：产品默认展示 archive 86 还是 44 active；静态快照是否改为模块0 只读 snapshot 端点。
- 影响：决定 G1/G3 的 loader 数据源；不影响本批模块0 四边界触发。

## 本批未写清单

- cherry：`HsgEntry.tsx` / `hsgHost.ts` / `AgentContent.tsx` / `AgentNavbar.tsx` / alias 三件 / `assets/**`。
- `public/**`、`.anchors/**`、`.eureka/**`、共享核 4096 / 桥 8770。
