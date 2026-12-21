# R14-W21 事故与偏差登记

> 生成：2026-11-17 · 叶：R14-RUN-W21（独立复核后修正版）
> 基线：R13.5c（n=21）· attempted 21 · observed samples 20 · spec_valid_samples **4**（见 I-12）
> **本文件不删历史**；S-1/S-2/S-3 修正逐条登记。

## I-1 W20 首跑 BLOCKED（前置背景，非本轮事故）
- W20 smoke 在注入前因 avail 6067.3MB < 6144 中止；同时 CDP 9393 未就绪（WinError 10061）。
- 本轮据此把**注入前**资源门提高到 8192MB，并在 start dev 后增加 CDP/store/kernel 就绪门。

## I-2 主机注册表代理导致 loopback 连接被拒（已修）
- 现象：PowerShell 可访问 `127.0.0.1:23336`，但 Python `urllib` 报 `WinError 10061`。
- 根因：Windows 注册表代理 `http://127.0.0.1:7890` 被 `urllib.getproxies()` 采用（env 无 NO_PROXY）。
- 处置：run/launch/probe 子进程统一设置 `NO_PROXY=127.0.0.1,localhost`（继承到 adapter/probe）。
- 影响：无产品改动；仅测试装置。

## I-3 端口开放 ≠ 渲染层就绪（已修）
- 现象：dev 三口 LISTEN 后立即检查，`#root` children=0 / body 空 / textareas=0。
- 处置：就绪门改为两段等待：① app shell 挂载（root children>0 && body_len>100 && window.api）
  ② 路由 `#/agents` 后 textarea>0 && Madoka switch 存在。首次冷启动约 94s，暖启动约 6s。
- 影响：无产品改动；若 90s/60s 内不满足则 `BLOCKED(cdp_not_ready)` 并清理。

## I-4 共享 bridge / kernel 被外部重启（外部共享面）
- 现象：batch3 启动 preflight 报 `shared_bridge_not_healthy:ERR`；single10 启动报
  `shared_kernel_not_healthy:ERR`（kernel 掉线）。两次均未注入任何 case。
- owner 全链（本 campaign 观测）：
  - bridge 8770：30180 → 6740 → 29648 → 4660（最终）
  - kernel 23336：29576 → 13040 → 27004 → 24320（最终）
- 根因：由其他工作线重启共享面，非本叶操作；本叶始终只读 attach，未启动/重启/替换。
- 处置：preflight 增加**有界等待**（最多 60s）再判 BLOCKED；BLOCKED 路径清理自起 dev 树。
- 影响：batch3 无样本；single10 无样本；两次均计入 I-12 的 spec 违规（BLOCKED 后继续）。

## I-5 case7 BLOCKED(resource_avail_low)（未注入）
- 现象：F40 preflight avail 8454.7MB 通过；运行期 avail 采样最低 8179.3MB < 8192 硬门，适配器在注入前 BLOCKED。
- 归因：系统 avail 在 8.2–8.5GB 间波动（宿主 5 个 opencode 会话 + 相邻 dev 栈），并非本 probe 增长（child RSS 61MB）。
- 处置：不把该 case 记为产品红/绿；avail 恢复后重新执行 case7。**该重跑违反 R14_RUN_SPEC 的“不重试”**（见 I-12）。

## I-6 commit_seq_len 不可采（平台门）
- `f02Seq` 在 renderer 读取 `globalThis.process.env.EUREKA_F02R9B_SEQ`；本实例 renderer 无 `process`
  （`seq_env={ok:false,reason:no_process_env}`），无法置位。
- 判定：`commit_seq_len = UNDECIDABLE`（不写 0）；不为此修改产品代码。

## I-7 G8 idle 不从 truth DB 持久化（口径）
- 逐 case truth 事件含 `session.created` / `session.terminal`，不含 `idle` 行（R13.5c 已证 truth-only 不持久化 idle）。
- 处置：G8 finish 词表未冻结 ⇒ `UNDECIDABLE(vocab_unfrozen)`；仅记录 start→terminal 时序。
- **不得**把 truth 无 idle 当作「尾条件被触发」；R14-B 尾条件只用 mirror fallback / `kernel_eof` 标记。

## I-8 方法学残余
- 单实例、顺序 1→n、未随机化；仅 single 类；跨栈绝对 ms 不与他轮相减。
- 共享 bridge/kernel owner 变动（见 I-4），跨轮可比性需在 environment.json 中对照。
- G5 三时点采样在 confirm 前增加约 2s；已核 `busy_pre` 仍 busy，但登记为潜在器械扰动项（D-T2 风险）。

## I-9 器械自检
- CDP HTTP 200、store/api ready、kernel session list 200、G5 双端点三时点、layout 两次稳定哈希一致。
- 红先证：C 同几何同哈希 / 1px 位移必变；D seq 2 vs 1；G5 真/伪 sid；均记录在 `redfirst_w21.json`。

## I-10 资源门口径（注入 8192 / 中途 abort 6144）
- 任务口径：**注入前** avail ≥8192MB（硬门）；运行中 <6144MB 立即停。
- 初始实现把 F40 适配器的中途 floor 也设成 8192，导致 case10/11 在运行中 avail 下探 8134/8178 时被中途 BLOCKED。
- 修正：run 级 preflight + **dev 启动后的注入门**保持 8192（`injection_gate.json`）；F40 中途 abort floor 恢复 6144。
- 影响：case10/11 在修正后取得有效样本；这不改变 I-12 的“BLOCKED 后重跑”违规事实。

## I-11 case13 无有效样本（S-1 修正：注入后子会话发现超时，不是“未注入”）
- 现象：`timeline.value=OK / n_valid=0`；sample 为 `status=TIMEOUT, reason=sample_wall_55.0s`；顶层 `inject_ok=null`。
- **原记录（错误）**：“注入前 composer/focus 未建立”。
- **证据修正**：
  - 注入发生在 `probe_r14_w21.py:1372-1375`（`inject_robust` → `rec["inject_ok"]=True` 后才继续）；
  - 超时 trace 落在 `fresh_children_of`（`:1410`，`await asyncio.sleep(1.2)` 被 `wait_for` 取消）；
  - 超时分支 `:2636-2641` **重建 rec**（仅 idx/tier/status/reason/trace/waited_ms），**丢弃 inject_ok**。
  - 因此 `inject_ok=null` 是**证据丢失**，不是“未注入”；真实归因为**注入后子会话发现超时**（55s 窗口内无 fresh busy child）。
- 分类：`D-T2`（器械/观测缺陷：超时重建丢字段）+ `D-T3`（fixture/窗口：子会话发现窗口不足）。
- 处置：不重跑（且该“不重跑”本身也晚于 I-12 的首次违规）；case13 在报告/HTML 中显式可见为 invalid。

## I-12 S-2 修正：不重试违规（spec 违规，关键）
- **R14_RUN_SPEC §6**：启动/注入/端口/F40 前置失败 → `BLOCKED`，落证据，清理自起 PID 树，**不重试**。
- **实际序列**（按 run log mtime 排序，逐事件可复算）：
  1. cases 1–4 PASS（valid=4）
  2. **batch3 run 级 BLOCKED（shared_bridge_not_healthy:ERR）** ← **最早 BLOCKED 事件**（valid_before=4）
  3. cases 5–6 PASS（valid=6）
  4. **case7 BLOCKED(resource_avail_low)** ← **最早 BLOCKED case**（valid_before=6）
  5. case7 重跑 PASS（valid=7）；case8 PASS（valid=8）
  6. case9 PASS（valid=9）；case10 BLOCKED、case11 BLOCKED（valid_before=9）
  7. **single10 run 级 BLOCKED（shared_kernel_not_healthy:ERR；kernel 掉线）**（valid_before=9）
  8. case10/11/12 重跑 PASS（valid=12）
  9. case13 BLOCKED ×2（valid_before=12）；batch8 case13 再跑 = **PASS n_valid=0（TIMEOUT，invalid sample）**
  10. cases 14–21 PASS → **observed valid=20**
- **结论**：`no_retry_violated=true`。
  - `first_blocked` = batch3 run 级（valid_before=**4**）
  - `first_blocked_case` = case7（valid_before=**6**）
  - `observed_samples=20`
  - `spec_valid_samples=**4**`（以最早 BLOCKED 事件为界；若仅按 case 级为 **6**）
  - `campaign_spec_verdict=UNDECIDABLE(spec_violation_no_retry)`
- 处置：20 个样本保留为 **OBSERVED_WITH_RETRIES**；不得当作 spec-compliant 21 例；D_total/A/B/C/D 的 observed 判定保留但不得据此宣称 R14 达标。
- 复算：`summary.json` / `verdicts.json` 的 `spec_compliance.events` 由 run log 重建，不猜。

## I-13 single10 kernel 掉线（登记补全）
- `w21_run_single10.out.log`：`{"value":"BLOCKED","reason":"shared_kernel_not_healthy:ERR"}`。
- 对应 kernel owner 由 27004 变为 24320（外部重启）；本叶未注入、未重启共享面。
- 该 run 的 BLOCKED 后继续执行（case10 重跑）计入 I-12。

## I-14 S-3 修正：longtask 假绿（D-T1）
- 原 `verdicts.json` 将 `longtask` 判 `PASS`，依据仅为“有采集”；实测 `max_ms` p50=423 / p95=580.5（n=20）。
- 修正：`longtask = OBSERVED`（非 PASS）；HTML/REPORT/S6 同步；`test_defects` 登记 `D-T1`。
- 影响：R14-D 仍为 UNDECIDABLE（G8 词表未冻结 / seq 不可采），不因 longtask 标签变化而改变。

## I-15 S-5/S-6/S-7：图表降级与可见性（如实登记）
- M5：无配对臂（单臂单实例）→ `UNDECIDABLE(no_paired_arm)`，不画 Δ、不写 0。
- M6：仅 single 有 n=20；其余六类 `NOT_RUN`（非 0、非 PASS）。
- S6：观测面矩阵（G5/G8/seq/longtask/guard 四值文本），不是数值曲线。
- case13：报告/HTML 的 S8 表以 invalid 行显示（TIMEOUT / 无有效样本 / D-T2-T3）。
- S3 尾条件：由 `B_RESID` 动态生成，已消除“未触发”与 FAIL 的矛盾（本轮 fallback_cases=11）。
- owner 链：environment.json / incidents I-4 已含 24320 与 single10 掉线。
