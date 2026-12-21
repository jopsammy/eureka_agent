# H-14c · 44 篇真实 task 锚点文档生成（staging）· REPORT

> **性质**：文档生成 + 机械核验。**不宣称任何 task / H-14 / F37 / CP-F37-SYS 闭合**；不重新裁定 task 语义状态与权威。
> **写面**：`test_reports/f37/hsg/h14/documents/**`（44 篇）+ `test_reports/f37/hsg/h14/c/**` + `.trae/documents/20261101_模块0_F37_H14c任务锚点文档生成.md`（变更档，rules-6 例外）。未写 `.trae/specs/**`、`.eureka/**`、`.anchors/**`、`public/**`、`modules/**`、cherry；未启 dev / live / 共享核桥；未 git 提交。

---

## 一、三段交接

### (1) 工程过程

1. 读 H-14a（`inventory.json` 48 条）、H-14b（`classification.json` 44 条）、f37 `tasks.md §十六/§十七`、`spec.md §15`、`topology.md §十三/§十四`、H-01 draft schema、`templates/anchor_doc_template.md`、`core/scopes.yaml`、H-01/H-02 校验器源码。
2. 先写变更档（rules-6）→ 建生成器 `c/tools/gen_documents.py`（一次生成、两段式 `body_hash`）。
3. 单文档 smoke（3 篇，含 `authority=none` 与 `deferred` 两个边界）→ `check_h01` 0 violations、`anchor_validate` PASS。
4. 4 叶并行（`general`，写面互斥，按 H-14a 原分组 g1/g2/g3/g4 = 12/12/8/12）生成并各自自检 + 红先证。
5. lead 合并：44 篇文件集合核验、`merge_audit.py` 逐篇独立复算（body_hash / evidence hash / 映射守恒）、全量 `check_h01` + `anchor_validate`。

### (2) 交接状态

- **H-14c 文档生成：已闭合**（本 task 产出边界内：44 篇 × 1 block × 1 claim，两校验器 0 violations）。
- **H-14d 独立校验：未启动**；**H-14e：未启动**；**H-14 整体：未闭合**；**F37-SYS / CP-F37-SYS：未判定**。
- 三值：文档生成 = 已闭合；语义闭合裁定 = 当前不可判定（不属本 task）；人类签收 = 未发生。

### (3) 最终结果

| 项 | 数值 |
|---|---|
| 文档数 | **44 / 44**（`documents/*.md`，无多余文件） |
| 每文档 block 数 | **1**（44/44） |
| 每文档 claim 数 | **1**（44/44） |
| kind 计数 | closure **30** / evidence **13** / deferred **1** |
| family 计数 | state **36** / craft **5** / structural **3** |
| authority.kind | human **35** / gn004 **8** / none **1** |
| support_label | supported **35** / asserted **8** / none **1** |
| `check_h01.py --files 44` | **PASS**，violations **0** |
| `anchor_validate.py`（H-02，--timeout 120） | **PASS**，violations **0**（hash_recomputations 140） |
| `merge_audit.py` | **PASS**，problems **0** |

---

## 二、映射口径（可复算）

| 维度 | 取值 | 依据 |
|---|---|---|
| `scope` | `f37/homura-s-gun` | `core/scopes.yaml` 已注册 active，`allowed_path_prefixes` 含 `test_reports/f37/hsg/` |
| 文档清单 | H-14b `documents[]` 44 条 | 4 个空目录（f23-rules / f24-ac-skill / f25-prompt / f26-s-cluster）**不生成文档** |
| `claim_type` | closure 30 / evidence 14（13 evidence + 1 deferred） | H-14b kind 映射；deferred 不伪造 closure |
| `asserted_status` | `inventory.status_raw.value` **原文** | 不转述、不概括 |
| `status`（生命周期） | closed 30 / declared 13 / unverified 1 | `status_bucket_derived`：closed & terminal-dispatch→closed；open & partial→declared；not-started→unverified |
| `authority.kind` | human 35 / gn004 8 / none 1 | `authority_raw`：human & human+gn004→human；gn004→gn004；none→none |
| `authority.actor` | 保留 H-14a 原值（`human+gn004` / `human` / `gn004` / `none`） | 保留双源信息，不合并 |
| `support_label` | supported 35 / asserted 8 / none 1 | H-14b `authority_policy`：gn004 单侧**不得** supported |
| `valid_until` | `{dependency: <主证据 sha256>}` | 证据变更即需重评；闭合类不得永久有效（L-05 满足且非空泛） |
| `generation/supersedes/provenance` | 1 / null / declared | 首代显式声明 |

**明确未做（防伪造）**：

1. 未把 `gn004` 单侧 8 条（f8 / popper-sword / unfreeze / f25 / f26 / f27 / f28 / f29）写成 `human` 或 supported。
2. 未把 `f35-ux-soundscape` 的 `authority=none` 升格（claim 内 `kind=none, actor=none`，support=none）。
3. 未把 `f24-beta-final-freeze`（四锚最小占位）写成 `closed`/closure。
4. `authority.decided_at` = 本次映射声明时刻，**正文显式注明非原始裁决时刻**，原始裁决原文与 `file:line` 在每篇 §三引用。
5. 未把 `.trae/documents/**` 1,619 篇逐文件变成 claim；只作 `documents_refs` 正文引用（正文不参与声明语义、不计 hash）。

---

## 三、机械核验记录

| 检查 | 命令/产物 | 结果 |
|---|---|---|
| 文件集合 = 44 且无多余 | `c/tools/merge_audit.py` | 通过（missing=[] extra=[]） |
| 逐文档 block=1 / claims=1 | 同上 | 44/44 |
| `body_hash` 自算 = 声明 | 同上（剔除整块、LF 归一化） | 44/44 |
| evidence ref 存在 + sha256 相符 | 同上 | 140 条引用全部相符 |
| 映射守恒（claim_type/status/authority/asserted_status/support） | 同上 | 0 处偏差 |
| H-01 全量 | `c/h01_all.json` | PASS / 44 files / 0 violations |
| H-02 全量（L-01~L-08，cross-doc on） | `c/h02_all.json` | PASS / 44 files / 44 claims / 0 violations / block 0 / warn 0 |
| 分叶器械自检 | `c/gN/selfcheck.json` | 4/4 PASS |
| 分叶红先证 | `c/gN/red_first.json` | 4/4 红成立（正文变异 → `H01-BODYHASH`，exit 1；原文件绿） |

> 红先证说明：红侧只改**正文**不动 `anchor` 块，命中 `H01-BODYHASH`（exit 1）；绿侧原文件 exit 0。证明「body_hash 判据」非恒真。
> 器械自检说明：每叶均独立统计「文件数 / fence 行数 / claims 数 / body_hash 复算 / evidence 真哈希」，未以校验器单一输出代替观测动作。

---

## 四、产物

| 文件 | 内容 |
|---|---|
| `documents/<slug>.md` ×44 | 每篇：人类可读头部与正文（四锚存在性、证据 sha256、状态/权威原文引用、残余、关系）+ 文末唯一 `anchor` 块（1 claim） |
| `c/tools/gen_documents.py` | 生成器（README 式 docstring；只读证据、确定性输出） |
| `c/tools/merge_audit.py` | lead 合并审计（独立复算） |
| `c/assignments.json` | 4 叶分组清单（44 slug） |
| `c/g1..g4/{gen_result,h01,h02,selfcheck,red_first}.json` + `REPORT.md` | 各叶产出与自检 |
| `c/h01_all.json` / `c/h02_all.json` / `c/merge_audit.json` | 全量校验与合并审计 |
| `c/ledger.md` | 子代理 `task_id` 台账 |

---

## 五、未闭合 / 风险（显式）

1. **H-14d 未做**：本报告的两校验器结果为 **lead 自检**，不是独立校验；`CP-F37-SYS` 的 0 violations / coverage / 0 伪 SUPPORTED 终判须待 H-14d。
2. **契约面**：H-01 为 **draft**，未落 `public/`（CH-HSG-2 属 Geass 队列）。本批「0 violations」= 对 draft schema 成立，**不得**等同 public 契约终判。
3. **语义层不判定**：`status` 是生命周期映射，不是「task 是否真闭合」的语义裁定；`V` 分量不会因 `asserted_status` 自由文本自动转 `valid`（spec §5.4 语义不进谓词），这是设计内的诚实边界。
4. **f8 三处状态不一致**、**7 条冷藏桩（f16–f22）权威取 archive**、**f23 多轮重开**、**f37-b7 vs f37-hsg predecessor 关系**：本批按 H-14a/H-14b 登记口径并列抄录，**未消解**。
5. `authority.decided_at` 语义（映射时刻而非原始裁决时刻）已在每篇正文注明；若下游把该字段当原始裁决时间使用，属误用。

---

## 六、子代理台账（`task_id` 逐字）

| 组 | 角色 | `subagent_type` | `task_id` | 写面 | 状态 |
|---|---|---|---|---|---|
| g1 | 文档生成叶 | `general` | `ses_e68cbc554ffeNcvhbG3Jg1XG32` | `documents/`(12) + `c/g1/**` | 已完成 |
| g2 | 文档生成叶 | `general` | `ses_e68cbb478ffeaRBgUsUSDRH2rd` | `documents/`(12) + `c/g2/**` | 已完成 |
| g3 | 文档生成叶 | `general` | `ses_e68cba404ffexuM6rKONjKFwtZ` | `documents/`(8) + `c/g3/**` | 已完成 |
| g4 | 文档生成叶 | `general` | `ses_e68cb938affeh69pLDXBRnJf1Y` | `documents/`(12) + `c/g4/**` | 已完成 |

---

## 七、收口后追加：证据漂移与刷新（2026-11-02 04:31，append-only）

- **事件**：.trae/specs/f27-agent-cluster-tree/spec.md 于 2026-11-02T00:48:06 被**并行支线**改写（H-14c 生成时刻为 2026-11-01T21:32:33）。H-14d 的 d1 复跑发现 27-agent-cluster-tree.md 的 evidence 哈希过期（旧 sha256:49f0a449… vs 现 2fa9332d…），H-02 报 1×L-03。
- **处置**：lead 用同一确定性生成器（真实字节哈希）重新生成全部 44 篇 → merge_audit 0 problems → H-01 **PASS/0**、H-02 **PASS/0**（140 次哈希重算）。**未修改任何 .trae/specs/** 字节**。
- **影响**：44 篇的 ody_hash 与 evidence 哈希为刷新后新值；本报告 §一/§三 的「PASS」为刷新后复跑结果（c/h01_all.json / c/h02_all.json 已在刷新后重写）。
- **风险登记**：.trae/specs/** 处于并行改动中，任何「0 violations」都只在 as-of 时刻成立；CP-F37-SYS 已把它列为分发前残余监测项（见 e/checkpoint/CP-F37-SYS.md §四 D-1）。
- **终检**：lead 于 2026-11-02T07:10:05 复算 44 篇 / 44 blocks / 140 evidence refs（54 unique）/ **drift 0**。
