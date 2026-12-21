# f27 r4b · IMPL NOTES

> 日期：2026-11-03
> 叶：`GL-S5-W1-INFRA` / f27「r4b 根呼吸口径修正」
> 输入：GN-004 r4 复审 `ses_e62f4246dffe3644p2Mt4Gkh7c` = **警示放行**，P1-1（机制错误）/ P1-2（oracle 错绑）必须修；P2-3（废弃导出 + r3 文档指针）一并处理。
> 设计正本**未改**：`CP_V_DESIGN.md` / `CP_V_ERRATA.md` / `CP_V_REVISION.md` 一字未动。

## 一、P1-1 机制修正（彻底删除 scale 版）

- **删除**：`g4RootBreathe` 的 `transform: scale(1) ↔ scale(1.026)`（r4 新增的第二通道）。
- **删除**：preparing 规则里的 `transform-box: fill-box` / `transform-origin: center`。
- **改写**：`g4RootBreathe` → `fill-opacity: 0.896 ↔ 1`（振幅 0.104 = 0.08 × 1.30），周期/缓动沿用 `3.2s ease-in-out infinite`。
- **保留**：既有 running 呼吸 `g4BreatheRight`（`fill-opacity .92 → 1`，`:469-472`）与 running 规则（`:647-649`）**原样未动**；preparing 规则只对 `data-r9-root-breathing='1'` 生效（仅根 + preparing），两者通过该锚互斥。
- **保留**：`data-r9-root-breathing="1"`（add-only，仅 root && preparing）；无几何 / 外环弧 / 第二指示器；`prefers-reduced-motion` 静态语义沿用既有全停规则（`:669-675`）。

行号（修正后）：`CubeNode.tsx:209-217`（`rootPreparing` + 口径注释）、`:473-484`（`g4RootBreathe`）、`:650-658`（preparing 规则）；既有 running 呼吸 `:469-472` + 规则 `:647-649`（未动）。

## 二、P1-2 oracle 修正

- 基准不再硬编码 `1.02`，改为**从源码 `g4BreatheRight` 解析** `1 − 0.92 = 0.08`（`runningBreathAmplitude()`）。
- 期望振幅：`0.08 × 1.30 = 0.104`；低位 `1 − 0.104 = 0.896`。
- 新增通道约束：preparing keyframes **必须含 `fill-opacity`**、**不得含 `transform` / `scale(`**；规则块**不得含 `transform-box` / `transform-origin` / `scale(`**。
- 用例由 3 条扩为 4 条（RED-3 独立做源码事实绑定 + 双反事实）。
- **反事实升级为产品级两跑**（`counterfactual_r4b.py`）：真实源码变异 → 跑 → 字节级复原校验。

## 三、执行顺序与时间戳（RED 先于实现）

| 步 | 时刻（2026-11-03） | 结果 |
|---|---|---|
| 写变更档 + 改前 SHA256 | 00:24 | 完成 |
| **RED**（oracle 已改、代码未改） | **00:25:33 → 00:25:36** | exit=1；RED-2 / RED-3 失败，RED-1 / RED-4 通过 |
| 实现（3 处编辑） | ~00:25:40 | — |
| GREEN 第 1 次 | 00:25:48 → 00:25:51 | exit=1 —— **CSS 注释含反引号**，esbuild 解析失败（非产品红） |
| GREEN 第 2 次 | 00:25:57 → 00:26:00 | exit=1 —— **判据正则 `[^{}]*` 无法跨 `${g4RootBreathe}`**（判据自身缺陷） |
| 反事实 A/B | 00:26:39 → 00:26:45 | 均 exit=1；复原 SHA 一致 |
| **GREEN 终态** | **00:26:22 → 00:26:25** | **exit=0；4 passed** |
| module12 全量 + tsc | 00:26:47 → 00:26:54 | vitest exit=0（15 files / 213 tests）；tsc exit=0 |
| tsc 复跑（`view/index.ts` 注释变更后） | 00:30:10 → 00:30:13 | exit=0（日志为本次终态） |
| cherry 三组 | 00:27:04 → 00:28:00 | 见 §五 |

## 四、测试自身勘误（诚实登记，未放宽产品期望）

1. **CSS 注释反引号**：styled-components 模板内注释写了 `` `g4BreatheRight` `` → 提前终止模板字符串。已改为无反引号写法。
2. **`preparingRule` 正则**：`[^{}]*` 无法跨 `animation: ${g4RootBreathe}` 的 `{`；改为 `\{\n([\s\S]*?)\n  \}`。
3. **反事实 A 替换范围**：`0.896` 在注释与 keyframes 各出现一次，`String.replace` 只替首个 → 反事实假绿；改为 `split/join` 全量替换。

## 五、回归（含上一轮漏跑补齐）

### 5.1 module12

| 项 | 结果 |
|---|---|
| `vitest run`（全量） | **exit=0；15 files / 213 tests passed**（`r4b/module12_vitest.log`；较 r4 的 212 增加 1 条 = 新增 RED-3） |
| `tsc --noEmit` | **exit=0**（`r4b/tsc_module12.log`） |

### 5.2 cherry（逐文件）

| # | 文件 | 结果 | 日志 |
|---|---|---|---|
| 1 | `ClusterTreeStateIntegration.r1.test.tsx` | 通过 6 tests | `cherry_g1.log` |
| 2 | `ClusterTreeDragGuard.r5b2.test.tsx` | 通过 6 tests | `cherry_g1.log` |
| 3 | `ClusterTreeReuse.r5b.test.tsx` | 通过 3 tests | `cherry_g1.log` |
| 4 | `R2C1DetailSafe.r2c1.test.tsx` | **当前不可判定** —— 未登记在 `renderer-browser` include，Vitest 未收集（0 tests） | `cherry_g1.log` |
| 5 | `ClusterUsageReuse.r9e2e.test.tsx` | 通过 3 tests | `cherry_g2.log` |
| 6 | `R4Integration.r4.test.tsx` | 通过 6 tests | `cherry_g2.log` |
| 7 | `R5LabelHoverAudit.r2d.test.tsx` | **当前不可判定** —— 未登记在 `renderer-browser` include，Vitest 未收集（0 tests） | `cherry_g2.log` |
| 8 | `R5VisualFidelity.r5.test.tsx` | 通过 11 tests | `cherry_g2.log` |
| 9 | `ClusterTreeTrigger.test.tsx` | 通过 22 tests | `cherry_g3.log` |
| 10 | `ClusterTreeTrigger.r9phase.test.tsx` | 通过 7 tests | `cherry_g3.log` |
| 11 | `ClusterTreeTrigger.r9intent.test.tsx` | 通过 15 tests | `cherry_g3.log` |
| 12 | `ClusterTreeTrigger.r9e2e.test.tsx` | 通过 1 test | `cherry_g3.log` |

**合计：10 files / 80 tests passed；2 files 当前不可判定。**
`vitest.config.ts` **未改**（A 组 token）；两个不可判定文件按「不得改配置凑绿」如实登记，未伪造运行结果。

## 六、P2-3

- `src/view/index.ts:26-28`：`deriveEntryBreathing` 导出加「已废弃、无消费者」注释（`rootPhase.ts:55-69` 已有 `@deprecated`）。
- `test_reports/f27/w1/design_gap_close/r3/IMPL_NOTES.md` 与 `r3/BEFORE_AFTER_R3.md`：文首加「已被 r4/r4b 回滚/替代」指针。

## 七、边界 / 未做

- 未改：`public/**`、`.eureka/**`、`AGENTS.md`、`opencode/**`、cherry（r4 已回滚干净，本批零触碰）、`vitest.config.ts`、设计正本。
- 未启 dev / 未连 CDP / 未碰共享核 4096 / 桥 8770 / 未执行 git 写。
- **未宣称 CP-V-Design 闭合**；未代签 `[V]`。
- GN-004 r4b 复审：**待做**（本叶不自签）。

## 八、三值

| 项 | 三值 |
|---|---|
| ③-01（根立方体呼吸） | **实现达成（离线，fill-opacity ×1.30）/ 待 live** |
| ③-05（淡入） | **实现达成（离线）/ 运行态当前不可判定**（本批未动，用例仍绿） |
| CP-V-Design | **未闭合**（须 GN-004 r4b 复审 + live） |

## 九、证据索引

`r4b/RED_FIRST_R4B.md`、`r4b/RED_run.log`、`r4b/GREEN_run.log`、`r4b/SELFCHECK_R4B.md`、
`r4b/BEFORE_AFTER_R4B.md`、`r4b/IMPL_NOTES.md`、`r4b/module12_vitest.log`、`r4b/tsc_module12.log`、
`r4b/cherry_tests.log`、`r4b/CF_A_keyframes_092.log`、`r4b/CF_B_no_preparing_rule.log`、
`r4b/counterfactual_r4b.py`、`r4b/run_module12_vitest.py`、`r4b/run_tsc.py`、`r4b/run_cherry_browser.py`。
