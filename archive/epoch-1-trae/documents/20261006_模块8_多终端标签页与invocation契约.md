---
timestamp: "2026-10-06 23:30:00"
issue_id: "模块8-20261006-07"
status: "已完成"
related_files:
  - "d:/eureka_agent/public/schema/ide_panel/types.schema.json"
  - "d:/eureka_agent/public/schema/CHANGELOG.md"
  - "d:/eureka_agent/modules/模块8_IDE协同面/src/types.ts"
  - "d:/eureka_agent/modules/模块8_IDE协同面/src/idePanelStore.ts"
  - "d:/eureka_agent/modules/模块8_IDE协同面/src/IdeTerminalTabs.tsx"
  - "d:/eureka_agent/modules/模块8_IDE协同面/src/IdePanel.tsx"
  - "d:/eureka_agent/modules/模块8_IDE协同面/src/idePanelContext.ts"
  - "d:/eureka_agent/modules/模块8_IDE协同面/src/index.ts"
  - "d:/eureka_agent/modules/模块8_IDE协同面/vite.config.ts"
  - "d:/eureka_agent/modules/模块8_IDE协同面/src/__tests__/b1TerminalBuckets.logic.test.ts"
  - "d:/eureka_agent/modules/模块8_IDE协同面/src/__tests__/b1TerminalTabs.test.tsx"
  - "d:/eureka_agent/cherry-studio-v1.9/src/main/services/idepanel/traceAggregator.ts"
  - "d:/eureka_agent/cherry-studio-v1.9/src/main/services/idepanel/__tests__/traceAggregator.test.ts"
  - "d:/eureka_agent/cherry-studio-v1.9/src/main/services/idepanel/__tests__/idePanelContract.test.ts"
  - "d:/eureka_agent/cherry-studio-v1.9/src/renderer/src/i18n/locales/zh-cn.json"
  - "d:/eureka_agent/cherry-studio-v1.9/src/renderer/src/i18n/locales/en-us.json"
  - "d:/eureka_agent/cherry-studio-v1.9/src/renderer/src/i18n/locales/zh-tw.json"
affected_modules: ["模块8"]
---

# F21 B1 多终端「标签页」实施 · 含 s0601 契约变更（TerminalStreamEvent + invocation_id）

> 批次：F21（IDE 工作台）· 通道 B 返工批 B1（多终端标签页方案实施）。
> 人类终裁（2026-10-06，原话保真）：「契约授权 ✓；B1 会话分组+调用级 tab ✓；**否决分屏**，改为『每个终端有最大化按钮，覆盖整个 IDE，类似编辑器全屏』」。
> 上游设计：`test_reports/f21/r1_research/research_report.md` §多终端设计 v2（B1 形态基准）+ §5.6 人类裁决点（invocation_id 契约 MINOR / 关闭策略 / 分屏第一期 / 配额 / 排期）。
> 前置技能：s0601-adapting-contract-changes（契约变更流程）→ popper-sword-coding（实施验证）→ s0401-safe-file-writing（public/ 写前闸门）。

---

## 第一章：问题分析

### 1.1 问题现象

F21 终端域两项人类反馈（2026-10-06 活测终审）：

1. **多终端语义缺位**：所有会话（main + 各治理 subagent）的 bash 帧交织进同一个 xterm；同一会话内**每次 bash 调用无法独立查看**——反复 `npm test` 时 visual 上不可区分（设计调研 §5.1）。
2. **每终端全屏诉求**：人类明确「有的人就是喜欢看终端并且是全屏看的」——需要**每个终端实例一个最大化入口**（覆盖整个 IDE 面板，类似编辑器全屏），而非区级单按钮。

R1-A 已落「终端区级折叠 + 区级最大化」（`20261006_模块8_终端区折叠与最大化.md`），本批在其之上做**实例级（调用级）多终端**。

### 1.2 契约断点（根因分析 · 三级定位）

| 层 | 位置 | invocation 级标识状态 | 结论 |
|---|---|---|---|
| 桥接（模块0） | `u0_kernel_adapter.py:1087-1092` | **在场**——`callID` 随每个 tool 事件发出 | 零改动 |
| cherry 聚合器 | `traceAggregator.ts:166` `const callID = asString(data.callID)` | **已提取**（用于 bashCommands 记忆）但 `emitTerminal` 三处帧载荷**未放入**——标识在最后一跳被丢弃 | 需透传（+1 字段 ×3 处） |
| 渲染层 | `idePanelContext.ts:88` `foldTerminalFrames` | 现有最细聚合粒度 = `${session_id}::${command}`——**同会话同命令两次调用折成一块**（注释自认） | 需替代为桶模型 |

**硬结论**：按现有契约字段，最细可聚合粒度 = (session_id, command)——**不满足人类「每次调用一个实例」的硬要求**（重跑同命令不可区分）。⇒ 必须走 s0601 契约变更：`TerminalStreamEvent` 三态帧加**可选 `invocation_id`**（语义 = 桥接 callID）。

### 1.3 影响范围

- **契约面**：`public/schema/ide_panel/types.schema.json`（三态定义 ×3 + `$comment` 版本）+ `public/schema/CHANGELOG.md`。`frames.schema.json` / `ipc.schema.json` 经 `$ref` / 非该帧面**零变更**。
- **投影面**：模块8 `src/types.ts`（`IdePanelTerminalStreamEvent`）——cherry 主进程/preload 经 `@ide-panel/governance`（dist）消费该投影，**dist 必须重建**。
- **消费者**：cherry `traceAggregator.ts`（帧生产者）；模块8 store / IdePanel / 新 IdeTerminalTabs（帧消费者）。
- **零改动面**：桥接、核、public 其余文件、cherry IPC 通道（纯透传）。

### 1.4 s0601 契约变更章

**差异摘要**：`types.schema.json` 1.0.0 → **1.1.0**（MINOR）：

- `TerminalStreamEventStart` / `TerminalStreamEventDelta` / `TerminalStreamEventEnd` 各**新增可选属性 `invocation_id`**（`type: "string"`, `minLength: 1`；语义 = bash tool call 标识 = 桥接 callID，一次调用唯一；缺省 = 旧帧/异常路径——渲染层归「未标注」兼容桶）。
- `$comment` `@version` 1.0.0 → 1.1.0（延续本 schema 族既有版本管理形态：`$comment` 头部版本 + `public/schema/CHANGELOG.md` 条目；先例 = `host_protocol.schema.json` 1.0.0→1.1.0）。
- **纯新增向后兼容**：`additionalProperties:false` 下旧帧（无该键）依然合法；旧消费端不产该键不受影响；新消费端按 optional 处理。

**影响面分级**：

| 级别 | 项 | 处置 |
|---|---|---|
| 必须同步 | ① schema 三态 + 版本注释；② CHANGELOG 条目；③ 模块8 types.ts 投影；④ dist 重建（governance.d.ts）；⑤ cherry 聚合器 emitTerminal 透传（called/chunk/exit 三态）；⑥ 契约投影测试（正例双通过 + 负例双拒绝） | 本批全做 |
| 可延后复核 | i18n 语言包（新增 1 键 `terminalUnlabeled`）；translate/*.json（自动生成物，待 i18n:sync） | 本批仅 3 个 locales 文件 |
| 已确认零影响 | 桥接 / 核 / frames.schema / ipc.schema / preload / IPC 通道 / 其余模块 | 零触碰 |

**阻断项**：无（MINOR 不阻断；旧 1.0.0 对端与 1.1.0 载荷互不破坏——新增键可选）。

**同步顺序**：改前快照 → schema+CHANGELOG → 模块8 types.ts 投影 → dist 重建 → 聚合器透传 → 测试（先红后绿）→ 全量回归 → SHA256 清单。

**回退锚点**：`test_reports/f21/b1/presnap_sha256.json`（13 源文件 + 24 dist 文件逐件 SHA256；工作区无 VCS ⇒ 此为唯一回退依据）。

**重审节点**：GN-004（主线程拉起；本批产物含核心资产 public/ 变更 + 契约投影 + 新组件）。

**s0401 闸门记录**：场景归类 = **核心资产**（`public/schema/ide_panel/` + CHANGELOG）；闸门结果 = **ALLOWED**（人类 2026-10-06 显式「契约授权」+ s0601 流程执行 + 改前 SHA256 快照 + 影响面清单 + 回退锚点；其余 public/ 零触碰）。

---

## 第二章：修复方案

### 2.1 契约变更（见 §1.4）

### 2.2 实例模型（store 分桶；设计 v2 §5.2/§5.5 + 人类配额基线）

| 维度 | 语义 |
|---|---|
| 桶键 | `session_id::invocation_id`；无 `invocation_id` 帧 → `session_id::__unlabeled__`（「未标注」兼容桶——同会话旧帧并入一桶，登记） |
| 开桶 | bash `called` 开始帧（无 chunk 且无 exit_code）自动开桶；tab 标题 = 命令截断 + 会话归属 |
| 完成态 | `exit_code` 帧 → `finished=true` + `exitCode` 记录，**不关闭**（tab 保留完成标记） |
| 手动关 | `closeTerminalBucket(key)` 移除桶；**运行中关闭后尾帧不复活**（孤儿帧——无对应开始帧的 chunk/exit——丢弃） |
| 重开世代 | 同基键桶已 finished 又收到新开始帧 → 世代新桶（键 `…::g<seq>`，seq 全局递增——重跑同命令可区分） |
| 超限淘汰 | 桶数 > 50（`TERMINAL_BUCKET_LIMIT`）→ 淘汰**最旧已完成**（seq 升序）；**运行中桶永不淘汰**；全运行中时允许超限（登记） |
| 每桶配额 | ring 200 帧（`TERMINAL_BUCKET_MAX`，尾窗）；总量上界 50×200=10k（与 SEEN_SET_MAX 同量级） |
| 旧语义退役 | `TERMINAL_MAX=1000` 全局尾窗**退役**（语义拆分至上述两常量）；`terminalFrames`（扁平视图）降级为**跨桶派生兼容视图**（r1a/R5/R6 既有断言保护；不再是独立环） |
| 派生视图 | `activeTerminalKey`（选定）→ `resolveActiveTerminalKey`：选定存在即用，否则回退**最新（seq 最大）桶**；关闭/淘汰后自动回退 |

### 2.3 UI（B1 单视图 · 会话分组 + 调用级 tab）

- **会话分组**（`IdeTerminalTabs` 新组件）：组头 = `agent · session_id.slice(0,10)`；组内调用级 tab（状态点 ●运行中/✓exit0/✗exit≠0 + 命令截断 + 序号）。
- **单 xterm**：`IdeTerminal` 接收当前桶 frames（`key=activeKey` 强制切换重挂载——replayFrames 全量重放既有机制兜底；折叠仍保挂载不卸载）。
- **每终端最大化按钮**（tab 上）：`Maximize2` 钮 → `setActiveTerminalKey(key)` + `terminalMaximized=true` + 互斥清零 `editorMaximized`；该 tab 再点（`Minimize2`）或区头钮还原 → 回到 tab 布局。**不做分屏**（人类否决）。
- **与 R1-A 协同**：折叠 = 全区收起（tab 条在折叠体内，一并隐藏，语义不变）；最大化 = tab 条保留（V2 §5.4 交点①）；`editorMaximized` 互斥复用 R1-A 清零逻辑。
- **空态**：无 bash 调用时 tab 条显示「暂无命令记录」（复用 `terminalEmpty` 键）+ IdeTerminal 既有空态覆盖。

### 2.4 渲染层分流（旧语义退役）

- `IdeTerminal` 按**桶**过滤帧（props = 桶 frames）替代现 `(session_id, command)` 聚合。
- `foldTerminalFrames`（`idePanelContext.ts:84`）**生产路径退役**——保留导出（@deprecated 标注；cherry renderer `IdePanel.test.tsx` skip 系用例仍 import，删除会破坏其导入面；登记）。
- 兼容窗口：无 `invocation_id` 的旧帧（旧回放/异常路径）→「未标注」桶。

### 2.5 替代方案与取舍

| 替代 | 否决理由 |
|---|---|
| 不加契约字段、按 (session_id, command) 折叠 | 重跑同命令不可区分——不满足人类硬要求（设计 v2 §5.1 结论） |
| 分屏网格（B3） | **人类显式否决**（2026-10-06 终裁） |
| xterm 实例按 tab 常驻（不卸载） | N 实例内存 + 挂载管理复杂度；设计 v2 §5.5 明文「tab 切换卸载重挂 → replayFrames 兜底」 |
| 自动收缩（仅保留最近 N 桶） | 人类未采（推荐基线 = 常驻 + 手动关 + 超限淘汰最旧已完成） |

### 2.6 风险评估

| 风险 | 级别 | 缓解 |
|---|---|---|
| public/ 契约变更破坏旧消费端 | 低 | 纯新增可选字段；旧帧合法；为唯一改动文件（types.schema.json） |
| `terminalFrames` 派生改动破坏 r1a/R5/R6 既有断言 | 中 | 保留状态字段 + 同序列语义（跨桶拼接保桶内序）；基线 182 全量回归钉死 |
| IdeTerminal 切换桶时增量游标错位 | 中 | `key=activeKey` 强制重挂载（replay 重新起算） |
| 未标注桶语义混淆 | 低 | 登记 + 独立 tab 标「未标注」 |
| dist 与源码漂移 | 低 | dist 重建 + 24 件 SHA256 清单复算 |

---

## 第三章：实现步骤

- [x] 步骤 0 改前快照 SHA256（13 源 + 24 dist）→ `test_reports/f21/b1/presnap_sha256.json`
- [x] 步骤 1 测试先行（RED）：契约投影测试 +5 例（+3 正 +2 负）；聚合器测试 +2 例；模块8 桶模型逻辑测试（10 例，新文件）；模块8 tab UI 测试（10 例，新文件）
- [x] 步骤 2 RED 取证：`red_contract.txt`（3 failed/63 passed）· `red_aggregator.txt`（1 failed/17 passed）· `red_module8.txt`（19 failed/183 passed——20 新例 19 红，唯一预绿 = 兼容视图用例已补红侧断言）
- [x] 步骤 3 schema 变更：三态 + `@version 1.1.0`；CHANGELOG 条目
- [x] 步骤 4 模块8 types.ts 投影 +invocation_id；i18n 3 locales +`terminalUnlabeled`
- [x] 步骤 5 store 分桶实现（类型/纯路由函数/淘汰/关闭/activeKey/分组）+ IdeTerminalTabs 组件 + IdePanel 接线
- [x] 步骤 6 聚合器透传（3 处）+ foldTerminalFrames 退役标注
- [x] 步骤 7 dist 重建 + SHA256 清单（25 件——见异常①）
- [x] 步骤 8 GREEN 取证：契约 66/66 · 聚合器 18/18 · module8 24 文件/202 · typecheck 双侧 0 · cherry idepanel 回归 25 文件/269
- [x] 步骤 9 消融（区分力）：schema 约束 / 聚合器守卫 / store 语义 三组逐个红→还原绿（SHA 逐字节核验）
- [x] 步骤 10 文档终态 + 报告

---

## 第四章：预期效果

### 4.1 验证方式（双通道）

- **通道 A（机械化）**：契约投影测试（ajv 双向断言 66 项）；聚合器透传单测；桶模型纯逻辑测试（开桶/完成/关闭/淘汰/配额/世代/兼容桶）；tab UI 组件测试（在场/分组/切换/关闭/最大化互斥/折叠协同）；module8 全量回归（24 文件/202 测试）；cherry idepanel 主进程回归（25 文件/269 全绿）；typecheck 双侧 0。
- **通道 B（MDLT）**：**本批未执行**（环境纪律：禁重启/CDP 本批不用）——就绪登记：本批落地后「向会话注入 bash print → 对应 tab 出现且 stdout 正文可见」即可演示（obs⑩ Fix-1 已落；归 R2 演示窗口）。
- **红先证**：RED 三跑（见 §3 步骤 2）+ 消融三组（见步骤 9）——两跑制 + 变因对照。

### 4.2 回滚方案

工作区无 VCS ⇒ 以 `test_reports/f21/b1/presnap_sha256.json` 为回退锚：13 源文件逐件还原 + dist 按清单还原（失败路径 = 全部还原 + 重跑基线 182 确认）。

---

## 第五章：实施记录

### 5.1 实际修改（全部经 s0401 闸门场景归类 = 核心资产/免检区；public/ 仅 types.schema.json + CHANGELOG）

| # | 文件 | 改动 | 终态 SHA256（前 16 位） |
|---|---|---|---|
| 1 | `public/schema/ide_panel/types.schema.json` | 三态帧 +`invocation_id`（string/minLength 1）+ `$comment @version 1.1.0` | `00A117009F5917D1` |
| 2 | `public/schema/CHANGELOG.md` | 2026-10-06 MINOR 条目（含改前 SHA256 与影响面） | `3C9555A02111DBCB` |
| 3 | `modules/模块8_IDE协同面/src/types.ts` | 投影 +`invocation_id?: string` + 注释 | `C12D4362ED41245E` |
| 4 | `modules/模块8_IDE协同面/src/idePanelStore.ts` | 分桶模型（常量/类型/`routeTerminalFrames`/`resolveActiveTerminalKey`/`groupTerminalBucketsBySession`/`closeTerminalBucket`/`setActiveTerminalKey`/flush 路由/兼容视图） | `73612CBD3AB6AE13` |
| 5 | `modules/模块8_IDE协同面/src/IdeTerminalTabs.tsx`（新增） | 会话分组 + 调用级 tab + 每终端最大化/关闭 + 空态 | `815B2D618F4A031D` |
| 6 | `modules/模块8_IDE协同面/src/IdePanel.tsx` | 接线（派生/回调/MemoTerminalTabs/key 重挂载/每终端最大化） | `4DBBBE816598CABE` |
| 7 | `modules/模块8_IDE协同面/src/idePanelContext.ts` | `foldTerminalFrames` 退役标注（@deprecated，保留导出） | `9557F80AD8D02A27` |
| 8 | `modules/模块8_IDE协同面/src/index.ts` | 导出接线 +`IdeTerminalTabs`/`truncateTerminalCommand` | `30F239BC76BBBE9E` |
| 9 | `modules/模块8_IDE协同面/vite.config.ts` | dts 排除面 +`probeDual.tsx`（探针口径校正，见异常①） | `60723E33574B01A0` |
| 10 | `cherry-studio-v1.9/.../traceAggregator.ts` | emitTerminal 三态透传 `invocation_id`（有条件展开——无 callID 不产空串） | `F88006F1B8F77601` |
| 11 | `cherry-studio-v1.9/.../__tests__/traceAggregator.test.ts` | +2 例（三态透传 / 无 callID 缺省守卫） | `609CEC1E8DCDFFA4` |
| 12 | `cherry-studio-v1.9/.../__tests__/idePanelContract.test.ts` | +5 例（三态正例 / 空串 / 非字符串 @ts-expect-error 双拒绝）；版本字样 1.1.0；计数 61→66 | `A531FE7B41A75BF6` |
| 13-15 | `cherry-studio-v1.9/src/renderer/src/i18n/locales/{zh-cn,en-us,zh-tw}.json` | +`terminalUnlabeled`（已标注/Unlabeled/未標註） | `4FECD2E59B39610C` / `33D7375652883908` / `4EB1129FBCB0B5F4` |
| 16 | `modules/模块8_IDE协同面/src/__tests__/b1TerminalBuckets.logic.test.ts`（新增） | 桶模型 10 例 | `57F0A719D3C61519` |
| 17 | `modules/模块8_IDE协同面/src/__tests__/b1TerminalTabs.test.tsx`（新增） | tab UI 10 例 | `B77A70E4D8C9A135` |

> 全量清单（17 文件 + dist 25 件逐件 SHA256/字节）＝ `test_reports/f21/b1/post_snapshot_sha256.json` + `dist_sha256_after_rebuild.json`；改前 = `presnap_sha256.json`。

### 5.2 红绿数字与回归

| 套件 | RED | GREEN |
|---|---|---|
| 契约投影（idePanelContract） | 3 failed / 63 passed（新 3 正例被旧 schema 以 additionalProperties 拒绝） | **66/66** |
| 聚合器（traceAggregator） | 1 failed / 17 passed（`expected undefined to be 'inv-1'`） | **18/18** |
| 模块8 全套件 | 19 failed / 183 passed（新 20 例 19 红；1 例补红侧断言后归队） | **24 文件 / 202 passed**（基线 22/182 + 新增 2 文件/20 例） |
| cherry idepanel 主进程回归 | — | **25 文件 / 269 passed** |
| typecheck 模块8（tsc） | 1 error（测试 helper cast）→ 已修 | **EXIT 0** |
| typecheck cherry node（tsgo） | 7 errors（全部为 dist 未重建的预期态 + @ts-expect-error 位点）| **EXIT 0** |

### 5.3 消融（popper-sword-coding 手法 #7 变因对照；证据三件套 = 突变跑红原文 + 还原 SHA 相等 + 还原跑绿）

| 消融 | 突变 | 预期红 | 实际 | 还原 |
|---|---|---|---|---|
| A schema 约束 | 摘除 `invocation_id` 的 type/minLength（scratch 副本） | 空串/非字符串由拒转收 | `''`→INVALID/ablated VALID；`123`→INVALID/ablated VALID；`'c1'` 两侧 VALID | scratch 文件（原位零触碰） |
| B 聚合器守卫 | 三处条件展开改无条件 `invocation_id: callID` | 无 callID 守卫用例红 | **1 failed / 17 passed**（恰为目标用例） | SHA 逐字节相等 ✓ + 复跑 **18/18** |
| C store 语义 | ring 摘除 + 世代判定摘除 + 淘汰循环禁用 | 世代/环/淘汰三例红 | **3 failed / 7 passed**（恰为三目标例） | SHA 逐字节相等 ✓ + 复跑 **10/10** |

### 5.4 dist 与 SHA256

- 重建：`dist_build.txt` EXIT 0（index.js 484.16 kB / governance.js 1.07 kB）。
- 计件：**25 件**（原 24 + `IdeTerminalTabs.d.ts`；`probeDual.d.ts` 被探针排除纪律挡回——见异常①）。
- 差分：19/25 逐字节不变；6 差分 = `idePanelContext.d.ts` / `idePanelStore.d.ts` / `index.d.ts` / `index.js` / `types.d.ts`（+ 新增 `IdeTerminalTabs.d.ts`）——改动面精确匹配预期。
- 清单：`dist_sha256_after_rebuild.json`（25 件全量）。

### 5.5 旧语义退役与兼容登记

1. **`foldTerminalFrames`（session_id, command 聚合）**：生产路径退役（@deprecated 标注 + 变更档登记）；保留导出仅为 cherry renderer `IdePanel.test.tsx` 既有 import 面（删除会破其模块链接）；**零生产调用点**。
2. **`TERMINAL_MAX=1000` 全局尾窗**：退役——语义拆分 `TERMINAL_BUCKET_MAX=200`（每桶）+ `TERMINAL_BUCKET_LIMIT=50`（桶数）；seen-set 上限改 `50×200=10k`（与聚合器 SEEN_SET_MAX 同量级）；`terminalFrames` 降级为**跨桶派生兼容视图**（r1a/R5/R6 断言保护）。
3. **「未标注」兼容桶**：无 `invocation_id`（或空串）帧入 `session_id::__unlabeled__` 桶；同会话旧帧并入一桶；完成后重开走世代键（`::g<seq>`）；tab 显式 `data-unlabeled` + 「未标注」标签（i18n 键 `terminalUnlabeled`）。
4. **孤儿帧语义**：无对应开桶的开始帧之外的 chunk/exit（手动关后尾帧/异常路径）→ 丢弃（不复活 tab）——登记为本批显式语义。
5. **桶超限例外**：全运行中 >50 时允许超限（运行中永不淘汰）——登记。

### 5.6 异常登记（非静默）

① **probeDual 探针泄漏 dist**：首轮重建发现 `probeDual.d.ts` 被 dts 收录（该文件自注「closeout_prep，勿合流」；基线 dist 24 件无此件）⇒ 按 probePureJsx 先例将 `src/probeDual.tsx` 加入 dts 排除面（vite.config.ts）——dist 计件 24→25（仅 IdeTerminalTabs 产品组件入册），探针零泄漏。
② **@ts-expect-error 位点**：tsgo 对多行对象字面量的 excess/类型错误报在**属性行**——指令须置于属性行前（初版置于声明行前 → TS2578 unused + 原错误未抑制）；已按实测位点放置。
③ **issue_id 撞号惯例**：20261006 批 模块8 既有 issue_id 存在重复（-01/-05 各两处，GN-004 已登记类元数据卫生教训）；本档取 `-07` 避让（不回改他档）。
④ **cherry renderer-browser 未复跑**：`IdePanel.test.tsx`（renderer-browser project）依赖 `foldTerminalFrames` 的 skip 系用例——本批保留导出面故零影响，未复跑（登记；如需可在收口批补跑）。
⑤ **i18n translate/\*.json 未同步**：新增键仅入 `locales/` 三文件；`translate/*` 为自动生成物待 `i18n:sync`（登记，不阻断）。

---

## 第六章：最终结果

### 6.1 验证结论

- **契约变更（s0601 MINOR）闭合**：types.schema.json 1.0.0→1.1.0（三态帧 +invocation_id）；契约投影测试 66/66（正例双通过 = TS `satisfies` 编译 + ajv；负例双拒绝 = ajv 拒绝 + TS @ts-expect-error 类型面锁定；值约束由消融 A 证明承重）。
- **B1 实施闭合（通道 A）**：桶模型 10 例 + tab UI 10 例全绿；module8 24 文件/202 全绿（基线 182 无损）；cherry idepanel 25 文件/269 全绿；typecheck 双侧 EXIT 0；dist 重建 + 25 件 SHA256。
- **红先证闭合**：三套件 RED 原文 + 三组消融（突变红/还原绿/SHA 核验）。
- **未做（按环境纪律/分工）**：通道 B 活测（R2 演示窗口）；GN-004 审查（主线程拉起）。

### 6.2 产出物清单

- 变更档：本文件；报告：`test_reports/f21/b1/report.md`。
- 证据目录 `test_reports/f21/b1/`：`presnap_sha256.json` / `post_snapshot_sha256.json` / `dist_sha256_after_rebuild.json` / `baseline_module8_full.txt` / `red_contract.txt` / `red_aggregator.txt` / `red_module8.txt` / `green_contract.txt` / `green_aggregator.txt` / `green_module8.txt` / `typecheck_module8.txt` / `typecheck_cherry_node.txt` / `regression_cherry_idepanel.txt` / `dist_build.txt` / `ablation_schema.txt` / `ablation_aggregator_guard.txt` / `ablation_aggregator_restored.txt` / `ablation_store_semantics.txt` / `ablation_store_restored.txt`。

### 6.3 未闭合项（显式）

1. R2 演示窗口（「bash print → tab 出现 + stdout 正文」端到端演示）——本批未执行，就绪登记（Fix-1 已落）。
2. GN-004 独立审查——待主线程拉起（本批含核心资产 public/ 变更 + 契约投影 + 新组件）。
3. cherry renderer-browser skip 系用例未复跑（零影响面，登记）。
4. i18n translate/* 待 `i18n:sync`（自动生成物）。
5. 桶超限全运行中例外 / 孤儿帧丢弃语义——设计登记，交由人类活测观察是否可接受。
