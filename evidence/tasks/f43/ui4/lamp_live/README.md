# f43 ui4 — PrewarmIndicator live 验证证据（offset 231 · prebuilt）

日期：2026-12-04 13:37–13:52
结论：**PASS（呼吸灯本体验证通过）**；launch 路径暴露 1 个产品缺陷（见 §2）。

## 1. 构建
- `electron-vite build`（node 经 Python subprocess）在 `cherry-studio-v1.9` 执行，11.67s，exit=0 → `build.log`。
- `out/renderer` 内含新组件：`i18n-*.js` 有 `预热核心/核心机械通讯构筑/Madoka就绪`，`index-*.js` 有 `data-prewarm`。
- start_dev 对 offset 231 实际使用 `out-offset-231`（staleness=missing → auto-build 20.2s），同样含新文案与 `data-prewarm`。

## 2. 启动（⚠ 发现产品缺陷 + 受控绕过）
- 按指定 env（`EUREKA_SPECTRUM_OFFSET=231 / EUREKA_ISOLATION=full / target=chatbox / renderer=prebuilt / LAZY_RUNTIME=1 / PREWARM=1 / E2E_CDP=1`）启动 → `preview exited (exit=0)`。
- 根因：`src/main/config.ts` 仅在 `isDev || isSelfIteration()` 时把 userData 重定向到 `EUREKA_DEV_USER_DATA`；prebuilt（NODE_ENV=production）不满足 → 使用默认 userData → 与正在运行的 dev-default 争 `app.requestSingleInstanceLock()` → `app.quit()`（exit 0）。证据：默认 `%APPDATA%\EurekaAgent\logs\app.2026-12-04.log` 与 `Crashpad` 在 13:38:22–23 被新进程写；`instances/dev-231/userData` 仅被 start_dev 写入 seed。见 `start.log`。
- **受控绕过（不改产品代码）**：追加 `EUREKA_SELF_ITERATION=1`（仍显式 `EUREKA_SPECTRUM_OFFSET=231` 保持端口 9564/23564/23567/9001），使 config.ts 走 `ensureSelfIterationEnv()` → userData/seed 落到 `.eureka-self-iteration/self-iteration-231/`，单例锁不再冲突。start_dev 报 ready，tag=self-iteration-231。见 `start2/3/4.json`。
- 该绕过属 launch 层临时手段；**prebuilt + full 隔离与在跑实例共存**仍需正式修复（建议 config.ts 的 userData 隔离条件纳入 `EUREKA_ISOLATION=full`）。

## 3. 呼吸灯时序（真实冷启，kernel/bridge 冷启）
- `idle → prewarming → prewarmed → fade → unmount`（probe1 `phases_seen=[idle,prewarming,prewarmed]`；probe2 `[prewarming,prewarmed]`）。
- 黄：`rgb(232,176,75)`，animation `2.4s`（2400ms 呼吸）→ `01_yellow.png`。
- 绿：`rgb(48,164,108)`，animation `none` → `03_green.png`。
- 淡出→卸载：probe2 采样 opacity 1 → 0.959 → 0.667 → 0.372 → DOM 移除；fade t=9.579s、unmount t=9.944s（≈420ms 淡出窗）→ `05_fade.png`、`06_unmounted.png`；`dom_probe2.json`。
- 真实五步（green）：kernel 0.0秒 / bridge 6.3秒 / api 瞬间 / models 瞬间 / agent 0.0秒；`瞬间` = 0ms 真实值（`verification_summary.json`）。

## 4. hover popover 文案 / 五步 / 元信息
- prewarming：`预热核心` / `核心机械通讯构筑`；五步 内核/桥接/接口/模型/智能体（kernel ok 0.0秒，bridge running，其余 pending）。
- prewarmed：`预热完成` / `Madoka就绪，Eureka Prokaryon就绪`；五步全 ok。
- 逐字比对：title/subtitle **均 true**；步名全对；green 含 `瞬间`。
- 元信息扫描：`phase_id/seq/http/pid/percentage/undecidable/预计/剩余/%` **全部无命中**。
- 截图：`02_yellow_popover.png`、`04_green_popover.png`；数据 `dom_probe.json`、`copy_check.json`。
- 未触发 live 的 degraded/failed/blocked 文案与五步在 locale 源存在（见 `copy_check.json`）。

## 5. 不遮挡（几何）
- lamp `{x:896,y:456,w:24,h:24}`；inputbar `{x:234,y:490,w:704,h:95}`；`lamp_vs_inputbar = 0`。
- inputbar 内 13 个按钮逐个相交面积 **全部 0**。见 `overlap_check.json`。

## 6. 收尾
- 仅停 offset 231 本实例（`start_dev.py --stop` + 自有个 kernel 精确 PID 清理）；`stop.log`。
- offset 231 端口 9564/23564/23567/9001/5404 **全部释放**。
- dev-default 未动：pid 15868 / 23333 存活；23336 (33860) / 8770 (7524) 存活。共享 23336/8770/llama-server 未触碰。

## 7. 残余风险
- R1：`prebuilt + EUREKA_ISOLATION=full` 与在跑 dev-default 共存会 exit 0（§2）；本验证用 self-iteration 绕过，未修代码。
- R2：本机 console 为 GBK，PowerShell 显示中文乱码，但 JSON 证据为 UTF-8 正确值（`copy_check.json` 已程序化比对）。
- R3：仅 happy path（prewarming→prewarmed）live；degraded/failed/blocked 仅源级文案核对，未构造故障注入。
- R4：`[data-prewarm]` 属性同时出现在 `MadokaSwitch`（左上 32×32）；探针须限定 `[data-prewarm][data-prewarm-indicator="on"]`，否则卸载会被误判。

## 8. 文件
`build.log` · `start.log`/`start[2-4].json` · `dom_probe.json`(probe1 popover) · `dom_probe2.json`(fade/unmount/overlap) · `timeline.json` · `copy_check.json` · `overlap_check.json` · `verification_summary.json` · `stop.log` · `screenshots/01_yellow.png` … `06_unmounted.png`
