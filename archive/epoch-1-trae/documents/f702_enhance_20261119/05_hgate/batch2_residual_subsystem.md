# 门批 2 · 残差 / 子系统（batch2_residual_subsystem）

> **元信息**：F702 面-A · 1-05 人类门决策包 · 门批 2 ｜ 生成 `2026-11-24` ｜ 性质 = **只准备、不裁决（INV-A-3）** ｜ 消费：人类 / 面-A leader / 面-E
> **三值**：本件材料整理 = `完成`；门批 2 人类裁决 = `未开始`；相关支线（f36/f29/f39/URSL）= `未闭合`。
> **输入指针（权威选项源）**：`test_reports/s5_global_20261113/human_gates/{MANIFEST.json,f36.md,f29.md,f39.md,ursl.md}`（源叶 2026-11-13 只读材料整理；各文件自带 2–4 选项 + 影响/回退）。本件在其上做**分组 + 默认/不答后果/影响面/证据指针**结构化，不代裁、不改选项内容。

---

## 〇、范围与计数（可复算）

| 支线 | 待裁项 | 选项 | 证据源 |
|---|---|---|---|
| f36-kernel-independence | 8 | 25 | `human_gates/f36.md §1/§2` |
| f29-runtime-config | 12 | 32 | `human_gates/f29.md §1/§2` |
| f39-unified-termination | 5 | 15 | `human_gates/f39.md §1/§2` |
| ursl-undo-semantics | 4 | 12 | `human_gates/ursl.md §1/§2` |
| **本批纳入合计** | **29** | **84** | — |
| ~~f38-cui-panguan（排除）~~ | ~~15~~ | ~~45~~ | **V8 已裁 = 非本包 9-01，不纳入本批** |
| 源 MANIFEST 总计 | 44 | 129 | `MANIFEST.json totals` |

> **默认口径（全批通用）**：源 dossier 的「推荐项」= **仅建议，不代裁**；本件「默认（不答）」= **维持未闭合 / 不执行（安全默认，因各文均声明「人类裁决前任何对应动作不得执行」）**；若源给出推荐，本件在「建议方向」注明，不代表已裁。**不答后果 = 对应 blocker 维持不放行**。

---

## 一、f36-kernel-independence（8 项 / 25 选项）

> 源：`human_gates/f36.md`。整支 `未闭合`；W6 未闭合；C-f36-1 判据未闭合。

| 编号 | 问题（一句话） | 选项（compact；详见源） | 默认（不答） | 不答后果（stay blocked） | 影响面（谁被卡） | 证据指针 |
|---|---|---|---|---|---|---|
| **F36-D1** | C-f36-1 判据闭合口径 | A 分层条件批准 / B 补 RED 全量重做 / C 不批准维持未闭合 / D 推迟到 W1-β 一并裁 | 维持未闭合 | f36 W7 收口、W1-β 联合收口、对外措辞 | f36 闭合、面-A 门收口叙事 | `f36.md §2 F36-D1`；`w4p3/c_f36_1_green.json` |
| **F36-D2** | W6/W7 是否现在进 GN-004 T3 + 人类 final | A 现在收口 / B 先补 B-04/R0b 再收口 / C 暂不收口先回写锚点 | 维持未闭合 | f36 闭合登记、current-note 七字段④ | f36 闭合（主线程 G2） | `f36.md §2 F36-D2`；`w6_r/R_SUMMARY.json` |
| **F36-D3** | 形式 ack（f27/f34/桥 owner/f37）补齐 or 人类书免 | A 人类书面豁免 / B 补齐 ack 后再审 / C 部分豁免 | 维持未闭合 | GN-004 T3 结论、W6 证据可采纳性 | f36 收口证据强度 | `f36.md §2 F36-D3` |
| **F36-D4** | P-1 B7 稳定门处置（0/5、CPU 峰值 43.7%>30%） | A 追认 2026-11-08 窗口 + 记录未满足 / B 以当前严格 5/5 重评 / C 维持未满足并标残差 | 维持未满足 | f36 合规性叙事、后续窗口授权口径 | f36 合规、后续窗口门 | `f36.md §2 F36-D4`；`pre/window.md` |
| **F36-D5** | SB-B/C-01 判据补正结结论是否接受（并交 GN-004 复审） | A 接受补正 + 交 GN-004 / B 要求字节级 diff/快照后重跑 / C 暂不接受 | 维持未闭合 | 判据可信度、f36 收口依据 | f36 测试纪律、收口 | `f36.md §2 F36-D5`；`SBB_REGISTRATION.md` |
| **F36-D6** | C-f36-9（P1-4 判据级超范围）处置 | A 收窄判据另案登记 / B 重做判据并补测 kernel=null/回退口 / C 暂挂不计闭合 | 暂挂 | C-f36-9 三值、f36 全判据闭合表 | f36 判据边界 | `f36.md §2 F36-D6` |
| **F36-D7** | `asOf` 契约语义 PATCH（s0601）是否执行 | A 走 s0601 PATCH / B 不改契约仅实现兼容+锚点登记 / C 暂不处置 | 暂不处置 | C-f36-2 契约一致性、后续消费方 | 契约面（s0601/Geass） | `f36.md §2 F36-D7` |
| **F36-D8** | V2 边界确认（后续是否无需新增 V2，不换 exe/不改 `opencode/**`） | A 确认无需新增 V2 / B 现在重划 V2 scope / C 暂停一切触核动作至 V2 明确 | 维持现状（不扩大授权） | 任何后续触核动作的合法性 | 触核授权边界（面-B/门） | `f36.md §2 F36-D8` |

> **前置（源 §4，不能开）**：f36 共享核停机窗口 = 现在**不能开**（源叶硬约束）；任何新窗口须人类新授权 + 协同 ack + 资源门 + 先写 `pre/window.md`。共享面 PID 快照 2026-11-13 已旧，**新窗口必须重采**。

---

## 二、f29-runtime-config（12 项 / 32 选项）

> 源：`human_gates/f29.md`。已闭合子项 WP2/WP4/WP5/V2b 不重开；WP8 通道 B live 未跑。

| 编号 | 问题（一句话） | 选项（compact） | 默认（不答） | 不答后果 | 影响面 | 证据指针 |
|---|---|---|---|---|---|---|
| **F29-D1** | CP4 是否收口（`H-CP4-1`） | A 批准收口(已闭合) / B 补材料 / C 暂不收口 | 维持未闭合 | CP4 三值、f29 CP6 | 面-E（f29 纳入残差 3-09） | `f29.md §2 F29-D1`；`cp4_final_package.md` |
| **F29-D2** | CP4 边界强度（`H-CP4-2`：W-2/3/4 登记 or 补证） | A 接受为已登记边界 / B 要求补证 | 接受登记边界（建议）但默认不推进执行 | CP4 收口口径 | f29 残差 | `f29.md §2 F29-D2` |
| **F29-D3** | CP4 SB-B 登记（`H-CP4-3`） | A 知悉接受修正结果 / B 另立审查批复核 | 维持未闭合 | CP4 收口可信度 | f29 | `f29.md §2 F29-D3` |
| **F29-D4** | `H-3=A` 性质（`H-CP4-4`） | A 认可为推论并五处标注 / B 显式补记为逐字裁决 | 认可为推论（建议） | CP4 材料自洽 | f29 追溯 | `f29.md §2 F29-D4` |
| **F29-D5** | f29 支线级 V2 留痕范围（是否授予 WP8 触核 title 全量） | A 追认全量触核 / B 只批 WP0+非触核零核路线 / C 不批维持不覆盖 | 不批（维持） | WP8 改核路线、CP0b/FC0 | 触核授权（面-B/门） | `f29.md §2 F29-D5` |
| **F29-D6** | `F-WP8-1` 零核 vs 改核 | A 零核改动 / B 改核 prompt.ts / C 混合 | 维持 BLOCKED | WP8 执行路线、是否需 TK-10 | f29 WP8 | `f29.md §2 F29-D6` |
| **F29-D7** | `F-WP8-2` 命名系统范围（topic vs agent session） | A 统一一套 / B 两套显式分列分别闭合 / C 仅 agent session | 两套分列（建议） | WP8 覆盖面、FC8 定义 | f29 WP8/FC8 | `f29.md §2 F29-D7` |
| **F29-D8** | `F-WP8-3` 索引写者归属 | A 主进程 updateSession+workspaceSessionIndex / B 新命名 IPC / C U0 直写 | 维持 BLOCKED | 索引回填、父子链、集群树 | 面-D 集群树 | `f29.md §2 F29-D8` |
| **F29-D9** | `F-WP8-4` 命名长度口径 | A 产品口径 4–40（48 仅容忍带）/ B 以 4–48 为口径 | 维持口径待定 | 命名 checker 判据 | f29 WP8 | `f29.md §2 F29-D9` |
| **F29-D10** | `F-WP8-5` WP9 接线点 | A ApiService.fetchMessagesSummary / B sessionNaming.ts 自带 / C WP9 延后 | B（建议） | FC9、WP9 接线 | f29 WP9 | `f29.md §2 F29-D10` |
| **F29-D11** | cherry 主进程写面补列（`B-WP8-1/2/3`） | A 逐文件补列(messageThunk/SessionService/handlers/ApiService…) / B 只补索引 2 文件 / C 不补列改 U0 | 不补列（维持 BLOCKED） | WP8 执行（当前 BLOCKED） | cherry 写面授权（面-A align） | `f29.md §2 F29-D11`；`s5-finalization/cherry-write-surface.md` |
| **F29-D12** | `FC3` 是否以 WP2 IN-02 completed 回填 | A 回填已闭合 / B 保持未闭合 / C 交 GN-004 显式判定 | 保持未闭合 | CP1/WP3/FC3 三值 | f29 FC3 | `f29.md §2 F29-D12` |

> **前置（源 §4）**：cherry 主进程写面补列未做 → WP8 执行 BLOCKED（AUTH 不替代 §4.2.1 逐条列名）；f29 支线级 V2 留痕未落 → 改核路线 BLOCKED（零核不受阻）；live 窗口未开。

---

## 三、f39-unified-termination（5 项 / 15 选项）

> 源：`human_gates/f39.md`。V1/V2 已由 D-PL-2（2026-11-08）确认终态，**不重开**；剩余 V3/V5/V4 + JOINT-F34 + f34 N6/N13。

| 编号 | 问题（一句话） | 选项（compact） | 默认（不答） | 不答后果 | 影响面 | 证据指针 |
|---|---|---|---|---|---|---|
| **F39-D1** | V3：是否批准「聚合/guard 落地」前置包 | A 批准前置包 / B 先只批 f34 ack+四覆盖重算 / C 暂缓 WP5 | 暂缓（WP5 BLOCKED） | WP5 开工、guard 归并实现 | 面-E（3-08 F39） | `f39.md §2 F39-D1` |
| **F39-D2** | 是否签发 JOINT-F34 联合令牌（f34 交错段写权） | A 签发（逐段列名）/ B 仅 f39 只读不改 f34 / C 暂不签 | 暂不签 | WP5/WP8-R、`buildHumanTerminalRecord`/`stopGovernanceChild` 改动 | 跨支线写权（f34↔f39） | `f39.md §2 F39-D2` |
| **F39-D3** | V5：是否批准 f27 F3/V10.3 冻结 UI 变更（单按钮，去 node/subtree 二选一） | A 批准 + f27 owner ERRATA / B 保持二选一 / C 推迟到 f27 owner 完成 | 维持冻结面（不批准） | WP4/WP9 UI 实现 | 面-D 渲染 / 面-E | `f39.md §2 F39-D3` |
| **F39-D4** | V4：人类终验（体验/价值）是否通过 | A 批准 / B 有条件批准（列可机判条件）/ C 不批准 | 不批准 | CP6、f39 闭合 | 面-E 座签 | `f39.md §2 F39-D4` |
| **F39-D5** | f34 `N6`/`N13` 与 `C-f34-3` 双态处置 | A 维持待裁不退役+C-f34-3 记未达成 / B 退役 N6/N13 / C 转 W1-β 一并裁 | 维持待裁 | WP5、f34 ERRATA、W1-β 收口 | f34↔f39 证据语义 | `f39.md §2 F39-D5` |

> **前置（源 §4）**：§4.2.1 逐条补列 f39 写面**未做（主线程）** → WP3/WP4/WP5 BLOCKED；f34 owner ack + JOINT-F34 未取得；f27 owner ack + 四锚 ERRATA 未取得；live 窗口未开。

---

## 四、ursl-undo-semantics（4 项 / 12 选项）

> 源：`human_gates/ursl.md`。V-URSL-1（已批 2026-11-04）/ V-URSL-3（已裁 C 2026-11-05）/ H-1~H-6（采用）**不重开**；只列剩余。

| 编号 | 问题（一句话） | 选项（compact） | 默认（不答） | 不答后果 | 影响面 | 证据指针 |
|---|---|---|---|---|---|---|
| **URSL-D1** | 是否批准 V-URSL-2（`public/schema` `sa` description PATCH，s0601） | A 批准 PATCH 走 s0601 / B 暂不 PATCH 在 f38 `_contract` 登记差异 / C 合并到下次 public 批量 | 暂不 PATCH | public 契约一致性、F38 桥接口文档 | 契约面（s0601/Geass） | `ursl.md §2 URSL-D1` |
| **URSL-D2** | 是否确认 C-01~C-03 状态归一规则（append-only 较新记录优先） | A 认可 + G2 append 同步 / B 重签全部 / C 维持当前不可判定 | 维持当前不可判定 | 四锚/G2 回写、URSL 全局状态可判定性 | URSL 状态可判、G2 | `ursl.md §2 URSL-D2` |
| **URSL-D3** | P5.3 终验 [V] 是否通过（六场景+终验包） | A 批准 / B 有条件批准 / C 不批准 | 不批准 | CP-5、URSL 闭合 | 面-E 座签 | `ursl.md §2 URSL-D3` |
| **URSL-D4** | P2c/P5 live MDLT 窗口是否授权 | A 批准单窗 live（offset+attach 只读+F40+时限）/ B 只批只读静态 / C 不批 | 不批 | P2c/P5 live 证据、终验前置 | 面-E live 装置 | `ursl.md §2 URSL-D4` |

> **前置（源 §4）**：F38 `_contract.md` 登记 `cui.control/1.1.0`/`cui.undo/1.0.0` **未做（F38 owner）**；module0 桥注册 `/undo` `/recovery` 未做；session 腿真实 F28 执行器未做；public PATCH 未做；live 窗口未开。

---

## 五、显式「不纳入本批」：f38 判官系统

| 项 | 依据 | 处置 |
|---|---|---|
| **f38-cui-panguan-system（含 Rb+）/ MANIFEST 的 `f38_v1_550k`（15 项 / 45 选项）** | **V8 已裁（2026-11-24）= 非本包，独立隔壁 9-01** | **不纳入门批 2、不纳入 F702 V1、不阻塞**。本包不列其选择题，不重开其裁决材料（源 `human_gates/f38_v1_550k.md` 仍保留于证据域，作隔壁登记） |

---

## 六、本批待裁计数（可复算断言）

- 纳入待裁项 = **29** = f36(8) + f29(12) + f39(5) + ursl(4)。
- 纳入选项 = **84** = 25 + 32 + 15 + 12。
- 排除 = f38（15 项 / 45 选项）。
- 源总计 = 44 / 129（`MANIFEST.json`）；44−15=29，129−45=84 ⇒ 自洽。任一不符 → 本包该段记 `当前不可判定`。

> 本件**不裁决、不宣称 f36/f29/f39/URSL 任一闭合**；证据快照 = 2026-11-13，裁决若要求 live/新窗口须重采（`MANIFEST.shared_surface_readonly_snapshot`）。
