# T1 producer 报告（三镜 · `hsg-real-snapshot/v3`）

> 角色：T1 叶（producer / model 数据侧）｜组级契约：`../CONTRACT.md`（逐条遵守，未改动）
> 强制召回：`G0-zero-mask-meta-discipline-ritual` 已在本节点显式加载（role=leaf）。本节点未拉起子节点 ⇒ 无子 `task_id`。
> 性质：**叶级交付，非全局闭合**；A9（UI DOM）属 T2，独立复算属 T3。

---

## 一、改动清单（绝对路径）

| 文件 | 性质 | 说明 |
|---|---|---|
| `D:\eureka_agent\modules\模块13_Homura-s-gun锚点契约\ui\real_snapshot.py` | 改写（v2/44 → v3/135；修订：provenance 删 `active_semantics`） | 默认三语料 135；`lens` 只由 `status` 推导；root 覆盖 135；移除 v2 `state/state_counts/clusters/views/settled` 与 pinned-44 oracle 默认链；provenance 严格 = CONTRACT §三 七字段（无任何 `active*` 字段） |
| `D:\eureka_agent\modules\模块13_Homura-s-gun锚点契约\ui\data\real_snapshot.json` | 重新生成 | `hsg-real-snapshot/v3`，135 members；`active` 文本出现 **0** 次 |
| `D:\eureka_agent\test_reports\f37\hsg\three_lens\PRODUCER\fixture_v2_44.json` | 新增（改前快照） | 改造前的 v2/44 快照，只作回归 fixture |
| `D:\eureka_agent\test_reports\f37\hsg\three_lens\PRODUCER\test_producer_v3.py` | 新增（只读回归 + 判据） | 12 条断言（A7 改为「字段名无 `active*`」＋文本层归属判据），经 F40 唯一入口执行 |
| `D:\eureka_agent\test_reports\f37\hsg\three_lens\PRODUCER\counts.json` | 生成 | 七项计数 + root |
| `D:\eureka_agent\test_reports\f37\hsg\three_lens\PRODUCER\root.json` | 生成 | `{root, leaf_count, ordering, corpora, members[]}`，**无 lens 子 root** |
| `D:\eureka_agent\test_reports\f37\hsg\three_lens\PRODUCER\evidence\**` | 生成 | `run5/`（修订契约后最终正式证据）、`run4/`/`run3/`/`run2/`（前次同结论留档）、`run1/`（被预检拒绝的空尝试）、`redfirst/`（7 条）、`case_list.json` |

未写：`ui/src/**`、`ui/constellation.html`、`ui/react/**`、`public/**`、`current-note.md`、f37 spec/tasks、H14/legacy/F701 documents 正文、`.anchors/**`。

---

## 二、producer 行为（实现要点）

1. **默认 = 三语料 135**：`f701`（`.eureka/.anchors/specs/F701_eureka-prokaryon/*.md`，5）＋ `legacy`（`test_reports/f37/hsg/new_standard/documents/*.md`，86）＋ `h14`（`test_reports/f37/hsg/h14/documents/*.md`，44）。`FIXED.json` 与非 `.md` 不扫描。
2. **可选单跑**：`--corpus f701|legacy|h14`；`--documents-dir` 为**显式 legacy 逃生口**，单独使用即拒绝（要求 `--corpus legacy`）。
3. **分类**：H14 读 `h14/b/classification.json`（`family`/`kind`）；F701/legacy 无分类表 → 机械映射 `closure→state`、`craft→craft`、其余→`other`，`kind = claim_type`。
4. **`lens` 唯一由 `status` 推导**：`closed→closed`、`declared|reopened→open`、`unverified→unknown`、`archived→archived`；其他 status → 整轮 `STATUS_UNSUPPORTED`（不猜测）。
5. **root**：`core.merkle.merkle_root(sorted(leaves, key=(anchor_id, generation)))` 覆盖全部 135（含 `archived`）；**不经** `active_leaves`/`select_leaves`/`fold_constellation` 活跃集裁剪；`root_leaf_count != 135` 即整轮失败。
6. **身份唯一**：`(anchor_id, generation)` 重复 → `DUPLICATE_IDENTITY`。
7. **成员排序** = root 排序（`anchor_id,generation`），确定性；写盘为临时文件 + `os.replace` 原子替换。
8. **拒绝码**：`STATUS_UNSUPPORTED` / `CORPUS_EMPTY` / `DUPLICATE_IDENTITY` / `ROOT_LEAF_COUNT` / `COUNT_MISMATCH` / `DOC_UNREADABLE` / `LEGACY_CARRIER` / `HEADER_POSITION_INVALID` / `HEADER_SCHEMA_INVALID` / `HEADER_NO_CLAIM` / `HEADER_CLAIM_COUNT` / `CLASSIFICATION_MISSING` / `WALL_EXCEEDED` / `STALL`。
9. **`--selfcheck`**：counts ↔ members 独立复算、lens ↔ recount、member.status→lens、root 重算、corpus 复算、**字段名层无 `active*`/`current`/`fixed`**（含 provenance 墓碑）、provenance 键集严格等于 CONTRACT §三、无 v2 投影块、完整批冻结表（30/18/1/86/116/19/135）；**不依赖旧 44 pinned oracle**（`--oracle/--audit/--pin-oracle` 已随 v2 链移除）。
10. **无 node 调用**：producer 与测试均为纯 Python（本机 node 经 subprocess 的约束未触发，也未启动 dev/server/桥）。
11. **修订契约口径（本次）**：provenance **删除** `active_semantics`（删除由「字段不存在」表达，未换名重生）；A7 判据 = 任意深度**字段名**不得以 `active` 开头、不得等于 `current`/`fixed`；**文本层不拦**——`asserted_status` 原文（如 `current-note.md` 文件名）逐字保留。

---

## 三、命令与结果

```powershell
# 生成快照 + 报告（默认三语料）
python modules\模块13_Homura-s-gun锚点契约\ui\real_snapshot.py `
  --reports-dir test_reports\f37\hsg\three_lens\PRODUCER --quiet

# 自检（不写盘）
python modules\模块13_Homura-s-gun锚点契约\ui\real_snapshot.py --selfcheck

# 单语料
python ...\real_snapshot.py --corpus f701|legacy|h14 --no-write --quiet

# 正式测试（F40 唯一入口）
python test_reports\_harness\test_entry_adapter.py `
  --script test_reports\f37\hsg\three_lens\PRODUCER\test_producer_v3.py `
  --evidence-dir test_reports\f37\hsg\three_lens\PRODUCER\evidence\run5 `
  --case-timeout-s 120 --whole-timeout-s 120 --mdlt-gate off `
  --json-out ...\evidence\run5\adapter_summary.json
```

适配器结果（`run5`，修订契约后最终复跑）：`PASS 1 / FAIL 0 / BLOCKED 0 / UNDECIDABLE 0`，`total_wall=2.706s`，脚本自报 `case_result.json → PASS 12/12`（证据 `evidence/run5/01_test_producer_v3.py/{result.json,case_result.json,time_wall.json,resources.json}`；`run4`/`run3`/`run2` 为前次同结论留档）。

**与派发命令的一处偏差（如实记录）**：派发给出 `--whole-timeout-s 300`，适配器预检硬性要求 `>120s` 需 `--approved-overrun`（`approval_ok=False reason=whole_timeout_s=300.0s>120s`）。本套件实测 ≈2.2s，改用 `--whole-timeout-s 120`（更严，不弱化闸门），未使用审批参数冒充人类授权。`evidence/run1/` 为该被拒预检的空目录尝试（未 spawn，非产品结论）。

单跑核对：`f701 docs=5 rings 0/5/0 band=0`；`legacy docs=86 rings 0/0/0 band=86`；`h14 docs=44 rings 30/13/1 band=0`。

---

## 四、逐项计数（机器可读证据）

`test_reports/f37/hsg/three_lens/PRODUCER/counts.json`：

| 项 | 期望 | 实测 | 判据 |
|---|---:|---:|---|
| global | 135 | **135** | A1 |
| archive lens | 116 | **116** | A2 |
| unclosed lens | 19 | **19** | A3 |
| rings closed/open/unknown | 30/18/1 | **30 / 18 / 1** | A4 |
| archive band | 86 | **86** | A5 |
| corpus f701/legacy/h14 | 5/86/44 | **5 / 86 / 44** | §二 |
| by_status | closed30/declared18/archived86/unverified1 | **同** | §二 |

`root_leaf_count = 135`；`root = sha256:d7c02b2576043edcb97bf2a3ec4a055896f752c55a4efec7be3e808766525928`（`root.json` 与快照一致；独立 RFC 6962 复算（测试内自实现 `MTH`，不 import producer）得同一值）。

独立双算：`counts_double_recount` 从 `members` 重新分组，与 `counts`/`lens` 全等。

---

## 五、红先证（RED / GREEN）

`--red` 逐条：RED 期望结构化拒绝码（或断言失败），GREEN 期望同一判据在干净输入上通过。证据 `evidence/redfirst/redfirst.{json,log}`。

| # | 用例 | RED（注入） | 期望 | 实测 | GREEN |
|---|---|---|---|---|---|
| R1 | `status_active_refused` | 某 claim `status="active"` | `STATUS_UNSUPPORTED` 整轮拒绝 | `STATUS_UNSUPPORTED` | ✅ 干净快照通过 |
| R2 | `status_unknown_refused` | `status="pending-ish"` | `STATUS_UNSUPPORTED`（不猜测） | `STATUS_UNSUPPORTED` | ✅ |
| R3 | `root_leaf_count_134_refused` | `root_leaf_count` 改为 134 | `ROOT_LEAF_COUNT` | `ROOT_LEAF_COUNT` | ✅ |
| R4 | `archived_in_rings_refused` | 归档成员 `lens` 改为 `closed` | `COUNT_MISMATCH`（band/环复算不符） | `COUNT_MISMATCH` | ✅ |
| R5 | `duplicate_identity_refused` | 同 `(anchor_id, generation)` 两次 | `DUPLICATE_IDENTITY` | `DUPLICATE_IDENTITY` | ✅ |
| R6 | `asserted_status_not_classifying` | 改 `asserted_status`（含 root/环） | lens 与 root 均不变、`asserted_status` 原样投影 | `lens_equal=True asserted_projected=True`，root 不变 | ✅ |
| R7 | `active_field_name_refused`（修订契约新增） | 在 provenance 注入 `active_semantics="removed"` | `COUNT_MISMATCH`（`active*` 字段名一律拒绝，含墓碑） | `COUNT_MISMATCH` | ✅ |

`red_first.green = true`，`cases = 7`，`passed = 7`（要求 ≥3）。

---

## 六、验收自证（T1 范围）

| # | 判据 | 结论 | 证据 |
|---|---|---|---|
| A1 | global 135 | 成立 | `counts.json:global`；`counts_double_recount` |
| A2 | archive 116 | 成立 | `counts.json:archive` |
| A3 | unclosed 19 | 成立 | `counts.json:unclosed` |
| A4 | rings 30/18/1 | 成立 | `counts.json:rings` |
| A5 | band 86 且 legacy 不入三环 | 成立 | `legacy_not_in_rings`（86 条全 `archived`） |
| A6 | root 覆盖 135 | 成立 | `root.json` + `root_covers_135_independent` |
| A7 | 无 active/current/fixed **字段名**；文本层仅 `asserted_status` 原文 | 成立 | `no_active_current_fixed`（`evidence/run5/01_test_producer_v3.py/result.json`）：字段名 0；`active` 文本 0 / `fixed` 0 / `current` 1（仅在 `asserted_status` 字符串值内） |
| A8 | `asserted_status` 不参与分类 | 成立 | `asserted_status_not_classifying` + R6 |
| A10 | 默认 135、旧 44 仅 fixture | 成立 | `default_not_44` + `v2_fixture_44_regression`（v2/44，status 30/13/1，root 存在） |
| A11 | 红先证 | 成立（7 条） | `evidence/redfirst/` |
| A9 | 三镜切换 / DOM / 截图 | **不在 T1 范围**（T2） | — |

---

## 七、残差与交接（不代签、不越界）

1. **R-1 [阻塞 T2 相关] UI/model 仍按 v1/v2 读同一文件**：`ui/src/real_model.js` 与 `ui/tests/real_model*.test.mjs` 校验 `hsg-real-snapshot/v1|v2` 并读取 `ui/data/real_snapshot.json`；v3 默认落地后这些既有测试会红。属 T2 写面，T1 未改。
2. **R-2 [已按修订契约关闭] provenance 墓碑字段已删除**：原 `active_semantics="removed"` 已从 producer 与快照移除，provenance 键集严格等于 CONTRACT §三 七字段；A7 由「字段名为 `active*` 即拒绝」表达（R7 证明该闸门可红）。**文本层仍有 1 处 `current`**：某条 `asserted_status` 散文里的 `current-note.md` 文件名（CONTRACT §一-3 允许 `asserted_status` 原样投影；判据已证「所有出现均在字符串值内、无字段名归属」）；`active` / `fixed` 文本出现 0 次。若组级今后要求连 `asserted_status` 原文也清洗，需人类裁定「散文保真 vs 词表洁净」，T1 不擅自改写源 claim 数据。
3. **R-3 [交接] `ui/serve.py` 拒绝 v3**：`ALLOWED_SNAPSHOT_SCHEMAS = {v1,v2}`，`/api/summary` 对 v3 会 `503 unavailable`。不在 T1 写面，需 T2/组级补 `hsg-real-snapshot/v3`。
4. **R-4 [交接] `ui/README.md` 仍描述 v1/44 与旧链**，属文档面。
5. **R-5 [已移除能力] v2 pinned oracle / audit 交叉校验链**随 v2 语义一并删除（契约 §三 不再输出 `oracle`/`oracle_drift`/`audit_crosscheck`）。旧 44 证据保留在 `fixture_v2_44.json` 与历史证据目录，未被覆盖。
6. **R-6 [未做] f37 spec/tasks/current-note 未更新**（T1 禁写）；全局闭合与文档同步归主线程 G2 / 组级 owner。
7. **R-7 [数据事实] `F701` 5 篇为 document claims（`evidence`×4 / `custom`×1），`family` 机械映射后全为 `other`**；`asserted_status` 原文「未闭合」仅作文本投影，不参与分类（符合 CONTRACT §一-3）。
8. **R-8 [未做] 通道 B（MDLT 真实 UI 注入）**：T1 无 UI 面；A9 的通道 B 归 T2/T3。

---

## 八、三段交接

- **工程过程**：读 CONTRACT → 探测三语料 → 备份 v2/44 fixture → 改写 producer → `--selfcheck` → 生成 v3 + counts/root → 写 12 条回归 → F40 适配器 PASS → **修订契约：删 `active_semantics`、A7 改为字段名层判据、新增 R7、重生成、`run5` 复跑 PASS**。
- **交接状态**：T1 交付物已落盘并自证；**未闭合项 = R-1/R-3/R-4 的跨节点交接**，T1 范围内 `已闭合`。
- **最终结果**：`135 / 116 / 19 / 30-18-1 / 86` 全部成立；root `sha256:d7c02b25…525928` 覆盖 135（与修订前一致，证明删除动作不触及 merkle）；红先证 7/7；快照 `active` 字段名 0、`active` 文本 0。
