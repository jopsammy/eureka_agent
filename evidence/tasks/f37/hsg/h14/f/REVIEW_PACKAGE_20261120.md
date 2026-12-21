# H-14f · 人类审阅包（2026-11-20 · 当前 HSG 机器链真相）

> **性质**：**审阅输入，不是审阅结论。** 本文件是「怎么打开、怎么看、当前机器事实是什么」的入口说明；**不代替人类审阅**，**不构成 H-14 / F37 / CP-F37-SYS 闭合**，**不代表人类签收**。
> **当前状态（务必先读）**：**H-14f 人类签收尚未发生**；**C-HSG-6 / C-HSG-12 / H2 均未签**。机器链 PASS、44 篇 v2 已发布、B1.1/B2/B3/W2/W3 对账通过，**都不等于 H-14 闭合或人类签收**。
> **本包取代**：`test_reports/f37/hsg/h14/f/REVIEW_PACKAGE.md`（2026-11-03 旧口径，仅作历史）。旧文顶部已加指针，正文未改。
> **审阅对象**：H-14 已发布的 **44 篇 v2 task 锚点文档**（`test_reports/f37/hsg/h14/documents/*.md`），每篇 1 个顶部 `anchor-header/v2` 块 / 1 条 claim。
> **时间紧**：只抽 3 条 → `SHORTEST_PATH_20261120.md`。

---

## 〇、相对 2026-11-03 旧包，变了什么（只列当前真相）

| 项 | 旧包（2026-11-03） | 当前（2026-11-20） |
|---|---|---|
| root | 旧口径（B1 前） | **`sha256:6db48b4e3e1c42fceda1559592b8fd216f897d14707de27e054b4ba2524fc793`** |
| 发布状态 | H-14c staging | **44 篇 v2 已发布**；B1.1 仅刷新 f37 header 两条 evidence hash |
| counts | 30/13/1（同） | **30/13/1**（closed 30 / declared 13 / unverified 1） |
| body_hash | — | **44/44** 声明 = 复算 |
| relations | 旧样张 | **3 条真实 `depends_on`**：`s3a-power-control → s1-activation / s2-b-delegation / s2-continuity` |
| f37 H14 文档 SHA | `b98573a7…` | **`sha256:37c4df2a8716c5c2fdf5cb7e5d579f64f24958915f4db1b5da1844578b499b55`** |
| state44 / oracle / snapshot | 旧 | state44 **`1a9e8f67…`**；oracle **`f15b802a…`**；snapshot **`83ce1a63…`**（oracle/audit 均 match） |
| 机器链 | 部分 | B1.1 独立复核 **PASS_WITH_CAUTION → R1 PASS**；B2 **59 CONDITIONAL_PASS**；B3 **86 只读对账 PASS_WITH_RESIDUAL**；W2 默认静态 + `?source=prokaryon`；probe_v3 **467/0**；W3/R1 后 MDLT **3/3** |
| 人类签收 | 未签 | **仍未签**（H-14f / C-HSG-6 / C-HSG-12 / H2 全部未签） |

> 旧包的 44 行状态表**未被复制**。本包 44 行由当前 44 篇文档逐篇字节解析 + 复算（见 `SELFCHECK_20261120.json`）。

---

## 一、打开方式（三条入口）

### 入口 1：单篇文档（最直接）

```
test_reports/f37/hsg/h14/documents/<task-slug>.md
```

每篇结构固定：
1. **顶部唯一 `anchor-header/v2` 块**：机器声明（1 claim，含 `id` / `status` / `authority` / `evidence[]` / `relations[]` / `body_hash`）。**声明语义只在这里**。
2. **§二 四锚与证据索引**：spec/topology/tasks/checklist/note/ledger 是否存在（缺失显式列出）+ 证据 sha256 + 复算命令。
3. **§三 状态与权威依据**：`status_raw` / `authority_raw` 的原文引用 + `文件:行号`。
4. **§四 未闭合项 / 残余**：原文照录。
5. **§五 关系**：`part_of` / `evidenced_by` / `generation` / `supersedes` / `relation_note`。
6. **正文仅供人类阅读，不参与声明语义**——但 §二 有 13 处旧 hash（见 §八-2），Q3 请以 header 为准。

### 入口 2：真实实践 UI 样张（看全貌）

```
test_reports/f37/hsg/h14/e/sample/index.html      # Edge/Chrome 直接打开（file://）
```
- 五视图：星座 / 任务 / 证据 / 时间 / 责任；44 条真实 claim 可点；
- 每条 claim 有「锚点文档」链接 → 跳到入口 1；
- 由 `e/snapshot.json`（`h14-practice-snapshot/v1`，source=`h14`）驱动。

### 入口 3：机器证据（想复核数字）

| 目标 | 文件 |
|---|---|
| 44 篇逐字节复核 | `SELFCHECK_20261120.json`（本包自检） |
| 机器状态四值 | `CURRENT_STATE_20261120.json`（本包） |
| L1 发布与 root/oracle 重钉 | `test_reports/f37/hsg/migration_v2/b1_1/B1_1_REPORT.md` |
| B1.1 独立复核 | `test_reports/f37/hsg/verification/b1_1_independent/REPORT.md`、`R1_RECHECK.json` |
| B2 59 对账 | `test_reports/f37/hsg/migration_v2/b2_specs/B2_SCOPE59_FINAL.md`、`B2_R2_RESOLVED.md` |
| B3 legacy-86 对账 | `test_reports/f37/hsg/migration_v2/b3_legacy/B3_REPORT.md` |
| W2 生产入口接线 | `test_reports/f37/hsg/full_authorization/w2/REPORT.md` |
| W3/R1 后 UI MDLT | `test_reports/f37/hsg/verification/w3_probe_ui/R1_AFTER_MDLT.md` |

---

## 二、怎么判断「可信 / 不可信」（四问）

对任一篇文档，按顺序问四句；四问都能落地即「可信」，任一断裂即「不可信 / 需澄清」：

| # | 问 | 在哪看 | 通过 | 断裂 |
|---|---|---|---|---|
| **Q1** | 状态有原文依据吗？ | §三「状态原文」的 `文件:行号`（同时对照 header `status`） | 打开该文件该行，逐字能看到；header `status` 与四问口径一致 | 引用行空行 / 行号越界 / 引文找不到 / header 与正文状态语义冲突且无说明 |
| **Q2** | 权威有原文依据吗？ | §三「权威原文」+ header `authority.actor` | `human`/`human+gn004` → 文件里有「人类/批准/裁决/确认/签收」；`gn004` → 有「GN-004/独立审查/警示放行」；`none` → actor=none | 只有机器绿 / 测试数字 / checklist 打勾，却标 `human` |
| **Q3** | 证据能复算吗？ | **header `evidence[]` 的 hash**（不是 §二 正文旧值，见 §八-2） | 用复算命令得到的 sha256 与 **header** 一致 | 文件不存在 / **header 哈希**与当前源不一致 |
| **Q4** | 残余说清楚了吗？ | §四 | 已知残余 / 条件闭合 / 冷藏 / 挂起都列了 | 只写「已闭合」但不提残余，且原文确有残余 |

> **口径（沿用 D4=A，2026-11-02，本轮不变）**：① 终态处置（冷藏收纳 / 冻结 / 吸收）在有人类批准时**视同 closure**；② `authority` 依据按**文件级**认定。
> **本轮新增提醒（Q3）**：13 篇文档的 §二 正文仍列 H-14c 生成时的旧 hash，与当前 header / 实际字节不同（清单见 §八-2）。**复算请以 header 为准**；这不是伪造，但属文档卫生残余，**人类可据此判「需澄清」**。

---

## 三、44 行当前台账（由当前 docs 逐篇复算，非旧包复制）

> `status` = claim 生命周期（`closed` / `declared` / `unverified`）；`authority(actor)` = header 的 `authority.kind`/`actor`；`ev` = evidence 条数；`rel` = `relations` 条数；`missing` = 四锚中不存在的项（仅 spec/topology/tasks/checklist）；`open` = §四 `{"item":...}` 残余条数。
> 合计：**documents=44、claims=44、body_hash 44/44**；status **30/13/1**；authority **human 35 / gn004 8 / none 1**；claim_type **closure 30 / evidence 14**；missing 合计 **topology 28、checklist 2、tasks 1**；open 合计 **102**；relations **3**。

| # | task | claim id | status | authority(actor) | ev | rel | current doc SHA | missing anchors | open |
|---:|---|---|---|---|---:|---:|---|---|---:|
| 1 | `converge-s3a-runtime` | `h14.task.converge-s3a-runtime` | closed | `human+gn004` | 4 | 0 | `e6325879f49f…` | topology | 2 |
| 2 | `converge-s45-render-alignment` | `h14.task.converge-s45-render-alignment` | closed | `human` | 4 | 0 | `a35de4039063…` | topology | 1 |
| 3 | `converge-s45-unified` | `h14.task.converge-s45-unified` | closed | `human+gn004` | 4 | 0 | `0868bc6bc58b…` | topology | 1 |
| 4 | `f10-website-progress-tree` | `h14.task.f10-website-progress-tree` | closed | `human` | 4 | 0 | `309914632629…` | topology、tasks、checklist | 1 |
| 5 | `f12-anchor-system` | `h14.task.f12-anchor-system` | closed | `human+gn004` | 5 | 0 | `4f8f7f65bcd7…` | topology | 1 |
| 6 | `f13-infra-sweep` | `h14.task.f13-infra-sweep` | closed | `human+gn004` | 4 | 0 | `32d5fd2a8f78…` | topology | 3 |
| 7 | `f14-session-abstraction` | `h14.task.f14-session-abstraction` | closed | `human+gn004` | 5 | 0 | `5693865697f1…` | topology | 2 |
| 8 | `f16-human-viewpoint-livetest` | `h14.task.f16-human-viewpoint-livetest` | closed | `human` | 4 | 0 | `159b50a15da0…` | topology | 1 |
| 9 | `f17-core-render-consistency` | `h14.task.f17-core-render-consistency` | closed | `human+gn004` | 4 | 0 | `9d4f5fda3d84…` | topology | 1 |
| 10 | `f18-delegation-area-presentation` | `h14.task.f18-delegation-area-presentation` | closed | `human+gn004` | 4 | 0 | `ed2e8d7433f3…` | topology | 1 |
| 11 | `f19-delegation-state-lifecycle` | `h14.task.f19-delegation-state-lifecycle` | closed | `human+gn004` | 4 | 0 | `3179c951e78e…` | topology | 3 |
| 12 | `f20-abort-and-subagent-tooling` | `h14.task.f20-abort-and-subagent-tooling` | closed | `human` | 4 | 0 | `8396d1de3540…` | topology | 2 |
| 13 | `f21-ide-workbench` | `h14.task.f21-ide-workbench` | closed | `human` | 4 | 0 | `bcdf2d8fe0da…` | topology | 1 |
| 14 | `f22-cross-branch-coordination` | `h14.task.f22-cross-branch-coordination` | closed | `human` | 4 | 0 | `8d9b33991249…` | topology | 2 |
| 15 | `f23-ac-paradigm-migration` | `h14.task.f23-ac-paradigm-migration` | closed | `human+gn004` | 4 | 0 | `386ff430cc40…` | — | 4 |
| 16 | `f24-beta-final-freeze` | `h14.task.f24-beta-final-freeze` | **unverified** | `human` | 4 | 0 | `e498a221e9f7…` | — | 2 |
| 17 | `f24-dual-channel-suite` | `h14.task.f24-dual-channel-suite` | closed | `human+gn004` | 4 | 0 | `bff77ec85408…` | — | 3 |
| 18 | `f25-eureka-planning-system` | `h14.task.f25-eureka-planning-system` | declared | `gn004` | 4 | 0 | `6d5e15b51c46…` | — | 4 |
| 19 | `f26-mode-switch-system` | `h14.task.f26-mode-switch-system` | declared | `gn004` | 4 | 0 | `c08a29ee1ac4…` | — | 4 |
| 20 | `f27-agent-cluster-tree` | `h14.task.f27-agent-cluster-tree` | declared | `gn004` | 4 | 0 | `03fc24d823fc…` | — | 4 |
| 21 | `f28-capability-fusion` | `h14.task.f28-capability-fusion` | declared | `gn004` | 4 | 0 | `f0b8505e6719…` | — | 4 |
| 22 | `f29-runtime-config` | `h14.task.f29-runtime-config` | declared | `gn004` | 4 | 0 | `ee3e2720a621…` | — | 4 |
| 23 | `f30-brand-presentation` | `h14.task.f30-brand-presentation` | closed | `human` | 4 | 0 | `b828a158c2d1…` | — | 1 |
| 24 | `f31-architecture-audit` | `h14.task.f31-architecture-audit` | closed | `human+gn004` | 4 | 0 | `3a610204f291…` | — | 1 |
| 25 | `f32-guidance-reconciliation` | `h14.task.f32-guidance-reconciliation` | closed | `human+gn004` | 5 | 0 | `ce78acd8bb94…` | — | 1 |
| 26 | `f33-cherry-skill-harvest` | `h14.task.f33-cherry-skill-harvest` | closed | `human+gn004` | 5 | 0 | `58fcd8972330…` | topology | 1 |
| 27 | `f34-subagent-hang-guard` | `h14.task.f34-subagent-hang-guard` | declared | `human+gn004` | 5 | 0 | `abf64fcf915b…` | — | 3 |
| 28 | `f35-ux-soundscape` | `h14.task.f35-ux-soundscape` | declared | **`none`** | 4 | 0 | `3db99053c886…` | topology、checklist | 1 |
| 29 | `f36-kernel-independence` | `h14.task.f36-kernel-independence` | declared | `human+gn004` | 5 | 0 | `4d452fbd91cf…` | — | 3 |
| 30 | `f37-b7-reconcile-overhaul` | `h14.task.f37-b7-reconcile-overhaul` | declared | `human+gn004` | 4 | 0 | `9fa993509f3a…` | — | 6 |
| 31 | `f37-homura-s-gun` | `h14.task.f37-homura-s-gun` | declared | `human+gn004` | 5 | 0 | **`37c4df2a8716…`** | — | 9 |
| 32 | `f7-watcher-optimization` | `h14.task.f7-watcher-optimization` | closed | `human` | 4 | 0 | `585566379dfb…` | topology | 3 |
| 33 | `f8-delegation-presentation` | `h14.task.f8-delegation-presentation` | closed | **`gn004`** | 5 | 0 | `d60686c9dbdd…` | topology | 3 |
| 34 | `f9-blackbox` | `h14.task.f9-blackbox` | closed | `human+gn004` | 4 | 0 | `9704d2164149…` | topology | 1 |
| 35 | `popper-sword` | `h14.task.popper-sword` | declared | **`gn004`** | 4 | 0 | `035636be1ee8…` | topology | 2 |
| 36 | `s0-preparation` | `h14.task.s0-preparation` | closed | `human+gn004` | 4 | 0 | `91a2b14798b2…` | topology | 0 |
| 37 | `s1-activation` | `h14.task.s1-activation` | closed | `human+gn004` | 4 | 0 | `4f15ce952b21…` | topology | 3 |
| 38 | `s2-b-delegation` | `h14.task.s2-b-delegation` | closed | `human` | 4 | 0 | `7cee5883b2b5…` | topology | 1 |
| 39 | `s2-continuity` | `h14.task.s2-continuity` | closed | `human` | 4 | 0 | `6214d58c5fe8…` | topology | 0 |
| 40 | `s3a-power-control` | `h14.task.s3a-power-control` | closed | `human+gn004` | 4 | **3** | `656f7c56029e…` | topology | 3 |
| 41 | `s3b-idempotency-branch` | `h14.task.s3b-idempotency-branch` | closed | `human` | 4 | 0 | `436e15e6b433…` | topology | 2 |
| 42 | `s3b-independent-review` | `h14.task.s3b-independent-review` | closed | `human` | 4 | 0 | `c015370962a9…` | topology | 1 |
| 43 | `s5-finalization` | `h14.task.s5-finalization` | declared | `human+gn004` | 4 | 0 | `ab09fe900a8f…` | — | 3 |
| 44 | `unfreeze-tune-anchor-purification` | `h14.task.unfreeze-tune-anchor-purification` | declared | `gn004` | 4 | 0 | `cc69b1b39ce5…` | topology | 3 |

> **交叉核对**：逐篇 `status` / `authority` / `evidence_count` / `document_sha` 与 `state44` **44/44 一致**（`problems=[]`）。完整 64 位 SHA、逐篇 `body_hash` 稳定位、`evidence_actual_drift` 与不一致清单 → `SELFCHECK_20261120.json`。

---

## 四、12 条抽样集（覆盖全部边界，不必 44 篇全看）

| # | task | 为什么看 | 当前机器事实（header） | 人类关键看点 |
|---:|---|---|---|---|
| 1 | `s0-preparation` | 最标准：四锚齐 + human+gn004 + 0 残余 | closed / human+gn004 / ev 4 / open 0 / doc `91a2b147…` | Q1~Q4 全过；`spec.md:5`；topology 缺失须显式列出 |
| 2 | `f23-ac-paradigm-migration` | 多轮重开（10-17 闭合 → 10-18 重开更正） | closed / human+gn004 / ev 4 / open 4 / doc `386ff430…` | §三/§四 是否保留重开痕迹，不只写闭合 |
| 3 | `f8-delegation-presentation` | gn004 单侧（无人类批准） | closed / **gn004** / ev 5 / open 3 / doc `d60686c9…` | 不得升格为 human；§四 列不一致 |
| 4 | `popper-sword` | gn004 单侧 + 唯一 gn004 closure（B1 起 status=declared） | declared / **gn004** / ev 4 / open 2 / doc `035636be…` | 保留「T7 待人类终裁」；不得升格 |
| 5 | `f35-ux-soundscape` | **唯一 authority=none**（四锚不齐） | declared / **none** / ev 4 / open 1 / doc `3db99053…` | `authority.kind=none`；missing topology+checklist 公开 |
| 6 | `f24-beta-final-freeze` | deferred / 预留未启动 | **unverified** / human / ev 4 / open 2 / doc `e498a221…` | 不得写成 closed / closure |
| 7 | `converge-s45-render-alignment` | 终态处置 = 冷藏收纳（R-1） | closed / human / ev 4 / open 1 / doc `a35de403…` | 原文「冷藏收纳（人类批准）」不得改写为「已闭合」 |
| 8 | `s3b-independent-review` | 冻结 + 残余吸收（R-2） | closed / human / ev 4 / open 1 / doc `c0153709…` | §四 残余去向写清 |
| 9 | `s1-activation` | authority 行/文件粒度（R-3） | closed / human+gn004 / ev 4 / open 3 / doc `4f15ce95…` | 引文是 GN-004，同文件他行有人类批准 → 文件级成立 |
| 10 | `f7-watcher-optimization` | 「暂当完毕」约定性收束 | closed / human / ev 4 / open 3 / doc `58556637…` | 保留「暂当」语气，不夸大绝对闭合 |
| 11 | `s3a-power-control` | **3 条真实 relations 的源头** | closed / human+gn004 / ev 4 / **rel 3** / open 3 / doc `656f7c56…` | header `relations` 3 条 `depends_on` 指向 s1 / s2-b / s2-continuity |
| 12 | `f37-homura-s-gun` | predecessor/活跃并列 + B1.1 刷新对象 | declared / human+gn004 / ev 5 / open 9 / doc **`37c4df2a…`** | §五 relation_note 并列、不裁定；header ev hash = 当前 spec/tasks（正文 §二 旧值见 §八-2） |

---

## 五、3 条最短路径

完整逐条断言（含当前 root / 状态 / 证据坐标）→ **`SHORTEST_PATH_20261120.md`**。摘要：

1. `s0-preparation` —— 标准闭合 + human+gn004 + 证据可复算（closed / open 0）。
2. `f35-ux-soundscape` —— 敢不敢说「没有权威」（declared / authority none / 缺两锚）。
3. `s3a-power-control` —— 当前机器链的 3 条 relations 是否如实声明（closed / rel 3）。

---

## 六、当前机器链证据与残余（截至 2026-11-20）

> 下列均为**机器证据**，用于人类审阅时核事实；**不是人类签收**。

| 环节 | 当前结论 | 关键坐标 | 残余 / 边界 |
|---|---|---|---|
| **B1.1 发布刷新** | 44 篇 v2 已发布；仅 f37 header 两条 evidence hash + `valid_until` 改动；body_hash 44/44；validator 0 violations | `B1_1_REPORT.md`；`B1_1_VERIFY44.json`；`B1_1_VALIDATE.json` | 未改 `asserted_status`；不宣称 H-14 闭合 |
| **独立复核** | **PASS_WITH_CAUTION → R1 PASS** | `verification/b1_1_independent/INDEPENDENT_RESULT.json`、`R1_RECHECK.json` | R1 只重跑 producer 消除持久化 snapshot 的 oracle/audit drift；数据不变 |
| **root / state44 / oracle / snapshot** | root **`6db48b4e…`** 五方一致；state44 **`1a9e8f67…`**；oracle **`f15b802a…`**；snapshot **`83ce1a63…`**；snapshot `oracle=match`、`audit=match` | `state44.json`、`h14/g/oracle_frozen.json`、`ui/data/real_snapshot.json` | `generated_at` 随 producer 重跑刷新，非数据漂移 |
| **status 变更谱系** | 相对 B1 发布前基线仅 **2 处** status 变化：`f37`、`popper`（均 `closed→declared`）；B1.1 未改 status | 基线 `b1/rollback/20261119_pre_publish/preimage/state44.json`（`00a5ce6f…`）→ B1（`5daccfa5…`）→ B1.1（`1a9e8f67…`） | 与 B1.1 记录一致 |
| **B2 59 对账** | **59 = CONDITIONAL_PASS**：44/44 claim 复用且 id 唯一；12 列名新增无 claim；3 冻结空目录；3 个裁决时 out-of-scope；48 冻结行 47 present + 1 absent 不伪造；**R2 resolved** | `B2_SCOPE59_FINAL.md`、`B2_R2_RESOLVED.md`、`B2_OUT_OF_SCOPE.json` | `f41-mdlt-acceleration` 为裁决后新增，**登记 out-of-scope、不并入 59**；不主张迁移闭合 |
| **B3 legacy-86** | 只读对账 **PASS_WITH_RESIDUAL / STRUCTURALLY_CONSISTENT**：86/86 id；bucket **62/12/12**；status **74/8/4**（当前不可判定/未闭合/已闭合）；四路独立 id 推导 `diff=[]` | `B3_REPORT.md`、`B3_INDEPENDENT_CHECK.json` | **8 条 root 字节漂移（S2:步1..8）**、**2 个重复 id**、**30 条 claim id 非 ASCII 净化**；均登记未归一；未执行 tombstone |
| **W2 生产入口接线** | 默认静态 B1（44）+ `?source=prokaryon` 三态（live / 确认空 0 / 502 回退）；F40 green/red 全 PASS | `full_authorization/w2/REPORT.md`、`evidence/**` | 真实桥当前 `anchors=0`，**真实 live 非空态未取证**；Cherry live 未跑；`serve.py` 未在 8779 常驻实例验证 |
| **probe_v3** | **467 checks / 0 failed / 33 red-first** | `b1_1/evidence/r1_after/probe_v3_result.json` | 依赖 W2 重基线；本轮未改判据 |
| **W3/R1 MDLT** | 默认静态 44 + live 空 0（`?source=prokaryon`）+ 502 回退 44，**3/3 PASS**，红先证 3/3 | `verification/w3_probe_ui/R1_AFTER_MDLT.md`、`r1_after_*/summary_*.json` | 观测到 8781 在 200 ↔ `503 madoka_inactive` 抖动；抖动窗按 **BLOCKED** 保留，未伪造 |

---

## 七、人类 A/B/C 判据（供人类选择；agent 不代签）

本包**只提供选择项**，**不预判**。人类对 H-14f 的结论只能由人类给出：

| 选项 | 含义 | 后续动作（人类决定后才发生） |
|---|---|---|
| **A｜可信** | 四问在抽样集上全部成立；接受 44 篇 v2 作为当前 task 锚点的可回溯表达 | 由人类推进 H-14f 签收口径；**不自动等于** C-HSG-6/12/H2 签收 |
| **B｜需澄清** | 抽样中发现至少一处需补充说明（例如 §八-2 的正文旧 hash、B3 的 8 条 root 漂移归属、或某条残余去向） | 记录待澄清项；由人类指定 owner 与范围；本包不修改 H14 |
| **C｜不可信** | 发现伪造 / 升格 / 抹平历史 / 证据不可复算等实质断裂 | 阻断；回到对应文档/流程修正；不得据此推进 H-14 闭合 |

> **不代为签收**：本包不填写「通过/不通过」，不写 `asserted_status`，不改 current-note，不替人类做 A/B/C 选择。

---

## 八、边界与残余（务必与结论同时引用）

1. **H-14f 人类签收未发生**；**C-HSG-6 / C-HSG-12 / H2 未签**。机器链 PASS、44 篇已发布、B2/B3 对账通过，**均不得写成 H-14 闭合或人类签收**。
2. **正文 §二 证据旧值（文档卫生残余，13 处）**：下列文档的 §二 正文仍列 H-14c 生成时的 hash，与当前 header / 实际字节不同；**header 为权威，实际字节与 header 一致（`evidence_actual_drift=0`）**。人类在 Q3 请以 header 复算：
   - `f25-eureka-planning-system`（spec.md）
   - `f26-mode-switch-system`（spec.md）
   - `f27-agent-cluster-tree`（spec.md）
   - `f28-capability-fusion`（spec.md）
   - `f29-runtime-config`（spec.md）
   - `f31-architecture-audit`（note.md）
   - `f34-subagent-hang-guard`（checklist.md、note.md）
   - `f35-ux-soundscape`（note.md）
   - `f37-b7-reconcile-overhaul`（spec.md）
   - `f37-homura-s-gun`（spec.md、tasks.md）
   - `s5-finalization`（spec.md）
   逐项旧/新值见 `SELFCHECK_20261120.json → body_vs_header_evidence_conflicts`。
3. **H-01 仍是 draft 夹具**（`test_reports/f37/hsg/h01/draft/anchor.schema.json`），**CH-HSG-2 未落 `public/`**；「0 violations」仅对 draft 契约成立。
4. **B3 的 8 条 root 字节漂移 / 2 个重复 id / 30 条 claim id 非 ASCII** 均**未归一、未裁决**；B3 只读对账不构成 C-HSG-6 批准，也不执行 tombstone。
5. **W2/W3 的真实 live 非空态未取证**；8781 存在 200 ↔ 503 抖动；Cherry live 未跑。
6. **as-of**：本轮为 `2026-11-20`（自写静态复核，非通道 A 正式证据）。`.trae/specs/**` 是活跃源，未来可能漂移；分发前请重跑 `SELFCHECK_20261120.json` 对应脚本。
7. 本包**不构成** H-14 / F37 / CP-F37-SYS 闭合，也不代表 F37-UI 完成。

---

## 九、复算命令

```powershell
# 44 篇逐字节自检（自写静态复核；输出 SELFCHECK_20261120.json）
python "D:\eureka_agent\test_reports\f37\hsg\h14\f\h14f_selfcheck_20261120.py"

# 单文件 hash
python -c "import hashlib,sys;print('sha256:'+hashlib.sha256(open(sys.argv[1],'rb').read()).hexdigest())" <ref>
```

> `h14f_selfcheck_20261120.py` 只读 44 篇 + state44 + oracle + snapshot + inventory，写 `SELFCHECK_20261120.json`；**不作通道 A 正式证据**。

---

## 十、声明

**本包是审阅输入，不是结论。** 它把「当前机器事实、44 行台账、12 条抽样、3 条最短路径、B1.1/B2/B3/W2/W3 的当前证据与残余、A/B/C 选择项」摊平，**供人类作出 H-14f 的独立判断**。**H-14f 仍未签收。**
