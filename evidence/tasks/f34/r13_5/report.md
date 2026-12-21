# R13.5 报告（一次过诊断 campaign）

> **2026-11-13 后记（覆盖下列修复前结论）**：A0-wiring 已 **PASS**（`wiring_fix/wiring_audit_post.json`，W-A..W-E）；真实 provider 端到端 turn **PASS**（session `ses_dnsu6mklcled52cnu2zupzq5`，text `OK`，旧核 404）；R13.5 single-tier：B-old **PASS n=21**（A_main p50 131.9），B-new F34 A_main **UNDECIDABLE**（prokaryon 无 task/bash ⇒ 无 delegated child），`A_main_kernel` **PASS p50 6.7ms**；A0-static/A1/A2 **BLOCKED(no_faithful_instrumentation)**。详见 `decision.md §6` 与 `analysis/causal_ledger.md`。下文为修复前历史报告，保留不改。

> **结论：`WIRING_FAIL`**。A0-wiring 硬门失败，按 guide 停止性能臂。
> 实测值均来自 R13 已有 raw（旧核 4096）的只读再分析，标注 `R13-raw(old)`；R13.5 新核新数据 **未取得**。

## 1. A0-wiring

| 断言 | 结果 | 证据 |
|---|---|---|
| W-A 新核在运行 | **FAIL** | 无 prokaryon 监听/进程；仅 4096 opencode、8770 bridge、23333 Cherry |
| W-B F34 路径使用新核 | **FAIL** | U0/cherry-main/F34 harness 运行期引用 **0**；渲染层 31 命中全为设置页/i18n |
| W-C 旧核不在路径 | **FAIL** | R13 `KERNEL=4096`、`KDB=opencode-dev.db`；lease/guardian 固定 opencode.exe |
| W-D flag 读回 | **FAIL** | 全仓无 prokaryon/kernel-backend flag；端点 hard canonical 4096 |
| W-E A_main 分离 | **FAIL** | R13 `A_main` 来自旧核；F701 `A_main_kernel` 31.5 为不同语义，未混 |

独立复核叶（`ses_e2ddb89eaffeMLn8tH0GIKvtZM`）对抗性搜索后同判 **WIRING_FAIL（置信 0.97）**，并补出结构性阻塞：U0 探 `/api/health`，prokaryon 仅 `/healthz`；两点 kernel-side reply 未实现；compat 全 proposal。

## 2. 六问回答

1. **F701 是否接线**：**否**（W-A..W-E 全 false）。
2. **A_main 是否移动**：**不可判定**（无新核臂）；R13 A_main 117.9 = 旧核；F701 `A_main_kernel` 31.5 不可混算。
3. **170ms 未归属**：**不存在该段**。逐样本 `B_render = frame→store + store→commit + commit→DOM` 严格成立（ON 21/21、OFF 22/22，max err 0.0）；ON p50 303.1 − 段 p50 和 135.7 = 167.4 是 **p50 相加伪影**；慢样本的真实额外在 `commit→DOM ≈270ms`。
4. **D_commit 构成**：位置 ON 110.5 / OFF 108.0，快慢样本几乎不变；构成 **UNDECIDABLE**（Profiler/feature-off 未跑）。
5. **D_DOM 慢簇**：位置锁定——慢样本 `commit→DOM` 273.1/268.6 vs 快 18.8/26.9；原因 **UNDECIDABLE**（trace/quiescent/observer 未跑）。
6. **H8**：direct 对 170ms **不成立**（frame→store ~2ms 且不随慢模式变）；indirect **UNDECIDABLE**（无新核 A/B）。

## 3. 因果账本（摘要）

| 段 | ON p50 / OFF p50（R13-raw(old)） | 归属 | 置信 | R14 |
|---|---:|---|---|---|
| A_main | 117.9 / 105.9 | H7（旧核） | 高（值）/ 新核不可判定 | 修接线 |
| frame→store | 2.4 / 2.1 | H1/H8-direct 否定 | 高 | — |
| store→commit | 110.5 / 108.0 | H2 位置；构成未定 | 高/部分 | 接线后 Profiler |
| commit→DOM | 22.5 / 28.9；慢 273.1/268.6 | H3/H9 位置；原因未定 | 高/部分 | 接线后 trace |
| 170ms 伪影 | 167.4（ON p50 差） | 测量伪影 | 高 | 禁止 p50 相加 |

完整版：`decision.md §1`。

## 4. 证据与红先证

- `wiring_audit.json` / `raw/wiring/wiring_evidence.txt`：端口/进程/代码/清单原文。
- 红先证：真实审计 → `AssertionError`（红侧成立）；合成 fixture（prokaryon 端点 + u0_client 命中）→ PASS（判据非恒真）。独立复核叶另有红 A/B + 绿 fixture。
- R13-raw 恒等式：`analysis/r13_raw_identity.json`（ON 21/21、OFF 22/22，max err 0.0）。

## 5. 停止与残余

- 性能臂（A0-static/A1/A2/B-old/B-new/B-new-nplus/feature-off/周期审计）**全部 SKIPPED(WIRING_FAIL)**，未启动 dev、未产生新 live。
- 残余：F701 接线 9 项（见 decision.md §3）；commit→DOM 慢簇原因；store→commit 构成。
- **不自批闭合**：交 GN-004 独立复核。

## 6. 后记 · P10 正式重跑（2026-11-13，追加；不改上文历史）

| arm | 状态 | n | 备注 |
|---|---|---:|---|
| B-new（F34 A_main） | **UNDECIDABLE**（F34 面缺失） | 7 attempts / 0 valid | child 已在 truth DB（nonce + terminal），但不在 router `/session/status`（n=1）也不在 cherry `agents.db` ⇒ 无 UI 可终止目标 |
| B-new smoke | **PASS（字面门）** | 1 | `f40/p10_b_new_p10_smoke_check/smoke_child_check.json`；红先证两跑 PASS |
| B-new-nplus | **SKIPPED(condition)** | 0 | B-new A_main p50 null |
| A1-frame-only（B-new） | **UNDECIDABLE** | 2 / 0 | 无 UI 目标；filter 0 chunk |
| A2-quiescent（B-new） | **BLOCKED** | 0 | 无 UI 目标 + `resource_avail_low` ×2 |
| A0-static | PASS（复用） | 100 | d_dom p99 65.73ms |

- 慢阈值 **95.73ms**（65.73+30）；A2 并列 p99 337.1ms（P9 n=3，含慢簇，不作底噪）。
- **P8 未回退**：task/bash 已使 child 出生；新缺口是 **child→cherry 登记 + router 可见性**（bridge 合成器需 `info.parentID` + `(@<agent> subagent)` title，prokaryon 目前两者皆无）。
- H3：P9 A2 n=3 quiescent 后慢簇仍在（338/283ms，dom_stable=false）⇒ post-commit chunk/CSS 不是唯一原因；n≥21 因内存地板未取得。
- R14：先补 child 登记/链接与 router 可见性，再复测；**不做 renderer 优化、不改 N++ 默认**。
- 完整证据：`decision.md §7`、`analysis/causal_ledger.md §8`、`analysis/p10_summary.json`、`harness/p10/run_*.json`。



## P12 后记（2026-11-13）

- child 登记：**REGISTERED_LIVE**（truth + cherry `agents.db` 双面；父链可解析）。证据
  `task_bash/p12/evidence_child_registration.json`。
- 正式臂：B-new / B-new-nplus / A1 / A2 全部 **BLOCKED(resource_avail_low)**，n=0；
  案例在 46s 处被 F40 地板（6144MB）拦下，实测下探 6069–6140MB。
- 门器械：`p12_gate_selftest` 8/8 绿（红先证两跑制）。
- 清理：5 次运行均 `cleanup=PASS`（23336/8771/5224/9384/23384 FREE；4096/8770/23333 owner 不变）。
- 未改产品 / public / cherry / U0 / r12_equiv3 / F701 freeze / N++ 默认。
<!-- P12-FINALIZE -->


## P13 后记（2026-11-13）
<!-- P13-FINALIZE -->

- **资源门**：spawn 前 trim `11409→12087MB`；35 个 F40 case 的 `avail_before` min
  **8913.2MB**、case 内 min **8124.2MB**，
  地板 6144 **未降**；低于地板 case **0**。
- **B-new n=21 完成**：A_main p50 **183.0** / p95 1360.8；
  A_main_kernel p50 **23.0** / p95 39.1；identity 0.0ms。
  ⇒ **B-new-nplus SKIPPED(condition)**（p50 ≥ 131.9）。
- **A1 / A2 各 n=21**（旧栈，P9 器械；`frame`/`quiescent` 器械自检 PASS 7/7）：
  A2 把 D_DOM 慢簇 7/21→1/21、p95 380.1→51.4ms。
- **child 登记复核**：truth + cherry `agents.db` 成立（G1–G4,G6,G7）；G5/G8 记 UNDECIDABLE。
- **器械缺陷**：D-T1（status 大写）已修复并红先证；原始样本未改。
- **清理**：4 次起栈全部 `cleanup=PASS`；5224/9384/23384/8771/23336 **FREE**；
  4096/8770/23333 owner 不变。key 只读注入、未打印、未落盘。
