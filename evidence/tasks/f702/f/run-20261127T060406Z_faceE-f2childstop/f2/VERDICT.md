# 面-E · F2 child-stop 八段计时（真驱动）— VERDICT

> run-scoped: `test_reports/f702/f/run-20261127T060406Z_faceE-f2childstop/f2/`
> 实例：dev-56（EUREKA_ISOLATION=full；own kernel 23392 / bridge 8826 / HSG 8835；vite 5229 / cdp 9389 / api 23389）
> recipe：`f702_f2` v1.0.0；入口：`test_entry_adapter.py`（§4.13 唯一入口）；驱动：`stop_pilot_r17.py --mode child-stop`
> 判据：child-stop 八段之和 Σ ≈ D_total，`|Σ−D_total| ≤ max(20ms, 5%·D_total)`；child-stop only。

## 一、四值：`UNDECIDABLE`（非 PASS / 非 FAIL）

- **真驱动成功**：3 个**有效 child-stop 样本**（s1b / s3 / s4），全部「真指针四步（select→terminate→modal→confirm）+ 真核 interrupt（status 202/200 + truth terminal reason=interrupted）+ 目标 child 真 DOM flip」，D_total = **260.6 / 252.0 / 249.1 ms**（min 249.1 / p50 252.0 / max 260.6）。**这不是 BLOCKED**——上一波的「探针访问被拒 + 需 child-stop harness」阻断已解除（见 §二）。
- **但八段 Σ 不可组装 → UNDECIDABLE**：任务的 8 段要求 store-update 与 commit 两个 hop 落在 click→DOM 关键路径上。实测：
  - **store-update 不在关键路径**：`window.__eurekaTiming` 中 store-update 仅 `mode:"deferred"`，且发生在 t_ui **之后 +361 ~ +614ms**（三样本一致）；它位于 `applyTerminalRecordToRenderer`（终止记录延迟对账），不是 DOM flip 的触发路径。
  - **commit 从不触发**：3 样本 6 条 ring 全为 store-update，**commit 0 条**；插桩点 `ClusterTreeCanvas.tsx:977-1007` 的 `useLayoutEffect` 门控 `terminalPriority && legacyTerminalFacts && !factsStoreActive`，live child-stop 走 facts-store 路径 ⇒ `legacyTerminalFacts=undefined` ⇒ effect 提前 return。
- **因此 `|Σ−D_total|≤max(20ms,5%)` 在八段口径下不可计算** ⇒ `UNDECIDABLE`（观测未建立八段分解；**不判产品红/绿**——D_total 本身健康）。
- **不写 PASS 的理由**：可用 6 跳 epoch 相邻差分 Σ_chain 恒等于 D_total（望远镜折叠，差 0.0ms），但这是把未插桩的 store/commit 整个 ~210ms 渲染段并入单段的结果，**不构成八段分解**，若据此判 PASS 即自欺。

## 二、探针访问是否解掉（怎么解）

- **已解**。上一波 `PermissionDenied` 未复现：本叶对 `test_reports/r17/tree/stop_pilot/**` 与 `test_reports/r17/_harness/stop_pilot_r17.py`（130,258 B）均可读；harness 可导入（`tree_prompt_v3` 冒烟 2278 字符）；真执行经 `test_entry_adapter.py` 完成 4 次跑（s1b/s2/s3/s4），全部真落盘。
- **等价 harness 路径**：`test_reports/r17/_harness/stop_pilot_r17.py --mode child-stop`（R17/R18 `stop_pilot` 既有 harness），CDP 连本实例 cdp 9389。

## 三、8 段实际采集到几段（目标 child）

| 段 | 状态 |
|---|---|
| click / main / bridge / terminal / DOM | ✅ 全样本 |
| kernel | s1b ✅；s3/s4 该行未落（有 bridge→terminal 覆盖请求路径） |
| **store-update** | ❌ 不在路径（deferred，t_ui 后 +361..+614ms） |
| **commit** | ❌ 从不触发（facts-store 路径绕过 legacy effect） |

- 采集到 **6 / 8** 类 hop；缺 **store-update(路径内) + commit**。
- s1b 细节：`kernel_exit(…761.026) > terminal_append(…749)`（−12.026ms）——核**先 append terminal 再返回 202**，kernel 段与 terminal 段时序重叠，naive 顺序不成立。

## 四、Σ−D_total 实测分布

- D_total（child-stop only，n=3）：**249.1 / 252.0 / 260.6 ms**（p50 252.0）。
- Σ_chain（可用 6 跳相邻差分）：260.6 / 252.0 / 249.1 → **Σ−D_total = 0.0ms ×3**（望远镜折叠，非八段结论）。
- Σ_own（有 own_ms 的 hop 求和）：15.092 / 0.0 / 0.001 ms（仅 main+bridge+kernel 有 own_ms）。
- **Σ_8hop：不可组装**（store 路径外 + commit 缺）→ `|Σ−D_total|` 八段口径不可计算。
- 画像：请求路径（click→terminal_append）= **32.6–39.0ms**；渲染路径（terminal_append→DOM）= **216.5–221.6ms**，占 D_total ~85%，即在 store/commit hop 粒度上未插桩。

## 五、四值 + 缺什么（供下一波修插桩后重跑）

- **F2 = `UNDECIDABLE`**。
- **确切缺**：child-stop DOM-flip 关键路径上的**路径内 store-update 时刻**与 **commit 时刻**（terminal-append 与 DOM flip 之间）。当前 store-update 插桩在「延迟对账」路径（`useClusterTreeActions.ts:420-538` `applyTerminalRecordToRenderer`，mode=deferred），commit 插桩在 facts-store 不激活才运行的 legacy `terminalFacts` effect（`ClusterTreeCanvas.tsx:977-1007`）。
- **修插桩方向（下一波，非本叶写面）**：① commit 插桩改挂到 facts-store 生效的终态提交点（或补 `isNodeFactsStoreActive()` 分支）；② store-update 补到快路径（SSE terminal → facts-store 更新）而非仅 deferred 对账；③（可选）kernel/terminal 顺序按「append 先于 handler 返回」对齐，避免负值段。
- 修后重跑同一 harness 即可得八段 Σ 并判阈值——**无需再解探针访问**。

## 六、三段交接

- **(1) 过程**：确认探针/harness 可访问 → 验 5 文件插桩 live-loadable（`@eureka/cluster-tree` alias 指向模块12 **src**，故 commit 插桩随 dev 编译生效）→ 验 offset 56 七口可绑定 + harness 导入 → 注册 offset56 IN USE → `start_dev.py`（full，`EUREKA_LEGACY_BRIDGE_GUARD=1`）就绪 → 4 次 `stop_pilot child-stop`（经 adapter）→ 采 main/bridge/kernel 日志 + truth terminal + `window.__eurekaTiming` → 组装 → 判 `UNDECIDABLE` → `start_dev --stop` → 注册 RELEASED。
- **(2) 交接状态**：**F2 = 未闭合（`UNDECIDABLE`）**；插桩已交 5 段，但 renderer 侧 2 hop（store 路径内 / commit）未落关键路径 → 八段 Σ 不可组装。**非 PASS/FAIL、非 BLOCKED**（被测路径已真进入）。
- **(3) 证据**：`RESULT.json` / `SEGMENTS_TABLE.md` / `SEGMENTS_SUMMARY.json` / `window_eurekaTiming_all.json` / `s1b,s3,s4/stop_pilot.json` / `start_dev_launch.log` / `stop_dev56.log`；原始日志见 `RESULT.json.evidence_refs`。
- **清理**：`start_dev --stop offset56` rc=0；自起 PID 20140/39088/21540/34952 精确终止 + guard_stops kernel/bridge rc0；own 7 口 5229/9389/23389/23390/23392/8826/8835 **全 FREE**；共享 5173=28160 / 5184=26584 / 9333=32644 / 9344=8784 / 23333=32644 / 23344=8784 / 8770=28544 / 8779=27472 / 23336=4556 **前后不变**。
