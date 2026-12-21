# B1 真相映射（44 篇）

> 由 `b1_truth.py` 从 H-14a / H-14b / 正文声明 / 当前真实源生成。写入面仅 `migration_v2/b1/**`；未改 44 篇源文件。

## 0. 判定口径

- `asserted_status` = H-14a `status_raw.value` 原文抄录（不规范化）。
- `status` = H-14a `status_bucket_derived` 显式映射：closed/terminal-dispatch→closed，open/partial→declared，not-started→unverified。
- `generation`/`supersedes` = 正文 §五声明 + H-14c 生成器：`1` / `null`；当前 header 的 `3/4 + self` 无 2026-11-16 bump 记录，判定为样张表象，不保留。
- `claim_type` = H-14b `classification.documents[].claim_type`。
- `authority` = H-14a `authority_raw.value` 映射：human+gn004/human→kind=human，gn004→kind=gn004，none→kind=none；actor 原样保留。
- `evidence` = 当前 header 的真实 refs，逐项用当前源字节复算；唯一漂移 f31 `note.md` 修正为当前 hash，并标 `owner_unconfirmed=true`。
- `relations` = 仅 B0 已 curation 的 s3a；`spec.md:31` 明列 S1/S2/S2-b，故 3 条 `depends_on`。其余 41 篇 `[]`；V3 demo 边不进入。
- `asserted_at` = H-14c 首代时刻（`h14/c/gen_result_all.json#asserted_at`，生成器 `h14c-gen/v1`，44 篇统一）；**不采用** 2026-11-16 重折时间。
- `valid_until` = `{dependency: evidence[0].hash}`：44/44 以证据首条当前 hash 为依赖（f31 首条 = 当前 note.md hash，owner 未确认）。
- `asserted_by` / `provenance` / `authority.decided_at` 保持当前 header 原值；本批修正 asserted_at / asserted_status / status / generation / supersedes / claim_type / authority.kind+actor / evidence / valid_until.dependency / relations / schema。
- 任一源事实缺失/冲突 → 该篇 `UNDECIDABLE`，不猜。

## 映射表（唯一）

| status_bucket_derived | claim.status |
|---|---|
| closed | closed |
| terminal-dispatch | closed |
| open | declared |
| partial | declared |
| not-started | unverified |

本批两处与当前 header 不一致、按源 bucket 修正：`f37-homura-s-gun`（open→declared）、`popper-sword`（partial→declared）。

## 1. 44 行真相表

| # | slug | source_status | bucket | current header | target decision | 依据 | UNDECIDABLE |
|---|---|---|---|---|---|---|---|
| 1 | `converge-s3a-runtime` | S3a-runtime 已正式闭合（2026-08-21） | closed | schema=anchor-header/v1; asserted=已闭合; status=closed; gen=3; sup=h14.task.converge-s3a-runtime; ct=closure; auth=human/human+gn004; ev=4; rel=False | status=closed; gen=1; sup=None; ct=closure; auth=human/human+gn004; ev=4; rel=0 | status←.trae/specs/converge-s3a-runtime/spec.md:7; gen←正文 §五; ct←H-14b; auth←H-14a; ev←live sha256 | 无 |
| 2 | `converge-s45-render-alignment` | 本伞（converge-s45-render-alignment）已于 2026-10-13 冷藏收纳（人类批准） | terminal-dispatch | schema=anchor-header/v1; asserted=已闭合; status=closed; gen=3; sup=h14.task.converge-s45-render-alignment; ct=closure; auth=human/human; ev=4; rel=False | status=closed; gen=1; sup=None; ct=closure; auth=human/human; ev=4; rel=0 | status←.trae/specs/converge-s45-render-alignment/spec.md:3; gen←正文 §五; ct←H-14b; auth←H-14a; ev←live sha256 | 无 |
| 3 | `converge-s45-unified` | 状态 = 已闭合（2026-10-13 人类裁决「S4.5正式全部闭合」= MVP-1 达成） | closed | schema=anchor-header/v1; asserted=已闭合; status=closed; gen=3; sup=h14.task.converge-s45-unified; ct=closure; auth=human/human+gn004; ev=4; rel=False | status=closed; gen=1; sup=None; ct=closure; auth=human/human+gn004; ev=4; rel=0 | status←.trae/specs/converge-s45-unified/spec.md:3; gen←正文 §五; ct←H-14b; auth←H-14a; ev←live sha256 | 无 |
| 4 | `f10-website-progress-tree` | 已闭合（2026-09-20 人类裁决：F10 支线项目内闭合；施工侧验收通过 + 本仓零运行时改动） | closed | schema=anchor-header/v1; asserted=已闭合; status=closed; gen=3; sup=h14.task.f10-website-progress-tree; ct=closure; auth=human/human; ev=4; rel=False | status=closed; gen=1; sup=None; ct=closure; auth=human/human; ev=4; rel=0 | status←.trae/specs/f10-website-progress-tree/spec.md:4; gen←正文 §五; ct←H-14b; auth←H-14a; ev←live sha256 | 无 |
| 5 | `f12-anchor-system` | **已闭合**——**已闭合** = T0 前置 / T1 理论总纲 / T2 + T11.4 `rules-8` … | closed | schema=anchor-header/v1; asserted=已闭合; status=closed; gen=3; sup=h14.task.f12-anchor-system; ct=closure; auth=human/human+gn004; ev=5; rel=False | status=closed; gen=1; sup=None; ct=closure; auth=human/human+gn004; ev=5; rel=0 | status←.trae/specs/f12-anchor-system/spec.md:16; gen←正文 §五; ct←H-14b; auth←H-14a; ev←live sha256 | 无 |
| 6 | `f13-infra-sweep` | **已闭合**（2026-09-30）——B0~B7.5 全闭合 + T9 收尾扩展批（E1~E30）+ T9-N 全批收口 + **T10′（E31~E37）七项全闭合** | closed | schema=anchor-header/v1; asserted=已闭合; status=closed; gen=3; sup=h14.task.f13-infra-sweep; ct=closure; auth=human/human+gn004; ev=4; rel=False | status=closed; gen=1; sup=None; ct=closure; auth=human/human+gn004; ev=4; rel=0 | status←.trae/specs/f13-infra-sweep/spec.md:4; gen←正文 §五; ct←H-14b; auth←H-14a; ev←live sha256 | 无 |
| 7 | `f14-session-abstraction` | F14 主体 + F14d 全支线 = 人类批准闭合（2026-10-04） | closed | schema=anchor-header/v1; asserted=已闭合; status=closed; gen=3; sup=h14.task.f14-session-abstraction; ct=closure; auth=human/human+gn004; ev=5; rel=False | status=closed; gen=1; sup=None; ct=closure; auth=human/human+gn004; ev=5; rel=0 | status←.trae/specs/f14-session-abstraction/tasks.md:230; gen←正文 §五; ct←H-14b; auth←H-14a; ev←live sha256 | 无 |
| 8 | `f16-human-viewpoint-livetest` | **已闭合（2026-10-05 人类复呈终审批准）**——E1~E6 全过（J1~J6） | closed | schema=anchor-header/v1; asserted=已闭合; status=closed; gen=3; sup=h14.task.f16-human-viewpoint-livetest; ct=closure; auth=human/human; ev=4; rel=False | status=closed; gen=1; sup=None; ct=closure; auth=human/human; ev=4; rel=0 | status←.trae/documents/archive/anchors/branches/f16-human-viewpoint-livetest/spec.md:8; gen←正文 §五; ct←H-14b; auth←H-14a; ev←live sha256 | 无 |
| 9 | `f17-core-render-consistency` | **已闭合（F17 支线，2026-10-09 人类批准「门口保留，锚点对齐，批准闭合 F17」）** | closed | schema=anchor-header/v1; asserted=已闭合; status=closed; gen=3; sup=h14.task.f17-core-render-consistency; ct=closure; auth=human/human+gn004; ev=4; rel=False | status=closed; gen=1; sup=None; ct=closure; auth=human/human+gn004; ev=4; rel=0 | status←.trae/documents/archive/anchors/branches/f17-core-render-consistency/spec.md:8; gen←正文 §五; ct←H-14b; auth←H-14a; ev←live sha256 | 无 |
| 10 | `f18-delegation-area-presentation` | **已闭合（2026-10-05 人类终审 [V]）**——CP-F18-1~4 全达成 | closed | schema=anchor-header/v1; asserted=已闭合; status=closed; gen=3; sup=h14.task.f18-delegation-area-presentation; ct=closure; auth=human/human+gn004; ev=4; rel=False | status=closed; gen=1; sup=None; ct=closure; auth=human/human+gn004; ev=4; rel=0 | status←.trae/documents/archive/anchors/branches/f18-delegation-area-presentation/spec.md:8; gen←正文 §五; ct←H-14b; auth←H-14a; ev←live sha256 | 无 |
| 11 | `f19-delegation-state-lifecycle` | **已闭合（2026-10-07 人类终裁「批准闭合」）** | closed | schema=anchor-header/v1; asserted=已闭合; status=closed; gen=3; sup=h14.task.f19-delegation-state-lifecycle; ct=closure; auth=human/human+gn004; ev=4; rel=False | status=closed; gen=1; sup=None; ct=closure; auth=human/human+gn004; ev=4; rel=0 | status←.trae/documents/archive/anchors/branches/f19-delegation-state-lifecycle/spec.md:7; gen←正文 §五; ct←H-14b; auth←H-14a; ev←live sha256 | 无 |
| 12 | `f20-abort-and-subagent-tooling` | 已闭合（2026-10-10 人类批准闭合〔含协同〕） | closed | schema=anchor-header/v1; asserted=已闭合; status=closed; gen=3; sup=h14.task.f20-abort-and-subagent-tooling; ct=closure; auth=human/human; ev=4; rel=False | status=closed; gen=1; sup=None; ct=closure; auth=human/human; ev=4; rel=0 | status←.trae/documents/archive/anchors/branches/f20-abort-and-subagent-tooling/spec.md:7; gen←正文 §五; ct←H-14b; auth←H-14a; ev←live sha256 | 无 |
| 13 | `f21-ide-workbench` | 已闭合（2026-10-12 人类批准「F21批准闭合」） | closed | schema=anchor-header/v1; asserted=已闭合; status=closed; gen=3; sup=h14.task.f21-ide-workbench; ct=closure; auth=human/human; ev=4; rel=False | status=closed; gen=1; sup=None; ct=closure; auth=human/human; ev=4; rel=0 | status←.trae/documents/archive/anchors/branches/f21-ide-workbench/spec.md:8; gen←正文 §五; ct←H-14b; auth←H-14a; ev←live sha256 | 无 |
| 14 | `f22-cross-branch-coordination` | 已闭合（2026-10-08 人类闭合裁决：暂无法证伪 + 基本行为纪律符合基本意图 | closed | schema=anchor-header/v1; asserted=已闭合; status=closed; gen=3; sup=h14.task.f22-cross-branch-coordination; ct=closure; auth=human/human; ev=4; rel=False | status=closed; gen=1; sup=None; ct=closure; auth=human/human; ev=4; rel=0 | status←.trae/documents/archive/anchors/branches/f22-cross-branch-coordination/spec.md:8; gen←正文 §五; ct←H-14b; auth←H-14a; ev←live sha256 | 无 |
| 15 | `f23-ac-paradigm-migration` | 已闭合（2026-10-17 人类批准「批准F23正式闭合」） | closed | schema=anchor-header/v1; asserted=已闭合; status=closed; gen=3; sup=h14.task.f23-ac-paradigm-migration; ct=closure; auth=human/human+gn004; ev=4; rel=False | status=closed; gen=1; sup=None; ct=closure; auth=human/human+gn004; ev=4; rel=0 | status←.trae/specs/f23-ac-paradigm-migration/spec.md:189; gen←正文 §五; ct←H-14b; auth←H-14a; ev←live sha256 | 无 |
| 16 | `f24-beta-final-freeze` | 预留 / 未启动（2026-10-21 人类终裁登记） | not-started | schema=anchor-header/v1; asserted=unverified; status=unverified; gen=3; sup=h14.task.f24-beta-final-freeze; ct=evidence; auth=human/human; ev=4; rel=False | status=unverified; gen=1; sup=None; ct=evidence; auth=human/human; ev=4; rel=0 | status←.trae/specs/f24-beta-final-freeze/spec.md:3; gen←正文 §五; ct←H-14b; auth←H-14a; ev←live sha256 | 无 |
| 17 | `f24-dual-channel-suite` | 条件闭合（2026-10-21 人类终裁） | closed | schema=anchor-header/v1; asserted=已闭合; status=closed; gen=3; sup=h14.task.f24-dual-channel-suite; ct=closure; auth=human/human+gn004; ev=4; rel=False | status=closed; gen=1; sup=None; ct=closure; auth=human/human+gn004; ev=4; rel=0 | status←.trae/specs/f24-dual-channel-suite/spec.md:248; gen←正文 §五; ct←H-14b; auth←H-14a; ev←live sha256 | 无 |
| 18 | `f25-eureka-planning-system` | 三值：四锚 = `未闭合`（v2 已修正）。 | open | schema=anchor-header/v1; asserted=pending; status=declared; gen=3; sup=h14.task.f25-eureka-planning-system; ct=evidence; auth=gn004/gn004; ev=4; rel=False | status=declared; gen=1; sup=None; ct=evidence; auth=gn004/gn004; ev=4; rel=0 | status←.trae/specs/f25-eureka-planning-system/spec.md:202; gen←正文 §五; ct←H-14b; auth←H-14a; ev←live sha256 | 无 |
| 19 | `f26-mode-switch-system` | **未闭合**（规划期；WP0~WP8 全部「未开始」；下一断面 = WP0 契约冻结核查 + [V] V3 门）。三值标记：`未闭合`。 | open | schema=anchor-header/v1; asserted=pending; status=declared; gen=3; sup=h14.task.f26-mode-switch-system; ct=evidence; auth=gn004/gn004; ev=4; rel=False | status=declared; gen=1; sup=None; ct=evidence; auth=gn004/gn004; ev=4; rel=0 | status←.trae/specs/f26-mode-switch-system/spec.md:216; gen←正文 §五; ct←H-14b; auth←H-14a; ev←live sha256 | 无 |
| 20 | `f27-agent-cluster-tree` | **状态 = 未闭合**（**GN-004 T1 已执行 = 警示放行**；R0-M13 修订包已交付（G0-r2），GN-004 P0/P1 修复批已落，R0-M13 已闭合（警示放行级），R1~R5 未启动） | open | schema=anchor-header/v1; asserted=pending; status=declared; gen=4; sup=h14.task.f27-agent-cluster-tree; ct=evidence; auth=gn004/gn004; ev=4; rel=False | status=declared; gen=1; sup=None; ct=evidence; auth=gn004/gn004; ev=4; rel=0 | status←.trae/specs/f27-agent-cluster-tree/spec.md:145; gen←正文 §五; ct←H-14b; auth←H-14a; ev←live sha256 | 无 |
| 21 | `f28-capability-fusion` | **未闭合**（规划期；WP0~WP7 全部「未开始」；下一断面 = WP0 能力盘点与融汇设计 + [V] V2 判定门） | open | schema=anchor-header/v1; asserted=pending; status=declared; gen=3; sup=h14.task.f28-capability-fusion; ct=evidence; auth=gn004/gn004; ev=4; rel=False | status=declared; gen=1; sup=None; ct=evidence; auth=gn004/gn004; ev=4; rel=0 | status←.trae/specs/f28-capability-fusion/spec.md:187; gen←正文 §五; ct←H-14b; auth←H-14a; ev←live sha256 | 无 |
| 22 | `f29-runtime-config` | **11 工作包均未开始执行**（下一断面 = V2 门 → WP0 → 波次执行）。三值：四锚 = `未闭合`（T1 已过）。 | open | schema=anchor-header/v1; asserted=pending; status=declared; gen=3; sup=h14.task.f29-runtime-config; ct=evidence; auth=gn004/gn004; ev=4; rel=False | status=declared; gen=1; sup=None; ct=evidence; auth=gn004/gn004; ev=4; rel=0 | status←.trae/specs/f29-runtime-config/spec.md:209; gen←正文 §五; ct←H-14b; auth←H-14a; ev←live sha256 | 无 |
| 23 | `f30-brand-presentation` | H1 终裁（2026-10-21）：f30 已闭合 | closed | schema=anchor-header/v1; asserted=已闭合; status=closed; gen=3; sup=h14.task.f30-brand-presentation; ct=closure; auth=human/human; ev=4; rel=False | status=closed; gen=1; sup=None; ct=closure; auth=human/human; ev=4; rel=0 | status←.trae/specs/f30-brand-presentation/note.md:32; gen←正文 §五; ct←H-14b; auth←H-14a; ev←live sha256 | 无 |
| 24 | `f31-architecture-audit` | 四锚 + note：已闭合（审计范围；2026-10-21 人类终裁） | closed | schema=anchor-header/v1; asserted=已闭合; status=closed; gen=3; sup=h14.task.f31-architecture-audit; ct=closure; auth=human/human+gn004; ev=4; rel=False | status=closed; gen=1; sup=None; ct=closure; auth=human/human+gn004; ev=4; rel=0 | status←.trae/specs/f31-architecture-audit/note.md:47; gen←正文 §五; ct←H-14b; auth←H-14a; ev←live sha256 | 无 |
| 25 | `f32-guidance-reconciliation` | 已闭合（2026-10-18 人类批准「批准F32闭合」） | closed | schema=anchor-header/v1; asserted=已闭合; status=closed; gen=3; sup=h14.task.f32-guidance-reconciliation; ct=closure; auth=human/human+gn004; ev=5; rel=False | status=closed; gen=1; sup=None; ct=closure; auth=human/human+gn004; ev=5; rel=0 | status←.trae/specs/f32-guidance-reconciliation/spec.md:186; gen←正文 §五; ct←H-14b; auth←H-14a; ev←live sha256 | 无 |
| 26 | `f33-cherry-skill-harvest` | 已闭合（H1 人类 2026-10-21 批准） | closed | schema=anchor-header/v1; asserted=已闭合; status=closed; gen=3; sup=h14.task.f33-cherry-skill-harvest; ct=closure; auth=human/human+gn004; ev=5; rel=False | status=closed; gen=1; sup=None; ct=closure; auth=human/human+gn004; ev=5; rel=0 | status←.trae/specs/f33-cherry-skill-harvest/tasks.md:15; gen←正文 §五; ct←H-14b; auth←H-14a; ev←live sha256 | 无 |
| 27 | `f34-subagent-hang-guard` | CP-f34-final \| W1-β 联合收口 \| 未闭合 | open | schema=anchor-header/v1; asserted=pending; status=declared; gen=3; sup=h14.task.f34-subagent-hang-guard; ct=evidence; auth=human/human+gn004; ev=5; rel=False | status=declared; gen=1; sup=None; ct=evidence; auth=human/human+gn004; ev=5; rel=0 | status←.trae/specs/f34-subagent-hang-guard/checklist.md:37; gen←正文 §五; ct←H-14b; auth←H-14a; ev←live sha256 | 无 |
| 28 | `f35-ux-soundscape` | 三值总标：未闭合（设计面已闭合；验证面未闭合；裁决面未裁） | open | schema=anchor-header/v1; asserted=pending; status=declared; gen=3; sup=h14.task.f35-ux-soundscape; ct=evidence; auth=none/none; ev=4; rel=False | status=declared; gen=1; sup=None; ct=evidence; auth=none/none; ev=4; rel=0 | status←.trae/specs/f35-ux-soundscape/note.md:5; gen←正文 §五; ct←H-14b; auth←H-14a; ev←live sha256 | 无 |
| 29 | `f36-kernel-independence` | W6 集成 / W7 收口未完成，f36 未闭合 | open | schema=anchor-header/v1; asserted=pending; status=declared; gen=3; sup=h14.task.f36-kernel-independence; ct=evidence; auth=human/human+gn004; ev=5; rel=False | status=declared; gen=1; sup=None; ct=evidence; auth=human/human+gn004; ev=5; rel=0 | status←.trae/specs/f36-kernel-independence/spec.md:7; gen←正文 §五; ct←H-14b; auth←H-14a; ev←live sha256 | 无 |
| 30 | `f37-b7-reconcile-overhaul` | W7 共享真实回合未跑、B7 未闭合、CH-1 仍 `awaiting_human` | open | schema=anchor-header/v1; asserted=pending; status=declared; gen=3; sup=h14.task.f37-b7-reconcile-overhaul; ct=evidence; auth=human/human+gn004; ev=4; rel=False | status=declared; gen=1; sup=None; ct=evidence; auth=human/human+gn004; ev=4; rel=0 | status←.trae/specs/f37-b7-reconcile-overhaul/spec.md:5; gen←正文 §五; ct←H-14b; auth←H-14a; ev←live sha256 | 无 |
| 31 | `f37-homura-s-gun` | W1/W2/W3/W4 已闭合（CAUTION-PASS）；W5 机器闭环 + T3 接受（警示放行）；W6/H-13 P0 产品 dev 验证通过 | open | schema=anchor-header/v1; asserted=已闭合; status=closed; gen=4; sup=h14.task.f37-homura-s-gun; ct=evidence; auth=human/human+gn004; ev=5; rel=False | status=declared; gen=1; sup=None; ct=evidence; auth=human/human+gn004; ev=5; rel=0 | status←.trae/specs/f37-homura-s-gun/spec.md:3; gen←正文 §五; ct←H-14b; auth←H-14a; ev←live sha256 | 无 |
| 32 | `f7-watcher-optimization` | 暂当 F7 完毕（柱线收束，dev-only 尾桩保留） | closed | schema=anchor-header/v1; asserted=已闭合; status=closed; gen=3; sup=h14.task.f7-watcher-optimization; ct=closure; auth=human/human; ev=4; rel=False | status=closed; gen=1; sup=None; ct=closure; auth=human/human; ev=4; rel=0 | status←.trae/specs/f7-watcher-optimization/spec.md:126; gen←正文 §五; ct←H-14b; auth←H-14a; ev←live sha256 | 无 |
| 33 | `f8-delegation-presentation` | **有条件闭合**（依 `current-note.md` 判「f8 有条件闭合」） | closed | schema=anchor-header/v1; asserted=已闭合; status=closed; gen=3; sup=h14.task.f8-delegation-presentation; ct=closure; auth=gn004/gn004; ev=5; rel=False | status=closed; gen=1; sup=None; ct=closure; auth=gn004/gn004; ev=5; rel=0 | status←.trae/specs/f8-delegation-presentation/spec.md:90; gen←正文 §五; ct←H-14b; auth←H-14a; ev←live sha256 | 无 |
| 34 | `f9-blackbox` | 已闭合（2026-09-22 人类 [V] 批准闭合，blackbox 支线全面收官） | closed | schema=anchor-header/v1; asserted=已闭合; status=closed; gen=3; sup=h14.task.f9-blackbox; ct=closure; auth=human/human+gn004; ev=4; rel=False | status=closed; gen=1; sup=None; ct=closure; auth=human/human+gn004; ev=4; rel=0 | status←.trae/specs/f9-blackbox/spec.md:4; gen←正文 §五; ct←H-14b; auth←H-14a; ev←live sha256 | 无 |
| 35 | `popper-sword` | T1-T6 已闭合、T7 待人类终裁 | partial | schema=anchor-header/v1; asserted=已闭合; status=closed; gen=3; sup=h14.task.popper-sword; ct=closure; auth=gn004/gn004; ev=4; rel=False | status=declared; gen=1; sup=None; ct=closure; auth=gn004/gn004; ev=4; rel=0 | status←.trae/specs/popper-sword/spec.md:12; gen←正文 §五; ct←H-14b; auth←H-14a; ev←live sha256 | 无 |
| 36 | `s0-preparation` | S0 已闭合——GN-004 T3 交付前审查「警示放行」+ 四项警示已处理 + 人类批准 | closed | schema=anchor-header/v1; asserted=已闭合; status=closed; gen=3; sup=h14.task.s0-preparation; ct=closure; auth=human/human+gn004; ev=4; rel=False | status=closed; gen=1; sup=None; ct=closure; auth=human/human+gn004; ev=4; rel=0 | status←.trae/specs/s0-preparation/spec.md:5; gen←正文 §五; ct←H-14b; auth←H-14a; ev←live sha256 | 无 |
| 37 | `s1-activation` | spec 状态：已闭合（2026-08-11，GN-004 T3 CAUTION-PASS 定稿） | closed | schema=anchor-header/v1; asserted=已闭合; status=closed; gen=3; sup=h14.task.s1-activation; ct=closure; auth=human/human+gn004; ev=4; rel=False | status=closed; gen=1; sup=None; ct=closure; auth=human/human+gn004; ev=4; rel=0 | status←.trae/specs/s1-activation/spec.md:16; gen←正文 §五; ct←H-14b; auth←H-14a; ev←live sha256 | 无 |
| 38 | `s2-b-delegation` | (2) 交接状态：已闭合 | closed | schema=anchor-header/v1; asserted=已闭合; status=closed; gen=3; sup=h14.task.s2-b-delegation; ct=closure; auth=human/human; ev=4; rel=False | status=closed; gen=1; sup=None; ct=closure; auth=human/human; ev=4; rel=0 | status←.trae/specs/s2-b-delegation/spec.md:227; gen←正文 §五; ct←H-14b; auth←H-14a; ev←live sha256 | 无 |
| 39 | `s2-continuity` | spec 状态：已闭合（2026-08-13） | closed | schema=anchor-header/v1; asserted=已闭合; status=closed; gen=3; sup=h14.task.s2-continuity; ct=closure; auth=human/human; ev=4; rel=False | status=closed; gen=1; sup=None; ct=closure; auth=human/human; ev=4; rel=0 | status←.trae/specs/s2-continuity/spec.md:16; gen←正文 §五; ct←H-14b; auth←H-14a; ev←live sha256 | 无 |
| 40 | `s3a-power-control` | spec 状态：已闭合（2026-08-21） | closed | schema=anchor-header/v1; asserted=已闭合; status=closed; gen=3; sup=h14.task.s3a-power-control; ct=closure; auth=human/human+gn004; ev=4; rel=False | status=closed; gen=1; sup=None; ct=closure; auth=human/human+gn004; ev=4; rel=3 | status←.trae/specs/s3a-power-control/spec.md:33; gen←正文 §五; ct←H-14b; auth←H-14a; ev←live sha256 | 无 |
| 41 | `s3b-idempotency-branch` | 已批准并实施中（Task 1-3 已闭合）→ 2026-08-31 人类裁决：本分支被 S4.5「统一闭合」吸收 | terminal-dispatch | schema=anchor-header/v1; asserted=已闭合; status=closed; gen=3; sup=h14.task.s3b-idempotency-branch; ct=evidence; auth=human/human; ev=4; rel=False | status=closed; gen=1; sup=None; ct=evidence; auth=human/human; ev=4; rel=0 | status←.trae/specs/s3b-idempotency-branch/spec.md:15; gen←正文 §五; ct←H-14b; auth←H-14a; ev←live sha256 | 无 |
| 42 | `s3b-independent-review` | 2026-08-31 v4：冻结，残余吸收进 S4.5 | terminal-dispatch | schema=anchor-header/v1; asserted=已闭合; status=closed; gen=3; sup=h14.task.s3b-independent-review; ct=closure; auth=human/human; ev=4; rel=False | status=closed; gen=1; sup=None; ct=closure; auth=human/human; ev=4; rel=0 | status←.trae/specs/s3b-independent-review/spec.md:19; gen←正文 §五; ct←H-14b; auth←H-14a; ev←live sha256 | 无 |
| 43 | `s5-finalization` | 规划闭合 + 人类批准（2026-10-16） | partial | schema=anchor-header/v1; asserted=pending; status=declared; gen=3; sup=h14.task.s5-finalization; ct=evidence; auth=human/human+gn004; ev=4; rel=False | status=declared; gen=1; sup=None; ct=evidence; auth=human/human+gn004; ev=4; rel=0 | status←.trae/specs/s5-finalization/spec.md:157; gen←正文 §五; ct←H-14b; auth←H-14a; ev←live sha256 | 无 |
| 44 | `unfreeze-tune-anchor-purification` | spec 状态：已执行（2026-09-13）——T1~T7 / T9 / T10 已闭合；T8 部分完成（F2 未达成） | partial | schema=anchor-header/v1; asserted=pending; status=declared; gen=3; sup=h14.task.unfreeze-tune-anchor-purification; ct=evidence; auth=gn004/gn004; ev=4; rel=False | status=declared; gen=1; sup=None; ct=evidence; auth=gn004/gn004; ev=4; rel=0 | status←.trae/specs/unfreeze-tune-anchor-purification/spec.md:15; gen←正文 §五; ct←H-14b; auth←H-14a; ev←live sha256 | 无 |

## 2. 逐篇依据明细

### converge-s3a-runtime

- source SHA-256: `sha256:805c91eacf729642c0c1e7106465d1f1f0d89f326adc736aff1dd9b54b01b443`
- body_hash: declared `sha256:81a23a1e96c60bb459247fcd885497decbe82e984484c5bb016375fe8446737b` / recomputed `sha256:81a23a1e96c60bb459247fcd885497decbe82e984484c5bb016375fe8446737b` / ok=True
- asserted_at: `2026-11-01T19:20:00+08:00`（依据：test_reports/f37/hsg/h14/c/gen_result_all.json#asserted_at (generator=h14c-gen/v1, count=44)）
- valid_until 依据：valid_until.dependency == evidence[0].hash (.trae/specs/converge-s3a-runtime/spec.md)
- asserted_status 依据：H-14a status_raw.value; evidence .trae/specs/converge-s3a-runtime/spec.md:7
- status 依据：H-14a status_bucket_derived=closed -> closed (explicit table)
- generation 依据：body declaration: '- `generation`=1；`supersedes`=null；`causal_edges`=[]（不编造因果边）'; H-14c gen_documents.py build_claim generation=1/supersedes=null; no 2026-11-16 bump record
- claim_type 依据：H-14b documents[].claim_type='closure'
- authority 依据：H-14a authority_raw.value='human+gn004' -> kind='human', actor unchanged
- evidence 依据：current header refs revalidated against live bytes
- relations 依据：no individually curated relation; demo edges explicitly excluded

### converge-s45-render-alignment

- source SHA-256: `sha256:1fe681c56f579ec2d6d3bcd3d8376ebaa3d50c43a0491f2a47f3dce14f0a7996`
- body_hash: declared `sha256:a55acfff70538141baf4bbcf07b6cd3fdb4522f76ffaae6a918279542931f08f` / recomputed `sha256:a55acfff70538141baf4bbcf07b6cd3fdb4522f76ffaae6a918279542931f08f` / ok=True
- asserted_at: `2026-11-01T19:20:00+08:00`（依据：test_reports/f37/hsg/h14/c/gen_result_all.json#asserted_at (generator=h14c-gen/v1, count=44)）
- valid_until 依据：valid_until.dependency == evidence[0].hash (.trae/specs/converge-s45-render-alignment/spec.md)
- asserted_status 依据：H-14a status_raw.value; evidence .trae/specs/converge-s45-render-alignment/spec.md:3
- status 依据：H-14a status_bucket_derived=terminal-dispatch -> closed (explicit table)
- generation 依据：body declaration: '- `generation`=1；`supersedes`=null；`causal_edges`=[]（不编造因果边）'; H-14c gen_documents.py build_claim generation=1/supersedes=null; no 2026-11-16 bump record
- claim_type 依据：H-14b documents[].claim_type='closure'
- authority 依据：H-14a authority_raw.value='human' -> kind='human', actor unchanged
- evidence 依据：current header refs revalidated against live bytes
- relations 依据：no individually curated relation; demo edges explicitly excluded

### converge-s45-unified

- source SHA-256: `sha256:7ecc39ad12ae5f3596c7c21ed290f705e24f08207b63c5ea996c0c23dbcca8ab`
- body_hash: declared `sha256:f02adee295e051cf8724561a21cd3c22e464d4b1a1206ccd21da31c4a4958593` / recomputed `sha256:f02adee295e051cf8724561a21cd3c22e464d4b1a1206ccd21da31c4a4958593` / ok=True
- asserted_at: `2026-11-01T19:20:00+08:00`（依据：test_reports/f37/hsg/h14/c/gen_result_all.json#asserted_at (generator=h14c-gen/v1, count=44)）
- valid_until 依据：valid_until.dependency == evidence[0].hash (.trae/specs/converge-s45-unified/spec.md)
- asserted_status 依据：H-14a status_raw.value; evidence .trae/specs/converge-s45-unified/spec.md:3
- status 依据：H-14a status_bucket_derived=closed -> closed (explicit table)
- generation 依据：body declaration: '- `generation`=1；`supersedes`=null；`causal_edges`=[]（不编造因果边）'; H-14c gen_documents.py build_claim generation=1/supersedes=null; no 2026-11-16 bump record
- claim_type 依据：H-14b documents[].claim_type='closure'
- authority 依据：H-14a authority_raw.value='human+gn004' -> kind='human', actor unchanged
- evidence 依据：current header refs revalidated against live bytes
- relations 依据：no individually curated relation; demo edges explicitly excluded

### f10-website-progress-tree

- source SHA-256: `sha256:34c1550c93e35f742b195ef9a6f5df51c011d4ba9d09dca16c363e1827ffb795`
- body_hash: declared `sha256:5d0e02b9b2ed03170fbb1dd80450f5cbc2cb1e976e7d837a06fc1f3705b1d56f` / recomputed `sha256:5d0e02b9b2ed03170fbb1dd80450f5cbc2cb1e976e7d837a06fc1f3705b1d56f` / ok=True
- asserted_at: `2026-11-01T19:20:00+08:00`（依据：test_reports/f37/hsg/h14/c/gen_result_all.json#asserted_at (generator=h14c-gen/v1, count=44)）
- valid_until 依据：valid_until.dependency == evidence[0].hash (.trae/specs/f10-website-progress-tree/spec.md)
- asserted_status 依据：H-14a status_raw.value; evidence .trae/specs/f10-website-progress-tree/spec.md:4
- status 依据：H-14a status_bucket_derived=closed -> closed (explicit table)
- generation 依据：body declaration: '- `generation`=1；`supersedes`=null；`causal_edges`=[]（不编造因果边）'; H-14c gen_documents.py build_claim generation=1/supersedes=null; no 2026-11-16 bump record
- claim_type 依据：H-14b documents[].claim_type='closure'
- authority 依据：H-14a authority_raw.value='human' -> kind='human', actor unchanged
- evidence 依据：current header refs revalidated against live bytes
- relations 依据：no individually curated relation; demo edges explicitly excluded

### f12-anchor-system

- source SHA-256: `sha256:1ba9cbf9659a869d088001f94fbc311dc9556acd569bfcbda599e50db7835913`
- body_hash: declared `sha256:1b60b61b918b49c7c0a66d07be0a1f4cace12abe089a3f60f8993f1650c2bc20` / recomputed `sha256:1b60b61b918b49c7c0a66d07be0a1f4cace12abe089a3f60f8993f1650c2bc20` / ok=True
- asserted_at: `2026-11-01T19:20:00+08:00`（依据：test_reports/f37/hsg/h14/c/gen_result_all.json#asserted_at (generator=h14c-gen/v1, count=44)）
- valid_until 依据：valid_until.dependency == evidence[0].hash (.trae/specs/f12-anchor-system/spec.md)
- asserted_status 依据：H-14a status_raw.value; evidence .trae/specs/f12-anchor-system/spec.md:16
- status 依据：H-14a status_bucket_derived=closed -> closed (explicit table)
- generation 依据：body declaration: '- `generation`=1；`supersedes`=null；`causal_edges`=[]（不编造因果边）'; H-14c gen_documents.py build_claim generation=1/supersedes=null; no 2026-11-16 bump record
- claim_type 依据：H-14b documents[].claim_type='closure'
- authority 依据：H-14a authority_raw.value='human+gn004' -> kind='human', actor unchanged
- evidence 依据：current header refs revalidated against live bytes
- relations 依据：no individually curated relation; demo edges explicitly excluded

### f13-infra-sweep

- source SHA-256: `sha256:e1ea14e2bb1bce2fea9d2bfe3c49bfe19e6e383c7131b58449e152cebeef1122`
- body_hash: declared `sha256:e8205dccaa3875027098c9285034cfd56efd2a87fcac3916e9485bf5c3d8a0e2` / recomputed `sha256:e8205dccaa3875027098c9285034cfd56efd2a87fcac3916e9485bf5c3d8a0e2` / ok=True
- asserted_at: `2026-11-01T19:20:00+08:00`（依据：test_reports/f37/hsg/h14/c/gen_result_all.json#asserted_at (generator=h14c-gen/v1, count=44)）
- valid_until 依据：valid_until.dependency == evidence[0].hash (.trae/specs/f13-infra-sweep/spec.md)
- asserted_status 依据：H-14a status_raw.value; evidence .trae/specs/f13-infra-sweep/spec.md:4
- status 依据：H-14a status_bucket_derived=closed -> closed (explicit table)
- generation 依据：body declaration: '- `generation`=1；`supersedes`=null；`causal_edges`=[]（不编造因果边）'; H-14c gen_documents.py build_claim generation=1/supersedes=null; no 2026-11-16 bump record
- claim_type 依据：H-14b documents[].claim_type='closure'
- authority 依据：H-14a authority_raw.value='human+gn004' -> kind='human', actor unchanged
- evidence 依据：current header refs revalidated against live bytes
- relations 依据：no individually curated relation; demo edges explicitly excluded

### f14-session-abstraction

- source SHA-256: `sha256:7404c7923ddfc1c618580092c78ffcc1050e58ab50979be9cd46736b8592e680`
- body_hash: declared `sha256:137726f695f2b772bde3fb4609bc619557c380bfbbd47c863146f8028347ca65` / recomputed `sha256:137726f695f2b772bde3fb4609bc619557c380bfbbd47c863146f8028347ca65` / ok=True
- asserted_at: `2026-11-01T19:20:00+08:00`（依据：test_reports/f37/hsg/h14/c/gen_result_all.json#asserted_at (generator=h14c-gen/v1, count=44)）
- valid_until 依据：valid_until.dependency == evidence[0].hash (.trae/specs/f14-session-abstraction/tasks.md)
- asserted_status 依据：H-14a status_raw.value; evidence .trae/specs/f14-session-abstraction/tasks.md:230
- status 依据：H-14a status_bucket_derived=closed -> closed (explicit table)
- generation 依据：body declaration: '- `generation`=1；`supersedes`=null；`causal_edges`=[]（不编造因果边）'; H-14c gen_documents.py build_claim generation=1/supersedes=null; no 2026-11-16 bump record
- claim_type 依据：H-14b documents[].claim_type='closure'
- authority 依据：H-14a authority_raw.value='human+gn004' -> kind='human', actor unchanged
- evidence 依据：current header refs revalidated against live bytes
- relations 依据：no individually curated relation; demo edges explicitly excluded

### f16-human-viewpoint-livetest

- source SHA-256: `sha256:7f450739ddf79ecf34c0c20465190c236121bb6d593413e5616fd727b4676f60`
- body_hash: declared `sha256:95044bf3970145967ef0b9e42397714132d20f83e7c70a9aea1708751b615147` / recomputed `sha256:95044bf3970145967ef0b9e42397714132d20f83e7c70a9aea1708751b615147` / ok=True
- asserted_at: `2026-11-01T19:20:00+08:00`（依据：test_reports/f37/hsg/h14/c/gen_result_all.json#asserted_at (generator=h14c-gen/v1, count=44)）
- valid_until 依据：valid_until.dependency == evidence[0].hash (.trae/documents/archive/anchors/branches/f16-human-viewpoint-livetest/spec.md)
- asserted_status 依据：H-14a status_raw.value; evidence .trae/documents/archive/anchors/branches/f16-human-viewpoint-livetest/spec.md:8
- status 依据：H-14a status_bucket_derived=closed -> closed (explicit table)
- generation 依据：body declaration: '- `generation`=1；`supersedes`=null；`causal_edges`=[]（不编造因果边）'; H-14c gen_documents.py build_claim generation=1/supersedes=null; no 2026-11-16 bump record
- claim_type 依据：H-14b documents[].claim_type='closure'
- authority 依据：H-14a authority_raw.value='human' -> kind='human', actor unchanged
- evidence 依据：current header refs revalidated against live bytes
- relations 依据：no individually curated relation; demo edges explicitly excluded

### f17-core-render-consistency

- source SHA-256: `sha256:0d382868e5737e3d03b9342f527bf50e49c1429b2f775c8886f4f132f333e000`
- body_hash: declared `sha256:0f0a4cadf20f64cfaa6291f8395089cb0750e4453f5475ee9314c25e6fe32869` / recomputed `sha256:0f0a4cadf20f64cfaa6291f8395089cb0750e4453f5475ee9314c25e6fe32869` / ok=True
- asserted_at: `2026-11-01T19:20:00+08:00`（依据：test_reports/f37/hsg/h14/c/gen_result_all.json#asserted_at (generator=h14c-gen/v1, count=44)）
- valid_until 依据：valid_until.dependency == evidence[0].hash (.trae/documents/archive/anchors/branches/f17-core-render-consistency/spec.md)
- asserted_status 依据：H-14a status_raw.value; evidence .trae/documents/archive/anchors/branches/f17-core-render-consistency/spec.md:8
- status 依据：H-14a status_bucket_derived=closed -> closed (explicit table)
- generation 依据：body declaration: '- `generation`=1；`supersedes`=null；`causal_edges`=[]（不编造因果边）'; H-14c gen_documents.py build_claim generation=1/supersedes=null; no 2026-11-16 bump record
- claim_type 依据：H-14b documents[].claim_type='closure'
- authority 依据：H-14a authority_raw.value='human+gn004' -> kind='human', actor unchanged
- evidence 依据：current header refs revalidated against live bytes
- relations 依据：no individually curated relation; demo edges explicitly excluded

### f18-delegation-area-presentation

- source SHA-256: `sha256:0139b660cf8148a2bd11d45ecef0d0defb8ddf1f0ea06145c5c0267696deb2fd`
- body_hash: declared `sha256:a7e54bc26e3856f501710a2b4d8ff022b191fe1b3bd9de9e3173b60944831128` / recomputed `sha256:a7e54bc26e3856f501710a2b4d8ff022b191fe1b3bd9de9e3173b60944831128` / ok=True
- asserted_at: `2026-11-01T19:20:00+08:00`（依据：test_reports/f37/hsg/h14/c/gen_result_all.json#asserted_at (generator=h14c-gen/v1, count=44)）
- valid_until 依据：valid_until.dependency == evidence[0].hash (.trae/documents/archive/anchors/branches/f18-delegation-area-presentation/spec.md)
- asserted_status 依据：H-14a status_raw.value; evidence .trae/documents/archive/anchors/branches/f18-delegation-area-presentation/spec.md:8
- status 依据：H-14a status_bucket_derived=closed -> closed (explicit table)
- generation 依据：body declaration: '- `generation`=1；`supersedes`=null；`causal_edges`=[]（不编造因果边）'; H-14c gen_documents.py build_claim generation=1/supersedes=null; no 2026-11-16 bump record
- claim_type 依据：H-14b documents[].claim_type='closure'
- authority 依据：H-14a authority_raw.value='human+gn004' -> kind='human', actor unchanged
- evidence 依据：current header refs revalidated against live bytes
- relations 依据：no individually curated relation; demo edges explicitly excluded

### f19-delegation-state-lifecycle

- source SHA-256: `sha256:d001426c7e2d1a16506ba5a84ca7c79850fc690445a82db704a77a505109303d`
- body_hash: declared `sha256:dc0a62624588275acd526fbafe3972c9d60ebe733e7bfa6a2f5988f11a1f954e` / recomputed `sha256:dc0a62624588275acd526fbafe3972c9d60ebe733e7bfa6a2f5988f11a1f954e` / ok=True
- asserted_at: `2026-11-01T19:20:00+08:00`（依据：test_reports/f37/hsg/h14/c/gen_result_all.json#asserted_at (generator=h14c-gen/v1, count=44)）
- valid_until 依据：valid_until.dependency == evidence[0].hash (.trae/documents/archive/anchors/branches/f19-delegation-state-lifecycle/spec.md)
- asserted_status 依据：H-14a status_raw.value; evidence .trae/documents/archive/anchors/branches/f19-delegation-state-lifecycle/spec.md:7
- status 依据：H-14a status_bucket_derived=closed -> closed (explicit table)
- generation 依据：body declaration: '- `generation`=1；`supersedes`=null；`causal_edges`=[]（不编造因果边）'; H-14c gen_documents.py build_claim generation=1/supersedes=null; no 2026-11-16 bump record
- claim_type 依据：H-14b documents[].claim_type='closure'
- authority 依据：H-14a authority_raw.value='human+gn004' -> kind='human', actor unchanged
- evidence 依据：current header refs revalidated against live bytes
- relations 依据：no individually curated relation; demo edges explicitly excluded

### f20-abort-and-subagent-tooling

- source SHA-256: `sha256:b29fcc0569926addb9d83cf46e8c207b1879bde545cb18bb2bb50a341269faed`
- body_hash: declared `sha256:e98e9c8fe1739b029ac6b8e0b7867672b7601dcfd4e74ae7a53a78ae386f7302` / recomputed `sha256:e98e9c8fe1739b029ac6b8e0b7867672b7601dcfd4e74ae7a53a78ae386f7302` / ok=True
- asserted_at: `2026-11-01T19:20:00+08:00`（依据：test_reports/f37/hsg/h14/c/gen_result_all.json#asserted_at (generator=h14c-gen/v1, count=44)）
- valid_until 依据：valid_until.dependency == evidence[0].hash (.trae/documents/archive/anchors/branches/f20-abort-and-subagent-tooling/spec.md)
- asserted_status 依据：H-14a status_raw.value; evidence .trae/documents/archive/anchors/branches/f20-abort-and-subagent-tooling/spec.md:7
- status 依据：H-14a status_bucket_derived=closed -> closed (explicit table)
- generation 依据：body declaration: '- `generation`=1；`supersedes`=null；`causal_edges`=[]（不编造因果边）'; H-14c gen_documents.py build_claim generation=1/supersedes=null; no 2026-11-16 bump record
- claim_type 依据：H-14b documents[].claim_type='closure'
- authority 依据：H-14a authority_raw.value='human' -> kind='human', actor unchanged
- evidence 依据：current header refs revalidated against live bytes
- relations 依据：no individually curated relation; demo edges explicitly excluded

### f21-ide-workbench

- source SHA-256: `sha256:a38fdc1010b5c081ab5bf42f3e966d18643db611d487e173af5e0e9ba9af7758`
- body_hash: declared `sha256:f3c74f187536845b29c71745ba696cdf6a83e3d8f681d741bea358fc2f94b76a` / recomputed `sha256:f3c74f187536845b29c71745ba696cdf6a83e3d8f681d741bea358fc2f94b76a` / ok=True
- asserted_at: `2026-11-01T19:20:00+08:00`（依据：test_reports/f37/hsg/h14/c/gen_result_all.json#asserted_at (generator=h14c-gen/v1, count=44)）
- valid_until 依据：valid_until.dependency == evidence[0].hash (.trae/documents/archive/anchors/branches/f21-ide-workbench/spec.md)
- asserted_status 依据：H-14a status_raw.value; evidence .trae/documents/archive/anchors/branches/f21-ide-workbench/spec.md:8
- status 依据：H-14a status_bucket_derived=closed -> closed (explicit table)
- generation 依据：body declaration: '- `generation`=1；`supersedes`=null；`causal_edges`=[]（不编造因果边）'; H-14c gen_documents.py build_claim generation=1/supersedes=null; no 2026-11-16 bump record
- claim_type 依据：H-14b documents[].claim_type='closure'
- authority 依据：H-14a authority_raw.value='human' -> kind='human', actor unchanged
- evidence 依据：current header refs revalidated against live bytes
- relations 依据：no individually curated relation; demo edges explicitly excluded

### f22-cross-branch-coordination

- source SHA-256: `sha256:f9436738a1b5b179bb42cdf0d7de0754128a51df18666af955f113258e6fb45e`
- body_hash: declared `sha256:b212a1f754adc66dcb191b9d4abc66becc954f72fd247c970ab1905f77723516` / recomputed `sha256:b212a1f754adc66dcb191b9d4abc66becc954f72fd247c970ab1905f77723516` / ok=True
- asserted_at: `2026-11-01T19:20:00+08:00`（依据：test_reports/f37/hsg/h14/c/gen_result_all.json#asserted_at (generator=h14c-gen/v1, count=44)）
- valid_until 依据：valid_until.dependency == evidence[0].hash (.trae/documents/archive/anchors/branches/f22-cross-branch-coordination/spec.md)
- asserted_status 依据：H-14a status_raw.value; evidence .trae/documents/archive/anchors/branches/f22-cross-branch-coordination/spec.md:8
- status 依据：H-14a status_bucket_derived=closed -> closed (explicit table)
- generation 依据：body declaration: '- `generation`=1；`supersedes`=null；`causal_edges`=[]（不编造因果边）'; H-14c gen_documents.py build_claim generation=1/supersedes=null; no 2026-11-16 bump record
- claim_type 依据：H-14b documents[].claim_type='closure'
- authority 依据：H-14a authority_raw.value='human' -> kind='human', actor unchanged
- evidence 依据：current header refs revalidated against live bytes
- relations 依据：no individually curated relation; demo edges explicitly excluded

### f23-ac-paradigm-migration

- source SHA-256: `sha256:997e3e84da5ee54638d97e791fe1ccb16a9e1d6a42254608851cf29853619b7e`
- body_hash: declared `sha256:d2ba9cd2fef46f64a8fc4b049ed6b4b523b5e442704792a3bb2ff645acb4df07` / recomputed `sha256:d2ba9cd2fef46f64a8fc4b049ed6b4b523b5e442704792a3bb2ff645acb4df07` / ok=True
- asserted_at: `2026-11-01T19:20:00+08:00`（依据：test_reports/f37/hsg/h14/c/gen_result_all.json#asserted_at (generator=h14c-gen/v1, count=44)）
- valid_until 依据：valid_until.dependency == evidence[0].hash (.trae/specs/f23-ac-paradigm-migration/spec.md)
- asserted_status 依据：H-14a status_raw.value; evidence .trae/specs/f23-ac-paradigm-migration/spec.md:189
- status 依据：H-14a status_bucket_derived=closed -> closed (explicit table)
- generation 依据：body declaration: '- `generation`=1；`supersedes`=null；`causal_edges`=[]（不编造因果边）'; H-14c gen_documents.py build_claim generation=1/supersedes=null; no 2026-11-16 bump record
- claim_type 依据：H-14b documents[].claim_type='closure'
- authority 依据：H-14a authority_raw.value='human+gn004' -> kind='human', actor unchanged
- evidence 依据：current header refs revalidated against live bytes
- relations 依据：no individually curated relation; demo edges explicitly excluded

### f24-beta-final-freeze

- source SHA-256: `sha256:072332b4900cd534314f336231bbc8d1d2d2761ee77c6fe061c66952cd200237`
- body_hash: declared `sha256:7dd04ae63e40643268ac23afc6a80c26566e7287a384b7f470e120c7fcfc67a4` / recomputed `sha256:7dd04ae63e40643268ac23afc6a80c26566e7287a384b7f470e120c7fcfc67a4` / ok=True
- asserted_at: `2026-11-01T19:20:00+08:00`（依据：test_reports/f37/hsg/h14/c/gen_result_all.json#asserted_at (generator=h14c-gen/v1, count=44)）
- valid_until 依据：valid_until.dependency == evidence[0].hash (.trae/specs/f24-beta-final-freeze/spec.md)
- asserted_status 依据：H-14a status_raw.value; evidence .trae/specs/f24-beta-final-freeze/spec.md:3
- status 依据：H-14a status_bucket_derived=not-started -> unverified (explicit table)
- generation 依据：body declaration: '- `generation`=1；`supersedes`=null；`causal_edges`=[]（不编造因果边）'; H-14c gen_documents.py build_claim generation=1/supersedes=null; no 2026-11-16 bump record
- claim_type 依据：H-14b documents[].claim_type='evidence'
- authority 依据：H-14a authority_raw.value='human' -> kind='human', actor unchanged
- evidence 依据：current header refs revalidated against live bytes
- relations 依据：no individually curated relation; demo edges explicitly excluded

### f24-dual-channel-suite

- source SHA-256: `sha256:b4cf302c4a34d0f139b603c5baca29b9477b72f4f9493d3f375d619feb968cf9`
- body_hash: declared `sha256:dd9f11abb2d90ed53ad3319d69da9e299955f3c19bb23735f117c3bd794c396e` / recomputed `sha256:dd9f11abb2d90ed53ad3319d69da9e299955f3c19bb23735f117c3bd794c396e` / ok=True
- asserted_at: `2026-11-01T19:20:00+08:00`（依据：test_reports/f37/hsg/h14/c/gen_result_all.json#asserted_at (generator=h14c-gen/v1, count=44)）
- valid_until 依据：valid_until.dependency == evidence[0].hash (.trae/specs/f24-dual-channel-suite/spec.md)
- asserted_status 依据：H-14a status_raw.value; evidence .trae/specs/f24-dual-channel-suite/spec.md:248
- status 依据：H-14a status_bucket_derived=closed -> closed (explicit table)
- generation 依据：body declaration: '- `generation`=1；`supersedes`=null；`causal_edges`=[]（不编造因果边）'; H-14c gen_documents.py build_claim generation=1/supersedes=null; no 2026-11-16 bump record
- claim_type 依据：H-14b documents[].claim_type='closure'
- authority 依据：H-14a authority_raw.value='human+gn004' -> kind='human', actor unchanged
- evidence 依据：current header refs revalidated against live bytes
- relations 依据：no individually curated relation; demo edges explicitly excluded

### f25-eureka-planning-system

- source SHA-256: `sha256:160f81f21c8d260e640c69713aaf99d1ec2390db06a2474a54aff6754b09b45b`
- body_hash: declared `sha256:61222bf10970e67dcf446ba54b2d5f8fb3c9f75fcb274b07770c1347df82a1da` / recomputed `sha256:61222bf10970e67dcf446ba54b2d5f8fb3c9f75fcb274b07770c1347df82a1da` / ok=True
- asserted_at: `2026-11-01T19:20:00+08:00`（依据：test_reports/f37/hsg/h14/c/gen_result_all.json#asserted_at (generator=h14c-gen/v1, count=44)）
- valid_until 依据：valid_until.dependency == evidence[0].hash (.trae/specs/f25-eureka-planning-system/spec.md)
- asserted_status 依据：H-14a status_raw.value; evidence .trae/specs/f25-eureka-planning-system/spec.md:202
- status 依据：H-14a status_bucket_derived=open -> declared (explicit table)
- generation 依据：body declaration: '- `generation`=1；`supersedes`=null；`causal_edges`=[]（不编造因果边）'; H-14c gen_documents.py build_claim generation=1/supersedes=null; no 2026-11-16 bump record
- claim_type 依据：H-14b documents[].claim_type='evidence'
- authority 依据：H-14a authority_raw.value='gn004' -> kind='gn004', actor unchanged
- evidence 依据：current header refs revalidated against live bytes
- relations 依据：no individually curated relation; demo edges explicitly excluded

### f26-mode-switch-system

- source SHA-256: `sha256:70d4368e56310492504ae4ab668f7d13e212d877bc426b12a51378fa72245090`
- body_hash: declared `sha256:128132285fb401e2797e2891a236be1dd6101f54baed8a7a0bede403213e6918` / recomputed `sha256:128132285fb401e2797e2891a236be1dd6101f54baed8a7a0bede403213e6918` / ok=True
- asserted_at: `2026-11-01T19:20:00+08:00`（依据：test_reports/f37/hsg/h14/c/gen_result_all.json#asserted_at (generator=h14c-gen/v1, count=44)）
- valid_until 依据：valid_until.dependency == evidence[0].hash (.trae/specs/f26-mode-switch-system/spec.md)
- asserted_status 依据：H-14a status_raw.value; evidence .trae/specs/f26-mode-switch-system/spec.md:216
- status 依据：H-14a status_bucket_derived=open -> declared (explicit table)
- generation 依据：body declaration: '- `generation`=1；`supersedes`=null；`causal_edges`=[]（不编造因果边）'; H-14c gen_documents.py build_claim generation=1/supersedes=null; no 2026-11-16 bump record
- claim_type 依据：H-14b documents[].claim_type='evidence'
- authority 依据：H-14a authority_raw.value='gn004' -> kind='gn004', actor unchanged
- evidence 依据：current header refs revalidated against live bytes
- relations 依据：no individually curated relation; demo edges explicitly excluded

### f27-agent-cluster-tree

- source SHA-256: `sha256:a921ba064d94811042d51d63fb3c98006471e25bf44526ffd3d71c874bc6f920`
- body_hash: declared `sha256:525c1ee84c2dc3f2b95a61dee79083fc02147df836f46aa8fa6285fca5dcdfaf` / recomputed `sha256:525c1ee84c2dc3f2b95a61dee79083fc02147df836f46aa8fa6285fca5dcdfaf` / ok=True
- asserted_at: `2026-11-01T19:20:00+08:00`（依据：test_reports/f37/hsg/h14/c/gen_result_all.json#asserted_at (generator=h14c-gen/v1, count=44)）
- valid_until 依据：valid_until.dependency == evidence[0].hash (.trae/specs/f27-agent-cluster-tree/spec.md)
- asserted_status 依据：H-14a status_raw.value; evidence .trae/specs/f27-agent-cluster-tree/spec.md:145
- status 依据：H-14a status_bucket_derived=open -> declared (explicit table)
- generation 依据：body declaration: '- `generation`=1；`supersedes`=null；`causal_edges`=[]（不编造因果边）'; H-14c gen_documents.py build_claim generation=1/supersedes=null; no 2026-11-16 bump record; current header gen4 has no bump record -> rejected as demo artifact
- claim_type 依据：H-14b documents[].claim_type='evidence'
- authority 依据：H-14a authority_raw.value='gn004' -> kind='gn004', actor unchanged
- evidence 依据：current header refs revalidated against live bytes
- relations 依据：no individually curated relation; demo edges explicitly excluded

### f28-capability-fusion

- source SHA-256: `sha256:dfdfda84f1bbc50256cc39a66f09ed292f96ada1970da318f9e049c75c54ebd9`
- body_hash: declared `sha256:75f3ad8d1e78a09832b42d305f60cde4e14839dea0fce8ac47b56b4e921ac504` / recomputed `sha256:75f3ad8d1e78a09832b42d305f60cde4e14839dea0fce8ac47b56b4e921ac504` / ok=True
- asserted_at: `2026-11-01T19:20:00+08:00`（依据：test_reports/f37/hsg/h14/c/gen_result_all.json#asserted_at (generator=h14c-gen/v1, count=44)）
- valid_until 依据：valid_until.dependency == evidence[0].hash (.trae/specs/f28-capability-fusion/spec.md)
- asserted_status 依据：H-14a status_raw.value; evidence .trae/specs/f28-capability-fusion/spec.md:187
- status 依据：H-14a status_bucket_derived=open -> declared (explicit table)
- generation 依据：body declaration: '- `generation`=1；`supersedes`=null；`causal_edges`=[]（不编造因果边）'; H-14c gen_documents.py build_claim generation=1/supersedes=null; no 2026-11-16 bump record
- claim_type 依据：H-14b documents[].claim_type='evidence'
- authority 依据：H-14a authority_raw.value='gn004' -> kind='gn004', actor unchanged
- evidence 依据：current header refs revalidated against live bytes
- relations 依据：no individually curated relation; demo edges explicitly excluded

### f29-runtime-config

- source SHA-256: `sha256:aec45f9d62cf9d7f1d5789e55500eb54c673a17d2650a7776cf17dfd30446680`
- body_hash: declared `sha256:473dbab90012098c8af01464e8d81a237b6bdc0035f714c93f01c73d3669e375` / recomputed `sha256:473dbab90012098c8af01464e8d81a237b6bdc0035f714c93f01c73d3669e375` / ok=True
- asserted_at: `2026-11-01T19:20:00+08:00`（依据：test_reports/f37/hsg/h14/c/gen_result_all.json#asserted_at (generator=h14c-gen/v1, count=44)）
- valid_until 依据：valid_until.dependency == evidence[0].hash (.trae/specs/f29-runtime-config/spec.md)
- asserted_status 依据：H-14a status_raw.value; evidence .trae/specs/f29-runtime-config/spec.md:209
- status 依据：H-14a status_bucket_derived=open -> declared (explicit table)
- generation 依据：body declaration: '- `generation`=1；`supersedes`=null；`causal_edges`=[]（不编造因果边）'; H-14c gen_documents.py build_claim generation=1/supersedes=null; no 2026-11-16 bump record
- claim_type 依据：H-14b documents[].claim_type='evidence'
- authority 依据：H-14a authority_raw.value='gn004' -> kind='gn004', actor unchanged
- evidence 依据：current header refs revalidated against live bytes
- relations 依据：no individually curated relation; demo edges explicitly excluded

### f30-brand-presentation

- source SHA-256: `sha256:f4129e3537dd015b6f145597763395d8e46a435df23c5d8d10713af336a720c9`
- body_hash: declared `sha256:83fe10ce910c0a34a962fbd456d07e4dcfc99dd7231e3c986c8bc43026dce3a9` / recomputed `sha256:83fe10ce910c0a34a962fbd456d07e4dcfc99dd7231e3c986c8bc43026dce3a9` / ok=True
- asserted_at: `2026-11-01T19:20:00+08:00`（依据：test_reports/f37/hsg/h14/c/gen_result_all.json#asserted_at (generator=h14c-gen/v1, count=44)）
- valid_until 依据：valid_until.dependency == evidence[0].hash (.trae/specs/f30-brand-presentation/note.md)
- asserted_status 依据：H-14a status_raw.value; evidence .trae/specs/f30-brand-presentation/note.md:32
- status 依据：H-14a status_bucket_derived=closed -> closed (explicit table)
- generation 依据：body declaration: '- `generation`=1；`supersedes`=null；`causal_edges`=[]（不编造因果边）'; H-14c gen_documents.py build_claim generation=1/supersedes=null; no 2026-11-16 bump record
- claim_type 依据：H-14b documents[].claim_type='closure'
- authority 依据：H-14a authority_raw.value='human' -> kind='human', actor unchanged
- evidence 依据：current header refs revalidated against live bytes
- relations 依据：no individually curated relation; demo edges explicitly excluded

### f31-architecture-audit

- source SHA-256: `sha256:307665ed2eb46d548c7c7415374437546b1386725d92f8ea73758d8bc5ebc5ac`
- body_hash: declared `sha256:978ab205f1a30ed951bc551f9c374e6bb82ff310ead9479b269b5152cb0f7206` / recomputed `sha256:978ab205f1a30ed951bc551f9c374e6bb82ff310ead9479b269b5152cb0f7206` / ok=True
- asserted_at: `2026-11-01T19:20:00+08:00`（依据：test_reports/f37/hsg/h14/c/gen_result_all.json#asserted_at (generator=h14c-gen/v1, count=44)）
- valid_until 依据：valid_until.dependency == evidence[0].hash (.trae/specs/f31-architecture-audit/note.md); f31 note.md = current source hash, owner unconfirmed
- asserted_status 依据：H-14a status_raw.value; evidence .trae/specs/f31-architecture-audit/note.md:47
- status 依据：H-14a status_bucket_derived=closed -> closed (explicit table)
- generation 依据：body declaration: '- `generation`=1；`supersedes`=null；`causal_edges`=[]（不编造因果边）'; H-14c gen_documents.py build_claim generation=1/supersedes=null; no 2026-11-16 bump record
- claim_type 依据：H-14b documents[].claim_type='closure'
- authority 依据：H-14a authority_raw.value='human+gn004' -> kind='human', actor unchanged
- evidence 依据：current header refs revalidated against live bytes; f31 note.md stale digest corrected to current source (owner unconfirmed)
- relations 依据：no individually curated relation; demo edges explicitly excluded
- 证据漂移：`[{"ref": ".trae/specs/f31-architecture-audit/note.md", "declared": "sha256:4c58c8e56090c4bf45e3aed7e294d4ec87a3afb6f917d4633ed9558a6d7b930a", "current": "sha256:62c3b9a125c6a6134a38ea2157264d5710de48cc3b57b7383c99effdcc8fcb07"}]`
- owner 确认：**未确认**（f31 证据 hash 按当前源修正，待 owner 复核）

### f32-guidance-reconciliation

- source SHA-256: `sha256:93995e140cba70531335f8271eb47cff00de8ae269c49f85319f715a09ceea0c`
- body_hash: declared `sha256:3e959abcf2275d6491fd86c613943f96e6569040ea4a640ce034fd6d26f0de84` / recomputed `sha256:3e959abcf2275d6491fd86c613943f96e6569040ea4a640ce034fd6d26f0de84` / ok=True
- asserted_at: `2026-11-01T19:20:00+08:00`（依据：test_reports/f37/hsg/h14/c/gen_result_all.json#asserted_at (generator=h14c-gen/v1, count=44)）
- valid_until 依据：valid_until.dependency == evidence[0].hash (.trae/specs/f32-guidance-reconciliation/spec.md)
- asserted_status 依据：H-14a status_raw.value; evidence .trae/specs/f32-guidance-reconciliation/spec.md:186
- status 依据：H-14a status_bucket_derived=closed -> closed (explicit table)
- generation 依据：body declaration: '- `generation`=1；`supersedes`=null；`causal_edges`=[]（不编造因果边）'; H-14c gen_documents.py build_claim generation=1/supersedes=null; no 2026-11-16 bump record
- claim_type 依据：H-14b documents[].claim_type='closure'
- authority 依据：H-14a authority_raw.value='human+gn004' -> kind='human', actor unchanged
- evidence 依据：current header refs revalidated against live bytes
- relations 依据：no individually curated relation; demo edges explicitly excluded

### f33-cherry-skill-harvest

- source SHA-256: `sha256:07a0935bdab79914a09d797b20b0007fbfe032afc0887a2ea7d69976532e46f9`
- body_hash: declared `sha256:3f8083c3f82362edd31386b2b00436119a3e00264d4ba7ed54a62582e195af1f` / recomputed `sha256:3f8083c3f82362edd31386b2b00436119a3e00264d4ba7ed54a62582e195af1f` / ok=True
- asserted_at: `2026-11-01T19:20:00+08:00`（依据：test_reports/f37/hsg/h14/c/gen_result_all.json#asserted_at (generator=h14c-gen/v1, count=44)）
- valid_until 依据：valid_until.dependency == evidence[0].hash (.trae/specs/f33-cherry-skill-harvest/tasks.md)
- asserted_status 依据：H-14a status_raw.value; evidence .trae/specs/f33-cherry-skill-harvest/tasks.md:15
- status 依据：H-14a status_bucket_derived=closed -> closed (explicit table)
- generation 依据：body declaration: '- `generation`=1；`supersedes`=null；`causal_edges`=[]（不编造因果边）'; H-14c gen_documents.py build_claim generation=1/supersedes=null; no 2026-11-16 bump record
- claim_type 依据：H-14b documents[].claim_type='closure'
- authority 依据：H-14a authority_raw.value='human+gn004' -> kind='human', actor unchanged
- evidence 依据：current header refs revalidated against live bytes
- relations 依据：no individually curated relation; demo edges explicitly excluded

### f34-subagent-hang-guard

- source SHA-256: `sha256:58abe2aa6a1c89a473462ee258549bf1ab0ecb0186bd5c2642fb8eae445edc45`
- body_hash: declared `sha256:ab591e82fe0c32dcfd6cad7018f7eb70aca7f476596862ff90977b26171aa418` / recomputed `sha256:ab591e82fe0c32dcfd6cad7018f7eb70aca7f476596862ff90977b26171aa418` / ok=True
- asserted_at: `2026-11-01T19:20:00+08:00`（依据：test_reports/f37/hsg/h14/c/gen_result_all.json#asserted_at (generator=h14c-gen/v1, count=44)）
- valid_until 依据：valid_until.dependency == evidence[0].hash (.trae/specs/f34-subagent-hang-guard/checklist.md)
- asserted_status 依据：H-14a status_raw.value; evidence .trae/specs/f34-subagent-hang-guard/checklist.md:37
- status 依据：H-14a status_bucket_derived=open -> declared (explicit table)
- generation 依据：body declaration: '- `generation`=1；`supersedes`=null；`causal_edges`=[]（不编造因果边）'; H-14c gen_documents.py build_claim generation=1/supersedes=null; no 2026-11-16 bump record
- claim_type 依据：H-14b documents[].claim_type='evidence'
- authority 依据：H-14a authority_raw.value='human+gn004' -> kind='human', actor unchanged
- evidence 依据：current header refs revalidated against live bytes
- relations 依据：no individually curated relation; demo edges explicitly excluded

### f35-ux-soundscape

- source SHA-256: `sha256:4eb3854ec13a451d3c0f7d3e0983ae02ee9d6a4dbb315296e2d8767fcea71d98`
- body_hash: declared `sha256:6f88dcf3700dcff8da7523a4e000f8519940d25665d54fb1d3ac4c4be5d2c3d6` / recomputed `sha256:6f88dcf3700dcff8da7523a4e000f8519940d25665d54fb1d3ac4c4be5d2c3d6` / ok=True
- asserted_at: `2026-11-01T19:20:00+08:00`（依据：test_reports/f37/hsg/h14/c/gen_result_all.json#asserted_at (generator=h14c-gen/v1, count=44)）
- valid_until 依据：valid_until.dependency == evidence[0].hash (.trae/specs/f35-ux-soundscape/note.md)
- asserted_status 依据：H-14a status_raw.value; evidence .trae/specs/f35-ux-soundscape/note.md:5
- status 依据：H-14a status_bucket_derived=open -> declared (explicit table)
- generation 依据：body declaration: '- `generation`=1；`supersedes`=null；`causal_edges`=[]（不编造因果边）'; H-14c gen_documents.py build_claim generation=1/supersedes=null; no 2026-11-16 bump record
- claim_type 依据：H-14b documents[].claim_type='evidence'
- authority 依据：H-14a authority_raw.value='none' -> kind='none', actor unchanged
- evidence 依据：current header refs revalidated against live bytes
- relations 依据：no individually curated relation; demo edges explicitly excluded

### f36-kernel-independence

- source SHA-256: `sha256:8f3471fab594a5d980eea69083a9604043462c48d7bb4483cebe973d7262b754`
- body_hash: declared `sha256:15f3dbc93b3f3e25ebdd8c2c50ff893282f3212cfd83ab36cef815ecfe75c8af` / recomputed `sha256:15f3dbc93b3f3e25ebdd8c2c50ff893282f3212cfd83ab36cef815ecfe75c8af` / ok=True
- asserted_at: `2026-11-01T19:20:00+08:00`（依据：test_reports/f37/hsg/h14/c/gen_result_all.json#asserted_at (generator=h14c-gen/v1, count=44)）
- valid_until 依据：valid_until.dependency == evidence[0].hash (.trae/specs/f36-kernel-independence/spec.md)
- asserted_status 依据：H-14a status_raw.value; evidence .trae/specs/f36-kernel-independence/spec.md:7
- status 依据：H-14a status_bucket_derived=open -> declared (explicit table)
- generation 依据：body declaration: '- `generation`=1；`supersedes`=null；`causal_edges`=[]（不编造因果边）'; H-14c gen_documents.py build_claim generation=1/supersedes=null; no 2026-11-16 bump record
- claim_type 依据：H-14b documents[].claim_type='evidence'
- authority 依据：H-14a authority_raw.value='human+gn004' -> kind='human', actor unchanged
- evidence 依据：current header refs revalidated against live bytes
- relations 依据：no individually curated relation; demo edges explicitly excluded

### f37-b7-reconcile-overhaul

- source SHA-256: `sha256:a187846e6812a9a666162de04ae7232846b05e23843fea7d992b431950c43190`
- body_hash: declared `sha256:32bad5cd7bf7dea8a1d4470d0b586160908e8355264a90849a5c85379705be65` / recomputed `sha256:32bad5cd7bf7dea8a1d4470d0b586160908e8355264a90849a5c85379705be65` / ok=True
- asserted_at: `2026-11-01T19:20:00+08:00`（依据：test_reports/f37/hsg/h14/c/gen_result_all.json#asserted_at (generator=h14c-gen/v1, count=44)）
- valid_until 依据：valid_until.dependency == evidence[0].hash (.trae/specs/f37-b7-reconcile-overhaul/spec.md)
- asserted_status 依据：H-14a status_raw.value; evidence .trae/specs/f37-b7-reconcile-overhaul/spec.md:5
- status 依据：H-14a status_bucket_derived=open -> declared (explicit table)
- generation 依据：body declaration: '- `generation`=1；`supersedes`=null；`causal_edges`=[]（不编造因果边）'; H-14c gen_documents.py build_claim generation=1/supersedes=null; no 2026-11-16 bump record; body relation_note says f37-b7 / f37-homura are predecessor/active and explicitly '并列抄录，不裁定生效关系' -> not encoded as supersedes, no inferred predecessor edge
- claim_type 依据：H-14b documents[].claim_type='evidence'
- authority 依据：H-14a authority_raw.value='human+gn004' -> kind='human', actor unchanged
- evidence 依据：current header refs revalidated against live bytes
- relations 依据：no individually curated relation; demo edges explicitly excluded

### f37-homura-s-gun

- source SHA-256: `sha256:bf2d4e790ac2854c2a4dbef877b4b87bf8a482552b853bd4d6d88787496a2141`
- body_hash: declared `sha256:7737e6733d489551623f53a238f8ec2eaecc713abd9cdec3a78d66c0aeec6fc3` / recomputed `sha256:7737e6733d489551623f53a238f8ec2eaecc713abd9cdec3a78d66c0aeec6fc3` / ok=True
- asserted_at: `2026-11-01T19:20:00+08:00`（依据：test_reports/f37/hsg/h14/c/gen_result_all.json#asserted_at (generator=h14c-gen/v1, count=44)）
- valid_until 依据：valid_until.dependency == evidence[0].hash (.trae/specs/f37-homura-s-gun/spec.md)
- asserted_status 依据：H-14a status_raw.value; evidence .trae/specs/f37-homura-s-gun/spec.md:3
- status 依据：H-14a status_bucket_derived=open -> declared (explicit table)
- generation 依据：body declaration: '- `generation`=1；`supersedes`=null；`causal_edges`=[]（不编造因果边）'; H-14c gen_documents.py build_claim generation=1/supersedes=null; no 2026-11-16 bump record; current header gen4 has no bump record -> rejected as demo artifact; body relation_note says f37-b7 / f37-homura are predecessor/active and explicitly '并列抄录，不裁定生效关系' -> not encoded as supersedes, no inferred predecessor edge
- claim_type 依据：H-14b documents[].claim_type='evidence'
- authority 依据：H-14a authority_raw.value='human+gn004' -> kind='human', actor unchanged
- evidence 依据：current header refs revalidated against live bytes
- relations 依据：no individually curated relation; demo edges explicitly excluded

### f7-watcher-optimization

- source SHA-256: `sha256:aebc4980fe5107d43a7d2dd7aed459f8ef3632d0a7877dc2d68399510bd222c3`
- body_hash: declared `sha256:d913e0998679b5ac3f0494ca7ac279da7e36e2036fd26413f993feadc24090ca` / recomputed `sha256:d913e0998679b5ac3f0494ca7ac279da7e36e2036fd26413f993feadc24090ca` / ok=True
- asserted_at: `2026-11-01T19:20:00+08:00`（依据：test_reports/f37/hsg/h14/c/gen_result_all.json#asserted_at (generator=h14c-gen/v1, count=44)）
- valid_until 依据：valid_until.dependency == evidence[0].hash (.trae/specs/f7-watcher-optimization/spec.md)
- asserted_status 依据：H-14a status_raw.value; evidence .trae/specs/f7-watcher-optimization/spec.md:126
- status 依据：H-14a status_bucket_derived=closed -> closed (explicit table)
- generation 依据：body declaration: '- `generation`=1；`supersedes`=null；`causal_edges`=[]（不编造因果边）'; H-14c gen_documents.py build_claim generation=1/supersedes=null; no 2026-11-16 bump record
- claim_type 依据：H-14b documents[].claim_type='closure'
- authority 依据：H-14a authority_raw.value='human' -> kind='human', actor unchanged
- evidence 依据：current header refs revalidated against live bytes
- relations 依据：no individually curated relation; demo edges explicitly excluded

### f8-delegation-presentation

- source SHA-256: `sha256:d55e2ed13988336e5c36b2892ed8386afee83075929b91d9e5cf6fdbfe9230cc`
- body_hash: declared `sha256:79639bf80337f68dcec1c4ea34b8befbae0044007205991b6598be47eaeb2891` / recomputed `sha256:79639bf80337f68dcec1c4ea34b8befbae0044007205991b6598be47eaeb2891` / ok=True
- asserted_at: `2026-11-01T19:20:00+08:00`（依据：test_reports/f37/hsg/h14/c/gen_result_all.json#asserted_at (generator=h14c-gen/v1, count=44)）
- valid_until 依据：valid_until.dependency == evidence[0].hash (.trae/specs/f8-delegation-presentation/spec.md)
- asserted_status 依据：H-14a status_raw.value; evidence .trae/specs/f8-delegation-presentation/spec.md:90
- status 依据：H-14a status_bucket_derived=closed -> closed (explicit table)
- generation 依据：body declaration: '- `generation`=1；`supersedes`=null；`causal_edges`=[]（不编造因果边）'; H-14c gen_documents.py build_claim generation=1/supersedes=null; no 2026-11-16 bump record
- claim_type 依据：H-14b documents[].claim_type='closure'
- authority 依据：H-14a authority_raw.value='gn004' -> kind='gn004', actor unchanged
- evidence 依据：current header refs revalidated against live bytes
- relations 依据：no individually curated relation; demo edges explicitly excluded

### f9-blackbox

- source SHA-256: `sha256:ef7cc78ab1e9b3eb259c8bbbd2f19e443060afdd01ff0cf9d6e487ca1b07b353`
- body_hash: declared `sha256:995b2327aff67e42db0f232608d61ceaffbadf9adbbb9067e9fd416a38f3d0c2` / recomputed `sha256:995b2327aff67e42db0f232608d61ceaffbadf9adbbb9067e9fd416a38f3d0c2` / ok=True
- asserted_at: `2026-11-01T19:20:00+08:00`（依据：test_reports/f37/hsg/h14/c/gen_result_all.json#asserted_at (generator=h14c-gen/v1, count=44)）
- valid_until 依据：valid_until.dependency == evidence[0].hash (.trae/specs/f9-blackbox/spec.md)
- asserted_status 依据：H-14a status_raw.value; evidence .trae/specs/f9-blackbox/spec.md:4
- status 依据：H-14a status_bucket_derived=closed -> closed (explicit table)
- generation 依据：body declaration: '- `generation`=1；`supersedes`=null；`causal_edges`=[]（不编造因果边）'; H-14c gen_documents.py build_claim generation=1/supersedes=null; no 2026-11-16 bump record
- claim_type 依据：H-14b documents[].claim_type='closure'
- authority 依据：H-14a authority_raw.value='human+gn004' -> kind='human', actor unchanged
- evidence 依据：current header refs revalidated against live bytes
- relations 依据：no individually curated relation; demo edges explicitly excluded

### popper-sword

- source SHA-256: `sha256:54fd8cf6405af3584117e8f83ecdc88ffa339e99f7401cff986f6d4f33196b68`
- body_hash: declared `sha256:97c19e81e8f222c49b81564a4952a2ddd438090dce73016beb5a69bef49d28cf` / recomputed `sha256:97c19e81e8f222c49b81564a4952a2ddd438090dce73016beb5a69bef49d28cf` / ok=True
- asserted_at: `2026-11-01T19:20:00+08:00`（依据：test_reports/f37/hsg/h14/c/gen_result_all.json#asserted_at (generator=h14c-gen/v1, count=44)）
- valid_until 依据：valid_until.dependency == evidence[0].hash (.trae/specs/popper-sword/spec.md)
- asserted_status 依据：H-14a status_raw.value; evidence .trae/specs/popper-sword/spec.md:12
- status 依据：H-14a status_bucket_derived=partial -> declared (explicit table)
- generation 依据：body declaration: '- `generation`=1；`supersedes`=null；`causal_edges`=[]（不编造因果边）'; H-14c gen_documents.py build_claim generation=1/supersedes=null; no 2026-11-16 bump record
- claim_type 依据：H-14b documents[].claim_type='closure'
- authority 依据：H-14a authority_raw.value='gn004' -> kind='gn004', actor unchanged
- evidence 依据：current header refs revalidated against live bytes
- relations 依据：no individually curated relation; demo edges explicitly excluded

### s0-preparation

- source SHA-256: `sha256:96cab008c6c1a8c642270f2066549a40db9da9e2c1866af4ce9f27f2aebf05b2`
- body_hash: declared `sha256:df3b6d30926b3599dff0c4650bd3822a405de86e19538e820429283c9302ab9b` / recomputed `sha256:df3b6d30926b3599dff0c4650bd3822a405de86e19538e820429283c9302ab9b` / ok=True
- asserted_at: `2026-11-01T19:20:00+08:00`（依据：test_reports/f37/hsg/h14/c/gen_result_all.json#asserted_at (generator=h14c-gen/v1, count=44)）
- valid_until 依据：valid_until.dependency == evidence[0].hash (.trae/specs/s0-preparation/spec.md)
- asserted_status 依据：H-14a status_raw.value; evidence .trae/specs/s0-preparation/spec.md:5
- status 依据：H-14a status_bucket_derived=closed -> closed (explicit table)
- generation 依据：body declaration: '- `generation`=1；`supersedes`=null；`causal_edges`=[]（不编造因果边）'; H-14c gen_documents.py build_claim generation=1/supersedes=null; no 2026-11-16 bump record
- claim_type 依据：H-14b documents[].claim_type='closure'
- authority 依据：H-14a authority_raw.value='human+gn004' -> kind='human', actor unchanged
- evidence 依据：current header refs revalidated against live bytes
- relations 依据：no individually curated relation; demo edges explicitly excluded

### s1-activation

- source SHA-256: `sha256:c4dd5c4e6476d1ba6de19b6bb4ec88880c01b774509c644f30581b8c193b055d`
- body_hash: declared `sha256:4bdd33c96a5de7eefcd3180d46efb138bf664a3aead4b5774b28983a4e38c089` / recomputed `sha256:4bdd33c96a5de7eefcd3180d46efb138bf664a3aead4b5774b28983a4e38c089` / ok=True
- asserted_at: `2026-11-01T19:20:00+08:00`（依据：test_reports/f37/hsg/h14/c/gen_result_all.json#asserted_at (generator=h14c-gen/v1, count=44)）
- valid_until 依据：valid_until.dependency == evidence[0].hash (.trae/specs/s1-activation/spec.md)
- asserted_status 依据：H-14a status_raw.value; evidence .trae/specs/s1-activation/spec.md:16
- status 依据：H-14a status_bucket_derived=closed -> closed (explicit table)
- generation 依据：body declaration: '- `generation`=1；`supersedes`=null；`causal_edges`=[]（不编造因果边）'; H-14c gen_documents.py build_claim generation=1/supersedes=null; no 2026-11-16 bump record
- claim_type 依据：H-14b documents[].claim_type='closure'
- authority 依据：H-14a authority_raw.value='human+gn004' -> kind='human', actor unchanged
- evidence 依据：current header refs revalidated against live bytes
- relations 依据：no individually curated relation; demo edges explicitly excluded

### s2-b-delegation

- source SHA-256: `sha256:bee79b9d7c0f2089e10118c8c832cb5fc9844909301d1288192de0b708fa7d93`
- body_hash: declared `sha256:d9dead8c80056be8e03fa6c3adf715cc09c2744fe66d42ac0643e690d11c6b05` / recomputed `sha256:d9dead8c80056be8e03fa6c3adf715cc09c2744fe66d42ac0643e690d11c6b05` / ok=True
- asserted_at: `2026-11-01T19:20:00+08:00`（依据：test_reports/f37/hsg/h14/c/gen_result_all.json#asserted_at (generator=h14c-gen/v1, count=44)）
- valid_until 依据：valid_until.dependency == evidence[0].hash (.trae/specs/s2-b-delegation/spec.md)
- asserted_status 依据：H-14a status_raw.value; evidence .trae/specs/s2-b-delegation/spec.md:227
- status 依据：H-14a status_bucket_derived=closed -> closed (explicit table)
- generation 依据：body declaration: '- `generation`=1；`supersedes`=null；`causal_edges`=[]（不编造因果边）'; H-14c gen_documents.py build_claim generation=1/supersedes=null; no 2026-11-16 bump record
- claim_type 依据：H-14b documents[].claim_type='closure'
- authority 依据：H-14a authority_raw.value='human' -> kind='human', actor unchanged
- evidence 依据：current header refs revalidated against live bytes
- relations 依据：no individually curated relation; demo edges explicitly excluded

### s2-continuity

- source SHA-256: `sha256:5c8d22a597c8ef8a7c8be45407d2edd41df813d180823a5ca66afeb8e3e99c15`
- body_hash: declared `sha256:6c8f40b56030a8583befb8990c0bad0a082f6326cbfec785389d1381f1f0e210` / recomputed `sha256:6c8f40b56030a8583befb8990c0bad0a082f6326cbfec785389d1381f1f0e210` / ok=True
- asserted_at: `2026-11-01T19:20:00+08:00`（依据：test_reports/f37/hsg/h14/c/gen_result_all.json#asserted_at (generator=h14c-gen/v1, count=44)）
- valid_until 依据：valid_until.dependency == evidence[0].hash (.trae/specs/s2-continuity/spec.md)
- asserted_status 依据：H-14a status_raw.value; evidence .trae/specs/s2-continuity/spec.md:16
- status 依据：H-14a status_bucket_derived=closed -> closed (explicit table)
- generation 依据：body declaration: '- `generation`=1；`supersedes`=null；`causal_edges`=[]（不编造因果边）'; H-14c gen_documents.py build_claim generation=1/supersedes=null; no 2026-11-16 bump record
- claim_type 依据：H-14b documents[].claim_type='closure'
- authority 依据：H-14a authority_raw.value='human' -> kind='human', actor unchanged
- evidence 依据：current header refs revalidated against live bytes
- relations 依据：no individually curated relation; demo edges explicitly excluded

### s3a-power-control

- source SHA-256: `sha256:9bad2a4ab41b70427122bc8c6e226d3cf6c04bede819ba15370d127c060c38ad`
- body_hash: declared `sha256:e93ee6aab4b9ef7ee3b82ae9e4f953edb8a05c5fa019c3711ec2cc8b8f3bae68` / recomputed `sha256:e93ee6aab4b9ef7ee3b82ae9e4f953edb8a05c5fa019c3711ec2cc8b8f3bae68` / ok=True
- asserted_at: `2026-11-01T19:20:00+08:00`（依据：test_reports/f37/hsg/h14/c/gen_result_all.json#asserted_at (generator=h14c-gen/v1, count=44)）
- valid_until 依据：valid_until.dependency == evidence[0].hash (.trae/specs/s3a-power-control/spec.md)
- asserted_status 依据：H-14a status_raw.value; evidence .trae/specs/s3a-power-control/spec.md:33
- status 依据：H-14a status_bucket_derived=closed -> closed (explicit table)
- generation 依据：body declaration: '- `generation`=1；`supersedes`=null；`causal_edges`=[]（不编造因果边）'; H-14c gen_documents.py build_claim generation=1/supersedes=null; no 2026-11-16 bump record
- claim_type 依据：H-14b documents[].claim_type='closure'
- authority 依据：H-14a authority_raw.value='human+gn004' -> kind='human', actor unchanged
- evidence 依据：current header refs revalidated against live bytes
- relations 依据：H-14a + .trae/specs/s3a-power-control/spec.md:31 (S1/S2/S2-b upstream); B0 curated

### s3b-idempotency-branch

- source SHA-256: `sha256:6d5078c96f30c0fcaa0fb77e515cc3393ce6fd4523e662ed6ba51d3e57bc2c95`
- body_hash: declared `sha256:a3a6670cafc886e183886ed725cd2d6fbf6d2532a1d9bfde7ad6799c64401dbe` / recomputed `sha256:a3a6670cafc886e183886ed725cd2d6fbf6d2532a1d9bfde7ad6799c64401dbe` / ok=True
- asserted_at: `2026-11-01T19:20:00+08:00`（依据：test_reports/f37/hsg/h14/c/gen_result_all.json#asserted_at (generator=h14c-gen/v1, count=44)）
- valid_until 依据：valid_until.dependency == evidence[0].hash (.trae/specs/s3b-idempotency-branch/spec.md)
- asserted_status 依据：H-14a status_raw.value; evidence .trae/specs/s3b-idempotency-branch/spec.md:15
- status 依据：H-14a status_bucket_derived=terminal-dispatch -> closed (explicit table)
- generation 依据：body declaration: '- `generation`=1；`supersedes`=null；`causal_edges`=[]（不编造因果边）'; H-14c gen_documents.py build_claim generation=1/supersedes=null; no 2026-11-16 bump record
- claim_type 依据：H-14b documents[].claim_type='evidence'
- authority 依据：H-14a authority_raw.value='human' -> kind='human', actor unchanged
- evidence 依据：current header refs revalidated against live bytes
- relations 依据：no individually curated relation; demo edges explicitly excluded

### s3b-independent-review

- source SHA-256: `sha256:eb9655965c252f5377d9ebe9f266323046033204c8feabf82810b090ef7d5eec`
- body_hash: declared `sha256:d50586fa0d1ce0453db00a004a011dfb4b9e107564dfff201c9941529b146509` / recomputed `sha256:d50586fa0d1ce0453db00a004a011dfb4b9e107564dfff201c9941529b146509` / ok=True
- asserted_at: `2026-11-01T19:20:00+08:00`（依据：test_reports/f37/hsg/h14/c/gen_result_all.json#asserted_at (generator=h14c-gen/v1, count=44)）
- valid_until 依据：valid_until.dependency == evidence[0].hash (.trae/specs/s3b-independent-review/spec.md)
- asserted_status 依据：H-14a status_raw.value; evidence .trae/specs/s3b-independent-review/spec.md:19
- status 依据：H-14a status_bucket_derived=terminal-dispatch -> closed (explicit table)
- generation 依据：body declaration: '- `generation`=1；`supersedes`=null；`causal_edges`=[]（不编造因果边）'; H-14c gen_documents.py build_claim generation=1/supersedes=null; no 2026-11-16 bump record
- claim_type 依据：H-14b documents[].claim_type='closure'
- authority 依据：H-14a authority_raw.value='human' -> kind='human', actor unchanged
- evidence 依据：current header refs revalidated against live bytes
- relations 依据：no individually curated relation; demo edges explicitly excluded

### s5-finalization

- source SHA-256: `sha256:6ec5669f70dcb254abe356dfaf3a31274ee9da561cbb23501ec365d14bf5c8c1`
- body_hash: declared `sha256:77ddac34758c0622382401e242cc5bd24941682c94171fff50651a1ca36e7792` / recomputed `sha256:77ddac34758c0622382401e242cc5bd24941682c94171fff50651a1ca36e7792` / ok=True
- asserted_at: `2026-11-01T19:20:00+08:00`（依据：test_reports/f37/hsg/h14/c/gen_result_all.json#asserted_at (generator=h14c-gen/v1, count=44)）
- valid_until 依据：valid_until.dependency == evidence[0].hash (.trae/specs/s5-finalization/spec.md)
- asserted_status 依据：H-14a status_raw.value; evidence .trae/specs/s5-finalization/spec.md:157
- status 依据：H-14a status_bucket_derived=partial -> declared (explicit table)
- generation 依据：body declaration: '- `generation`=1；`supersedes`=null；`causal_edges`=[]（不编造因果边）'; H-14c gen_documents.py build_claim generation=1/supersedes=null; no 2026-11-16 bump record
- claim_type 依据：H-14b documents[].claim_type='evidence'
- authority 依据：H-14a authority_raw.value='human+gn004' -> kind='human', actor unchanged
- evidence 依据：current header refs revalidated against live bytes
- relations 依据：no individually curated relation; demo edges explicitly excluded

### unfreeze-tune-anchor-purification

- source SHA-256: `sha256:0101777c43f0ea3fcaa5380e2656486efd8527708d3234f5431a83cd26bd05a7`
- body_hash: declared `sha256:d805a445ff1c7909e502f18411924e7888e7c9efc91565e1ddc52fb1d4d38b92` / recomputed `sha256:d805a445ff1c7909e502f18411924e7888e7c9efc91565e1ddc52fb1d4d38b92` / ok=True
- asserted_at: `2026-11-01T19:20:00+08:00`（依据：test_reports/f37/hsg/h14/c/gen_result_all.json#asserted_at (generator=h14c-gen/v1, count=44)）
- valid_until 依据：valid_until.dependency == evidence[0].hash (.trae/specs/unfreeze-tune-anchor-purification/spec.md)
- asserted_status 依据：H-14a status_raw.value; evidence .trae/specs/unfreeze-tune-anchor-purification/spec.md:15
- status 依据：H-14a status_bucket_derived=partial -> declared (explicit table)
- generation 依据：body declaration: '- `generation`=1；`supersedes`=null；`causal_edges`=[]（不编造因果边）'; H-14c gen_documents.py build_claim generation=1/supersedes=null; no 2026-11-16 bump record
- claim_type 依据：H-14b documents[].claim_type='evidence'
- authority 依据：H-14a authority_raw.value='gn004' -> kind='gn004', actor unchanged
- evidence 依据：current header refs revalidated against live bytes
- relations 依据：no individually curated relation; demo edges explicitly excluded

