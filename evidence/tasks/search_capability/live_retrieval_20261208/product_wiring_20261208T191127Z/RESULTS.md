# 回执 UI 显示 scan_incomplete / message（A 线 add-only 字段）—— 证据

> 角色：product-wiring group lead（组级语义层/中层）。时间：2026-12-08。
> 授权：沿用既有产品回执接线授权（`MessageAgentTools/index.tsx`、`types.ts`、i18n `message.tools.search.*`、`__tests__` 测试位）。仅改这些；未碰内核/public/.eureka/rules；未重启共享栈。

## 0. 三项纪律召回（本节点）
- **M4-ringofamphoreus**：节点=回执 UI 显示 `scan_incomplete/message`；执行 §八证据留痕；产物=本 RESULTS + 测试/证据；证据=本目录。
- **TSL=cross-branch-coordination**：A 线新字段 add-only 消费，仅写授权面；未越界、未动共享面。
- **lelouch=G0**：中层；自建产物须独立核对，不自闭合。

## 1. 逐文件改动（均在授权内）
| 文件 | 改动 |
|---|---|
| `types.ts` | `SearchReceipt` 增 optional `scan_incomplete` / `scanIncomplete`(camel) / `message`；`RECEIPT_SIGNAL_KEYS` 增三键（含 scan/message 的 state-only 回执也可识别）；新增导出 `isScanIncomplete`；`classifySearchReceipt`：`state=INCOMPLETE→incomplete`；`FOUND + scan_incomplete/部分覆盖→found_partial`；`ABSENT` 仅"非 scan_incomplete + claim 完整 + 覆盖完整→absent_complete"，否则 `absent_not_proven`。`normalizeSearchOutput` 原样保留字段（返回原 record）。 |
| `index.tsx` | banner：`scan_incomplete=true` 显示警示 `[data-search-receipt-scan-incomplete]`（文案 `message.tools.search.scanIncomplete`）；`message` 存在显示 `[data-search-receipt-message]`（`message.tools.search.message` 前缀 + 原文）；不破坏 coverage/next_action/resume/partial 锚点。badge 复用既有 verdict（FOUND+scan→found_partial、INCOMPLETE→incomplete）。 |
| `i18n zh-cn/en-us/zh-tw` | 仅追加 `message.tools.search.scanIncomplete`、`message.tools.search.message`（不删改既有）。 |
| `__tests__/searchReceipt.test.ts` | 追加 describe C：normalize 保留字段 / INCOMPLETE+scan→incomplete / FOUND+scan→found_partial / ABSENT+scan=false→absent_complete / ABSENT+scan=true→absent_not_proven / UI INCOMPLETE+FOUND 的 scan+message 锚点与文本 / 旧 v2 透传。 |

**语义映射（关键）**：
- `state=INCOMPLETE` → `incomplete`。
- `FOUND + scan_incomplete=true`（或覆盖率不全）→ `found_partial`（保留既有 found_partial 语义；有命中但扫描不完整，**不当"完整/可信"**）。
- `ABSENT + scan_incomplete=true` → `absent_not_proven`（**不得**显示"完整搜索、无匹配"）。
- `ABSENT + scan_incomplete=false + claim 完整 + 覆盖完整` → `absent_complete`。

## 2. 测试 / typecheck（命令 + 结果）
命令（Python subprocess，cwd=cherry）：`node node_modules/vitest/vitest.mjs run --project <p> <file>`；`tsgo -p tsconfig.web.json --composite false`。

| 套件 | project | 结果 |
|---|---|---|
| `searchReceipt.test.ts`（含新增 describe C） | renderer(jsdom) | **16/16 PASS**（原 8 + 新 8） |
| `ToolDispatch.test.tsx`（既有回归） | renderer-browser(Chromium) | **15/15 PASS** |
| typecheck:web | — | **改动文件 0 错误**（仅 4 条既有无关：SemGuiSidebar/SemGuiInputbarTools/remarkClickableFilePaths） |

**DOM 断言（B/UI，来自 describe C）**：
- INCOMPLETE+scan_incomplete+message（status=error）：badge verdict=`incomplete`；展开后 `[data-search-receipt-scan-incomplete="1"]` + `[data-search-receipt-message="1"]` 在场，`textContent` 含 `SCAN_BUDGET_MSG`。
- FOUND+scan_incomplete+message：badge verdict=`found_partial`；展开后 `[data-search-receipt-scan-incomplete="1"]` 在场，`textContent` 含 `PARTIAL_MSG`。
- 旧 v2（无 state/scan/message）：`normalizeSearchOutput(...).receipt === null`（原样透传，不误判）。

## 3. 残余 / 风险
1. **字段命名兼容**：消费 `content.scan_incomplete`（A 线约定）+ camel 别名 `scanIncomplete`；若 A 线最终改为其它键名（如 `scanIncomplete` 已兼容，或 `incomplete_message`），需扩展 `SearchReceipt`/`isScanIncomplete`/信号键（add-only，面小）。
2. **真机 UI**：本轮以 renderer 组件级 jsdom 取证；未起 cherry dev/CDP（未重启共享栈），真实 `tool.result` 端到端 BLOCKED（不伪造）。
3. `message` 显示为 A 线原文（未本地化翻译）；`message.tools.search.message` 仅作前缀标签。若需按语言翻译 message，需 A 线给结构化 reason code（后续）。
4. 未改内核/桥；A 线字段尚未在真实核产出（本轮按约定 fixture 覆盖）。

## 4. 改后 SHA256
- `types.ts` `b231581563952129e5aaaedc084f9654420073bc7cef0bec9a7b7b8435f26632`
- `index.tsx` `4516de26edddfcc5af23fbbb876cccf1259d7cc380fd21ea75105c9cce75bb0f`
- `searchReceipt.test.ts` `73441d195b3f728f3f273aadf2e59920667597b52f9c971ae3cb7e218873dd91`
- `zh-cn.json` `857e375e158ea4cf8b3338c35f5b6503f7c34902adf790dc531fecccc57a6a47`
- `en-us.json` `e5db390585d4b5c6c7745a252c199fdc36ac5ae7738f413c681fabe493a4e145`
- `zh-tw.json` `d19cfcd17585398808e6a9e8926388635389b2eac48f1da8107c06d4248195cf`
