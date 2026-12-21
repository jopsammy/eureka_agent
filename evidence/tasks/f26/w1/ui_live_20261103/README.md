# f26 UI 活测（dev-25 / offset 25）— 2026-11-03

- 装置：`EUREKA_SPECTRUM_OFFSET=25` + `start_dev.py --no-kill`（vite 5198 / cdp 9358 / api 23358），attach 共享核 4096 + 桥 8770。
- 证据口径：通道 B（MDLT，CDP 真机 + 提示词注入/受控点击）；判据全部可复算（`check_evidence.py` 在 f28 目录）。
- 结束：按自有 PID 精确清理（`dev25_r8_cleanup.json`），共享核/桥 owner 前后不变（4096=30864 / 8770=25880 / 23333=3620）。

## 三值判定

| 项 | 判定 | 证据 |
|---|---|---|
| C1 列表 schema 错误解除 + eureka 行可选中 | **已闭合** | `reload_check.json`（hasErr=false, agentRows=1）；`state_probe.json`；`dom_dump.json`（会话项/输入框可交互） |
| C3 治理字段在岗（`review_court_active`） | **已闭合（字段级）** | `f26_live.json` 三档 bridge 均 `review_court_active=true`；GN-004 真实派发不在本波范围 |
| C4 压缩暴露门控（贤者隐藏 / 指挥·疯狂暴露） | **已闭合** | UI：`f28_menu_sage.png`（仅 revert/fork）、`f28_menu_command.png`（revert/compact/fork）；接口：`f26_rollback2.json` `summarize_sage=403`；桥字段 `self_compaction_exposed` sage=false / command=true |
| C5 Madoka 两态切换（三相位链路） | **已闭合** | `f26_live.json` leave 相位 `leaving→searching→to-chatbox→idle`、终态 chatbox + URL `#/`；enter 相位 `engaging→arriving→idle`、终态 eureka + URL `#/agents`；截图 `f26_madoka_chatbox.png` / `f26_madoka_eureka.png` |
| 三档 UI ↔ 桥字段一致 | **已闭合** | `f26_live.json` tiers：sage→常规档(ask, auto=false, compaction=false) / command→指挥档(allow, auto=true, ec7=true) / madness→狂奔档(ec7=false)，均 POST 200 |
| 档位失败回滚 | **已闭合** | `f26_rollback2.json`：注入 500 → `visual=error` 约 0.9s、`disabled=true`、档位与 localStorage 均不变；截图/采样 50ms |

## 器械自检

- reload 类：`reload_check.json` `timeOriginChanged=true` + `navTypeReload=true`。
- DOM 类：`state_probe.json` 命中 `[data-agent-row]=1`、`.draggable-content=1`、`textarea=1`、`[data-eureka-mode-tool]=1`（均 >0）。
- 进程类：`launch.json` 端口 owner = 本实例 PID；清理后 5198/9358/23358 closed。
- 注入类：见 f28 目录（needle 核侧可检索）。

## 关键环境事实（非产品缺陷，已留痕）

- dev-25 fixture `agents.db` 的 `updated_at` 为毫秒字符串（`1793645485000`），`z.iso.datetime()` 拒绝 → `Not a valid Agents array.`。已置为 ISO（备份 `agents_db_pre_ts_fix_20261103.db`，`db_ts_fix.json`）。
- Windows 系统代理 `127.0.0.1:7890` 无监听；主进程 Node 代理 dispatcher 使其 `fetch` 到 127.0.0.1 失败（`fetch failed`），核/桥不可达；渲染层 Chromium 对 loopback 直连正常。fixture 将 `settings.proxyMode` 由 `system` 改 `none`（`proxy_mode_none.json`，reload 后主进程 `ensureReady` 成功）。**这是 fixture 配置调整，不改产品代码**。

## 未闭合 / 待裁决

- 无（f26 本波范围内）。
- 产品面缺陷（f28 范围）见 `test_reports/f28/w1/ui_live_20261103/README.md`：UI 侧 revert/fork 传 `round_msg_*` 导致 502。
