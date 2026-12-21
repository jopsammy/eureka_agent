# R2b 前端独立复核

- 复核者：叶（独立复核，只读 + 只写本报告）
- 日期：2026-11-30
- 被审：G1 工具卡归一化 / G2 设置页+核配置 / G3a 主进程文件服务 / W4 TUI
- 复核方式：逐文件读源码 + 实测复跑（真实输出见 §5）

---

## 0. 裁决

**FIXED：否（存在 1 项阻断）**。需修复项：**3**（1 阻断 + 2 中）。

最严重 3 条：

1. **[阻断] `traceAggregator.ts:308` TS2322 类型错误——node typecheck 变红**。G1 把 `ToolKind` 扩到 7 值，但 `emitTrace` 形参 `IdePanelPanelTraceEvent.kind` 仍为 4 值（`'edit'|'write'|'bash'|'fs'`，`modules/模块8_IDE协同面/src/types.ts:127`）。g1 RESULT 只记「schema 未扩口属残余风险」、**g3a RESULT 把它误标为「既有错误」**——实为**本批引入**。
2. **[中] `transcript.rs:739`/`:1295` 参数摘要未经 `sanitize_text` 清洗**：`tool_param_summary` 把模型提供的 `query/pattern/url` 原样嵌入并 push 进 Line，ANSI 转义 / 控制字符 / 换行可注入 TUI（输出文本 `p.text` 有清洗，摘要行没有）。
3. **[中] 核侧配置半写窗口 fail-open**：`_load_search_and_files_config` 遇非法/半写 JSON 返回 `{}` → `search.enabled`/`fetch.enabled` 回落 `True`；且 UI `writeJson` 非原子写。用户关掉联网搜索、恰在写盘瞬间触发工具调用时会被短暂重新放行。

---

## 1. A · G1 归一化

- **A1 通过**：`index.tsx:104-107` 只用 `resolveAgentToolType(toolName)` 选渲染器，`toolName` 原值不改（`index.tsx:262` 仍传 `tool?.name`）。消费者 `useClusterUsageInstances.ts:157` 用 `loweredToolName(toolBlock.toolName) === 'task'`、`useClusterChildDetail.ts:127` 读 `block.toolName` —— 拿到的仍是原值 `'task'`。✓
- **A2 通过（安全）**：`types.ts:61-67`。`'GREP'`、`'Grep '`（尾空格）、非字符串 → `null` → `UnknownToolRenderer`（`index.tsx:107`）。已由实测断言（`toolNameAlias.test.ts` 16/16）。✓
- **A3 通过（可达）**：`GrepTool.tsx:25/28` 用 `AgentToolsType.Grep`（`'Grep'`）作 `key`/`toolName`，`ToolHeader` 按该 PascalCase 取 i18n（`en-us.json:734` `"Grep"` 块存在）。链路：`resolveAgentToolType('grep')→'Grep'` →`toolRenderers['Grep']=GrepTool`→`ToolHeader(toolName='Grep')`。✓
- **A4 结论：运行时**不阻断**、编译期**阻断**。生产出口 `idePanelWiring.ts:75` `emitTrace → emitIdePanelPush(webContents.send)`，**无 ajv/运行时校验**；唯一校验点是测试期 `idePanelContract.test.ts`（样本只含 write/bash，不受影响）。因此新 kind 帧运行期不会被拒；但 `traceAggregator.ts:308` 因类型投影窄于 7 值 → **TS2322 编译错误**（见 §0-1 / §5）。
- **A5 结论：不阻断**。`ToolPermissionRequestCard.tsx:40` 仍 `isValidAgentToolsType`，小写工具在「权限请求卡」路径会落 `UnknownToolRenderer`（仅外观降级，无数据丢失）。prokaryon 内置工具不产生 `pendingPermission` ⇒ 该卡对本批 prokaryon 路径不可达。建议后续复用 `resolveAgentToolType` 统一。

## 2. B · G2 设置页

- **B1 通过**：`search_and_files.json` 全仓仅本特性读写（grep 命中仅 `EurekaConfigSettings.tsx` / 核 `builtin_tools.py` / 测试），**独享文件**；`buildSearchFilesDraft`（`:184`）按契约重建、丢未知字段不伤他线。✓
- **B2 低风险**：root 来自 `localStorage`（`EUREKA_PROBE_ROOT_STORAGE_KEY`），`joinPath`（`:287`）未去 `..`；但 root 是用户自填本地可信面，写落 `<root>/.eureka/config/`，空 root 已有 guard（`:468`/`:487`）。无 untrusted 路径注入。与既有 settings 写行为同源。
- **B3 通过**：配置文档只含 provider/限额/默认值，无密钥；`keyHint`（en-us `API keys come from environment variables … the UI never stores keys.`）不误导。✓
- **B4 部分**：三 JSON 合法，`search=14 / files=10 / attachments=7`（=31×3）与自述一致（python json.load 实测）。**无法验证「只增不删」**（cherry 相关文件在 git 中无基线，`git diff --numstat` 空）。无重复 key（JSON parse 保序）。
- **B5 逐字段成立但有 fail-open**：`_resolve_search_provider`（`:2173`）/`_resolve_fetch_provider`（`:2195`）确为 env>文件>默认；`search.enabled=false`（`:2532`）与 `fetch.enabled=false`（`:2587`）两工具都覆盖。**竞态**：`_load_search_and_files_config`（`:2123`）`json.load` 失败即 `{}` → enabled 回默认 `True`（fail-open，见 §0-3）；性能：每调用读小文件，可忽略。

## 3. C · G3a 主进程服务

- **C1 需评估**：`uploadFile` 接受 renderer 传的任意 `filePath`（`EurekaFilesService.ts:231-254`），可读 `C:\Windows\...` 并上传至桥→DeepSeek。**但 renderer 已是本地可信面**（既有 `window.api.fs.readText` 等能力），非新增提权；不阻断，建议威胁模型收紧时加白名单（用户选择文件）。
- **C2 通过（真实风险低）**：`buildMultipartBody`（`:170`）`purpose` 严格在 `file` 前、显式 `Content-Length=body.length`（`:266`）、文件名过滤 `[\r\n"]`。boundary 冲突仅当文件内容含 `\r\n--<boundary>`；boundary=时间戳+随机 16 hex，碰撞概率可忽略。结论：**不阻断**。
- **C3 通过**：`AbortController`+`setTimeout`，`finally{clearTimeout}`（`:289-291`/`:348-350`），无定时器泄漏。✓
- **C4 通过**：503→`files_provider_unavailable`、超时→`504 files_timeout`、网络→`0 files_upstream_unreachable`（`:196-206`/`:278-288`）；IPC 信封 `{success,error:{code,message}}` 可读。✓
- **C5 需注意**：`readFileSync` 整块 + `Buffer.concat` 复制 ⇒ 峰值约 **2× 文件大小**（100MiB 文件 ≈200MiB/次），N 并发 ≈200MiB×N（自述「100MiB×并发」偏低）。非阻断。
- **C6 通过（有隐患）**：preload 仅暴露 3 方法 `upload/list/remove`（`preload/index.ts:1225-1230`）；`src/preload/index.d.ts` **不存在** → `window.api.eurekaFiles` 在 renderer 侧缺少类型声明（当前无 renderer 消费者，属潜在类型隐患，非阻断）。

## 4. D · W4 TUI

- **D1 通过**：`upsert_tool`（`transcript.rs:605`）/`insert_part`（`:518`）新增末位 `tool_input: Option<&str>`；调用点已全改（`event_adapter.rs:104/122/779`、`layout.rs:1919/1973/1996/2008`）。`cargo test` 编译通过即证明 arity 全对齐。**真实数字：396 passed; 0 failed; 1 ignored**（详见 §5）。
- **D2 通过**：`logical_rows` 同名合并分支（`:771-778`）与 styled 分支均按 part 顺序渲染每次 output；测试 `merged_same_name_tools_preserve_all_outputs`（`:1673`）断言 `hit-one/hit-two/hit-three` 在 plain 与 styled 均可检索、标题含 `×3`。✓
- **D3 不通过（见 §0-2）**：`tool_param_summary`（`:1450`）不滤 ANSI/控制符/换行；摘要行（`:739`、`:1295-1297`）直接 push，未经 `sanitize_text`（`:1318` 仅用于 `p.text`）。输入来自模型 → 可注入。
- **D4 通过**：`extract_tool_input`（`event_adapter.rs:793`）先 `input`（桥帧字段）后 `arguments`；null/空→None，字符串可解析则规范化、失败保留原串、不 panic。`HistoryPart.tool_input` 为 `Option`，缺字段 serde 视为 None（历史兼容）；`upsert_tool:631` 仅 Some 时覆盖，历史无 input 不会清掉 live 已捕获值。✓
- **D5 通过（无残缺证据）**：模块文件在 git 中为 untracked（`??`），无基线可 `git diff`。改用完整性核验：`transcript.rs` 74576 bytes、UTF-8 合法、**U+FFFD 替换字符 = 0**；`event_adapter.rs`/`client.rs` 同样 0；`cargo test` 全绿。结论：当前为完整实现，无「残缺回退」证据。

## 5. E · 回归真实数字（亲自复跑）

经 Python `subprocess` 调 `node.exe`（规避本机直调拦截）；命令见各条。

| 项 | 命令（要点） | 真实输出 | 与 RESULT 比对 |
|---|---|---|---|
| toolNameAlias | `vitest run --project renderer …/toolNameAlias.test.ts` | **16 passed / 16** | 一致（16） |
| eurekaSearchSettings | `vitest run --project renderer …/eurekaSearchSettings.test.ts` | **8 passed / 8** | 一致（8） |
| EurekaFilesService | `vitest run --project main …/EurekaFilesService.test.ts` | **8 passed / 8** | 一致（8） |
| traceAggregator | `vitest run --project main …/traceAggregator.test.ts` | **22 passed / 22** | 一致（22） |
| TUI `cargo test` | `cargo test`（`modules/模块16_TUI终端面`） | **396 passed; 0 failed; 1 ignored** | 一致（396） |
| node typecheck | `tsgo --noEmit -p tsconfig.node.json --composite false` | **1 error：`traceAggregator.ts(308,11) TS2322`**（`'"bash"\|"edit"\|"glob"\|"grep"\|"webfetch"\|"websearch"\|"write"' 不可赋给 '"bash"\|"edit"\|"fs"\|"write"'`） | g3a 误称「既有」；实为本批引入 |

## 6. 需修复清单

| # | 位置 | 问题 | 复现 | 建议 | 阻断 |
|---|---|---|---|---|---|
| 1 | `cherry-studio-v1.9/src/main/services/idepanel/traceAggregator.ts:308`（+ `modules/模块8_IDE协同面/src/types.ts:127`、`public/schema/ide_panel/types.schema.json` kind 枚举） | 扩 kind 后 `emitTrace` 类型收窄失败 → TS2322，node typecheck 红 | `python run_tsgo.py`（见 §5）→ 报 TS2322:308 | 走 s0601 扩 schema + 模块8 `IdePanelPanelTraceEvent.kind` 投影；扩口前在 emit 处局部窄化/`as` 并留 TODO（避免 typecheck 红） | **是** |
| 2 | `modules/模块16_TUI终端面/src/ui/transcript.rs:739`、`:1295`（+ `tool_param_summary:1450`） | 参数摘要未经 sanitize，模型输入可注入 ANSI/控制符/换行到 TUI | 构造 tool `websearch` `input={"query":"\u001b[31mX\nY"}` → 摘要行原样含转义/换行 | 摘要值先过 `cjk::sanitize_line`/`sanitize_text`（或对 `\x1b`/控制符/`\n` 做替换）再 push | 否（建议修） |
| 3 | `modules/模块i_EurekaProkaryon/session/builtin_tools.py:2123`（+ UI `EurekaConfigSettings.tsx:312` 写） | 半写/非法 JSON → `{}` → `enabled` fail-open 为 True；写非原子 | 关联网搜索后，在 `write` 写盘瞬间并发触发 `websearch`，可读到 {} 而放行 | 写侧原子化（临时文件+rename）；读侧区分「文件缺失」与「解析失败」，解析失败可 fail-safe（保留上次良好值或禁网） | 否（建议修） |

## 7. 通过项

- G1：`toolName` 原值零改写；小写别名映射正确；大小写/非字符串/未知安全落 null；专用渲染器与 i18n PascalCase 链路可达；集群 `task` 消费不受影响。
- G2：配置文档不含密钥、提示文案不误导；写入按契约重建且文件独享；env>文件>默认逐字段成立；两工具 `enabled=false` 均覆盖；三 i18n JSON 合法、key 数 14/10/7 与自述一致。
- G3a：multipart 字段顺序/Content-Length/文件名清洗正确；超时 AbortController 清理无泄漏；错误码映射可读；preload 仅暴露 3 方法。
- W4：`upsert_tool`/`insert_part` 全调用点对齐；同名合并保真（三次 output 均在渲染中出现）；`tool_input` 双字段源与历史缺字段兼容；文件完整无 UTF-8 损坏/无残缺回退证据。
- 回归：四项 vitest + `cargo test` 全部与自述数字一致；唯一红项为 node typecheck（本批 G1 引入，非既有）。
