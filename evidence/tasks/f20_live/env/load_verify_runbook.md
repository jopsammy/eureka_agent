# F20 装载战役 Runbook（B6-6 + Task7/C2 入构建 → 验收复跑）— 2026-10-08 01:3x

> 目的：把 **B6-6（F1+F5）** 与 **Task 7 / C2（终态帧发射+收帧）** 装载进运行环境，随后执行
> 「7.6 验收（MB-2 ≤2s 稳定 + MB-3 帧计数 + 双通道全绿）+ G1 重判（P1' v3）」。

## 0 前置门（全部满足才动手）
1. **F21 静默**：`test_reports/f21` 非被动文件（排除 `r9/console/*`、`r9/fixf/start_dev_restore_stdout.log`）≥600s 无写入；
2. **F17 静默**：`test_reports/f17_r4/d` ≥300s；
3. **4096**：空闲或属 baseline 域（`f20_env_rebuild.py` 已放宽该门）；
4. `cdp_run.lock` 不存在；执行瞬间二次确认（监视器 READY 后立即执行）。

## 1 重载（主线程执行）
```
python -X utf8 D:\eureka_agent\test_reports\f20_live\env\f20_env_rebuild.py
```
- 精确杀 baseline 域（electron 族/启动链/旧 start_dev 监管者/baseline-owned 核 4096/共享桥 8770；**禁树杀**；F17/F21 offset 域零触碰）→ `start_dev --no-kill` 重拉（桥 attach/spawn 由 start_dev 处理，env 核口=4096）→ CDP ensureReady → 五口 + 桥→核验证。
- 预期：vite 5173 / CDP 9333 / API 23334 / 桥 8770（新 pid）/ 核 4096（新 pid）；`rebuild_report.json` 落 `env/`。

## 2 装载性核证（主线程，grep 新构建）
`cherry-studio-v1.9/out/main/index.js` 必须含：
- B6-3d-B：`EUREKA_STOP_TASK_SHORTCIRCUIT` / `withheld` / `F20 C1-3 stop short-circuit`
- **B6-6**：`interrupt_retry_recovered_n` / `interrupt_send_fail_n`（或 `tryKernelSessionInterruptOnce` 字面）
- **C2**：`EUREKA_TERMINAL_FRAME` / `F20 terminal frame emitted`
渲染层（vite 源直供）：`subagentTerminal.ts` 模块可达（探针 UI 流程即验）。

## 3 验收复跑（subagent，popper-sword-coding 显式）
- 探针 `w6_p1p2_b63c.py --rounds 1,2,3`（同前两轮协议；脚本见 `b63c_run_brief.md`）。
- **追加 MB-3 帧计数核验**（7.6）：
  - 主日志 `%APPDATA%\CherryStudioDev\logs\app.2026-10-08.log` 中，各回合窗口内 `F20 terminal frame emitted` 行数 == 该回合子数（3）；载荷含 child/terminal/reason/atMs；
  - 帧 `atMs` 与对应块终态翻转时差 ≤500ms（抽样可判）；
  - 摘要/探针 JSON 记录逐回合帧计数。
- **判读**：MB-2 ≤2s 稳定（3/3 干净轮 ≤2s）⇒ C2 达标；G1 重判按 P1' v3（a ≤300ms / b ≤2s 或 2~3 呈报 / d 停留下限 5s）。
- 若 C2 帧未按预期到达（如 rawValue 信封不合），按器械排查口径先行、不伪造绿。

## 4 收尾
- 更新 `b6_3_final_rerun_summary.md`（本轮 = 终验）+ F20 note/tasks + 变更档回写。
- 通过 ⇒ B6-5 收口链（P1~P7 逐条 + GN-004 终审 + 主控登记 + craft 呈报 + current-note + D-1~D-4）⇒ Task 5 全支线收口。
- 未过 ⇒ 归因（帧链路 vs 其它段）→ 决定补批。

## 备注（风险/注意）
- F21 的 spawn 实例（dev-120 等）若与 baseline 核共享（对齐 4096）：重载会断其核——仅在 F21 静默窗执行（其测试已完成），登记不掩盖。
- 本战役 = 一次装载覆盖 B6-6+C2；失败归因需区分「帧未达」与「其它段」——探针 + 帧计数双证据可分流。
