---
timestamp: "2026-10-05 00:00:00"
issue_id: "模块0-20261005-01"
status: "已执行（待重启全量生效复验）"
related_files:
  - "d:/eureka_agent/OPENCODE_MIGRATION.md"
  - "d:/eureka_agent/.opencode/opencode.json"
  - "d:/eureka_agent/.opencode/rules/"
  - "d:/eureka_agent/.opencode/skills/"
  - "d:/eureka_agent/.trae/documents/AC核文件/GN-004.md"
  - "C:/Users/jopsa/.config/opencode/opencode.json"
affected_modules: ["模块0"]
---

# opencode 能力迁移与 subagent 解锁（Trae→opencode AC 范式 v6）

> 来源 = 人类 2026-10-05 指令（九条，原文摘要）：① 写入映射改写 md（授权落根）；② 在本项目内开 opencode；③ 复制粘贴迁移 rules/skills；④ AGENTS.md 独有、不许污染，rules 常驻走 `instructions → .opencode/rules`；⑤ 依 `AC核文件/GN-004.md` 制作 GN-004 agent 并测试通畅性（人类原话写 `work.md`——该文件不存在，实锚 = 同目录 `GN-004.md`，与 `words.md` 同内容，偏差已登记）；⑥ 全部 rules/skills 逐件核对校验改写；⑦⑧ 解锁本机 opencode subagent：委派深度 999、task 能力放开、与主线程同级；⑨ 尽量委派 subagent 执行、主线程验收。
> 规范正本 = [OPENCODE_MIGRATION.md](file:///d:/eureka_agent/OPENCODE_MIGRATION.md)（根级，人类授权新增）。
> 边界 = `.trae/**` 只读不动；改写只发生在 `.opencode/**` 派生副本；根 `AGENTS.md` 零改动；`public/`、`.anchors/` 零触碰。

## 一、改动清单

1. **新增根文档** `OPENCODE_MIGRATION.md`：目录映射、工具名唯一权威替换表、rules/skills 改写规范、验收标准、回退方案、委派台账。
2. **新增 `.opencode/rules/`**：`.trae/rules/rules-0..8.md` 复制 + 工具名改写（9 件）。
3. **新增 `.opencode/skills/`**：`.trae/skills/` 27 件复制 + 改写（SKILL.md + 引用 md + 断言脚本）。
4. **新增 `.opencode/opencode.json`**：`instructions: [".opencode/rules/*.md"]` 常驻注入；`agent.GN-004` 以 `{file:...AC核文件/GN-004.md}` 注入提示词（JSON 值支持 `{file:}`；md agent 正文不支持，源码实证）。
5. **全局解锁** `~/.config/opencode/opencode.json`：`subagent_depth 1000000→999`；`eureka.permission.task ask→allow`；`GN-004.permission.task deny→allow`；治理 write 边界保持不动。改前备份 `opencode.json.bak-20261005-migration`。

## 二、验收（对应规范 §7）

- 静态：双目录零残留 token（`AskUserQuestion|TodoWrite|SearchCodebase|NotifyUser|parallel-sub-agent|general_purpose_task`）；27 个 SKILL.md frontmatter 全绿。
- 配置：项目根 `opencode debug config` 解析成功且含预期项（新进程读取，不依赖热加载）。
- 通畅性：`task(GN-004)` 实调用返回（标注旧/新配置加载态）；重启后复测生效项。
- 复核：主线程抽查 ≥6 个改写文件。

**执行结果（2026-10-05）**：四项全绿——① 六 token case-sensitive 零残留 + 27/27 frontmatter 全绿；② `opencode debug config` rc=0（instructions/GN-004 {file:} 解析/subagent_depth=999/task=allow 全部命中）；③ 新进程 eureka 无工具直答 rules-7 内容（注入实证）+ 委派 GN-004 子会话 `ses_ef7e7a9bbffeNtVcPiq95Kx9jf` 返回标记（事件流硬证据）；④ 追加修正完成（rules-7 task_id 化、rules-0 launch→task 4 处）。器械自检：`--agent GN-004` 直跑为假绿已弃用（subagent 非 primary，回退 build）。
**注入决定性复验（同日追加）**：新进程 eureka 被问字面量 `POST_TASK_ID_GATE`（仅存在于 `.opencode/rules/rules-7.md`）→ 无工具答 `YES` 并原样引用 `` `POST_TASK_ID_GATE:` ``；早前 general/GN-004 试探系弱证（可被 task 工具描述旁证），由本测试取代。**生效边界**：配置不热加载——运行中进程内新开 session 仍只见 AGENTS.md；须整体重启 opencode 进程后 rules 才常驻。

## 三、回退

- 删除 `.opencode/rules/`、`.opencode/skills/`、`.opencode/opencode.json`、根 `OPENCODE_MIGRATION.md` 即回迁前态（`.trae/**` 未被触碰）。
- 全局：从 `opencode.json.bak-20261005-migration` 还原。

## 四、已知债务与偏差

- `work.md` 不存在（人类指令笔误）→ 实锚 `AC核文件/GN-004.md`（与 `words.md` 同内容；全局 GN-004 原指向 words.md 不变，项目级 `{file:}` 指向 GN-004.md）。
- `.trae/rules` ↔ `.opencode/rules` 双本同步机制未建（本批一次性派生）。
- opencode 配置不热加载：本机运行中的会话仍用旧配置，重启后全量生效。
- AGENTS.md §3.1「三类 subagent」旧表述（核心资产，未触碰；rules-7 已改「两类」）→ 待人类裁决是否更新。
- acp-skill-creator 子件观察项：`scripts/model_runner.py` 仍断言 Claude 系工具名、`references/schemas.md` 指标键 Read/Write/Bash、anchor `diagnosis-playbook.md`「search 型」表述——不影响主链，挂起待裁。
- 器械自检登记：`opencode run --agent GN-004` 直跑回退 build 产生假绿，已弃用；真证据 = eureka → task(GN-004) 委派链（事件流 tool_use）。
