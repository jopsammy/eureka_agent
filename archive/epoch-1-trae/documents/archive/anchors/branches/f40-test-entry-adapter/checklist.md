# F40 测试入口适配器 —— 证据面（checklist.md）

> **锚点**：任务四锚之证据面。证据 = 闭合判据 → 独立证据映射 / 双通道 / 硬闸门 / 盲审 / 停手条件；判据 = `spec.md`，结构 = `topology.md`，执行 = `tasks.md`。
> **层级**：group lead 维护；GN-004 独立核验。
> **状态**：未闭合。

---

## 一、闭合判据 → 独立证据映射

| # | 判据（来自 spec §十） | 独立证据（必须可独立读取） | 核对方式 |
|---|---|---|---|
| **C1** | CLI 契约完整（H2） | `test_reports/f40_test_adapter/group_lead_acceptance/cli_help.txt` + `param_checks.txt` + 自测 S4/S5/S6 | 逐项对照 spec §五；`--help` 全列出；参数错误 exit 2 |
| **C2** | 代码级墙成立（H3） | `test_entry_adapter.py` 源码 + 自测 S2（TIMEOUT）/ S3（STALL）结果 | 源码见 `Popen` + watchdog + `time.monotonic`；自测状态为 `TIMEOUT` / `STALL` |
| **C3** | 无 PIPE（H4） | 源码文本检索证据（`stdout=PIPE` / `stderr=PIPE` 为 0 命中） | `grep` 检索 + GN-004 复核 |
| **C4** | 资源门成立（H9） | 自测 S8（合成资源用例）+ **S11（preflight `BLOCKED(resource)` 端到端）** + **S12（运行中 RSS `BLOCKED(resource_rss_high)` 端到端）** + `resources.json` | 判定逻辑可复算 + 端到端未 spawn / 已 spawn 后 kill |
| **C5** | 并行 / 多发成立（H10） | 自测 S4（3 并行快脚本）→ 全 `PASS` + 3 个独立 evidence 子目录 | 目录与 status 双证 |
| **C6** | 审批门成立（H11/S5/S6） | 自测 S5（`>120s` 无特批 → 拒绝，exit 2，未 spawn）+ S6（特批路径可用：121s/human 301s 快脚本 PASS；301s 仅 overrun → 拒绝） | 退出码 + 证据目录是否生成 + `time_wall.json` 审批留痕 |
| **C7** | 清理无 orphan（H7） | 自测 S7（运行后 orphan 扫描为 0）+ 每 case `orphans.json` | `psutil` 扫描 / 记录 PID 复核 |
| **C8** | 六值 + 墙字段完整（H8） | 自测 S9（schema）+ **S10（FAIL 端到端 + UNDECIDABLE 纯函数样本）** + 每 case `result.json` | 字段逐一存在、非 PASS 的 `reason` 非空 |
| **C9** | README 完整（H12） | `test_reports/_harness/README.md` | 六项必备内容齐全 |
| **C10** | 真实试用（T4） | `test_reports/f40_test_adapter/trial/**`：T1 `python -c print('ok')` PASS；T2 `check_independent_set.py --check-order` PASS；T3 并行 2 双 PASS | **成立**（2026-11-07）；`status=PASS`、`exit_code=0`、`orphans=[]`、`wall_violation=false` |
| **C11** | GN-004 无 HARD / SOFT_BLOCK | `test_reports/f40_test_adapter/gn004/**` 审查记录 | R1 + R1b + R2 = 警示放行（无 HARD/SOFT_BLOCK）；C1–C12 成立 |
| **C12** | 写面合规 | 变更文件清单 + 每文件路径核对 | 全部落在授权写面；禁写面 0 命中 |

> **禁止**：以 writer / group lead 的自述替代上述证据；以「已跑过」替代可复算证据；以单一 DOM / 单一输出判据替代四值语义。

---

## 二、双通道（A / B / RT）

| 通道 | 本批覆盖 | 证据 |
|---|---|---|
| **A 机械化** | 适配器 `--self-test`（S1–S9） | `self_test/<run>/summary.json`（每场景 pass/fail + wall） |
| **B MDLT** | 本批**不跑** MDLT 实机（不接 dev/核/桥/Cherry）；以 trial 的真实短脚本运行作为「入口可用性」替代覆盖 | `trial/**`；**明确标注：非 MDLT 实机，不替代 §4.13 通道 B** |
| **RT 红队** | 本批只验证「适配器可承载 RT 剧本」（运行路径、墙、证据、并行）；不执行真实红队剧本 | 自测 S4/S5/S6/S7 与代码审查 |

> **口径**：适配器是入口与墙执行者，不生产 A/B/RT 的 oracle。B 通道的 MDLT 前置门 / 器械自检 / 红先证 / 四值仍由被运行脚本与人类负责。

---

## 三、硬闸门（任一不满足 = 不得进入下一步）

### H-GATE-1：实现前

- [ ] 四锚齐全（`spec.md` / `topology.md` / `tasks.md` / `checklist.md`）且可独立读取。
- [ ] note 存在且含三段交接 + 五字段。
- [ ] 变更文档存在且命名合规（`20261107_模块0_测试入口适配器.md`）。
- [ ] s0401 写前闸门 = `ALLOWED`（工程交接锚点，人类授权写面）。
- [ ] 写面清单与 `spec.md` 一致；禁写面 0 命中。

### H-GATE-2：writer 交付后（group lead 验收）

- [ ] `python -m py_compile test_reports/_harness/test_entry_adapter.py` 通过。
- [ ] `--help` 可运行且列出 H2 全部参数。
- [ ] `--self-test` 退出 0，`summary.json` 显示 S1–S9 全 pass。
- [ ] 自测总墙 `< 60s`（`time_wall.json` 可证）。
- [ ] 源码无 `stdout=PIPE` / `stderr=PIPE`。
- [ ] 源码存在 `Popen` + watchdog 线程 + `time.monotonic`。
- [ ] 无 `taskkill` 按进程名 / 端口；只有 `taskkill /PID <pid> /T /F`。
- [ ] 每场景证据目录齐备（result / time_wall / stdout / stderr / orphans）。
- [ ] 写面合规（只写授权路径）。

### H-GATE-3：GN-004

- [ ] 独立读取四锚原文（不得只读摘要；缺 `topology.md` / `checklist.md` 即判缺）。
- [ ] 代码、自测证据、变更文档全部独立读取。
- [ ] 结论无 `HARD` / `SOFT_BLOCK`；有则进入修复回路并重审。
- [ ] GN-004 不可用时按 rules-0 §8 降级（人类知悉 + 标注），不得伪装。

### H-GATE-4：trial

- [ ] T1 `python -c "print('ok')"` → `PASS`。
- [ ] T2 现有短脚本 `test_reports/f39/graph/check_independent_set.py --check-order` → `PASS`（只读脚本；不改现有测试脚本）。
- [ ] 每 case `orphans == []`；`wall_violation == false`。
- [ ] 证据落在 `test_reports/f40_test_adapter/trial/**`。
- [ ] 未跑 f39 live / 未接 dev/核/桥/Cherry。

### H-GATE-5：终审与汇报

- [ ] GN-004 终审（含 trial 证据）无硬阻断。
- [ ] group lead 汇总：修改文件、CLI、自测/试用结果、GN-004 结论、剩余风险、task_id 台账。
- [ ] **不得写「已闭合」**；只报「可进入主线程 AGENTS 强化」或「未闭合 + 残差」。
- [ ] 主线程未授权前不写 `AGENTS.md` / `current-note.md`。

---

## 四、停手条件（任一命中 = 立即停手）

1. 自测 / 试用超过 `time_wall`（<60s 自测；单次 ≤300s；无进展 30s）。
2. 资源门失败（avail < 6144MB / RSS > 1024MB）且无法降并发。
3. 发现 orphan 或误杀非本适配器 PID 的证据。
4. 出现 `stdout=PIPE` / `stderr=PIPE` 或 `subprocess.run(timeout=)` 作为唯一墙。
5. 写越界（触碰 `AGENTS.md` / `current-note.md` / `public/**` / `opencode/**` / `.eureka/**` / 产品代码 / 共享核桥 / Cherry）。
6. GN-004 HARD/SOFT_BLOCK 未关闭。
7. 结论被要求写成「已闭合」但 GN-004 或 trial 未通过。

> 停手动作：保留 partial 证据 → 不重试同一做法 → 返回闸门包（证据 + 选项 + 待决问题 + 当前产物路径）→ 上级裁决。

---

## 五、盲审与独立性

- GN-004 与 writer / trial 隔离：不得由实现者自审，不得只提供节选。
- GN-004 必须读四锚**原文**（含 `topology.md` / `checklist.md`），不得以 `tasks.md` 顺序替代结构、以 `spec.md` 判据替代硬闸门。
- trial 由独立叶执行，不得由 writer 自证「能用」。
- group lead 只做验收 / 交叉校验 / 整合，不代叶实现、不代 GN-004 结论。

---

## 六、残差与三值

| 项 | 状态 | 说明 |
|---|---|---|
| 适配器实现 | 已完成（待 R2 终审） | writer 交付 + group lead 验收 + FIX-1~5 |
| 自测 | 已完成（R1b 复核通过；R1c 补 S12） | 9.567s / 15 场景（S1–S12）；`self_test/20261106T172321Z_28704` |
| GN-004 | R1/R1b/R2 均警示放行 | 无 HARD/SOFT_BLOCK；C1–C12 成立；R2 = 可进入主线程 AGENTS 强化 |
| trial | 已完成（待 R2 终审） | T1/T2/T3 全 PASS；4 case 无 orphan |
| 现有脚本迁移 | 未开始 | **本批不做**；后续迁移另批 |
| CI 强制拦截（禁止绕过适配器） | 未开始 | 本批只提供入口纪律 + README |
| 非 Windows 移植 | 未开始 | Windows-only |
| detached 孙进程逃逸 | 已知残余风险 | README 与 `orphans` 显式标注 |
| `.eureka/skills/**` mtime 归因 | 当前不可判定 | mtime 2026-11-07 01:04:16-17；内容 0 处 F40 引用；F40 写面不含 `.eureka/**`；待 R2/主线程明确 |
| R1 soft findings（G-S1~G-S8） | 已关闭（R1b 复核通过） | 见 §九；S10a/S10b/S11 + 文档修正 |
| O5（whole 墙耗尽后排队 spawn） | 已修复（R1b 复核通过） | `self_test/_r1b_o5_check2`：`whole_deadline_exceeded_before_spawn` |
| R1b N-1/N-2/N-3/N-4 | 已收口（R1c） | N-1 topology B6；N-2 `--help`/README；N-3 双 run 引用；N-4 S12 |

---

## 七、G2（全局锚点同步）

- **G2 = N/A**。理由：本支线为组级测试工具支线，不改 `current-note.md`、不改全局现状；`AGENTS.md` 强化由主线程在 GN-004 后另行授权。本文件不触发全局闭合。

---

## 八、证据清单（待填实际路径 / 时间 / 哈希）

> writer / trial / GN-004 完成后，由 group lead 逐项回填；未回填不得宣称完成。

| 证据 | 路径 | 时间 | 备注 |
|---|---|---|---|
| 适配器源码 | `test_reports/_harness/test_entry_adapter.py` | 2026-11-07 | R1c SHA256 `E7DC5DA8…8BD69E67C1`（总 1800 / 非空 1679 行）；R1b/R1 版留旧 run |
| README | `test_reports/_harness/README.md` | 2026-11-07 | R1c SHA256 `0BFE8505…B53A38D`（总 207 / 非空 153 行） |
| 自测 summary（R1c） | `test_reports/f40_test_adapter/self_test/20261106T172321Z_28704/summary.json` | 2026-11-07 | `all_passed=true`；`wall=9.567s`；15/15 |
| 自测 time wall（R1c） | `test_reports/f40_test_adapter/self_test/20261106T172321Z_28704/time_wall.json` | 2026-11-07 | `under_budget=true` |
| S12 运行时资源 | `.../20261106T172321Z_28704/S12_runtime_rss_block/evidence/**` | 2026-11-07 | `resource_rss_high` / taskkill / orphans=[] |
| O5 定向证据 | `test_reports/f40_test_adapter/self_test/_r1b_o5_check2/**` | 2026-11-07 | `TIMEOUT` / pre-spawn / 未 spawn |
| 自测 summary（R1b writer） | `test_reports/f40_test_adapter/self_test/20261106T172244Z_30780/summary.json` | 2026-11-07 | 9.281s / 15 场景；N-3 双 run |
| 自测 summary（历史） | `.../20261106T171712Z_30396`、`.../170439Z_28936`、`.../170337Z_8180` | 2026-11-07 | 9.567 / 7.312 / 7.15s（历史对照） |
| CLI help | `test_reports/f40_test_adapter/group_lead_acceptance/cli_help.txt` | 2026-11-07 | C1 |
| 参数检查 | `test_reports/f40_test_adapter/group_lead_acceptance/param_checks.txt` | 2026-11-07 | C1；参数错误 exit 2 |
| group lead 验收 | `test_reports/f40_test_adapter/group_lead_acceptance/ACCEPTANCE.md` | 2026-11-07 | 含 FIX-1~5 |
| GN-004 R1 | `test_reports/f40_test_adapter/gn004/R1_review.md` | 2026-11-07 | 警示放行；无 HARD/SOFT_BLOCK |
| GN-004 R1b | `test_reports/f40_test_adapter/gn004/R1b_review.md` | 2026-11-07 | 警示放行；8 soft + O5 全关闭 |
| R1 soft 关闭证据 | 见 §九（S10/S11/文档） | 2026-11-07 | R1b 复验 |
| trial T1 | `test_reports/f40_test_adapter/trial/T1_python_ok/**` | 2026-11-07 | PASS / exe / orphans=[] |
| trial T2 | `test_reports/f40_test_adapter/trial/T2_existing_script/**` | 2026-11-07 | PASS / python / orphans=[] |
| trial T3 | `test_reports/f40_test_adapter/trial/T3_parallel/**` | 2026-11-07 | 2×PASS / 独立子目录 / orphans=[] |
| GN-004 R2 | `test_reports/f40_test_adapter/gn004/R2_review.md` | 2026-11-07 | 警示放行；C1–C12 成立；「可进入主线程 AGENTS 强化」 |

---

## 九、GN-004 R1 soft findings 关闭映射

> R1 结论 = 警示放行（无 HARD/SOFT_BLOCK）。以下 8 soft + O5 在 R1b 前逐项关闭；R1b 已独立复核为「全部已关闭」。R1b 新增低优先 N-1~N-4 由 R1c 收口。

| soft ID | R1 发现 | 关闭动作 | 证据 |
|---|---|---|---|
| **G-S1** | 四锚/note 状态互相矛盾且滞后 | group lead 更新 `topology.md` / `checklist.md` / `note.md` / `tasks.md` 状态段 | 本文件 §六 + `topology §七` + `note §一(2)`/`§四点五` |
| **G-S2** | checklist C1 声明的 `cli_help.txt` / 参数解析用例不存在 | group lead 生成 `cli_help.txt` + `param_checks.txt`；C1 证据路径修正 | `group_lead_acceptance/cli_help.txt`、`param_checks.txt` |
| **G-S3** | 六值只演练 4 值（无 FAIL / UNDECIDABLE） | writer 增 **S10**：FAIL 端到端 + UNDECIDABLE 内部错误映射纯函数 | R1b 自测 summary |
| **G-S4** | spec §5.5 批内改写无版本/旧表述留痕 | group lead 在 §5.5 加「批内修订留痕」（旧文引文 + 理由 + 依据 + 待 R1b 复核） | spec §5.5 |
| **G-S5** | H11 指向不存在的 §六.2 S1–S9 | group lead 新增 **§7.3 自测场景 S1–S11**；H11 改指向 §7.3 | spec §7.3 / H11 |
| **G-S6** | 资源门无 `BLOCKED(resource)` 端到端证据 | writer 增 **S11**：`--avail-floor-mb` 不可能值 → preflight `BLOCKED(resource)`、未 spawn | R1b 自测 summary |
| **G-S7** | ACCEPTANCE 行数不实 / 初版 artifact 被清理 | group lead 更正行数与证据路径；记录初版 run 被 writer 清理；要求后续不删证据 | `ACCEPTANCE.md` |
| **G-S8** | 缺假设清单（已验证 vs 推断）+ 重开条件 | group lead 在 `topology.md §八` 新增 A/B 假设清单 + 8 条重开条件 | topology §八 |
| **O5** | whole 墙耗尽后仍排队 spawn | writer 在 `_spawn` 前检查 whole deadline；耗尽则不 spawn、判 `TIMEOUT(whole)` | R1b 自测/代码 |
| **O8** | `.eureka/skills/**` mtime 落在 F40 窗口 | group lead 记录：内容 0 处 F40 引用；F40 未声明写 `.eureka/**`；归因 `当前不可判定`，转 R2/主线程 | 本文件 §六 |
| **O13** | 清理耗时计入 `wall_actual`，清理上限 30s | 接受并文档化：`wall_actual` 含 kill/reap 开销；清理受 `step_timeout_s` 约束 | README §6 / ACCEPTANCE |
| **N-1** | topology B6 仍写「待 S11」 | group lead 更新为「S11 + S12 均通过」 | topology §八 |
| **N-2** | `--help` / README 文案仍写 S1–S9 | writer R1c 改 S1–S12；README 补 S12 说明 | `--help` / README §7 |
| **N-3** | 两个 14 场景 run 仅引其一 | group lead 证据清单保留 `172244Z_30780` 与 `172321Z_28704` 双 run | 本文件 §八 |
| **N-4** | 运行时 RSS 阻断无端到端 | writer R1c 增 **S12**（已 spawn 后 `resource_rss_high` → kill） | S12 证据 |

---

## 十、2026-11-08 H 裁决 → 证据/状态映射（append-only）

> **性质**：证据面登记。**本批不新增运行期证据、不跑 live/测试、不改根 AGENTS/current-note**。逐项见 `ledger/w3h_f40_brief.md`。

| ID | 判据 / 口径 | 独立证据（既有或待办） | 本批判定 |
|---|---|---|---|
| **H-1** | G1–G6 接受 + G7 签收 | G1 `self_test/20261106T173336Z_31060`；G2 `trial/**`；G3 `gn004/**`；G4 四锚；G5 证据；G6 根 AGENTS §4.10/§4.13/§4.16 | **G1–G6 接受；G7 待人类（不代签）** |
| **H-2** | §4.10/§4.13/§4.16 正式全局强制 | 根 `AGENTS.md` v46 文本（已上提）；绕过适配器=违规 | **已登记效力；不改根 AGENTS** |
| **H-3** | 只阻一级事故（A） | `orphans.json` 报告；detached 红先证（后续按需）；`topology §八 B5` | **口径已定；未扩展清扫** |
| **H-4** | 资源不可验降级（C） | CLI `--allow-unknown-avail` + `degraded` 标记 + 红先证（随 N3） | **口径已定；待 N3 落地** |
| **H-5** | 无全局迁移批次（A） | 无「全局 B0/B1」排期；各支线适配记录（各 owner） | **已定形；F40 不扩权** |
| **H-6** | N0 立即 | 平台口径文本（Windows-only）；非 Windows `BLOCKED/UNDECIDABLE` | **已定形；N1–N3 后置** |
| **H-7** | R2 非 F40 | `gn004/R2_review.md` O8 判非 F40；§六残余登记 | **已登记；写者不可判定** |
| **H-8** | 统一文档引用 | 最新 self-test `173336Z_31060`=8.635s；根 AGENTS `9.567→8.635`；R2-N2 | **待主线程 closeout** |

### 10.1 硬闸门（本批）

- [ ] **不代签 G7 / 不伪造人类签收**：成立（G7 待）。
- [ ] **不宣称 F40 全局闭合**：成立。
- [ ] **不改根 AGENTS / current-note**：成立（H-2/H-8 仅登记）。
- [ ] **不跑 live / 不跑测试**：成立（本批为静态文档/口径）。
- [ ] **不实现未裁决的 O4 清扫 / O6 严格门**：成立（H-3=A / H-4=C 口径）。

### 10.2 三值

- **G1–G6 = 接受**（技术判据满足，不等于全局闭合）。
- **G7 = 人类签收待（当前不可判定为已签）**。
- **H-3/H-4/H-5/H-6/H-7 = 口径已定/已登记**。
- **H-8 = 待主线程 closeout**。
- **F40 全局闭合 = 未闭合**。

### 10.3 不宣称

接受 ≠ 闭合；签收意图 ≠ 已落签收记录；残余登记 ≠ 残余关闭；本批未新增运行期证据、未宣称任何产品 PASS。
