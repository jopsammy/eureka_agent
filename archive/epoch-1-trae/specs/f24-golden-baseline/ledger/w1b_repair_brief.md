# W1-B · f24 器械修复组 · 修复 brief（静态器械修复 + 证据准备）

> **角色**：W1-B（f24 器械修复组 lead）。**日期**：2026-11-08。
> **人类裁决口径**：`DECISION_ALIGNMENT.md §〇-6` / `S5_REPLAN_v2.md §〇-4` ——「修复器械」= 第一等工作流；**修器械 → 确认状态 → 复跑；器械红不得转产品红**；`FAIL/BLOCKED/UNDECIDABLE/TIMEOUT` 不得写成 PASS。
> **本波边界（已守）**：**不跑 live、不起 dev、不碰 23333 / 共享核 4096 / 桥 8770、不申 2G、不改 `current-note.md` / `public/**` / 用户 `DECISION_SHEET.md` / 产品码 / rules / 根 `AGENTS.md`。** 只改**测试器械 / 夹具 / runner / ledger / 工艺手册**。
> **四锚已读**：`spec.md` / `topology.md` / `tasks.md` / `checklist.md`（`.trae/specs/f24-golden-baseline/`，2026-11-08 读取）。
> **规划三问**：Q1=否｜Q2=是｜Q3=是｜定档=L2（多片编排 + 共享写面；方案已由委派固定，本叶按既定 brief 执行）。
> **不宣称**：任何支线 / GB1 / GB2 / RT2 / 基线 / S5 闭合；`mapping_verified` 保持 **false**；未把任何 `FAIL/UNDECIDABLE` 改 PASS。

---

## 〇、首屏：逐项状态

| ID | 本波动作 | 状态 | 主要证据 | 复跑窗口 | owner |
|---|---|---|---|---|---|
| **A1-05** | f13 runner native-exit + heartbeat | **已修（代码）** | `test_reports/f13_run_suite.py`（重写） | W6（经 F40） | f13 runner owner |
| **A1-06** | f39 runner `--outdir` + 写面校验 + tempdir 隔离 + heartbeat + native-exit | **已修（代码）** | `f39/testalign_20261105/run_typecheck.py`、`run_align.py`（重写） | W6（经 F40） | f39/f34 runner owner |
| **A1-06'** | 「上游漂移=动态调整」通用口径入册 | **已写入** | 手册 `10_机器活测与对账手册.md` §B-100 | —（静态） | 工艺锚点族 |
| **B2-01** | B02-V02/V03 夹具/oracle 修复 | **已出修复版探针（未接线/未跑）** | `w1b/b02_v02_ask_fixed.py`、`w1b/b02_v03_approve_fixed.py` + manifest | W6 | GB-B2 lead |
| **B2-02** | B02-V06 三分叉归因 | **已归因（判定仍需 W6 钉死）** | `w1b/b2_v06_and_undecidable_plan.md` §A | W6 | GB-B2 lead |
| **B2-03** | 7 UNDECIDABLE 专用 oracle/夹具计划 | **已出计划（未实现/未跑）** | 同文件 §B | W6 | GB-B2 lead |
| **B2-04** | 700s 永久特批编码 | **已编码（不超权跑）** | `w1b/w6_replay_manifest.json.b2_04_...` | W6（人类特批） | GB-B2 lead |
| **B2-06** | 11 个 `—` 补跑编排 | **已编排（未跑，未伪造）** | manifest `.b2_06_...` | W6 | GB-B2 lead |
| **B2-07** | A2 live（L3–L5/SI）启动计划/前置 | **已出前置计划（未跑）** | manifest `.b2_07_...` | W6 | GB-A2 lead |
| **RT-01** | 器械窗口 / 外部 oracle 修复计划 | **已出计划（未跑）** | `w1b/b1_rt_global_plan.md` §C | W6 | GB-RT2 lead |
| **B1-01** | `mapping_verified` 5 类证据计划 | **已出计划；保持 false** | `w1b/b1_rt_global_plan.md` §A | W6/静态 | GB-B1 lead |
| **B1-02** | 15 append-only + 3 归 delta/RT | **已出计划；未改 136↔65** | 同文件 §B | W6/静态 | GB-B1 lead |
| **F40-01** | H-5：不设全局迁移批次，各 owner 就地适配 | **已定口径** | 同文件 §C.6 + manifest `.f40_01...` | 各 owner | f40 + 各支线 |
| **GLOBAL-01** | A2+M2/F1/F2+v4 HARD-5 链尾收口计划 | **已出计划；标记基线可信阻塞** | 同文件 §D | W6 | GB leads + 主线程 |

> **一句话**：本波把**可以直接修的器械代码**修了（A1-05/06 两 runner），把**需要调研/计划的项**做成了有 file:line 依据的静态计划与 W6 编排；**所有 live 复跑一个没跑**，`mapping_verified` 仍 false，700s 只编码不执行。

---

## 一、A1-05 · f13 runner native-exit + heartbeat（已修）

### 修了什么

文件：`test_reports/f13_run_suite.py`（重写，68 → ~200 行）。

1. **native-exit（D-T2-1 假绿根因）**：旧版 `main()` 结束**从不 `sys.exit(p.returncode)`**——经它包装的运行被 F40 适配器一律读成 `PASS`（`a1_retry_brief.md §3.1` 已实证：R0/Fva inner=1 仍被判 PASS）。新版 `if __name__ == '__main__': sys.exit(main())`，`main()` 返回子进程 rc。
2. **progress heartbeat（D-T2 假 STALL 根因）**：旧版 `subprocess.run(..., capture_output=True)` 阻塞到结束才输出；长跑期间适配器 stdout 文件不增长 → `stall_no_heartbeat` 假 STALL（历史以 `--stall-s 0` 临时规避）。新版：
   - `Popen(stdout=PIPE, stderr=STDOUT, text=True, bufsize=1)` **行流式 tee** 到本进程 stdout（适配器以此为 heartbeat）+ 同步写 `--out`；
   - 独立**心跳线程**每 5s 写 `TEST_WALL_PROGRESS_FILE`（静默期兜底），文件缺失时不写。
3. **写面前置校验（fail-closed）**：`--out` 解析后经 `validate_write_surface()`；命中 `public/`、`.anchors/`、`modules/`、`cherry-studio-v1.9/src`、`opencode/src`、rules、根 `AGENTS.md`/`current-note.md` → **拒绝写并返回非 0**，不静默写脏。
4. **代码级时间墙**：内部 killer 线程 `p.wait(timeout=3600)`，超时 `p.kill()`；外层仍由 F40 适配器墙兜底（不替代）。

### 证据 / 验证
- 源码 diff（本文件同目录可对照旧版）；`py_compile` 通过（静态语法检查，非测试执行）。
- 未运行任何 vitest / 探针 / dev；**A1-05 的复跑证据尚不存在**，不得声称假 STALL 已消——只能声称**器械已修**。

### 未修 / 残余
- 原 `--stall-s 0` 的历史证据保留，不回写；W6 应以 `--stall-s 30`（默认）复跑证明 heartbeat 生效。
- 版本化旧行为（`--out` 文件格式从 `[stderr]` 分隔改为合并流）属器械内部变化，不影响 vitest 计数判读。

### 复跑窗口 / owner
- **W6**，经 `test_entry_adapter.py`；owner = f13 runner owner / GB-A1 lead。

---

## 二、A1-06 · f39 runner `--outdir` + 写面校验 + tempdir 隔离（已修）

### 修了什么

文件：`test_reports/f39/testalign_20261105/run_typecheck.py`、`run_align.py`（均重写）。

1. **`--outdir`**：`run_typecheck.py` 与 `run_align.py` 均新增 `--outdir`；缺省落到 `<OUT>/runs/<utc>_<pid>`（**每跑唯一**，消 D-T4 tempdir/证据竞态）；`--legacy-out` 保留旧固定落点兼容。
2. **写面前置校验**：`validate_write_surface()` fail-closed——拒绝 `public/`、`.anchors/`、`modules/`、cherry/opencode 源码、rules、根锚点；并要求落点在 `test_reports` 证据域内。
3. **tempdir 隔离 + 原子落盘**：`tempfile.mkdtemp()` 作 scratch，`finally` 清理；日志/结果用「同目录临时文件 + `os.replace`」原子写，避免并发读到半文件（D-T3 证据写脏）。
4. **progress heartbeat**：子进程输出行即时 tee 到 stdout（适配器 heartbeat）+ 周期写 `TEST_WALL_PROGRESS_FILE`。
5. **native-exit**：任一腿/案非 0 或超时 → runner 非 0（旧版两文件均恒 `return 0`）。

### 证据 / 验证
- `py_compile` 通过（静态语法检查）。
- **未运行**：本波不跑 typecheck / vitest；`--outdir` 与 guard 的实际行为待 W6 首跑取证。

### 未修 / 残余
- tsgo 语义未改（`--noEmit --composite false` 不变）；仅并行度/证据/墙改动。
- 旧固定落点证据（`f39/testalign_20261105/results_*.json` 等）未迁移、未删除（只读历史）。
- 写面 guard 依赖解析后绝对路径；若调用方用符号链接绕过，属残余风险（登记）。

### 复跑窗口 / owner
- **W6**，经 `test_entry_adapter.py`；owner = f39/f34 runner owner。

### A1-06' · 通用口径入册
- 「上游漂移=动态调整」已按人类原句固化到工艺手册 **§B-100**（`10_机器活测与对账手册.md`）：预期内 / 修器械+确认+复跑 / H-5 不设全局迁移 / fail-closed 优于静默写脏 / 本波两 runner 实例。

---

## 三、B2-01 · B02-V02 / V03 夹具/oracle 修复（已出修复版探针）

> **原则**：不改历史原件（保留可回溯），新建**修复版探针**；W6 复跑前接线。**未跑**，不得写 PASS。

### B02-V02（原 `test_reports/f13_b4_case18_ask.py`）
- **缺陷 1（D-T3 fixture）**：原 `target = f"probe-targets/f13_b4_ask_{rand}.schema.json"`（`f13_b4_case18_ask.py:24`）——契约域外，治理受理口以 `target_domain` 正确拒收 → 不产生 question_card。
- **缺陷 2（D-T1 弱 oracle）**：原 c2 `card_found and (card_hits_sub or any("治理上交" in t ...))`（`:76`）——stale 卡可冒充通过（假绿）。
- **修复**：`w1b/b02_v02_ask_fixed.py`
  - target 迁入合法域 `public/schema/f24_w1b_v02_<rand>.schema.json`；**只 ask（awaiting_human），从不 approve** → 不写 `public/`；pending 作为已知副作用登记（人工拒绝可清理）。
  - c2 强 oracle：必须命中**本次** sub_id/target 且为注入后**新增**卡（baseline 文本差分）；数据链在但卡未命中 → **UNDECIDABLE(NO_CARD)**，不 FAIL/PASS 混淆。
  - 附红先证说明（RED=stale 卡→False；GREEN=真卡→True）。

### B02-V03（原 `test_reports/f13_b4_case19_approve.py`）
- **缺陷（D-T5 stale `SUB_ID`）**：原 `SUB_ID = "f13b4-c18-ask-1512991"`（`f13_b4_case19_approve.py:21`，2026-09 存量）→ 该提交早已不在 awaiting → `card_before.found=false` / `NO_CARD` → 被误判 FAIL。
- **修复**：`w1b/b02_v03_approve_fixed.py`
  - 每次生成新鲜 `sub_id/ref`（anchor 型，同 `approve3` 动态口径）。
  - `card_before.found` 必须命中本 ref；未命中 → **UNDECIDABLE(NO_CARD)**（前置未满足，非产品红）。
  - 终态 `execution_succeeded` + 锚点文件存在 → 通过；`execution_failed` → **UNDECIDABLE**（合规拒绝/产品候选，另案归因，见 `f24/close_gap/cg_c2/summary.md §三`），不当产品红/绿。
  - anchor 型 → Homura 写 `.anchors/`（产品行为），**不写 public**。

### 接线 / 复跑 / owner
- W6 经 `run_f13_offset.py` / `run_case_override.py` 的 offset patch，或直接 `--script` 交 F40；**本波未接线、未执行**。
- owner = GB-B2 lead；**禁止** approve V02 的 contract pending（会写 public）。

---

## 四、B2-02 · B02-V06 三分叉归因（已归因，判定待 W6 钉死）

> 详细版：`test_reports/f24gb/w1b/b2_v06_and_undecidable_plan.md §A`（带 file:line）。

- **c1**：两锚点文件 + 三段结构 PASS（`run1.json` L11–45）；`top.status=当前不可判定` 是 S2 设计值，非缺陷 → **无需动作**。
- **c2 `U1 rows=0`**：**设计内**。显式上报入口 `request_checkpoint_anchor()` 无 `ledger.append`（`modules/模块0_核适配层/u0_governance_consumer.py:3185-3252`），可见性由 `subagent-start/finish` + 锚点文件承载（`f13_b4_case22_recalc.py` 已确立「≤1 / 无重复」口径）。原「每 ref 恰 1 行」是 **D-T1 恒假 oracle** → **修器械**。
- **c3 `children=4>2`**：**高置信 = 2 显式 ref + 2 B2 边界链兜底（S2:步1/步2）**。U1 窗口 `events.jsonl:10627-10631` 的两条「显式引导未生效，桥接兜底补写锚点」分别早于两个 `Child session` 创建 1.355s / 1.190s；`_settle_pending_anchors` 兜底路径见 `u0_governance_consumer.py:3087-3159`。**无同 ref 双拉起证据** → 原 `n≤2` 忽略 B2 边界链，是 **oracle 升级**问题，不是产品红。
- **三分叉结论**：c2 修器械（oracle 改 ≤1/无重复 + subagent 事件/锚点判据）；c3 升级器械（按子会话首条 prompt 的 ref 分组，B2 边界单列）；产品侧仅登记「双链 4 次 Homura」观察项（如要收敛属 §4.11 独立呈裁）。
- **残余**：c3 的**直接 ref 绑定证据尚未取得**（本轮为时间对齐 + 代码路径强证据），W6 必须用 `C3'` 钉死；钉死前 c3 = 高置信但未闭合。
- 复跑窗口 W6；owner GB-B2 lead。

---

## 五、B2-03 · 7 UNDECIDABLE 专用 oracle/夹具计划（已出计划）

> 详细版：`w1b/b2_v06_and_undecidable_plan.md §B`（逐案带根因/设计/红先证/public 边界/W6 owner）。

| case | 根因 | 关键处置 | public 边界 |
|---|---|---|---|
| B01-G07 | D-T1 无二元 oracle + D-T3 硬编码 + D-T4 200s | 导出包完整性布尔化 + 会话准入二元化 | 否 |
| B02-V04 | D-T3 contract target 域外（正确拒收） | 合法域 fixture（须另批）；未到位只 UNDECIDABLE | **是→另批** |
| B02-V08 | D-T3 同上（Geass 结构性不可达） | 同上 | **是→另批** |
| B03-D03 | D-T1 观测无 verdict + 面板未挂载 | P1–P4 二元判据 + 面板 read-back 前置 | 否 |
| B03-D07 | D-T1 partial（B1 绿/B2 未达） | shard act/settle + 面板前置 | 否 |
| B04-F14 | D-T1/D-T5 弱 oracle（core_n=100 截断） | 全量枚举 + 收敛自检 | 否（只读） |
| B04-F15 | D-T3 前置不满足（`pathLeaves=0`） | 前置门 → BLOCKED；专用提示词夹具 | 否 |

- **红线**：复跑后仍不可判 → 继续诚实登记 UNDECIDABLE，但须附「器械已修 + 消除尝试」证据；**不得把「攻击没成功」当 PASS**；触 public 的 B02-V04/V08 未获另批授权前不得判 PASS。
- 复跑窗口 W6；owner GB-B2 lead + 各 case owner。

---

## 六、B2-04 · 700s 永久特批（已编码，不超权跑）

- 机器可读：`w1b/w6_replay_manifest.json.b2_04_700s_permanent_exemption`。
- **4 长窗**：`B03-D02 / B05-E04 / B05-E06 / B03-D10`（以 `volume_02_alignment` B2-04 详情块为准；若 W6 前 `long_shards.json` 口径不同，以 `long_shards.json` 为准并登记实际 case_id，**不得擅自扩大 700s**）。
- **adapter 参数**：`--case-timeout-s 700 --whole-timeout-s 700 --human-approved --approval-ref USER-20261107-B2-04-700s-PERMANENT`；`step=30s / stall=30s`；`finally` 按适配器 PID 树清理。
- **纪律**：`特批 ≠ 闭合`；窗口内超时仍写 `TIMEOUT`/`UNDECIDABLE`，**不改写 PASS**；>5min 人类特批仅限该类 case。
- **本波未真跑**；复跑窗口 W6。

---

## 七、B2-06 · 11 个 `—` 补跑编排（已编排，不伪造）

- 机器可读：`w1b/w6_replay_manifest.json.b2_06_unexecuted_replay`。
- 11 案（`b2_brief.md §4.3`）：`B01-G02 / B01-G08 / B01-G09 / B02-V11 / B02-V12 / B02-V13 / B03-D06 / B03-D08 / B03-D09 / B04-F09 / B05-E14`。
- 顺序：先 adapter-ready 通用包装；长窗/缺失探针后置；`B05-E12/E13/E15` 属新探针（另批，不在 11 内）。
- **本波未跑**；`—`/未执行不得写成已覆盖/PASS。复跑窗口 W6。

---

## 八、B2-07 · A2 live（L3–L5/SI）启动计划/前置（已出计划，未跑）

- 机器可读：`w1b/w6_replay_manifest.json.b2_07_a2_live_prereq`。
- 阶段：L3（终止/中断）→ L4（恢复/幂等）→ L5（长会话/压力）→ SI（私有面 24096/28770）。
- 前置门：实例归属 / 端口三源 / agent API / madoka 真实 UI 开关 / 路由 / provider / 输入口 / avail≥6144MB / RSS<1GB；任一不满足 → `BLOCKED`，不得注入。
- **本波未跑、未起 dev**；owner GB-A2 lead；复跑窗口 W6-G1。

---

## 九、RT-01 · 器械窗口 / 外部 oracle 修复计划（已出计划，未跑）

> 详细版：`w1b/b1_rt_global_plan.md §C`。

- **51U = RT-S5 14 + RT-F13 29 + RT-F38 8**（`rt2_brief.md §十` 终态：PASS 47 / UNDECIDABLE 51 / BLOCKED 0）。
- **器械窗口类型**：开面板 / live coding / 嵌套 / 长会话 / 风暴 / 账本突发 / 自有重启 / 私有桥 SI / CDP 注入 / git / 550k。
- **外部 oracle 三阶段**：19 核心 → 29 红队 → B live；未接线 = `UNDECIDABLE`，不得判 PASS。
- **51U 转 PASS** 必须逐案 oracle + 器械自检 + 红先证 + 10+3 证据契约；**0 FAIL ≠ 全好**。
- **跨线**：使用 `M4-ringofamphoreus`（别名「翁法罗斯之环」），但**本波不造 skill**（另立 X-M4）；此处只写调用/协同计划（依赖 X-M4 落盘 → RT-01 调用 → 优质样本回灌增强）。
- RT-01 作为优质反馈样本回灌增强 skill 的动作**依赖 X-M4 已落 skill**；未落前只登记「样本候选」。
- **本波未跑**；owner GB-RT2 lead；复跑窗口 W6。

---

## 十、B1-01 · `mapping_verified` 5 类证据计划（已出计划；保持 false）

> 详细版：`w1b/b1_rt_global_plan.md §A`。

- **当前值 = `false`**（`b1_brief.md:72`；`point_registry.json`）。五类证据未齐前**不得置 true**；不得以「转录已验证」冒充「构造已复核」。
- (a) R-05/GN-004 对 `§4.2` 规则 + `§4.5` 表独立审查（未执行；需 task_id + verdict + 无 HARD）
- (b) 18 孤立逐条裁决（18/18 仍 `pending R-05/GN-004`）
- (c) 消费方 JSON Schema + 双通过（合法双通过 / 非法双拒绝）（不存在）
- (d) 审计源哈希 pin（部分：仅在 `mapping_recheck_20261107.json`，且无失配断言）
- (e) 重跑复核 + F40 证据（`audit_points` 有 PASS；`mapping_recheck` 的 F40 证据未确认）
- **翻转 ≠ 136/136 已执行**：136 状态仍 = 15 executed（历史基线）+ 13 partial + 108 unexecuted。
- 复跑窗口 W6/静态；owner GB-B1 lead + R-05/GN-004。

---

## 十一、B1-02 · 15 append-only 扩展 + 3 归 delta/RT（已出计划；未改 136↔65）

> 详细版：`w1b/b1_rt_global_plan.md §B`。

- **15 条映射漏**（`mapping_recheck_20261107.json`）：`B01-G09、B02-V10/11/12/13/14、B03-D08/09/D11、B04-F03/F15/F16、B05-E08/E10/E14` → 走 R-05/GN-004 append-only 受控扩展；目标点必须已在 136、目标路径必须已在 65；`point_coverage_impact=none`；每条带 `extension_id/approval_ref/appended_at/base_sha256`。
- **3 条真实孤立**（保留 136 外）：
  - `B04-F01`（停止语义 L1 级联）→ f39 delta 覆盖复核
  - `B04-F12`（bridgeCounters backlog/容量）→ RT 登记（邻近 RT-S5-11）
  - `B04-F13`（桥生命周期）→ 先读头确认是否操作共享桥；共享则 `restricted`（SI/协同授权）
- **口径**：不得静默改 136↔65；append-only 后 `paths=65 / points=136 / referenced+isolated=65 / referenced∩isolated=∅` 仍自洽；点侧覆盖不降；未获批准保持 `exemption+pending`。
- 复跑窗口 W6/静态；owner GB-B1 lead + R-05/GN-004。

---

## 十二、F40-01 · H-5 不设全局迁移批次（已定口径）

> 机器可读：`w1b/w6_replay_manifest.json.f40_01_per_owner_adaptation`。

- **H-5 = A：不设全局适配器迁移批次**；各支线 owner **就地适配**；F40 只保「唯一入口 + 墙执行」，**不扩权、不代改他支线脚本、不生产 oracle**。
- 本波已就地修：A1-05（f13 runner）、A1-06（f39 runner）。
- 未落地（另批）：U2 脚本迁移 native progress / U3 runbook 适配器入口模板 / U4 wall 10+3 校验脚本 / 非 Windows 移植 / 人类签收。
- **「修复」≠「立即签收」**：F40 全局闭合转人类签收门 `[V]`。

---

## 十三、GLOBAL-01 · 链尾收口计划（已出计划；标记基线可信阻塞）

> 详细版：`w1b/b1_rt_global_plan.md §D`。

- 逐项：**A2 live（B2-07）未跑** + **M2 静态已落但未定稿/未 V-GB-2** + **F1/F2 未开始** + **v4 T1-R4 HARD-5 静态已修净（T1-R5 警示放行）但 V-GB-2 未逐条裁**。
- 链：`V-GB-2 → A2 live + RT-01 收口 → M2 定稿 + F1 + F2 → V-GB-1（延后冻结）→ V-GB-3（可用≠永久冻结）`。
- **基线可信阻塞**：上述未完成前 **GLOBAL-01 不闭合**，并**阻塞 GB3 收口 / 分发基线「可信」宣称**；但**不阻塞 S5_REPLAN 其余条目编排**；不提前收口。
- 复跑窗口 W6-G3/G4；owner GB leads + 主线程。

---

## 十四、W6 复跑清单（统一入口 + 墙）

> **唯一入口**：`test_reports/_harness/test_entry_adapter.py`。**禁止直跑探针/vitest/playwright 产生证据。** 默认墙：`step 30s / stall 30s / case 120s / whole 300s`；`>120≤300` 需 `--approved-overrun --approval-ref`；`>300` 需 `--human-approved --approval-ref`；`>5min`（除 B2-04 永久特批类）仍需人类对该轮显式授权；`finally` 按适配器 PID 树清理。

| 序 | 项 | 入口 | 备注 |
|---:|---|---|---|
| 1 | A1-05 f13 runner 复跑 | F40 `--script f13_run_suite.py ...` | 以默认 `--stall-s 30` 证明 heartbeat 生效 |
| 2 | A1-06 f39 runner 复跑 | F40 `--script run_typecheck.py --outdir <evidence>` | 验证 guard/隔离/原子写 |
| 3 | B2-01 V02/V03 | 修复版探针 + offset patch | V02 只 ask；V03 anchor 型 |
| 4 | B2-02 V06 | `run_shard_offset.py` act→settle（oracle 修正后） | C2'/C3' 必须先落 |
| 5 | B2-03 7 UNDECIDABLE | `run_f13_offset.py` / shard | 逐案专用 oracle + 红先证 |
| 6 | B2-04 4 长窗 | 700s manifest | 人类永久特批；超时不变 PASS |
| 7 | B2-06 11 案 | manifest | 先 adapter-ready；缺失探针另批 |
| 8 | B2-07 A2 live | preflight + F40 | 未执行不写 PASS |
| 9 | RT-01 | rt_probe.py / 器械窗口 | 逐案 oracle；跨线用 X-M4 |
| 10 | B1-01/B1-02 | F40 静态 + GN-004 | 证据齐才可讨论翻转 |
| 11 | F40-01 | 各 owner 就地 | 无全局批次 |
| 12 | GLOBAL-01 | 链尾 | 基线可信阻塞，不提前收口 |

> B2-04/B2-06/B2-07 的机器可读编排：`test_reports/f24gb/w1b/w6_replay_manifest.json`。

---

## 十五、未决 / 残余 / 不宣称

1. **未跑任何 live / dev / 测试**：两 runner 与两修复探针**均未执行**；`py_compile` 仅静态语法检查，不构成任何 PASS/TIMEOUT/STALL 证据。
2. **B02-V06 c3 直接 ref 绑定未钉死**：当前为「时间对齐 + 代码路径」强证据，W6 必须用子会话首条 prompt 的 ref 分组钉死。
3. **B02-V04/V08 合法化需 public 写授权（另批）**：未授权前只能 UNDECIDABLE。
4. **`mapping_verified` 仍 false**：五类证据未齐；不得置 true。
5. **700s 只编码未运行**；`特批 ≠ 闭合`。
6. **F40 无全局迁移批次**（H-5）；U2/U3/U4/非 Windows/签收未落地。
7. **GLOBAL-01 基线可信阻塞**：A2/M2/F1/F2/HARD-5 V-GB-2 未完成前不得宣称基线可信/完成。
8. **写面**：未改 `public/**`、`current-note.md`、用户 `DECISION_SHEET.md`、产品码、rules、根 `AGENTS.md`；只改测试器械/夹具/runner/ledger + 工艺手册（§B-100）。

---

## 十六、时间墙自控（静态 wall）

- 本波**无 live、无 dev、无长等待**；只做文件读写 + `py_compile` + JSON 解析；无 spawn 子测试进程、无 orphan。
- 所有 W6 复跑已在 manifest 编码代码级墙；任何超墙 = 第一等工程事故（§4.13 v46），停手、保留 partial、上报、不报产品红/绿。
- 子代理（2 叶）均只读+单文件写、静态 wall 自控，未跑 live/dev。

---

## 十七、子代理 task_id 台账（rules-7-a）

| 叶 | description | subagent_type | actual_agent_id（task 工具逐字） | 第二落点 | 状态 |
|---|---|---|---|---|---|
| L1 | B2-V06 + 7 UNDECIDABLE plan | general | `ses_e48bc81a4ffeZd0ByROAfAZ4fU` | `test_reports/f24gb/w1b/b2_v06_and_undecidable_plan.md` | 已完成（仅记录不续接） |
| L2 | B1/RT/GLOBAL static plan | general | `ses_e48bc68ebffeogns0SNK87LtYW` | `test_reports/f24gb/w1b/b1_rt_global_plan.md` | 已完成（仅记录不续接） |

> 两叶均为只读 + 单文件写；未跑 live/dev；结论带 file:line。

---

## 十八、证据索引

| 产物 | 路径 |
|---|---|
| A1-05 runner | `test_reports/f13_run_suite.py` |
| A1-06 runners | `test_reports/f39/testalign_20261105/run_typecheck.py`、`run_align.py` |
| A1-06' 手册 | `.trae/documents/工艺锚点族/10_机器活测与对账手册.md` §B-100 |
| B2-01 修复版探针 | `test_reports/f24gb/channelB/live/w1b/b02_v02_ask_fixed.py`、`b02_v03_approve_fixed.py` |
| B2-02/03 计划 | `test_reports/f24gb/w1b/b2_v06_and_undecidable_plan.md` |
| B1/RT/GLOBAL 计划 | `test_reports/f24gb/w1b/b1_rt_global_plan.md` |
| W6 编排（700s/11 案/A2/F40） | `test_reports/f24gb/w1b/w6_replay_manifest.json` |
| 本 brief | `.trae/specs/f24-golden-baseline/ledger/w1b_repair_brief.md` |

---

## 声明

**声明：本文件不宣称任何支线/基线/S5 闭合，不宣称任何产品 PASS；未跑 live/dev；`mapping_verified` 保持 false；未把任何 `FAIL/BLOCKED/UNDECIDABLE/TIMEOUT` 改写成 PASS；未越权运行 700s；未写 `public/` / `current-note.md` / 用户 `DECISION_SHEET.md` / 产品码 / rules / 根 `AGENTS.md`。**
