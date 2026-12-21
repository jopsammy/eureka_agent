# 文件展示点击跳转 IDE 修复 · 独立验证报告

- 验证叶（独立验证，不改实现）｜时间：2026-12-07
- 变更档：`.trae/documents/20261207_模块8_文件展示点击跳转IDE修复.md`
- 实现叶 task_id：A `ses_daf59adf6ffeMUDsfLD10a6ss3` / B `ses_daf5978a1ffe7vPhYT2vm6cIY9` / C `ses_daf5948c4ffeUzLNUafvMA76eh`
- 证据根：`test_reports/file_display_jump_20261207/`

## 一、范围

仅验证本次三处修复：模块8 `resolveIdeRefPath` 相对→绝对解析、cherry `CodeBlock` 相对路径内联代码检测、模块i `file_display_hint` + `prompt_assembly` 注入。只读复核 + 正式测试 + 构建核对；**未修改任何实现文件**。

## 二、逐文件独立复核（读原文，不采信自述）

### 2.1 模块8 `src/idePanelStore.ts`（`resolveIdeRefPath` / `requestJump`）

结论：**语义正确，接线顺序正确**。

- `resolveIdeRefPath`（`idePanelStore.ts:182-204`）：
  - 绝对路径透传：盘符 `^[a-zA-Z]:[\\/]`、Unix 绝对 `^/`、UNC `^\\\\` 三类均原样返回 `trimmed`（`186-188`）。✓
  - 相对路径：去前导 `./` 或 `.\`（`190-192`）；root 选取 = activeRoot 非空且 `roots.some(normalizeIdeRootPath(r)===normalizeIdeRootPath(activeRoot))` 时用 activeRoot，否则 `roots[0]`（`194-200`）；无 root → 返回 `trimmed` 降级不崩（`201`）；否则 `root 去尾分隔符 + '/' + relative`（`202-203`）。✓
  - 空串：`trimmed===''` 返回原始 `path`（`183-184`）。✓
  - 反斜杠：函数内不归一，留给后续 `normalizeIdeRefPath`（与注释一致，`48-53` 测试已锁管线）。✓
- `requestJump`（`idePanelStore.ts:911-932`）：`resolveIdeRefPath`（`915`）在 `normalizeIdeRefPath`（`919`）**之前**调用。✓
- 观察（非缺陷，低风险）：`../` 前导未被剥除/消解，`../x.md` 会拼成 `D:/ws/../x.md`（未做 `..` 归一）；LLM 实测输出为工作区根相对路径（无 `../`），本次不构成阻塞，登记为边缘残余。

### 2.2 cherry `Markdown/CodeBlock.tsx`

结论：**相对检测正确，不误伤绝对路径/URL，既有分支未破坏**。

- `ClickableFilePath` 已 import（`CodeBlock.tsx:4`）。✓
- `RELATIVE_PATH_RE`（`27`）：可选 `./`/`../` + ≥1 分隔符 + 带扩展名文件名；`isRelativeWorkspacePath`（`91-96`）排除 `://`、前导 `/`、盘符 `^[A-Za-z]:`。✓
- 渲染分支 `isUnixAbsPath || isWinAbsPath || isRelativeWorkspacePath`（`97`）——既有绝对路径逻辑保留，仅并列新增相对分支。✓

### 2.3 模块i `file_display_hint.py` + `prompt_assembly.py`

结论：**最后一个 block、fail-soft、指纹纳入开关、local-chat 不注入——四项均成立**。

- `file_display_hint.py`：纯函数、固定短文本、env(`EUREKA_FILE_DISPLAY_HINT`) 优先 / config(`file_display_hint_enabled` 缺省 True) 兜底，关闭返回 `None`（`24-40`）。无隐私（无主机名/用户名）。✓
- `prompt_assembly.py`：fail-soft 双层导入（`49-55`，失败 `_file_display_hint=None`）；指纹纳入 `file_display_hint_enabled`（`433-435`）；`_file_display_hint_text` 异常降级为 `None`（`479-486`）；`_build_system_text_uncached` 中作为**最后 block** 追加（`531-532`，其后仅 `join`）；`local-chat` 在 `494-495` 提前返回 `None`（不注入）。✓

### 2.4 越权修改核对（对照变更档 `related_files`）

- 本次修复直接相关文件均在白名单内，未发现对 `public/`、`.opencode/rules` 等保护面的改动。
- **变更档 `related_files` 不完整（文档 gap）**：实现叶 C 为隔离新增的“末位 block”还改动了以下回归测试，但未登记进 `related_files`：
  - `session/test_kernel_rules_skills.py`、`test_prompt_assembly_project_doc.py`、`test_prompt_assembly_suffix.py`、`test_prompt_assembly_system_hint.py`（文件内注释明确说明为“隔离 file_display_hint 末位 block”）。属必要回归适配，非功能越权，但按 rules-6 应补登。
- **归属不可判定（非本批证据）**：`modules/模块8_IDE协同面/src/IdeFileTree.tsx`、`src/__tests__/restoreFocusOnRemount.test.tsx`，以及 `session/` 下 `builtin_tools.py`、`router.py`、`test_a1_model.py`、`test_builtin_tools_agent.py`、`test_ctx_revival_write_path.py`、`test_governance_file_tools.py`、`test_task_bash.py`、`test_tool_intent.py` 在相近时间被改，但**均无 `resolveIdeRefPath`/`requestJump`/`file_display` 引用**，判为并行的其他任务改动；本批无法归因，登记为 `UNDECIDABLE`（不影响本次修复判定）。

## 三、正式测试（唯一入口适配器 `test_reports/_harness/test_entry_adapter.py`）

> 资源前置：运行前 `avail≈10.3GB ≥ 6144MB`，满足资源门。
> 说明：适配器 `child_rss` 硬门 1024MB。三组命令用默认 `pool=forks` 时 node+forks 聚合 RSS 越过 1GB → 适配器 `BLOCKED(resource_rss_high)`（环境/器械阈值，非产品失败；见各节“器械记录”）。改写为 `--pool threads`（同文件、同用例、仅并发池实现不同）后自然退出，adapter PASS、RSS 回落。此调整属命令行实现，不改变被测语义，特此登记。

### 3.1 mod8（模块8）

命令（经适配器）：
```
--cwd D:\eureka_agent\modules\模块8_IDE协同面
--script node --script-arg node_modules/vitest/vitest.mjs --script-arg run
--script-arg --pool --script-arg threads
--script-arg src/__tests__/resolveIdeRefPath.test.ts
--script-arg src/__tests__/idePanelStore.test.ts
--case-id mod8-resolve-threads --case-timeout-s 120 --whole-timeout-s 180 --approved-overrun
--evidence-dir test_reports/file_display_jump_20261207/mod8/resolve-threads
```
结果：**Test Files 2 passed (2)｜Tests 34 passed (34)**（resolveIdeRefPath 11 + idePanelStore 23）。适配器 verdict = **PASS**（`child_rss_max 523.7MB`）。
器械记录（已作废的 BLOCKED 先行跑）：默认 forks（双文件 peak 1032.5MB / 单文件 peak ~992→>1024MB）→ `BLOCKED(resource_rss_high)`；产物见 `mod8/mod8-resolve/`、`mod8/resolve-fn/`。

### 3.2 codeblock（cherry 渲染层）

命令（经适配器）：
```
--cwd D:\eureka_agent\cherry-studio-v1.9
--script node --script-arg node_modules/vitest/vitest.mjs --script-arg run
--script-arg --project --script-arg renderer --script-arg --pool --script-arg threads
--script-arg src/renderer/src/pages/home/Markdown/__tests__/CodeBlock.test.tsx
--case-id codeblock-rel-threads --case-timeout-s 120 --whole-timeout-s 180 --approved-overrun
--evidence-dir test_reports/file_display_jump_20261207/codeblock/rel-threads
```
结果：**Test Files 1 passed (1)｜Tests 38 passed (38)**（含相对路径命中 / 非路径/URL 不命中 / 绝对路径与 Windows 盘符/CJK 不回归）。适配器 verdict = **PASS**（`child_rss_max 659.5MB`）。
器械记录（已作废的 BLOCKED 先行跑）：`--project renderer` 默认 forks，peak 1124MB → `BLOCKED(resource_rss_high)`；产物见 `codeblock/codeblock-rel/`。
注：该用例按委派命令走 `renderer`(jsdom) 项目（CodeBlock.test.tsx 未在 `renderer-browser` include 列表内）；本次 38/38 通过，未复现 §4.8 所述 jsdom 双 React 问题（本用例大量 mock、无重渲染链）。

### 3.3 modi（模块i）

命令（经适配器）：
```
--cwd D:\eureka_agent\modules\模块i_EurekaProkaryon\session
--script D:\miniconda3\python.exe --script-arg -m --script-arg pytest
--script-arg test_file_display_hint.py --script-arg test_execution_system_hint.py --script-arg -q
--case-id modi-hint --case-timeout-s 120 --whole-timeout-s 120
--evidence-dir test_reports/file_display_jump_20261207/modi
```
结果：**7 passed in 0.58s**（默认注入/关闭开关/指纹随开关变化 + execution system hint 回归）。适配器 verdict = **PASS**。

## 四、构建核对

- `modules/模块8_IDE协同面/dist/index.js`：
  - 含 `resolveIdeRefPath`（导出别名 `Ss`），且函数体确认含绝对透传正则 `^[a-zA-Z]:[\\/]|^/|^\\\\`、`./`/`.\` 剥除、activeRoot 归一命中、`roots[0]` 回退、`root.replace(/[\\/]+$/,'')` 拼接。✓
  - mtime：dist `2026-12-07 21:28:13` **晚于** 源码 `idePanelStore.ts 2026-12-07 21:18:13`。✓
- 结论：**dist 已重建且包含新逻辑，无需重建**。

## 五、四值结论（按最弱项）

**PASS**（模块8 34 / codeblock 38 / modi 7 全绿；dist 已重建含新逻辑）。
说明：唯一未“绿”的是适配器默认 forks 池的 RSS 硬门（`BLOCKED(resource_rss_high)`），经 `--pool threads` 在同文件同用例下消除，属器械/环境阈值而非产品红。按 MDLT“适配器 rc ≠ 产品结论”，产品判定取 vitest/pytest 自身红绿 = 全绿。

## 六、未闭合残余

1. **运行中实例不生效（必读）**：当前 dev/已打包实例的 cherry renderer 仍消费旧 `@ide-panel` prebuilt/packaged 产物；`dist` 虽已重建，需 **重启 dev 或重建 cherry renderer** 后点击跳转才实际生效。本报告为单元/构建级验证，未做真机点击 E2E。
2. **端到端点击（MDLT/人类活测）未做**：`工具卡/正文相对路径 → IDE 打开 + 资源树定位` 的真实链路仍需通道 B / 人类活测闭合（本叶无 dev 实例驱动）。
3. **变更档 `related_files` 漏登记**：4 个 `test_prompt_assembly_*.py` + `test_kernel_rules_skills.py`（必要回归适配）未列入，按 rules-6 建议补登；不影响功能。
4. **`../` 相对前缀未消解**：`resolveIdeRefPath` 不处理 `../`（仅去 `./`/`.\`），`../x` 会保留 `..` 段交由 OS stat 解析；LLM 实测输出为工作区根相对路径，风险低，登记为边缘。
5. **并行改动归属 UNDECIDABLE**：`IdeFileTree.tsx`、`restoreFocusOnRemount.test.tsx` 及 8 个 modulei 文件在相近时间被改，均无本次修复符号引用，判为其他任务并行改动，本批不可归因。

## 七、证据索引

- `mod8/resolve-threads/`（PASS 正式）｜`mod8/mod8-resolve/`、`mod8/resolve-fn/`（已作废 BLOCKED）
- `codeblock/rel-threads/`（PASS 正式）｜`codeblock/codeblock-rel/`（已作废 BLOCKED）
- `modi/modi-hint/`（PASS 正式）
- 各 run 目录含 `result.json` / `resources.json` / `stdout.log` / `stderr.log` / `phases.jsonl`。
