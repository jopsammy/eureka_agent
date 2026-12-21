# F02-ROUND6-BRIEF · F-02 终止链第六轮简报（文本同叙事版）

> **身份**：F02-ROUND6 / O5-CUT 组｜2026-11-09｜dev-45（offset 45：vite 5218 / cdp 9378 / api 23378；共享核 4096 重建后 30504；桥 8770 PID 25644 未重启；人类 Cherry 23333 PID 6776 未触）。
> **性质**：`test_reports/f34/f02_report/F02_TERMINATION_REPORT_ROUND6.html` 的**文本同叙事版**；HTML 为主阅读入口，本文件用于文本检索，两者数字一致。
> **技术附录**：`F02_DEEP_DIVE_6.md`。上一轮：`F02_ROUND5_BRIEF.md` / `F02_TERMINATION_REPORT_ROUND5.html`（已在顶部标注被本轮取代）。
> **变更档**：`.trae/documents/20261109_模块0_F02终止链第六轮O5永久切除.md`（WP1 已写，本文件只引用）。
> **未宣称**：f34 完全闭合；＜300ms 点击→UI 达成；七类 PASS（它们是 OBSERVABLE）；D_proj 负载差异为因果。

---

## 〇、30 秒总览

| 指标 | 数值 | 说明 |
|---|---|---|
| D_abort single | 299.1 → **36.2 ms**（−87.9%） | R5 → R6，n=22 |
| D_abort parent | 593.4 → **69.2 ms**（−88.3%） | n=21；切掉 2×250ms |
| D_abort deep / chain | 325.9→**55.2** / 291.2→**37.0** | −83.1% / −87.3% |
| 点击→UI parent / deep | 892.5→**614.0**（−31.2%）/ 727.5→**546.7**（−24.9%） | 总时真降 |
| 点击→UI single / chain | 475.0→**535.1**（+12.7%）/ 556.1→**569.9**（+2.5%） | 投影抵消，基本持平 |
| ＜300ms 点击→UI | **未达**（508.6–635.1ms） | 剩余在 D_proj |
| ＜1s 点击→UI（p50） | **达成（七类）**；p95 尾部 parent/deep/long-tail 仍 >1s | parent deep 口径 p95 1043.1ms |
| verdict | 七类全 **OBSERVABLE**（158 valid，每类 n≥20） | 无 PASS、无 DEFECT |
| f34 完全闭合 | **未宣称** | — |

**一句话**：O5 把核 abort 路径上「必烧满」的 250ms settle **永久切除**（不是缩短），并**重建二进制 + 重启共享核**让它真生效——确认→核停从 291–593ms 掉到 31–79ms（−83%~−88%）。但**点击→UI 没等幅下降**：主导项已从 D_abort **搬到 D_proj（record→UI，505–628ms）**。这是「拆掉收费站」：闸口通了，但下一个路口本来就堵，只是以前被闸口挡住了。

### 30 秒七问

1. **本轮目标**：把 O5 从「源码已改、live UNDECIDABLE」（R5 遗留）推进到「binary 重建 + 核重启 + live 取得」，并给出七类场景与多轮对照。
2. **做了什么**：WP1 改 `processor.ts`（abort 完全跳过 settle）+ 新增 4 单测 + 红先证；WP2 备份旧 binary → 重建（39.9s）→ 停旧核（25960/2360）→ 拉起新核（26256/30504）→ 五项核验 PASS；WP3 七类 tier 经 F40 采样 158 valid；WP4 5 图 + HTML + DEEP6 + BRIEF + 四锚 append。
3. **改了什么**：`processor.ts` 的 `cleanup()` abort 分支；binary SHA `BA4F04FD…` → `49E415C4…15C`；核 PID 2360 → 30504。**未改** 桥、Cherry 23333、`public/`。
4. **核心结果**：D_abort −83%~−88%；D_total_click parent −31.2% / deep −24.9%，single +12.7% / chain +2.5%；七类 OBSERVABLE。
5. **距目标**：＜300ms 未达，缺口 100%；但剩余 505–628ms 全在投影段，核侧已无剩余杠杆。
6. **新分叉**：无新设计分叉；未决 = ③「D_proj 是否属 f34 授权面 / 是否要跨进程时序改造」、低负载对照复测、provider/SSE/负载/deep>3、reload 口径补测。
7. **下一步**：D_proj 立项（需人类裁）→ 低负载对照复测 → 其余 UNDECIDABLE 项另批。

---

## 一、这一轮做了什么 / 改了什么

| 项 | 文件 | 行为 | live | 证据 |
|---|---|---|---|---|
| **O5** 永久切除 | `opencode/.../session/processor.ts` `cleanup()` | abort 路径**完全不进入** settle 循环（非 abort 保留 250ms） | **已取得**（D_abort 31–79ms） | 20/20 单测；typecheck 0；红先证 279/337/261ms→红、11/9/11ms→绿 |
| **binary** | `dist/opencode-windows-x64/bin/opencode.exe` | 备份旧 → `bun run script/build.ts --single`（exit 0，39.9s）→ 新 SHA `49E415C4…15C` | 已生效 | `build_restart_evidence.json`；回滚备份 `build/opencode.round5.bak.exe` |
| **核重启** | 共享核 4096 | 停 25960/2360 → 断言不监听 → 拉起 26256/30504 → lease/health/真实 exe/桥/Cherry 五验 PASS | 已生效 | 同上 |
| **七类 live** | `f02deep6/round6_*` | single / tool-in-flight / chain / parent / deep / multi-session / long-tail 各 n≥20 | 158 valid | `stats_round6.json`；`f40/**` |
| **HTML** | `F02_TERMINATION_REPORT_ROUND6.html` | 5 图内嵌 + 时间链 + 悬停名词 + 分析矩阵 + 多轮/前后/七类/方差表 + 旧结论废弃清单 | — | 自检 PASS（外链 0、data URI 5） |
| **旧入口** | ROUND5 / 第四轮 HTML | 顶部加「已被 ROUND6 取代」横幅 | — | 两文件头部 |

**没做的**：未写 `public/**` / `current-note` / `DECISION_SHEET` / 23333；未动 D_proj 投影链路；未做低负载对照；未测 provider/SSE/负载/deep>3；未宣称 f34 完全闭合。

---

## 二、多轮下压（single 口径，p50 ms）

| 轮 | 主要优化点 | 改了什么（文件 / 行为） | D_abort | D_total_click | ＜300ms | ＜1s |
|---|---|---|---|---|---|---|
| R1 DEEP | 全链分解基线 | 仅探针 / 分解（无产品改） | 1665.8 | 2150.1 | 否 | 否 |
| R2 DEEP2 | D_abort 四段分解；A_pre 主导 | 仅分解 / 杠杆清单（无产品改） | 1583.2 | ≈2080 | 否 | 否 |
| R3 DEEP3 | O1 children BFS（建模）、O8 预终止 UI、O9 面板持久化 | `EurekaAgentService.ts`：`childrenOfKernelSession` / `kernelTreeDescendants`；`preTerminationOverlay.ts` + NodeActionPanel / ClusterTreeNode；ClusterTreeTrigger sessionStorage | 1583.3（pre-O1） | ≈2080 | 否 | 否 |
| R4 EXTREME | O1 live + N5 push-mirror | 同上 + `pollKernelSessionIdle` push mirror | 350.6 | 636 / 1120 / 932 / 674 | 否 | 部分（single） |
| R5 EXTREME5 | O2 abort 先发 + 并发枚举；O3 递归取消确证跳中断 | `EurekaAgentService.ts`：`terminateClusterNode` / `SessionCascadeScope` / `runSessionCascade`；`processor.ts` settleDeadline=1ms/250ms（源码，未重建 binary） | 299.1 / 593.4 / 325.9 / 291.2 | 475.0 / 892.5 / 727.5 / 556.1 | 否 | 是（四类） |
| **R6 O5-CUT** | **O5 永久切除 + 重建 binary + 重启共享核** | `processor.ts` abort 完全跳过 settle；binary `0.0.0-dev-202611090044`；kernel 30504 | **36.2 / 69.2 / 55.2 / 37.0** | **535.1 / 614.0 / 546.7 / 569.9** | 否（D_abort 已 <140ms，但 click→UI 仍 508–635ms） | 是（七类 p50） |

> R2/R3 的 D_total_click 为正常档 p50（R2 实测 2080.1；R3 沿用 pre-O1 基线），**未按 R6 口径复测**；跨轮看量级与方向，不把不同 n 的小数差当精确结论。

---

## 三、O5 前后对照（R5 → R6，p50）

| 场景 | D_abort | Δ | D_total_click | Δ | D_proj | Δ | D_total_kernel | Δ（口径） |
|---|---|---|---|---|---|---|---|---|
| single | 299.1→**36.2** | **−87.9%** | 475.0→**535.1** | +12.7% | 466.8→524.0 | +12.3% | 177.2→498.9 | +181.5% |
| parent | 593.4→**69.2** | **−88.3%** | 892.5→**614.0** | **−31.2%** | 864.6→603.0 | −30.3% | 279.6→538.7 | +92.7% |
| deep | 325.9→**55.2** | **−83.1%** | 727.5→**546.7** | **−24.9%** | 716.0→540.1 | −24.6% | 389.0→486.2 | +25.0% |
| chain | 291.2→**37.0** | **−87.3%** | 556.1→**569.9** | +2.5% | 549.0→562.3 | +2.4% | 257.2→531.2 | +106.5% |

**归因**：parent/deep 真降，因为 O5 同时解除了「慢 ack 与级联后处理的重叠」，D_proj 也缩短 176–262ms；single/chain 的 D_proj 未同步下降，省下的 254–263ms 被投影与恒负 D_record 的抬升抵消。

**口径效应（防误读）**：`D_total_kernel = D_proj + D_record`；`D_record ≈ −D_abort + 常数`。abort 变快 ⇒ D_record 变「没那么负」⇒ D_total_kernel 等量上升。**这不是回退**，判据只看 `D_total_click`。

**parent 为什么是 2×250**：核 cancel 默认递归——先并行取消子树作业（各子 cleanup 一个 250ms），再取消 target 自身（再一个 250ms）。R5 593.4 ≈ 250+250+93；R6 剩 69.2。

---

## 四、七类场景（Round6，p50 / p95 ms）

| 场景 | n | D_click | D_abort | D_record | D_proj | D_total_click p50 / p95 | deep p50 | D_stop_spread | verdict |
|---|---|---|---|---|---|---|---|---|---|
| single | 22 | 25.8 | 36.2 | −27.0 | 524.0 | 535.1 / 608.3 | 535.1 | n/a | OBSERVABLE |
| tool-in-flight | 22 | 25.8 | 31.4 | −23.5 | 504.6 | 508.6 / 584.3 | 508.6 | n/a | OBSERVABLE |
| chain | 22 | 27.0 | 37.0 | −29.0 | 562.3 | 569.9 / 630.2 | 569.9 | n/a | OBSERVABLE |
| parent | 21 | 30.0 | 69.2 | −61.0 | 603.0 | 614.0 / 835.7 | 616.8 | −9 | OBSERVABLE |
| deep | 25 | 32.8 | 55.2 | −48.0 | 540.1 | 546.7 / 669.7 | 549.5 | −5 | OBSERVABLE |
| multi-session | 22 | 32.6 | 34.7 | −29.0 | 602.2 | 615.3 / 672.6 | n/a | n/a | OBSERVABLE |
| long-tail | 24 | 35.5 | 79.4 | −76.5 | 628.4 | 635.1 / 773.9 | 643.6 | −6 | OBSERVABLE |

**方差**：组间 std（tier 均值之间）D_total_click 42.0 vs 组内 pooled 86.5 ⇒ 抖动主要是「同场景逐次」而非「场景类别」。parent（std 116.4）/ long-tail（119.5）离散最大。

---

## 五、结论横幅 + 旧结论废弃清单

- **＜300ms 点击→UI：未达**（508.6–635.1ms，缺口在 D_proj）。
- **＜1s 点击→UI：p50 七类达成**；p95 在 parent/deep/long-tail 深度口径仍 >1s。
- **O5 收益明确且解析正确**：abort 流已断 ⇒ 残留 done 永不 settle ⇒ 原 250ms 必空等。
- **七类 OBSERVABLE ≠ PASS；f34 完全闭合未宣称。**

| 旧结论 | 出处 | 现状 | 取代者 |
|---|---|---|---|
| D_abort 1.1–1.6s，＜300ms 物理不可达 | R1 | 废弃 | O1 + O5；现 31–79ms，＜300ms 的障碍已换成 D_proj |
| A_pre 主导 ~72% | R2/R3 | 废弃 | O1（post-O1 A_pre 24.7ms） |
| A_stop 250ms 是剩余主项 | R4 | 废弃 | O5（已永久切除并 live） |
| O5 live = UNDECIDABLE（binary 未重建） | R5 | 废弃 | R6（binary 重建 + 核重启 + live） |
| 点击→UI ≈2080ms 为全链基线 | R2/R3 | 仅历史基线 | 现七类 p50 508.6–635.1ms |
| D_total_kernel 上升 = 回退 | 常见误读 | 口径错误 | 它 = D_proj + D_record，随 abort 缩短而升 |

---

## 六、证据 / 复算 / 交接

- **唯一入口**：`test_reports/_harness/test_entry_adapter.py`（F40）；16 次调用 = 12 PASS + 4 BLOCKED（`resource_avail_low`，重跑）；每 run elapsed ≤286.5s。
- **样本**：`f02deep6/round6_{single,toolinflight_b,chain_b,parent,deep,deep_b,multisession,multisession_b,longtail,longtail_b}/timeline.json`。
- **统计**：`f02deep6/stats_round6.json`；红先证 `redfirst_round6.json`；清理 `cleanup.json`；binary/核 `build/build_restart_evidence.json`。
- **复算**：读 `timeline.json` 的 `samples[].deltas` 取 p50/p95。恒等式：172 样本 `|D_total_click−(D_abort+D_record+D_proj)|` 最大 0.0ms。
- **交接三值**：O5 代码/单测/红先证 已闭合；binary/核重启/live 已闭合；七类统计 已闭合（OBSERVABLE）；＜300ms 未达；D_proj / provider / SSE / 负载 / deep>3 未动或 UNDECIDABLE；f34 完全闭合未宣称。

---

## 七、三段交接（rules-5）

- **(1) 工程过程**：四锚 + DEEP5/ROUND5 → 人类裁 O5 永久切除 → WP1 改码 + 4 新单测 + 红先证（20/20、typecheck 0）→ WP2 备份旧 binary + 重建（39.9s）+ 停旧核（25960/2360）+ 拉起新核（26256/30504）+ 五验 PASS → WP3 七类 tier 经 F40（4 次资源门 BLOCKED 重跑）→ 158 valid + stats + 红先证 + cleanup → WP4 5 图 + HTML + DEEP6 + 本 BRIEF + 四锚 append + 旧入口横幅。
- **(2) 交接状态**：见 §六三值。
- **(3) 接续入口**：D_proj 立项（需人类裁）→ 低负载对照复测 → provider/SSE/负载/deep>3 另批 → reload 口径补测。**不得**把 OBSERVABLE 写成 PASS；不得把 D_total_kernel 上升写成回退；不得据本卷宣称 f34 闭合。

---

*F02-ROUND6-BRIEF｜2026-11-09｜dev-45 offset45（共享核 4096→30504 / 桥 8770 未重启 / 23333 未触）｜O5 永久切除 + binary 重建 + 核重启 + live 已取得｜D_abort −83%~−88%｜D_total_click parent −31.2% / deep −24.9% / single +12.7% / chain +2.5%｜＜300ms 未达（瓶颈 D_proj）｜七类 OBSERVABLE｜不宣称 f34 闭合*
