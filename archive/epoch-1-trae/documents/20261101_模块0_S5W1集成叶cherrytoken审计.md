---
timestamp: "2026-11-01 19:55:00"
issue_id: "模块0-20261101-03"
status: "已完成"
related_files:
  - "d:/eureka_agent/cherry-studio-v1.9/electron.vite.config.ts"
  - "d:/eureka_agent/cherry-studio-v1.9/tsconfig.web.json"
  - "d:/eureka_agent/cherry-studio-v1.9/vitest.config.ts"
  - "d:/eureka_agent/cherry-studio-v1.9/src/renderer/src/pages/agents/AgentNavbar.tsx"
  - "d:/eureka_agent/test_reports/s5_topology/cherry_token/AUDIT.md"
  - "d:/eureka_agent/test_reports/s5_topology/cherry_token/MERGE_PROTOCOL.md"
  - "d:/eureka_agent/test_reports/s5_topology/cherry_token/MERGE_LEDGER.md"
  - "d:/eureka_agent/test_reports/s5_topology/cherry_token/hashes_before.json"
  - "d:/eureka_agent/test_reports/s5_topology/cherry_token/verify_baseline.py"
affected_modules: ["模块0", "模块12", "模块13"]
---

# S5 W1 集成叶（cherry token）现状审计与哈希留痕

## 第一章：问题分析

- **问题现象**：S5 期间 `electron.vite.config.ts` / `tsconfig.web.json` / `vitest.config.ts` 被 f27 与 f37 先后共写，`AgentNavbar.tsx` 被 f26/f27/f29/f37 共写；`topology.md §15.3` 判定「原始所有权图失真」，存在后到覆盖风险。W1 派发曾因网络中断全部取消，无 `task_id`、无审计产物。
- **影响范围**：cherry 构建 alias（模块8/9/10/12/13 五个薄挂点）、AgentNavbar 内 5 个 eureka 挂点、以及后续 f26/f29 片段的合并路径。
- **根因分析**：缺少单一写者的事实基线（hash）与合并协议；`AGENTS.md §4.2.1` 只给了归属，未给「怎么交/怎么并/怎么复算」。

## 第二章：修复方案

- **不新增功能代码**。本轮目标 = 审计 + 哈希留痕 + 共存基线验证 + 合并协议。
- **方案**：
  1. 采集 4 个 token 文件的 SHA256 / 尺寸 / mtime，固化为机器可读基线（`hashes_before.json`）。
  2. 验证 alias 在三个配置面是否同时容纳 `@eureka/cluster-tree`（模块12）与 `@eureka/hsg-ui`（模块13 host 入口），以及 AgentNavbar 是否每特性单挂点。
  3. 建立 `verify_baseline.py`（只读、单次 stat、无循环）作为复算闸门。
  4. 建立 `MERGE_PROTOCOL.md`（片段包格式 + base_sha 前置校验 + 禁止删除/重排 + 台账）。
- **替代方案**：直接改动 alias 让其「更整齐」——**否决**：现状已完整，改动会引入无消费者变更（违反 demand-first）且扩大覆盖面。
- **风险评估**：并发支线（f26）在飞会导致 `typecheck:web` 为移动靶；已用「红点逐条归属」而非「整体绿」判读。

## 第三章：实现步骤

- [x] 读取 `topology.md §15.3/§15.4`、`tasks.md §7.3`、`AGENTS.md §4.2.1`、`20261101_模块0_S5W1启动与批2裁决.md`。
- [x] 采集 4 个 token 文件与 10 个交集文件的 hash / mtime（两次采样确认 token 未被并发写）。
- [x] 核对三配置面 alias 键数（vite 1/1、vitest 2/2、tsconfig 1/1）与 alias 目标存在性（3/3 True）。
- [x] 核对 AgentNavbar 挂点唯一性（HsgEntry / ClusterTreeEntry / BlackboxCornerMount / SpawnInstanceButton / InstanceBadge 各 1）。
- [x] 运行 `typecheck:web` ×2 与 `typecheck:node` ×1（经 Python subprocess 调 `node.exe`），记录 rc / 墙钟 / 红点归属。
- [x] 落 `AUDIT.md`、`hashes_before.json`、`verify_baseline.py`、`MERGE_PROTOCOL.md`、`MERGE_LEDGER.md`。
- **未执行（按红线）**：未改 token 文件、未启 dev/live、未动共享核/桥、未 git 提交。

## 第四章：预期效果

- **验证方式**：
  - `python test_reports/s5_topology/cherry_token/verify_baseline.py` → `RESULT: PASS (token baseline intact)`。
  - `typecheck:web`（21:54 终轮 `web_final`，rc=2，**仅剩 2 条既有红** `R2C1DetailSafe.r2c1.test.tsx`）；审计中段的 f26 在飞红点已归零；**0 条**落在 token 文件。
  - `typecheck:node`：1 条既有（`EurekaAgentService.R9BusContract.test.ts:140`，2026-10-27 起）。
- **回滚方案**：本轮无代码写入，无回滚需要；若误改，按 `hashes_before.json` 的 SHA256 复原。

## 第五章：实际结果（闭合记录）

- **审计结论**：共存基线**完整**，无需补丁。alias 三面一致、目标均存在、别名链在 `typecheck:web` 中无 `TS2307/TS2305`；AgentNavbar 每特性单挂点。
- **补基线**：**未补（无需）**。原因：三配置面已同时容纳模块12/13；无缺失键、无重复键、无主进程误用。
- **待接收片段**：f26 = 0；f29 = 0（暂，设计无顶栏入口）；f27/f37 = 0（只读避让）；f25 = 0。
- **风险登记**：
  - R1 f26 在飞（`EurekaToggle.tsx` / `useToggleTransition.test.ts` 持续变更）⇒ typecheck 为移动靶。
  - R2 既有 typecheck 红（`R2C1DetailSafe.r2c1.test.tsx` 缺 `ISO_DEPTH_FACTOR/ISO_SLOT_FACTOR`；`R9BusContract.test.ts` `invoke` unknown）。
  - R3 `AGENTS.md §4.2.1` 记 `AgentChat.tsx:634`，实际 R9 交集已漂移到 `:794–804`。
  - R4 f26 WP6 挂点 = `Sidebar.tsx:74` / `TabContainer.tsx:240`，非 AgentNavbar。
  - R5 模块12 走 src alias；R6 模块13 走 dist alias（需先建 dist）；R7 vitest 两处重复键需三面同步。
- **三值**：审计 / 留痕 / 共存基线 / 合并协议 = **已闭合**；「typecheck 全量绿」= **当前不可判定**（终轮仅剩 2 条既有红，归 f27/模块12 历史遗留，不属本叶）。
- **经验教训**：对「共享面验收」，整体 `rc` 不可作为归属判据——必须**逐条红点归属到文件/支线**，并以 token 文件 hash 不变作为「未引入」的结构性证据。
