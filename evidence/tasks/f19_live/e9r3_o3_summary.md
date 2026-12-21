# E9R3 O3 处置证据汇总 —— 红先证补跑（红侧）与 R3 三链（绿侧）配对

> 背景：GN-004 追修二批审查观察项 **O3** —— R3 三链验证自述「红先证经任务口径豁免」（`e9r3_chain_results.md:54`），全仓未检出该豁免原文留痕。GN-004 建议：补一次最小对照跑（红侧）或如实登记豁免来源。
> 处置：**A（已执行）** —— 安全最小对照跑（红侧），零全局配置触碰；与 R3 链③（绿侧）配对成完整两跑制。
> 日期：2026-10-07 00:25~00:28（本机时间）；执行：F19 追修二批收口修正批（主线程）。

## 一、方法（安全最小对照跑）

| 项 | 红侧（本次） | 绿侧（R3 链③，既有证据） |
|---|---|---|
| 配置面 | **临时 XDG_CONFIG_HOME** = `test_reports/f19_live/e9r3_o3_tmpcfg`（内置 R3 前配置副本 = `opencode.json.bak-20261006-r3-todowrite`，SHA256 `FC9D20F2…`） | 全局配置（R3 后，SHA256 `2B61C6A4…`） |
| 探针 | `opencode run --pure --auto --dir D:\eureka_agent --format json`（L0 build → `task(general)` → 子代理 todowrite 能力探测） | 同配方（`e9r3_chain3_job.md`，nonce 20261006_183245） |
| 模型 | `deepseek-flash / Cherry-deepseek`（DB session 行实证） | 同（同配方同模型） |
| 进程纪律 | 短命 CLI（pid 35120），**自然退出**（rc=0，30.03s，stderr 空，零 kill） | 三进程均自然退出（零 kill） |
| 全局配置 | **前后 SHA256 不变** `2249DF01…`（selfcheck + dbcheck 双重复核） | —（R3 时期为改后态） |

**变因对照**：两侧探针结构相同（检查 todowrite 工具在否 → 在则调用两次 → 报告三行），唯一受控变因 = **配置状态（R3 的 6 处 `agent.<type>.permission.todowrite` 增量）**。

## 二、红侧结果（全部命中预期红）

**探针报告（L1 general 子代理原文，经 L0 逐字回报）**：

```
TODOWRITE_AVAILABLE=NO
TODOWRITE_RESULT_FIRST_CALL=tool not in toolset
TOOLS=
```

**证据链**：

| # | 证据 | 文件/值 |
|---|---|---|
| 1 | L0 会话 | `ses_eedf5a56effeurjn1FBw0kB30A`（agent=build，parent=null） |
| 2 | L1 子代理会话 | `ses_eedf54221ffe5X697A7VAJ1Jgz`（agent=general，parent=L0；task 工具 output 含 NO 三行原文） |
| 3 | 事件流 | `e9r3_o3_red.stdout.jsonl`（7 事件：step_start ×2 / tool_use(task) ×1 / text ×1 / step_finish ×2） |
| 4 | stderr | `e9r3_o3_red.stderr.log`（0 字节） |
| 5 | 进程 meta | `e9r3_o3_red.meta.json`（pid 35120 / rc=0 / 30.03s / XDG=temp） |
| 6 | 器械自检（观测动作发生性） | `e9r3_o3_selfcheck.json`：temp 下 `agent.general.permission.todowrite` **键不存在**（global 下 = `"allow"`）⇒ 临时配置真实生效；global sha 前后不变 |
| 7 | DB 复核 | `e9r3_o3_dbcheck.json`：两会话落 `opencode-dev.db`；L1 `permission` 快照 = `[question deny, plan_enter deny, plan_exit deny]`（**无 todowrite 项**——与内建 agent 级 deny 机制一致）；nonce 可检索（3 parts）；无 todowrite 工具调用 |

**归因锚（红来自目标机制而非探针缺陷）**：

- 机制锚点：`opencode/packages/opencode/src/agent/agent.ts:182-195`——内建 `general` 定义 `todowrite: "deny"`（L188），`Permission.merge(defaults, fromConfig({todowrite:"deny"}), user)`（L185-191）：**宿主 user 规则后置**；R3 前宿主无 todowrite 规则 ⇒ deny 末条胜 ⇒ 工具被摘（M2：`* deny` 才摘除工具，见 `e9r3_injection_map.md`）。
- 反事实排除：同配方同模型下，R3 后（绿侧链③）模型能检出并**成功调用两次** todowrite（DB part 双证据）⇒「NO」不是模型能力/探针写法缺陷，而是配置态差异。

## 三、绿侧对照（既有 R3 链③，原文引用）

> 来源 `e9r3_chain_results.md` §链③：`TODOWRITE_AVAILABLE=YES`；`TODOWRITE_RESULT_FIRST_CALL=[{"content":"e9r3-todowrite-probe-20261006_183245","status":"pending","priority":"medium"}]`；DB 证据① part 表 2 条 todowrite 调用（均 completed）；DB 证据② todo 表 1 行落库 completed。结论 = 通过。

## 四、结论与残留

- **O3 红先证缺口 = 已补**：红（不可用/工具不在工具集）↔ 绿（可用/两次实调）两侧均为**真实核运行 + 同模型 + 同探针 + 零全局触碰**，两跑制配对闭合；原「任务口径豁免」自述由本次实证补位（豁免来源不再需要；如实登记留痕完成）。
- 器械自检：观测动作确已发生（会话/part/nonce 精确命中；临时配置读取经 debug config 对照证实；全局配置 sha 前后不变）。
- 残留：绿侧为既有 R3 证据（本批未重跑绿侧——R3 三链证据在案且非本批修改面）；红侧仅覆盖 todowrite 一条能力（链①②的 task 能力在 R3 前配置中已为 allow（10-05 先例），不适用「R3 改前=红」口径，红侧最小对照以 R3 的承重增量 = todowrite 为准）。
- 边界：临时配置目录保留于 `test_reports/f19_live/e9r3_o3_tmpcfg/`（可复算）；`e9r3_o3_red.stdout.jsonl` 首行含 `[PROBE-LOG-PROJ]` 工具加载行（非 JSON，解析器已容错，非产品问题）。
