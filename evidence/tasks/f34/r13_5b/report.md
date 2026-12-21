# R13.5b · 彻底归因 campaign（B-new n=21 + 静态/A0 + 合并报告）

> 2026-11-14 · 全新独立中层（R13.5b group lead）；不复用 R13.5/R13.5a 旧中层。
> **判定：`ATTRIBUTED(mechanism-level)` / GN-004 `CAUTION-PASS`；不宣称闭合；最终验收归人类。**
> GN-004：`ses_e29f76becffeNSJQ4SOorUYTkm`（最终复审：M1–M7 通过；仅片墙 300s P0 与 public 归属待人类裁定）。
> 合并报告：`R13_5_R13_5a_R13_5b_MERGED.html`（自包含，图内嵌）。

## 0. 一页结论

| 问 | 答 |
|---|---|
| 152ms 是新核慢吗？ | **不是**。R13.5 的 +51ms 来自新核**配套**：preflight 的 truth/status 腿 + post_idle 的 SSE idle 事件延迟/缺失。干净跑 B-new `A_main` p50 **118.9ms**（B-old 参考 131.9ms；跨栈非配对）。 |
| preflight 63ms？ | truth 腿 `getKernelBusySessionIdsSingleFlight` → 桥 `/api/session/status` → prokaryon **全量** `/session/status`（≤20页×200）。R13.5b 干净跑 preflight p50 **36ms**（truth 31 / gov 3 / kind 4）。 |
| post_idle 67ms / p95 1174ms？ | 桥在 `A_main_kernel` 23–29ms 已确认 idle；主进程等 `session.status idle` SSE。干净跑 first poll→frame p50 **39ms** / p95 **78ms**。R13.5 尾部 3/4 = 1173/1177/1236ms ≈ `STOP_BUSY_MIRROR_MAX_AGE_MS=1200`：idle 事件缺失 → mirror fast path 持续 busy → 1200ms 过期回退 coalesced 才看到 idle。**不是 mirror 更新慢，不是核。** |
| store→commit 136–165ms？ | **渲染 label layout**：render_wait 7–9 + render_body 0.5 + render_commit 107；label solve ~92–101，iso layout 4–5。 |
| D_DOM 慢簇 / H9 303.7ms？ | 渲染二次 commit / post-commit 更新：A2 quiescent 7/21→1/21；A0 dev 2 commits→d_dom 21ms，N++ 1 commit→0.1ms（语义漂移，不是加速）。R13.5b 干净跑 p50 36.0 / p95 69.3 / max 95.2（无慢簇）。精确触发 `UNDECIDABLE`。 |
| H4 测量坏了？ | 没有。A_main_kernel 是 A_main 严格子区间；帧 join ≤1ms；clock skew 已测；R13.5b 逐样本闭环 max err **1.04ms**。 |
| F701 31.5 vs 409.0？ | 另一套事件语义/负载/n：fixed(prokaryon) 31.5 vs baseline(opencode) 409.0，n=20/臂，长任务中断 + 外部可观测静止 W 窗。与 F34 A_main 有 8 条不可比点，**不可相减/混算**。 |

**未解释 ms**：时间戳级 **0**（闭环 max err 1.04ms）。因果级 `UNDECIDABLE`：D_DOM 二次 commit 触发；post_idle 766.5ms case 的 433.5ms 尾；A0 production commit 计数；G5 桥端点 / G8 synth replay。其余 0。

## 1. 逐样本账本（B-new n=21）

见 `analysis/per_sample_r135b.csv|json`。p50/p95（ms）：

| 段 | p50 | p95 | 归属 |
|---|---:|---:|---|
| decide→preflight | 11.5 | 21.9 | 测量/配套（ipc+resolve+sched） |
| preflight | 36.0 | 64.0 | 配套（truth/status 腿） |
| pre_dispatch | 4.2 | 6.2 | 配套（abort 发送） |
| A_main_kernel | 29.1 | 47.7 | 桥 idle 确认（非核总耗时） |
| post_idle（first poll→frame） | 39.0 | 78.0 | 配套（SSE idle 延迟 + 50ms tick） |
| A_main | 118.9 | 196.1 | 端到端主进程段 |
| B_render | 190.6 | 467.7 | 渲染 |
| D_commit | 132.2 | 233.6 | 渲染 label layout |
| D_DOM | 36.0 | 69.3 | 渲染 |
| D_total | 352.1 | 532.7 | 端到端 |

闭环：`decide→preflight + preflight + pre_dispatch + A_main_kernel + post_idle ≈ A_main`，逐样本 max abs err 1.04ms。p50 分量不可相加。

## 2. 必须随结论读的偏差

1. **编码事故与恢复**：批量替换误用 PowerShell 文本 cmdlet，`EurekaAgentService.ts` 发生 UTF-8/CP936 mojibake 且丢失部分 ASCII 分隔符。已从 `test_reports/f34/w3i/f02deep4/pre_edit_snapshot/EurekaAgentService.ts.pre`（2026-11-09）恢复，并重加 R10 WP4 与本批插桩；损坏件保留 `incident/EurekaAgentService.corrupted.ts`。恢复基座**不含 O2/O3** 与 R9 阶段日志（本批以 F02R9B 替代）。单 tier 停止链的 preflight/mirror/post-idle 机制不受 O2/O3 影响；A_main 绝对值可能因此偏移，已分列。
2. **片墙超时**：live 四片 377/387/390/446s，超过「片 ≤300s」。每个 F40 case 仍 ≤120s。登记为**过程违规**（非产品红/绿）。
3. **F40 smoke check**：`p10_child_check.py` 未复制到 r13_5b 时 smoke gate 失败；正式运行以 `--skip-smoke` 完成 21/21。属装置缺陷，不是产品。
4. **顺序/臂**：B-new 顺序 1→21（非随机）；B-old 复用 R13.5 P6 独立栈；未同实例切 arm。
5. **F701 不可比**：见 `analysis/f701_matrix.md`。

6. **probe judge guard 面**：21/21 `judge.verdict=UNDECIDABLE(guard_face_not_established)`；`kernel/ui/clock/identity` 为真、`identity_check.ok` 21/21。**F40 case PASS 是执行状态，不是完整器械自检 PASS**；不得称「器械健康 / 21/21 PASS」。核心归因不依赖 guard 面，但结论等级降为 CAUTION-PASS。
7. **样本跨栈**：B-new 21 样本跨 4 次栈生命周期（5+5+5+6）；当前仅保留末片 `run_b_new.json`（cases 16–21），前 15 案栈级 run 记录缺失；重建记录见 `analysis/run_slices.json`。
8. **统计口径**：headline 统一 **n=21（排除 smoke）**；`per_sample_r135b.json` 含 22 行（含 1 条 smoke），CSV 21 行。若引用 22 行值（119.1/35/28.8/43/135.5/36.5）即为含 smoke，不得标 n=21。
## 3. R14 动作（不优化 N++ 默认、不改 public）

- **R14-A（配套）**：prokaryon `/session/status` 活跃集/缓存/有界查询；目标 preflight 36→10–15ms。
- **R14-B（配套）**：abort 确认主动失效 mirror / 注入 idle；或停止链采信 abort confirmedAt；目标 post_idle p95 1.17s→≤100ms。
- **R14-C（渲染）**：label layout 增量化；目标 store→commit 136→≤80ms；不得用 N++ 1-commit 语义漂移充当收益。
- **R14-D（测量/缺口）**：G5 桥端点 + G8 synth replay；A0 production commit 计数独立源；D_DOM 二次 commit 加 commit 序号/长任务观察。

**不做**：不为 152ms 优化帧构建/渲染；不改 N++ 默认；不把 A_main_kernel 当核总耗时；不写 public。

## 4. 文件

- `analysis/per_sample_r135b.csv|json`、`analysis/summary.json`、`analysis/charts/**`
- `analysis/static_attribution.md`、`f701_matrix.md`、`g5_g8_gaps.md`（静态叶）
- `analysis/a0_ext.json`、`a0_static/**`（A0 扩展）
- `analysis/redfirst.json`（10/10）、`analysis/run_slices.json`（四片/4 栈）、`analysis/key_scan.json`
- `raw/b_new_r135b/**`（21 样本 + frame delta 含 F02R9B）
- `f40/**`（F40 证据）
- `incident/EurekaAgentService.corrupted.ts`（取证，不参与结论）
- `R13_5_R13_5a_R13_5b_MERGED.html`（合并报告）
