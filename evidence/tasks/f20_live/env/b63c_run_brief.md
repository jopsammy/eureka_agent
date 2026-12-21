# B6-3 终验复跑任务书（w6_p1p2_b63c.py）— 2026-10-07 23:1x

> 供 F20 主线程派发 subagent 使用（任务书全文）。**探针 = `test_reports/f20_live/wave/w6_p1p2_b63c.py`**
> （b63b + 被动捕获排除修订：f21_quiet 排除 `r9/console/*` 与 `r9/fixf/start_dev_restore_stdout.log`；头部注记在案；py_compile + 排除逻辑单测 4/4；输出前缀 b63c_）。

## 1 背景
- F20 追加批 B6：`B6-3 复跑 → G1 绿`（CP-F20-3 四要件）为当前唯一关键验证（Task 6.3）。
- 环境由 F21 恢复线重建后**本线深验证全绿**（五口 + 桥→核 200 + SSE 200；核 4096 写 dev DB；B6-3d-B 在新构建中）。
- 口径：P1' v3 终稿（a 感知 ≤300ms；b 终态归零 ≤2s=C2 达标线，C1 观测线 ≤3s 呈报实测；c「终止中」不计滞留；d 停留下限判：stopping/intent 在场且零终态进展 >5s ⇒ 判红/告警）；GN-004 O-2：C1 复跑 ≤2s ⇒ G1 可判绿；2~3s ⇒ 呈报观测值（G1 绿待 C2 复验）；>3s ⇒ 红。

## 2 强制纪律
- **先显式调用 skill `popper-sword-coding`**（分析/复跑类显式调用）。
- 不改产品代码、不改探针、不杀/不动任何进程（F21/F17 域零触碰）。若探针自身有 bug 阻塞 → 如实返回，不现场修补。
- 判据红先证（探针内置 I8 对）+ 器械自检（I7）为必查项；失败回合 = 当前不可判定，不得顶绿。

## 3 执行
```
cd D:\eureka_agent\test_reports\f20_live\wave
python -X utf8 w6_p1p2_b63c.py --rounds 1,2,3   （tee 到 test_reports/f20_live/b6/b63c_console_<ts>.log）
```
- 探针自检：ports_selfcheck（runtime_ports.json→实探）→ CDP 锁（`cdp_run.lock`；若被占可稍候重试一次）→ ensure_dev_window_visible → prepare。
- 每回合前置门：busy==0 ∧ f21 活动文件（排除被动捕获后）静默 ≥600s —— 探针内等待（每回合最多 600s），故总时长可达 ~30-45 min；超时不足则如实报数。
- 回合中/末：探针自采 MB-1/MB-2/停留下限/P1~P6/version序/局部污染标记；产出 `b63c_{RUN_TS}.json` + `b63c_r{n}_{RUN_TS}.json`。

## 4 交付
1. 逐回合表：click→「终止中」上屏 ms（MB-1）/ click→「N 运行中」归零 s（MB-2 双计数器数字）/ 停留下限触发 / 污染标记（excl_mid 外来 busy、f21 活动）/ G1~G4 回合裁决 / I7、I8 对 / C1-3 短路锚计数。
2. **G1 终判**（逐回合 + 汇总；按 P1' v3 + O-2 规则），其余 G2/G3/G4 复核。
3. 汇总文件 `test_reports/f20_live/b6/b6_3_final_rerun_summary.md`：环境快照（口/pids/桥→核/F17+F21 活动窗）/ 探针修订说明 / 逐回合表 / 终判 / 异常与不可判定项 / 证据路径。
4. 返回消息：G1 终判 + 关键数字 + 证据路径 + 运行期间 F17/F21 活动观察 + 任何阻塞。

## 5 首轮（23:50~00:20）结果与修正（重跑必读）
- **首轮 = 当前不可判定**：R1/R2 前置未恢复（F21 复活）；R3 获窗但**点击落空**——dev 窗口视口仅 963×602 CSS、暂停按钮 y≈664 溢出视口 ⇒ 四通道零痕迹。
- **修正①（窗口几何）**：已把 dev 主窗 SW_MAXIMIZE（视口 → 1440×852）。重跑前**必须复验**：`python -X utf8 D:\eureka_agent\test_reports\f20_live\env\f20_geom_probe.py` 输出 `inner` 高度 ≥ 700；若不足（窗口被重建/缩小），先跑 `f20_maximize_dev_win.py <CDP9333 owner pid>` 修正（pid 用 `netstat -ano | findstr :9333` 查）。
- **修正②（器械回归）**：b63c 首版补丁曾吞掉 `excl-f21-quiet-10min` 注册行（I8 仅 5 对）；已修复，重跑后须确认 **I8 = 6 对** 且 `excl-f21-quiet-10min` 对红/绿双侧在案。
- **旁证登记（不改口径）**：同核 F21 GN-004 会话可于「文件静默窗」内活动（覆盖缺口已登记）；如 R 窗内 excl_mid 捕获到外来 busy 或 f21 文件新增，按探针原判据分流，不得免罪。
