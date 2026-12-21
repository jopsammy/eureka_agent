---
timestamp: "2026-10-09 04:50:00"
issue_id: "模块0-20261009-04"
status: "已完成"
related_files:
  - "d:/eureka_agent/cherry-studio-v1.9/src/renderer/src/context/NotificationProvider.tsx"
  - "d:/eureka_agent/test_reports/f17_r4/d/r6/b3/p0/b3_run_one.py"
  - "d:/eureka_agent/test_reports/f17_r4/d/r6/b3/p0/b3_abl2_analyze.py"
  - "d:/eureka_agent/test_reports/f17_r4/d/r6/b3/p0/b3_r7_finalize.py"
  - "d:/eureka_agent/test_reports/f17_r4/d/r6/b3/p0/B3ABL_FINAL.md"
affected_modules: ["模块0_核适配层", "模块8_IDE协同面"]
---

# F17 R7-B3 第三枪：可靠度量 + `NotificationProvider` 消融 + 三份拆解

> 任务：用波普尔之剑（popper-sword-coding 六步，变因对照/消融 #7）——**弃用已证不可靠的 `rendered`**，改用可靠度量（commit 速率 + 每 commit longtask），**消融唯一剩余嫌疑 `NotificationProvider`/antd `Notifications`**，并把一次 `updateOneBlock` 的 ~98ms 拆成 (a) dev-measure / (b) 整壳基线 / (c) 消息子树。
> 边界：slot 0 串行、`--rounds 1`（守 §4.16 v32）；探针只落 `B3\`；产品码改动仅限「运行期开关、默认关、可回退」最小门控；**不 commit**；env 失败如实登记；无权拉起 GN-004。

## 第一章：问题分析

- **问题现象**：R7-B3 前序（[B3ABL_FINAL.md](file:///d:/eureka_agent/test_reports/f17_r4/d/r6/b3/p0/B3ABL_FINAL.md)）在 `rendered` 口径下判「空闲期 ~2Hz 整壳重渲基线」，并点名最强剩余嫌疑 = antd `Notifications` 经 `NotificationProvider.tsx:24` 的 `notification.useNotification({showProgress:true})` 反渲染（origin 恒 = `Notifications`、owner 链 `fn→NotificationProvider→App`）——**未独立消融**。
- **影响范围**：F17 渲染性能主线（状态道提交 121ms 刀口的放大器/触发源判定）。
- **根因分析（待消融确认）**：① 前序 `rendered` 对 bail-out fiber 假阳性（§前序已坐实），须换可靠度量；② `NotificationProvider` 是否为常驻重渲的承重 setter，需按「默认关、可回退」门控消融 + 同法基线对照。

## 第二章：消融方案（非修复）

- **消融 N（NotificationProvider）**：`context/NotificationProvider.tsx` —— `window.__b3_ablate_notif === 1` ⇒ **不渲染 `{contextHolder}`**（移除 antd `Notifications`/rc-notification 子树）且 **`showProgress:false`**；带命中计数 `__b3_abl_hit_notif` 自检。**默认 undefined ⇒ 与改前逐字一致**（`showProgress:true` + 渲染 `contextHolder`）。
- **可靠度量器械**：`__b3loc` 升 v3——stage 级 `PerformanceObserver('longtask')`（每 phase 清零）+ `reset_at`；每 phase 两窗（空闲 2.4s / 合成 8×`updateOneBlock` 2.0s）；`changedSlices` 分离 idle/synth。
- **替代方案**：继续用 `rendered`——否决（已证假阳性）；对 `Notifications` 的 state 来源插桩——否决（非最小、且门控已可判）。
- **风险评估**：门控仅测量期启用；默认关 ⇒ 行为与改前逐字一致；消融期临时不渲染通知（仅测量，无功能回归）。改动为纯新增 + 一处标签条件渲染，删除无副作用。

## 第三章：实现步骤（含实际修改）

- [x] 1. `NotificationProvider.tsx`：新增 `__b3AblateNotif` 门控（默认关）+ 命中计数 + `showProgress: !__b3AblateNotif` + `{__b3AblateNotif ? null : contextHolder}`。
- [x] 2. `b3_run_one.py`：`B3_LOC_HOOK` v3（stage longtask observer + `reset_at` + `lt`）；`B3_LOC_RESET/READ` 扩展；`B3_TRAP_HOOK`/`B3_ABL_READ`/`B3_ABL_BARE`/`B3_DIAG`/`_b3_abl_set_js` 加 `notif`；`_run_ablation_phases` 改 base/N/T 三相 + **idle/synth 双窗**（`B3_IDLE_S`/`B3_SYNTH_S`/`B3_SETTLE_S` env 可覆写）。
- [x] 3. 新增分析器 `b3_abl2_analyze.py`（可靠度量）+ 汇总器 `b3_r7_finalize.py`（③④⑤）。
- [x] 4. 运行 slot 0 单实例（`--st1b`）：`B3R7ABL1`（measure ON）+ `B3R7ABL2`（`B3_STUB_MEASURE=1`，measure OFF），均 valid 1/1。
- [x] 5. 写 `B3ABL_FINAL.md` 第三枪章节 + 本档。

## 第四章：预期效果与实际结果（含最终结果）

- **验证方式**：若 `NotificationProvider` 承重，则消融后 idle commit 速率 + 每 commit longtask 显著下降；否则否证。可靠度量须先证有区分力（正控：idle vs synth）。
- **实际结果（可靠度量，`runs\B3R7_FINAL_DECOMP.json`）**：

  | 度量 | base（R1） | N（消融 notif，R1） | 负控 T（R1） |
  |---|---|---|---|
  | 空闲 commit 速率 | 3.73 /s | **4.14 /s（未降，略升＝噪声）** | 3.73 /s |
  | 合成 commit longtask p50 | 93.0 ms | **101.0 ms（未降）** | 106.0 ms |
  | 空闲 longtask 条数 | 0 | 0 | 0 |
  | hits.notif（自检） | 0 | **1（门控确生效）** | 0 |

  - **定论**：`NotificationProvider` **非承重（falsified）**——消融后速率/长任务均无下降。假设落点 file:line = `NotificationProvider.tsx:24`。
- **三份拆解（一次 `updateOneBlock` commit 长任务 = 98.1ms mean / 93.0ms p50）**：
  - **(b) 整壳基线** = 空闲速率 3.73/s × 每 commit longtask 0.0ms = **0.0ms（≈0%）**；
  - **(a) dev-measure** = 合成 longtask Σ 785→627（measure ON→OFF，`_stub_marker=1` 自检）⇒ **19.8ms（≈20%）；Δp50=11.5ms**；
  - **(c) 消息子树** = 98.1 − 0.0 − 19.8 = **78.3ms（≈80%）**。
- **旁证更正**：idle commit 的 `rendered` 恒报 ≈1662（整壳级）但 longtask **恒 0** ⇒ **`rendered` 的「整壳」是 bail-out 假阳性**；前序「常驻整壳重渲基线」在可靠口径下**不成立**（空闲提交廉价）。
- **下一嫌疑**（有效信息，范围外未做）：空闲 ~3.7 次/s 的廉价局部提交与**黑盒 500ms 常驻 pulse 路径**（主进程 `blackbox/runtime.ts:47` → `blackboxHost.ts:253` `onPulse`）同量级；须独立消融该路径坐实。
- **回退方案**：`window.__b3_ablate_notif` 保持 `undefined` 即与改前逐字一致；彻底移除 = 删 `NotificationProvider.tsx:24-32` 门控 + `showProgress` 还原 `true` + `{contextHolder}` 还原。改前快照 = `B3\p0\snap_pre\NotificationProvider.tsx.bak`（改前 SHA256 `BB72A4FF…` → 改后 `C9169D06…`）。**不 commit。**

## 第五章：器械自检 / env / 时限（如实登记）

1. **器械自检全过**：`hits.notif=1`（门控生效）、idle/synth `n>0`、synth `lt_count=8`、`_stub_marker=1`。
2. **env**：本枪 2/2 valid，无 ENV-UNOBSERVABLE / DEAD_ROUND。
3. **§4.16 v32 时限**：`B3R7ABL1` = 295s（合规）；**`B3R7ABL2` = 306s ⇒ 超 5min 上限 6s（登记违规一次）**，原因 = 按任务 ④(b) 要求新增 idle 窗（后续可降窗/减相收敛）。
4. **产品码净改动仅 1 处门控**（默认关、可回退）；器械改动全落 `B3\` 证据域保留。
