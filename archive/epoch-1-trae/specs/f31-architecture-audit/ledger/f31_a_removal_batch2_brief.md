# f31-A batch2 · F-01=A 继续退役 code/openclaw 残余（执行叶交付件）

> **授权**：人类裁决 **F-01 = A（继续退役 f31 残余孤儿/死映射/preload 暴露）**（EXEC-A 本轮直接执行授权）。
> **边界（已遵守）**：未触 `public/**`、`current-note.md`、`DECISION_SHEET`、`opencode/**`、共享核/桥、23333；**未跑 live**。
> **红线**：`CodeToolsService.ts` `run()`（spawn 路径）**未改**，文件**保留**；仅注销其 IPC 调用方。
> **性质**：执行记录 + 静态证据。**不宣称 f31 闭合 / CP6 闭合**。

## 〇、三段交接

| 段 | 内容 |
|---|---|
| (1) 工程过程 | 读 F-01/F-01brief → 全量 grep 清点 code/openclaw 全景 → 改前快照（22 文件 SHA256 + 副本）→ 删 6 孤儿文件 → 改 16 文件（IPC/preload/store/migrate/死映射）→ `typecheck:web` + `typecheck:node` 均 exit 0 → 静态校验 18 项全 PASS。 |
| (2) 交接状态 | **本叶动作 = 已完成（叶级）**；f31/CP6 未闭合。 |
| (3) 最终结果 | 见 §三/§四；证据 `test_reports/f31/f31a_removal_batch2/**`。 |

## 一、清点结论（code/openclaw 残余全景）

| 面 | 现状 | 处置 |
|---|---|---|
| renderer 调用 | 0（SD-1 已删入口） | — |
| `OpenClawService.ts`（974 行） | 孤儿主进程服务 | **删除** |
| `OpenClawService.test.ts` / `utils/openClawParsers.ts` | 仅服务/测试使用 | **删除** |
| `ipc.ts` `CodeTools_*`(5) / `OpenClaw_*`(12 handler) | 通道仍注册 | **注销** |
| `preload/index.ts` `codeTools` + `openclaw` 暴露 + OpenClaw 类型 | 暴露但无调用者 | **收窄（删除）** |
| `store/openclaw.ts` / `store/codeTools.ts` / `hooks/useCodeTools.ts` | 孤儿 reducer/hook | **删除** |
| `store/index.ts` 两 reducer 注册 | 引用已删 | **移除** |
| `store/migrate.ts` 133/195/197 | 引用已删 slice/类型 | **改 no-op（保留版本键）** |
| `config/sidebar.ts` / `types.SidebarIcon` / `i18n/label.ts` / `SidebarIconsManager` / `TabContainer` / `NavigateTool` / `SVGIcon` | `code_tools`/`openclaw` 死映射/死类型/死图标 | **清除** |
| `mcpServers/assistant.ts` / `urlschema/handle-navigate.ts` `ALLOWED_ROUTES` | `/code`、`/openclaw` 死路由 | **移除** |
| `IpcChannel.ts` / `.js` `CodeTools_*` + `OpenClaw_*` 枚举 | 通道枚举 | **双本同删（保持 sync test 恒等）** |
| `CodeToolsService.ts`（含 `run()`） | **永久红线** | **保留文件**；仅删调用方（IPC） |

**外部消费者**：这些 IPC 均为 renderer↔main 内部通道；`/code`、`/openclaw` 已无路由，深链 `cherrystudio://navigate/*` 的 allowlist 已移除该两路径。无外部 CLI/HTTP 消费者。

## 二、`CodeToolsService.run()` 红线评估（F-01 A 口径）

- A 口径：因不能删 `run()`，**保留文件、删调用方/注销 IPC**。本轮严格执行：`CodeToolsService.ts` 与 `__tests__/CodeToolsService.test.ts` **原样保留**，仅移除 `ipc.ts` 的 `CodeTools_*` 注册与 `preload` 暴露。
- **未解红线**（不盲删、未申请解禁）。残余 = 一个不可达的孤儿服务文件（无 IPC 入口）。

## 三、改动清单

**删除（6）**：`OpenClawService.ts`、`__tests__/OpenClawService.test.ts`、`utils/openClawParsers.ts`、`store/openclaw.ts`、`store/codeTools.ts`、`hooks/useCodeTools.ts`。

**修改（16）**：`main/index.ts`、`main/ipc.ts`、`preload/index.ts`、`mcpServers/assistant.ts`、`services/urlschema/handle-navigate.ts`、`Tab/TabContainer.tsx`、`Icons/SVGIcon.tsx`、`DisplaySettings/SidebarIconsManager.tsx`、`MessageAgentTools/NavigateTool.tsx`、`config/sidebar.ts`、`types/index.ts`、`i18n/label.ts`、`store/index.ts`、`store/migrate.ts`、`packages/shared/IpcChannel.ts`、`packages/shared/IpcChannel.js`。

**快照**：`test_reports/f31/f31a_removal_batch2/snapshots_20261109/SHA256_MANIFEST.json`（22 项改前副本 + 哈希）。

## 四、验证（静态；未跑 live）

| 检查 | 结果 | 证据 |
|---|---|---|
| `typecheck:web` | **exit 0** | `verify/summary.json.typecheck` |
| `typecheck:node` | **exit 0** | 同上 |
| 6 删除文件不存在 | PASS | `verify/checks.txt` |
| `CodeToolsService.run`/导出仍在（红线完好） | PASS | 同上 |
| 移除的 IPC 成员 0 残留（src+packages） | PASS | 同上 |
| `IpcChannel.ts/.js` 双向键恒等 + EurekaApplyTier | PASS | 同上 |
| renderer 无 dangling wiring（store/hook/icon/code_tools/route） | PASS | 同上 |
| ALLOWED_ROUTES 无 `/code`、`/openclaw` | PASS | 同上 |

- 汇总：`test_reports/f31/f31a_removal_batch2/verify/summary.json`（`all_ok=true`，18/18）。
- **F40 正式证据**：`test_reports/f31/f31a_removal_batch2/f40_verify_f01_rss1536/**`（run `20261108T163048Z_8776`，PASS）。
  - 口径：`typecheck:web/node`（tsgo）进程树 RSS 超默认 1024MB；按 §4.13「重载测试运行器例外」以
    `--rss-limit-mb 1536 --approval-ref EXEC-A-F01-static-20261109` 复跑。先前 `STALL`（已补 heartbeat）/
    `BLOCKED(resource)` 两次均为器械/资源口径，非产品红，证据目录保留。
- **未跑 live / electron-vite 全量 build**：UI 面静态删除，无行为链；不启动 dev/实例，不碰核/桥。

## 五、接受为残余（显式，非沉默）

1. `CodeToolsService.ts` 文件本体（含 `run()`）——永久红线，仅保留无入口。
2. 两处**注释**仍提 `OpenClawService`（`apiServer/routes/knowledge/handlers.ts`、`apiServer/services/chat-completion.ts`）——非 imports/types，属描述性注释，本轮不清（避免无谓扩散写面）。
3. `packages/shared/config/types.ts` 的 `// OpenClaw IPC Types` 小节标题（其下 `OperationResult` 为通用类型仍被多处使用）。
4. i18n locale 中可能残留 `openclaw.*` 字符串（未删，避免动他支线 key / i18n 检查；label 映射已清）。
5. `store/migrate.ts` 133/195/197 已改 no-op（保留版本键，维持 redux-persist 迁移序列）。

## 六、不宣称

- **不宣称** f31 闭合 / CP6 闭合 / P1 67 项整体闭合。
- 不宣称已跑 live / 全量构建；仅登记静态 typecheck + 结构校验结果。
- 残余 R1（`CodeToolsService`）**未删除**；接受 ≠ 闭合。

## 七、回退

- 从 `test_reports/f31/f31a_removal_batch2/snapshots_20261109/` 按原相对路径复制回 `cherry-studio-v1.9/`；删除文件与目录按快照重建。
- 回退后 `typecheck:web` / `typecheck:node` 应回改前基线。

## 八、wall

静态编辑 + 两次 typecheck + 一次结构校验脚本；无 live/dev/核/桥/浏览器；无长轮询装置；单轮均远低于 5min。
