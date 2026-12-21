# f42-tui-terminal-window —— 执行面（tasks.md）

> 任务四锚之执行面：批次 / [P] 组 / 三值状态 / 台账 / 顺序 / 回退点。
> 状态：**draft**。

---

## 一、批次与任务

| 批次 | 任务 | [P]组 | 写面 | 依赖 | 状态 |
|---|---|---|---|---|---|
| T0 | T0-M 主进程（launcher + preload） | [P] | launcher / preload | — | 未开始 |
| T0 | T0-R 渲染入口（html + xterm 胶水 + 按钮 + vite） | [P] | tuiTerminal.* / LaunchTuiButton / eurekaTuiLaunch / vite.config | 契约(spec §四) | 未开始 |
| T0 | T0-P 打包（before-pack + electron-builder） | [P] | before-pack.js / electron-builder.yml | 二进制源 | 未开始 |
| T1 | T1-V 独立验证 | — | 只读 + 证据 | T0 全落盘 | 未开始 |
| T2 | T2-G group lead 整合闭合（typecheck/build 复核 + 报告） | — | 证据/报告 | T1 | 未开始 |
| T3 | T3-N node-pty 原生件补齐 + before-pack fail-loud 守卫 + 四锚/变更档登记 | — | before-pack.js / 变更档 / checklist / tasks | T0-P | 已闭合（本机 win32；跨平台构建前置为人类/目标 OS 残余） |

## 二、顺序

1. T0-M、T0-R、T0-P **并行**（文件级独立集）。
2. T0 全返回后 → T1-V 独立验证（串行）。
3. T1 返回后 → T2-G 主线程整合、G2 closeout、6 项回报。

## 三、三值状态口径

- 每任务状态 ∈ `已闭合 / 未闭合 / 当前不可判定`（禁止二值降级）。
- 失败回退点：各叶 sha256 快照（改前）。

## 四、subagent 调度台账（逐级，含 task_id）

> 规则：每级 `task_id` 由其拉起方从 `task` 工具返回结果逐字捕获并写入；无 `task_id` → `当前不可判定`，不得以正文标签替代。

| 阶段标签 | [P]组 | subagent_type | description | actual_agent_id（task_id） | 第二落点 | 组级 owner | 状态 |
|---|---|---|---|---|---|---|---|
| T0-M | [P] | general | 主进程 launcher+preload | `ses_dcf8ad017ffem70dKJH4jMALfL` | 本文件 + 叶回报 | group lead | 已完成 |
| T0-R | [P] | general | 渲染入口+tuiTerminal+按钮+vite | `ses_dcf8a7dcbfferKiF1r9NiZhGA0` | 本文件 + 叶回报 | group lead | 已完成（含 T1-V 后 group lead 修复 xterm-env.d.ts） |
| T0-P | [P] | general | 打包 before-pack+builder | `ses_dcf8a7d56ffeomygxES6fn6Z2y` | 本文件 + 叶回报 | group lead | 已完成 |
| T1-V | — | general | 独立验证 | `ses_dcf83687affeqplsvXt8aQSkjz` | `test_reports/f42-tui-terminal-window/run-20261201/T1-V_report.md` | group lead | 已完成（首轮 FAIL→修复后 FC3/FC4 复跑绿） |
| T3-N | — | general（收口叶） | node-pty 原生件补齐 + before-pack 守卫 + 登记 | 由拉起方回填（本叶不持有自身 task_id） | `test_reports/f42-tui-terminal-window/run-20261201-native/` + 变更档 §5.5 | group lead | 已完成（本机 win32 补齐；守卫红先证两跑 OVERALL PASS；跨平台为残余） |

## 五、回退点

- 改前 sha256 快照（各写面文件）→ 失败时按快照恢复；不触碰他叶写面。

## 六、G2 全局锚点同步（主线程 closeout）

- G2 = **是**（跨任务全局现状变化：新增 f42 现代终端窗口能力）。主线程 closeout 时更新 `current-note.md`（子代理只读、主线程写）。
