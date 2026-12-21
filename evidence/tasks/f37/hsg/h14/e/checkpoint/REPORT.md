# CP-F37-SYS · 机器输入报告（H-14e verifier 叶）

> **性质**：独立核验 + CP-F37-SYS 机器输入汇总。数据真相源 = `test_reports/f37/hsg/h14/documents/*.md`（44 篇，只读）。本叶**未采信** builder 的 `consistency_check.json`、`h14/c/**`、`h14/d/**` 结论；全部数字由自写解析器/探针重算。
> **写面**：仅 `test_reports/f37/hsg/h14/e/verify/**` 与 `test_reports/f37/hsg/h14/e/checkpoint/**`。未修改 44 篇文档、`e/snapshot.json`、`e/hsg_snapshot.js`、`e/sample/**`、`e/shots/**`、`e/REPORT.md`、`h14/c|d/**`、`.trae/**`、`.eureka/**`、`.anchors/**`、`public/**`、`modules/**`、cherry。
> **as-of**：`2026-11-02T06:43:38+08:00`（H-01 / H-02 复跑完成时刻，本地 +08:00）。
> **纪律**：未启 dev / live / 共享核桥；未 git / 联网；全部 spawn `CREATE_NO_WINDOW`；单次命令 ≤5min。

---

## 一、三段交接

### (1) 工程过程

1. 自写解析器 `verify/recompute.py` 重解析 44 篇文档文末唯一 `anchor` 块 → 44 claims，逐字段比对 `e/snapshot.json`。
2. 自写 `verify/fold_both.py`，只读 import `modules/模块13_Homura-s-Gun锚点契约/core/state_vector.py`，跑口径 A（原始 `asserted_status`）与口径 B（`display_status` 三值归一化），并逐条核对归一化规则。
3. `verify/mechanical.py` 机械复跑 H-01（44 文件）与原版 H-02（L-01~L-08，cross-doc on，`hash_scope=all`），并独立重算全部 evidence ref 的 sha256 做漂移检测。
4. `verify/sample_check.py` 自写 diff 分类 + 独立 headless Edge `--dump-dom` 探针 + 7 张截图 PNG 解析（含 `01_constellation.png` 非纯色采样）。
5. `verify/red_first.py` 两项反事实红先证：RED-X（legacy 数据冒充）+ RED-Y（快照计数篡改）+ GREEN（原数据）。
6. `verify/checkpoint_inputs.py` 汇总为 CP 机器输入，独立重算 coverage / 伪 SUPPORTED / 伪造 authority。
7. 额外核验：builder 关键产出哈希与 `e/REPORT.md §七` 声明逐一相等（证明本叶未改动 builder 产物）。

### (2) 交接状态

| 项 | 三值 | 说明 |
|---|---|---|
| 独立重算（44 claims 逐字段 + counts） | **已闭合** | 0 mismatch / 0 missing / 0 extra / 0 doc_ref 失效 |
| fold A / B（含归一化规则） | **已闭合** | 两口径 `from_leaves == replay_state`；归一化 0 违规 |
| H-01 / H-02 全量复跑 | **已闭合** | 各 0 violations（as-of `2026-11-02T06:43:38+08:00`） |
| 证据漂移检测 | **已闭合** | 本轮 140 次重算 / 54 unique refs，0 mismatch / 0 missing |
| 样张 diff + DOM + 截图 | **已闭合** | JS 渲染 44 claims；7/7 截图合法；CSS 区段逐字节相等 |
| RED-X / RED-Y / GREEN | **已闭合** | 两红均 `red-confirmed`，GREEN 成立（红先证非恒真） |
| CP 机器输入 | **已闭合（机器面）** | 15/15 项 pass |
| 语义面（closure 语义 / authority 行级坐标） | **当前不可判定** | R-1 / R-2 / R-3 呈人类；非机器可裁 |
| 整体 H-14 / CP-F37-SYS | **未闭合** | 本叶只交机器输入；人类终裁与 H-14f 不在本 lane |

### (3) 最终结果

**机器面全绿**：44 文档 / 44 claims；per-field 0 mismatch；counts 全等；H-01 = 0、H-02 = 0；coverage 44/44 且每 family 满额；伪 SUPPORTED = 0；伪造 authority = 0（文件级依据）；fold A/B 均 `fold==replay`；RED-X / RED-Y 均成立；本轮 0 外部漂移。**语义面 3 项口径残余**（R-1/R-2/R-3）当前不可判定，交由人类。

---

## 二、CP-F37-SYS 逐项机器输入

> 完整机器可读版 = `e/checkpoint/machine_inputs.json`（`schema=cp-f37-sys-machine-inputs/v1`，`machine_verdict=pass`）。以下 `value / expected / pass` 与之一致。

| # | 项 | value | expected | pass | 三值 |
|---|---|---|---|---|---|
| 1 | documents | 44（closure 30 / evidence 13 / deferred 1） | 44 / 30 / 13 / 1 | ✅ | 已闭合 |
| 2 | H-01 violations | 0（exit 0，44 files，0.416s） | 0 | ✅ | 已闭合 |
| 3 | H-02 violations | 0（exit 0，44 files / 44 claims / 140 hash recomputations） | 0 | ✅ | 已闭合 |
| 4 | coverage | 44/44；state 36/36、craft 5/5、structural 3/3 | ≥43/44 且每 family ≥1 | ✅ | 已闭合 |
| 5 | 伪 SUPPORTED | 0 | 0 | ✅ | 已闭合 |
| 6 | 伪造 authority | 0（文件级依据；引文行级 gap = s1，见 R-3） | 0 | ✅ | 已闭合 |
| 7 | fold == replay A（原始 asserted_status） | true；`(I,V,C,S)=(intact, unknown, complete, open(1))` | true | ✅ | 已闭合 |
| 8 | fold == replay B（display_status） | true；`(I,V,C,S)=(intact, valid, complete, open(1))` | true | ✅ | 已闭合 |
| 9 | display_status 归一化规则 | 44/44 严格由 `status` 三值产生，0 其他映射 | 合规 | ✅ | 已闭合 |
| 10 | RED-X（legacy 冒充） | `red-confirmed` | 判红 | ✅ | 已闭合 |
| 11 | RED-Y（计数篡改） | `red-confirmed`（删 1 claim → 9 项守恒失败） | 判红 | ✅ | 已闭合 |
| 12 | GREEN（原数据） | true | true | ✅ | 已闭合 |
| 13 | 器械自检 | DOM 150,176B；claims 44；doc links 44；读入 44；anchor blocks 44；哈希重算 140 | 全部 >0 / =44 | ✅ | 已闭合 |
| 14 | 外部漂移（本轮） | 0 mismatch / 0 missing，refs `[]` | 0 | ✅ | 已闭合 |
| 15 | 已知口径残余 | R-1 / R-2 / R-3 | 呈人类 | — | 当前不可判定 |

---

## 三、独立重算（`e/verify/recompute.json`）

- 解析器：自写（未复用 `h14/c/tools`、`h14/d/**`、`h14/e/tools` 代码逻辑）。
- 44 篇文档均**恰 1 个 `anchor` 块 / 恰 1 条 claim**；`schema=anchor/v1`、`scope=f37/homura-s-gun`、`id == h14.task.<slug>`、`subject == task:<slug>` 全通过。
- 逐字段比对 `snapshot.claims[]`：`id / subject / claim_type / status / authority.kind / authority.actor / asserted_status / generation / supersedes / body_hash / provenance / valid_until.dependency` → **mismatch = 0**；missing = 0；extra = 0。
- `doc_ref` 存在性：44/44 存在且 slug 与 subject 一致 → **0 bad**。
- 独立计数（自算 = snapshot = expected）：

| 维度 | 值 |
|---|---|
| documents / claims | 44 / 44 |
| doc_kind | closure 30 · evidence 13 · deferred 1 |
| claim_type（anchor 块原生） | closure 30 · evidence 14（deferred 文档的 claim_type 为 evidence） |
| family | state 36 · craft 5 · structural 3 |
| authority.kind | human 35 · gn004 8 · none 1 |
| authority.actor | human+gn004 22 · human 13 · gn004 8 · none 1 |
| support（authority 推导） | supported 35 · asserted 8 · none 1 |
| status / display | closed 30 / declared 13 / unverified 1 → 已闭合 30 / 未闭合 13 / 当前不可判定 1 |

- classification（`h14/b/classification.json`，只读交叉源）slug 对称差 = 0；其 totals 与自算逐项相等。

---

## 四、fold 两口径（`e/verify/fold_both.json`）

实现：`modules/模块13_Homura-s-Gun锚点契约/core/state_vector.py`（只读 import；`from_leaves` 与 `replay_state` 双方比较）。叶数 44，active 44。

| 口径 | asserted_status 来源 | `(I,V,C,S)` | fold==replay | I6 违规 |
|---|---|---|---|---|
| A 原始 | 文档块内 `asserted_status`（长句） | `(intact, unknown, complete, open(1))` | ✅ 逐分量相等 | 0 |
| B 归一化 | `status` 经三值规则推出的 `display_status` | `(intact, valid, complete, open(1))` | ✅ 逐分量相等 | 0 |

**归一化规则合规核验**：逐条断言 `display_status == {closed→已闭合, declared→未闭合, unverified→当前不可判定}[status]`，**44/44 通过，0 违规**；且无任何 claim 的原始 `asserted_status` 恰好等于三值枚举（`raw_equals_enum = []`），排除「口径 B 偷用原始长句」的可能。

结论：`fold_equals_replay_A = true`、`fold_equals_replay_B = true`、`normalization_rule_compliant = true`。

> 说明：口径 A 的 `V=unknown` 是**设计内**结果——`state_vector` 的 `V_VALID_ASSERTIONS` 只接受短枚举（`closed` / `已闭合` / …），不接受长句；口径 B 的 `V=valid` 来自严格三值归一化。两者均与 replay 自洽。

---

## 五、机械复跑与证据漂移（`e/verify/mechanical.json`）

| 项 | 结果 |
|---|---|
| H-01 命令 | `python h01/tools/check_h01.py --files <44 abs> --json-out h01_all.json` |
| H-01 | **PASS / 0 violations / exit 0 / 44 files / 0.416s**；as-of `2026-11-02T06:43:37+08:00` |
| H-02 命令 | `python modules/…/anchor_validate.py <docdir> --timeout 120 --quiet --json-out h02_all.json` |
| H-02 | **PASS / 0 violations / exit 0**；44 files / 44 claims / `hash_recomputations=140`；as-of `2026-11-02T06:43:38+08:00` |
| 证据重算 | 140 条 evidence 条目（54 unique refs）逐条重算 sha256 与文档声明比对 |
| 漂移 | **0 mismatch / 0 missing（本轮无外部漂移）**，`refs = []` |

> 历史对照（只读上下文，非本叶结论）：`h14/d/REPORT.md` 记录过 `.trae/specs/f27-agent-cluster-tree/spec.md` 在 H-14c 收口后被并行支线改写并已刷新；本轮 as-of 时刻该 ref 哈希已匹配，无漂移。

---

## 六、样张独立核验（`e/verify/sample_check.json`）

### 6.1 diff（`e/sample/index.html` vs 冻结样张）

- 变更块 41 个；分类：title 1、markup/copy 17、script_src 1、wiring_js 19、wiring_data_attr 1、wiring_view_lens 2。
- **CSS `<style>` 区段逐字节相等**（`css_style_block_equal=true`）。
- 字面允许项（script src / 标题文案）之外存在**加法式数据/视图接线**；`e/REPORT.md §八` 已登记「加法式接线偏离」（视图透镜 / 初始展开 / data 属性 / family 条）。
- 判定：`in_bounds_registered_additive`；`out_of_bounds=true`（相对「只允许 script src / 标题」的字面口径）但**已登记、不阻断**。

### 6.2 独立 headless Edge 探针

- 命令：`msedge --headless=new … --virtual-time-budget=3000 --dump-dom file:///…/e/sample/index.html`，`CREATE_NO_WINDOW`，timeout 60s。
- 实际命中：

| 断言 | expected | observed | pass |
|---|---|---|---|
| DOM 字节 > 0 | >0 | 150,176 | ✅ |
| JS 渲染标记 `data-cluster` | `f37/homura-s-gun` | `f37/homura-s-gun` | ✅ |
| `data-claim-id` 命中 / 唯一 | 44 / 44 | **44 / 44** | ✅ |
| family state / craft / structural | 36 / 5 / 3 | **36 / 5 / 3**（另有 none 44 全量） | ✅ |
| document 链接数 | 44 | **44** | ✅ |
| 链接解析到 `h14/documents/<slug>.md` | 44 ok / 0 bad | **44 / 0**；slug 集合 == 44 | ✅ |
| legacy id（`legacy.`） | 0 | **0** | ✅ |
| legacy 文案（86 gems / archive 86 / f37/b7 / new standard v2 / 裸 86） | 全 false | **全 false** | ✅ |

- **器械自检**：DOM 字节 > 0 且 claims 命中 44（非 0）→ 观测动作确实发生；若命中 0 本探针判 `observation-failure`，不报产品红/绿。本轮成立。

### 6.3 截图

7/7 存在、字节 >10KB、PNG 头合法、尺寸与 `screenshots.json` 一致：`01..06=1440×900`、`07=380×720`；`01_constellation.png` 缩略采样颜色种类 = **763（>5，非纯色）**。

---

## 七、反事实红先证（`e/verify/red_first.json`）

| 案 | 构造 | 期望 | 实际 | 结论 |
|---|---|---|---|---|
| **RED-X** | 冻结样张 HTML + `<script src>` 指向 legacy `new_standard/snapshot_v2.js`（临时副本 `verify/tmp/legacy_probe.html`） | 真实实践判据必须红 | 6/6 判据失败；legacy 信号：`legacy.` 102 次、scope `f37/b7`、可见 `86 members` / `86 archived` / `f37/b7` | **red-confirmed**（观测发生：DOM 148KB、渲染可见） |
| **RED-Y** | 复制 `e/snapshot.json` → `verify/tmp/snapshot_mutated.json`，删除 1 条 claim | 守恒判据必须红 | 9 项失败：counts.documents/claims/closure、families.state、authority.human、support.supported、status.已闭合、fold.root 等 | **red-confirmed** |
| **GREEN** | 原 44 文档 + 原 snapshot + 原样张 | 全绿 | 真实实践探针 pass；守恒（含 root 重算）pass | **成立** |

> 红先证证明判据有区分力、非恒真；且 RED-Y 的 `fold.root` 失败同时证明 root 算法被独立复算并用于守恒校验。

---

## 八、已知口径残余（呈人类，本叶不裁）

| # | task | 事项 | 文档事实 | 三值 |
|---|---|---|---|---|
| **R-1** | `converge-s45-render-alignment` | 终态处置（2026-10-13 冷藏收纳，人类批准）是否视同 closure | `claim_type=closure`、`status=closed`、`authority.kind=human` | **当前不可判定** |
| **R-2** | `s3b-independent-review` | v4 冻结 + 残余吸收进 S4.5 是否视同 closure | `claim_type=closure`、`status=closed`、`authority.kind=human` | **当前不可判定** |
| **R-3** | `s1-activation` | authority 依据按**行**还是按**文件** | `authority.kind=human`；引文行是 GN-004 CAUTION-PASS；同文件他行有人类批准 | **当前不可判定** |

> 三项**不影响**机器面结论（0 violations / 0 伪 SUPPORTED / 0 伪造 authority（文件级）/ fold==replay / 0 漂移）。R-3 是本叶唯一引文行级 gap；其余 human 权威引文行均含人类/批准/终审/终裁/裁定/授权等标记（启发式词表，非语义裁判）。

---

## 九、未闭合 / 风险（显式）

1. **语义面不可判定**：R-1 / R-2 / R-3 需人类裁定；未裁前「closure 语义成立性」只到「有文档依据」。
2. **证据漂移是持续风险**：`.trae/specs/**` 仍可能被并行支线改写；本节 0 违规只在 as-of `2026-11-02T06:43:38+08:00` 成立，分发/人类终审前须复跑。
3. **H-01 为 draft schema**：0 violations 只对 H-01 draft 成立，不等于 `public/` 契约终判。
4. **authority 判据是文本启发式**：词表覆盖多形态（人类/批准/获批/终审/终裁/裁决/裁定/签收/[V]/授权/确认/收束/核准），不是语义裁决；仅作机器辅助。
5. **样张加法式接线已登记但超出字面范围**：非阻断；正式 UI 交付属 F37-UI lane。
6. **未做** live / dev / 共享面复测；本报告不覆盖运行期行为。

---

## 十、产物清单（本叶）

| 路径 | 内容 |
|---|---|
| `e/verify/recompute.py` / `recompute.json` | 独立重解析 + 逐字段比对 + 计数 |
| `e/verify/fold_both.py` / `fold_both.json` | fold 口径 A/B + 归一化合规 |
| `e/verify/mechanical.py` / `mechanical.json` | H-01/H-02 复跑 + 漂移检测 |
| `e/verify/h01_all.json` / `h02_all.json` | 复跑原始输出 |
| `e/verify/sample_check.py` / `sample_check.json` | diff + Edge DOM + 截图 |
| `e/verify/red_first.py` / `red_first.json` | RED-X / RED-Y / GREEN |
| `e/verify/checkpoint_inputs.py` / `e/checkpoint/machine_inputs.json` | CP 机器输入 |
| `e/verify/tmp/**` | 红先证临时副本（legacy_probe.html / snapshot_mutated.json / DOM 证据） |
| `e/checkpoint/REPORT.md` | 本文件 |

**builder 产物完整性**（本叶未改动的证据，哈希与 `e/REPORT.md §七` 逐一相等）：
`snapshot.json=632a8bba…3960b`、`hsg_snapshot.js=ccfa8a5f…6ee3`、`sample/index.html=73346414…19119`、`dom_check.json=fccb38c8…a40d`、`consistency_check.json=2c23d474…405d`。
