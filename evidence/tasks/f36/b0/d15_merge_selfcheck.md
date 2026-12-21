# f36 B0 · D15 并入自检与四锚映射核对（2026-10-20，批号 v6：含 W-1~W-9 观察项修补）

> **性质**：设计批自检记录（证据域），**不是 GN-004 审查结论，不构成闭合**。
> **范围**：仅改 `D:\eureka_agent\.trae\specs\f36-kernel-independence\**` + `D:\eureka_agent\test_reports\f36\b0\**` + 两份 20261020 f36 变更档（状态/路径/计数/出处）。
> **纪律核对**：未修改任何产品代码；未触 `public/**`；未构建；未重启核/桥；未 commit。
> **D15 状态**：**已确认（人类 2026-10-20）**；v6 = D15 观察项修补（设计面），**实现/验证未开始**。

---

## 一、改动清单（逐文件）

| # | 文件 | 改动 |
|---|---|---|
| 1 | `ledger/D15_canonical_lease_ports.md` | 状态 → **已确认**；清「待确认」；L1 字段补 `guardPid/adopted/asOf`；§2.6 并入 C-f36-6~10；新增 **§2.7 与 W8 最终接口**（职责切分 / 统一解析顺序 / **6 条硬约束**）；§六 改为已确认结论 + 下一步 |
| 2 | `spec.md` | 批号 v5；新增 **C-f36-6~10**；写面补 D15 消费方 + lease schema；新增 **D4 语义**；修订记录 **v5**；§六 增 D15 指针 |
| 3 | `checklist.md` | 批号 v5；§一 增 C-f36-6~10；§二 增 W2 lease 写方 / W8 D15 口径；§三 增 **A-10e / A-15~A-21 / B-10 / B-11**；§四 CP 更新；§五 D15 判据 + OB-2 唯一源；§六 证据清单；§七 未闭合更新 |
| 4 | `tasks.md` | 批号 v5；B1/B2 状态与 D15 对齐；台账新增 **B0-D15** 行；B2 任务改 **W2 lease 写方 → W8 D15 消费面**；B2 前 **OB-1/2/3** 落地项；测试计划 A-21/B-11；依赖升级（W2→W8）；§八 D15 已确认 |
| 5 | `topology.md` | 批号 v5；工作图/§二/§三 W2 lease 写方 + W8 D15 消费面；§四 冲突 X-6 改写 + **X-7 桥共享面** + **X-8 canonical 声明**；§五 独立集/硬边；§六 委派；§七 回退 |
| 6 | `note.md` | 批号 v5；③/④/⑤/⑥/⑦ 更新；⑨ 审查记录 + 裁定行；⑩ s0401；底部裁定回执 → **D15 已确认** |
| 7 | `ledger/B0_design.md` | 批号 v5；§〇 新增 **v5** 修订记录；D2/D14 标「**作废，由 D15 取代（已确认）**」；新增 **§10.1 D15**；§十一 增 C-f36-6~10；§12.1 写面；§十四 P-3/P-4 + 不可判定项；§十五 回执 + **§9.4 OB-1/2/3** |
| 8 | `test_reports/f36/b0/d15_merge_selfcheck.md` | 本自检文件（新增） |
| 9 | **v6 修补面** | `spec.md` / `checklist.md` / `tasks.md` / `topology.md` / `note.md` / `ledger/B0_design.md` / `ledger/D15_canonical_lease_ports.md` + 两份 20261020 f36 变更档（状态/路径/计数/出处）；详见 §八 |

---

## 二、四锚映射核对（C-f36-1~10 × W1~W8）

> 核对口径：`spec.md` §三 = `checklist.md` §一/§二 = `topology.md` §二/§三 = `ledger/B0_design.md` §十一。

| 判据 | spec WP | checklist WP | topology WP | B0 §十一 WP | 一致 |
|---|---|---|---|---|---|
| C-f36-1 | W2/W3/W5 | W2/W3/W5 | W2/W3/W5 | W2/W3/W5 | ✅ |
| C-f36-2 | W2/W4/W5 | W2/W4/W5 | W2/W4/W5 | W2/W4/W5 | ✅ |
| C-f36-3 | W3/W4/W6/W8 | W3/W4/W6/W8 | W3/W4/W6/W8 | W3/W4/W6/W8 | ✅ |
| C-f36-4 | W1/W7 | W1/W7 | W1/W7 | W1/W7 | ✅ |
| C-f36-5 | W5/W6 | W5/W6 | W5/W6 | W5/W6 | ✅ |
| C-f36-6 | W2/W8/W5 | W2/W8/W5 | W2/W8/W5 | W2/W8/W5 | ✅ |
| C-f36-7 | W2/W8/W5 | W2/W8/W5 | W2/W8/W5 | W2/W8/W5 | ✅ |
| C-f36-8 | W2/W4/W5 | W2/W4/W5 | W2/W4/W5 | W2/W4/W5 | ✅ |
| C-f36-9 | W8/W5 | W8/W5 | W8/W5 | W8/W5 | ✅ |
| C-f36-10 | W2/W5 | W2/W5 | W2/W5 | W2/W5 | ✅ |

**反向覆盖（WP → 判据）**：

| WP | 覆盖判据 | 备注 |
|---|---|---|
| W1 | C-f36-4 | 设计面；不承载运行期证据 |
| W2 | C-f36-1/2/6/7/8/10 | lease 唯一写方 + guard + 回退/回收/单 guard |
| W3 | C-f36-1/3 | manager attach-only + start_dev |
| W4 | C-f36-2/3/8 | lease 契约 + freshness |
| W5 | C-f36-1/2/5/6/7/8/9/10 | 双通道 |
| W6 | C-f36-3/5 | GUI/桥/F4 集成 |
| W8 | C-f36-3/6/7/8/9 | D15 消费面与声明面 |
| W7 | C-f36-4 | 收口登记 |

**结论**：C-f36-1~10 均有 WP 承载；每个 WP 至少服务一个判据；无漏项、无余项。

---

## 三、批号一致性

| 文件 | 头部批号 | 修订记录最新 |
|---|---|---|
| `spec.md` | v6 | v6（W-1~W-9 修补） |
| `checklist.md` | v6 | v6（W-1~W-9 修补） |
| `tasks.md` | v6 | v6（W-1~W-9 修补） |
| `topology.md` | v6 | v6（W-1~W-9 修补） |
| `note.md` | v6 | v6（W-1~W-9 修补） |
| `ledger/B0_design.md` | v6 | v6（W-1~W-9 修补） |
| `ledger/D15_canonical_lease_ports.md` | 已确认（v6 修订） | v6（观察项修补） |

**结论**：六件锚点批号统一为 **v6**；D15 ledger 以「已确认 + v6 修订」状态标记。

---

## 四、OB-1 / OB-2 / OB-3 文本补丁落点核对

| 项 | 要求 | 落点 | 状态 |
|---|---|---|---|
| **OB-1** | A-10e：静态（无 `range(base, base+scan_limit)` / `SOURCE` 值域 `{lease,canonical,absent}`）+ 动态（sidecar/canonical 不可用 ⇒ 不注入）+ 红先证 | `ledger/B0_design.md` §9.4；`checklist.md` A-10e / §五；`spec.md` §三/§四 | ✅ 已落 |
| **OB-2** | `asOf` 唯一源 = guard heartbeat（`sidecar.asOf` 仅核健康参考，不参与 blind）；A-11 补 `d==2×/3×` 边界 | `ledger/B0_design.md` §4.7 + §9.4；`checklist.md` A-11 / B-06 / §五；`tasks.md` B2 前补丁 | ✅ 已落 |
| **OB-3** | 改写为 D15 回退/收养失败面与代价（D2=B 旧路径代价作废） | `ledger/B0_design.md` §9.4（6 类失败面 + 代价结论 + 红先证） | ✅ 已落 |

---

## 五、D15 判据 ↔ 机测用例覆盖

| 判据 | 通道 A | 通道 B | 红先证要求 |
|---|---|---|---|
| C-f36-6 | A-15 | B-10（空闲分支） | 断言 `actualPort==4097` / `fallback.used==true` ⇒ `AssertionError` |
| C-f36-7 | A-16 | B-10（占用分支） | 断言核未启动 / 回退跳号 ⇒ `AssertionError` |
| C-f36-8 | A-17 + **A-22** | **B-12** | 断言旧 lease 沿用 / 核数=2 / **回退口未收养而在 4098 spawn** ⇒ `AssertionError` |
| C-f36-9 | A-18 | B-11 | 断言消费方改用 4097 / 502 ⇒ `AssertionError` |
| C-f36-10 | A-19（+A-03/A-04）+ **A-22** | — | 断言第二 guard 成功 / 外来进程被 adopt / **不可判定占用者被 spawn/adopt** ⇒ `AssertionError` |
| D5（42 次） | A-20 | — | 快 6 次 / 慢 36·38 次 / 42 后仍 respawn / 9min 重置 ⇒ `AssertionError` |
| D4（MDLT 不依赖基线） | A-21 | — | 断言需基线 / 用 offset=0 运行 ⇒ `AssertionError` |

> **说明**：以上均为**已定义、未执行**。B3 执行时必须逐案提交 RED + GREEN 两跑与器械自检（§4.13）。

---

## 六、剩余未闭合项（显式）

1. **GN-004 审查 T3 对 v5 = 警示放行**；**v6（W-1~W-9 修补）尚未复审**。
2. **C-f36-1 未批准**：人类批准仍待；本批不得自称闭合。
3. **C-f36-6~10 无运行期证据**：仅有设计与机判。
4. **B2 未启动**：B2-0 前置 RED、W2 lease 写方、W8 消费面均未实现。
5. **D9=B 契约未创建**：`public/schema/kernel/kernel_sidecar.schema.json` 待 s0601。
6. **桥消费方未协同**：`u0_http_bridge.py` / `u0_bridge_standalone.py` 改动须 `cross-branch-coordination`。
7. **OB-1/OB-2/OB-3 实现未做**：文本补丁已落，机测未执行。
8. **B0-D15 并入叶 `task_id`**：**`ses_ea88e82f5ffeDfdiNbjGXjukrj`**（**主线程从 `task` 工具结果捕获并回填**；W-4 统一口径，旧「待回填/叶内不自报」表述作废）。

---

## 七、结论

- D15 已按人类确认口径并入四锚与 B0 设计件；v6 已处置 W-1~W-9；映射一致、批号统一 v6、OB 文本补丁落点完整。
- **支线仍未闭合**；任何「闭合 / 通过」表述均不成立，须待**审查 T3（本次交付前审查；旧称「审查 T3 复审」）** + C-f36-1 批准 + B2~B4 实施与双通道验证。

---

## 八、v6 观察项修补处置与自检（2026-10-20）

> 来源：GN-004 对 D15 并入批判 **警示放行**（W-1~W-9）。本批为**设计面修补**；实现/机测在 B2/B3。

| # | 观察项 | 处置落点 | v6 自检 |
|---|---|---|---|
| **W-1** | guard 重启 + lease 丢失 + 核活于回退口 → 旧设计跳 4097 在 4098 spawn 第二核 | D15 §2.2/§2.3/§2.6/§2.7；`spec.md` C-f36-8；`checklist.md` C-f36-8/§五；`topology.md` W2；`tasks.md` W2；**A-22/B-12** | ✅ 设计收口；实现/机测未做 |
| **W-2** | `resolveSharedKernelPort()` 无健康校验读 `runtime_ports`；launcher 显示旧投影；两个测试期望 4097 | D15 §2.7；`spec.md` §四；`topology.md` W8/X-6/§七；`tasks.md` W8；`checklist.md` A-10f/§二/§五；B0 §1.5/§4.6.2/§12.1 | ✅ 设计收口；实现/机测未做 |
| **W-3** | 五处旧口径 | B0 §9.1 A-06 / §十 D3/D4/D5 / §十二 / §十五（均留原文作废引文） | ✅ |
| **W-4** | task_id 矛盾 | `tasks.md` §一/§六/§七 + 本文件 §六-8 | ✅ 统一为 `ses_ea88e82f5ffeDfdiNbjGXjukrj` |
| **W-5** | 两份变更档状态/路径/计数/出处 | `20261020_模块0_f36决策呈裁说明.md` / `20261020_模块0_f36裁定回执与D15说明.md` | ✅（仅状态/路径/计数/出处） |
| **W-6** | canonical 探测缺身份谓词；A-19 缺不可判定分支 | D15 §2.4/§2.7；`checklist.md` A-19/§五；B0 §9.1 A-19 | ✅ |
| **W-7** | A-21 扫描面未钉死 | `checklist.md` A-21/§五；B0 §9.1 A-21 | ✅ |
| **W-8** | 窗口/契约/锁/轮次命名 | `checklist.md` §五/§六；`topology.md` §八；D15 §2.2；B0 §4.3 | ✅ |
| **W-9** | A-20 快间隔与持续告警 | `checklist.md` A-20；B0 §9.1 A-20 | ✅ |

**v6 仍未闭合**：W-1~W-9 均为**文本/设计收口**；A-22/B-12、A-10f、A-19 第三分支、A-20 新机判、A-21 扫描面**均未执行**。GN-004 复审 v6 + 人类 C-f36-1 批准仍待。**不得自称闭合。**

---

## 九、v6 自检 grep（2026-10-20）

> 范围：`.trae/specs/f36-kernel-independence/**`（含 ledger）+ 本文件 + `readonly_survey.md`。只读 grep，未改产品代码。

| 检查项 | 期望 | 实测 | 结论 |
|---|---|---|---|
| `整个候选区间` | ≥1（W-1） | 1 | ✅ |
| `先判归属` | ≥1（W-1） | 6（D15/B0/checklist） | ✅ |
| `A-22` / `B-12` | 四锚 + 自检均出现 | 29 / 29 | ✅ |
| `A-10f` | checklist/B0/tasks 均出现 | 10 | ✅ |
| `pre/window.md` | 唯一窗口路径 | 11 | ✅ |
| `kernel_shared.lock` | 锁名去 4096 | 6 | ✅ |
| `kind:"kernel_lease"` | 契约 kind 统一 | 8 | ✅ |
| `0/2/5/10/30` | A-20 快间隔 | 8 | ✅ |
| `持续告警` | A-20/A-06/D5 | 20 | ✅ |
| `ses_ea88e82f5ffeDfdiNbjGXjukrj` | task_id 统一 | 7 | ✅ |
| `kernel_shared_4096` | 仅命名统一处作为「旧名」引文 | 1（仅 `topology.md` §八历史引文） | ✅ |
| `6 条新判据` | 仅 W-5 处置引文 | 1（仅 B0 v6 W-5 处置引文） | ✅ |
| `services/kernel/OpenCodeKernelManager` | 0（路径已改正） | 0 | ✅ |
| `T2 列车` / `T2 队列` | 仅历史引文 | 0（现行统一为 W1-β 内核列车） | ✅ |

**自检结论**：上述检查均满足；但「文本存在」≠「实现/机测通过」——本批仍为设计面，**不构成闭合，也不构成 GN-004 审查通过**。

---

## 十、v7 续批指针（2026-10-20）

- v7（呈裁前观察项 O-1~O-14）的逐条处置、O-1 两跑红先证（**改前命中 1**）、四锚映射复核与 grep 自检 → **[`v7_selfcheck.md`](v7_selfcheck.md)**。
- 本文件 §二 的四锚映射在 v7 **未变更**（O-5/O-8 挂 C-f36-10、O-6 挂 C-f36-7、O-1 挂 C-f36-3，均未新增/迁移 WP）。
- **审查轮次命名（v7/O-10）更正**：本文件及四锚中旧称「审查 T3（D15 并入面）」= **D15 并入复审（非 T3）**；**审查 T3 = 本次交付前审查**。
- v7 仍**不构成审查通过或闭合**。
