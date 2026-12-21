# F21 R17 probe lane 报告 —— 4 个探针工具 u.split 缺陷修复（隔离夹具 + 机械活测）

> **lane**：R17 批修复 lane probe（4 探针工具修复 + 夹具 + 机械活测配套）
> **时间**：2026-10-11 23:26 ~ 23:36｜**人类批语**（语义保真）：「探针工具修，批准。要有合理的夹具与机械活测手法配套」
> **结论**：**修复完成，双跑制全绿** —— 同装置 RED（修前快照）4/4 复现 `undefined is not an object (evaluating 'u.split')`；GREEN（修复版）4/4 `completed` 且输出含专有标记；Node 级 handler 直调红绿对照 + 判据负对照全部通过。

---

## 0. 摘要

| 项 | 结果 |
|---|---|
| 根因 | 4 工具 `execute()` 返回 `{ok:true, echo:args}`（无 `output` 字段）→ `registry.ts:150` 取 `result.output` = `undefined` → `truncate.ts:90` `text.split("\n")` 崩溃（`u.split`） |
| 修复 | 4 文件 `execute()` 改返回 JSON 字符串（含专有 marker/pid/ts），保持探测语义；不改核源码、不触共享面 |
| Node 直调 | 快照（修前）4/4 复现崩溃链；部署（修后）4/4 `split_ok + marker`；green 判据施于 red 全部被否（判据有区分力） |
| 机械活测 RED | 隔离核（4610）· 4/4 error 且错误串逐字 = `u.split`；器械自检 4 项全真；verdict=PASS；46.9s |
| 机械活测 GREEN | 隔离核（4610）· 4/4 completed 且 marker 命中、0 处 u.split；器械自检 4 项全真；verdict=PASS；43.1s |
| 隔离纪律 | 全局共享核 DB（opencode-dev.db）前后 mtime 一致（未触碰）；自起 PID 精确清理、端口释放；无窗 |
| 生效条件 | 核工具**启动时加载**（registry 扫描 + import）⇒ 对任何后续启动的核生效；**共享核（4096）由收口批统一重启时生效**（本批未重启共享核） |

---

## 1. 根因（三处证据链，含行号）

```
[工具写法]  probe_*.ts execute() 返回 { ok: true, echo: args }        ← 契约违约：无 output 字段
     ↓
[消费 1]    opencode/packages/opencode/src/tool/registry.ts:149-150
            const result = yield* Effect.promise(() => def.execute(args, pluginCtx))
            const output = typeof result === "string" ? result : result.output   ← output = undefined
     ↓
[消费 2]    opencode/packages/opencode/src/tool/truncate.ts:90
            const lines = text.split("\n")          ← undefined.split ⇒ TypeError
```

- 契约正本：`opencode/packages/plugin/src/tool.ts:36-43` —— `ToolResult = string | { title?, output: string, ... }`。
- 对照样板：`governance_submit.ts:107-137` / `governance_query.ts:42-81` 返回 `JSON.stringify(...)`（字符串）→ 同路径成功。
- R16 前置证据：n3 §5.2 四探针 100% 恒错（2~3ms）；n2 全库 err=2/2/2/2、0 成功样本。

## 2. 修复（4 文件）

均保持：`description` 原文、`args: {}`、`probe_log*` 的模块顶层加载探针 log；`execute()` 改返回 JSON 字符串：

```json
{"probe":"<NAME>","marker":"<NAME>-OK","ok":true,"echo":{...},"pid":<pid>,"ts":<ms>}
```

| # | 文件 | marker | SHA256（修前→修后） |
|---|------|--------|---------------------|
| 1 | `C:\Users\jopsa\.config\opencode\tool\probe_log.ts` | `PROBE-LOG-GLOBAL-OK` | `713CD4DA…` → `EB34C922…` |
| 2 | `C:\Users\jopsa\.config\opencode\tool\test_tool_probe.ts` | `TEST_TOOL_PROBE-OK` | `CB90D200…` → `FE1FD27D…` |
| 3 | `D:\eureka_agent\.opencode\tool\probe_log_proj.ts` | `PROBE-LOG-PROJ-OK` | `1B212E9A…` → `399AE321…` |
| 4 | `D:\eureka_agent\.opencode\tool\proj_tool_probe.ts` | `PROJ_TOOL_PROBE-OK` | `F413AF2F…` → `0AC8CFF2…` |

- 修前快照：`orig_snapshots/`（SHA256 = `hashes_before.json`）；修后 = `hashes_after.json`。
- 变更档：`.trae/documents/20261011_模块0_R17探针工具修复.md`（rules-6）。
- 核源码零改动（否决了「truncate 容错 undefined」替代方案——触基线红线且掩盖工具违约）。

## 3. 夹具（隔离临时核）

| 件 | 落点/值 |
|---|---|
| 核二进制 | `D:\eureka_agent\opencode\packages\opencode\dist\opencode-windows-x64\bin\opencode.exe`（`0.0.0-dev-202609241655`，**与部署同源**） |
| 端口 | **4610**（非端口谱；避开 vite 5173+/cdp 9333+/api 23333+/核 4096/桥 8770/SI +20000） |
| XDG 四根 | `<iso>/xdg-data|xdg-cache|xdg-config|xdg-state`（`isolated/<phase>/`；数据/配置隔离） |
| 隔离配置 | `xdg-config/opencode/opencode.json`（最小核配置：provider `Cherry-deepseek` + model，提取自真实全局配置）；`tool/` = 2 个全局探针工具副本 |
| 影子工程 | `C:\Users\jopsa\AppData\Local\Temp\opencode\r17_probe\<phase>\shadowproj`（cwd；`.opencode/tool/` = 2 个工程探针工具副本） |
| preseed | 两处 config dir 均预置 `node_modules/@opencode-ai/plugin` + package.json/lock（镜像 cherry `preseedKernelPluginDeps`）——防核启动后台 `Npm.install` 触网/慢启动 |
| env | 四 XDG + `OPENCODE_EXPERIMENTAL_BACKGROUND_SUBAGENTS=true` + `OPENCODE_DISABLE_AUTOUPDATE=true` |
| 无窗 | `creationflags=0x08000000`（subprocess Popen） |
| 超时 | 脚本总 deadline 285s；boot ≤90s；单轮 ≤150s（实测全程 ~44-47s，§4.16 ≤5min ✓） |

> **夹具陷阱（实测发现，attempt1 保真留档）**：影子工程最初放 `isolated/<phase>/shadowproj` → **`.opencode` 上溯扫描穿透**——非 git 目录的 project `worktree` 解析为 `"/"`（`project.ts:217`），`up()` 走到 `D:\eureka_agent\.opencode` 并把**真实固定版**工程探针并入（同 id 后位覆盖），red 工程侧 2 探针被误判绿（原件见 `attempt1_red_walkup/`，含 4 支完整现场）。**修法：影子工程移入 temp 域**（全链无 `.opencode`）→ red 4/4 复现达标。**工艺候选**（建议经 §4.13 spec §11.3 通道送 craft 评审后入册族手册）：临时核夹具的影子工程落点纪律。

## 4. Node 级 handler 直调（复刻 registry+truncate 消费链）

`python s2_node_handler_check.py` → `node_check.json`：

| 组 | 结果 |
|---|---|
| snapshot_red（修前快照 4 件） | 4/4 `result_kind=object, output_type=undefined, split_ok=False`（崩溃链复现） |
| deployed_green（真实部署 4 件） | 4/4 `split_ok=True, output_has_marker=True` |
| 负对照（green 判据施于 red） | 4/4 被否 ⇒ 判据非恒真 |

## 5. 机械活测（§4.13：建会话 → 提示词注入 → 逐环机判）

同装置（同二进制/同夹具结构/同提示词）：`"请严格依次调用以下 4 个探针工具…probe_log / test_tool_probe / probe_log_proj / proj_tool_probe…"`

| 环 | RED（修前快照） | GREEN（修复版） |
|---|---|---|
| 会话 | `ses_ed466ae00ffe539iasty7fNyRF` | `ses_ed465b860ffezBMeiAYac6nB57` |
| 注入（prompt_async） | 204, 后 24.8s 回合完成 | 204, 后 26.7s 回合完成 |
| tool part ×4 | 4/4 出现 | 4/4 出现 |
| status | **4/4 `error`** | **4/4 `completed`** |
| 错误/输出 | 逐字 = `undefined is not an object (evaluating 'u.split')`（dur 3~55ms） | marker 逐命中：`PROBE-LOG-GLOBAL-OK` / `TEST_TOOL_PROBE-OK` / `PROBE-LOG-PROJ-OK` / `PROJ_TOOL_PROBE-OK`；**0 处 u.split** |
| verdict | **PASS（红侧预期达成）** | **PASS** |

**器械自检（两跑均全真）**：① 模块加载发生性 = kernel stdout 出现 `[PROBE-LOG-GLOBAL] / [PROBE-LOG-PROJ] tool module loaded pid=<核PID>`（import 确实发生）；② 注入发生性 = user part 落库（`prt_*`）+ session DB hits=1；③ 调用命中数 = 4（>0）；④ 端口 owner = 自起核 PID（red 6272 / green 15296）；⑤ 判据区分力 = 同判据体系 red/green 反向判决 + Node 负对照。

**红先证两跑制**：RED（反事实侧）证明缺陷可复现（错误串与生产逐字一致）；GREEN（正向断言）证明修复达标；两侧同装置、仅 4 文件内容变量。

## 6. 隔离与清理（§4.15 / §4.16）

- 共享核 DB `opencode-dev.db` mtime 前后**一致**（未触碰）；`opencode.db` 等仅记录（宿主会话自身正常写入，与本装置无关——`global_db_note`）。
- 自起 3 个核进程（10080 / 6272 / 15296）**全部精确 terminate、无 taskkill 升级**；端口 4610 每轮释放确认 free；未杀任何他路进程。
- 未启动/未触碰共享 dev、共享核、共享桥；全部装置无窗；每跑 ≤5min。

## 7. 生效条件（任务点 4）

核自定义工具**在核启动时加载**（`registry.ts:178-192`：InstanceState 初始化扫描配置目录 `{tool,tools}/*.{js,ts}` + 动态 import）⇒：

1. **任何后续启动的核**自动拿到修复版（隔离核 4610 已实证）；
2. **共享核（4096）现仍在跑旧内存态**——由**收口批统一重启**时生效（本批遵守 §4.15 不单方重启共享面）。

## 8. 复跑命令（固化）

```powershell
cd D:\eureka_agent\test_reports\f21\r17\probe
python s1_fixture.py red        # 基于 orig_snapshots 重建 red 隔离树（含 temp 影子工程）
python s1_fixture.py green      # 基于部署（修复版）重建 green 隔离树
python s2_node_handler_check.py # Node 级红绿对照 + 负对照（预期 OVERALL: PASS）
python s3_run_live.py red       # 预期 verdict=PASS（4/4 u.split error）
python s3_run_live.py green     # 预期 verdict=PASS（4/4 completed + marker）
```

## 9. 证据清单

| 件 | 路径 |
|---|---|
| 修前快照 ×4 + 哈希 | `probe/orig_snapshots/` · `hashes_before.json` · `hashes_after.json` |
| Node 直调 | `probe/node_check.json` · `scripts/node_harness.mjs` |
| RED 活测 | `probe/isolated/red/out/{live_result_red.json, live_red_log.txt, kernel_stdout.log, fixture.json}` |
| GREEN 活测 | `probe/isolated/green/out/{live_result_green.json, live_green_log.txt, kernel_stdout.log, fixture.json}` |
| 夹具陷阱现场（attempt1） | `probe/attempt1_red_walkup/`（walk-up 微红实证，保真留档） |
| 影子工程记录副本 | `probe/isolated/<phase>/shadowproj_record/` |
| 驱动脚本 | `probe/s1_fixture.py` · `s2_node_handler_check.py` · `s3_run_live.py` |

## 10. 未闭合 / 备注

- 共享核（4096）内旧工具仍在内存——**收口批重启后生效**（显式登记）。
- attempt1 的 walk-up 夹具陷阱 → **工艺候选**待 craft 评审（族手册 §B 增补线，经 §4.13 spec §11.3 通道）。
- 本批不含 GN-004 独立审查（lane 交付物；按 F21 收口流程统一过）。
