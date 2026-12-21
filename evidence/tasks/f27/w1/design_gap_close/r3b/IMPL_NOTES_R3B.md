# f27 r3b 复审修正批 · 实现与证据说明（2026-11-02）

> 输入：GN-004 r3 复审 `ses_e6324fa5cffe5A63rQt3Oo0jzk`（警示放行 / 无 SOFT_BLOCK / 无 P0；P1 四项 + P2 八项）。
> 本叶 = GL-S5-W1-INFRA 下 f27「r3 复审修正批」叶。**全离线**：未启 dev、未连 CDP、未碰共享核 4096 / 桥 8770、未执行 git 写。

---

## 一、P1 逐条处置

| P1 | 问题 | 处置 | 证据 |
|---|---|---|---|
| **P1-1** | ③-01 实现（入口 chip 呼吸）与 `CP_V_DESIGN.md:138` / `CP_V_ERRATA.md:88` 冻结表述冲突且未登记 | **不改设计正本、不代裁**；冲突事实 + 两种解释 + 选择题 → `r3b/DESIGN_CONFLICT_GATE.md`；`SUP_R9_DISPOSITION.md §七` 登记冲突（保留原文引文） | `DESIGN_CONFLICT_GATE.md` §一/§二/§三 |
| **P1-2** | 既有锚点被改（违反 add-only）：`data-cluster-tree-breathing` 由 `= active` 改为 `= breathing` | **已修**：恢复 `data-cluster-tree-breathing={active ? 'true' : 'false'}`；preparing 语义只由新锚 `data-r9-entry-breathing` 承载；视觉仍保留 preparing 呼吸（**视觉与既有锚语义解耦**） | `ClusterTreeTrigger.tsx:141-148`（注释）/ `:163`（绑定）/ `:167`（新锚）/ `:174-185`（视觉） |
| **P1-3** | 静态守卫无区分力（`toContain` token 也出现在 import/注释 ⇒ 删真实接线仍绿） | **已修**：守卫改为断言**真实绑定表达式**（派生调用行 + 两个 JSX 绑定）；补 4 组变异反事实 + 1 组「仅剩 token」恒真反事实 | `cpvBreathingFade.r3.test.tsx`（`ENTRY_BREATHING_BINDINGS` / 反事实用例）；`r3b/guard_counterfactual.log` |
| **P1-4** | 受影响 cherry 测试未跑 + S2-C15 未重跑 | **cherry：已跑** 10 files / 80 tests 全绿（另 2 文件因未登记 include + 配置不在写面 → 记「当前不可判定」）；**S2-C15 live 重跑：不可执行**（需真实帧，本叶禁 dev/CDP）→ 三值「当前不可判定」，离线代理证据（120ms / 首帧 0.6）已绿 | `r3b/cherry_tests.log` + `cherry_logs/*.log` + `r3b/module12_vitest.log` |

---

## 二、代码改动清单 + SHA256

| # | 文件 | 改动 | 改前（r3 交付态） | 改后（r3b） |
|---|---|---|---|---|
| 1 | `cherry-studio-v1.9/src/renderer/src/pages/agents/components/ClusterTreeTrigger.tsx` | ① `data-cluster-tree-breathing` 恢复 `= active`；② 更新头部注释（锚点语义解耦 + 冲突登记指针）。**视觉分支未改**（preparing 仍走 `animation-pulse`） | `AE6BC18BFAABE9BBB1D6898B5791DC9199593B3640148ACCD7C9DCA4BC655AF2` | `E6E43B4179768412B61D9BB8E165C172D9A91869E2E08AF55CBE8D2A1E714F63` |
| 2 | `modules/模块12_集群树可视化/src/__tests__/cpvBreathingFade.r3.test.tsx` | 静态守卫改为真实绑定表达式 + 反事实（`ENTRY_BREATHING_BINDINGS` / `wiredEntryBreathing` / 4 变异 + 1 恒真反事实） | `7A0D8CD0C3DFB373F4CED8A75C21515B2126091CB901EF3B4D1FBE7E3104EDD3` | `AF3286273363AE8AE94802673E6781939263240647C3E25526E53FBA625A5E61` |

> 参考：r3 之前（pre-r3）`ClusterTreeTrigger.tsx` = `137A6DFBF22B4DA4E8CD562353EEE3EFBF90B5ACCE9504E948647B100D77EE75`（变更档 §五）。r3b 未触碰任何其它产品文件。

---

## 三、A-3 复核：module12 侧「未变」逐项留证

| 项 | 结论 | 证据 |
|---|---|---|
| `deriveEntryBreathing` 纯函数语义 | 未变（r3b 未改）：`active === true \|\| phase === 'preparing'`；零计时器 / 零 I/O / 同输入同输出 | `rootPhase.ts:55-64`；`rootPhase.ts` SHA256 `38D376168038ADDB9C4EFBE5A4F371CE28F30139AD14ECD953BB02E6F2A7E91F` **与 r3 交付态一致** |
| `view/index.ts` 导出 | 未变：`export { deriveEntryBreathing, deriveRootPhase, rootPhaseLabel } from './rootPhase'`；`src/index.ts` 经 `export * from './view'` 透出 | `view/index.ts:26`；SHA256 `11DEC044803C8D7D853C24D5DB7289CED63B54545A349F86CBC3E60A5D6B5864` **与 r3 交付态一致** |
| `clusterActivity` 既有语义 | 未变：`active = stats.running >= threshold`；默认阈值 `CLUSTER_ACTIVITY_DEFAULT_THRESHOLD = 1`；r3b 零改动 | `modules/12/src/domain/clusterTree.ts:478-496`；cherry 侧 `services/subagent/clusterTree.ts` 仅 re-export shim |
| `deriveRootPhase` 既有语义 | 未变：`!generating ⇒ idle` → `restored/hasProgress/hasPendingIntent ⇒ working` → `turnStartAtMs !== null ⇒ preparing` → `working` | `rootPhase.ts:28-40` |

---

## 四、测试结果

| 项 | 命令 | 结果 |
|---|---|---|
| 模块12 全量（含新守卫 + 反事实） | `python r3b/run_module12_vitest.py` | **rc=0；14 files / 211 tests passed**（`r3b/module12_vitest.log`） |
| cherry renderer-browser（10 文件） | `python r3b/run_cherry_browser.py …` ×4 组 | **rc=0；10 files / 80 tests passed / 0 failed**（`r3b/cherry_tests.log`） |
| 2 个未登记 include 的文件 | 同 runner | **未跑**（`No test files found`；配置不在写面）→ 当前不可判定 |
| 模块12 typecheck | `node node_modules/typescript/bin/tsc --noEmit`（cwd=模块12） | **rc=0**（`r3b/tsc_module12.log`） |
| 静态守卫反事实 | `python r3b/guard_counterfactual.py` | GREEN=true；5 组 RED 全部 `new_guard_wired=false`；`old_guard_still_true_on_tokens_only=true`（`r3b/guard_counterfactual.log`） |
| cherry `typecheck:web` | 未执行 | 与 r3 同因（`tsgo` 全仓超单次预算）；配置不在写面；浏览器模式实际编译通过不等于类型检查 —— **如实登记未做** |

---

## 五、三值

| 项 | 三值 | 说明 |
|---|---|---|
| **③-01（SUP-R9-01 呼吸）** | **实现达成（离线）/ 设计语义待裁** | 代码 + 纯函数 + 真实绑定守卫已绿；chip 真实 DOM/视觉仍待 live；**实现面归属与设计正本冲突待人类裁（A/B）** |
| **③-05（SUP-R9-05 淡入）** | **实现达成（离线）/ 运行态当前不可判定** | 120ms + 首帧 0.6 离线绿；`first_2_frames_after_swap` 待 live |
| **CP-V-Design** | **未闭合** | 须人类裁决 ③-01 语义 + GN-004 复审 + live 证据 |
| P1-2 / P1-3 | **已闭合（离线）** | 见 §一；反事实可复算 |
| P1-4 | **部分闭合** | cherry 已跑；S2-C15 live 不可执行（禁 dev/CDP）→ 不可判定 |

---

## 六、未清项

1. **③-01 语义裁决**（A：根立方体振幅 / B：入口 chip 呼吸）—— 见 `DESIGN_CONFLICT_GATE.md`，**本叶不代裁**。
2. **S2-C15 运行态**（`first_2_frames_after_swap`）—— 需 live。
3. **chip 真实 DOM/视觉呼吸** —— 需 live。
4. **两个未登记 include 的 cherry 测试**（`R2C1DetailSafe.r2c1` / `R5LabelHoverAudit.r2d`）—— 环境级不可执行，登记不判绿。
5. **cherry `typecheck:web`** —— 未执行（预算/写面原因）。
6. **P2 八项** —— 本叶派发上下文只列 P1 四项，**未收到 P2 明细**，故未处置；如实登记，待上级转达后再评估可离线项。
