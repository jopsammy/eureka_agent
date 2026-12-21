# .anchors —— 锚点主收纳（eureka 形态）

> **原则**：大凡锚点收纳于此。**例外仅三类**——①全局级（`../README.md`、`../HISTORY.md`）；②根级规则（`../rules/`）；③实现工艺锚点（本目录内**独立分区** `craft/`，与状态锚点分开、按域分类命名——不与常规锚点混同）。
> **写权**：`state/` 为**状态管理者（Homura）唯一写域**；其余分区的写入按各自纪律（起草任意线程、冻结归 Homura、留痕按 rules-6）。
> **状态**：`specs/`（9 个任务固定锚点）与 `state/`（33 个状态锚点）已有实体；`craft/`、`documents/` 仍为空占位；`.anchor-drafts/` 含 promo 改前快照。实体收纳随实际使用推进（2026-12-19 现状对齐）。

## 分区

| 区 | 内容 | 写者 / 纪律 |
|---|---|---|
| `specs/<task>/`（即 `.eureka/.anchors/specs/<task>/`） | **固定正式副本**：任务级四件套（`spec` / `topology` / `tasks` / `checklist`）+ note（同族同目录）；草案在 `../../specs/<task>/` | 任意线程在 `.eureka/specs` 起草 → 提呈人类 → **点名 Homura 冻结**到本区（rules-5 / rules-2 草稿区机制）；固定后以本区为权威 |
| `documents/` | 锚点文档 / 冻结文档（**不是 AC 变更档**；AC 变更档落 `../documents/`） | 锚点域；AC 变更档按 rules-6 落 `../documents/` |
| `state/` | 运行时状态锚点（治理状态——闭合/未闭合/不可判定及三段交接） | **Homura 唯一写域**（写前判定 + 三值 + 16 必填 schema） |
| `craft/` | 实现工艺锚点族——**按域分册分类命名**（`NN_<域名>手册.md`），域册名**不固定**（依实际域而定，如「机器活测与对账手册」） | 按 rules-8 收纳 / 写入 / 路由纪律（描述性、仅实证、不承担保留义务） |
| `.anchor-drafts/` | **其他锚点**草稿区（起草 → 提呈 → 冻结） | 起草任意线程；冻结归 Homura（指纹复核）。**规划四锚草案走 `.eureka/specs/<task>/`（J8），不进本区** |

## 路由（读写前先归位）

- **状态机锚点**（做到哪 / 当前状态 / 交接）→ `state/`（及任务级 `tasks.md` 三值）；
- **任务锚点**（任务级完整信息：定形 / 结构 / 执行 / 证据）→ 草案 `.eureka/specs/<task>/`；人类 `[V]` 后 **点名 Homura** 固定到 `specs/<task>/`（固定后权威）；
- **全局锚点**（入口 / 历史 / 跨断面恢复）→ 全局级（`../README.md`、`../HISTORY.md`；工程根级 `current-note.md` 同属全局级例外）；
- **冻结锚点**（基线 / 契约 / 判决 / 审查记录）→ 随任务固定到 `specs/` 或全局级——冻结以三值+指纹为准；固定动作归 Homura；
- **工艺锚点**（描述性方法 / 手法 / 陷阱）→ `craft/`（按域分册）。

## 固定登记表

| 任务 | 固定时间 | 批准依据 | FREEZE 路径 | 状态 |
|---|---|---|---|---|
| anyaforger-full-wiring | 2026-12-15T19:41:01+08:00（renew 2026-12-15T23:11:11+08:00；renew 2026-12-19T17:51:28+08:00） | 2026-12-15 人类[V]批准四锚v3（GN-004四轮无HARD）；2026-12-19 人类指令：除打包编译与黄金基线外全部支线闭合（含人类活测座签装修完成） | .eureka/.anchors/specs/anyaforger-full-wiring/FREEZE.json | frozen（gen=3 · renew：closed/已闭合；authority=human；validator PASS） |
| f42-tui-surface | 2026-11-27T23:11:10+08:00（refresh gen7→gen8 2026-12-19） | 2026-12-19 人类指令（状态推进；旧代 v7 归档；不改判据） | .eureka/.anchors/specs/f42-tui-surface/FIXED.json | frozen（gen=8 · 已闭合；AH-MISSING warn×5 / block 0） |
| f45-custom-agent | 2026-12-03T01:51:57+08:00（refresh gen1→gen2 2026-12-19） | 2026-12-19 人类指令（状态推进；旧代 v1 归档；不改判据） | .eureka/.anchors/specs/f45-custom-agent/FIXED.json | frozen（gen=2 · 已闭合；AH-MISSING warn×5 / block 0） |
| f48-gui-tray-lifecycle | 2026-12-04T17:20:35+08:00（refresh gen1→gen2 2026-12-19） | 2026-12-19 人类指令（状态推进；旧代 v1 归档；不改判据） | .eureka/.anchors/specs/f48-gui-tray-lifecycle/FIXED.json | frozen（gen=2 · 已闭合；AH-MISSING warn×5 / block 0） |
| F702-kernel-potential-release | 2026-11-26T01:13:58+08:00（refresh gen9→gen10 2026-12-19） | 2026-12-19 人类指令（program-level 状态推进；旧代 v9 归档；不改判据） | .eureka/.anchors/specs/F702-kernel-potential-release/FIXED.json | frozen（gen=10 · 已闭合；AH-MISSING warn×6 / block 0） |
| F701_eureka-prokaryon | 2026-11-24T10:30:06+08:00（gen=18；2026-12-19 核对不变） | 人类 2026-11-24 指令（program-level 闭合）；2026-12-19 核对已闭合 | .eureka/.anchors/specs/F701_eureka-prokaryon/FIXED.json | frozen（gen=18 · 已闭合；validator 既有 L-02/L-03 block 如实留档） |
| F701-a | 2026-11-24T10:30:06+08:00（gen=9；2026-12-19 核对不变） | 人类 2026-11-24 指令（program-level 闭合）；2026-12-19 核对已闭合 | .eureka/.anchors/specs/F701-a/FIXED.json | frozen（gen=9 · 已闭合；AH-MISSING warn / block 0） |
| f46-system-env-hint | 2026-12-03T19:02:05+08:00（gen=5；2026-12-19 核对不变） | 人类 2026-12-03 授权收口闭合；2026-12-19 核对已闭合（最终） | .eureka/.anchors/specs/f46-system-env-hint/FIXED.json | frozen（gen=5 · 已闭合（最终）；AH-MISSING warn×5 / block 0） |
| eureka-promo-9films | 2026-12-10T01:45:11+08:00（re-fix v10→v11 2026-12-19） | 2026-12-19 人类指令（STATE.md 单元三值 未闭合→已闭合；快照 snapshot_pre_v11_20261219；不改判据） | .eureka/.anchors/specs/eureka-promo-9films/fixed_manifest.json | frozen（v11 · 已闭合；AH-MISSING warn×7 / block 0） |
