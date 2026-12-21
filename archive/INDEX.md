# archive 索引（可读版）

> 生成：2026-12-22（W4 开仓卫生）。完整文件清单（一行一路径，含 `archive/` 前缀，可 grep）：[INDEX_FILES.txt](INDEX_FILES.txt)（4800 条文件记录）。
>
> 入口：[README.md](README.md) · [TIMELINE.md](TIMELINE.md) · [DECISIONS.md](DECISIONS.md) · [craft/README.md](craft/README.md)

---

## 0. 总览

| 目录 | 文件数 | 大小 | 说明 |
|---|---:|---:|---|
| `epoch-1-trae/` | 4625 | 80.07 MB | Trae / AC v6 时代开发侧档案（specs / documents / rules / skills / AC范式架构pipeline） |
| `epoch-2-opencode-transition/` | 1 | 0.01 MB | OpenCode 迁移时代（OPENCODE_MIGRATION.md） |
| `epoch-3-eureka/` | 167 | 3.48 MB | Eureka v7 产品侧历史档案（specs / documents / archive / HISTORY.md） |
| `craft/` | 1 | 0.00 MB | 第四类锚点（实现工艺锚点）核心资产指针 |
| `INDEX_FILES.txt` | 1 | 0.39 MB | 全量文件清单（4800 行） |

> 外部归档根 `D:\eureka_agent_archive_20261222\external\`：`archive-raw/trae-documents/`（198.33 MB / 3,458 files，含 f13/f14/test_reports/archive-assets）、`trae-tmp-leveldb/`（6.72 MB / 364 files）、`eureka-state/`（138.03 MB / 249 files，sessions.index* + instances）。

---

## 1. epoch-1-trae（Trae / AC v6）

### 1.1 specs（任务目录）

顶层文件：`S阶段_spec模板.md`, `S阶段缝接表.md`, `工程目录拓扑.md`

任务目录（75 个）：

| 目录 | 文件数 | 关键文件 |
|---|---:|---|
| `F701_eureka-prokaryon/` | 9 | — |
| `converge-s3a-runtime/` | 4 | spec.md, tasks.md, checklist.md |
| `converge-s45-render-alignment/` | 3 | spec.md, tasks.md, checklist.md |
| `converge-s45-unified/` | 3 | spec.md, tasks.md, checklist.md |
| `eureka-prokaryon/` | 3 | — |
| `evaluation-guide-behavior-calibration/` | 5 | spec.md, topology.md, tasks.md, checklist.md, note.md |
| `evaluation-guide-refinement/` | 5 | spec.md, topology.md, tasks.md, checklist.md, note.md |
| `f10-website-progress-tree/` | 1 | spec.md |
| `f12-anchor-system/` | 3 | spec.md, tasks.md, checklist.md |
| `f13-infra-sweep/` | 4 | spec.md, tasks.md, checklist.md |
| `f14-session-abstraction/` | 4 | spec.md, tasks.md, checklist.md |
| `f16-human-viewpoint-livetest/` | 4 | spec.md, tasks.md, checklist.md, note.md |
| `f17-core-render-consistency/` | 4 | spec.md, tasks.md, checklist.md, note.md |
| `f18-delegation-area-presentation/` | 4 | spec.md, tasks.md, checklist.md, note.md |
| `f19-delegation-state-lifecycle/` | 5 | spec.md, tasks.md, checklist.md, note.md |
| `f20-abort-and-subagent-tooling/` | 28 | spec.md, tasks.md, checklist.md, note.md |
| `f21-ide-workbench/` | 4 | spec.md, tasks.md, checklist.md, note.md |
| `f22-cross-branch-coordination/` | 4 | spec.md, tasks.md, checklist.md, note.md |
| `f23-ac-paradigm-migration/` | 54 | spec.md, topology.md, tasks.md, checklist.md, note.md |
| `f23-rules-reconciliation/` | 0 | — |
| `f24-ac-skill-alignment/` | 0 | — |
| `f24-beta-final-freeze/` | 5 | spec.md, topology.md, tasks.md, checklist.md, note.md |
| `f24-dual-channel-suite/` | 17 | spec.md, topology.md, tasks.md, checklist.md, note.md |
| `f24-golden-baseline/` | 53 | spec.md, topology.md, tasks.md, checklist.md, note.md |
| `f25-eureka-planning-system/` | 18 | spec.md, topology.md, tasks.md, checklist.md, note.md |
| `f25-prompt-methodology-unify/` | 0 | — |
| `f26-mode-switch-system/` | 21 | spec.md, topology.md, tasks.md, checklist.md, note.md |
| `f27-agent-cluster-tree/` | 12 | spec.md, topology.md, tasks.md, checklist.md, note.md |
| `f28-capability-fusion/` | 10 | spec.md, topology.md, tasks.md, checklist.md, note.md |
| `f29-runtime-config/` | 10 | spec.md, topology.md, tasks.md, checklist.md, note.md |
| `f30-brand-presentation/` | 5 | spec.md, topology.md, tasks.md, checklist.md, note.md |
| `f31-architecture-audit/` | 38 | spec.md, topology.md, tasks.md, checklist.md, note.md |
| `f32-guidance-reconciliation/` | 13 | spec.md, topology.md, tasks.md, checklist.md, note.md |
| `f33-cherry-skill-harvest/` | 4 | spec.md, tasks.md, checklist.md, note.md |
| `f34-product-wiring/` | 5 | spec.md, topology.md, tasks.md, checklist.md, note.md |
| `f34-subagent-hang-guard/` | 75 | spec.md, topology.md, tasks.md, checklist.md, note.md |
| `f35-ux-soundscape/` | 19 | spec.md, topology.md, tasks.md, checklist.md, note.md |
| `f36-kernel-independence/` | 12 | spec.md, topology.md, tasks.md, checklist.md, note.md |
| `f37-anchor-discovery/` | 12 | spec.md, topology.md, tasks.md, checklist.md, note.md |
| `f37-b7-reconcile-overhaul/` | 4 | spec.md, topology.md, tasks.md, checklist.md |
| `f37-drift-repair/` | 5 | spec.md, topology.md, tasks.md, checklist.md, note.md |
| `f37-homura-s-gun/` | 18 | spec.md, topology.md, tasks.md, checklist.md, note.md |
| `f38-b-cui-strategy-search/` | 308 | spec.md, topology.md, tasks.md, checklist.md, note.md |
| `f38-cui-panguan-system/` | 84 | spec.md, topology.md, tasks.md, checklist.md, note.md |
| `f38-rc-turn-axis/` | 5 | spec.md, topology.md, tasks.md, checklist.md, note.md |
| `f38-undo-turn-projection/` | 5 | spec.md, topology.md, tasks.md, checklist.md, note.md |
| `f39-unified-termination/` | 25 | spec.md, topology.md, tasks.md, checklist.md, note.md |
| `f40-test-entry-adapter/` | 7 | spec.md, topology.md, tasks.md, checklist.md, note.md |
| `f41-mdlt-acceleration/` | 5 | spec.md, topology.md, tasks.md, checklist.md, note.md |
| `f42-tui-terminal-window/` | 4 | spec.md, topology.md, tasks.md, checklist.md |
| `f43-startup-runtime/` | 7 | spec.md, topology.md, tasks.md, checklist.md, note.md |
| `f44-runtime-bundle/` | 8 | spec.md, topology.md, tasks.md, checklist.md, note.md |
| `f7-watcher-optimization/` | 3 | spec.md, tasks.md, checklist.md |
| `f8-delegation-presentation/` | 3 | spec.md, tasks.md, checklist.md |
| `f9-blackbox/` | 3 | spec.md, tasks.md, checklist.md |
| `ide-panel-fullscreen/` | 5 | spec.md, topology.md, tasks.md, checklist.md, note.md |
| `mcp-capability/` | 7 | spec.md, topology.md, tasks.md, checklist.md, note.md |
| `popper-sword/` | 4 | spec.md, tasks.md, checklist.md, note.md |
| `r15-stop-scope-identity/` | 5 | spec.md, topology.md, tasks.md, checklist.md, note.md |
| `r16_5-termination-causal-gate/` | 5 | spec.md, topology.md, tasks.md, checklist.md, note.md |
| `r16_6-dtotal-ddom-causal/` | 5 | spec.md, topology.md, tasks.md, checklist.md, note.md |
| `r17-dtotal-under-300/` | 5 | spec.md, topology.md, tasks.md, checklist.md, note.md |
| `reasoning-level-control/` | 5 | spec.md, topology.md, tasks.md, checklist.md, note.md |
| `s0-preparation/` | 3 | spec.md, tasks.md, checklist.md |
| `s1-activation/` | 3 | spec.md, tasks.md, checklist.md |
| `s2-b-delegation/` | 3 | spec.md, tasks.md, checklist.md |
| `s2-continuity/` | 3 | spec.md, tasks.md, checklist.md |
| `s3a-power-control/` | 3 | spec.md, tasks.md, checklist.md |
| `s3b-idempotency-branch/` | 3 | spec.md, tasks.md, checklist.md |
| `s3b-independent-review/` | 4 | spec.md, tasks.md, checklist.md |
| `s5-finalization/` | 38 | spec.md, topology.md, tasks.md, checklist.md, note.md |
| `session-hard-delete/` | 5 | spec.md, topology.md, tasks.md, checklist.md, note.md |
| `unfreeze-tune-anchor-purification/` | 4 | spec.md, tasks.md, checklist.md |
| `ursl-undo-semantics/` | 90 | spec.md, topology.md, tasks.md, checklist.md, note.md |
| `ursl-user-message-undo/` | 4 | spec.md, topology.md, tasks.md, checklist.md |

### 1.2 documents（按月份 + 主题目录）

- 顶层文档 `.md`（日期前缀）按月份：**1660 件**；其余顶层文件：7 件；主题目录：13 个。

#### 按月份（代表文档 + 计数；全量见 `INDEX_FILES.txt`）

- **2026-08（115 件）**：`20260803_工程预思考_三仓Node对齐刺探结论.md`; `20260803_工程预思考_路径笔记同步.md` 等 115 件
- **2026-09（220 件）**：`20260901_模块0_P0-4废除登记回退.md`; `20260901_模块0_P0幂等化与灰度计数.md` 等 220 件
- **2026-10（406 件）**：`20261001_模块0_子会话协同协议.md`; `20261001_模块0_子会话四轴语义模型.md` 等 406 件
- **2026-11（487 件）**：`20261101_模块0_F37_H14c任务锚点文档生成.md`; `20261101_模块0_F37_H14d独立校验.md` 等 487 件
- **2026-12（432 件）**：`20261201_模块0_F1v2baseline前缀修复.md`; `20261201_模块0_GUI发送路径冷温延迟优化.md` 等 432 件

#### 顶层非日期文件

- `20261124_模块0_R18密钥脱敏清单.json` (0.00 MB)
- `README_moved_raw.md` (0.00 MB)
- `S0_筹备记录.md` (0.01 MB)
- `_ov7_test.py` (0.00 MB)
- `临时波普尔之剑行为记录0912.md` (0.25 MB)
- `净化落点失误记录0913a.md` (0.02 MB)
- `部署进度-note.md` (0.00 MB)

#### 主题目录

| 目录 | 文件数 | 大小 | 说明 |
|---|---:|---:|---|
| `20261007_跨支线协同纪律skill设计_分卷/` | 9 | 0.06 MB | — |
| `20261210_模块0_会话列表与映射修复/` | 2 | 0.02 MB | — |
| `AC核文件/` | 5 | 0.06 MB | AC 核文件（words.md 等） |
| `_backups/` | 9 | 0.36 MB | 改前备份 |
| `archive/` | 1329 | 27.25 MB | 历史归档（assets/ 已外置，本目录 1,851 files / 60.92 MB→现约；含 anchors 等，详 1.3） |
| `debug_archive/` | 8 | 0.03 MB | 调试归档 |
| `f37-homura-s-gun/` | 4 | 0.10 MB | f37 Homura-s-gun 相关文档 |
| `f702_enhance_20261119/` | 26 | 0.67 MB | F702 增强 20261119 批 |
| `ide_panel_schema_draft/` | 5 | 0.06 MB | ide-panel schema 草稿 |
| `meta-discipline-ritual_20261104/` | 133 | 2.74 MB | 元纪律 / 仪式 20261104 |
| `methodology/` | 1 | 0.05 MB | 方法论报告（波普尔之剑；核心资产） |
| `工艺锚点族/` | 2 | 0.35 MB | 第四类锚点族实例（2 文件；核心资产） |
| `理论存档_锚点体系/` | 1 | 0.03 MB | 锚点分类理论总纲（1 文件；核心资产） |

#### 大 raw 证据目录（已外置，不在仓库内）

- 说明文件：`epoch-1-trae/documents/README_moved_raw.md`
- `f13-infra-sweep/`、`f14-session-abstraction/`、`test_reports/`、`archive/assets/` → `D:\eureka_agent_archive_20261222\external\archive-raw\trae-documents\`

### 1.3 anchors（历史锚点 / 冻结族 / 快照 / 净化快照）

- 根：`epoch-1-trae/documents/archive/anchors/`（1222 files / 25.99 MB）

| 子项 | 文件数 | 大小 | 说明 |
|---|---:|---:|---|
| `20261202_align_pre` | 6 | 0.26 MB | skills 迁移前快照 |
| `branches` | 998 | 18.67 MB | 任务族全文冻结区（72 族；详情见下） |
| `legacy` | 87 | 0.36 MB | 旧版锚点（legacy） |
| `legacy-86.anchor.md` | 1 | 0.08 MB | — |
| `methodology` | 1 | 0.05 MB | 方法论文档 |
| `note` | 35 | 1.45 MB | 历史 note / 断面带 / current-note 历史归档（35 文件） |
| `purification_20261104` | 8 | 0.49 MB | 锚点净化改前快照 / 摘录 |
| `purification_20261107` | 18 | 0.95 MB | 锚点净化改前快照 / 摘录 |
| `purification_20261124` | 21 | 1.42 MB | 锚点净化改前快照 / 摘录 |
| `purification_20261126` | 12 | 0.14 MB | 锚点净化改前快照 / 摘录 |
| `purification_20261127` | 5 | 0.08 MB | 锚点净化改前快照 / 摘录 |
| `purification_20261210` | 10 | 0.70 MB | 锚点净化改前快照 / 摘录 |
| `purification_20261219` | 5 | 1.00 MB | 锚点净化改前快照 / 摘录 |
| `spec` | 15 | 0.34 MB | 旧 spec 归档 |

`branches/` 族目录（72）：F701_eureka-prokaryon、converge-s3a-runtime、converge-s45-render-alignment、converge-s45-unified、eureka-prokaryon、evaluation-guide-behavior-calibration、evaluation-guide-refinement、f10-website-progress-tree、f12-anchor-system、f13-infra-sweep、f14-session-abstraction、f16-human-viewpoint-livetest、f17-core-render-consistency、f18-delegation-area-presentation、f19-delegation-state-lifecycle、f20-abort-and-subagent-tooling、f21-ide-workbench、f22-cross-branch-coordination、f23-ac-paradigm-migration、f23-rules-reconciliation、f24-ac-skill-alignment、f24-dual-channel-suite、f25-eureka-planning-system、f25-prompt-methodology-unify、f26-mode-switch-system、f27-agent-cluster-tree、f28-capability-fusion、f29-runtime-config、f30-brand-presentation、f31-architecture-audit、f32-guidance-reconciliation、f33-cherry-skill-harvest、f34-product-wiring、f34-subagent-hang-guard、f35-ux-soundscape、f36-kernel-independence、f37-anchor-discovery、f37-b7-reconcile-overhaul、f37-drift-repair、f37-homura-s-gun、f38-b-cui-strategy-search、f38-cui-panguan-system、f38-rc-turn-axis、f38-undo-turn-projection、f39-unified-termination、f40-test-entry-adapter、f41-mdlt-acceleration、f42-tui-terminal-window、f43-startup-runtime、f44-runtime-bundle、f7-watcher-optimization、f8-delegation-presentation、f9-blackbox、ide-panel-fullscreen、mcp-capability、popper-sword、r15-stop-scope-identity、r16_5-termination-causal-gate、r16_6-dtotal-ddom-causal、r17-dtotal-under-300、reasoning-level-control、s0-preparation、s1-activation、s2-b-delegation、s2-continuity、s3a-power-control、s3b-idempotency-branch、s3b-independent-review、s5-finalization、unfreeze-tune-anchor-purification、ursl-undo-semantics、ursl-user-message-undo

### 1.4 rules / skills / AC范式架构pipeline

- `epoch-1-trae/rules/`：9 files / 0.08 MB
  - 文件：`rules-0.md`, `rules-1.md`, `rules-2.md`, `rules-3.md`, `rules-4.md`, `rules-5.md`, `rules-6.md`, `rules-7.md`, `rules-8.md`
- `epoch-1-trae/skills/`：113 files / 1.31 MB
  - 子目录（27）：`acp-skill-creator-6-1`, `anchor-purification`, `gsap-core`, `gsap-frameworks`, `gsap-performance`, `gsap-plugins`, `gsap-react`, `gsap-scrolltrigger`, `gsap-timeline`, `gsap-utils`, `impeccable`, `performance-lowering-meta`, `popper-sword`, `popper-sword-agent`, `popper-sword-coding`, `s0101-requirement-closure-structuring`, `s0102-generating-multiple-schemes`, `s0103-merging-schemes`, `s0201-generating-global-contracts`, `s0202-generating-stable-mocks`, `s0203-topology-based-module-splitting`, `s0301-generating-agent-rules`, `s0401-safe-file-writing`, `s0402-frontend-triple-gate`, `s0601-adapting-contract-changes`, `s0602-scanning-technical-debt`, `technical-writing-friction-diagnostics`
- `epoch-1-trae/AC范式架构pipeline/`：121 files / 1.83 MB
  - 文件：`AC范式体系v5.2_结构化需求Pipeline系统说明.md`, `AGENTS.md`, `README.md`, `check_latest_run.py`, `clean_pipeline.py`, `current-note.md`, `mock_cli_test.py`, `pytest.ini`, `report_v1.md`, `requirements.txt`, `start.bat`, `v1落地方案规划.md`, `设计意图_skill生图.md`
  - 子目录（6）：`config`, `interfaces`, `modules`, `tests`, `tools`, `workspace`

---

## 2. epoch-2-opencode-transition

- `epoch-2-opencode-transition/OPENCODE_MIGRATION.md` — Trae→opencode 能力迁移映射与改写规范（2026-10-05 落根）。

---

## 3. epoch-3-eureka（Eureka v7 历史文档）

### 3.1 specs（任务目录）

- `F701-a/`（17 files / 0.99 MB）：spec.md, topology.md, tasks.md, checklist.md, note.md
- `F701_eureka-prokaryon/`（5 files / 0.36 MB）：spec.md, topology.md, tasks.md, checklist.md, note.md
- `F702-kernel-potential-release/`（40 files / 0.52 MB）：spec.md, topology.md, tasks.md, checklist.md, note.md
- `_draft-archive/`（5 files / 0.08 MB）（内含 anyaforger-full-wiring/）：—
- `eureka-prokaryon/`（6 files / 0.14 MB）：spec.md, topology.md, tasks.md, checklist.md, note.md
- `eureka-promo-9films/`（13 files / 0.21 MB）：spec.md, topology.md, tasks.md, checklist.md, note.md
- `f42-tui-surface/`（5 files / 0.06 MB）：spec.md, topology.md, tasks.md, checklist.md, note.md
- `f45-custom-agent/`（5 files / 0.06 MB）：spec.md, topology.md, tasks.md, checklist.md, note.md
- `f46-system-env-hint/`（5 files / 0.10 MB）：spec.md, topology.md, tasks.md, checklist.md, note.md
- `gui-tray-lifecycle/`（5 files / 0.12 MB）：spec.md, topology.md, tasks.md, checklist.md, note.md
- `hsg-cui-guardian/`（5 files / 0.02 MB）：spec.md, topology.md, tasks.md, checklist.md, note.md
- `mmx-media-adapters/`（5 files / 0.03 MB）：spec.md, topology.md, tasks.md, checklist.md, note.md
- `tutorial-motion/`（5 files / 0.00 MB）：spec.md, topology.md, tasks.md, checklist.md, note.md
- `w5p1-c4-live/`（5 files / 0.03 MB）：spec.md, topology.md, tasks.md, checklist.md, note.md

### 3.2 documents（产品侧 AC 变更档 / 过程留痕）

- `20261104_模块0_eureka-skill召回与G0改名.md`（0.01 MB）
- `20261104_模块0_eureka-skill改名与GN004纪律审计.md`（0.01 MB）
- `20261104_模块0_kongming-eurekaspec审查与召回.md`（0.01 MB）
- `20261104_模块0_四锚与current-note落位修复.md`（0.01 MB）
- `20261107_模块0_kongming去T1与锚点固定口径统一.md`（0.00 MB）
- `20261207_壳层_命令壳失败模式与规避手册.md`（0.02 MB）
- `20261207_治理族_三族困惑与人类裁决.md`（0.02 MB）
- `20261210_模块0_01口径统一.md`（0.01 MB）
- `20261210_模块0_04镜6数字处理.md`（0.01 MB）
- `20261210_模块0_plate合成能力.md`（0.03 MB）
- `20261210_模块0_plate多分片丢帧修复.md`（0.02 MB）
- `20261211_模块0_宣发口径裁决落地.md`（0.01 MB）
- `20261212_模块0_02片idea增强与回写.md`（0.01 MB）
- `20261212_模块0_03片idea视觉增强协商.md`（0.02 MB）
- `20261212_模块0_A组01片MG制片.md`（0.04 MB）
- `20261212_模块0_A组02-03片成片验收.md`（0.04 MB）
- `20261212_模块0_B组05-09prompt收紧.md`（0.03 MB）
- `20261212_模块0_宣发问题清单与人类意图锁定.md`（0.02 MB）
- `20261212_模块0_锚点v10现状对齐.md`（0.02 MB）
- `20261212_模块0_锚点v8现状对齐.md`（0.01 MB）
- `20261213_宣传物料_05至09片AI底板API真跑阶段1.md`（0.02 MB）
- `20261213_模块0_05片底板合成出片.md`（0.01 MB）
- `20261213_模块0_06片底板合成出片.md`（0.01 MB）
- `20261213_模块0_06片零成本批补做.md`（0.03 MB）
- `20261213_模块0_07片plate前缀对齐.md`（0.01 MB）
- `20261214_模块0_05双语版.md`（0.00 MB）
- `20261214_模块0_05四版调优.md`（0.00 MB）
- `20261214_模块0_05字内光色.md`（0.00 MB）
- `20261214_模块0_05字版修订.md`（0.00 MB）
- `20261214_模块0_05暖色微调.md`（0.00 MB）
- `20261214_模块0_05片文案v2与MG画面重制.md`（0.11 MB）
- `20261214_模块0_05重剪.md`（0.00 MB）
- `20261218_宣传物料_教学短片AI素材抽卡.md`（0.04 MB）
- `20261218_模块11_教学片动效.md`（0.01 MB）
- `20261219_模块11_教学片二次修订.md`（0.02 MB）
- `20261219_模块11_教学片歌词时轴对齐.md`（0.03 MB）
- `20261219_模块11_教学片英文版.md`（0.04 MB）

### 3.3 archive（产品侧退役 / 融合归档）

- `archive/skills/s0201-generating-global-contracts/SKILL.md`
- `archive/skills/s0301-generating-agent-rules/SKILL.md`
- `archive/skills/S4-safe-file-writing/SKILL.md`

### 3.4 HISTORY.md

- `epoch-3-eureka/HISTORY.md` — 产品侧历史中枢（版本沿革 / 授权事件 / 旧名别名 / 暂名 / 清扫登记）。

---

## 4. 迁移映射（旧路径 → 新路径）

| 旧路径 | 新路径 |
|---|---|
| `.trae/specs/**` | `archive/epoch-1-trae/specs/**` |
| `.trae/documents/**` | `archive/epoch-1-trae/documents/**`（raw 大目录外置见下） |
| `.trae/documents/f13-infra-sweep/`、`f14-session-abstraction/`、`test_reports/`、`archive/assets/` | `D:\eureka_agent_archive_20261222\external\archive-raw\trae-documents\...` |
| `.trae/tmp_leveldb/` | `D:\eureka_agent_archive_20261222\external\trae-tmp-leveldb\` |
| `.trae/rules/`、`.trae/skills/`、`.trae/AC范式架构pipeline/` | `archive/epoch-1-trae/rules/`、`.../skills/`、`.../AC范式架构pipeline/` |
| `OPENCODE_MIGRATION.md`（根） | `archive/epoch-2-opencode-transition/OPENCODE_MIGRATION.md` |
| `.eureka/specs/<task>/**`（除 `_template`） | `archive/epoch-3-eureka/specs/<task>/**` |
| `.eureka/specs/_draft-archive/anyaforger-full-wiring/**` | `archive/epoch-3-eureka/specs/_draft-archive/anyaforger-full-wiring/**` |
| `.eureka/documents/**` | `archive/epoch-3-eureka/documents/**` |
| `.eureka/archive/**` | `archive/epoch-3-eureka/archive/**` |
| `.eureka/HISTORY.md` | `archive/epoch-3-eureka/HISTORY.md` |
| `.eureka/sessions.index*`、`.eureka/instances/**` | `D:\eureka_agent_archive_20261222\external\eureka-state\**` |
| 根 `test_reports/` | 已腾空（仅 `.gitkeep`；raw 在 `external/test_reports-raw/`，非本次移动） |
| 根 `.anchors/` | **保留原位**（代码活跃读取，未迁移） |
| `.opencode/` | **保留原位**（现行开发侧加载面，未迁移） |

## 5. 活性面提示

- 现行开发侧加载面：`.opencode/`（`rules/`、`skills/`、`agents/`、`tool/`、`opencode.json`）。
- 现行产品侧活性面：`.eureka/`（`rules/`、`skills/`、`agents/`、`config/`、`schema/`、`interface_stub/`、`pre_generated_mock/`、`global_mock/`、`config_template/`、`dependencies/`、`test_cases/`、`.anchors/`、`specs/_template/`、`README.md`）。
- 现行任务四锚 / 状态：`.eureka/specs/`（草案工作区，仅 `_template` + 空 `_draft-archive`）、`.eureka/.anchors/specs/`（固定正式副本）、`.eureka/.anchors/state/`（运行态状态）。

## 6. 决策 / 事故 / 工艺 / 方法论

- 决策 / 事故摘要卡：[DECISIONS.md](DECISIONS.md)（46 条）
- 时间线：[TIMELINE.md](TIMELINE.md)
- 工艺 / 方法论指针：[craft/README.md](craft/README.md)

## 7. 检索提示

- 全量文件清单：`archive/INDEX_FILES.txt`（每行一个 `archive/...` 路径，UTF-8，可 `rg` / `grep` / LLM 直接读）。
- 路径约定：`INDEX_FILES.txt` 中路径以仓库根为基准（`archive/...`）；本 `INDEX.md` 中相对路径默认相对 `archive/`。

## 8. notes（根级研究 / 过程笔记，W5 收拢）

2026-12-22（W5）从仓库根收拢，保留原文件名：

- `notes/cui-panguan手写笔记.md`
- `notes/debug-blackbox-bringup-flash.md`
- `notes/debug-u6-question-card-lost.md`
- `notes/关于aisdk的useChat与长程实践的理解/`（目录）
- `notes/人类S5前备忘笔记.md`
- `notes/人类关于S5启动提示词版.md`
- `notes/人类关键剧本.md`
- `notes/01 片意见.md`
- `notes/02片意见.md`
- `notes/彗星计划第115次会议(marp验证).md`
- `notes/README.md`（本区说明）

个人 / 敏感件已移至外部 `D:\eureka_agent_archive_20261222\private\`：`dsbreak.md`、`资本论_读书笔记.md`、`不要阅读的人类备忘.md`。
