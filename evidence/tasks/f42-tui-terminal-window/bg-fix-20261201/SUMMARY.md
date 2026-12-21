# f42 TUI 右下黑边 + 逐行接缝修复 — 证据索引（2026-12-01 收口叶）

## 结论
- 根因：eureka-tui 默认 Solarized Light（`Theme::default().bg()=#fdf6e3`，显式画 RGB、永不 Reset）；窗口/xterm 背景为深色 `#1e1e1e`。且 `@xterm/xterm@6.0.0` 的 `xterm.css` 把 `.xterm-viewport` 背景写死 `#000`，DOM 渲染层透明 → 右侧 15px 滚动条槽 + 底部 3.33px + 行间缝隙均露出深色。
- 修复：3 文件（main.ts 主题 / tuiTerminal.html 底色+viewport / EurekaTuiLauncher.ts 窗口底色+truecolor）。

## 改前/改后 sha256
| 文件 | 改前 | 改后 |
|---|---|---|
| src/renderer/src/tuiTerminal/main.ts | 32105987…101ECC | 7870DB33…17A9B |
| src/renderer/tuiTerminal.html | 5BCF54EF…8D4A11 | A11CEA72…6ECB0E3 |
| src/main/services/EurekaTuiLauncher.ts | DA6B16F9…A37506 | 068B9E90…EF79743 |

## 证据文件
- `iso_build_20261201.log` — electron-vite build（offset 21 隔离）rc=0；产物断言见正文。
- `typecheck_web_20261201.log` — typecheck:web rc=2；4 项均为既有红项，f42 三文件零新增。
- `restart_dev122_20261201.jsonlog` — `start_dev.py --replace --json` 父结果（status=ready, child_pid=14012）。
- `cdp_probe_20261201.json` — spawn + 底色/DPR/gap（#terminal 透明, body=rgb(253,246,227), gap right15/bottom3.33, DPR1.5）。
- `cdp_probe2_20261201.json` — `.xterm-viewport` 修前 = rgb(0,0,0)（深色来源）。
- `cdp_probe3_viewport_20261201.json` — 运行时注入 viewport 规则：black→rgb(253,246,227)（红先证/因果）。
- `cdp_probe4_after_source_fix_20261201.json` — 落源+reload 后（injected:false）viewport/html/body 全 rgb(253,246,227)。

## 重启核对
- 5295/9455/23455 新 pid 26652/7624/7624；
- 共享核 23336=4968、桥 8770=39292，重启前后一致（未被重启）；
- /healthz 23336/8770/5295 全 200。

## 残余
- 人类目视终验（四边无缝、逐行稳定、缩放/跨 DPR）。
- 若未来切深色主题，硬编码 #fdf6e3 的 viewport/窗口背景会不自洽（当前默认 Solarized Light 正确）。
