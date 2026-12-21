# CP-F37-SYS · 软门机判检查点（lead 判词）

> **性质**：S5 软门检查点汇总（F37-SYS 车道）。**不替代** F37 自身闭合、不替代 H-14f 人类审阅、不替代 CH-HSG-2 契约落位。
> **写面**：`test_reports/f37/hsg/h14/e/checkpoint/**`。上游输入：H-14b 分类、H-14c 文档、H-14d 独立校验、H-14e 真实快照（机器部分）。
> **判词时刻**：2026-11-02（机器输入 as-of `06:43:38`；lead 终检 `07:10:05`；落裁后复算 `20:13:46`；漂移刷新 `23:01:15`；**最终复算 `2026-11-02T23:04:20+08:00`**）。

---

## 一、判词（三值）

| 层 | 判词 | 依据 |
|---|---|---|
| **CP-F37-SYS 机器面** | **绿**（15/15 项 pass） | `e/checkpoint/machine_inputs.json` |
| **CP-F37-SYS 语义面** | **已裁（文件级依据）** | 人类 2026-11-02 **D4=A**：R-1/R-2 终态处置视同 closure；R-3 authority 接受文件级（§一·裁决原文） |
| **CP-F37-SYS 总判** | **绿** | 机器全绿 + 语义已裁；复算 as-of `2026-11-02T20:13:46+08:00`（`d/recheck_after_ruling.json`） |

> **裁判原文（逐字）**：**「D4=A：R-1/R-2 终态处置视同 closure 并补口径说明；R-3 authority 接受文件级」**
> **物证不变**：44 篇文档的 `status` / `authority` / `claim_type` 数值零改动；closure **30** / evidence **13** / deferred **1** 不变。
> **绿的含义与边界**：C7/C8 **可引用**本检查点；但必须同时写明 ①0 violations 仅对 **H-01 draft 夹具**成立（CH-HSG-2 未落 `public/`）；②证据漂移是持续性风险（as-of 绑定）；③H-14f 人类审阅**未发生**，本 CP 不等于 H-14 / F37 闭合。

---

## 二、机器输入逐项（44 / 0 / coverage / 0 伪 / 0 伪造 / fold）

| # | 判据 | 期望 | 实测 | 结论 |
|---|---|---|---|---|
| 1 | 44 文档（30 closure + 13 evidence + 1 deferred） | 44 / 30 / 13 / 1 | 44 / 30 / 13 / 1 | ✅ |
| 2 | H-01 violations | 0 | **0**（44 files，as-of 06:43:37） | ✅ |
| 3 | H-02 violations（L-01~L-08，cross-doc on） | 0 | **0**（44 files / 44 claims / hash 重算 140） | ✅ |
| 4 | coverage | ≥43/44 且每 family ≥1 | **44/44**；state 36/36、craft 5/5、structural 3/3 | ✅ |
| 5 | 伪 SUPPORTED | 0 | **0**（support 35-8-1 与 authority 逐篇一致） | ✅ |
| 6 | 伪造 authority | 0 | **0**（authority.kind：human 35 / gn004 8 / none 1，与 H-14a 逐篇相等） | ✅ |
| 7 | 引文级 authority 坐标 | 0 gap | **1 gap**（`s1-activation`；人类裁 D4=A **接受文件级**，已裁决） | ✅（已裁） |
| 8 | fold==replay（口径 A：原始 `asserted_status`） | true | **true**，`(I,V,C,S)=(intact, unknown, complete, open(1))` | ✅ |
| 9 | fold==replay（口径 B：显示归一化） | true | **true**，`(I,V,C,S)=(intact, valid, complete, open(1))` | ✅ |
| 10 | 显示归一化规则合规（closed→已闭合 / declared→未闭合 / unverified→当前不可判定） | 严格三值 | 44/44 严格派生，0 其他映射 | ✅ |
| 11 | 反事实红先证 RED-X（legacy 冒充） | 必须判红 | **red-confirmed**（legacy. 102 次 / scope f37/b7 / 86 archived） | ✅ |
| 12 | 反事实红先证 RED-Y（计数篡改） | 必须判红 | **red-confirmed**（删 1 claim → 9 项守恒失败） | ✅ |
| 13 | 原数据判绿 | true | true | ✅ |
| 14 | 器械自检 | 命中数 > 0 | DOM 150,176B / claim 命中 44 / document 链接 44 / 读文件 44 / block 44 / 哈希重算 140 | ✅ |
| 15 | 外部证据漂移（本轮） | 0 | **0**（06:43:38 / 07:10:05 / 20:13:46 均 0；**23:01:13 检出 7 条 → 刷新后 0；23:04:20 检出 1 条（四锚回填自致）→ 刷新后 0**，见 §七） | ✅（有漂移，已刷新留痕） |

---

## 三、真实快照（H-14e 机器部分）

| 项 | 值 |
|---|---|
| snapshot | `e/snapshot.json`（`h14-practice-snapshot/v1`，source=`h14`，scope=`f37/homura-s-gun`） |
| claims | 44（与 44 篇文档逐字段 0 mismatch） |
| counts | documents 44 / closure 30 / evidence 13 / deferred 1；family state 36 / craft 5 / structural 3；authority human 35 / gn004 8 / none 1；support 35 / 8 / 1 |
| 五视图 nodes/edges | constellation 47/88 · task 45/88 · evidence 98/184 · time 44/88 · responsibility 47/88（edge 仅 `part_of` / `document` / `evidenced_by`，无编造因果边） |
| fold | 44 leaves / I6 违规 0 / root `sha256:358d6b64…` |
| 样张 | `e/sample/index.html`（冻结样张基底 + 真实数据；登记为「加法式接线」，CSS 区段逐字节相等） |
| 截图 | 7/7（五视图 + 详情 + 窄屏；PNG 合法、>10KB、采样 763 色非纯色） |
| legacy 冒充 | **0**（无 `legacy.` id、无 86 gems / archive 86 / `f37/b7` 可见文案） |

---

## 四、残余与风险（按门禁语义登记）

| # | 残余 | 性质 | 处置 |
|---|---|---|---|
| **R-1** | `converge-s45-render-alignment`：状态=「2026-10-13 冷藏收纳（人类批准）」，`claim_type=closure` 是否有依据 | **语义口径** | **已裁 D4=A：视同 closure**（口径说明见 `d/REPORT.md §五`；claim 数值不变） |
| **R-2** | `s3b-independent-review`：状态=「冻结，残余吸收进 S4.5」，同上 | **语义口径** | **已裁 D4=A：视同 closure**（同上） |
| **R-3** | `s1-activation`：authority 引文落在 GN-004 行，人类批准在同文件他行 | **溯源粒度** | **已裁 D4=A：接受文件级依据**（引文行仅作摘录坐标） |
| **D-1** | 证据漂移（历史）：`.trae/specs/f27-agent-cluster-tree/spec.md` 于 `2026-11-02T00:48:06` 被并行改写，曾致 1×L-03；已刷新文档哈希 | **外部并发写** | 已处置；`.trae/specs/**` 列为 S5 分发前残余监测项 |
| **D-2** | H-01 为 **draft** schema（CH-HSG-2 未落 `public/`） | **契约未冻结** | 本 CP 的「0 violations」仅对 draft 成立；public 终判另批 |
| **D-3** | H-14f 人类审阅未发生；F37-UI 不在本车道 | **人类门** | 未闭合，不得以本 CP 代替 |

**并发写观察（只读，2026-11-02 07:15 取证）**：近 12 小时内 .trae/specs/** 有他支线写入 f25（tasks/checklist/note）、f26（tasks/note/checklist）、f27（spec/note/topology/tasks/checklist）、f28（tasks/note/checklist）、f29（checklist/tasks/note）、f34、f36。其中 f25/f26/f27/f28/f29/f34/f36 **均在本 44 文档集合内**；本轮 07:10:05 终检 140 条证据 ref 漂移仍为 0（改动的文件不在我们引用的 spec.md 上，f27 spec.md 已于刷新时对齐）。=> 该风险是**持续性的**，不是一次性事件。

**门禁结论（2026-11-02 落裁后）**：**CP-F37-SYS = 绿**（机器 15/15 + 语义已裁）。C7/C8 **可引用**本检查点，但引用时必须同时写明：①「0 violations 仅对 **H-01 draft 夹具**成立，CH-HSG-2 未落 `public/`」；②「as-of `2026-11-02T20:13:46+08:00`，证据漂移需在分发前复跑」；③「H-14f 人类审阅未发生，本 CP ≠ H-14 / F37 闭合」。**不得**以 UI 完成代替系统正确。

**落裁后复算（`d/recheck_after_ruling.json`）**：44/44 文档（聚合 `sha256:8ef609e5…`）、漂移 0、H-01 0 violations、H-02 0 violations（140 次重算）、coverage 44/44、伪 SUPPORTED 0、伪造 authority 0、fold==replay A/B 均 true、红先证 RED-1/RED-2 均成立、GREEN 成立。

---

## 五、复算入口

```text
# 机器输入
test_reports/f37/hsg/h14/e/checkpoint/machine_inputs.json
test_reports/f37/hsg/h14/e/verify/{recompute,fold_both,mechanical,sample_check,red_first}.json

# 独立校验（H-14d）
test_reports/f37/hsg/h14/d/REPORT.md
test_reports/f37/hsg/h14/d/d1/    # 机械 + 依据（H-02 曾报 1×L-03 漂移）
test_reports/f37/hsg/h14/d/d2/    # 红先证 + fold==replay + 抽样 12/12

# 全量机械复跑（lead，漂移刷新后）
test_reports/f37/hsg/h14/c/{h01_all,h02_all,merge_audit}.json
```

---

## 六、零改动核验（zero-touch，2026-11-02 20:22）

d/zero_touch_verify.json（PASS）：
- 44 篇文档聚合哈希 = 复算 as-of 时哈希（sha256:8ef609e5…），**复算后无任何文档被改动**；
- 逐篇比对 claim 的 claim_type / status / asserted_status / body_hash / authority.kind / authority.actor 与**裁决前** e/snapshot.json 快照 → **0 mismatch**；
- closure 计数 **30**（不变）。

> 结论：D4=A 是**纯口径裁决**，未触碰任何物证；CP 绿不是靠改数据得到的。

---

## 七、漂移刷新记录（2026-11-02 23:01，append-only）

| 项 | 值 |
|---|---|
| 检出时刻 | `2026-11-02T23:01:13+08:00`（`h14/d/tools/recheck_after_ruling.py`） |
| 漂移条数 | **7 条 evidence ref** |
| 成因拆分 | **2 条自致**（`f37-homura-s-gun/spec.md`、`f37-homura-s-gun/tasks.md`，由本车道 D4=A 四锚回填 append 导致，mtime `20:20:33`）+ **5 条外部**（`f27/spec.md` 22:04、`f29/spec.md` 20:21、`f34/checklist.md` 20:28、`f34/note.md` 20:28、`f36/tasks.md` 20:24） |
| 处置 | 确定性生成器 `gen_documents.py --all` 重算真实字节哈希 |
| 刷新后 | `drift_after=0`、H-01 **0 violations**、H-02 **0 violations**（140 次重算）、coverage 44/44、伪 0、伪造 0、fold A/B true、`verdict=PASS` |
| 文档集合聚合哈希 | 刷新前 `sha256:8ef609e5…` → 第一次刷新后 `sha256:194c3a9d…` → **第二次刷新后 `sha256:0b0d118679b8d11166ad4160b7486500e30f07ed56b12c7c8a73a7bc559f9203`** |
| 不变项 | 44 文档 / closure 30 / evidence 13 / deferred 1；claim 的 `claim_type/status/authority` **零改动**（仅 evidence 哈希与 `body_hash` 随正文证据行更新） |
| 留痕 | `h14/d/refresh_after_drift.json`；早前 `h14/d/zero_touch_verify.json` 已标注 `superseded`（其 PASS 仅对 20:22 有效） |

**结构性发现（需登记，不由本 lane 裁）**：`f37-homura-s-gun.md` / `f37-b7-reconcile-overhaul.md` 把 **f37 四锚本身**作为证据；任何对四锚的 append 都会立刻让这两篇的 evidence 哈希过期（**自致漂移**）。缓解选项（三选一，待人类/GL 裁定）：
1. 接受「append 后刷新」（当前做法）；
2. 让这两篇改指**冻结证据快照**（不随四锚变动）；
3. 这两篇不引用四锚为 evidence，只引用生成时的 `source_dir/spec.md`（但 f37 自身即 source_dir，规避不了）。

---

## 八、H-01 draft 边界（重申，随 CP 判词一起引用）

**H-01 仍是 draft 夹具**：`test_reports/f37/hsg/h01/draft/anchor.schema.json`；**CH-HSG-2 尚未落 `public/`**（本轮只产出送审包 `test_reports/f37/hsg/ch2/submission/**`，未写 `public/` 任何字节）。

因此本 CP 的「0 violations」**仅对 draft schema + 本地 `scopes.yaml` 成立**；`public/schema/anchor/**` 落位后须按 public 契约重跑 H-01/H-02 与 `recheck`，并以那一轮的 as-of 重新出判词。

**第二轮刷新（同日 23:04:20，append-only）**：`tasks.md §18.7` 回填再次改写 f37 四锚 → 1 条自致漂移；刷新后 `drift=0`、H-01 0、H-02 0、coverage 44/44、fold A/B true、`verdict=PASS`，聚合 `sha256:0b0d118679b8d11166ad4160b7486500e30f07ed56b12c7c8a73a7bc559f9203`，计数仍 30/13/1。**此后本车道不再 append f37 四锚**（避免循环刷新）；如需再写，写后必须再刷新一次并更新 as-of。

---

## 九、public 契约落位 as-of（2026-11-03，append-only）

> **本条替代 §八 的 draft 边界**：CH-HSG-2 与 CH-HSG-1 已于 2026-11-03 落 `public/`（人类会话内批准；Geass 写入）。自此本检查点的「0 violations」**对 public 契约成立**（不再仅对 H-01 draft）。

| 项 | 值 |
|---|---|
| as-of | **`2026-11-03T08:03:01+08:00`**（`h14/d/recheck_after_ruling.json` 最终复算） |
| anchor 契约 | `public/schema/anchor/` 6 文件 1.0.0（sha 与 `ch2/submission/manifest.json` 6/6 一致） |
| event log 契约 | `public/schema/governance_event_log/governance_event_log.schema.json` 1.1.0（sha `sha256:1b9dfcdf…7223`） |
| H-01（public schema） | **0 violations**（44 files） |
| H-02（public schema） | **0 violations**（44 files / 44 claims / hash 重算 140） |
| coverage / 伪 / 伪造 | **44/44**；伪 SUPPORTED **0**；伪造 authority **0** |
| fold==replay | A_raw **true**；B_display **true** |
| 漂移 | 落位前检出 3 条外部 evidence drift（f27/f34）→ `--refresh-on-drift` 刷新后 **0** |
| 判词 | **PASS**（`verdict=PASS`） |
| manifest | generation **232**；`schema_sha=1b9dfcdf…`；`committed_bytes=5144964=账本字节`；rows **10,338**；`validate_manifest.ok=true`；B7 `_integrity_gate=("ok","")`；U1 strict 无 `schema_drift` |

**边界不变项**：H-14f 人类审阅**未发生**；F37 **未最终闭合**；本 CP ≠ H-14 / F37 闭合。**残余**：根级扁平 `public/schema/governance_event_log.schema.json`（1.0.0）保留未删（public 删除须人类单独授权；运行时无消费者，属双源隐患，待裁决）。
