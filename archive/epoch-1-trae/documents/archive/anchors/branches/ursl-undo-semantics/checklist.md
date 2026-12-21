# URSL · 统一撤销语义层 —— 证据面（checklist.md）

> **锚位**：URSL 的**四锚点之「证据面」**（定形=spec.md / 结构=topology.md / 执行=tasks.md / 证据=本文件），另有 `note.md`。
> **读者**：GN-004、人类、接续者。**本文件只登记判据→证据映射、三值、红先证/器械自检要求、重开条件；不重复 spec/topology 正文。**
> **三值状态**：**未闭合**。P0 只完成规划面；U2–U12 未闭合。
> **当前执行态（2026-11-05）**：T2-R6 / P2c / P3.2 执行态完成；URSL 整体未闭合；GN-004 回修批进行中。
> **口径**：勾选 ≠ 闭合；闭合 = 判据 + 独立证据 + 三值标记 + （必要时）GN-004/人类。

---

## 一、闭合判据 ↔ 工作包双向覆盖（无漏无余）

### 1.1 判据 → 工作包（无漏）

| 判据 | 承载 WP | 证据落点 |
|---|---|---|
| **U1** 四锚/术语单点 | P0.1–P0.6（P4.1 仅复核） | 本目录（7 个 DTO 均 grep） |
| **U2** 语义契约冻结 | P0.1, P1b-1, P4.1, P4.3 | spec §四 + `contract/` + `p1b-1/` |
| **U3** 意图分类/τ | P0.1, P2a-1, P2c-1 | `p2a_compiler_20261104/`, `p2c-1/` |
| **U4** 覆盖承诺分层 | P0.1, P1a-4, P2a-1, P2c-1 | `p1a-4/`, `p2a_compiler_20261104/`, `p2c-1/` |
| **U5** 双腿/单收据 | P2b-1 | `p2b-1/` |
| **U6** 补偿/守卫/verify/幂等/capability 单次 | P1a-1, P1a-2, P1b-1, P1b-2, P2c-2 | `p1a-*/`, `p1b-*/`, `p2c-2/` |
| **U7** 残留/OUT_OF_SCOPE 单列 | P1a-4, P2a-2, P2c-1, P5.1 | `p1a-4/`, `p2a-2/`, `p2c-1/` |
| **U8** 认知投影/supersede | P2b-3, P2b-4, P2c-1, P4.2, P5.1 | `p2b-3/`, `p2b-4/`, `p2c-1/` |
| **U9** append-only/DAG | P1a-3, P1b-2 | `p1a-3/`, `p1b-2/` |
| **U10** 事务式完成语义 | P1a-2, P1a-3, P1b-2, P2b-1 | `p1a-*/`, `p1b-2/`, `p2b-1/` |
| **U11** 保留/GC/redo/compact/fork/terminal | P1a-5, P1b-2, P2a-1, P2b-2, P2b-3, P2b-4, P2c-2, P5.1 | `p1a-5/`, `p2b-*/`, `p2c-2/` |
| **U12** 边界不混同 | P3.2, P4.1, P4.2, P4.3（P3.1 仅提供旁路反例，不计判据） | `p3.2/` + s0601 + `p4.3/` |

### 1.2 工作包 → 判据（无余）

| WP | 至少承载 |
|---|---|
| P0.1 | U1, U2, U3, U4 |
| P0.2 | U1 |
| P0.3 | U1 |
| P0.4 | U1 |
| P0.5 | U1 |
| P0.6 | U1 |
| P1a-1 | U6 |
| P1a-2 | U6, U10 |
| P1a-3 | U9, U10 |
| P1a-4 | U4, U7 |
| P1a-5 | U11 |
| P1b-1 | U2, U6 |
| P1b-2 | U6, U9, U10, U11 |
| P2a-1 | U3, U4, U11（编译器内核） |
| P2a-2 | U7 |
| P2b-1 | U5, U10 |
| P2b-2 | U11 |
| P2b-3 | U8, U11 |
| P2b-4 | U8, U11 |
| P2c-1 | U3, U4, U7, U8 |
| P2c-2 | U6, U11 |
| P3.1 | 旁路（为 U12 提供边界反例，不计 URSL 判据） |
| P3.2 | U12（DR 面） |
| P4.1 | U1, U2, U12 |
| P4.2 | U8, U12 |
| P4.3 | U2, U12 |
| P5.1 | U7, U8, U11 |
| P5.2 | 终验验证（不新增承载） |
| P5.3 | 终验验证（不新增承载） |

> **结论**：U1–U12 均有承载；除 P3.1（旁路）外每个 WP 至少承载一条 U。**P5.2/P5.3 是终验验证者，不新增承载**（避免把「验证全部」误写成「承载全部」）。**P0 只可宣称 U1 候选达成；U2–U12 未闭合。**

---

## 二、逐 WP 闭合证据（最低要求）

| WP | 必须交出的证据（路径） | 不得宣称 |
|---|---|---|
| P0 | 五档 + 术语 grep + F1–F9 对照 + U↔WP 双向表（本文件） | 不得宣称 U2–U12 闭合 |
| P1a-1 | 进程重启 undo 成功日志 + before OID 读取 + recovery | 不得声称 fresh-process 已支持（未取证前） |
| P1a-2 | protected 注入用例 + 全 skipped → partial + OID 统一 + 守卫假阴性 0 | 不得声称 coverage 已全对（仅本叶范围） |
| P1a-3 | DAG 结构快照 + 旧分支保留 + 分叉/重做用例 | 不得声称 F38 全 DAG 已闭合 |
| P1a-4 | residue 分类表 + receipt 双字段 + append-only 断言 | 不得把 OUT_OF_SCOPE 写成 verdict/partial |
| P1a-5 | GC 后 redo + keep-set 快照 | 不得声称 retention 全策略已验 |
| P1b-1 | control API 形状 + 六方法不破 + 异常映射 | 不得声称 URSL 已集成 |
| P1b-2 | URSL-FC30 判据表 + 红先证两跑 + 故障注入 | 不得声称 FC27 已实测 |
| P2a-1 | τ 真值表 + R/D 性质测试 + 12 能力映射表 + 幂等类矩阵 | 不得另立能力名/第二套定义 |
| P2a-2 | 收据字段说明 + 样例（机器+人话） | 不得声称 UI 已实现 |
| P2b-1 | 双腿计划 + 单收据 + 单腿失败反例 | 不得声称 F28-C2/C3/C4 已闭合 |
| P2b-2 | 对称 redo receipt + 旧分支切回 | 不得声称 redo 全场景已验 |
| P2b-3 | 重展开原文 + 摘要 superseded + 上下文 OUT_OF_SCOPE | 不得把摘要当原文 |
| P2b-4 | abandoned 标记 + 可恢复 + 不删除 | 不得声称分叉清理已完成 |
| P2c-1 | 菜单项集合 + 接线 mock 断言 + DOM 锚 | 不得以 UI 点击代替行为链 |
| P2c-2 | 三处同键 + 重复触发同 receipt + 无第二次副作用 | 不得只证单层幂等 |
| P3.2 | DR 七项：目标 MD5/邻域/applied==affected/capability/tombstone/journal-ROOT/coverage（+ safe(τ)/quarantine/redo/RTO-SA null）→ `test_reports/ursl/p3_2_dr_20261105/**`（§二十二） | 不得写成 undo 验收；不得声称 FC27 已实测 |
| P4.1 | schema 模板 + 合法/非法载荷双跑 + 三层投影 | 不得复制值 |
| P4.2 | s0601 记录 + public 指纹 | 不得声称未批准可改 |
| P4.3 | 方案对比 + 单通道证明 | 不得先建通道 |
| P5.1 | 收据 UI 证据 + OUT_OF_SCOPE 醒目 + redo 可达 | 不得以机器绿代替人类观感 |
| P5.2 | 六场景人类记录（B-1/2/4/5/6/7）+ 四值 | 不得把 BLOCKED/UNDECIDABLE 写成 PASS |
| P5.3 | 终验包 + GN-004 + [V] | 不得代 GN-004/人类 |

---

## 三、三值检查点

> 三值 = `已闭合` / `未闭合` / `当前不可判定`。**不得降级为二值。**

| 检查点 | 时点 | 通过条件 | 不通过 |
|---|---|---|---|
| **CP-0** | P0 完成 | 五档 + U1 + GN-004 T1 + V-URSL-1 呈递 | P0 未闭合；不得进 P1 |
| **CP-1a** | P1a 完成 | 5 叶各自证据 + 无文件覆盖 + **「G8 不改 journal schema」已实证（否则 P1a-1/P1a-4 串行）** | 任一叶失败 → 回退该叶；P1b 不启动 |
| **CP-1b** | P1b 完成 | G9 + URSL-FC30 + 红先证 | 不得进 P2b 双腿 |
| **CP-2a** | P2a 完成 | 编译器落位已裁（H-2）+ 内核 + 映射 + receipt 设计 | 不得进 P2c |
| **CP-2b** | P2b 完成 | V-URSL-3 裁决记录（裁决可为「不新建通道，仅用 in-process facade」）+ 双腿/redo/compact/fork | 不得进 P2c |
| **CP-2c** | P2c 完成 | UI + 跨层幂等 | 不得进 P5 |
| **CP-3.2** | P3.2 完成 | DR 七项 | 不得进 P5 |
| **CP-4** | P4 完成 | 模板 + （条件）public/传输 | 不得进 P5 签收 |
| **CP-5** | P5 完成 | 六场景人类 + [V] | 不签收 |
| **CP-G2** | V-URSL-1 后 | 主线程已更新 `current-note.md` 七字段 + 闭合登记 | 不得宣称全局闭合 |

**双检查点规则**：同一 U 在连续 2 个检查点仍 `当前不可判定` → 必须经人类信号（question，主线程）上报；不得沉默搁置。

---

## 四、红先证 / 器械自检要求

### 4.1 红先证（两跑制，强制）

> 任何**新增或修改**的判据，在判绿前必须先证明能红：**RED = 反事实断言（期望 `AssertionError`）** + **GREEN = 正向断言**。两者同时成立才判「判据非恒真」。

| 判据 | RED（反事实） | GREEN（正向） |
|---|---|---|
| U1 术语单点 | 在第二个文件重复定义 `UndoReceipt` → grep 对账失败 | 只用引用通过 |
| U2 契约冻结 | `mode=restore` / `kind=disaster` / 用 `UndoIntent` 表达 DR / `verdict` 与 `target.coverage` 混名 → 断言失败 | 非法载荷双拒绝 + 字段分离通过 |
| U3 τ 选择 | 故意选最近快照而非最近安全祖先 → 断言失败 | 选择安全祖先通过 |
| U4 OUT_OF_SCOPE 不降级 | 把 OUT_OF_SCOPE 计入 `partial` 或阻断 → 断言失败 | 单列且 verdict 不变通过 |
| U5 双腿 | 一条腿失败但 receipt 报 `complete`；或同一 revert 产出两个 plan/receipt → 断言失败 | 两腿状态如实 + 单 plan/单 receipt 通过 |
| U6 守卫 | 忽略 `expected_post_image` 强写 → 断言失败 | 冲突不覆盖通过 |
| U7 residual 分列 | 把 `OUT_OF_SCOPE` 放进 `residuals` → 断言失败 | 两字段分离通过 |
| U8 锚点不重写 | 修改锚点原文 → 断言失败 | 只追加 supersede 通过 |
| U9 DAG | 删除旧分支 → 断言失败 | 旧分支保留通过 |
| U10 skipped 降级 | 全 skipped 仍报 `complete` → 断言失败 | 报 `partial` 通过 |
| U11 GC/terminal | GC 删除 receipt/open branch 后 redo 失败；或无 tombstone 仍猜恢复 → 断言失败 | redo 成功；无 tombstone 判 undecidable 通过 |
| U12 边界 | 把 i18n 当 undo；把 DR 当 undo；接受 `UndoIntent.mode=restore` → 断言失败 | 分列证据 + 非法载荷拒绝通过 |

**记录**：每条红先证须落 `red_first.json`/`red_first.txt`（命令 + 输出 + 时间）；缺失即该判据不得判绿。

### 4.2 器械自检（观测动作发生性）

> 机测的红/绿只有在「观测动作确实发生」的前提下才等于被测对象的红/绿。每案报结论前必须提交自检证据；任一项不成立 → `UNDECIDABLE`，不得报产品红/绿。

| 类型 | 自检项 | 失败后果 |
|---|---|---|
| reload 类 | `timeOrigin` 已变 + `nav_type=reload` | `UNDECIDABLE` |
| DOM 类 | 目标锚点 `querySelector` 命中数 > 0 | `UNDECIDABLE`（**不得报渲染缺陷**） |
| 注入类 | 注入内容在核侧可检索到 | `UNDECIDABLE` |
| 进程类 | 目标 PID / 端口 owner 与预期一致（IPv4/IPv6 双栈全 owner 去重；禁 `Select -First 1`） | `BLOCKED`/`UNDECIDABLE` |

**已知器械假红反例（不得重蹈）**：D-B5-1（selector 永不匹配 + 判据混同）；D-3a'（`localhost:517` ≠ `127.0.0.1:5173` → reload 被吞）。全部按 `10_机器活测与对账手册.md` 处理。

### 4.3 新判据登记

新增/修改判据必须同时登记：判据 ID、RED 命令、GREEN 命令、器械自检项、失效条件。缺一即不得进入绿灯集。

---

## 五、双通道闸门（全绿才进人类活测）

| 通道 | 范围 | 通过标准 | 未过 |
|---|---|---|---|
| **A（过饱和机械化）** | L0–L5；契约/属性/集成/性能/故障/并发/安全 | 每边界契约最低层钉一次；每用户可见流程一条黄金路径；每类故障一个注入；红先证齐全 | 不得进人类活测 |
| **B（MDLT v2）** | 提示词注入 → 端到端行为链；八场景机测全集（7 undo + 1 DR）；P5 人类六场景 | 前置门 PASS + 器械自检 PASS + 逐环判据 PASS；四值登记 | 不得进人类活测 |

**纪律**：

- 缺通道 B 设计 = 计划不完整；执行后补 = 流程违规（登记 note）。
- `BLOCKED`/`UNDECIDABLE` 不得写成产品红/绿；单案 ≤120s（外层 ≤5min）；无窗；不碰共享核/桥。
- 单次测试 ≤5min；超时即停，不得以「窗口难等」放行。

---

## 六、[V] 节点与人类裁项

### 6.1 [V]（双重闸门）

| # | 节点 | 状态 | 证据 |
|---|---|---|---|
| **V-URSL-1** | P0 语义契约冻结（含 H-1 `OUT_OF_SCOPE` 首版 + H-2 落位） | 待呈递 | 五档 + GN-004 T1 + F1–F9 对照 + H-1/H-2 |
| **V-URSL-2** | 契约边界 / public 暴露 | 待条件触发 | P4.1 + s0601 包 |
| **V-URSL-3** | 跨模块传输架构分叉 | 待条件触发 | P4.3 方案对比 |
| **V-URSL-4** | 一等撤销体验终验 | 待 P5 | 六场景人类 + 终验包 |

### 6.2 需人类裁项

| # | 裁项 | 状态 | 默认建议（未批不执行） |
|---|---|---|---|
| H-1 | `OUT_OF_SCOPE` 首版边界 | 待裁 | 外部已发生副作用 / 已生效承诺 / 审计 / 已耗成本；其余 COVERED |
| H-2 | URSL 落位（**V-URSL-1**）+ 跨模块传输（**V-URSL-3**） | 落位待 V-URSL-1；传输待 V-URSL-3 | 模块3 纯语义 + `cui.control`；不开新通道 |
| H-3 | UI 延迟目标 | 待裁 | 动作 <1s / 检查点 <5s；不与 FC27 混用 |
| H-4 | 压缩后模型上下文丢失归类 | 待裁 | `OUT_OF_SCOPE(OBS/COST)` |
| H-5 | 跨会话/共享面审批细则 | 待裁 | 本地自由；跨面 capability + 审批 |
| H-6 | 撤销是否自动写锚点 | 待裁 | **不自动**；只追加 receipt 引用 |

> V/H 未决时，相关 WP 保持 `未开始` 并置门状态 `BLOCKED(need_human_decision)`（计划门，非执行 DTO）；**逐 WP 门表 = `tasks.md §1.1`**；不得以默认建议冒充已裁。

---

## 七、重开条件

| 触发 | 动作 |
|---|---|
| V-URSL-1 未批/裁决变化 | 冻结 P1；重评 U1–U12 |
| F1–F9 任一变化 | 重评 U3/U4/U8/U11 与 P1/P2 |
| `OUT_OF_SCOPE` 白名单变化 | 重评 U4/U7 与八场景 |
| F38 V1/V1.2 范围变化 | 重评 P1a/P1b 与 U6/U9/U10 |
| F28 I4/令牌变化 | 重评 P2/P4 |
| 跨模块传输裁决变化 | 重评 V-URSL-3/P4.3/P2c |
| 发现需自建机制 | **阻断**；回 UM-1/UM-3 |
| 共享面冲突 | `cross-branch-coordination`；不私了 |
| 资源不足 | 减宽/串行；不删语义层 |

---

## 八、锚点闭合校验清单（交付前）

- [ ] `spec.md` / `topology.md` / `tasks.md` / `checklist.md` / `note.md` 五档在盘。
- [ ] 术语只定义一次（`UndoIntent/Plan/Receipt/Residual/BlockedOutcome/RestoreIntent/RestoreReceipt` 仅在 spec §四；他处只引用）。
- [ ] F1–F9 逐条落入 `note.md §二`，且与推演 §十一一致。
- [ ] U1–U12 ↔ WP 双向覆盖无漏无余（本文件 §一）。
- [ ] 每个 U 有证据落点；每个**承载 WP** 至少承载一条 U（P5.2/P5.3 为终验验证者，不计承载）。
- [ ] 双通道计划含前置门/动作-读回/止损/四值/八场景机测全集与六场景人类。
- [ ] 红先证与器械自检要求已入计划（不是执行后才补）。
- [ ] 本会话未写产品码/public/cherry/F28/F38/S5 四锚；`current-note.md` 23:52 URSL 块非本会话写入（归属待主线程确认）。
- [ ] 未起 dev、未碰共享核/桥、未 git。
- [ ] GN-004 T1 结论已登记（或明确「未执行，当前不可判定」）。
- [ ] G2 closeout：主线程已更新 `current-note.md` 七字段 + 闭合登记（或 `G2=N/A` + 理由）。
- [ ] V-URSL-1 已呈递（或明确「未呈递」）。

---

## 九、P0 自检（候选，不代 GN-004）

| # | 检查 | 结论 |
|---|---|---|
| 1 | 五档齐备 | 是（P0 在盘） |
| 2 | 术语单点 | 是（spec §四） |
| 3 | F1–F9 逐条登记 | 是（note §二） |
| 4 | U↔WP 双向 | 是（§一） |
| 5 | 双通道计划完整 | 是（tasks §三） |
| 6 | 红先证/器械自检要求 | 是（§四） |
| 7 | 写边界合规 | 是（仅本目录 + `.trae/documents/`） |
| 8 | 未越级宣称闭合 | 是（U2–U12 未闭合） |
| 9 | 未代 GN-004/人类 | 是（V-URSL-1 待呈递） |
| 10 | 本会话未写产品/public/F28/F38/锚点；current-note 中的 URSL 状态块（mtime 23:52）归属待确认 | 是（本会话） |

> **本自检不是 GN-004 审查**；GN-004 T1 由独立子代理执行，结论另记 `note.md §三`。

---

## 十、交接状态（三段）

- **(1) 工程过程**：P0 五档 + 变更档；判据↔WP 双向；双通道/红先证/器械自检要求落盘。
- **(2) 交接状态**：**P0 规划面完成候选**；U1 候选；U2–U12 未闭合；P1–P5 未开工。三值 = `未闭合`。
- **(3) 最终结果**：本文件 + 四锚 + note；本会话未写产品码/public/cherry/F28/F38/S5 四锚；current-note 中的 URSL 状态块（mtime 23:52）归属待确认；未起 dev/碰共享面/git。

---

## 十一、P4.1 契约模板执行记录（append-only，2026-11-05）

> 叶：P4.1「契约模板」（W1-P4a）。**本记录只追加，不改既有判据与三值口径。** 本叶不自报 `task_id`（由上级登记）。

### 11.1 产物

| # | 产物 | 路径 | 状态 |
|---|---|---|---|
| 1 | UndoIntent schema | `.trae/specs/ursl-undo-semantics/contract/undo_intent.schema.json` | 在盘 |
| 2 | UndoPlan schema | `.trae/specs/ursl-undo-semantics/contract/undo_plan.schema.json` | 在盘 |
| 3 | UndoReceipt schema | `.trae/specs/ursl-undo-semantics/contract/undo_receipt.schema.json` | 在盘 |
| 4 | RestoreIntent schema | `.trae/specs/ursl-undo-semantics/contract/restore_intent.schema.json` | 在盘 |
| 5 | RestoreReceipt schema | `.trae/specs/ursl-undo-semantics/contract/restore_receipt.schema.json` | 在盘 |
| 6 | Residual schema | `.trae/specs/ursl-undo-semantics/contract/residual.schema.json` | 在盘 |
| 7 | 校验工具 | `.trae/specs/ursl-undo-semantics/contract/validate_contracts.py` | 在盘 |
| 8 | 正/反样例 | `.trae/specs/ursl-undo-semantics/contract/fixtures/**`（36 个） | 在盘 |
| 9 | public 落位计划（未执行） | `.trae/specs/ursl-undo-semantics/contract/PUBLIC_LANDING_PLAN.md` | 计划态 |

### 11.2 校验证据

- 命令：`python .trae/specs/ursl-undo-semantics/contract/validate_contracts.py --json-out test_reports/ursl/p4_1_contracts_20261104/validate_result.json`
- 结果（**历史快照**）：schema meta **PASS（0 errors）**；正样例 **11/11 passed**；反样例 **25/25 rejected**；红先证 **PASS（counterfactual=25，harness_can_red=True）**；总体 **PASS**。
- **当前基线（统一引用 `test_reports/ursl/p2b_20261105/validate_result.json`）**：positive **25/25** / negative **45/45**。上列 11/11、25/25 为历史快照，不得作为当前计数。
- 证据：`test_reports/ursl/p4_1_contracts_20261104/{validate_result.json, red_first.json, SUMMARY.md, commands.txt}`。

### 11.3 三值

| 项 | 三值 | 说明 |
|---|---|---|
| P4.1 模板 + 校验 | **已完成（执行态）** | 6 模板 + 工具 + 36 fixtures + 证据在盘；待上级验收 |
| U2 语义契约冻结 | **未闭合** | P4.1 只完成结构模板；U2 还依赖 P1b-1 与 P4.3 |
| public 暴露 | **未触发** | V-URSL-2 未批准；`public/` 逐字节未变 |
| U1–U12 | **未闭合** | 本叶不改变 P0 三值口径 |

### 11.4 未含 / 后续

1. `BlockedOutcome` schema（`eureka.undo.blocked/1`）**未在本批 6 模板内**；若 V-URSL-2 前需 public 落位，应追加批补齐，或人类明确本批不落。
2. V-URSL-2 public 暴露：见 `PUBLIC_LANDING_PLAN.md`；本叶未执行。
3. V-URSL-3 跨模块传输：未裁；与本批结构模板无冲突。
4. 消费者投影（TS 类型/编译器 DTO）由 P2a-1/P2b/P2c 接线，本叶不做。

### 11.5 边界合规

- 只写：`contract/**`、`test_reports/ursl/p4_1_contracts_20261104/**`、URSL 锚点（checklist/note/tasks）、`.trae/documents/20261105_模块0_URSL契约模板P4.1.md`。
- 未写：`public/**`、模块3/模块14/cherry、F28/F38 既有锚点、`current-note.md`、S5 四锚。
- 未做：起 dev、碰共享核 4096 / 桥 8770、git。

---

## 十二、P2a-1 编译器内核 + 能力映射执行记录（append-only，2026-11-05）

> 叶：P2a-1（W1-P2a）。**只追加；不改既有判据与三值口径。** 本叶不自报 `task_id`（由拉起方登记）。

### 12.1 产物

| # | 产物 | 路径 | 状态 |
|---|---|---|---|
| 1 | DTO + 输入视图 | `modules/模块3_控制面闸门/undo_semantics/dto.py` | 在盘 |
| 2 | 12 能力映射 + fail-closed | `modules/模块3_控制面闸门/undo_semantics/mapping.py` | 在盘 |
| 3 | 编译器（τ/R/D(R)/X/legs/plan） | `modules/模块3_控制面闸门/undo_semantics/compiler.py` | 在盘 |
| 4 | 收据编译（verdict/noop/confirm） | `modules/模块3_控制面闸门/undo_semantics/receipt.py` | 在盘 |
| 5 | append-only 残留账本 | `modules/模块3_控制面闸门/undo_semantics/residue.py` | 在盘 |
| 6 | 测试 6 文件 | `modules/模块3_控制面闸门/test_undo_semantics_*.py` | 在盘 |

### 12.2 证据

- GREEN：**98 passed / 12 skipped**；收集 **110**；模块3 回归 **477 passed / 16 skipped**。
- RED：**12 failed（按设计）/ rc=1**；红先证两跑成立。
- 器械自检：`collected>0` / GREEN all pass / RED all fail as designed / 6 files exist → `PASS`。
- 契约兼容：6 类 DTO 投影对 P4.1 `contract/*.schema.json` 全部通过（含 `additionalProperties:false`）。
- 证据：`test_reports/ursl/p2a_compiler_20261104/{SUMMARY.md,scenario_coverage.md,green.txt,red_first.txt,red_first.json,self_check.json,capability_matrix.json,contract_compat.json,collect_only.txt}`。

### 12.3 三值

| 项 | 三值 | 说明 |
|---|---|---|
| P2a-1 实现 + 本叶自测 | **已闭合（本叶范围）** | 代码/测试/证据在盘 |
| U3 意图分类/τ | **未闭合** | 待独立 GN-004 / 上级复核 |
| U4 覆盖承诺分层 | **未闭合** | 同上 |
| U11 保留/redo/compact/fork/terminal（编译器侧） | **未闭合** | GC/持久化/执行归 P1/P2b |
| P2a-1 整体 | **未闭合** | 未越级宣称闭合 |

### 12.4 未含 / 残余

1. 真实 F38 DAG 集成（P1a-3）；本叶用合成 `CheckpointView`。
2. F38 签发 `capability_id`（P1b-1/P2b-1）；本叶只产确定性语义 ID。
3. `cui.undo/1.0.0` 传输 / V-URSL-3；本叶未建通道。
4. 执行期 verify/守卫写入（P1/P2b）；本叶只产 `expected_post_image`。
5. 从 checkpoint 变更自动推导 cognitive refs（P2b-3/4）；本叶从 `ChangeRecord` 读取。























---

## 十三、P0 修复 / 单编译器重构证据（append-only，2026-11-05）

> **本节只登记证据与三值；不得据此宣称 P0/URSL 闭合。** 待主线程再拉 GN-004 T2。

### 13.1 判据 → 证据

| 判据 | 证据 | 三值 |
|---|---|---|
| P0-4 单一编译器 | `test_cui_ursl_p0_repair.py::P04SingleCompilerTests`（raw intent refused；plan executed；source 无 intent 字段）；`p2a_p0_green.txt` | 未闭合 |
| P0-1 `R ⊆ scope(I)` | `test_undo_semantics_p0_repair.py::P01ScopeSubsetTests` | 未闭合 |
| P0-2 `applied ⊇ R ∪ D(R)` | `P02AppliedCoverageTests` | 未闭合 |
| P0-3 `out_of_scope` 只追加 | `P03OutOfScopeAppendOnlyTests` | 未闭合 |
| P0-5 同分支旧 checkpoint / restore 非 head | `P05OldCheckpointAndRestoreTests` | 未闭合 |
| P0-6 residue 按 root/seq/session 过滤 | `P06ResidueFilterTests` | 未闭合 |
| P0-7 G10 marker + retention 生产 | `P04SingleCompilerTests`（marker `receipt_id/keep_class/open_branch` + `keep_set.stats.pinned`） | 未闭合 |
| G1 per-checkpoint reverse delta | `test_per_checkpoint_reverse_delta_differs` | 未闭合 |
| Recovery profile / safe oracle / 无风险分级 | `RecoveryProfileTests` | 未闭合 |
| 单一调用链（P2a → F38 → P2a） | `test_undo_semantics_orchestrator.py`（5）+ `P2aToF38ChainTests` | 未闭合 |
| git 式保留分级 | `GitRetentionTests`（linear / small cold / large drop / receipt+open branch 永不 drop） | 未闭合 |
| CUI 命令 / 阻塞 / 抢占 | `CuiRecoveryTests` + `CuiCommandSurfaceTests` | 未闭合 |

### 13.2 回归与红先证

- 模块3：`499 passed / 16 skipped`（`m3_full_regression.txt`）；P2a 原 98 不回归。
- F38：`249 passed / 113 subtests`（`f38_full_regression.txt`）；P1 原 231 不回归。
- 红先证：`red_first_run.txt`（RED = 反事实断言期望 `AssertionError`；GREEN = 正向断言）。
- 器械自检：`p0_selfcheck.json`（journal 增长 / marker 存在 / 文件恢复）。

### 13.3 三值

| 项 | 三值 | 说明 |
|---|---|---|
| P0-1…P0-7 修复 | **未闭合** | 实现 + 本批证据在盘；待 GN-004 T2 |
| Recovery profile | **未闭合** | 同上 |
| P0-4 单编译器重构 | **未闭合** | F38 已不再编译 intent；待独立复核 |
| URSL 整体 | **未闭合** | 不越级宣称闭合 |

### 13.4 残余

1. 传输层 V-URSL-3 未裁；当前 in-process `PlanExecutor` 注入。
2. P2a `BlockedOutcome` schema 仍未在 P4.1 六模板内（既有 P4.1-O1）。
3. Recovery 的 RTO/SA 实测值未接 F38 FC27 实测；当前只承载字段。
4. cognitive refs 自动推导、F28 能力接线（P2b/P2c/P5）未开始。
5. 跨进程幂等当前由 F38 `undo_execution` journal 承载（旧 `undo_receipt` 不再是 F38 幂等索引）；P2b/V-URSL-3 时统一 receipt store。

---

## 十四、P4.1 契约扩展执行记录（append-only，2026-11-05）

> 叶：P4.1 契约扩展（W1-P4a 追加）。**只追加；不改既有判据与三值口径。** 本叶不自报 `task_id`（由上级登记）。未写 `public/`、未改产品代码。

### 14.1 产物

| # | 产物 | 路径 | 状态 |
|---|---|---|---|
| 1 | BlockedOutcome schema（新增） | `.trae/specs/ursl-undo-semantics/contract/blocked_outcome.schema.json` | 在盘 |
| 2 | RecoveryIntent schema（新增） | `.../contract/recovery_intent.schema.json` | 在盘 |
| 3 | RecoveryReceipt schema（新增） | `.../contract/recovery_receipt.schema.json` | 在盘 |
| 4 | retention tier schema（新增） | `.../contract/retention.schema.json` | 在盘 |
| 5 | UndoIntent 增 `policy.priority` | `.../contract/undo_intent.schema.json` | 在盘 |
| 6 | 校验工具扩展（10 schema + 新 meta 断言） | `.../contract/validate_contracts.py` | 在盘 |
| 7 | 新 fixtures（29 个：正 9 / 反 20） | `.../contract/fixtures/**` | 在盘 |
| 8 | DTO↔schema 对齐证明（只读） | `test_reports/ursl/p4_1_contracts_20261104/alignment_check.py` | 在盘 |
| 9 | public 落位计划更新 | `.../contract/PUBLIC_LANDING_PLAN.md`（10 模板；V-URSL-2 条件） | 计划态 |

### 14.2 校验证据

- 命令：`python .trae/specs/ursl-undo-semantics/contract/validate_contracts.py --json-out test_reports/ursl/p4_1_contracts_20261104/validate_result.json`
- 结果（**历史快照**）：schema meta **PASS（0 errors）**；正样例 **20/20 passed**；反样例 **45/45 rejected**；红先证 **PASS（counterfactual=45，harness_can_red=True）**；总体 **PASS**。
- **当前基线（统一引用 `test_reports/ursl/p2b_20261105/validate_result.json`）**：positive **25/25** / negative **45/45**。上列 20/20 为历史快照。
- DTO 对齐：`alignment_check.py` → **PASS**（UndoIntent / RecoveryIntent / RecoveryReceipt / BlockedOutcome 4 项 + 3 个真实 retention tier + 顶层 priority 被 DTO 拒绝的反事实）。
- 回归：`pytest modules/模块3_控制面闸门/test_undo_semantics_contract.py -q` → **2 passed / 2 skipped**（6 原 schema 投影不回归）。
- 证据：`test_reports/ursl/p4_1_contracts_20261104/{validate_result.json, red_first.json, alignment_check.json, self_check.json, alignment_table.md, SUMMARY.md, commands.txt}`。

### 14.3 三值

| 项 | 三值 | 说明 |
|---|---|---|
| P4.1 扩展模板 + 校验 | **已完成（执行态）** | 10 模板 + 工具 + 65 fixtures + 证据在盘；待上级验收 |
| U2 语义契约冻结 | **未闭合** | 仍依赖 P1b-1 与 P4.3 |
| public 暴露 | **未触发** | V-URSL-2 未批准；`public/` 逐字节未变 |
| U1–U12 | **未闭合** | 本叶不改变 P0 口径 |

### 14.4 对齐缺口（A-GAP，需后续）

| # | 项 | 性质 | 归属 |
|---|---|---|---|
| A-GAP-1 | `priority` 落 `policy`（DTO 顶层拒绝）≠ 执行器 CUI 参数位置 | 接线 | P2a / V-URSL-3 前 |
| A-GAP-2 | `event_fidelity` 无 DTO 字段（未发明） | 覆盖缺口 | P2a 追加 DTO 后再 MINOR |
| A-GAP-3 | retention `tier` 由适配层派生，非现输出字段 | 投影 | F38/P2a |
| A-GAP-4 | `write_locked` reason 不存在（未发明） | 不发明 | P2a 若需先加 `BlockedReason` |
| A-GAP-5 | `preempted` 只在 ExecutionResult，不在 receipt | 分层正确 | 保持 |
| A-GAP-6 | `superseded_by_recovery` 全仓不存在 | 未定义 | 若需先落 spec/DTO |

### 14.5 边界合规

- 只写：`contract/**`、`test_reports/ursl/p4_1_contracts_20261104/**`、URSL 锚点（checklist/note/tasks/topology）、`.trae/documents/20261105_模块0_URSLP41契约扩展.md`。
- 未写：`public/**`、模块3/模块14/cherry、F28/F38 既有锚点、`current-note.md`、S5 四锚。
- 未做：起 dev、碰共享核 4096 / 桥 8770、git。

---

## 十五、单写锁 / 默认阻塞 / 抢占证据（append-only，2026-11-05）

| 判据 | 证据 | 三值 |
|---|---|---|
| 后来者只读 / 陈旧接管 / 活持有者不接管 | `test_cui_ursl_lock.py::WriteLockTests` | 未闭合 |
| op 帧配对 + 崩溃恢复 | `OpJournalTests` | 未闭合 |
| 进程内互斥 | `probe_inprocess_lock.py`（`max_concurrent_mutation=1`、120 轮） | 未闭合 |
| 默认阻塞无副作用 | `DefaultBlockingTests` | 未闭合 |
| preempt 等安全点 / 双向抢占 | `PreemptionTests` | 未闭合 |
| 取消 fence 路径边界 | `CancellationFenceTests` | 未闭合 |
| 跨进程串行 + journal 完整 | `xproc.json`（3/3：一写者 + 一 `write_locked`） | 未闭合 |
| 红先证 / 器械自检 | `red_first.json`（5/5）、`self_check.json` | 未闭合 |

- 回归：F38 `264 passed / 113 subtests`；模块3 `499 passed / 16 skipped`。
- `write_locked` 已加入 `BlockedReason` 与 `blocked_outcome.schema.json` 枚举（替代 §14.4 A-GAP-4 的「未发明」状态）。
- 三值：本批执行态完成；URSL 整体 **未闭合**。

---

## 十六、T2 阻断回修证据（append-only，2026-11-05）

| 判据 | 证据 | 三值 |
|---|---|---|
| 取消/抢占收据不抛异常、不假 complete | `tests/test_cui_ursl_p0_repair.py::CancellationReceiptChainTests` + `undo_semantics` receipt 用例 | 未闭合 |
| validator `write_locked` / invalid reason | `t2_repair_20261104/validate_result.json`（**历史快照**：meta 0 / 正 22 / 反 44；当前基线 25/45 见 `p2b_20261105/validate_result.json`） | 未闭合 |
| restore `skipped` 生产输出对 schema | `RestoreReceiptContractTests` | 未闭合 |
| priority envelope | `PriorityEnvelopeTests` / `PriorityWiringTests` | 未闭合 |
| residue 窗口 | `P06ResidueFilterTests` | 未闭合 |
| RTO/SA null | `self_check.json` | 未闭合 |
| retention OR | `GitRetentionTests` | 未闭合 |
| 红先证 / 器械自检 | `t2_repair_20261104/red_first.json` / `self_check.json` | 未闭合 |

- 回归：模块3 `508 passed / 16 skipped`；F38 `273 passed / 113 subtests`；import boundary `0/0/0/0`。
- **三值**：本批执行态完成；URSL 整体 **未闭合**（待 GN-004 T2）。

---

## 十七、T2-R3 回修批：confirm 不得假完成（append-only，2026-11-05）

> 本批只修 T2-R3 GN-004 三审剩余的 1 个 P0 + P1/P2 文档一致性；**不宣称整体闭合**。

| 判据 | 证据 | 三值 |
|---|---|---|
| cancelled pending receipt + `confirm(accept)` → `verdict=partial` | `test_undo_semantics_receipt.py::test_confirm_accept_cannot_flip_cancelled_pending_to_complete` | 已完成（执行态） |
| cancelled + undecidable pending → confirm 仍 `undecidable` | `..._keeps_undecidable_priority_over_cancellation` | 已完成（执行态） |
| verify 失败 pending → confirm 仍 `partial`（`verify_all` residual 不可抹） | `..._cannot_flip_verify_failure_to_complete` | 已完成（执行态） |
| confirm 后 schema 投影 0 errors | `test_undo_semantics_contract.py::test_confirmed_cancelled_receipt_projects_without_schema_errors` | 已完成（执行态） |
| 红先证（含 `confirm_cancelled_stays_partial`） | `t2r4_repair_20261104/red_first.json`（7/7） | 已完成（执行态） |
| 器械自检（cancelled/clean/verify 三向 + import boundary） | `t2r4_repair_20261104/self_check.json` | 已完成（执行态） |
| 契约 validator（含 `write_locked` 正样例） | `t2r4_repair_20261104/validate_result.json`（**历史快照**：正 23/23、反 44/44；当前基线 25/45） | 已完成（执行态） |
| 模块3 / F38 回归 | 512 passed / 16 skipped；273 passed / 113 subtests | 已完成（执行态） |

- **残余**：取消同 key noop 语义、`preempted` 独立语义、verify 证据是否升一等字段/版本推进、A-GAP-2、V-URSL-3。
- **三值**：本批实现 + 证据 = 已完成（执行态）；未闭合（待 GN-004 T2-R4 复审轮）。

---

## 十八、T2-R5 终修批：P1-1 / P1-2（append-only，2026-11-05）

> GN-004 T2-R4 复审轮 = 警示放行（无 SOFT_BLOCK）；本批处理转 U5/U10 闭合前必须处理的 P1-1/P1-2，并修文档 P2。**不宣称整体闭合**。

| 判据 | 证据 | 三值 |
|---|---|---|
| `status=partial` 无 cancelled 的 pending + `confirm(accept)` 仍 `partial`（coverage 持久化） | `test_undo_semantics_receipt.py::test_partial_status_without_cancelled_cannot_confirm_complete` | 已完成（执行态） |
| `status=partial` + `coverage=complete` 规范化为 `coverage=partial` | `..._partial_status_with_complete_coverage_is_normalized_to_partial` | 已完成（执行态） |
| 成功抢占 + 全部 applied + `accept` → `complete`（`preempted` 审计属性） | `..._successful_preemption_with_accept_is_complete` / `..._preempted_success_without_confirmation_is_complete` | 已完成（执行态） |
| `coverage=partial` + `accept` → `partial` | `..._coverage_partial_with_accept_stays_partial` | 已完成（执行态） |
| schema：confirmed partial-status / preempted complete / coverage partial partial 投影 0 errors | `test_undo_semantics_contract.py` 三例 | 已完成（执行态） |
| schema：complete + coverage=partial 被拒 | `test_complete_with_partial_coverage_is_rejected_by_schema` + fixture | 已完成（执行态） |
| 红先证 | `t2r5_repair_20261104/red_first.json`（7/7） | 已完成（执行态） |
| 器械自检（partial/preempted/coverage/clean/schema/import boundary） | `t2r5_repair_20261104/self_check.json` | 已完成（执行态） |
| 契约 validator | `t2r5_repair_20261104/validate_result.json`（meta 0 / 正 25/25 / 反 45/45；**当前基线**与 `p2b_20261105/validate_result.json` 一致） | 已完成（执行态） |
| 模块3 / F38 回归 | 521 passed / 16 skipped；273 passed / 113 subtests；P0+lock 42 passed | 已完成（执行态） |

- **残余**：取消同 key noop 语义、verify 证据是否升一等字段/版本推进、A-GAP-2、V-URSL-3、retention 只分级不删除。
- **三值**：本批实现 + 证据 = 已完成（执行态）；**未闭合**（待主线程最终 GN-004 确认与 G2）。

---

## 十九、P2b + V-URSL-3 证据（append-only，2026-11-05）

| 判据 | 证据 | 三值 |
|---|---|---|
| redo：receipt→redo_ref、branch、重复同键 | `test_undo_semantics_p2b.py::RedoSemanticsTests`（5） | 已完成（执行态） |
| compact：reexpand + OBS/COST OOS 不降级 | `CompactSemanticsTests`（4） | 已完成（执行态） |
| fork/branch：abandon 无 delete | `ForkSemanticsTests`（2） | 已完成（执行态） |
| terminal：tombstone / 无 tombstone undecidable（含 irreversible） | `TerminalSemanticsTests`（4） | 已完成（执行态） |
| revert 双腿 + 单收据 + 跨腿/applied 不变量 | `RevertDualLegTests`（9） | 已完成（执行态） |
| F38 双腿路由：未接 session → partial；注入 ok/partial/failed/异常 fail-closed | `test_cui_ursl_p2b.py`（13） | 已完成（执行态） |
| 传输：统一信封/非法拒/in-process/HTTP/IPC/契约/边界 | `test_undo_semantics_transport.py`（15） | 已完成（执行态） |
| 红先证两跑 | `p2b_20261105/red_first.json`（9/9 RED + 9/9 GREEN） | 已完成（执行态） |
| 器械自检 | `p2b_20261105/self_check.json`（PASS） | 已完成（执行态） |
| 回归 | 模块3 561/16；F38 URSL 78；F38 286/113 | 已完成（执行态） |
| 契约 / import boundary | `validate_result.json`（PASS）；`import_boundary.json`（0/0/0/0） | 已完成（执行态） |

- **ACCEPT-RISK（登记）**：① F5：DTO `copy_with(verdict=...)` 数据载体可伪造，contract schema 拒绝，生产路径不用外部 verdict；② F8：compact 无 `before_image` 时 `original_ref_available=false`，执行器须按 ref/journal fail-closed。
- **独立复核**：3 叶 9 轮（V1 5 轮 / V2 2 轮 / V3 2 轮），修复 F1/F2/F3/F4/F6/F7/F9/F10；`task_id` 逐字见 `p2b_20261105/SUMMARY.md`。
- **三值**：本批实现 + 证据 = 已完成（执行态）；P2b/V-URSL-3/U2–U12/URSL 整体 **未闭合**（待 GN-004 + G2）。

---

## 二十、P2c 一等撤销 UI 证据（append-only，2026-11-05）

| 判据 | 证据 | 三值 |
|---|---|---|
| U3 作用域全档入口（默认 turn） | `buildUrslUndoIntent` 单测（turn/action/checkpoint/selection/preempt）；菜单锚 `data-eureka-undo-scope` | 已完成（执行态） |
| U4/U7 OUT_OF_SCOPE 单列呈现 | `toUrslReceiptView` 分离 `residuals`/`out_of_scope`；组件测试 `data-eureka-undo-out-of-scope` + count | 已完成（执行态） |
| U8 认知/收据字段呈现 | `UrslReceiptPanel` 呈现 verdict/status/coverage/applied/conflict/skipped/residuals/out_of_scope/undecidable/target/quarantine/rto/sa | 已完成（执行态） |
| BlockedOutcome 独立终态 | `extractUrslBlocked` + `interpretUrslResponse` + `UrslBlockedPanel` | 已完成（执行态） |
| 传输不重算语义 | `callUrslUndo`/`callUrslRecovery` 仅 POST intent；`toUrslReceiptView` 只投影 | 已完成（执行态） |
| browser 通道 A | 12 passed（`green.txt` / `green_after_move.txt`）；红先证 RED 6 failed / GREEN 12 passed（`red_first.json`）；自检 PASS（`self_check.json`）；P1-4 补齐真实菜单用例后当前计数，原 10/4 = P1-4 前历史快照 | 已完成（执行态） |
| 桥端点 | 不存在 → G-P2C-1；live `BLOCKED(no_bridge_route)` | 未闭合 |
| browser include 登记 | 未登记 → G-P2C-2（A 组集成叶） | 未闭合 |

**三值**：本批实现 + 证据 = 已完成（执行态）；P2c/U3–U8 呈现面/URSL 整体 **未闭合**（待桥端点 + GN-004 + G2）。

---

## 二十一、T2-R6 回修批：条件性 P1 + RecoveryPlan 对称 + 证据口径（append-only，2026-11-05）

> GN-004 T2（P2b/传输/i18n/f27）= 警示放行（无 SOFT_BLOCK）；本批处理唯一条件性 P1（`_plan_paths` 回落）、RecoveryPlan 对称校验与 P2 证据计数。**不宣称整体闭合**。
> **编号说明**：本批「T2-R6」= GN-004 回修轮次（承接 T2-R5），**不是** §十五 台账中的 T2-R6「RTO/SA null」工作项。

| 判据 | 证据 | 三值 |
|---|---|---|
| raw plan 的 `reversible` 未列入 legs → 入口 blocked（不回落 artifact，文件不变） | `test_cui_ursl_p2b.py::RawPlanLegBypassTests::test_required_object_missing_from_legs_is_blocked` | 已完成（执行态） |
| `dependencies` 未列入 legs → blocked（`missing=["dep_1"]`） | `...::test_dependency_missing_from_legs_is_blocked` | 已完成（执行态） |
| 两腿相交 → blocked（`overlap=["a.txt"]`） | `...::test_overlapping_legs_are_blocked` | 已完成（执行态） |
| recovery raw plan 缺失 legs → 入口 blocked 且不进入 recovery | `...::test_recovery_raw_plan_missing_legs_is_blocked_before_begin` | 已完成（执行态） |
| `RecoveryPlan` 缺失/相交/多出 legs → ValueError（与 UndoPlan 同构） | `test_undo_semantics_p2b.py::RecoveryPlanLegInvariantTests`（4） | 已完成（执行态） |
| 红先证两跑 | `t2r6_fix_20261105/red_first.json`（7/7 RED + 7/7 GREEN） | 已完成（执行态） |
| 器械自检（collection / blocked / no-fallback / DTO / boundary / public manifest） | `t2r6_fix_20261105/self_check.json`（PASS） | 已完成（执行态） |
| 证据口径更正（逐类 5/4/2/4/9；transport 15；TS5102 预存在） | `p2b_20261105/SUMMARY.md §一`、`checklist §十九`、`leaf_v2_transport/commands.txt`、`f28/w1/c7c8_20261104/i18n_canonical_projection_20261105.md` | 已完成（执行态） |
| 回归 | 定向 45；模块3 565/16；F38 URSL 82；F38 全量 290/113 | 已完成（执行态） |

- **三值**：本批实现 + 证据 = 已完成（执行态）；URSL 整体 **未闭合**（待主线程最终确认与 G2）。

---

## 二十二、P3.2 DR drill 证据（append-only，2026-11-05）

> **边界**：DR 面，**不计 U1–U12**；`restore(checkpoint_ref)` ≠ `undo(intent)`。**不宣称 FC27 闭合**；RTO/SA 保持 `null`（`[未实测]`）。

| DR 项 | 判据 | 结果 | 证据 |
|---|---|---|---|
| 场景 | 坏模型破坏模块 / 崩溃掉电 / torn journal+checkpoint tail / 分支分叉+quarantine | 4/4 PASS | `drill.json` |
| safe(τ) | `compile_recovery(target=last_safe)` 选最近安全祖先（非 unsafe head） | PASS（A→cp1, B→cp1） | `drill.json` A/B |
| 目标 MD5 | restore 后目标文件 MD5 == 灾前安全点 | PASS | A/B/C |
| 模块可用性探针 | 恢复后 Python 源码可编译 | PASS | A/D |
| 邻域/排除面 | 邻居 MD5 不变；`public/` 受保护且 MD5 不变 | PASS | A |
| applied==affected | `RestoreReceipt.applied == reverse_delta paths` | PASS | A/B/C/D |
| capability | rollback 帧有 capability_id；复用 → `already_used` | PASS | A/B/C/D |
| tombstone | 删除早于安全点的文件不复活 | PASS | A |
| journal/ROOT | 帧链有效；ROOT 32B；torn tail → `CUI-E-306` 截断；ROOT.prev 回退 | PASS | A/B/C |
| coverage 诚实 | 干净 restore=complete；重入已回滚=partial（不假 complete） | PASS | A |
| quarantine | 无 quarantine 跨分支 blocked；有 quarantine→mode=branch；坏分支保留不删 | PASS | D |
| redo | 灾前 head + CAS post-image 保留，可重放后再 restore | PASS | A/D |
| RTO/SA | `rto_ms=null` / `sa=null`，不伪造 0/1.0 | `[未实测]` | `drill.json.rto_sa` |
| 红先证两跑 | 10 判据：10/10 RED=AssertionError + 10/10 GREEN | PASS | `red_first.json` |
| 器械自检 | 16 项观测发生性（journal/ROOT/CAS/reverse/restore/torn 注入） | OBSERVED | `self_check.json` |
| 单案时限 | 4 场景总墙钟 ~5.4s（< 120s/案） | PASS | `drill.json.elapsed_ms` |
| 回归 | F38 全量 290/113；模块3 undo 相关 143/4 skipped；import boundary 0/0/0/0 | PASS | `f38_full_regression.txt` / `m3_undo_regression.txt` / `import_boundary.txt` |

**DR 发现的 P0（本批修复，均在模块14 `cui/core/runtime.py`）**：

1. **DR-F1**：空 `preempt.json`（`read_preempt()==None`）被 `cancel_requested` 当成 wildcard cancel → locked FS 上所有 restore 变 `partial/applied=[]`（无副作用）。修复：缺失文件 = 无取消。
2. **DR-F2**：`reverse_delta` 记录被 `Journal.append` 用**帧 seq** 覆盖 checkpoint seq → fresh process 重放后非 head restore 的 `affected` 为空。修复：记录增 `checkpoint_seq/checkpoint_root`，重放优先读取。

**三值**：本批实现 + 证据 = **已完成（执行态）**；P3.2/DR、URSL 整体、FC27 均 **未闭合**（待独立 GN-004 + 主线程 G2 + 人类裁决；FC27 RTO/SA 仍 `[未实测]`）。

### 22.1 DR-F1/F2 写权追认（append-only，2026-11-05）

- **授权来源**：人类 2026-11-05 选 A 追认（`.trae/documents/20261105_模块0_S5收尾待裁事项.md` §一）。
- **追认内容**：URSL P3.2 对模块14 `cui/core/runtime.py` 的 DR-F1/F2 修复 = **F38 owner 授权写面**；代码保留，不撤不改。
- **范围限制**：仅两处最小修复及聚焦回归；不得外推为模块14 全树写权。
- **同批登记**：URSL `spec.md §17.5` / `note.md` P3.2 段 / `topology.md` T1 脚注；F38 `checklist.md` / `note.md`。
- **三值**：追认记录 = 已完成（执行态）；P3.2/URSL/FC27 仍 **未闭合**。

---

## 二十三、GN-004 回修批（残余文本/台账）证据（append-only，2026-11-05）

| 项 | 处置 | 证据 |
|---|---|---|
| P1-1 计数 stale | 四处 P2c 计数 `10 passed / RED 4 failed` → `12 passed / RED 6 failed`（原值标注为 P1-4 前历史快照） | `p2c_ui_20261105/green_after_move.txt` / `red_first.json` / `self_check.json` |
| P2-A note 回修批记录 | note 末尾追加五字段记录 | `note.md`「GN-004 回修批记录」 |
| P2-B 人类裁决留痕 | S5 收尾待裁 §七 补 P3.2 A / P2c A 两行 | `.trae/documents/20261105_模块0_S5收尾待裁事项.md §七` |
| P2-C FC27-B caveat | P3.2 SUMMARY RTO/SA 段补条件值说明 | `test_reports/ursl/p3_2_dr_20261105/SUMMARY.md §二` |
| P1-2 权威层漂移 | public schema `sa` description 仍写「取 0.0/1.0」；需 s0601 PATCH，本批未改 public | 本文件末尾残余登记 |

**三值**：本批文本/台账修补 = 已完成（执行态）；URSL/P2c live/P3.2/FC27 仍 **未闭合**。

---

### 权威层漂移残余登记（append-only，2026-11-05）

- `public/schema/undo/recovery_receipt.schema.json` 的 description 仍写「当前执行器取 0.0/1.0」；行为已按 null/未实测，描述需 s0601 PATCH；本批未改 public，避免越界。

---

## 二十四、W4-URSL 静态实现证据（append-only，2026-11-08）

> **只追加；不改既有判据与三值口径。** 组级 lead 内联执行；不宣称任何闭合。

| 判据 | 证据 | 三值 |
|---|---|---|
| 状态机：`applied/pending/noop/confirmed/rejected/blocked` 派生 + 合法转换 `APPLIED→NOOP`、`PENDING→CONFIRMED/REJECTED` | `w4_static_checks.py::green_state_machine` | 已完成（执行态） |
| append-only：不得覆盖 `receipt_id`；同 `request_intent_key` 第二次 applied → `IdempotencyViolation` | `green_append_only_and_idempotency` | 已完成（执行态） |
| 确认状态机：pending → confirmed；原 pending 保留；二次确认 → `TransitionError` | `green_pending_confirm` | 已完成（执行态） |
| 桥路由：`POST /api/session/<sid>/undo|recovery`；GET/未知路径拒绝；路径↔intent session 不一致 → 400 | `green_routing` / `green_bridge_undo` / `green_bridge_recovery` | 已完成（执行态） |
| 失败隔离：executor 异常 → 两腿 `failed` + executor residual → `verdict=partial`（绝不 complete） | `green_failure_isolation` | 已完成（执行态） |
| s0601 patch 文本存在且含 1.1.0 / 1.0.0（public 未写） | `green_anchor_consistency` | 已完成（执行态） |
| 红先证两跑 | `f40_red`：`RED-as-designed 6/6`（`20261107T234314Z_32048`，0.552s） | 已完成（执行态） |
| 正向两跑 | `f40_green`：`GREEN 8/8`（`20261107T234311Z_37592`，0.555s） | 已完成（执行态） |
| 回归 | `f40_regression`：141 passed / 8 skipped（`20261107T234323Z_2512`，3.678s） | 已完成（执行态） |
| F40 唯一入口 | 三跑均经 `test_reports/_harness/test_entry_adapter.py`，case/whole=120s/120s | 已完成（执行态） |

- **BLOCKED 残余**：W4-O1 F38 `_contract` 登记；W4-O2 public `sa` PATCH；W4-O3 module0 桥注册（f28 WP2）；W4-O4 session 腿真实执行器；W4-O5 live。见 `ledger/w4_ursl_brief.md §五`。
- **三值**：本批静态实现 + 证据 = 已完成（执行态）；URSL / U2–U12 / P1–P5 = **未闭合**。

