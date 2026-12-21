---
timestamp: "2026-10-08 01:30:00"
issue_id: "模块8-20261008-01"
status: "已完成"
related_files:
  - "d:/eureka_agent/cherry-studio-v1.9/src/main/services/idepanel/sessionBaseline.ts"
  - "d:/eureka_agent/cherry-studio-v1.9/src/main/services/idepanel/__tests__/sessionBaseline.test.ts"
  - "d:/eureka_agent/cherry-studio-v1.9/src/main/services/idepanel/__tests__/idePanelIpc.test.ts"
  - "d:/eureka_agent/modules/模块8_IDE协同面/src/IdePanel.tsx"
  - "d:/eureka_agent/modules/模块8_IDE协同面/src/IdeTraceTimeline.tsx"
  - "d:/eureka_agent/modules/模块8_IDE协同面/src/idePanelStore.ts"
  - "d:/eureka_agent/modules/模块8_IDE协同面/src/__tests__/w4SessionDiffPreview.test.tsx"
  - "d:/eureka_agent/modules/模块8_IDE协同面/src/__tests__/w4FollowFocus.test.tsx"
affected_modules: ["模块8", "cherry-main", "cherry-renderer"]
---

# F21 R10 W4：会话改动 diff 修复 + FollowSelect 语义审计（#3/#4）

> R10 立案：`.trae/documents/20261008_模块0_F21五轮不通过问题登记与R10策略.md` §1.1 #3/#4。纪律承 R9：双通道、红先证两跑、器械自检、不扰 live、s0401、subprocess 旗标。

## 第一章：问题分析

### 1.1 人类反馈（原话要点）

- **#3**：「会话改动功能完全失败，完全没有任何的 diff 的效果，逻辑也无法从 ui 中分辨到底是怎么回事。按我理解应该是，要么是现在当前会话最后一次改动的 diff 文件展示 diff，要么是编辑区和资源树现在立刻选着的文件的对上一次 diff 来展示。现在点了一点反应没有。那个会话改动的 x 也是点了半天不给反应，才消失的」。
- **#4**：「会话改动按钮左边那个下拉标签是干什么用的？我不断地随便选东西，没发现这个东西发挥什么作用」。

### 1.2 隔离实例复现（dev-160，vite 5333 / cdp 9493；RED 取证 2026-10-08 01:24）

探针：`test_reports/f21/r10/w4_diff/probes/w4_live_probe.py` + `w4_raw_sessiondiff.py`；建议基线克隆自 dev-100 人类真实会话清单（源 SHA256 = `6D7EED6886EF9580DA82A4DAD1621BBB76B6483DDACB79F885E7F58D6B3EBD21`，仅替换 sessionId）。

| 证据 | 数字 |
|---|---|
| 原始 `sessionDiff` IPC（renderer 直调） | **10648 ms**，`changed.length = 1`，唯一条目 = `d:/eureka_agent/.eureka/sessions.index.jsonl`（噪声） |
| UI 点击「会话改动」→ 清单出现 | **5.4 s** |
| 探针真实改动文件 `sandbox/w4_probe_note.md` 是否入清单 | **否**（人类同构：其会话改动 `sandbox/eureka_probe_note.md` 亦不可见） |
| 点击清单条目效果 | 仅打开当前版本（`editorPath` 变化），`ide-panel-diff` 视图 = 0（**从不显示 diff 内容**） |
| FollowSelect 当前值 | `filesystem · d:/eureka_`（文件系统伪会话） |
| 时间线 follow 高亮 | 100/100 条目 `data-follow=true`（全部同 session_id，高亮零区分力） |
| FollowTag | 「跟随 d:/eureka_ag」（路径而非会话） |

### 1.3 根因定位

1. **基线枚举盲区（#3 主根因）**：`captureBaseline`/`sessionDiff` 走 `walkFiles`（深度优先 + `BASELINE_MAX_FILES=2000` 上限）。会话 root = `d:/eureka_agent` 全仓，枚举顺序先进入 `.eureka-self-iteration`（自迭代实例 userData，含 Code Cache 等海量文件，1909/2000 名额被其吞掉）⇒ 会话真实改动（`sandbox/`、`.trae/`）全在覆盖范围之外；且该区域文件持续自变（Cache/DB/log），清单里只剩噪声。**人类人类实测同构**（dev-100 `session_1791390082301_a9nzb9o40` 基线 2000 条截断于 `.eureka-self-iteration`）。
2. **无内容级 diff 通道（#3 结构根因）**：E18 基线清单只存 `{path, mtimeMs, size, hash}`（指纹），不存内容；`SessionDiffResponse` 契约（`additionalProperties:false`）无内容字段 ⇒ 点击条目只能打开当前版本，**物理上无法显示内容 diff**。本批在**不改 public/ 契约**约束下：基线捕获时对 ≤256KB 文本文件写内容快照（本仓内部存储格式，非契约面），`baselineId` 升级为「基线工件回指键（快照根绝对路径）」；渲染层经既有 `readFile` 通道读取快照做内容级 diff。
3. **扫描慢（#3「x 点了半天才反应」的助推）**：`sessionDiff` 对每个文件**无条件读全文算 MD5**（复现窗口实测 10.6s，主进程被占 ⇒ IPC 迟滞）。改为「stat 未变则短路复用基线指纹，stat 变才读+hash 复核」。
4. **FollowSelect 语义空转（#4）**：`followSessionId` 唯一消费点 = 时间线 `data-follow` 高亮 + FollowTag；默认链「选定 > main > 最早」在 fs 伪会话先入场时选中 `filesystem` 伪会话（值=路径）；且高亮在同 session_id 全量条目下零区分。→ 补：tooltip 说明 + 显式选择即**过滤时间线**（可观察效果）+ 伪会话从选项/默认链剔除 + FollowTag 语义化。

## 第二章：修复方案

### 2.1 Main（`sessionBaseline.ts`）

- **walk 升级**：DFS → **BFS**（FIFO 队列，同 2000 上限）——深度 1 全面覆盖 + 深度 2 部分覆盖（实测 sandbox/.trae 目标文件均入前 2000）；新增**基线专跳过集**：`BASELINE_SKIP_DIRS = {.eureka-self-iteration, .dbg, .eureka}` + 相对前缀 `test_reports/instances`（实例运行数据/调试日志/会话索引——持续自变且非工作区内容）；原 `TREE_IGNORED_DIRS` 语义不变。
- **内容快照**（内部存储，不触契约）：捕获时对「有 hash（≤2MB）且 ≤256KB 且无 NUL」文件写副本至 `<baselinesDir>/<sessionId>.snap/<mirror(path)>`（mirror = `toPosix(path).replaceAll(':', '')`）；预算上限 32MB/会话，超限静默不写（渲染层回退提示）。幂等语义保持（二次捕获不覆盖）。
- **`baselineId` 语义升级**：新基线 = 快照根绝对路径（`.../<sessionId>.snap`，'/' 分隔）；存量基线（`baselineId` 无分隔符）= 无快照 → 渲染层渲染「基线内容未捕获」回退。schema 面零变更（string 域）。
- **diff 扫描 stat-first**：新增 `fingerprintForDiff`——stat 与基线 mtime+size 全等 → 直接复用基线 hash（零读盘）；否则读+hash 复核（保持「touch 同内容不计 modified」与「等大小内容变更可检出」语义）。
- **旧基线兼容**：清单读入路径不变；旧清单 diff 行为不变（渲染层仅少内容级 diff）。

### 2.2 Renderer（模块8）

- `IdePanel.tsx`：
  - 清单条目点击 → `handleDiffEntry`：`added` = 空 → 当前内容；`modified`/`deleted` = 快照内容 ↔ 当前/空；经既有 `MemoDiffPanel`（Monaco DiffEditor）显示**内容级 diff**；同步打开当前版本供编辑器/资源树联动；快照缺失（旧基线/超预算/二进制）→ 显式提示 + 回退打开当前版本（不假 diff）。
  - `changed.length === 0` → 清单内联空态 + toast（「未检测到改动」）。
  - 清单 × 关闭同时清 diff 预览；× 改 `<button>` 语义（可达性）。
- `IdeTraceTimeline.tsx`：新增 `focusSessionId` 属性——显式选择跟随会话时**过滤**为该会话事件；过滤后为空显示提示行；未选择（自动）= 全量（现状语义）。
- `idePanelStore.ts`：默认跟随链剔除 `filesystem` 伪会话（`main` > 非 fs 最早 > 兜底）。
- FollowSelect：antd `Tooltip` 说明（「跟随会话：时间线仅显示该会话事件；清除 = 自动跟随主线程」）；选项剔除 fs 伪会话。
- i18n：新文案走 `t(key, fallback)` 内联兜底（不新增 locale 键，控制爆炸半径）。

### 2.3 明确不做（残余登记）

- 契约面（`public/schema/ide_panel`）零改动；`SessionDiffResponse` 内容字段若需正式化，须走 s0601 + 人类授权（本批以 `baselineId` 回指 + 既有 readFile 通道实现，已登记呈 GN-004 复核）。
- 基线/快照清理策略（会话删除后快照回收）不在本批。

## 第三章：实现步骤

- [x] RED 取证（dev-160 隔离实例；探针 + 截图 + raw IPC 计时）
- [x] 通道 A：新增主进程测试（BFS 覆盖 / 跳过集 / 快照 / stat-first / baselineId）——先跑红（3 failed，见 `red/red_main_sessionBaseline.txt`）
- [x] 通道 A：新增模块8测试（diff 预览链 / follow 过滤）——先跑红（5 failed，见 `red/red_m8_w4.txt`）
- [x] Main 实现（sessionBaseline.ts）
- [x] Renderer 实现（IdePanel / IdeTraceTimeline / idePanelStore）
- [x] 通道 A 全绿 + 回归（cherry main idepanel 284/284；module8 全谱 239/239；typecheck 双侧 0）
- [x] dist 重建 + dev-160 重启（仅本实例树）→ 通道 B GREEN 复验（清单含真实改动 / 点击出内容 diff / follow tooltip 与下拉过滤 / × 关闭）
- [x] 结果回填 + 证据清单落盘（`post_SHA256.txt`；实例已清理）

## 第四章：预期效果（结果回填 2026-10-08 01:44）

**RED（改前，dev-160 隔离实例）→ GREEN（改后，同实例重启）对照**：

| 判据 | RED | GREEN |
|---|---|---|
| raw `sessionDiff` IPC 耗时 | **10648 ms** | **4 ms** |
| 清单内容 | 1 条噪声（`.eureka/sessions.index.jsonl`；真实改动缺席） | 2 条 = 夹具真实改动（added.md / modify.md），零噪声 |
| UI 清单出现耗时 | 5.4 s | **0.9 s** |
| 点击条目 | 仅打开文件（`ide-panel-diff`=0，无 diff） | **`ide-panel-diff`=1**：modify.md 显示 `V1-line → V2-line-a/V2-line-b`；added.md 显示空基线 → 两行全绿新增（截图 `itemclick_0137*.png`） |
| × 关闭 | 探针器械缺陷（误点标题）；修复探针后 **1.88 s 内清单+预览关闭** | 同左（探针修正后） |
| FollowSelect tooltip | 无 | 活体命中：「跟随会话：时间线仅显示该会话的事件；清除 = 自动跟随主线程」 |
| FollowSelect 下拉 | 含 `filesystem · d:/...` 伪会话（值=路径） | 下拉打开正常、**选项集 0**（fs 伪会话被过滤；本实例无真实会话——见残余③） |

**通道 A 数字**：主进程 `sessionBaseline.test.ts` 13/13（改前 RED 3 failed→GREEN；其中 2 个旧断言按「baselineId 语义升级」更新）；模块8 `w4SessionDiffPreview` 4/4 + `w4FollowFocus` 4/4（改前 RED 5 failed）；回归：cherry main idepanel 目录 **284/284**（26 文件；含 1 处旧断言按语义升级更新后由 283→284）、模块8 全谱 **239/239**（30 文件）、typecheck module8 rc=0 / cherry tsgo(node) rc=0。0 条目内联空态测试补做**变异红证**（禁用提示块 → 该测试恰红 `expected null not to be null`，见 `red/red_m8_empty_hint_mutation.txt`）→ 还原后绿。

**回滚方案**：本档 + `presnap/` 改前快照（SHA256 `presnap/SHA256_before.txt`；`presnap2_w3_base/` = W3 并发改动并入后的合流基线）；各文件独立 hunk 可逐一回退；dev-160 实例已弃用（落点隔离）。

## 第五章：风险、残余与并发登记

| # | 项 | 处置 |
|---|---|---|
| ① | `baselineId` 语义升级（快照根回指）——schema 域不变（string），但为**契约字段语义扩展** | 已登记呈 GN-004 复核；备选（s0601 契约扩展）受本批硬约束禁用 |
| ② | 快照磁盘占用（≤256KB/文件、32MB/会话预算） | 已实现闸门；存量基线与快照无自动清理（登记，非本批） |
| ③ | 通道 B follow「显式选择 → 时间线过滤」不可活体演示 | 环境性：dev-160 共享桥 SSE 故障（见④）使真实 agent 会话事件缺席，面板会话集仅含 fs 伪会话（过滤后为空）；过滤机制由通道 A 双用例覆盖（A/B 会话对极 + 空态提示） |
| ④ | **环境缺陷上报（#1 域线索）**：共享桥 8770（pid 27488）`/api/event` 返回 **HTTP 500 KernelTimeoutError（SSE 连接/首帧超时，~30s）**，而核 4096 `/api/event` 直连首帧 <0.1s 正常 ⇒ dev-160 首轮 invoke 失败于 `waitUntilConnected`（GES connect timeout）→ **`runBeforeFirstPrompt`（基线捕获）不曾执行**。凡 attach 该共享桥的实例（含 dev-100 后续新轮次）invoke 均会受影响 | 本批零进程操作（27488 禁触）；移交 W1/#1 归因与收口批 |
| ⑤ | 并发写共享文件（W3 并行） | `IdePanel.tsx` / `idePanelStore.ts` 改前 SHA256 对比发现 W3 在写（终端归属域）；本批仅动自有 hunk、保留其全部改动（destructure 行=双方字段合并）；合流基线 `presnap2_w3_base/`；dist 构建含双侧改动（W3 若后建仍兼容） |
| ⑥ | 证据完整性 | `red_raw_sessiondiff.json` 01:41 被 GREEN 复跑同路径覆盖，已按对话记录恢复并加 `_provenance: RECOVERED` 标注（core RED 数据另有 `probe_diff.json`/`itemclick` 佐证） |
| ⑦ | new i18n 词条未落 locale 文件 | 全部经 `t(key, fallback)` 内联兜底（既有先例）；正式 locale 键留收口批 |
