---
timestamp: "2026-12-23"
issue_id: "S2-20260813-02（S2 时代 id，历史保留；现行断面见 status_now）"
status_now: "2026-12-30 — issue #55 深度复盘定案「表现层越权判死」：`TurnConvergenceError / D_div` 误报不是判据写错，而是渲染层 15s 超时哨兵以否定式探针 + 404 当收口，在核仍 busy、anya 正常时替权威层下「回合中断」判决（与『表现层只是投影』设计意图相悖）；长程实践理论定位 = **失效 III** + 共享根因「预闭合」，四种来源同时在场，自拟工作用语「判死权逃逸 / adjudication escape」。产出：案例全文 `.eureka/documents/20261230_模块0_表现层越权判死案例.md`、双语总览图 `docs/figures/issue55_projection_verdict_case.png`（2560×1600）、证据 `evidence/issue_flclash_20261229/`、公开仓 `ad93ca06c`→`47ced118e`（CI 已跑）、issue #55 追加 comment `8226411005`、内测笔记 B16、Homura 状态锚点（未推送）。**修复走 A 路线（表现层只做投影，判死权归还权威层）——仅原则，尚未实施，另立任务**。此前：2026-12-23 1.0.0-o 已发布 GitHub Release（tag `v1.0.0-o`，prerelease；资产 `Eureka-Agent-1.0.0-o-x64-setup.exe` 806,609,840B / sha256 `6054a43061a15b5169402fa3d6b9367c338c06596c16053ce350f031a6314de0`；https://github.com/jopsammy/eureka_agent/releases/tag/v1.0.0-o ）。公开仓清理完成（main `7573db42`：`lib/runtime_ports.py` 迁 `tools/runtime_ports.py`、移除 `.vscode/`、`promo_plan/` 仅保留 `00_宣发基线.md`）。锚点净化（2026-12-23）：current-note / AGENTS / ANCHORSHISTORY 现状对齐，历史归档 note/36。"
status_closed: "全支线闭合批（2026-12-10 人类授权；47 族 program-level 闭合并折叠，台账 ANCHORSHISTORY §七-10）；2026-12-19 人类反馈：除打包编译与黄金基线外全部支线闭合（含人类活测座签/最后装修；宣发 + 产品侧任务锚点已刷新，台账 §七-11）；2026-12-22 开仓卫生（归档/证据/路径重构与回归验证，记录 archive/HYGIENE_20261222.md）；2026-12-22 1.0.0-o 产品验证包出包（anya 健康面/HSG 索引跨线程/CUI F1 心跳修复）；2026-12-23 公开仓清理与 1.0.0-o GitHub 发布（tag/Release/资产已上传，资产 digest 与本地 sha256 一致）。"
status_open: "**开放项三项：1) 1.0.0-o 目标机实装复验待人类**（安装/首启/实机 UI、`/healthz.anyforger`、`comm.transport_health_scope`、HSG snapshot 无 ProgrammingError、CUI F1 alive 无 stale 矛盾；签名/干净机/信任链未验——2026-12-28 issue #24 已 closed）；2) 黄金基线 `f24-golden-baseline`（+`f24-beta-final-freeze` 子线）活动；3) **issue #55 复盘定案后待办**：A 路线修复（表现层只做投影 / 判死权归还权威层 / 404 不作已收口 / 补齐 `/message` 完成证据 / blackbox 补哨兵探针历史）未实施（另立任务）；#55 未定案 4 条（探针命中拍应答不可回放 / asar 未逐字节比对 / #5=flclash 属推断 / e35 探针风暴另案）。其余支线残余按人类 2026-12-10 / 2026-12-19 口径视作 accepted（指针 = 各冻结区 note + `ANCHORSHISTORY.md §七-10/§七-11`）。"

## 2026-12-30 · issue #55 深度复盘定案（表现层越权判死 · 长程实践「失效 III」经典案例）

- **定案**：`TurnConvergenceError / D_div` 误报（1.0.0-o 目标机，未开 VPN 下载 GitHub 失败，静默 23.759s）不是判据写错——是渲染层 15s 超时哨兵以**否定式探针（不在 busy 集）+ HTTP 404 当已收口**，在核全程 busy、anya 正常（`stale_busy_healed_total=0` / `lease renew_failures_total=0`）时**替权威层下「回合中断」判决**并写终态（消息 ERROR + 错误块 + 落库）；与「**表现层只是投影**」设计意图相悖。第二层根因：`tryResumeOnSentinel` 需 `done`（`/message` 带 `time.completed`/`step-finish`），默认 Prokaryon 投影两者皆无 ⇒ `done` 恒假 ⇒ 一触发就必然可见报错（静默恢复路径不存在）。
- **理论定位**：长程实践《超越单次能力的结构下限》**失效 III**（在需要价值裁决的节点，用局部便利替代全局判断）+ 共享根因「**预闭合**」；四种信息不可得来源同时在场（认知缺口 / 媒介强制 / 决策分叉 / 外部漂移）；局部全部正确（兜底初衷 256.9s 前科 + 判据自洽 0/101 + opencode A-8/A-9 参照）≠ 全局语义正确；沿革 = F17 R3（正面 idle 证据）→ R4（否定式「不在 busy 集」）→ D8 定向探针 + 404 当收口 → R12 案2 / R14A 补丁只修表面；自拟工作用语「**判死权逃逸 / adjudication escape**」（判死不在 anya 防呆抽象覆盖域内，扫抽象永不可见）。
- **修复方向**：**A 路线**（表现层只做投影，判死权归还权威层 核/anya/主进程看门狗/治理；长时无终态只报 unknown；判据修复 + 补完成证据 + 补观测）——原则，未实施。
- **产出**：`.eureka/documents/20261230_模块0_表现层越权判死案例.md`（约 50KB）；`docs/figures/issue55_projection_verdict_case.png`（2560×1600，530,799B）+ `CAPTION.md`；`evidence/issue_flclash_20261229/`（laneA/B/C + laneC_stats*.py + figure/ + issue55_comment_1.md）；commit `ad93ca06c`（+ `47ced118e` 路径口径说明/评论留档）；issue #55 comment `8226411005`（https://github.com/jopsammy/eureka_agent/issues/55#issuecomment-8226411005）；`内测笔记.md` B16；Homura 状态锚点 `.eureka/.anchors/state/2026-12-30_issue55表现层越权判死复盘定案关键进展对齐.json`（本地，未推送）。公开仓对现场原包做脱敏占位（`field_archive/field_20261229_github_500/`），原包不入公开仓。

## 2026-12-23 · 公开仓清理与 1.0.0-o GitHub 发布

- **公开仓清理（main `7573db42`）**：`lib/runtime_ports.py` → `tools/runtime_ports.py`（`start_dev.py` / 测试导入同步，`lib/__init__.py` 删除）；`.vscode/` 移出仓库并忽略；`promo_plan/` 仅保留 `00_宣发基线.md`（其余 15 个内部宣发文件删除）。
- **GitHub 发布**：tag `v1.0.0-o`（annotated）已推送；Release `Eureka Agent 1.0.0-o`（prerelease）已创建；资产 `Eureka-Agent-1.0.0-o-x64-setup.exe` 上传完成（806,609,840B，API digest `sha256:6054a43061a15b5169402fa3d6b9367c338c06596c16053ce350f031a6314de0`，与本地一致）。
- **Release URL**：https://github.com/jopsammy/eureka_agent/releases/tag/v1.0.0-o （页面 `Source code (zip/tar.gz)` 为 GitHub 自动生成的源码归档，非安装包）。
- **锚点净化（激进档）**：current-note 98KB → 首屏三字段 + 本断面；2026-12-22 及以前历史断面原文 → `archive/epoch-1-trae/documents/archive/anchors/note/36_current-note_history_20261223.md`；改前快照 → `archive/epoch-1-trae/documents/archive/anchors/purification_20261223/`。

## 2026-12-22 · 1.0.0-o 产品验证包要点

- **修复**：A 桥/核 `/healthz.anyforger` 暴露 provider_ready/version/threshold_version/threshold_source；核 `comm.transport_health_scope` 说明 `no_transport_sample` 为核本地 comm registry 口径。B HSG `ShardedIndex` 加 RLock + `check_same_thread=False` 修 SQLite 跨线程 `ProgrammingError`。C CUI F1 `ProcessLearner` 刷新心跳并单次 alive 快照消除 `alive=true + stale=true`。
- **打包**：`cherry-studio-v1.9/dist/Eureka-Agent-1.0.0-o-x64-setup.exe` 806,609,840B / sha256 `6054a43061a15b5169402fa3d6b9367c338c06596c16053ce350f031a6314de0`；preflight 329 PASS / 3 WARN / 0 FAIL；VersionInfo 1.0.0-o。
- **细节**：完整过程见归档 note/36 与 `release/1.0.0-o/PACK_REPORT.md`。

## 历史断面归档（2026-12-23 锚点净化 · 激进档）

- 2026-12-22 及以前全部断面原文（含 1.0.0-o ~ 1.0.0-a、开仓卫生）→ `archive/epoch-1-trae/documents/archive/anchors/note/36_current-note_history_20261223.md`（未改写）。
- 改前快照 → `archive/epoch-1-trae/documents/archive/anchors/purification_20261223/current-note_pre.md`。
- 更早历史断面 → `archive/epoch-1-trae/documents/archive/anchors/note/34_current-note_history_20261219.md`；台账 → 根级 [ANCHORSHISTORY.md](ANCHORSHISTORY.md)。
