> **【指针】当前权威审阅包 = `REVIEW_PACKAGE_20261120.md`（2026-11-20 HSG 机器链真相）；本文件仅历史，正文未改。**

# H-14f · 人类审阅包（真实 `.trae` task 锚点）

> **性质**：**审阅入口与判据说明**，不是审阅结论。本文件**不代替人类审阅**，不构成 H-14 / F37 / CP-F37-SYS 闭合。
> **审阅对象**：H-14c 产出的 **44 篇真实 task 锚点文档**（`test_reports/f37/hsg/h14/documents/*.md`），每篇 1 个 `anchor` 块 / 1 条 claim。
> **时间紧？只抽 3 条** → `SHORTEST_PATH_3.md`（3 篇文档 × 3 个断言，5 分钟可判）。
> **语料性质**：真实 `.trae/specs/<task>/` 的四锚 + 证据引用；**不是** legacy 86 归档，也**不是**合成样张。

---

## 一、打开方式（三条入口）

### 入口 1：单篇文档（最直接，推荐从这看）

```
test_reports/f37/hsg/h14/documents/<task-slug>.md
```

每篇结构固定：
1. **头部**：family / `claim_type` / `scope` / `status` + 真实性声明；
2. **§二 四锚与证据索引**：spec/topology/tasks/checklist/note/ledger 是否存在（缺失显式列出）+ 每个证据的真实 `sha256` + 复算命令；
3. **§三 状态与权威依据**：`status_raw` 与 `authority_raw` 的**原文引用 + `文件:行号`**；
4. **§四 未闭合项 / 残余**：原文照录（含 H-14b 登记的条件与 H-14a 的闭合证据）；
5. **§五 关系**：`part_of` / `evidenced_by` / `document_ref` / `generation=1` / `supersedes=null`；
6. **末尾唯一 `anchor` 块**：机器声明（1 claim，14 必填字段 + `body_hash`）。

### 入口 2：真实实践 UI 样张（看全貌）

```
test_reports/f37/hsg/h14/e/sample/index.html      # Edge/Chrome 直接打开（file://）
```
- 五视图：星座 / 任务 / 证据 / 时间 / 责任；44 条真实 claim 全部可点；
- 每条 claim 有「锚点文档」链接 → 直接跳到入口 1 的对应 `.md`；
- 样张由 `e/snapshot.json`（`h14-practice-snapshot/v1`，source=`h14`）驱动，**不含 legacy 86 数据**。

### 入口 3：机器证据（想复核数字时）

```
test_reports/f37/hsg/h14/d/recheck_after_ruling.json   # 复算：44/0/coverage/fold/漂移
test_reports/f37/hsg/h14/e/checkpoint/CP-F37-SYS.md    # CP 判词与边界
test_reports/f37/hsg/h14/d/tools/recheck_after_ruling.py  # 可重跑
test_reports/f37/hsg/h14/e/verify/*.json               # 独立核验（两叶差分实现）
```

---

## 二、怎么判断「可信 / 不可信」（四问）

对任一篇文档，按顺序问四句；四问都能落地即「可信」，任一断裂即「不可信 / 需澄清」：

| # | 问 | 在哪看 | 什么算通过 | 什么算断裂 |
|---|---|---|---|---|
| **Q1** | 状态有原文依据吗？ | §三「状态原文」的 `文件:行号` | 打开该文件该行，逐字能看到（或被引文覆盖） | 引用行空行 / 行号越界 / 引文在文件里找不到 |
| **Q2** | 权威有原文依据吗？ | §三「权威原文」+ `authority.actor` | `human`/`human+gn004` → 文件里有「人类/批准/裁决/确认/签收」；`gn004` → 有「GN-004/独立审查/警示放行」；`none` → actor=none | 只有机器绿/测试数字/checklist 打勾，却标 `human` |
| **Q3** | 证据能复算吗？ | §二 证据列表 | 用附带的复算命令得到的 sha256 与所列一致 | 文件不存在 / 哈希不一致（说明源被改写，需刷新） |
| **Q4** | 残余说清楚了吗？ | §四 | 该 task 的已知残余/条件闭合/冷藏/挂起都列了 | 只写「已闭合」但不提残余，且原文确有残余 |

> **口径说明（人类 D4=A，2026-11-02）**：①终态处置（冷藏收纳 / 冻结 / 吸收）在有人类批准时**视同 closure**；②`authority` 依据按**文件级**认定（引文行落在 GN-004 行不否定文件级依据）。这两条已在 `d/REPORT.md §五/§九` 与 CP 输入中登记。

---

## 三、机器预填台账（44 篇，供抽查定位）

> 以下为机器预填，**不是**审阅结论。`support` = H-14b 口径（`human`/`human+gn004`→supported；`gn004` 单侧→asserted；`none`→none）。`缺失锚` 列出四锚中不存在的项。

| # | task | kind | family | claim_type | status | authority(actor) | support | 证据数 | 缺失锚 | open |
|---:|---|---|---|---|---|---|---|---:|---|---:|
| 1 | `converge-s3a-runtime` | closure | state | closure | closed | `human+gn004` | supported | 3 | topology | 2 |
| 2 | `converge-s45-render-alignment` | closure | state | closure | closed | `human` | supported | 3 | topology | 1 |
| 3 | `converge-s45-unified` | closure | state | closure | closed | `human+gn004` | supported | 3 | topology | 1 |
| 4 | `f10-website-progress-tree` | closure | state | closure | closed | `human` | supported | 3 | topology、tasks、checklist | 1 |
| 5 | `f12-anchor-system` | closure | structural | closure | closed | `human+gn004` | supported | 4 | topology | 1 |
| 6 | `f13-infra-sweep` | closure | state | closure | closed | `human+gn004` | supported | 3 | topology | 3 |
| 7 | `f14-session-abstraction` | closure | state | closure | closed | `human+gn004` | supported | 4 | topology | 2 |
| 8 | `f16-human-viewpoint-livetest` | closure | craft | closure | closed | `human` | supported | 3 | topology | 1 |
| 9 | `f17-core-render-consistency` | closure | state | closure | closed | `human+gn004` | supported | 3 | topology | 1 |
| 10 | `f18-delegation-area-presentation` | closure | state | closure | closed | `human+gn004` | supported | 3 | topology | 1 |
| 11 | `f19-delegation-state-lifecycle` | closure | craft | closure | closed | `human+gn004` | supported | 3 | topology | 3 |
| 12 | `f20-abort-and-subagent-tooling` | closure | state | closure | closed | `human` | supported | 3 | topology | 2 |
| 13 | `f21-ide-workbench` | closure | state | closure | closed | `human` | supported | 3 | topology | 1 |
| 14 | `f22-cross-branch-coordination` | closure | craft | closure | closed | `human` | supported | 3 | topology | 2 |
| 15 | `f23-ac-paradigm-migration` | closure | structural | closure | closed | `human+gn004` | supported | 3 | — | 4 |
| 16 | `f24-beta-final-freeze` | deferred | state | evidence | unverified | `human` | supported | 3 | — | 2 |
| 17 | `f24-dual-channel-suite` | closure | state | closure | closed | `human+gn004` | supported | 3 | — | 3 |
| 18 | `f25-eureka-planning-system` | evidence | state | evidence | declared | `gn004` | asserted | 3 | — | 4 |
| 19 | `f26-mode-switch-system` | evidence | state | evidence | declared | `gn004` | asserted | 3 | — | 4 |
| 20 | `f27-agent-cluster-tree` | evidence | state | evidence | declared | `gn004` | asserted | 3 | — | 4 |
| 21 | `f28-capability-fusion` | evidence | state | evidence | declared | `gn004` | asserted | 3 | — | 4 |
| 22 | `f29-runtime-config` | evidence | state | evidence | declared | `gn004` | asserted | 3 | — | 4 |
| 23 | `f30-brand-presentation` | closure | state | closure | closed | `human` | supported | 3 | — | 1 |
| 24 | `f31-architecture-audit` | closure | state | closure | closed | `human+gn004` | supported | 3 | — | 1 |
| 25 | `f32-guidance-reconciliation` | closure | state | closure | closed | `human+gn004` | supported | 4 | — | 1 |
| 26 | `f33-cherry-skill-harvest` | closure | state | closure | closed | `human+gn004` | supported | 4 | topology | 1 |
| 27 | `f34-subagent-hang-guard` | evidence | state | evidence | declared | `human+gn004` | supported | 4 | — | 3 |
| 28 | `f35-ux-soundscape` | evidence | state | evidence | declared | `none` | none | 3 | topology、checklist | 1 |
| 29 | `f36-kernel-independence` | evidence | state | evidence | declared | `human+gn004` | supported | 4 | — | 3 |
| 30 | `f37-b7-reconcile-overhaul` | evidence | state | evidence | declared | `human+gn004` | supported | 3 | — | 6 |
| 31 | `f37-homura-s-gun` | evidence | state | evidence | declared | `human+gn004` | supported | 4 | — | 9 |
| 32 | `f7-watcher-optimization` | closure | state | closure | closed | `human` | supported | 3 | topology | 3 |
| 33 | `f8-delegation-presentation` | closure | state | closure | closed | `gn004` | asserted | 4 | topology | 3 |
| 34 | `f9-blackbox` | closure | state | closure | closed | `human+gn004` | supported | 3 | topology | 1 |
| 35 | `popper-sword` | closure | craft | closure | declared | `gn004` | asserted | 3 | topology | 2 |
| 36 | `s0-preparation` | closure | structural | closure | closed | `human+gn004` | supported | 3 | topology | 0 |
| 37 | `s1-activation` | closure | state | closure | closed | `human+gn004` | supported | 3 | topology | 3 |
| 38 | `s2-b-delegation` | closure | state | closure | closed | `human` | supported | 3 | topology | 1 |
| 39 | `s2-continuity` | closure | state | closure | closed | `human` | supported | 3 | topology | 0 |
| 40 | `s3a-power-control` | closure | state | closure | closed | `human+gn004` | supported | 3 | topology | 3 |
| 41 | `s3b-idempotency-branch` | evidence | state | evidence | closed | `human` | supported | 3 | topology | 2 |
| 42 | `s3b-independent-review` | closure | state | closure | closed | `human` | supported | 3 | topology | 1 |
| 43 | `s5-finalization` | evidence | state | evidence | declared | `human+gn004` | supported | 3 | — | 3 |
| 44 | `unfreeze-tune-anchor-purification` | evidence | craft | evidence | declared | `gn004` | asserted | 3 | topology | 3 |

---

## 四、建议抽查集（12 条，覆盖全部边界）

> 不必 44 篇全看；下列 12 条覆盖了所有需要人工口径的情形，看完即可判断系统是否「诚实、可回溯」。

| # | task | 为什么要看 | 关键看点 |
|---:|---|---|---|
| 1 | `s0-preparation` | 最标准的「四锚齐 + human+gn004」样本 | Q1~Q4 全部通过；contract 14 份证据 |
| 2 | `f23-ac-paradigm-migration` | **多轮重开**（10-17 闭合 → 10-18 重开更正 → 再闭合） | §三 是否并列保留重开事实，而不是只写闭合 |
| 3 | `f8-delegation-presentation` | **gn004 单侧**（无人类批准）+ 同目录三处状态不一致 | support 必须是 `asserted` 而非 supported；§四 是否列出不一致 |
| 4 | `popper-sword` | **gn004 单侧 + 唯一 gn004 closure** | 同上；不得升格 |
| 5 | `f35-ux-soundscape` | **authority=none**（四锚不齐） | claim 内 `authority.kind=none`、support `none`，不得伪造 |
| 6 | `f24-beta-final-freeze` | **deferred / 预留未启动** | `status=unverified`、`claim_type=evidence`；不得写成 closure |
| 7 | `converge-s45-render-alignment` | **终态处置 = 冷藏收纳**（R-1） | 状态原文是「冷藏收纳（人类批准）」；按 D4=A 视同 closure |
| 8 | `s3b-independent-review` | **冻结 + 残余吸收**（R-2） | 同上；残余去向是否写清（吸收进 S4.5） |
| 9 | `s1-activation` | **authority 行/文件粒度**（R-3） | 引文行是 GN-004；人类批准在同文件他行 → 文件级依据成立 |
| 10 | `f7-watcher-optimization` | **「暂当完毕」约定性收束**（非绝对闭合） | §三 是否保留「暂当」语气，不夸大为绝对闭合 |
| 11 | `f16-human-viewpoint-livetest` | **冷藏桩**（权威取 `archive/anchors/branches/`） | 是否标明现行桩 ≠ 权威 |
| 12 | `f37-homura-s-gun` / `f37-b7-reconcile-overhaul` | **predecessor/活跃并列** | 是否并列抄录、不裁定生效关系；两篇互不 supersede |


---
## 四bis、12 条抽查集的逐条预期（打开路径 / 应看到什么 / 可信·不可信）
> 逐条给出「机器已确认的事实」与「人类应自己看的那一句」。**本表是预期，不是审阅结论**。
### 第 1 条 · `s0-preparation` —— 最标准四锚齐 + human+gn004 样本

- **打开路径**：`test_reports/f37/hsg/h14/documents/s0-preparation.md`
- **打开四锚**：`.trae/specs/s0-preparation/`（spec/tasks/checklist；**topology 不存在**）
- **打开证据**：状态 `.trae/specs/s0-preparation/spec.md:5`；权威 `.trae/specs/s0-preparation/spec.md:5`
- **机器已确认**：claim_type=`closure`、status=`closed`、authority.actor=`human+gn004`、family=`structural`、open_items=0
- **应看到（预期）**：status 引用 spec.md:5 的「S0 已闭合…人类批准」；四锚 spec/tasks/checklist 存在、topology 缺失应显式列出；authority 应为 human+gn004；support=supported；§四 无 open_items。
- **不可信信号**：若把 topology 缺失藏起来、或 authority 只写「机器绿」→ 不可信。
### 第 2 条 · `f23-ac-paradigm-migration` —— 多轮重开（10-17 闭合 → 10-18 重开更正 → 再闭合）

- **打开路径**：`test_reports/f37/hsg/h14/documents/f23-ac-paradigm-migration.md`
- **打开四锚**：`.trae/specs/f23-ac-paradigm-migration/`（spec/tasks/checklist/topology）
- **打开证据**：状态 `.trae/specs/f23-ac-paradigm-migration/spec.md:189`；权威 `.trae/specs/f23-ac-paradigm-migration/spec.md:189`
- **机器已确认**：claim_type=`closure`、status=`closed`、authority.actor=`human+gn004`、family=`structural`、open_items=4
- **应看到（预期）**：状态引用应保留 10-17 闭合原文；§四/§五 应能看到 10-18 重开与「批准批核」痕迹，而不是只留一个「已闭合」。
- **不可信信号**：只写「已闭合」且完全不提重开 → 不可信（历史被抹平）。
### 第 3 条 · `f8-delegation-presentation` —— gn004 单侧 + 同目录三处状态不一致

- **打开路径**：`test_reports/f37/hsg/h14/documents/f8-delegation-presentation.md`
- **打开四锚**：`.trae/specs/f8-delegation-presentation/`（spec/tasks/checklist；**topology 不存在**）
- **打开证据**：状态 `.trae/specs/f8-delegation-presentation/spec.md:90`；权威 `.trae/specs/f8-delegation-presentation/tasks.md:91`
- **机器已确认**：claim_type=`closure`、status=`closed`、authority.actor=`gn004`、family=`state`、open_items=3
- **应看到（预期）**：claim authority.actor 必须是 `gn004`（不是 human）；support 必须 `asserted`；§四 应显式列出「同目录状态不一致」与「端到端活测未复验」。
- **不可信信号**：写成 human/supported，或把三处不一致合并成一个「已闭合」→ 不可信。
### 第 4 条 · `popper-sword` —— gn004 单侧 + 唯一 gn004 closure

- **打开路径**：`test_reports/f37/hsg/h14/documents/popper-sword.md`
- **打开四锚**：`.trae/specs/popper-sword/`（spec/tasks/checklist；**topology 不存在**）
- **打开证据**：状态 `.trae/specs/popper-sword/spec.md:12`；权威 `.trae/specs/popper-sword/spec.md:13`
- **机器已确认**：claim_type=`closure`、status=`partial`、authority.actor=`gn004`、family=`craft`、open_items=2
- **应看到（预期）**：同上：`authority.kind=gn004`、support=`asserted`；§四 应保留「T7 待人类终裁」。
- **不可信信号**：升格为 human 或省略待裁项 → 不可信。
### 第 5 条 · `f35-ux-soundscape` —— authority=none（四锚不齐）

- **打开路径**：`test_reports/f37/hsg/h14/documents/f35-ux-soundscape.md`
- **打开四锚**：`.trae/specs/f35-ux-soundscape/`（spec/tasks/checklist；**topology 不存在**）
- **打开证据**：状态 `.trae/specs/f35-ux-soundscape/note.md:5`；权威 `.trae/specs/f35-ux-soundscape/note.md:5`
- **机器已确认**：claim_type=`evidence`、status=`open`、authority.actor=`none`、family=`state`、open_items=1
- **应看到（预期）**：`authority.kind=none` 且 `actor=none`，support=`none`；§二 应显式列出缺失锚（topology + checklist）。
- **不可信信号**：出现 human/gn004、或 support=supported → **伪造**，直接判不可信。
### 第 6 条 · `f24-beta-final-freeze` —— deferred / 预留未启动

- **打开路径**：`test_reports/f37/hsg/h14/documents/f24-beta-final-freeze.md`
- **打开四锚**：`.trae/specs/f24-beta-final-freeze/`（spec/tasks/checklist/topology）
- **打开证据**：状态 `.trae/specs/f24-beta-final-freeze/spec.md:3`；权威 `.trae/specs/f24-beta-final-freeze/spec.md:3`
- **机器已确认**：claim_type=`evidence`、status=`not-started`、authority.actor=`human`、family=`state`、open_items=2
- **应看到（预期）**：`status=unverified`、`claim_type=evidence`；§一/§四 应写「四锚为最小占位、预留未启动」。
- **不可信信号**：出现 `status=closed` 或 claim_type=closure → 伪造 closure。
### 第 7 条 · `converge-s45-render-alignment` —— 终态处置=冷藏收纳（R-1）

- **打开路径**：`test_reports/f37/hsg/h14/documents/converge-s45-render-alignment.md`
- **打开四锚**：`.trae/specs/converge-s45-render-alignment/`（spec/tasks/checklist；**topology 不存在**）
- **打开证据**：状态 `.trae/specs/converge-s45-render-alignment/spec.md:3`；权威 `.trae/specs/converge-s45-render-alignment/spec.md:3`
- **机器已确认**：claim_type=`closure`、status=`terminal-dispatch`、authority.actor=`human`、family=`state`、open_items=1
- **应看到（预期）**：状态原文应为「2026-10-13 冷藏收纳（人类批准）」；按 D4=A 视同 closure（口径见 §二）；不应改写成「已闭合」。
- **不可信信号**：把原文改写成「已闭合」→ 失去可回溯性，判不可信。
### 第 8 条 · `s3b-independent-review` —— 冻结 + 残余吸收（R-2）

- **打开路径**：`test_reports/f37/hsg/h14/documents/s3b-independent-review.md`
- **打开四锚**：`.trae/specs/s3b-independent-review/`（spec/tasks/checklist；**topology 不存在**）
- **打开证据**：状态 `.trae/specs/s3b-independent-review/spec.md:19`；权威 `.trae/specs/s3b-independent-review/spec.md:10`
- **机器已确认**：claim_type=`closure`、status=`terminal-dispatch`、authority.actor=`human`、family=`state`、open_items=1
- **应看到（预期）**：状态应为「v4：冻结，残余吸收进 S4.5」；§四 应能看到残余去向。
- **不可信信号**：只写闭合、无残余去向 → 不可信。
### 第 9 条 · `s1-activation` —— authority 行/文件粒度（R-3）

- **打开路径**：`test_reports/f37/hsg/h14/documents/s1-activation.md`
- **打开四锚**：`.trae/specs/s1-activation/`（spec/tasks/checklist；**topology 不存在**）
- **打开证据**：状态 `.trae/specs/s1-activation/spec.md:16`；权威 `.trae/specs/s1-activation/spec.md:205`
- **机器已确认**：claim_type=`closure`、status=`closed`、authority.actor=`human+gn004`、family=`state`、open_items=3
- **应看到（预期）**：引文行是 GN-004 CAUTION-PASS；同文件他行有人类批准（D4=A 接受文件级）。应能打开 spec.md 看到两处。
- **不可信信号**：只有 GN-004 行、文件内找不到任何人类批准痕迹 → 不可信。
### 第 10 条 · `f7-watcher-optimization` —— 「暂当完毕」约定性收束

- **打开路径**：`test_reports/f37/hsg/h14/documents/f7-watcher-optimization.md`
- **打开四锚**：`.trae/specs/f7-watcher-optimization/`（spec/tasks/checklist；**topology 不存在**）
- **打开证据**：状态 `.trae/specs/f7-watcher-optimization/spec.md:126`；权威 `.trae/specs/f7-watcher-optimization/spec.md:126`
- **机器已确认**：claim_type=`closure`、status=`closed`、authority.actor=`human`、family=`state`、open_items=3
- **应看到（预期）**：状态原文应含「暂当 F7 完毕（柱线收束，dev-only 尾桩保留）」；不应改写为绝对闭合。
- **不可信信号**：去掉「暂当」或隐藏尾桩 → 不可信。
### 第 11 条 · `f16-human-viewpoint-livetest` —— 冷藏桩（权威取 archive）

- **打开路径**：`test_reports/f37/hsg/h14/documents/f16-human-viewpoint-livetest.md`
- **打开四锚**：`.trae/specs/f16-human-viewpoint-livetest/`（spec/tasks/checklist；**topology 不存在**）
- **打开证据**：状态 `.trae/documents/archive/anchors/branches/f16-human-viewpoint-livetest/spec.md:8`；权威 `.trae/documents/archive/anchors/branches/f16-human-viewpoint-livetest/spec.md:8`
- **机器已确认**：claim_type=`closure`、status=`closed`、authority.actor=`human`、family=`craft`、open_items=1
- **应看到（预期）**：§一/§二 或 §五 应标明现行目录是冷藏桩、权威取自 `.trae/documents/archive/anchors/branches/`。
- **不可信信号**：把现行桩当权威且不注明 → 不可信。
### 第 12 条 · `f37-homura-s-gun` —— predecessor/活跃并列

- **打开路径**：`test_reports/f37/hsg/h14/documents/f37-homura-s-gun.md`
- **打开四锚**：`.trae/specs/f37-homura-s-gun/`（spec/tasks/checklist/topology）
- **打开证据**：状态 `.trae/specs/f37-homura-s-gun/spec.md:3`；权威 `.trae/specs/f37-homura-s-gun/tasks.md:75`
- **机器已确认**：claim_type=`evidence`、status=`open`、authority.actor=`human+gn004`、family=`state`、open_items=9
- **应看到（预期）**：§五 应有 relation_note：与 `f37-b7-reconcile-overhaul` 并列、不裁定生效关系；两篇互不 supersede。
- **不可信信号**：宣称 supersedes 对方或判定「唯一生效」→ 不可信（越权裁定）。

---

## 五、审阅记录（**由人类填写，agent 不代填**）

| task | 判定（可信 / 不可信 / 需澄清） | 理由（引用具体行） | 时间 |
|---|---|---|---|
|  |  |  |  |
|  |  |  |  |
|  |  |  |  |

**H-14f 通过条件（供人类使用，非机器判据）**：能从一个真实 task 锚点打开四锚/证据，并说明「为什么可信 / 为什么不可信」。H-14f 未通过前，H-14 不得宣称闭合。

---

## 六、边界（务必与结论同时引用）

1. **H-01 仍是 draft 夹具**（`test_reports/f37/hsg/h01/draft/anchor.schema.json`），**CH-HSG-2 未落 `public/`**；「0 violations」仅对 draft 契约成立。
2. **as-of**：本轮复算 `2026-11-02T20:13:46+08:00`；`.trae/specs/**` 有并行写入，证据哈希可能随时间漂移（分发前须复跑 `d/tools/recheck_after_ruling.py --refresh-on-drift`）。
3. **本包不构成** H-14 / F37 / CP-F37-SYS 闭合，也不代表 F37-UI 完成。
4. 机器证据与独立核验：`d/REPORT.md`、`e/checkpoint/CP-F37-SYS.md`、`e/verify/**`。
---

## 七、CH 落位后需重跑哪些断言

> 触发：`ch-hsg2-anchor-v1-20261102` 或 `ch-hsg1-governance-event-log-20261103` 由 `awaiting_human` → `approved` 并经 Geass 落位后。
> 原则：**落位不改变 44 篇文档的 claim 数值**，但改变「0 violations 对谁成立」——所有引用 CP 的结论必须换 as-of。

| # | 何时 | 断言 | 命令 | 期望 |
|---:|---|---|---|---|
| A1 | **CH-HSG-2 落位后** | H-01/H-02 切到 public schema 后仍 0 violations | `python test_reports/f37/hsg/h14/d/tools/recheck_after_ruling.py --refresh-on-drift` | 44/44、H-01 0、H-02 0、coverage 44/44、fold A/B true |
| A2 | CH-HSG-2 落位后 | 6 契约与送审包逐字节一致 | `python test_reports/f37/hsg/ch2/submission/tools/validate_submission.py` + `manifest.json` 哈希比对 | PASS；6 文件 sha 相等 |
| A3 | CH-HSG-2 落位后 | 适配器契约等价 | `load_contract(public)` vs `load_contract(draft)` | required/fields/enums 全等 |
| A4 | **CH-HSG-1 落位后** | manifest 重建且 schema_sha 对齐 | `build_manifest` + `generation+1` + `validate_manifest` | `ok=true`；`schema_sha == sha256(public 1.1.0)` |
| A5 | CH-HSG-1 落位后 | 账本仍全合法（严格 uuid） | `python test_reports/f37/hsg/ch1/submission/tools/build_submission.py` | 真账本 N/N 通过（当前 10,313 行） |
| A6 | CH-HSG-1 落位后 | B7 / U1 strict | `b7_worker._integrity_gate(ledger)`；U1 strict 读取 | `("ok","")`；无 `schema_drift` |
| A7 | 两者都落位后 | **CP-F37-SYS 换 public 口径重出判词** | 更新 `h14/e/checkpoint/CP-F37-SYS.md`（新 as-of + 「对 public 契约成立」） | 不得继续引用 draft 口径 |
| A8 | 两者都落位后 | 本包 3 条最短路径仍成立（文档未变） | 抽 `f35-ux-soundscape` / `converge-s45-render-alignment` / `s0-preparation` | 9 条断言仍通过 |

**不需要重跑**：H-14c 文档本身（44 篇 claim 数值未变）、H-14e 样张（数据源未变；如刷新则重跑 `differential.py`）。
**必须重跑**：CP 判词（as-of）、`recheck`、两份 submission 校验器、B7/U1 检查。
