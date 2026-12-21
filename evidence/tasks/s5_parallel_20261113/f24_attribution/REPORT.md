# E2 · f24 B-07b 2 FAIL / 4 BLOCKED 独立盲复算归因（S5-PARALLEL，2026-11-13）

> **性质**：执行级证据 + 归因材料。**不宣称** B-07b / f24 / 任何检查点闭合；不改 `C-f24-3` 三值；不代签收。
> **写面**：仅 `test_reports/s5_parallel_20261113/f24_attribution/**`。未写 `modules/**`、`public/**`、`.trae/specs/**`、`note.md`、`current-note.md`、`.eureka/**`、rules、F34/`r12_equiv3`/`_freeze`。
> **纪律**：骨架 `popper-sword` + 域 `popper-sword-coding` + `G0` 已加载；所有可执行复算经 `test_reports/_harness/test_entry_adapter.py`；代码级时间墙 case 120s / whole 120s / step 30s / stall 30s / RSS 1024MB / avail 6144MB。

---

## 一、结论总表（6 条）

| id | 上游四值 | 独立四值 | 归因分类 | 产品红 | 一句话 |
|---|---|---|---|---|---|
| case20 | FAIL | FAIL（脚本 aggregate） | **D-T1 + D-T2** | ❌ | 复算脚本 matrix 键按轮次文本聚合 → `len(matrix)>=6` 结构性不可满足；判据级复算独立 **5/5 PASS**；9 轮 UI 注入丢失属器械层 |
| CS-15 | FAIL | FAIL（8P/8F） | **D-T5** | ❌ | 8 个失败全部是测试自建 fake host 缺 `_reject_if_madoka_off`，产品 handler 已定义并调用该接口 |
| OB-31 | BLOCKED | BLOCKED(src_drift) | **D-T5** | ❌ | 行号漂移 + **原缺陷已被 E25/E49 修复** → 登记过期，应改判/重锚，不是待修产品缺陷 |
| OB-32 | BLOCKED | BLOCKED | **D-T5** | ❌ | 行号漂移 + **原缺陷已被 E26 修复**（sessionId prop / 按会话过滤 / per-session level） |
| OB-33 | BLOCKED | BLOCKED | **D-T5 + D-T1** | ❌ | 行号漂移 + **工具层缺陷已被 E27/E30 修复**（仓内工具 enum 已含 advisory）；判据仍指向已删除的仓外文件 |
| CS-14 | BLOCKED | BLOCKED | **D-T4** | ❌ | 默认 1024MB 门下 child RSS 实测 **1106.527MB** → `BLOCKED(resource_rss_high)`；未放宽、未写 PASS/FAIL |

**汇总**：产品红 **0/6**。四值 = FAIL 2 / BLOCKED 4。归因 = D-T1×2、D-T2×1、D-T4×1、D-T5×4（一条可多类）。

---

## 二、方法与盲复算协议

1. **先读原始证据**：31 条台账 JSON、`exec_shard_*`、`gen_*.py`、被测源码/fixture、case20 案卷 JSON、pytest 日志。
2. **独立重导出**：自写只读脚本 `rederive_case20.py` / `judge_probes.py` / `rederive_guard.py`，经 F40 适配器执行；结论先写入 `blind_rederive.json`。
3. **后读上游**：`RUN_REPORT.md` 结论段与 `three_value_exec.json` 在 `blind_rederive.json` 写完后才逐条比对，差异入 `compare_upstream.json`。

**协议偏差（诚实登记）**：`three_value_exec.json` 因在「必读 3」清单中，早于盲复算被打开；`RUN_REPORT.md` 结论段未提前读。独立结论均由原始产物重算，未抄上游文本；差异处以本叶证据为准。

**红先证（两跑制）**：6 对 RED/GREEN 全部经适配器执行，RED 侧均触发 `AssertionError`（`FAIL/nonzero_exit:1`），GREEN 侧 `PASS`，见 `redfirst.json` 与 `f40_redfirst/**`。

**写面证明**：`rederive_guard.py` 对 case20 案卷目录做执行前后 `(size, mtime_ns)` 快照，输出 `outside_writes=[]`（`f40_guard/case20-guard/stdout.log`）；`recalc_out` 未由本叶重跑（上游已重定向且本叶只读复核）。

---

## 三、逐条：现象 → 独立复算 → 归因 → 产品红 → 处置

### 3.1 `case20` — D-T1（复算 oracle）+ D-T2（UI 注入丢失）

**现象**：`f13_b4_case20_recalc.py` 自身 aggregate verdict = 失败；上游记 FAIL，`product_red=false`，判据级 5/5 过。

**独立复算**（`rederive_case20.py facts`，经 F40）：
- 案卷 `case20_threetype` 共 **16 轮**：有效 **7**、无效 **9**。
- **原脚本 matrix 恒 5 键**：`direct:contract` / `direct:anchor` / `direct:GN-004` / `prompt:prompt(首跑)` / `prompt:prompt(补跑)`。
  根因在 `test_reports/f13_b4_case20_recalc.py:52-56`：`typ = r["kind"].split("/",1)[1] if "/" in r["kind"] else r["kind"]`——`prompt(首跑)` / `prompt(补跑)` 不含 `/`，于是 `typ` 变成整段 run-batch 文本，三型 prompt 轮被折叠为两个键；`f13_b4_case20_recalc.py:70` 又要求 `len(matrix)>=6` → **结构性不可满足**。
- **判据级复算独立 5/5 PASS**：有效轮 ≥6（7）；信封 schema 全过（7/7）；`seq_monotonic`+`segment_order_ok` 全过（7/7）；`awaiting_human` 恰 1 且裁决后消散（7/7）；三型×两形态 **6/6**（且**仅用有效轮**也得到 6 格：`direct:{contract,anchor,GN-004}` + `prompt:{contract,anchor,GN-004}`）。
- `chain_final_now_consistent=False`：独立核对显示 **4 个 direct 轮全部相等**（`execution_succeeded` / `execution_failed` 与账本末事件一致）；仅 3 个有效 prompt 轮不等——归档 `final_status="rejected"` vs 账本末 `event_type="human_rejected"`。**是词表未归一**（D-T1），不是"历史轮必然不等"；且该字段**不参与** aggregate verdict。
- 9 个无效轮：`card_found=false`、`gov_submit_inputs=[]`、`question_asked_count=0`、`final=unknown`，`fire` 为 `FILLED/ENTER_SENT` 但 `session_id=null` / `done=false` → **UI 注入丢失**（D-T2），非被测面。
- 附带文本缺陷：脚本 `invalid_attribution` 写"补跑 p2_ 全过"，但 9 个无效轮中有 **6 个是 p2_**（`p2_1487077/2900620/5004246/8802700/8956272/9224029`），仅 3 个 p2_ 有效。

**产品红**：否。**处置**：由 f13 复算脚本 owner 另批修 oracle（matrix 按 `(form,type)` 聚合；`rejected→human_rejected` 词表归一；修正 p2_ 注解）；不在本叶改脚本。**需谁批**：主线程 / f13 脚本 owner（写面在 `test_reports/f13_b4_case20_recalc.py`）。

### 3.2 `CS-15` — D-T5（测试夹具漂移）

**现象**：`modules/模块0_核适配层/test_u0_timing.py` = **8 passed / 8 failed**。

**独立复算**（pytest 日志逐条）：
- 8 个失败全部为同一 `AttributeError: '_SubmitHandlerHost' object has no attribute '_reject_if_madoka_off'`（日志行 62/88/101/122/132/150/168/186；其中 1 条表现为 "no logs of level WARNING"，是同一异常提前中止的级联）。
- 测试自建 fake host 两处：`test_u0_timing.py:297-311`（`TestT12GovernanceWaitTimeout._SubmitHandler`）与 `:373-387`（`_SubmitHandlerHost`），均只有 `_read_json_body` / `_send_success`，**没有** `_reject_if_madoka_off`。严格计数：8 个失败中 **7 个引用 `_SubmitHandlerHost`（:373）**、**1 个引用嵌套 `_SubmitHandler`（:297）**；上游笼统写 `_SubmitHandlerHost` 属轻微不精确，根因相同。
- 产品 handler 在 `modules/模块0_核适配层/u0_http_bridge.py:4126` 调用 `self._reject_if_madoka_off("u0-bridge-spawn")`（该守卫由 **f26 W4-M1b WP7** 引入，见 :4124-4125 注释）；方法定义在 `:3289`。真实 `_BridgeHandler` 具备该方法。

**归因**：产品接口演进后测试 fake host 未同步 → **D-T5**（夹具/契约漂移；也可记 D-T3，但主因是契约未同步）。**产品红**：否——红发生在测试自建的替身内，未证明真实 handler 行为错误。**处置**：给两个 fake host 补 `_reject_if_madoka_off`（或由 handler 契约生成 fake），复跑期望 16 passed；不改产品 handler。**需谁批**：`modules/模块0` owner / 主线程（本叶不改 `modules/**`）。

### 3.3 `OB-31` — D-T5（stale anchor；缺陷已修复）

**现象**：台账窗口 `IdeFileTree.tsx:62-76`「前斜杠严格前缀匹配」不再命中 → `BLOCKED(src_drift)`。

**独立复算**（当前源码）：
- `:140` `const p = path.replace(/\\/g, '/')`（反斜杠归一）；
- `:167-170` `normalizeIdeRefPath(path).toLowerCase()` + `lower.startsWith(`${r.toLowerCase()}/`)`（盘符大小写不敏感前缀匹配）；
- `:177-184` 源码注释明确写「改前缺陷：前斜杠严格 startsWith → 反斜杠/盘符大小写漂移形态 root 不命中 → 链空 → reveal 早退 → 树不定位」，并标注 **E25**；
- `:186` `ideTreeAncestorChain`；`:429` reveal 入口同样先 `normalizeIdeRefPath(reveal.path)`。
- `toPosix` 在本文件不存在（上游 `located` 为 `[]`，一致）。

**归因**：**D-T5 stale anchor**，且**登记缺陷已被 E25/E49 修复** → 该条是**登记过期**，不是待修产品缺陷。**产品红**：否。**处置**：把 OB-31 改判为 fixed（附 E25/E49）或把判据重锚到 140/167-170/186；把 62-76 仅作历史引文保留。**需谁批**：f24 锚点 owner + GN-004（本叶不改 `.trae/specs/**` 语义表）。

### 3.4 `OB-32` — D-T5（stale anchor；E26 已修复）

**现象**：台账窗口 `U6AdjudicationCenter.tsx:300/337-339`「全局 selector 无 session 维」不再命中。

**独立复算**：
- `U6AdjudicationCenter.tsx:361` `export function U6AdjudicationCenter({ sessionId }: { sessionId?: string })`；
- `:371` `centerLevelBySessionId`（按会话存 level）；`:393` 按 `sessionId` 取 level；
- `:380` `entries.filter((e) => !e.channel_session_id || e.channel_session_id === sessionId)`；
- `AgentChat.tsx:1035` `<U6AdjudicationCenter sessionId={activeSessionId} />`。

**归因**：**D-T5**；原缺陷已由 **E26** 修复 → 登记过期。**产品红**：否。**处置**：改判 fixed / 重锚到 361/371/380/393 + AgentChat:1035。**需谁批**：f24 锚点 owner + GN-004。

### 3.5 `OB-33` — D-T5（stale anchor；E27/E30 已修复）+ D-T1（判据指向不存在的仓外文件）

**现象**：台账窗口 `OpenCodeKernelManager.ts:207-238`「工具 enum 仅三族、无 advisory」不再命中；当前 207-238 是 canonical-model / kernelPort 代码。

**独立复算**：
- 仓外原文件 `C:\Users\jopsa\.config\opencode\tool\governance_submit.ts` **已不存在**（只读检查 MISSING；`tool/` 下仅 `probe_log.ts` / `test_tool_probe.ts`）。
- 仓内工具 `.opencode/tool/governance_submit.ts:97` 已含 `.enum(["contract","anchor","GN-004","advisory"])`；`:50-54` `ADVISORY_PAYLOAD`（`bind_agent` 枚举 Geass/Homura/GN-004）；`:115` `skip_human_review`。
- 提示词半：`OpenCodeKernelManager.ts:413`、`:421-427` 已含 advisory / skip_human_review 引导；`GOVERNANCE_AGENT_NAMES` 在 `:174`。
- 即：**E27（工具层 enum 适配）+ E30（仓外工具仓内化）已落地**。

**归因**：**D-T5**（行号/语义漂移）+ **D-T1**（判据原文要求"核对仓外工具 enum"，该路径已不存在，判据不可满足）。**产品红**：否。**处置**：改判 fixed / 重锚到 `.opencode/tool/governance_submit.ts:97/50-54/115` + `OpenCodeKernelManager.ts:421-427`；把判据从"仓外 enum"改为"仓内工具 + 提示词"。**需谁批**：f24 锚点 owner + GN-004（`.opencode` 对本叶只读）。

### 3.6 `CS-14` — D-T4（测试运行器资源门）

**现象**：上游 `BLOCKED(resource_rss_limit)`，`child_rss_mb_max=1102.66 > 1024`。

**独立复现**（F40，**默认 1024MB，未传 `--rss-limit-mb 1536`**）：
- `status=BLOCKED` / `reason=resource_rss_high` / `wall_trigger=resource`；
- `child_rss_mb_max=1106.527MB`，采样 `12.1 → 131.1 → 205.4 → 789.7 → 1106.5`，2.441s 被杀；
- `adapter_rss_mb_max=27.562`，`avail_mb_min=11638.6`，`orphans=[]`。
- 命令：`python test_reports/f13_run_suite.py module --dir "modules/模块9_IDE监视宿主" run src/host/__tests__/stress/concurrency.6a4.test.ts`。

**归因**：**D-T4**（重载 runner 进程树 RSS 超门；非产品 verdict）。**产品红**：否。**四值**：BLOCKED（不是 PASS/FAIL；BLOCKED 不得写成产品红/绿）。**处置**：维持 BLOCKED。唯一复跑路径 = **人类逐轮批准**后 `--rss-limit-mb 1536 --approval-ref <ref>`（AGENTS §4.13 重载运行器例外），记录审批引用与实际 RSS；本叶**未申请、未使用、未放宽**。**需谁批**：人类（逐轮显式审批）。

---

## 四、与上游对比（差异优先）

详见 `compare_upstream.json`。要点：

1. **case20 chain 原因部分不成立**：上游 RUN_REPORT §3.2 称"历史 round（direct:contract 的 execution_failed）必然不等"；独立核对显示 **4 个 direct 轮全部相等**，不等的是 3 个 prompt 轮的 `rejected` vs `human_rejected`（词表别名）。**上游声明不成立（部分）**。
2. **OB-33 修复证据不完整**：上游仅列提示词文本 413/421-427；独立核对发现仓外文件已删除、**仓内工具 enum 已含 advisory**（`.opencode/tool/governance_submit.ts:97`）。方向（非产品红）成立，但证据范围不足。
3. **OB-31 只判"行号漂移"**：独立结论进一步判定**缺陷已修复**（E25/E49）→ 应"改判/重锚"，而非仅"重建窗口"。
4. **四值口径**：`three_value_exec.json` 把 OB-31/32/33 记 BLOCKED，但适配器 `result.json` 的 `status` 是 FAIL(`nonzero_exit:2`)，脚本 payload 才是 BLOCKED(src_drift)。两者不矛盾，但台账应说明"取脚本语义"。上游未说明。
5. **上游红先证两处无真 GREEN**：`redfirst.json` pair#5（case20）`green_payload_status=FAIL`；pair#4（OB-31）`green=BLOCKED`。本叶用修正判据补齐 6 对真 RED/GREEN（`redfirst.json`）。
6. **脚本注解**："补跑 p2_ 全过"与数据不符（6 个 p2_ 无效）；上游 JSON/RUN_REPORT 未复述该句，故仅记为脚本内文本缺陷。

---

## 五、资源 / 墙 / 清理（WALL.json）

| run | cases | 结果 | whole wall | max case wall | child RSS max | avail min | orphans |
|---|---:|---|---:|---:|---:|---:|---:|
| f40_facts | 1 | PASS | 0.551s | 0.541s | 11.062MB | 12368.9MB | 0 |
| f40_redfirst | 12 | 6 PASS / 6 FAIL(RED 预期) | 6.612s | 0.552s | 15.766MB | 12298.5MB | 0 |
| f40_cs14 | 1 | BLOCKED | 2.454s | 2.441s | **1106.527MB** | 11638.6MB | 0 |
| f40_guard | 1 | PASS | 0.555s | 0.544s | — | — | 0 |

- 全部 ≤ 单案 120s / 整轮 300s；无 STALL / TIMEOUT；`finally` 精确清理，`orphans=[]`（killed 由适配器记录 PID 树，未按名杀）。
- 未接触共享核 4096 / 桥 8770 / Cherry 23333；未启 dev/live/CDP；未领用任何实例 offset。
- CS-14 是**唯一**触达 1024MB 门的用例，结果按纪律写 `BLOCKED`，未改写成 PASS/FAIL。

---

## 六、可立即推进项 / 需人类项 / 缺口

**可立即推进（无需本叶写产品码）**
1. OB-31/32/33：由 f24 锚点 owner 改判为 fixed / 重锚（证据已给 file:line），并修正语义表判据文本（OB-33 改为仓内路径）。
2. case20：由 f13 脚本 owner 修 `f13_b4_case20_recalc.py` 的 matrix 键与终态词表归一；判据级 5/5 已可独立复算。
3. CS-15：由 `modules/模块0` owner 给 fake host 补 `_reject_if_madoka_off`。

**需人类**
- CS-14：仅可在人类逐轮显式批准后以 1536MB 复跑；否则维持 BLOCKED。

**缺口 / 未做**
- 未执行 live 72 / restricted 5；未改 `C-f24-3` 三值；未写 note（按组契约由组 lead append）。
- 未复跑 case22/23/35（非争议项）；未复核 25 条 PASS（非本叶任务范围）。
- 未修任何产品/测试代码；上述修复动作均需对应 owner 另批执行。

---

## 七、产物路径

| 文件 | 内容 |
|---|---|
| `test_reports/s5_parallel_20261113/f24_attribution/REPORT.md` | 本报告 |
| `.../blind_rederive.json` | 6 条独立结论（先封存；含协议偏差登记） |
| `.../compare_upstream.json` | 与上游逐条比对（一致/部分一致 + 差异证据） |
| `.../attribution.json` | 6 条终态归因（class / product_red / evidence / action / approval） |
| `.../redfirst.json` | 6 对 RED/GREEN 两跑制 |
| `.../WALL.json` | 实际 wall / RSS / avail / orphans / 清理 |
| `.../rederive_case20.py`、`judge_probes.py`、`rederive_guard.py` | 只读复算/判据脚本 |
| `.../f40_facts/**`、`f40_redfirst/**`、`f40_cs14/**`、`f40_guard/**` | 适配器原始证据（result/time_wall/preflight/cmd/stdout/stderr/progress/resources/orphans） |
