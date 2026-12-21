# H-14d · 独立校验（44 文档 · 证据 / 权威 / 折叠）· REPORT（lead 合并）

> **性质**：两叶**独立实现**（不复用 `h14/c/tools/*`、互不依赖）的对抗性核验 + lead 对账。**不宣称 task / H-14 / F37 / CP-F37-SYS 闭合**。
> **写面**：`test_reports/f37/hsg/h14/d/**`（d1 / d2 各写自己目录）+ 本合并报告 + `.trae/documents/20261101_模块0_F37_H14d独立校验.md`（变更档）。44 篇文档只读；未写 `.trae/specs/**`、`.eureka/**`、`.anchors/**`、`public/**`、`modules/**`、cherry；未启 dev/live/共享核桥；未 git。

---

## 一、三段交接

### (1) 工程过程

1. 先写变更档 → 派 2 叶并行（d1 机械+依据；d2 对抗+折叠），各写自研校验器。
2. d1：H-01/H-02 全量重跑 + 自写解析器（结构/body_hash/evidence）+ 依据核验 + coverage + 伪 SUPPORTED 计数。
3. d2：独立实现依据判据 → 构造 RED-A/RED-B 反事实副本 → `fold==replay`（批量/增量/乱序/重解析）+ 12 篇抽样。
4. **d1 发现外部漂移**：`f27-agent-cluster-tree/spec.md` 在 H-14c 收口后被改写（mtime `2026-11-02T00:48:06`），H-02 报 1×L-03。
5. lead 处置：重跑生成器（确定性、真实字节哈希）刷新 44 篇 → `merge_audit` 0 problems → H-01/H-02 全量 **0 violations**（行下有证）。
6. lead 对账两叶的差异标记（d1 6 needs_human_review + 1 closure_unbacked；d2 5 红），逐条归因为「词形/坐标精度/终态处置口径」，不掩盖。

### (2) 交接状态

- **H-14d 机械面：已闭合**（44 文档 / 0 violations / coverage 44/44 且每 family ≥1 / 0 伪 SUPPORTED / 0 伪造 authority / fold==replay 成立 / 反事实红先证成立）。
- **H-14d 语义面：已裁（文件级依据）**——人类 2026-11-02 裁 **D4=A**：R-1/R-2 终态处置**视同 closure** 依据；R-3 authority **接受文件级依据**（见 §五、§九）。
- **H-14e：机器面已闭合**（快照 + 样张 + 独立核验）；**CP-F37-SYS：机器绿 + 语义已裁 → 绿（残余登记见 `e/checkpoint/CP-F37-SYS.md`）**。

### (3) 最终结果

| 判据 | 结果 | 证据 |
|---|---|---|
| 44 文档（30 closure + 13 evidence + 1 deferred） | **44/44** | `c/merge_audit.json` |
| H-01 全量 | **PASS / 0 violations** | `c/h01_all.json`（刷新后） |
| H-02 全量（L-01~L-08，cross-doc on） | **PASS / 0 violations**（140 次哈希重算） | `c/h02_all.json`（刷新后） |
| coverage ≥43/44 且每 family ≥1 | **44/44**；state 36/36、craft 5/5、structural 3/3 | `d/d1/validate.json` |
| 0 伪 SUPPORTED | **0** | d1 + d2 双实现一致 |
| 0 伪造 authority | **0**（authority.kind/actor 与 H-14a 逐篇相等） | d1 `numbers.json` |
| 无依据 closure | **0 条伪造**；**2 条「终态处置」已由人类裁定视同 closure**（§五/§九） | d1（1 条）+ d2（2 条）+ 裁决 |
| fold == replay | **成立**（`(I,V,C,S)=(intact, unknown, complete, open(1))`，44 叶，I6 违规 0） | `d/d2/fold_replay.json` |
| 反事实红先证 | **成立**（RED-A 伪 authority / RED-B 无依据 closure 均判红；H-01 对二者仍 PASS） | `d/d2/red_first.json` |
| 器械自检 | 成立（44 读入 / 44 block / 140 哈希重算 / 折叠 ≥5 次 / 注册表 30 名） | `d/d1/selfcheck.json`、`d/d2/selfcheck.json` |
| 抽样复核 | **12/12 命中** | `d/d2/sampling.md` |

---

## 二、外部漂移事件（H-14c 收口后）

| 项 | 值 |
|---|---|
| 受影响文件 | `.trae/specs/f27-agent-cluster-tree/spec.md` |
| 改写时刻（文件 mtime） | `2026-11-02T00:48:06`（晚于 44 文档生成时刻 `2026-11-01T21:32:33`） |
| 文档内旧声明哈希 | `sha256:49f0a449…`（d1 报告，`d/d1/h02_all.json` 1×L-03） |
| 当前真实哈希 | `sha256:2fa9332d5282e7a0abdd1a71d906fdd82c8bc757631d1266090e8cb6a7dcf0f2` |
| 处置 | lead 重跑确定性生成器刷新 44 篇（真实字节哈希），`merge_audit` problems 0；H-01/H-02 全量复跑 **PASS / 0 violations** |
| 归因 | **外部并发写入**（他人/他支线改真实锚点），**不是** H-14c 伪造，也不是 d1 误报 |
| 风险 | 只要 `.trae/specs/**` 仍被并行改动，哈希随时可能再次过期 → CP-F37-SYS 必须记录「校验 as-of 时刻」，并把「证据漂移」列为 S5 残余监测项 |

> 处置**不修改**任何 `.trae/specs/**` 字节；只重算文档侧声明哈希。

---

## 三、两叶结论差异对账（逐条归因，不掩盖）

| slug | d1 标记 | d2 标记 | lead 归因 | 处置 |
|---|---|---|---|---|
| `converge-s45-render-alignment` | `closure_unbacked`（状态行无闭合词） | `closure_unbacked` | 状态原文=「2026-10-13 **冷藏收纳（人类批准）**」= **终态处置**，非「任务完成」；H-14b 已登记 `blockers=["terminal-dispatch: 2026-10-13 冷藏收纳"]` | 记 **口径残余 R-1**（终态处置是否视同 closure），呈人类 |
| `s3b-independent-review` | — | `closure_unbacked` | 状态=「v4：**冻结，残余吸收进 S4.5**」+ 人类裁定原文 = 终态处置 | 记 **口径残余 R-2**（同上） |
| `s1-activation` | `needs_human_review`（同行含否定形，经判读为「有条件闭合」） | `authority_unbacked`（引文坐标落在 GN-004 行） | 权威原文行 = GN-004 CAUTION-PASS；人类批准在**同文件他行**（H-14a 审计为 human+gn004）。属**行级坐标精度**，非伪造 | 记 **口径残余 R-3**（authority 依据按行 vs 按文件），呈人类 |
| `f12-anchor-system` | — | `authority_unbacked` | 引文含「V1~V4 **已获批**」= 人类批准词形变体，d2 词表未覆盖 | **判据假红**（词表），不改文档 |
| `f7-watcher-optimization` | `needs_human_review` | `closure_unbacked` | 引文含「**人类裁定**…**暂当 F7 完毕**」= 人类收束词形变体 | **判据假红**（词表），不改文档 |
| `converge-s3a-runtime` / `f13-infra-sweep` / `f14-session-abstraction` / `f8-delegation-presentation` / `s0-preparation` | `needs_human_review` | — | d1 启发式把「旧口径引文 / 否定之否定」误当否定；逐条判读后**否定不指向本 task 未闭合** | 登记为**已判读无害**（不改文档） |

**对 d2 `red_nonvacuous=false` 的说明（如实登记）**：该布尔是 d2 自设的**更严**守门（要求「原 44 在它自己的严词表下全绿」）。本批原 44 在 d2 严词表下有 5 条标记；经上表归因，其中 2 条为终态处置口径（R-1/R-2）、1 条为行级坐标（R-3）、2 条为纯词形假红。**任务书要求的反事实红（RED-A / RED-B 必须被判红）已成立**，且 H-01 对两副本仍 PASS 的事实证明「结构绿 ≠ 依据成立」，判据不可被 schema 替代。
> 结论：d2 的 `red_nonvacuous=false` **不等于**判据恒真；它是「严判据 vs 术语覆盖率」的校准差，已逐条留证（`d/d2/tmp/basis_orig_probe.json`）。

---

## 四、反事实红先证（原文摘要）

| 案 | 构造 | H-01 | 自写依据判据 | 结论 |
|---|---|---|---|---|
| RED-A | `f35-ux-soundscape`（authority `none`）改成 `kind=human, actor=human`（源证据无人类批准） | **PASS / exit 0**（schema 不管语义） | **RED**（`authority_unbacked`） | 判据有区分力 |
| RED-B | `f25-eureka-planning-system`（evidence/gn004/未闭合）改成 `closure + closed + human + 已闭合` | **PASS / exit 0** | **RED**（`closure_unbacked` + `authority_unbacked`） | 判据有区分力 |
| GREEN | 原 44 篇 | PASS | 46 条依据边界判定（44 + 2 反事实副本外的对照） | 见 §三（5 条已归因） |

> 器械自检：两副本字节与原文件**不同**（`c509bdae… ≠ 33a17755…`；`7cb568dd… ≠ f1f0243b…`），证明红来自注入而非观测失败。

---

## 五、口径残余（**已裁**：2026-11-02 人类 D4=A）

> **人类裁决原文（逐字）**：**「D4=A：R-1/R-2 终态处置视同 closure 并补口径说明；R-3 authority 接受文件级」**。
> 落裁**不改物证**：44 篇文档的 `status` / `authority` 数值、以及 closure 计数（30/13/1）**全部不变**；裁决以「口径说明」形式落在本文件、CP 输入与 f37 四锚。

| # | 残余 | 影响 | 裁决 | 落裁说明 |
|---|---|---|---|---|
| **R-1** | `converge-s45-render-alignment`：终态处置（2026-10-13 冷藏收纳，人类批准）是否可作为 `closure` 依据 | 「30 closure」中 1 条的语义成立性；不影响 0 violations / fold / support | **A：视同 closure** | **口径**：终态处置（冷藏收纳 / 冻结 / 吸收）在**有显式人类批准**时视同 closure 依据；该 task 的 `claim_type=closure`、`status=closed`、`authority.kind=human` 保持不变。原文见每篇 §三（`status_raw` 逐字引用）。 |
| **R-2** | `s3b-independent-review`：v4 冻结 + 残余吸收进 S4.5 是否视同 closure | 同上 | **A：视同 closure** | 同上口径；冻结与残余吸收均有显式人类裁定原文（`spec.md:10`）。 |
| **R-3** | authority 依据粒度：按**行**（引文行）还是按**文件**（同文件他行的人类批准） | 1 条（`s1-activation`）的溯源精度 | **A：接受文件级** | **口径**：`authority.kind` 的依据以**文件级**为准（被引用文件确实含人类批准标记）；引文行落在 GN-004 行仅作「摘录坐标」，不否定文件级依据。`s1-activation` 数值不变。 |

> 三项均**不影响**「0 伪造 authority / 0 伪 SUPPORTED / 0 无依据 closure（伪造义）」的机器结论；判据层面仍要求「文件级有依据」，不接受无依据的 authority/closure。

---

## 六、产物

| 路径 | 内容 |
|---|---|
| `d/d1/REPORT.md` + `validate.json` / `numbers.json` / `selfcheck.json` / `h01_all.json` / `h02_all.json` / `fault_injection.json` / `freshness.json` / `tools/*.py` | d1 独立机械与依据核验 |
| `d/d2/REPORT.md` + `red_first.json` / `fold_replay.json` / `sampling.md` / `selfcheck.json` / `tools/*` / `tmp/*` | d2 对抗红先证 + 折叠 + 抽样 |
| `c/h01_all.json` / `c/h02_all.json` / `c/merge_audit.json` / `c/gen_result_all.json` | 漂移刷新后的全量复跑（lead） |
| `d/REPORT.md` | 本文件 |

---

## 七、未闭合 / 风险（显式）

1. **R-1 / R-2 / R-3 已裁（D4=A，2026-11-02）**：终态处置视同 closure、authority 接受文件级；物证未改，口径见 §五/§九。
2. **证据漂移**：`.trae/specs/**` 处于并行改动中；本轮 0 violations 只在 as-of 时刻成立（`2026-11-02T04:32` 量级）。CP 与后续 UI 消费必须记录同一 as-of，并在分发前复跑。
3. **H-01 为 draft schema**：0 violations 是对 draft 成立，不等于 `public/` 契约终判（CH-HSG-2 未落）。
4. 两叶判据均为**启发式文本判据**（词表 + 否定检测），不是语义裁判；已按 spec §5.4「语义不进谓词」定位为辅助核验，不作为闭合判决。
5. 未做 live / dev / 共享面复测；本报告不覆盖运行期行为。

---

## 八、子代理台账（`task_id` 逐字）

| 叶 | 角色 | `subagent_type` | `actual_agent_id` | 写面 | 状态 |
|---|---|---|---|---|---|
| d1 | 独立机械与依据核验 | `general` | `ses_e6838c0c8ffeV3NEoPB5owmNkz` | `d/d1/**` | 已完成 |
| d2 | 对抗红先证 + fold==replay + 抽样 | `general` | `ses_e68389e49ffevszogKN6A4i4T7` | `d/d2/**` | 已完成 |

---

## 九、落裁与复算（2026-11-02 人类 D4=A，append-only）

### 9.1 裁决原文（逐字）

> **「D4=A：R-1/R-2 终态处置视同 closure 并补口径说明；R-3 authority 接受文件级」**

**不变项（硬约束，已核）**：44 篇文档的 `status` / `authority` / `claim_type` 数值**零改动**；closure 计数仍为 **30**，evidence **13**，deferred **1**。裁决仅以口径说明落纸（本文件 §五、`e/checkpoint/CP-F37-SYS.md`、f37 四锚）。

### 9.2 复算（同一 as-of）

| 项 | 值 |
|---|---|
| as-of（脚本起止） | `2026-11-02T20:13:46+08:00` → `2026-11-02T20:13:48+08:00`（复算 as-of） |
| 44 文档 | **44/44**，逐篇 sha256 见 `recheck_after_ruling.json.document_hashes` |
| 文档集合聚合哈希 | `sha256:8ef609e53d47ac90f977f4e3c62495833a981e48f6995904a50c7863c3239275`（按 slug 升序 `<slug>\t<file_sha256>\n` 做 SHA-256） |
| 证据漂移 | **0**（140 refs / 54 unique，逐个重算真实字节哈希） |
| 漂移刷新 | 请求了 `--refresh-on-drift`；`drift_before=0` → **未触发刷新**，`drift_after=0` |
| H-01 | **PASS / 44 files / 0 violations** |
| H-02 | **PASS / 44 files / 44 claims / 0 violations**（140 次哈希重算） |
| 计数 | documents 44；kind closure 30 / evidence 13 / deferred 1；family state 36 / craft 5 / structural 3；authority.kind human 35 / gn004 8 / none 1；authority.actor human+gn004 22 / human 13 / gn004 8 / none 1 |
| coverage | **44/44**（state 36 / craft 5 / structural 3） |
| 伪 SUPPORTED | **0** |
| 伪造 authority | **0**（含文件级标记检查） |
| fold==replay | 口径 A（原始 `asserted_status`）**true**：`(intact, unknown, complete, open(1))`；口径 B（显示归一化）**true**：`(intact, valid, complete, open(1))`；44 叶、I6 违规 0 |
| 器械自检 | files_read 44 / anchor_blocks 44 / parse_problems 0 / evidence_refs 140 / hashes_recomputed 140 / fold_runs 2 |
| 判词 | **PASS**（`recheck_after_ruling.json.verdict`） |

### 9.3 复算红先证（两跑，`recheck_red_first.json`）

| 案 | 构造 | 观测 | 结论 |
|---|---|---|---|
| **RED-1** | 复制 1 篇到 `d/tmp/recheck_red/body/`，**只在正文**追加一行 | H-01 exit 1，命中 `H01-BODYHASH`（1 violation） | **红成立** |
| **RED-2** | 复制 1 篇到 `d/tmp/recheck_red/evhash/`，把 `evidence[0].hash` 改成 `sha256:000…0` | 漂移检测 **1 条**（declared `000…` vs real `983588dd…`） | **红成立** |
| GREEN | 原 44 篇 | drift 0、H-01 PASS/0、H-02 PASS/0 | 绿成立 |

器械自检：两份副本字节均与原文件**不同**（`body_copy_differs_from_source=true`、`evash_copy_differs_from_source=true`），证明红来自注入而非观测失败。

### 9.4 边界（必须与 CP 同口径）

- **H-01 仍为 draft 夹具**：`test_reports/f37/hsg/h01/draft/anchor.schema.json`，**CH-HSG-2 未落 `public/`**（Geass 队列）。
- 因此本轮全部「0 violations」**仅对 draft schema + 本地 `scopes.yaml` 成立**，**不等于**公共契约终判；`public/schema/**` 一旦落位，须按 s0601 重新对表复跑。
- 证据漂移是**持续性**风险：`.trae/specs/**` 有他支线并行写入；任何「0 violations」只在 as-of 时刻成立。
