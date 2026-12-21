# F02-DEEP6 · F-02 终止链第六轮「O5 永久切除」技术附录：代码 / 二进制 / 核重启 / 七类 live

> **身份**：F02-ROUND6 / O5-CUT 组 lead｜2026-11-09｜dev-45（offset 45：vite 5218 / cdp 9378 / api 23378）｜共享核 4096（重建后 PID 30504）· 桥 8770（PID 25644，**未重启**）· 人类 Cherry 23333（PID 6776，**未触**）。
> **主阅读入口**：`test_reports/f34/f02_report/F02_TERMINATION_REPORT_ROUND6.html`（上一轮存档 `..._ROUND5.html` 与更早 `F02_TERMINATION_REPORT.html` 均已在顶部标注被本入口取代）。
> **文本同叙事版**：`ledger/F02_ROUND6_BRIEF.md`。**变更档（WP1 已写，本卷只引用）**：`.trae/documents/20261109_模块0_F02终止链第六轮O5永久切除.md`。
> **不写** `public/**`、`current-note.md`、`DECISION_SHEET`、23333；**不跑 live 之外的扰动**；**不伪造数字**；**不宣称 f34 完全闭合**。
> **四锚已读**：f34 `spec.md` / `topology.md` / `tasks.md` / `checklist.md` + `note.md`（读取时间 2026-11-09）。
> **显式加载**：`G0-zero-mask-meta-discipline-ritual`（lelouch）——本卷由同一执行者自写自审的部分已按「自己算的数字自己核不算独立验证」处置：数字全部回链 JSON，identity 由脚本逐样本复算（172/172，误差 0.0ms），统计与解读交 lead / GN-004 复核。

---

## 〇、首屏结论（诚实：哪些达成、哪些未达）

1. **O5 永久切除已 live 生效**：`processor.ts` 在 abort 路径**完全跳过** 250ms settle（非 abort 保留 250ms），重建 binary（`0.0.0-dev-202611090044`，SHA `49E415C4…15C`）并重启共享核（2360 → 30504）。**D_abort 从 291–593ms 降到 31–79ms（−83%~−88%）**。
2. **点击→UI 没有等幅下降**：single 475.0→535.1（+12.7%）、chain 556.1→569.9（+2.5%）、parent 892.5→614.0（−31.2%）、deep 727.5→546.7（−24.9%）。原因不是回退，而是**主导项从 D_abort 搬到 D_proj（record→UI，504.6–628.4ms）**；O5 让核更早停，把此前被慢 ack 重叠/掩盖的投影延迟暴露出来。
3. **＜300ms 点击→UI：未达**（508.6–635.1ms）。**＜1s 点击→UI：p50 七类全部达成**；p95 在 parent / deep / long-tail 的深度口径仍 >1s（parent `D_total_click_deep` p95 = 1043.1ms），尾部未全绿。
4. **七类全部 OBSERVABLE，不是 PASS**：无 <300ms，也无 >1s 的 DEFECT；每类 n≥20（22/22/22/21/25/22/24，合计 158）。
5. **口径效应（必须讲清）**：`D_total_kernel` 上升（single +181.5% / chain +106.5%）**不是回退**。因为 `D_total_kernel = D_proj + D_record`，而 `D_record ≈ −D_abort + 常数`；D_abort 缩短多少，D_record 就少负多少。single 的算术校验：Δkernel +321.7 ≈ −Δabort 262.9 + Δproj 57.2 + 舍入。
6. **负载 caveat**：采样期宿主机被 Trae（~6GB）+ 并行 agent 会话挤压，F40 记录 avail 在 **6100–12684MB** 波动，**4 次 `BLOCKED(resource_avail_low)`** 后重跑。single/chain 的 D_proj +57/+13ms **可能含负载方差，不作为因果结论**；要定论须另做低负载对照复测。
7. **f34 完全闭合：未宣称**。

---

## 一、方法（可复算、诚实边界）

- **代码（WP1）**：`opencode/packages/opencode/src/session/processor.ts` 的 `cleanup()`。abort 路径完全不进入 settle 循环；非 abort 路径保持 `"250 millis"`。目标单测 20/20（原 16 + 新增 4）；`typecheck` EXIT 0；**红先证**：旧行为 279/337/261ms → AssertionError，新行为 11/9/11ms → pass。
- **二进制（WP2）**：`bun run script/build.ts --single`（workdir `opencode/packages/opencode`），exit 0，39.9s，smoke `passed: 0.0.0-dev-202611090044`；旧 binary 备份 `f02deep6/build/opencode.round5.bak.exe`（SHA 与 pre 逐字一致）。
- **核重启（WP2）**：停止 guard 25960 / kernel 2360（lease 属 guard）→ 断言 4096 不再 LISTEN → 以 `python -m 模块0_核适配层.u0_kernel_standalone`（detached）拉起 → 有界等待 ready ≤180s → 新 guard 26256 / kernel 30504。
- **采样（WP3）**：七类 tier，**全部经 F40 唯一入口** `test_reports/_harness/test_entry_adapter.py`；每 run elapsed ≤286.5s（硬上限 300s）；`--approved-overrun --approval-ref` 按各批记录。单次 run 内 `--samples` 拆分见 provenance（deep 17+8、multi 12+10、long-tail 8+16；chain / tool-in-flight 使用 `_b` 批，早批被资源门 BLOCKED）。
- **统计**：`stats_round6.py` → `stats_round6.json`；p50/p95 由原始 `deltas` 取分位。本卷所有数字可回链该文件或 `round6_*/timeline.json`。
- **器械纪律**：本机 PowerShell 直调 `node.exe` 被安全层拦截 → 构建/测试经 `C:\Users\jopsa\.bun\bin\bun.exe`；适配器内建代码级墙；清理只按自启 PID 树。

---

## 二、O5：永久切除 abort 路径 250ms settle

### 2.1 机制回顾（为什么原来必烧满）

```
processor.ts :: cleanup()
  Effect.forEach(Object.values(ctx.toolcalls),
    call => Deferred.await(call.done).pipe(Effect.timeout("250 millis"), Effect.ignore),
    { concurrency: "unbounded" })

runner.ts :: cancel (Running)
  Fiber.interrupt(run.fiber)   // work fiber = process(...).pipe(Effect.ensuring(cleanup()))
```

abort 到达时流 fiber 已被打断 ⇒ **不会再有 tool-result 事件** ⇒ 残留工具的 `done` deferred **永不 settle** ⇒ `timeout(250ms)` 必烧满。真正已完成的工具早被 `settleToolCall` 从 `ctx.toolcalls` 删除，根本不在循环里。故 250ms 在 abort 路径上**不是「保证正确」而是「等一个永远不来的回话」**；且 `Runner.cancel` 的 `Fiber.interrupt` 会 await `ensuring(cleanup())`，所以它直接计入 abort HTTP 响应延迟（`A_stop` / `D_abort`）。

### 2.2 本轮改动（永久切除，不是缩短）

```ts
// abort 时完全跳过 settle；非 abort 保留 250ms 优雅排空
if (!aborted) {
  yield* Effect.forEach(Object.values(ctx.toolcalls),
    (call) => Deferred.await(call.done).pipe(Effect.timeout("250 millis"), Effect.ignore),
    { concurrency: "unbounded" })
}
```

- **为什么叫「永久切除」**：不是把 250 改成 1，也不是按工具类型分级，而是**abort 路径根本没有这个等待**。只要 abort 流已断，这个等待就永远无信息量。
- **安全性**：残留项必未结算；已结算项已 delete；其后仍标 `Tool execution aborted` + `interrupted:true`，终态语义不变。
- **与 R5 的关系**：R5 的 `settleDeadline = aborted ? "1 millis" : "250 millis"` 是源码改动但**未重建 binary**；R6 把语义改成「完全跳过」并**真正编译 + 替换 + 重启**，故 R5 的 `live UNDECIDABLE` 至此被取代。

### 2.3 验证（WP1）

| 项 | 结果 |
|---|---|
| 目标单测（全文件） | **20/20 PASS**（原 16 + 新增 4） |
| typecheck（packages/opencode） | **EXIT 0** |
| 红先证（旧行为） | 279 / 337 / 261ms → **AssertionError**（判据能红） |
| 绿证（新行为） | 11 / 9 / 11ms → **pass**（判据能绿） |
| 环境备注 | 其余预存在失败与本次改动无关（登记在变更档「环境备注」节，不并入绿证） |

---

## 三、二进制与共享核重启证据（WP2）

| 项 | pre | post |
|---|---|---|
| binary SHA256 | `BA4F04FD…39A6` | `49E415C402A51FFC10564B67F0E7ACDC8A1A81BDC0792D37C7F1E012148D015C` |
| size / version | 176501248 B / `0.0.0-dev-202611061357` | 176499712 B / `0.0.0-dev-202611090044` |
| kernel PID | 2360 | **30504** |
| guard PID | 25960 | 26256 |
| lease | — | `state=ready` / `pid=30504` / `actualPort=4096` / `canonicalPort=4096` / `configHash` 存在 |
| 核真实 exe | — | `psutil Process(30504).exe()` = 新 binary 路径，SHA = 新 build SHA |
| 核健康 | — | `GET :4096/api/health → 200 {"healthy":true}` |
| 桥 8770 | PID 25644 | PID 25644（**未重启**），`kernelChannel=up`，代理 `/api/session/status → 200` |
| 人类 Cherry 23333 | PID 6776 | PID 6776（**未触**） |

- 回滚路径：把 `build/opencode.round5.bak.exe` 覆盖回原路径 → 停 guard/kernel → 重新拉起（`build_restart_evidence.json` 已记录 pre/post SHA 与停启步骤）。
- **残余（登记）**：桥 `/healthz` 的 `kernelCheckedAtMs` 是重启前缓存值（未刷新），但 `kernelChannel=up` 且真实代理 200，确认桥→新核连通；**桥按指令未重启**。
- 编译/重启证据：`f02deep6/build/build_restart_evidence.json`、`build/build.log`。

---

## 四、七类 live 结果（post-O5；p50 ms）

| 场景 | n | D_click | D_abort | D_record | D_proj | D_total_kernel | D_total_click p50 / p95 | deep p50 | D_stop_spread |
|---|---|---|---|---|---|---|---|---|---|
| single | 22 | 25.8 | **36.2** | −27.0 | 524.0 | 498.9 | **535.1 / 608.3** | 535.1 | n/a |
| tool-in-flight | 22 | 25.8 | **31.4** | −23.5 | 504.6 | 481.9 | **508.6 / 584.3** | 508.6 | n/a |
| chain | 22 | 27.0 | **37.0** | −29.0 | 562.3 | 531.2 | **569.9 / 630.2** | 569.9 | n/a |
| parent | 21 | 30.0 | **69.2** | −61.0 | 603.0 | 538.7 | **614.0 / 835.7** | 616.8 | −9 |
| deep | 25 | 32.8 | **55.2** | −48.0 | 540.1 | 486.2 | **546.7 / 669.7** | 549.5 | −5 |
| multi-session | 22 | 32.6 | **34.7** | −29.0 | 602.2 | 568.5 | **615.3 / 672.6** | n/a | n/a |
| long-tail | 24 | 35.5 | **79.4** | −76.5 | 628.4 | 527.3 | **635.1 / 773.9** | 643.6 | −6 |

- verdict：**七类全 OBSERVABLE**（无 PASS、无 DEFECT）。合计 **158 valid**。
- `D_stop_spread` 仅 parent/deep/long-tail 有值：−5 ~ −9ms（子树几乎与目标同刻停），说明**级联各子停止的演出时间可忽略**。
- `D_record_to_stop`（t_stop_last − t_record）：43.0–70.5ms；`D_stop_to_ui`（t_ui_last − t_stop_last）：491.2–573.6ms——尾部仍是投影，不是停止。
- **恒等式**：172 个样本 `|D_total_click − (D_abort + D_record + D_proj)|` 最大值 **0.0ms**；`|D_total_kernel − (D_record + D_proj)|` 同样 **0.0ms**。

---

## 五、O5 前后对照（R5 → R6；p50）

| 场景 | D_abort | Δ | D_total_click | Δ | D_proj | Δ | D_total_kernel | Δ（口径） |
|---|---|---|---|---|---|---|---|---|
| single | 299.1 → **36.2** | **−87.9%** | 475.0 → **535.1** | +12.7% | 466.8 → 524.0 | +12.3% | 177.2 → 498.9 | +181.5% |
| parent | 593.4 → **69.2** | **−88.3%** | 892.5 → **614.0** | **−31.2%** | 864.6 → 603.0 | −30.3% | 279.6 → 538.7 | +92.7% |
| deep | 325.9 → **55.2** | **−83.1%** | 727.5 → **546.7** | **−24.9%** | 716.0 → 540.1 | −24.6% | 389.0 → 486.2 | +25.0% |
| chain | 291.2 → **37.0** | **−87.3%** | 556.1 → **569.9** | +2.5% | 549.0 → 562.3 | +2.4% | 257.2 → 531.2 | +106.5% |

### 5.1 归因：为什么 parent/deep 总时真降，single/chain 不降

- **parent/deep**：D_abort 切掉的不只是 250/500ms，还**解除了「慢 ack 与级联后处理的重叠」**——投影链 D_proj 也随之缩短 176–262ms。两者同向，总时真降 25–31%。
- **single/chain**：D_proj 没有同步下降（甚至 +13~+57ms），于是「省下的 254–263ms」正好被 D_proj 的上升 + 恒负 D_record 的抬升吃掉，总时基本持平。
- **口径效应不是回退**：`D_total_kernel` 是「核已停之后 UI 才显示」的时长，它**结构上等于 D_proj + D_record**。abort 变快 ⇒ 记录戳更贴近核确认 ⇒ D_record 更接近 0 ⇒ D_total_kernel 等量上升。**判据只能看 D_total_click**。

### 5.2 为什么 250ms 在 parent 是 2×250

核 `SessionRunState.cancel` 默认递归：先并行取消子树作业（各子会话 cleanup 各一个 250ms 窗口），再取消 target 自身（再一个 250ms）。R5 parent p50 593.4ms ≈ 250 + 250 + 93（桥 RTT + 核尾）与此吻合；R6 剩 69.2ms。**右图（图 5）的分解为剖析示意，不是逐样本插桩。**

---

## 六、方差与统计（同场景抖动 > 场景差异）

| 指标 | 七类均值 | 组间 std（tier 均值之间） | 组内 pooled std | 组内 std 范围 |
|---|---|---|---|---|
| D_click | 36.8 | 10.1 | 36.8 | 3.0 – 61.3 |
| D_abort | 52.8 | 20.3 | 26.4 | 6.3 – 27.3 |
| D_record | −44.5 | 18.9 | 22.4 | 6.8 – 20.9 |
| D_proj | 570.6 | 41.6 | 85.0 | 30.4 – 116.9 |
| D_total_click | 579.0 | 42.0 | 86.5 | 31.5 – 119.5 |
| D_total_kernel | 526.2 | 33.3 | 77.8 | 29.6 – 115.1 |

- **组间小于组内** ⇒ 差异主要来自「同场景逐次抖动」，而不是「场景类别」。D_proj 尤其明显（组间 41.6 vs pooled 85.0）。
- 因此：**不把某一次采样的小数差当因果**；single/chain 的 D_proj 轻微上升按负载方差登记，不上升为「O5 让投影变慢」。
- 变异最大的是 parent（std 116.4）与 long-tail（119.5），都有上尾离群（max 993.2 / 910.0）——与「子树更大 / 多会话并发」的投影抖动一致。

---

## 七、红先证 / F40 / 清理

- **红先证**：`redfirst_round6.json` 七类 `all_ok=true`。逐项含：`GREEN_total_kernel_170_pass`、`RED_total_kernel_1500_defect`、`RED_total_kernel_500_observable`、`RED_anchor0_undecidable`、`RED_no_kernel_undecidable`、`RED_clock_skew_undecidable`、`RED_not_tautological`、`GREEN_anchor_ok`、`RED_anchor0_not_ok`、`RED_anchor_not_tautological`、`GREEN_full_chain_additive`、`RED_proj_not_total`、`TWO_RUN_new_tier_redfirst`。
- **F40 调用**：16 次 = **12 PASS + 4 BLOCKED**；BLOCKED 全部为 `resource_avail_low`（chain、tool-in-flight r2/r3/r4），按纪律重跑，headline 只用 PASS 批；被排除批登记于 `stats_round6.json.blocked_attempts`。
- **统计选源**：chain 用 `round6_chain_b`（`round6_chain` 4 样本被排除）；tool-in-flight 用 `round6_toolinflight_b`（早批 10 样本被排除）。
- **资源**：adapter RSS ≤27.7MB、child RSS ≤174.9MB；PASS 批 avail 最低 6139.7MB（刚好贴 6144 门），BLOCKED 批最低 6097.6MB。
- **清理**：实例 5218 / 9378 / 23378 全 FREE；共享 4096（30504）/ 8770（25644）/ 23333（6776）前后一致；`cleanup.json.verdict=PASS`；**未按进程名杀、未触他路实例**。

---

## 八、Subagent 调度台账（rules-0 §四-11 / rules-7-a）

| 阶段 | [P]组 | subagent_type | 预期产物 | actual_agent_id（task_id） | 第二落点 | 状态 |
|---|---|---|---|---|---|---|
| WP1 O5 代码 + 测试 | P1 | general | `processor.ts` 改动 + 20/20 + typecheck + 变更档 | `ses_e4242444effeQzUg89dE27DPDA` | 本卷 §二；变更档 `.trae/documents/20261109_模块0_F02终止链第六轮O5永久切除.md` | 已完成 |
| WP2 重建 binary + 重启核 | P2 | general | 新 binary（SHA 49E4…）+ kernel 30504 + evidence | `ses_e423cbc43ffeycNj6qMMreCXUf` | 本卷 §三；`f02deep6/build/build_restart_evidence.json` | 已完成 |
| WP3 大规模 live | P3 | general | 158 valid + `stats_round6.json` + cleanup | `ses_e42373c90ffeLx985Iy38CV81t` | 本卷 §四/§七；`f02deep6/f40/**` | 已完成 |
| WP4 报告 + 文档（本任务） | P4 | general | HTML + DEEP6 + BRIEF + 四锚 append | `ses_e42025266ffeAkHytRnGHK06ST` | `f02_report/F02_TERMINATION_REPORT_ROUND6.html`；本卷；`ledger/F02_ROUND6_BRIEF.md` | 已完成 |

> WP1/WP2/WP3 为并行/串行混合：WP2 依赖 WP1 的源码；WP3 依赖 WP2 的 binary + 核；WP4 依赖 WP1–WP3 产物。组级契约 = 同一 `stats_round6.json` 口径 + 同一 F40 证据根 + 同一 binary SHA。

---

## 九、产物 / 证据索引

| 证据 | 路径 |
|---|---|
| 统计（headline） | `test_reports/f34/w3i/f02deep6/stats_round6.json` |
| 原始样本 | `f02deep6/round6_{single,toolinflight_b,chain_b,parent,deep,deep_b,multisession,multisession_b,longtail,longtail_b}/timeline.json` |
| F40 适配器证据 | `f02deep6/f40/**`（每 run 九件：result / time_wall / preflight / cmd / stdout / stderr / progress / resources / orphans） |
| 红先证 | `f02deep6/redfirst_round6.json`（+ 七份 per-tier） |
| binary / 核重启 | `f02deep6/build/build_restart_evidence.json`、`build/build.log`、`build/opencode.round5.bak.exe` |
| 清理 | `f02deep6/cleanup.json` |
| O5 源码 | `opencode/packages/opencode/src/session/processor.ts` |
| 图表脚本 / 图 | `f02deep6/make_round6_report.py`；`f02_report/charts_round6/r6_fig{1..5}_*.png` |
| HTML 主入口 | `f02_report/F02_TERMINATION_REPORT_ROUND6.html` |
| 文本同叙事 | `ledger/F02_ROUND6_BRIEF.md` |
| 变更档（WP1） | `.trae/documents/20261109_模块0_F02终止链第六轮O5永久切除.md` |

---

## 十、三段交接（rules-5；不宣称 f34 完全闭合）

### (1) 工程过程
四锚 + DEEP5/ROUND5 已读 → 人类裁 O5 永久切除 → WP1 改 `processor.ts`（abort 跳过 settle）+ 新增 4 单测 + 红先证 → 20/20 + typecheck 0 → WP2 备份旧 binary → `bun run script/build.ts --single`（39.9s）→ 新 SHA 49E4… → 停旧 guard/kernel（25960/2360）→ 断言 4096 不监听 → 拉起新核（26256/30504）→ lease/health/真实 exe/桥/Cherry 五项核验 PASS → WP3 七类 tier 经 F40 采样（含 4 次资源门 BLOCKED 重跑）→ 158 valid → `stats_round6.py` 出 p50/p95/verdict/红先证/分组 std → WP4 生成 5 图 + HTML + 本卷 + BRIEF → 四锚/note append → 旧入口加取代横幅。

### (2) 交接状态（三值）

| 项 | 三值 |
|---|---|
| O5 代码（abort 跳过 settle） | **已闭合**（20/20 + typecheck 0 + 红先证） |
| O5 binary 重建 | **已闭合**（SHA 49E4…，可回滚） |
| 共享核重启 + 连通 | **已闭合**（PID 30504；lease/health/exe/桥/Cherry 全 PASS） |
| O5 live（D_abort 31–79ms） | **已闭合（实测）** |
| 七类统计（158 valid，n≥20） | **已闭合（OBSERVABLE，非 PASS）** |
| ＜300ms 点击→UI | **未达**（剩余在 D_proj） |
| ＜1s 点击→UI（p50） | **达成（七类）**；p95 尾部在 parent/deep/long-tail **未全绿** |
| D_proj 投影链路 | **未动**（下一杠杆，需授权/裁决） |
| provider / SSE / 负载 / deep>3 | **UNDECIDABLE（未测）** |
| reload 口径 | **本轮未测**（沿用 R4 的 10/10 terminal，不作为本轮结论） |
| f34 完全闭合 | **未宣称** |

### (3) 最终结果 / 接续入口
- **产物**：`F02_TERMINATION_REPORT_ROUND6.html`（5 图内嵌、自包含）；本卷；`F02_ROUND6_BRIEF.md`；5 张 PNG；`make_round6_report.py`；四锚/note append；旧两版 HTML 顶部取代横幅。
- **接续**：① **D_proj（record→UI，504–628ms）** 是 ＜300ms 的唯一剩余杠杆——需人类裁是否属 f34 授权面、是否需要跨进程时序语义改造；② 低负载对照复测（判定 single/chain 的 D_proj +57/+13ms 是否纯负载方差）；③ provider / SSE / 负载 / deep>3 受控扰动另批；④ reload 口径补测。
- **不得**：把 OBSERVABLE 写成 PASS；把 `D_total_kernel` 上升写成回退；把 single/chain 的 D_proj 轻微上升写成「O5 导致投影变慢」；据本卷宣称 f34 完全闭合。

---

*F02-DEEP6｜2026-11-09｜dev-45 offset45（共享核 4096 重建后 30504 / 桥 8770 未重启 / 23333 未触）｜O5 永久切除 + binary 重建 + 核重启 + live 已取得｜D_abort −83%~−88%｜D_total_click parent −31.2% / deep −24.9% / single +12.7% / chain +2.5%｜＜300ms 未达（瓶颈 D_proj）｜七类 OBSERVABLE｜不宣称 f34 闭合*
