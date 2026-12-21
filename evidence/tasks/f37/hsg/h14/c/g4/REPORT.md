# F37 · H-14c · g4（文档生成叶）— 交付报告

- 生成时间：2026-11-01
- 支线：`f37` · H-14c（`.trae` task 锚点文档化映射，staging）
- 叶：g4（12 个 slug，来自 `h14/c/assignments.json`，未增删）
- 生成器：`test_reports/f37/hsg/h14/c/tools/gen_documents.py`（只读使用，未修改）
- 生成器版本：`h14c-gen/v1`；`scope=f37/homura-s-gun`；`asserted_at=2026-11-01T19:20:00+08:00`

---

## 一、工程过程（已完成什么、按什么顺序）

1. 读 `h14/c/assignments.json` 取 g4 的 12 个 slug；读生成器与 `h01/draft/anchor.schema.json`（只读）。
2. 创建写面目录 `test_reports/f37/hsg/h14/c/g4`（原不存在），并保留 `c/g1..g3`、生成器、`.trae/*` 等他人写面零改动。
3. 执行生成：
   `python gen_documents.py --group g4 --manifest .../g4/gen_result.json`
   → `count=12`；kind: closure 4 / evidence 8；family: state 12；
   authority.kind: human 8 / gn004 3 / none 1；support: supported 8 / asserted 3 / none 1。
4. 通道一（H-01 结构校验）：`check_h01.py --files <12> --json-out g4/h01.json` → 12/12 `violations=0`，exit 0，verdict `PASS`。
5. 通道二（模块13 契约校验）：`anchor_validate.py <12> --timeout 60 --json-out g4/h02.json`
   → `files=12 claims=12 violations=0 block=0 warn=0 hash_recomputations=41`，verdict `PASS`。
6. 器械自检（脚本 `g4/selfcheck_run.py`，只读被测文档）→ `g4/selfcheck.json`，verdict `PASS`，`problems=[]`。
7. 红先证两跑（`f28-capability-fusion` 注入副本）→ `g4/red_first.json`，verdict `RED-CONFIRMED`。
8. 原文件在注入跑之后复检仍绿（`g4/tmp/green_after.json`），证明红只来自副本突变。

---

## 二、交接状态（三值）

**已闭合**（本叶范围内：12 篇生成 + 两校验器 + 器械自检 + 红先证 全部有落盘证据）。

未闭合项 / 不在本叶职权内的：
- H-01/H-02 为**结构层**通过；**语义层**（闭合真伪、L-04/L-05 权威充分性判定）不在本叶判定范围，属上游/审查环节。
- `f35-ux-soundscape` 的 `authority.kind=none`（未获认证）为**如实映射**，不是缺陷，但需在后续汇总中保持 `none`，不得被聚合器升格。
- 本叶**未**执行任何 GN-004 审查、未触碰 `.anchors/**`、未登记任何 `task_id`（不编造）。

---

## 三、最终结果

### 3.1 产出（12 篇，绝对路径）

1. `D:\eureka_agent\test_reports\f37\hsg\h14\documents\f27-agent-cluster-tree.md`
2. `D:\eureka_agent\test_reports\f37\hsg\h14\documents\f28-capability-fusion.md`
3. `D:\eureka_agent\test_reports\f37\hsg\h14\documents\f29-runtime-config.md`
4. `D:\eureka_agent\test_reports\f37\hsg\h14\documents\f30-brand-presentation.md`
5. `D:\eureka_agent\test_reports\f37\hsg\h14\documents\f31-architecture-audit.md`
6. `D:\eureka_agent\test_reports\f37\hsg\h14\documents\f32-guidance-reconciliation.md`
7. `D:\eureka_agent\test_reports\f37\hsg\h14\documents\f33-cherry-skill-harvest.md`
8. `D:\eureka_agent\test_reports\f37\hsg\h14\documents\f34-subagent-hang-guard.md`
9. `D:\eureka_agent\test_reports\f37\hsg\h14\documents\f35-ux-soundscape.md`
10. `D:\eureka_agent\test_reports\f37\hsg\h14\documents\f36-kernel-independence.md`
11. `D:\eureka_agent\test_reports\f37\hsg\h14\documents\f37-b7-reconcile-overhaul.md`
12. `D:\eureka_agent\test_reports\f37\hsg\h14\documents\f37-homura-s-gun.md`

### 3.2 计数（自检实测）

| 指标 | 期望 | 实测 |
|---|---|---|
| documents 存在 | 12 | **12** |
| 每篇 ` ```anchor ` 块数 | 恰好 1 | 合计 **12**（逐篇均为 1） |
| `claims` 长度 | 1 | 合计 **12**（逐篇均为 1） |
| `body_hash` 与自算「剔除块后正文 sha256（LF）」 | 12/12 相等 | **12/12 相等** |
| evidence ref 文件存在 + hash 正确 | 12/12 | **12/12**（41 条 evidence 实例，单篇 3~4 条） |

### 3.3 两校验器结论

| 校验器 | 输出 | verdict | violations |
|---|---|---|---|
| `h01/tools/check_h01.py`（L-01..L-08 + body_hash） | `g4/h01.json` | **PASS** | **0**（12/12 文件 `rules=[]`） |
| `模块13.../validators/anchor_validate.py`（schema + 跨文档 + hash） | `g4/h02.json` | **PASS** | **0**（`block=0 warn=0`，`hash_recomputations=41`，registry names=30） |

### 3.4 逐篇关键字段（自检）

| slug | claim_type | status | authority.kind | body_hash | evidence |
|---|---|---|---|---|---|
| f27-agent-cluster-tree | evidence | declared | gn004 | match | ok |
| f28-capability-fusion | evidence | declared | gn004 | match | ok |
| f29-runtime-config | evidence | declared | gn004 | match | ok |
| f30-brand-presentation | closure | closed | human | match | ok |
| f31-architecture-audit | closure | closed | human | match | ok |
| f32-guidance-reconciliation | closure | closed | human | match | ok |
| f33-cherry-skill-harvest | closure | closed | human | match | ok |
| f34-subagent-hang-guard | evidence | declared | human | match | ok |
| f35-ux-soundscape | evidence | declared | **none** | match | ok |
| f36-kernel-independence | evidence | declared | human | match | ok |
| f37-b7-reconcile-overhaul | evidence | declared | human | match | ok |
| f37-homura-s-gun | evidence | declared | human | match | ok |

### 3.5 特别核对项（任务点名）

1. **`f35-ux-soundscape` `authority.kind=none`** → 实测 `none`（`authority.actor=none`，`support=none`）。
   未被写成 `human` / `gn004`，未伪造权威。**PASS**。
2. **`f37-b7-reconcile-overhaul` ↔ `f37-homura-s-gun` 互不 supersedes** →
   两篇 `supersedes=null`、`generation=1`、`causal_edges=[]`；
   `f37-b7-reconcile-overhaul` 的 claim id = `h14.task.f37-b7-reconcile-overhaul`，
   `f37-homura-s-gun` 的 claim id = `h14.task.f37-homura-s-gun`，交叉 supersede 集合为空。
   关系只在正文以 `relation_note` **并列抄录**（predecessor / 活跃），不裁定生效关系。**PASS**。

### 3.6 红先证（两跑）

- 注入对象：`g4/tmp/f28-capability-fusion.md`（**副本**，正文插入一行探针文本；原文未改）。
- GREEN（跑前）：`g4/tmp/green.json` → `violations=0`，`rules=[]`，exit 0，verdict `PASS`。
- RED（突变副本）：`g4/tmp/red.json` → `violations=1`，`rules=['H01-BODYHASH']`，exit **1**，verdict `FAIL`。
- GREEN（跑后，原文件复检）：`g4/tmp/green_after.json` → `violations=0`，exit 0，verdict `PASS`。
- 结论：**判据具区分力（非恒真）**，`RED-CONFIRMED`；红只由副本正文突变导致，与产品/生成器无关。

---

## 四、异常清单

**无阻断级异常。** 记录性事项：

1. `test_reports/f37/hsg/h14/c/g4` 目录生成前不存在，已按任务授权创建（写面内）。
2. 生成器在 g4 上**零异常**：无 `evidence missing`、无 `unknown slugs`、无写出失败。
3. 未发现需要停止上报的生成器缺陷；未手改任何生成产物。
4. 写面自查：仅写了 12 篇 `h14/documents/<g4 slug>.md` 与 `h14/c/g4/**`；
   **未写** `.trae/**`、`.eureka/**`、`.anchors/**`、`public/**`、`modules/**`、`c/g1..g3`、生成器本体。
5. 红线自查：未起 dev / 未跑 live / 未连共享核桥 / 未用 git / 无网络 / 无可见窗 / 无无界循环；单条命令均远低于 5min（最慢为 `anchor_validate` 103.59ms 自报墙钟）。

---

## 五、证据索引（本叶写面内）

| 文件 | 内容 |
|---|---|
| `g4/gen_result.json` | 生成器 manifest（12 行 rows，含每篇 body_hash/evidence） |
| `g4/h01.json` | H-01 结构校验结果（12 文件、per-file violations） |
| `g4/h02.json` | 模块13 契约校验结果（含 schema sha256、registry、41 次 hash 复算） |
| `g4/selfcheck.json` | 器械自检（块数 / claims / body_hash / evidence / 特别核对项） |
| `g4/selfcheck_run.py` | 自检脚本（只读被测文档，可复跑） |
| `g4/red_first.json` | 红先证两跑记录（含副本与原文件 sha256） |
| `g4/tmp/green.json`、`red.json`、`green_after.json` | 三跑原始 JSON |
| `g4/tmp/f28-capability-fusion.md` | 注入副本（突变证据，非生成产物） |

**复算命令**

```text
python test_reports/f37/hsg/h14/c/g4/selfcheck_run.py
python test_reports/f37/hsg/h01/tools/check_h01.py --files <12 篇>
python modules/模块13_Homura-s-gun锚点契约/validators/anchor_validate.py <12 篇> --timeout 60
```

---

## 六、三值状态

| 项 | 状态 |
|---|---|
| g4 12 篇生成（存在 + 结构 + 哈希 + 证据） | **已闭合** |
| H-01 / H-02 两校验器 | **已闭合（PASS，violations=0）** |
| 器械自检（含 f35 `none`、f37 对关系） | **已闭合（PASS）** |
| 红先证两跑 | **已闭合（RED-CONFIRMED）** |
| 语义层（闭合真伪 / 权威充分性 L-04·L-05） | **当前不可判定**（不属本叶职权，交上游/审查） |
| GN-004 / `.anchors` 登记 | **未执行**（本叶职权外，未伪造 `task_id`） |
