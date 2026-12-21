# f43 最终闭合矩阵（2026-12-03）

> 权威：`EXECUTION_GUIDE.md`；证据：`test_reports/f43/**`；收口 task_id `ses_dc51a9518ffedqGabAbYtDYmha`（general）。

## 一、人类四意图

| # | 意图 | 状态 | 证据 |
|---|---|---|---|
| 1 | 分裂两步测量 + 极速 | **已闭合（核心；冷目标单列）** | Step1 prebuilt n=21 p50 6.75s/p95 9.05s（P5）；持久 userData+Madoka ON 收口 n=6 p50 3.01s/p95 3.17s；Step2 248ms；端到端 9.74s/p95 10.78s（P5b n=21）；n=100 GREEN chatbox_ready p50 2345.5/p95 2636.1ms、CLICK Step2 p50 220/p95 519.8ms、E2E p50 7712/p95 8909.8ms。**V2 cold 目标（≤24/≤31s）未达（已单列）；上述为 prebuilt 人类路径 ≤20s/≤3s 档，最终「极速」口径由人类按 spec §14.1 裁定。** |
| 2 | 启动后自动预热 | **已闭合** | bat 默认 `EUREKA_LAZY_RUNTIME=1`+`EUREKA_PREWARM=1`；自动 5×prewarm_step + prewarm_done，恰一次（收口） |
| 3 | 左上角按钮完整语义 | **已闭合** | click→eureka_ready 21/21（handshake+first prompt 双真）；单飞键对齐；3.15s 从 ready 起算（P4/P5b） |
| 4 | 启动演出适配 | **已闭合** | startup_ui 真实窗口消费 runtime 事件；截图 prewarm/ready；READY_CLOSING last_seq=14；无假绿（P4/P5b/收口） |

## 二、不变量 J1–J8

| # | 状态 | 备注 |
|---|---|---|
| J1 chatbox 不依赖核/桥 | 已闭合 | chatbox 6.75s 时 kernel/bridge 未起 |
| J2 eureka_ready 只由 coordinator + handshake + first prompt | 已闭合 | 21/21；变异红先证 |
| J3 单一 owner / 单飞 | 已闭合 | 键对齐；prewarm+click 同 operation；无双起 |
| J4 物理进程 owner 唯一 | 已闭合（dev/prebuilt） | P2 providers；共享 attach；packaged 待打包 |
| J5 不杀他人资源 | 已闭合（记录 dev-306 释放、dev-307/dev-266 未触） | bridge pid 契约修复 |
| J6 不假绿 | 已闭合 | 红先证：longtask/空白/假探针/degraded 伪装 |
| J7 dev/packaged 同代码路径 | **部分** | RuntimeManager/IPC 同一套；packaged 运行时缺失 → prewarm/click **blocked**（人类指示暂不做打包构建） |
| J8 回滚开关 | 已闭合 | `EUREKA_LAZY_RUNTIME=0`/`EUREKA_PREWARM=0`/`TARGET=full`/renderer=dev |

## 三、未闭合 / 延后（显式）

1. **packaged eureka 预热/点击**：F44 运行时未进包 → `blocked/deferred`；人类 2026-12-03 指示暂不考虑打包构建。F44 P0 审计与配置脚手架已落（`test_reports/f44/f43_packaging/P0_AUDIT.md`）。
2. **n≥100 尾部统计**：**已补 n=100**（GREEN PASS 86 / DEGRADED 14 / FAIL 0；CLICK PASS 89 / FAIL 11 环境性 TIMEOUT）——见 `closure/n100/N100_REPORT.md`。**口径区分**：n=100 是 **benchmark harness**（per-sample ≤70s 墙 + 资源门 + 事件 SSOT），**不是 `test_entry_adapter.py` 单案证据**；不得把 n=100 写成 adapter 证据。
3. **E2E 经 adapter**：**已闭合 PASS 1/1，14/14 checks，41.9s**（`closure/ADAPTER_E2E/`）；HMR live **PASS 3/3，48.6s**（`closure/HMR_LIVE.md`）。
4. **GN-004 独立观察**：**已发起（task_id `ses_dc44dac73ffegY5bGdUbmXT2k4`；无 HARD / 警示放行；反馈仅输入、不发放「通过」）**。
5. **持久 Madoka ON 的 boot-landing `enter()` 自动 engage 语义**：保持既有提前返回（不自动 engage），另案。
6. **V2 cold 目标**：cold ≤24/≤31s **未达（已单列）**；人类 prebuilt 路径 Step1/Step2/E2E 达 ≤20s/≤3s 档；最终「极速」口径由人类裁定。
7. **`blackbox:panelVisibility` 无 handler**：既有，未修。
8. **GREEN 14 DEGRADED 分项**：7 `resource_gate`（内存争用）+ 7 `bridge_pid_mismatch`（共享桥 pid 契约/并行支线桥重载，待复核）；不并入产品慢/错。

## 四、结论

- **若“核心任务”= 人类双击 prebuilt 路径的 chatbox 快速可用 + 自动预热 + 按钮完整承担核桥唤起 + 演出真实**：**已闭合**（四意图 + J1-J6/J8；n=21 初筛 + n=100 尾部测量，degraded/timeout 单列）。
- **若“核心任务”还包括 packaged 版预热/点击、V2 cold 目标、GN-004 独立审查**：**未完全闭合**，上述第 1、6、4 项为显式未闭合/延后；GN-004 已发起（反馈仅输入）。
- 打包版按人类指示不进当前闭合；F44 P0 已备好，待人类重启打包波。
- **人类签收 2026-12-03（A）**：f43 B-scope 已签收；「极速」口径 = prebuilt 人类路径（Step1 p50 2.35s / Step2 220ms / E2E 7.71s）；V2 cold 与 packaged/J7 为显式残差/后续。
- **签收后鲁棒性补丁（2026-12-04）**：robustness2（prebuilt stale 自动构建/降级）、robustness3（冷机 kernel/bridge `allowColdStart` 冷启 + 早期 mode 调用 pending）、robustness4（陈旧 bridge sidecar 死 pid→stale）。真实冷机 bat：chatbox_ready 1.87s → prewarm_done 12.77s，fetch failed=0 / bridge_pid_mismatch=0；证据 `test_reports/f43/robustness{2,3,4}/`。

## 五、启动面 UI 收口（2026-12-04，人类指令；append-only）

> 人类 2026-12-04 指令：「启动的问题收口。杀干净，对齐现状，更新锚点。」进程清场已完成（无 Eureka 进程 / 全端口 free）。本节更新「启动 UI 收口」与最终行为，保留既有残差；三值 = **`已闭合（program-level, human instruction 2026-12-04）`**，**不宣称产品全绿/打包完成**。

| 项 | 三值 | 证据 |
|---|---|---|
| prebuilt 自动构建/降级 | 已闭合（program-level） | `robustness2/{evidence.json,red_evidence.json,live_evidence.json}`（`ALL_PASS=true`） |
| 冷机 kernel/bridge 冷启 | 已闭合（program-level） | `robustness3/EVIDENCE.md` |
| 陈旧 bridge sidecar 修复 | 已闭合（program-level） | `robustness4/EVIDENCE.md` |
| splash 320×52 居中/真实读秒/320–400ms crossfade/`window_visible` | 已闭合（program-level） | `ui5/RESULTS.md`；`ui6/{report.json,RESULTS.md}` |
| chatbox 8px 呼吸灯黄→绿→淡出 | 已闭合（program-level；灯体单次 live） | `ui4/lamp_live/README.md`；组件单测 `ui4/VERIFICATION.md` |
| 7/8 真实阶段自动关闭 | 已闭合（program-level） | `ui2/RESULTS.md`；`ui4/VERIFICATION.md` |

## 六、最终行为（2026-12-04 断面）

- **人类双击 prebuilt 路径**：splash 只覆盖到 `chatbox_ready`（320×52 居中、真实读秒、320–400ms crossfade、`window_visible` 防空档），随后自动收束关闭；预热整段移入 chatbox 8px 呼吸灯（黄→绿→淡出卸载）；7/8 真实阶段由 runtime 事件驱动、错误态不自动关。
- **冷机/异常路径**：prebuilt stale 自动构建（失败/timeout 降级继续）；kernel/bridge 显式 base 不健康时可定向冷启；陈旧 bridge sidecar 死 pid 判 stale、不误杀新桥。
- **整体**：启动面 = `已闭合（program-level, human instruction 2026-12-04）`；**不宣称产品全绿/打包完成**。

## 七、残差（2026-12-04 保留，不并入闭合）

- packaged / J7 = `blocked/deferred`（F44 未进包）。
- V2 cold 目标 = `未闭合（测量口径单列）`（cold ≤24/≤31s 未达）。
- 灯真实 bbox / 动画帧 = `未独立复跑（单次 live）`。
- reduced-motion 截图 = `当前不可判定（未取证）`。
- 强制终止真实点击 = `未闭合（真实 GUI 点击未独立复现）`。
- `SetForegroundWindow` = `best-effort`（`startup_ui/app.py:670-690`）。
- R1 full-isolation userData 冲突 = `未修（受控绕过）`（`ui4/lamp_live/README.md §2/§7 R1`）。

> 人类指令 2026-12-04 记录：本节为「启动的问题收口」的锚点对齐，只更新锚点/闭合矩阵，不改代码/current-note/证据 JSON。
