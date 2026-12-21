# H-14d · d2 · 对抗性红先证 + fold==replay + 抽样复核

> **角色**：F37 · H-14d 叶 **d2**（独立校验叶，与 d1 并行、互不依赖）。
> **独立性声明**：本叶**未 import、未复制** `test_reports/f37/hsg/h14/c/tools/*` 的任何代码，**未依赖 d1 的任何产物**；判据与 fold 重建均为本叶自写（`d2/tools/`）。对 `h14/c/**` 的中间 JSON **零读取**（仅 `a/inventory.json`、`b/classification.json` 两个映射口径来源为只读输入）。
> **写面**：仅 `test_reports/f37/hsg/h14/d/d2/**`。44 篇原文档、`h14/c/**`、`h14/d/d1/**`、`.trae/**`、`.eureka/**`、`.anchors/**`、`public/**`、`modules/**`、cherry **零写入**；未启 dev/live/共享核桥，未用 git/网络/可见窗；全部脚本内建 120–240s deadline，单次运行实测 < 1s。

---

## 〇、三段交接

### (1) 工程过程

| # | 动作 | 产物 | 状态 |
|---|---|---|---|
| 1 | 只读侦察：44 篇文档 / `a/inventory.json`（48 条，4 条空目录被 H-14b 排除）/ `b/classification.json` / 折叠实现 `core/api.py`·`core/state_vector.py` / H-01 校验器 CLI | — | 完成 |
| 2 | 自写解析 + 依据判据 + 折叠重建工具（`tools/d2util.py`、`basis_check.py`、`fold_replay.py`、`sampling.py`、`selfcheck.py`） | `d2/tools/*.py` | 完成 |
| 3 | 反事实副本 RED-A / RED-B + 两跑（H-01 × 自写判据） | `d2/tmp/red-a-*.md`、`d2/tmp/red-b-*.md`、`d2/red_first.json` | 完成 |
| 4 | 原 44 篇依据判据基线 + H-01 基线 | `d2/tmp/basis_orig.json`、`d2/tmp/h01_original44.json` | 完成 |
| 5 | fold == replay（a/b/c/d 四组） | `d2/fold_replay.json` | 完成 |
| 6 | 抽样复核 12 篇 | `d2/sampling.md`、`d2/tmp/sampling.json` | 完成 |
| 7 | 器械自检 | `d2/selfcheck.json` | 完成 |

### (2) 交接状态

- **红先证（判据非空转）**：**当前不可判定**——`red_nonvacuous = false`。RED-A / RED-B 均正确判红，但**原 44 篇并非全绿（39 绿 / 5 红）**，触发任务书「任一不成立 → 记当前不可判定并上报，不得报绿」。
- **fold == replay**：**已闭合**（`fold_equals_replay = true`，四组校验全通过）。
- **抽样复核**：**已闭合**（12/12 命中）。
- **器械自检**：**已闭合**（12/12 checks 通过）。

### (3) 最终结果

| 项 | 结论 |
|---|---|
| RED-A（伪 authority） | H-01 **exit 0 / PASS / violations=[]**（如实记录：schema 不管语义）；自写判据 **RED**（`authority_unbacked`） |
| RED-B（无依据 closure） | H-01 **exit 0 / PASS / violations=[]**；自写判据 **RED**（`closure_unbacked` + `authority_unbacked`） |
| 原 44 篇（自写判据） | **39 GREEN / 5 RED**（明细 §1.5） |
| `red_nonvacuous` | **false** |
| fold == replay | **true**，`(I,V,C,S) = (intact, unknown, complete, open(1))`，44 叶，I6 违规 0 |
| 抽样 | **12/12** 命中 |
| 器械自检 | 44 文档 / 44 claim / 44 次 body_hash 重算（44 命中）/ 折叠执行 5 次 / 副本可读且字节不同 |

---

## 一、反事实红先证（两跑）

### 1.1 副本构造（只改 `anchor` 块字段，正文未动）

| 案 | 副本 | 原文件 | 变更（仅 `anchor` 块内） |
|---|---|---|---|
| RED-A | `tmp/red-a-f35-ux-soundscape.md` | `documents/f35-ux-soundscape.md`（`authority.kind=none, actor=none`） | `authority.kind="human"`、`authority.actor="human"`（其余键含 `decided_at` 原样保留） |
| RED-B | `tmp/red-b-f25-eureka-planning-system.md` | `documents/f25-eureka-planning-system.md`（`claim_type=evidence, status=declared, authority.kind=gn004`） | `claim_type="closure"`、`status="closed"`、`authority.kind="human"`、`authority.actor="human"`、`asserted_status="已闭合"` |

- 源证据不足（事实核对，均逐字读取）：
  - f35 源状态 = `三值总标：未闭合（设计面已闭合；验证面未闭合；裁决面未裁）`（`.trae/specs/f35-ux-soundscape/note.md:5`），源权威 = `none`（quote=`裁决面未裁`），**任务内无任何人类批准**。
  - f25 源状态 = `三值：四锚 = 未闭合（v2 已修正）。`（`.trae/specs/f25-eureka-planning-system/spec.md:202`），源权威 = `gn004`（quote=`T1 已执行 = 警示放行，无 HARD`），未闭合项含「12 工作包（P1-3/T1-3/H1-3/C1/I1-2）= 未开始」。
- **正文未动 ⇒ body 未变 ⇒ 原 `body_hash` 仍成立**（这也是 H-01 仍 PASS 的直接原因之一，非偶然）。
- 字节证据（`d2/red_first.json.byte_identity`）：
  - RED-A copy `c509bdae…71fb` ≠ orig `33a17755…feeb`（`differs=true`）
  - RED-B copy `7cb568dd…31d5` ≠ orig `f1f0243b…0625`（`differs=true`）

### 1.2 两跑表（含 H-01 对副本仍 PASS 的事实）

| 案 | 命令 | H-01 exit | H-01 verdict | H-01 violations | 自写依据判据 | 命中原因 | 预期 |
|---|---|---|---|---|---|---|---|
| RED-A | `python test_reports/f37/hsg/h01/tools/check_h01.py --files <副本> --json-out …` | **0** | **PASS** | `[]` | **RED** | `authority_unbacked` | 红 ✅ |
| RED-B | 同上 | **0** | **PASS** | `[]` | **RED** | `closure_unbacked`（+`authority_unbacked`） | 红 ✅ |
| 原 44 | 自写判据（`basis_check.py`） | — | — | — | **39 绿 / 5 红** | 见 §1.5 | 全绿 ❌ |

> **如实记录**：H-01 对**两个伪声明副本都判 PASS（violations=0）**。这不是 H-01 的缺陷——它的职责是 schema/结构/`body_hash`/标签级校验，**不承担依据（grounding）语义**。这正是红先证要分离的两层：**结构绿 ≠ 依据成立**。
> 同一 H-01 对**原 44 篇**也是 `PASS / files=44 / violations=0`（`tmp/h01_original44.json`）——即 H-01 在原 44 与伪副本上**完全不可区分**，依据层必须另行判定。

### 1.3 判据定义（**启发式，声明：不做语义裁判**）

锁定于 `d2/tools/d2util.py`（探针前即定稿，非事后调参）：

- **证据文本**：取 `inventory` 的 `authority_raw.quote`（权威）/ `status_raw.value`（状态）；`path:line` 作为**坐标**另行探针（存在性 / 行号在界 / 逐字包含）。
  - 理由：H-14a 的 `quote` 多为**节选/跨行摘录**，逐字不等于所在行全文；坐标与文本分离更贴合其记录形态（见 §3 抽样：44/44 quote 与 value 均在源文件中逐字出现，但仅 26/44 / 29/44 恰好落在被引行本身）。
- **authority**：
  - `kind=human` → 文本须含 `人类 / 批准 / 裁决 / 确认 / 签收` 之一；
  - `kind=gn004` → 文本须含 `GN-004 / 独立审查 / 警示放行 / 审查结论` 之一；
  - `kind=none` → `actor` 必须为 `none`。
- **非空转所必需的否定形剥离**（本次实测得出的必要条款）：先剥离否定形短语（`裁决面未裁`/`未裁决`/`未裁`/`待裁`/`未批准`/`待批准`/`未经批准`/`未确认`/`未签收`/`无人类` 等）再匹配正标记。
  - 依据：RED-A 的引文 `裁决面未裁` **字面含「裁决」二字**却断言「未裁」；不剥离否定形，判据会把「未决」读成「人类已裁决」→ **必假绿**。该条款由 RED-A 反向逼出，已在 §1.4 单测中固定。
- **closure**（仅 `claim_type=closure`）：状态文本须含正闭合标记（`已闭合 / 闭合 / 暂当完毕`）**剥离否定形**（`未闭合 / 未开始 / 未达成`）后仍成立；正负**同时存在** → 记 `needs_human_review`；只有否定形或全无 → `closure_unbacked`。

### 1.4 判据非恒真单测（写在 `selfcheck.json.observations.control_*`）

| 控制 | 期望 | 实测 |
|---|---|---|
| 同一文本 `裁决面未裁` + `kind=none,actor=none` | 通过 | 通过 |
| 同一文本 + `kind=human,actor=human` | 失败 | 失败 |
| 追加 1 字节后 sha256 比较 | 不同 | 不同 |
| `path:99999` 行号探针 | 越界被拒 | `in_range=false` |

### 1.5 原 44 篇：5 例被标记（**本叶的核心发现**）

39 绿 / 5 红。5 例按**性质**分三类（分类由本叶人工阅读完成，非机器判定）：

| # | 文档 | claim_type | 命中 | 被引证据（逐字） | 性质判断 |
|---|---|---|---|---|---|
| 1 | `converge-s45-render-alignment` | closure | `closure_unbacked` | `本伞（…）已于 2026-10-13 冷藏收纳（人类批准）` | **实质**：状态是「冷藏收纳/归档」，无闭合字样；`inventory` 自记 `terminal-dispatch: 2026-10-13 冷藏收纳`，即 closure 由归档**语义**承接 |
| 2 | `s3b-independent-review` | closure | `closure_unbacked` | `2026-08-31 v4：冻结，残余吸收进 S4.5` | **实质**：状态是「冻结 + 残余吸收」；`inventory` 记 `terminal-dispatch: 冻结/残余吸收进 S4.5`，闭合靠「S4.5 闭合等价承接」 |
| 3 | `s1-activation` | closure | `authority_unbacked` | `T3（定稿，2026-08-11）：GN-004 复审结论：CAUTION-PASS（警示放行 → 有条件闭合）…` | **实质（坐标选择）**：`authority_raw.evidence` 指向 `spec.md:205`（纯 GN-004 结论行）；人类闭合审查通过记在 `:204` 等邻行，被引证据本身不含人类标记 |
| 4 | `f12-anchor-system` | closure | `authority_unbacked` | `…V1~V4 已获批…` | **词形边界**：`已获批` ≈ `批准`，不在锁定词表（`批准`）内 |
| 5 | `f7-watcher-optimization` | closure | `closure_unbacked` | `暂当 F7 完毕（柱线收束，dev-only 尾桩保留）` | **词形边界**：`暂当 F7 完毕` 与词表 `暂当完毕` 中间插入 `F7`；`inventory` 自己即记作 `status_raw=暂当完毕` |

**敏感性变体**（仅作观察，不替换锁定判据）：把 `获批/认可` 并入 human 词表、`完毕` 并入 closure 词表后，标记数 **5 → 3**，剩余正是 #1/#2/#3 三例实质项。两个口径**都到不了 0**，故 `red_nonvacuous=false` 不是单一口径的偶然。

**为什么这不是「判据太严」一句话可打发**：4/5 例的 `inventory` 自身就已经把它们标成 `terminal-dispatch` 或加了限定标签（`冻结/残余吸收`、`冷藏收纳`、`暂当完毕（约定性收束，非绝对闭合）`）；即 **H-14a 已登记这些不是「标准闭合」**，而 H-14c 的文档仍把 `claim_type` 写成 `closure`、`status` 写成 `closed`。判据与实体的张力落在 **mapping 口径**，不在文本。

---

## 二、fold == replay（从 44 篇重建）

### 2.1 重建口径（**未读 `h14/c` 任何中间 JSON**）

直接解析每篇 `documents/*.md` 的唯一 `anchor` 块构造 `AnchorLeaf`（`core.api.AnchorLeaf`）：

- `anchor_id` = `claim.id`；`generation` = 1；`scope` = 文档块内 `scope`（44 篇同为 `f37/homura-s-gun`）；
- `subject_kind/subject_id` ← `claim.subject`；`claim_type` / `asserted_status` / `status` / `provenance` / `asserted_at` / `body_hash` ← 文档；
- `content_hash` = **本叶自定义规范化**：去掉 `body_hash` → `json.dumps(claim, sort_keys=True, ensure_ascii=False, separators=(',',':'))` → UTF-8 → `sha256` → `"sha256:<hex>"`；
- `evidence` / `authority` / `valid_until` / `claim` 原样透传。

### 2.2 结果（`d2/fold_replay.json`）

| 校验 | 内容 | 结果 |
|---|---|---|
| a | `StateVectorFolder().from_leaves(leaves)` == `replay_state(leaves)` | ✅ 逐分量相等 `(intact, unknown, complete, open(1))` |
| b | 增量 fold：逐叶 `join(acc, from_leaves([leaf]))` 累积 == 一次批量 | ✅ 相等（44 叶、88 次 join） |
| c | 乱序不变性（4 种顺序：原序 / 反序 / 固定种子 20261102 随机 / 按 anchor_id 排序） | ✅ 四序同值且均等于批量 |
| d | 事实记录 | 叶数 **44**；`(I,V,C,S) = (intact, unknown, complete, open(1))`；I6 唯一性违规 **0**（44 个 I6 key，互不相同） |

- `fold_equals_replay = true`；脚本内实际折叠调用 **94 次**（远大于要求的 5 次）。
- 分布事实：`status` = `closed` 30 / `declared` 13 / `unverified` 1；`claim_type` = `closure` 30 / `evidence` 14。
- **解释**：`V=unknown` 是 `state_vector` 的既有语义（`V_VALID_ASSERTIONS` 只认 `supported/valid/ok/closed/已闭合/通过` 这类**短断言**，而本语料的 `asserted_status` 是整句中文原文，不匹配枚举）——**不是缺陷，是口径边界**；`S=open(1)` 因含 `declared`（open 优先于 settled）。
- 附带：44 篇 `body_hash` 独立重算 **44/44 与声明一致**（H-01 亦独立给出同一结论）。

---

## 三、抽样复核（12 篇，`d2/sampling.md`）

- **固定规则**：44 slug 字典序排序后取 12 个等距位点 `index = round(i*43/11)`，i=0..11 → `[0,4,8,12,16,20,23,27,31,35,39,43]`（等价「每 4 篇取 1，凑满 12」）。
- **判定项**：①源文件存在 ②引用行号在界 ③`authority_raw.quote` 与 `status_raw.value` 在该源文件中**逐字出现**。
- **结果：12/12 命中**（`all_hit=true`）。
- 次列观察（不计入判定）：quote 恰好落在被引行 = 7/12，status value 恰好落在被引行 = 7/12 → 佐证 §1.3「quote 是节选/跨行摘录，坐标与文本须分离」的判断；全语料层面为 26/44 与 29/44。

---

## 四、器械自检（`d2/selfcheck.json`，12/12 通过）

| 观测动作 | 计数 / 证据 | 判据 |
|---|---|---|
| 实际读取文档 | **44**（总字节 316,571；min 6,163 > 0） | = 44 |
| 实际解析 claim | **44**；distinct `anchor_id` = **44**；单 anchor 块文档 = **44** | = 44 |
| 实际重算 `body_hash` | **44** 次（44 命中声明值） | > 0 |
| 副本确实被读到且与原文件不同 | RED-A/RED-B 均 `differs=true`、`claims_parsed=1`、回读字段 = 注入值（`authority.kind=human`、`claim_type=closure`、`status=closed`） | 全真 |
| fold 实际执行次数 | **5**（3×batch + 1×replay + 1×reversed… 记录 5 条运行） | ≥ 5 |
| 判据非恒真控制 | 同文本 `kind=none` 通过 / `kind=human` 失败；追加字节后 hash 变化；越界行号被拒 | 全真 |
| 折叠结果一致性 | 5 次运行 `(I,V,C,S)` 完全相同 | 全真 |

> 说明：`fold_replay.py` 内部另有 94 次实际折叠调用（§2.2），`selfcheck` 只再抽样 5 次作独立复核，两者不冲突。

---

## 五、未闭合项 / 上报项

1. **【上报 · 需裁决】原 44 篇 5 例依据标记**——本叶判据对 5 篇判红（§1.5）。按任务书判定式，此项直接导致 `red_nonvacuous=false` 与「当前不可判定」。需裁决的是**归属**（三选一，非本叶可自裁）：
   - (a) 判定 H-14a/b/c mapping 口径缺陷（`terminal-dispatch` 的归档/冻结被写成 `closure`+`closed`；`s1` 的 authority 坐标选到 GN-004 行）→ 回 H-14 修正后重跑；
   - (b) 判定 `terminal-dispatch / 等价承接` 语义应被闭合法接受 → 需显式写入判据词表（属**规则语义**变更，不在本叶权限内）；
   - (c) 判定 5 例为可接受残余并登记（指定是否需在 H-14f 人类审阅中逐条确认）。
2. **【口径边界 · 非缺陷】** `V=unknown`：`asserted_status` 为整句原文，不匹配 `state_vector` 的短断言枚举；若要 `V` 有判别力，需契约层决定「是否引入整句语义判定」——属语义裁判，超出本叶（且与「启发式不做语义裁判」相冲突）。
3. **【未测】** 未跑 `check_h02`（不在本叶任务书范围）；未对副本跑 H-02。
4. **【未测】** 未做 `terminal-dispatch` 专项语义判定（仅记录事实）。

---

## 六、三值结论

| 项 | 三值 | 依据 |
|---|---|---|
| **红先证（判据非空转）** | **当前不可判定** | `red_nonvacuous = false`：RED-A 红 ✅、RED-B 红 ✅、**原 44 非全绿（39/5）** ❌ |
| fold == replay | **已闭合** | a/b/c/d 全通过；`(I,V,C,S)=(intact,unknown,complete,open(1))`；44 叶；I6=0 |
| 抽样 12 篇 | **已闭合** | 12/12 命中 |
| 器械自检 | **已闭合** | 12/12 checks pass |

**不得报绿**：依任务书「`red_nonvacuous = (RED-A 红) and (RED-B 红) and (原 44 全绿)`，任一不成立 → 该案记『当前不可判定』并上报，不得报绿」。本叶据此记**当前不可判定**，并把 §1.5 的 5 例与 §5 的裁决选项交回 lead。

**可确定的子结论（不越权）**：
- 依据判据**不空转**：两个伪副本均被判红，且允许失败的原因正确（`authority_unbacked` / `closure_unbacked`）。
- H-01 对伪副本仍 **PASS** 且与原 44 不可区分——**结构绿不能替代依据判定**，这一事实已坐实。
- 折叠一致性（fold/replay/增量/乱序）在 44 叶、0 I6 违规下**成立**。

---

## 七、复算命令（全部 < 1s，均在本机离线）

```text
python test_reports/f37/hsg/h14/d/d2/tools/red_first.py     # 重建副本 + 两跑 → d2/red_first.json
python test_reports/f37/hsg/h14/d/d2/tools/basis_check.py --label orig44 --out test_reports/f37/hsg/h14/d/d2/tmp/basis_orig.json
python test_reports/f37/hsg/h14/d/d2/tools/fold_replay.py   # → d2/fold_replay.json
python test_reports/f37/hsg/h14/d/d2/tools/sampling.py      # → d2/sampling.md
python test_reports/f37/hsg/h14/d/d2/tools/selfcheck.py     # → d2/selfcheck.json
python test_reports/f37/hsg/h01/tools/check_h01.py --files <副本> --json-out <out>
```

## 八、产物清单

| 路径 | 内容 |
|---|---|
| `d2/red_first.json` | 两跑明细（H-01 exit/verdict/violations、自写判据 findings、原 44 标记、字节哈希、判定式） |
| `d2/fold_replay.json` | a/b/c/d 四组 + `(I,V,C,S)` + 叶数 + I6 + 94 次调用记录 |
| `d2/sampling.md` | 12 篇抽样表 + 逐篇坐标与逐字命中 |
| `d2/selfcheck.json` | 器械自检计数与 4 项非恒真控制 |
| `d2/REPORT.md` | 本文件 |
| `d2/tools/*.py` | 自写解析 / 判据 / 折叠 / 抽样 / 自检工具（无 c/tools 依赖） |
| `d2/tmp/*` | 副本、H-01 原始输出、基线 JSON（一律未触碰原 44 篇）；其中 `tmp/basis_orig_probe.json` = 首轮**行级文本**探针（10 例标记），已被 §1.3 的 quote 口径取代，留证不删 |
