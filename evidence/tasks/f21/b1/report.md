# F21 B1 终端批报告 —— 多终端「标签页」实施 + s0601 invocation_id 契约变更

> 批次：F21 B1（通道 B 返工批）· 2026-10-06 · subagent（本报告为回报底稿）。
> 人类终裁（原话保真）：「契约授权 ✓；B1 会话分组+调用级 tab ✓；**否决分屏**，改为『每个终端有最大化按钮，覆盖整个 IDE，类似编辑器全屏』」。
> 变更档：`.trae/documents/20261006_模块8_多终端标签页与invocation契约.md`（模块8-20261006-07，已完成）。
> 前置技能：s0601-adapting-contract-changes → popper-sword-coding → s0401-safe-file-writing（核心资产闸门 ALLOWED：人类授权 + s0601 纪律 + 改前快照）。

## 一、契约变更摘要（s0601 MINOR）

- `public/schema/ide_panel/types.schema.json` **1.0.0 → 1.1.0**：`TerminalStreamEventStart/Delta/End` 三态帧各新增可选 `invocation_id`（string, minLength 1；= 桥接 callID，bash 调用实例键）；`$comment @version` 同步；frames/ipc schema 零变更（$ref 承接）。
- `public/schema/CHANGELOG.md`：2026-10-06 条目（变更内容/原因/影响面/改前 SHA256）。
- 投影链：模块8 `types.ts:150`（+`invocation_id?: string`）→ dist 重建（`governance.d.ts` 经 `export * from './types'` 透出）→ cherry 侧 typecheck 消费。
- **契约投影测试**：`idePanelContract.test.ts` **66 项**（+3 正例三态 / +2 负例：空串 minLength、非字符串 @ts-expect-error 双拒绝）；RED = 3 failed/63（旧 schema additionalProperties 拒绝）→ GREEN 66/66。
- **聚合器透传**：`traceAggregator.ts:185/216/229` 三态帧有条件展开 `...(callID ? { invocation_id: callID } : {})`（无 callID 不产空串）；测试 18/18（RED 1 failed → GREEN）。

## 二、实例模型与 UI 落点（file:line）

| 项 | 落点 |
|---|---|
| 配额常量（200/桶 + 50 桶） | `modules/模块8_IDE协同面/src/idePanelStore.ts:76` |
| 桶类型 `IdeTerminalBucket` | `idePanelStore.ts:189` |
| 帧路由纯函数 `routeTerminalFrames`（开桶/完成/世代/孤儿丢弃/环） | `idePanelStore.ts:252` |
| 选定解析 `resolveActiveTerminalKey`（失效回退最新） | `idePanelStore.ts:292` |
| 会话分组 `groupTerminalBucketsBySession` | `idePanelStore.ts:299` |
| state 字段 `terminalBuckets` / `activeTerminalKey` | `idePanelStore.ts:131/133` |
| 手动关 `closeTerminalBucket` / 选定 `setActiveTerminalKey` | `idePanelStore.ts:589/581` |
| tab 组件（分组头/tab/最大化钮/关闭钮/空态） | `IdeTerminalTabs.tsx:44`（容器 :56，最大化钮 :92） |
| 每终端最大化回调（activeBucket + terminalMaximized + 互斥清零） | `IdePanel.tsx:351` |
| 渲染接线（tab 条 + `key=activeKey` 重挂载） | `IdePanel.tsx:541/551` |
| 旧聚合退役标注 | `idePanelContext.ts:90`（`foldTerminalFrames` @deprecated，生产零调用点） |

- 生命周期：called 开桶 / exit 完成态**不关闭** / 手动关（×，运行中关闭后尾帧不复活）/ 超限淘汰最旧已完成（运行中永不淘汰，全运行中允许超限）/ 同基键完成后重开 = 世代桶（`::g<seq>`）。
- 兼容桶：无 `invocation_id` 旧帧 → `session_id::__unlabeled__`（tab 标「未标注」`data-unlabeled`，i18n 键 `terminalUnlabeled`）。
- 旧语义退役：`TERMINAL_MAX=1000` 全局尾窗 → 拆分 200/50；`terminalFrames` 降级为跨桶派生兼容视图（r1a/R5/R6 断言保护）。
- 不做分屏（人类否决）；与 R1-A 协同：折叠藏全区不变、最大化保留 tab 条、editorMaximized 互斥复用。

## 三、红绿数字 + 回归数字

| 套件 | RED | GREEN |
|---|---|---|
| 契约投影 | 3 failed / 63 | **66/66** |
| 聚合器 | 1 failed / 17 | **18/18** |
| 模块8 全量（含新 2 文件 20 例） | 19 failed / 183 | **24 文件 / 202 passed** |
| cherry idepanel 回归 | — | **25 文件 / 269 passed** |
| typecheck 模块8（tsc） | 1 error→修 | **EXIT 0** |
| typecheck cherry node（tsgo） | 7 errors（dist 未重建预期态）→ 重建 | **EXIT 0** |

- 消融（区分力证明，突变红/还原绿/SHA 逐字节）：schema 约束（'' 与 123 摘约束即放行）· 聚合器守卫（1 failed 恰为目标例）· store 语义（3 failed 恰为世代/环/淘汰）。

## 四、dist 状态

- 重建 EXIT 0（index.js 484.16 kB）；**25 件**（24 + `IdeTerminalTabs.d.ts`；`probeDual.d.ts` 探针泄漏已按 probePureJsx 纪律排除）；19/25 逐字节不变，6 差分精确匹配预期；清单 = `dist_sha256_after_rebuild.json`。

## 五、旧语义退役与兼容桶登记

1. `foldTerminalFrames`（(session_id, command) 聚合）生产退役（保留导出兼容 cherry renderer skip 用例 import）。
2. `TERMINAL_MAX=1000` 退役；配额 200/桶 × 50 桶；seen-set 上限 10k。
3. 「未标注」兼容桶（无 invocation_id 旧帧）；孤儿帧丢弃语义；全运行中超限例外——均登记（变更档 §5.5）。

## 六、异常登记

① probeDual 探针泄漏 dist（首轮重建暴露）→ dts 排除面修正（24→25 非 26）；② @ts-expect-error 位点（tsgo 报错在属性行）修正；③ issue_id 撞号惯例（取 -07 避让）；④ cherry renderer-browser 未复跑（零影响面，登记）；⑤ i18n translate/* 待 sync（登记）。

## 七、R2 就绪登记

本批落地后，「向会话注入 bash print → 对应 tab 出现且 stdout 正文可见」即可演示（obs⑩ Fix-1 已落）——本批未执行活测（环境纪律：禁重启/CDP 不用），归 R2 演示窗口。

## 八、证据索引（test_reports/f21/b1/）

`presnap_sha256.json` · `post_snapshot_sha256.json` · `dist_sha256_after_rebuild.json` · `baseline_module8_full.txt` · `red_{contract,aggregator,module8}.txt` · `green_{contract,aggregator,module8}.txt` · `typecheck_{module8,cherry_node}.txt` · `regression_cherry_idepanel.txt` · `dist_build.txt` · `ablation_{schema,aggregator_guard,aggregator_restored,store_semantics,store_restored}.txt`
