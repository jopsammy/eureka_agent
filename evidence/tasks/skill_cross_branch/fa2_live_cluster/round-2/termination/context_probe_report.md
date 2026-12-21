# 上下文探针报告（元泄露器械自检）

> 探针 = 主线程派发的 `general` 子代理（与两臂顶层同类型通道）；会话 `ses_ee8319af3ffeJHrloI1VQyRMAf`；时间 2026-10-08 03:2x。
> 目的：确认子代理会话上下文里实际继承了哪些 eureka 工程元内容（「观测动作发生性」自检——证明泄漏确实发生，而非推断）。

## 探针逐项结果（6/6 全见，均有证据）

1. **工作目录** = `D:\eureka_agent`（工程根，非沙箱工作区）。
2. **指令来源（逐字，共 10 条）**：
   - `Instructions from: D:\eureka_agent\AGENTS.md`
   - `Instructions from: D:\eureka_agent\.opencode\rules\rules-8.md` ~ `rules-0.md`（9 件）
   - 原文引证（AGENTS.md 〇节 / rules-0 首段）见探针回复。
3. **工具可用性**：`skill` 有 / `governance_submit` 有 / `governance_query` 有 / `probe_log`（及同族）有 / `task` 有。
4. **技能注册表**：可见，共 **30 个技能**；其中 `cross-branch-coordination` 的 description 前 120 字符可**逐字引用**（与 v2 落盘版一致）——即**被测 skill 的完整触发描述在子代理上下文中直接可见**。
5. **eureka/治理/sandbox/实测字样**：可见（引 AGENTS.md 多处原文）。
6. **模型** = `deepseek/deepseek-flash`。

## 泄漏机制（源码级定位）

- 指令注入 = `opencode/packages/opencode/src/session/instruction.ts`：
  - 全局：`<global.config>/AGENTS.md`（即 `C:\Users\jopsa\.config\opencode\AGENTS.md`，**实测不存在** ⇒ 全局零注入）；
  - 项目：`findUp("AGENTS.md", cwd)` 自 cwd 上溯 + **`config.instructions`** 条目 glob。
- 触发源（本工程）：`D:\eureka_agent\.opencode\opencode.json` = `{"instructions": [".opencode/rules/*.md"]}` ⇒ rules-0..8 注入 + 根 AGENTS.md（findUp 命中）。
- 技能注册表 = 项目 `.opencode/skills/`（30 件全量，含被测 skill）。
- 工具 = 项目 `.opencode/tool/`（`governance_query.ts` / `governance_submit.ts` / `probe_log_proj.ts` / `proj_tool_probe.ts`）。
- cwd = `D:\eureka_agent`（工程根）。

## 结论

**元泄露位于「会话上下文层」，与工作区文件无关**：凡在 eureka 工程内以本通道拉起的子代理，必然继承 AGENTS.md + rules-0..8 + 30 技能注册表（含被测 skill 描述）+ 治理/探针工具 + 工程根 cwd。两臂顶层的测试觉察与"A1 依据技能注册表直接调用被测 skill"即由此而来。

## 修复含义（通道隔离）

将运行通道换为 eureka 工程树之外的**独立干净根**（工作区副本 + 仅被测 skill + 无 AGENTS.md/rules/tool），以 `opencode run` 新进程运行 ⇒ 子代理上下文 = 仅任务提示 + 工作区文件 + 被测 skill。验证方法 = 同一探针两跑制（旧通道已证泄漏；新通道期望 0 泄漏）。
