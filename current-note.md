---
timestamp: "2026-12-23"
issue_id: "S2-20260813-02（S2 时代 id，历史保留；现行断面见 status_now）"
status_now: "2026-12-23 — 1.0.0-o 已发布 GitHub Release（tag `v1.0.0-o`，prerelease；资产 `Eureka-Agent-1.0.0-o-x64-setup.exe` 806,609,840B / sha256 `6054a43061a15b5169402fa3d6b9367c338c06596c16053ce350f031a6314de0`；https://github.com/jopsammy/eureka_agent/releases/tag/v1.0.0-o ）。公开仓清理完成（main `7573db42`：`lib/runtime_ports.py` 迁 `tools/runtime_ports.py`、移除 `.vscode/`、`promo_plan/` 仅保留 `00_宣发基线.md`）。锚点净化（2026-12-23）：current-note / AGENTS / ANCHORSHISTORY 现状对齐，历史归档 note/36。"
status_closed: "全支线闭合批（2026-12-10 人类授权；47 族 program-level 闭合并折叠，台账 ANCHORSHISTORY §七-10）；2026-12-19 人类反馈：除打包编译与黄金基线外全部支线闭合（含人类活测座签/最后装修；宣发 + 产品侧任务锚点已刷新，台账 §七-11）；2026-12-22 开仓卫生（归档/证据/路径重构与回归验证，记录 archive/HYGIENE_20261222.md）；2026-12-22 1.0.0-o 产品验证包出包（anya 健康面/HSG 索引跨线程/CUI F1 心跳修复）；2026-12-23 公开仓清理与 1.0.0-o GitHub 发布（tag/Release/资产已上传，资产 digest 与本地 sha256 一致）。"
status_open: "**开放项仅两项：1) 1.0.0-o 目标机实装复验待人类**（安装/首启/实机 UI、`/healthz.anyforger`、`comm.transport_health_scope`、HSG snapshot 无 ProgrammingError、CUI F1 alive 无 stale 矛盾；签名/干净机/信任链未验）；2) 黄金基线 `f24-golden-baseline`（+`f24-beta-final-freeze` 子线）活动。其余支线残余按人类 2026-12-10 / 2026-12-19 口径视作 accepted（指针 = 各冻结区 note + `ANCHORSHISTORY.md §七-10/§七-11`）。"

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
