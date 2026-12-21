# f37 Homura-s-gun · 叶 L2 诊断报告（真相 / 证据模型）

> 任务：判定「账本 / `.anchors` / U2 投影 / B7 readmodel」四者关系，并解释 `ref_fold.support_mask` 恒 0 与「已闭合却 consistent=false」的机制性原因。
> 约束：只读诊断；未改产品代码、未跑 live、未写 `.anchors/` 或共享 `b7/`、未重启/杀进程。
> 数据时点：`events.jsonl` 末行 seq=10158（2026-10-29T22:46 左右落盘）；`readmodel.sqlite` last write 2026-10-29 18:27；`.anchors/` 扫描 86 个有效锚点。
> **本报告不宣称闭合**：结论状态 = **未闭合 / 当前不可判定**（只读证据模型诊断，未做运行期修复验证）。

---

## 0. 结论速览（假设 → 证据 → 判定）

| # | 假设 | 证据 | 判定 |
|---|---|---|---|
| H1 | 账本是权威事实，锚点是声明，U2/B7 都是派生 | `u1_governance_ledger.py:4-9,167-177,303-304`；`b7_readmodel.py:4-7,16-17`；`u2_upgrade_reconcile.py:402-489` | **成立**。账本 = append-only 事实；`.anchors` = 可写声明（claim）；U2 投影与 B7 readmodel 均为派生/缓存，可重建 |
| H2 | `support_mask` 恒 0 是「从未计算」 | `b7_readmodel.py:598-600,703-705` 确实逐事件调用 `support_bit_index`；`ref_fold` 960 行全 0 | **不成立**。它被计算，但**谓词在真实数据上永远不成立**（`【锚点域】` 在 10,158 条事件中出现 **0** 次） |
| H3 | `support_mask` 被后续覆盖 | `update()` 用位或 `ref_fold.support_mask | excluded.support_mask`（`b7_readmodel.py:720`），冷建直接写入（`:626-630`） | **不成立**。没有清零/覆盖路径；是输入位从未产生 |
| H4 | 「已闭合」锚点 `consistent=false` 是锚点说谎 | `S2:probe` 锚点 `status=已闭合`，但 `reconcile` 行 `projected_status=当前不可判定`、`evidence_state=UNVERIFIED`、`support_mask=0`、`consistent=0` | **不成立**。是证据通道失效：声明侧正常，证据侧 0 位；两套实现都把「无证据」判为不一致 |
| H5 | 539–543 条同源 `状态_标注` 是 B7 新发射器自环 | 12 个 ref 的 6,486 条注记全部是 **legacy `reconcile_anchors` → `_log_human_intervention`**，`decision` 前缀为「标记'人类直接介入/外部变更'」；B7 新注记每个 ref 仅 1 条 | **不成立（归因需纠正）**。自环主体是 **legacy 三方对账路径**，不是 W4 `emit_annotations`；W4 的 per-basis 去重是有效的 |
| H6 | 自环会收敛 | 同一 ref 每趟追加 1 条，且新注记不被 `_governance_record_supports` 认作支撑（`source=系统自动` 被过滤、无 marker） | **不成立**。无幂等键、无状态变化、无抑制条件，单调增长 |

---

## 1. 四者关系与数据流

### 1.1 角色表

| 资产 | 角色 | 权威性 | 谁可写 | 关键证据 |
|---|---|---|---|---|
| `模块1_治理事件日志/data/events.jsonl` | **权威事实账本**（append-only；治理裁决 / 审查结论 / 状态标注） | **权威**（对「发生过什么」） | 仅 U1 `append()`；调用方经 `append_event_to_ledger` 鸭子类型注入 | `u1_governance_ledger.py:4-9`（JSONL append-only）、`:34`（路径）、`:167-177`（append/replay 入口）、`:303-304`（真实写盘） |
| `.anchors/*.json` | **声明 / 主张**（claim；`id/status/handover_sections/content_fingerprint`） | **权威**（对「声明了什么」），但**不是事实证明** | Homura（直接模式 `_write_checkpoint_anchor`）或经批准的上交写锚点路径；人类可直接写 | `u0_governance_consumer.py:632-700`（写锚点）、`:3043-3063`（读锚点作源 A） |
| U2 投影（`u2_state_projection.py` / `u2_upgrade_reconcile.py`） | **派生运行态视图**（replay 事件流 + 锚点声明） | 派生，不持久化为真相 | U2 自身（内存 + 派生表/账本注记） | `u2_state_projection.py:357-404`（ledger 注入/append）、`u2_upgrade_reconcile.py:402-489`（三方对账）、`:604-730`（fold 对账） |
| B7 `data/b7/readmodel.sqlite` | **派生读模型 / 物化缓存**（`ref_fold` / `anchor` / `reconcile` / `annotation_span`） | 派生，可删可重建 | 仅 `b7_worker.py` 的 `ReadModel`（`b7_readmodel.py`） | `b7_readmodel.py:4-7,16-17`（自述派生、可重建）、`:82-157`（DDL）、`:815-917`（扫锚点写 `anchor`/更新 `anchor_hash`） |

**一句话**：账本记「发生了什么」，锚点记「声称了什么」；U2 是「按账本 + 锚点现场推导」，B7 是「把推导结果物化到 SQLite 的缓存」。只有账本 append-only 不可变；锚点是可覆盖声明；U2/B7 都可从 `L + A` 重建。

### 1.2 数据流（正常 W4 路径）

```
.anchors/*.json ──scan_anchors()──┐
                                  ├─> B7 ReadModel(anchor/content_sha/ref_fold)
events.jsonl ──update()/cold_build()──┘            │
                                                   ├─> reconcile_from_fold(folds, payloads)
                                                   │        │
                                                   │        ├─> reconcile 表 / result.json（派生快照）
                                                   │        └─> emit_annotations()（仅 UNVERIFIED/CONTRADICTED）
                                                   │                 │
                                                   │                 └─> outbox.jsonl ─> 账本 append（注记回流）
                                                   └─> support_mask（9 bit，仅由账本事件折叠）
```

- 扫锚点：`b7_readmodel.py:815-917`；`anchor_hash` 回写 `ref_fold`：`:912-914`。
- 账本折叠：冷建 `b7_readmodel.py:580-630`；增量 `:683-755`。
- 对账求值：`u2_upgrade_reconcile.py:604-730`。
- 注记发射：`u2_upgrade_reconcile.py:952-1107`；worker 把发射事件写入 outbox：`b7_worker.py:428-450`，随后由 U1/桥消化为账本事件。
- 读模型落 `reconcile`：`b7_worker.py:462-474`；`result.json`：`:478-493`。

### 1.3 第二条（legacy）数据流：自环路径

```
u0 turn boundary (legacy) ──> reconcile_all()
   └─> read_anchor_states() 读 .anchors/*.json
       └─> reconcile_anchors(anchor_states)
           ├─> ledger.replay(ref) 读全部事件（含自己上一趟写的注记）
           ├─> _projected_status() → 恒「当前不可判定」
           ├─> _governance_record_supports() → False（系统自动被过滤 + 无 marker）
           └─> _log_human_intervention() → 追加 1 条 状态_标注(source=系统自动)
```

- 触发点：`u0_governance_consumer.py:2695-2700`（`if b7_engine_is_legacy(): _RECONCILE_EXECUTOR.submit(reconcile_all)`）。
- 入口：`u0_governance_consumer.py:3066-3077`；源 A 读取：`:3043-3063`。
- 三方对账：`u2_upgrade_reconcile.py:402-489`。
- 注记落账：`u2_upgrade_reconcile.py:363-399`（`append_event_to_ledger` 在 `:398`）。

> **关键结构性事实**：同一份账本同时被 W4 与 legacy 两条路径消费；legacy 每趟都向同一账本追加自己的诊断注记，而 W4 又把账本当唯一证据源。两套路径对「什么算证据」的定义不一致，是后续所有表象的根。

---

## 2. 为什么 `ref_fold.support_mask` 全 = 0

### 2.1 计算与写入路径（确认「计算了」）

- 谓词定义：`b7_readmodel.py:213-235`。
  - `source ∈ {人类裁决, 规则引擎, GN-004}`：`:36-38,224-229`
  - `event_type=permission_裁决 ∧ decision=allow` 或 `event_type=审查_结论 ∧ decision∈{通过,警示放行}`：`:40-43,230-232`
  - `【锚点域】 ∈ rationale`：`:44,233-234`
  - 返回 `source_index*3 + status_index`：`:235`
- 冷建逐事件折叠：`b7_readmodel.py:598-600`。
- 增量逐事件折叠：`b7_readmodel.py:703-705`。
- 写入 `ref_fold`：冷建 `:626-630`；增量 `INSERT ... ON CONFLICT DO UPDATE support_mask = ref_fold.support_mask | excluded.support_mask` `:715-737`（位或，不清零）。
- DDL 默认 0：`b7_readmodel.py:87-96`。
- W4 侧同义实现：`u2_upgrade_reconcile.py:567-601`；同一谓词：`u2_annotation_span.py:192-215`。

### 2.2 真实数据：0 个事件满足谓词

以 10,158 条账本事件复算（只读脚本）：

| 条件 | 数量 / 结果 |
|---|---|
| 事件总数 | 10,158 |
| `rationale` 含 `【锚点域】` | **0** |
| `support_bit_index != None` 的事件 | **0** |
| 「近似命中」：source∈三治理源 + 肯定裁决（permission allow / 审查通过·警示放行）但无 marker | **798**（`permission_裁决` 750 + `审查_结论` 48） |
| `ref_fold.support_mask` 非 0 行 | **0 / 960**（全 0） |
| 事件类型 | 状态_标注 7,805 / permission_裁决 2,295 / 审查_结论 58 |
| source | 系统自动 9,182 / 人类裁决 539 / 规则引擎 379 / GN-004 58 |

反例（真实存在但不满足谓词）：

- seq 38，id `80d71b9f9ddc4c0a8171a109edb1ba78`，2026-08-13T16:59:48Z，`permission_裁决` / `规则引擎` / `allow`，`checkpoint_ref=per_1`，`rationale="U3 裁决：agent='eureka' action='read' resource='/data' -> allow"` —— **无 `【锚点域】`**，不计位。
- 同理 750 条 permission allow、48 条 审查_结论 通过/警示放行全部被 marker 条件挡掉。

### 2.3 生产者侧：marker 只在「锚点类上交被批准」路径写入

- marker 常量：`u0_governance_consumer.py:1732-1735`。
- 唯一写入点：`u0_governance_consumer.py:1792-1821`（仅 `submission_type=="anchor" && decision=="allow"`，`rationale = "【锚点域】" + rationale`，`closure_status = payload.anchor.handover_status`）。
- 账本事实：10,158 条事件里 **0 条**带 marker ⇒ 该分支**从未在现网数据中成功落账**（或从未被走到）。
- 与之并列的锚点写入路径 `_write_checkpoint_anchor`（`u0_governance_consumer.py:632-700`）直接写 `.anchors/*.json`，只把 `evidence_ref` 记为**触发它的普通事件 id**（`:688-694`），**不产生**锚点域裁决事件。

### 2.4 判定

> **不是「从未被计算」，也不是「计算了但被覆盖」，而是「计算条件永远不成立」**：
> 谓词的 marker 条件在真实账本中 0 命中；marker 的唯一生产分支（anchor 类上交批准）在现网数据中从未产生事件；而实际写锚点的主路径（`_write_checkpoint_anchor`）不产生 marker。于是 `support_bit_index` 恒返回 `None`，`support_mask` 恒 0，且位或累积路径没有机会写入任何位。

**可复算查询**（只读）：

```python
import json, collections
p = r"D:\eureka_agent\modules\模块1_治理事件日志\data\events.jsonl"
rows = []
seq = 0
for ln in open(p, encoding="utf-8", errors="replace"):
    if not ln.strip():
        continue
    seq += 1
    try:
        e = json.loads(ln)
    except Exception:
        continue
    e["_seq"] = seq
    rows.append(e)
print("events", len(rows))
print("marker", sum("【锚点域】" in str(e.get("rationale") or "") for e in rows))
print("types", collections.Counter(str(e.get("event_type")) for e in rows))
```

```python
import sqlite3
p = r"D:\eureka_agent\modules\模块0_核适配层\data\b7\readmodel.sqlite"
c = sqlite3.connect("file:" + p + "?mode=ro", uri=True)
print(c.execute("SELECT support_mask, COUNT(*) FROM ref_fold GROUP BY support_mask").fetchall())
print(c.execute("SELECT evidence_state, consistent, COUNT(*) FROM reconcile GROUP BY evidence_state, consistent").fetchall())
```

实测输出：`marker 0`；`support_mask=0` 共 960 行；`UNVERIFIED/0` 12 行、`NO_CLAIM/0` 8 行。

---

## 3. 为什么「已闭合」锚点（如 `S2:probe`）也 `consistent=false`

### 3.1 两条实现的 `consistent` 定义

| 路径 | `consistent` 定义 | `has_governance_record` | 代码 |
|---|---|---|---|
| legacy `reconcile_anchors` | `anchor_status == projected_status` | `_governance_record_supports(events, anchor_status)` | `u2_upgrade_reconcile.py:465-466` |
| W4 `reconcile_from_fold` | `evidence_state == "SUPPORTED"` | `assessment["support"]` | `u2_upgrade_reconcile.py:706-709` |
| W4 四值判定 | `claim` 非空时：同状态位→support；异状态位→contradiction；两者皆无→UNVERIFIED | — | `u2_annotation_span.py:498-518` |

### 3.2 legacy 路径：投影恒「当前不可判定」

- `_projected_status()` 调 `evaluate_closure({"id": ref}, gn004_conclusion)`：`u2_upgrade_reconcile.py:319-331`。
- `_extract_gn004_conclusion()` **声明上只找 `审查_结论`，但结尾无条件 `return None`**：`u2_upgrade_reconcile.py:299-316`（`:316`）。
- 因此即使账本已有 58 条 `审查_结论`（31 通过 + 17 警示放行 + 6 阻断），legacy 投影仍恒为 `当前不可判定`。
- 于是任何声称 `已闭合` / `未闭合` 的锚点：`anchor_status != 当前不可判定` ⇒ `consistent=False`（`u2_upgrade_reconcile.py:465`）。

### 3.3 W4 路径：证据 0 位 ⇒ 一律 UNVERIFIED

- `support_mask=0` ⇒ `evidence_mask=0` ⇒ `support=False, contradiction=False` ⇒ `state=UNVERIFIED`：`u2_annotation_span.py:498-518`。
- `consistent = (state == SUPPORTED)` ⇒ `False`：`u2_upgrade_reconcile.py:706`。
- 于是 4 个 `已闭合` 与 8 个 `未闭合` 共 12 个有声明锚点全部 `UNVERIFIED / consistent=false`；74 个 `当前不可判定` 为 `NO_CLAIM / consistent=false`（`NO_CLAIM` 的 `consistent` 也为 false，因为定义就是「只有 SUPPORTED 才 true」）。

### 3.4 实测（只读 sqlite）

`S2:probe`：

- 锚点文件 `.anchors/S2_probe.json`：`status="已闭合"`，`content_fingerprint="7943e1b5c8590c8a41d911e87b5da08d"`，`updated_at=2026-08-20T20:51:32+08:00`。
- readmodel `reconcile` 行：`anchor_status=已闭合`、`projected_status=当前不可判定`、`consistent=0`、`has_governance_record=0`、`human_intervention=1`、`evidence_state=UNVERIFIED`、`reason_code=R-UNVERIFIED`、`support_mask=0`。

全表：

- `reconcile` 共 20 行：`UNVERIFIED=12`、`NO_CLAIM=8`；`consistent=0` **20/20**。
- 86 个有效锚点：`已闭合=4`、`未闭合=8`、`当前不可判定=74`。
- 因此「已闭合却 false」不是个例，而是 **12/12 有声明锚点的必然结果**（0 证据位 + 硬编码 legacy 投影）。

### 3.5 判定

> **`consistent=false` 是「无证据」的诚实表达，不是「锚点内容与事实矛盾」的判决。** 当前系统把这个区分压平成了单个 bool；四值语义只存在于 add-only 字段 `evidence_state`，而消费者/UI 若只看 `consistent` 会把「未验证」误读为「不一致/可疑」。

**标签**：`[产品缺陷]`（legacy 投影硬编码 None；`consistent` 单 bool 压平四值）+ `[数据债]`（12 条历史声明无证据）+ `[设计缺失]`（证据谓词无生产者接入主写路径）。

---

## 4. claim-evidence 语义：应有定义 vs 当前实现

### 4.1 应有定义（按现有 CONTRACT 语义重构）

| 证据态 | 判定条件（claim = 锚点 `status`） | 所需证据类型 | 当前是否可达 |
|---|---|---|---|
| **SUPPORTED** | `claim` 非空（`已闭合`/`未闭合`）且存在「同 ref + 同 status_index」的**治理性肯定裁决**事件 | `permission_裁决(allow)` 或 `审查_结论(通过/警示放行)`；`source ∈ {人类裁决, 规则引擎}`；`rationale` 带 `【锚点域】`；`closure_status == claim`；`checkpoint_ref == anchor.id` | **理论可达，实测 0**（marker 0、source 位 0） |
| **CONTRADICTED** | `claim` 非空且存在「同 ref + 不同 status_index」的治理性肯定裁决；矛盾优先于支撑 | 同上，但 `closure_status != claim`（例如锚点声称已闭合，存在同域 `未闭合` 批准） | **理论可达，实测 0**（`evidence_mask` 恒 0，`contradiction` 恒 False） |
| **UNVERIFIED** | `claim` 非空且 `evidence_mask == 0`（无任何可用治理证据） | 无（有声明、无证据） | **实测 12** |
| **NO_CLAIM** | `claim` 为空（`anchor_status == 当前不可判定`）；证据再多也不改判 | 无（无一致性声明） | **实测 74**（gauge）/ 8（当前 reconcile 表） |

实现位置：`u2_annotation_span.py:452-532`（判定序 `:463-473`；位过滤 `:467-468`；矛盾优先 `:470-473`），`SUPPORT_MASK_EVIDENCE_BITS` 只取 source 0/1、忽略 source 2（GN-004）：`:135-142`。

### 4.2 当前实现的语义空洞（逐条）

1. **「证据」被窄化为「带 marker 的肯定裁决」，而 marker 无生产者接入主写路径**  
   `b7_readmodel.py:233` / `u2_annotation_span.py:212` 要求 marker；唯一生产者 `u0_governance_consumer.py:1818` 只在 anchor 类上交批准时执行；主写路径 `_write_checkpoint_anchor`（`:632-700`）不产生该事件。结果：**有声明就必然 UNVERIFIED**。  
   标签：`[设计缺失]` + `[产品缺陷]`（写路径与证据路径不原子）。

2. **GN-004 在存储层保留、在语义层忽略，但 legacy 投影又硬编码忽略所有审查结论**  
   - W4：`SUPPORT_MASK_EVIDENCE_BITS` 明确排除 source 2（`u2_annotation_span.py:135-142,499-507`），这是 2026-10-28 的 G1-C 裁决，**设计上可解释**。  
   - legacy：`_extract_gn004_conclusion()` 无条件 `return None`（`u2_upgrade_reconcile.py:316`），即使账本有 58 条 `审查_结论` 也永远投影 `当前不可判定`。这是**过期实现**，不是设计取舍。  
   标签：`[产品缺陷]`（legacy 未随 S3b 更新）+ `[设计缺失]`（两套语义并存）。

3. **「claim」只取锚点自己的 `status` 字段，未绑定 `content_fingerprint` / `evidence_ref`**  
   `anchor_status_of` 读 `status`（`u2_annotation_span.py:294-310`）；证据谓词只比对 `checkpoint_ref` + `closure_status`，不要求 witness/内容指纹一致。  
   ⇒ 一条同 ref、同状态的旧 allow 可以永久「支撑」后续任何内容版本的声明；无法区分「批准的是哪个版本的锚点」。  
   标签：`[设计缺失]`（claim-evidence 绑定不足）。

4. **负证据不可表达**  
   账本有 6,338 条 `未闭合`、3,493 条 `已闭合` 的状态标注，但 `状态_标注` 不满足肯定裁决白名单（`u2_upgrade_reconcile.py:1176-1192`；`b7_readmodel.py:230-232`），也不带 marker。⇒ 「有事实表明它没闭合」永远不能形成 `CONTRADICTED`，只能形成 `UNVERIFIED`。  
   标签：`[设计缺失]`（四值只实现了两值半）。

5. **`support_mask` 是无时序的并集**  
   `fold_events` 用 `set` + 位或（`b7_readmodel.py:339-350`），`update()` 也是位或（`:720`）；`assess_evidence` 不看 seq/时间。⇒ 任一条历史肯定裁决永久有效；无撤销、无过期、无「最新裁决 wins」。  
   标签：`[设计缺失]`（证据生命周期缺失）。

6. **GN-004 的 58 条事件全部被丢弃，且其中 48 条是肯定结论**  
   实测 `审查_结论`：通过 31、警示放行 17、SOFT_BLOCK 3、HARD_BLOCK 3；W4 存储 GN-004 位但不参与语义（`u2_annotation_span.py:499-507`），legacy 连读都不读（`:316`）。  
   标签：`[设计缺失]`（G1-C 决策的代价未被 gauge 表达；`gn004_argmax` 恒空 `b7_readmodel.py:14,355`）。

---

## 5. 12 条自指回环的精确发生链

### 5.1 规模与归属

- 12 个 ref 的「锚点变更检测」注记共 **6,486 条**（`rationale` 含「锚点变更检测：无对应事件流操作，疑似人类介入或外部变更」）。
- 每个 ref **538–542 条**（含最后 1 条 W4 B7 open 注记后为 539–543 条，与任务简报的 539–543 对齐；**纯 legacy 自环为 538–542**）。
- 12 个 ref 恰好是 4 个 `已闭合` + 8 个 `未闭合` 的有声明锚点；74 个 `当前不可判定` 不参与（W4 不发射，legacy 也会判 human_intervention，但历史数据中这 12 个是主要承载者）。

| ref | legacy 自环条数 | 首 seq | 末 seq | 首条时间 | 末条时间 |
|---|---:|---:|---:|---|---|
| F24:CG:C1:B03-D08-3835538 | 542 | 3399 | 10098 | 2026-10-19T22:35:12+08:00 | 2026-10-28T20:17:37+08:00 |
| F24:CG:C1:V04-a-3669199 | 542 | 3400 | 10099 | 2026-10-19T22:35:14+08:00 | 2026-10-28T20:17:42+08:00 |
| F24:CG:C1:V04-a-6535524 | 542 | 3401 | 10100 | 2026-10-19T22:35:16+08:00 | 2026-10-28T20:17:48+08:00 |
| S2:probe | 540 | 320 | 10101 | 2026-08-21T14:13:40+08:00 | 2026-10-28T20:19:12+08:00 |
| S3a:Case6:步1 | 542 | 321 | 10102 | 2026-08-21T14:13:41+08:00 | 2026-10-28T20:20:27+08:00 |
| S3a:Case8:anchor-01 | 542 | 333 | 10103 | 2026-08-21T14:17:21+08:00 | 2026-10-28T20:20:36+08:00 |
| S3a:Debug:submit-entry-01 | 540 | 322 | 10104 | 2026-08-21T14:13:41+08:00 | 2026-10-28T20:22:15+08:00 |
| S5:test:anchor-01 | 540 | 3378 | 10105 | 2026-10-17T15:02:34+08:00 | 2026-10-28T20:23:22+08:00 |
| Sandbox:CosmologyDoc:anchor-02 | 540 | 3266 | 10106 | 2026-10-10T23:52:39+08:00 | 2026-10-28T20:23:34+08:00 |
| T16:4d:probe-homura-boundary-r2-20260905 | 538 | 787 | 10084 | 2026-09-05T22:27:08+08:00 | 2026-10-28T19:50:11+08:00 |
| T16:4d:probe-homura-boundary-r2 | 538 | 777 | 10085 | 2026-09-05T20:53:09+08:00 | 2026-10-28T19:50:21+08:00 |
| sandbox:sanguo-demo:anchor-01 | 540 | 3205 | 10107 | 2026-10-10T18:09:53+08:00 | 2026-10-28T20:23:45+08:00 |

### 5.2 以 `S2:probe` 为例的完整链路（事件 id / seq / 时间）

1. **触发**：每个会话回合边界，legacy 引擎执行 `_RECONCILE_EXECUTOR.submit(reconcile_all)`（`u0_governance_consumer.py:2697-2698`）。
2. **读源 A**：`read_anchor_states()` 扫 `.anchors/*.json`，得到 `S2:probe -> 已闭合`（`u0_governance_consumer.py:3043-3063`）。
3. **回放源 B/C**：`reconcile_anchors()` 对 `S2:probe` 调 `_replay_events(ledger, ref)`（`u2_upgrade_reconcile.py:463` → `:264-296`），返回该 ref 的**全部历史事件，包括上一趟自己写的注记**。
4. **投影**：`_projected_status()`（`:319-331`）调 `_extract_gn004_conclusion()`（`:299-316`），后者即使看到 `审查_结论` 也 `return None`；`evaluate_closure` 得 `当前不可判定`。
5. **比对**：`consistent = 已闭合 == 当前不可判定` ⇒ `False`（`:465`）。
6. **支撑判定**：`_governance_record_supports()`（`:334-360`）遍历事件：
   - `source=系统自动` 的既往注记在 `:348-356` 被 `continue`；
   - 其余 798 条肯定裁决无 `【锚点域】`，在 `:356` 被 `continue`；
   - 结论 `supports=False`。
7. **判人类介入**：`human_intervention = (not consistent) and (not supports)` ⇒ `True`（`:467`）。
8. **落账**：`_log_human_intervention()`（`:363-399`）构造 `event_type=状态_标注`、`source=系统自动`、`closure_status=已闭合`、`rationale="锚点变更检测：无对应事件流操作，疑似人类介入或外部变更（B7 三方对账）"`，经 `append_event_to_ledger`（`:398`）→ `u1_governance_ledger.append()`（`u1_governance_ledger.py:167-177`）→ `_append` 写盘（`:303-304`）。
9. **下一趟**：新注记被 `_replay_events` 读回，但因 `source=系统自动` 被过滤；锚点未变、投影未变、支撑仍未变 ⇒ 再追加 1 条。**单调 +1，永不收敛。**

首末与 B7 注记（实测）：

- 首条 legacy 注记：seq **320**，id `1ddfbc89-a2f0-4c69-8cd2-3c744e1bb59d`，`2026-08-21T14:13:40.280728+08:00`。
- 末条 legacy 注记：seq **10101**，id `8d1f173d-ec36-4fca-9bab-027c3592db45`，`2026-10-28T20:19:12.112990+08:00`。
- 唯一一条 W4 B7 open 注记：seq **10131**，id `12f3f5be-21d7-4f5c-a00e-2943676d4021`，`2026-10-29T18:02:52.495043+08:00`，`decision="B7 依据注记：UNVERIFIED（R-UNVERIFIED）"`，`rationale` 内嵌 `[b7:8e1270da...]`，`source=系统自动`。

12 条 W4 open 注记整体位于 seq **10128–10139**，每条 ref 一条（`b7_worker.py:428-450` 写入 outbox；本次数据里直接出现在账本尾部）。

### 5.3 为什么 6,486 条同源注记**不会被判 contradiction**

- `assess_evidence()` 只看 `support_mask`（`u2_annotation_span.py:498-518`）；`support_mask` 只由 `support_bit_index()` 产生。
- `support_bit_index()` 要求 `source ∈ {人类裁决,规则引擎,GN-004}`（`u2_annotation_span.py:170-178,192-215`）；**`系统自动` 不在其中** ⇒ 注记永远不产生位。
- 即使 source 勉强命中，还要求 `event_type` 是 `permission_裁决`/`审查_结论` + 肯定 decision + `【锚点域】`（`:192-215`）；注记是 `状态_标注`、无 marker ⇒ 仍为 `None`。
- `contradiction` 要求 `evidence_mask & ~support_bits`（不同状态位，`:507`）；`evidence_mask` 恒 0 ⇒ `contradiction=False`（`:503-507`）。
- 所以 6,486 条注记在 B7 眼里**完全不存在**，既不能支撑、也不能反驳；它们只能作为人读的噪声。

### 5.4 为什么不会收敛

- 没有幂等键：`_log_human_intervention` 每次 `uuid.uuid4()` 新 id（`u2_upgrade_reconcile.py:395`），不检查「同 ref 同结论的开放注记」。
- 没有状态变化：注记不改变 `.anchors` 的 `status`，也不改变 `evaluate_closure` 的输入（GN-004 提取恒 None）。
- 没有抑制条件：`human_intervention` 只由 `(not consistent) and (not supports)` 决定（`:467`），下一次仍然成立。
- 因此「读到自己上一趟注记 → 再追加」**不是 bug 的意外副作用，而是该函数的定义域内行为**：它没有任何「已经标注过」的记忆。

**标签**：`[产品缺陷]`（legacy 对账无幂等/无收敛）+ `[数据债]`（6,486 条噪声事件污染账本，且被 W2 fold 全部计入 `event_count`）+ `[设计缺失]`（legacy 与 W4 双轨并存，W4 的 per-basis 去重未覆盖 legacy）。

---

## 6. 证据协议建议（锚点写入 → 事件 → B7 只认这些事件）

> 目标：让「声明」与「证据」在**同一事务/同一提交**中产生，B7 只消费可复算、可绑定、可幂等的事件；无证据锚点显式隔离，而不是被反复注记。

### 6.1 锚点写入必须同时产生的事件

建议新增/规范化事件（8 字段治理事件，保持现有 envelope）：

```json
{
  "event_type": "锚点_证据",
  "checkpoint_ref": "<anchor.id，逐字等于锚点 id>",
  "decision": "allow",
  "rationale": "【锚点域】anchor_write; witness=<content_fingerprint>; evidence_refs=<ref1,ref2>; basis=<sha256>",
  "source": "人类裁决 | 规则引擎 | GN-004",
  "closure_status": "<已闭合|未闭合|当前不可判定>",
  "id": "<uuid>",
  "timestamp": "<ISO-8601>"
}
```

强制字段：

| 字段 | 要求 | 作用 |
|---|---|---|
| `event_type` | 固定白名单（建议 `锚点_证据`；或沿用 `permission_裁决`/`审查_结论`） | B7 只认白名单，杜绝 `状态_标注` 自证 |
| `checkpoint_ref` | **逐字等于** `anchor.id` | 禁止 `submission:` / `per_*` 跨域冒用（现有 `u2_upgrade_reconcile.py:258-285` 已有保留前缀意识） |
| `source` | `人类裁决` / `规则引擎` / `GN-004`，禁止 `系统自动` | 自注记永不成为证据 |
| `closure_status` | 三值，且等于锚点本次声明 | 支撑/矛盾按 status_index 判定 |
| `rationale` | 必含 `【锚点域】` + `witness=<content_fingerprint>` + `evidence_refs=[...]` + `basis=<idempotency sha>` | 让 B7 能把证据绑定到**具体锚点版本** |
| `witness`（建议新增可选字段，若 schema 允许） | `content_fingerprint` 或 `sha256(canonical(anchor_payload))` | 防旧证据永久支撑新内容 |
| 幂等键 | `basis = sha256(anchor.id + closure_status + witness + evidence_refs)` | 同 basis 只允许 1 条有效事件（或 latest-wins） |

写入顺序（必须原子或可补偿）：写锚点文件 → 追加证据事件 → 读回校验（`u0_governance_consumer.py:1823-1851` 已有读回范式，可复用）。任一步失败 ⇒ 不得把锚点标记为「已闭合」，返回失败/降级。

### 6.2 B7 如何「只认这些事件」

1. **事件准入白名单**：`event_type ∈ {锚点_证据, permission_裁决, 审查_结论}`；其余（`状态_标注`、生命周期事件）在 `iter_ledger_records` 之后、fold 之前直接丢弃，不进入 `support_mask`，也不进入 `event_count` 的证据计数。
2. **来源白名单**：`source ∈ {人类裁决, 规则引擎, GN-004}`；`系统自动` 一律不作为证据（现有 `_SUPPORTING_SOURCES` 已如此，应提升为 fold 层硬过滤）。
3. **marker + witness 绑定**：`【锚点域】` **且** `witness == 当前锚点 content_fingerprint`；不匹配 ⇒ 该事件对该锚点版本不产生位（防止旧 allow 永久支撑）。
4. **幂等/最新**：同一 `basis` 只计一次；同一 ref 同一 status 取 `max(seq)` 的最新证据；撤销事件（`decision=deny` 或 `closure_status` 反向）产生负位，允许 `CONTRADICTED` 可达。
5. **自注记隔离**：`状态_标注`（无论 source）永不参与 `support_mask`；W4 的 `annotation_span` 只读账本、不回灌证据位（现状已如此，应保持并在文档中钉死）。
6. **无证据锚点隔离**：单独输出 `anchor_unbacked`（ref + claim + witness + 原因），只进入 gauge 的 `UNVERIFIED` 与 UI 的「无证据」面；**不再每趟追加一条账本注记**。注记只在「证据态发生变化」时写 1 条，且带 `basis` 幂等键与 `open/close` 状态机（W4 已有 `emit_annotations` 的 per-basis 语义，可复用为唯一发射器）。

### 6.3 迁移/修复顺序（建议，不在本报告执行）

1. 先把 legacy `reconcile_anchors` 的自动落账**关掉或加幂等键**（止血 6,486 条增长）。
2. 让 `_write_checkpoint_anchor` 与证据事件同事务（或至少同提交），并让 marker 生产者覆盖该路径。
3. 修 `_extract_gn004_conclusion`（读 `审查_结论` 最新一条，按 B3 语义映射），或正式宣布 legacy 退役、只保留 W4。
4. 给 `assess_evidence` 增加 witness/seq/latest 语义，并让 `CONTRADICTED` 有可达路径。
5. 用 W4 的 `emit_annotations` 统一注记；legacy 不再直接 `append`。

---

## 7. 发现清单（带标签）

> 标签定义：`[产品缺陷]` = 代码行为与既定契约/设计不一致，可复现；`[装置]` = 测试/观测装置或运行环境导致的偏差；`[数据债]` = 历史数据已污染/缺失，需迁移或标注；`[设计缺失]` = 当前设计没有表达该语义（不是实现 bug）。

| ID | 发现 | 证据 | 标签 |
|---|---|---|---|
| F1 | `support_mask` 在真实数据上恒 0；谓词 marker 在 10,158 条事件中 0 命中 | `b7_readmodel.py:213-235`；账本复算 marker=0；`ref_fold` 960 行全 0 | `[产品缺陷]` + `[数据债]`（历史无 marker） |
| F2 | marker 唯一生产分支（anchor 类上交批准）从未在现网账本落账；主写锚点路径不产生 marker | `u0_governance_consumer.py:1792-1821` vs `:632-700`；账本 marker=0 | `[设计缺失]`（写路径与证据路径不原子） |
| F3 | legacy `_extract_gn004_conclusion` 无条件 `return None`，58 条审查结论（48 条肯定）被完全忽略 | `u2_upgrade_reconcile.py:299-316`；账本 `审查_结论=58` | `[产品缺陷]` |
| F4 | 12 个有声明锚点（含 4 个已闭合）全部 `UNVERIFIED / consistent=false`；`reconcile` 20 行全 false | `u2_upgrade_reconcile.py:706`；`u2_annotation_span.py:498-518`；sqlite 实测 | `[产品缺陷]`（症状）+ `[数据债]`（12 条无证据声明） |
| F5 | legacy 自环：12 ref × 538–542 = 6,486 条 `状态_标注`，无幂等、无收敛 | `u2_upgrade_reconcile.py:363-399,463-472`；`u0_governance_consumer.py:2697-2698`；seq 320/10101 等 | `[产品缺陷]` + `[数据债]` |
| F6 | 6,486 条自环注记既不能支撑也不能反驳（`状态_标注` + `系统自动` + 无 marker） | `u2_annotation_span.py:192-215,498-518` | `[设计缺失]`（负证据/自注记语义缺失） |
| F7 | W4 与 legacy 双轨并存：W4 per-basis 去重有效（每 ref 1 条），legacy 每趟 1 条 | `u2_upgrade_reconcile.py:952-1107` vs `:402-489`；seq 10128–10139 vs 6,486 | `[设计缺失]`（迁移未完成） |
| F8 | `consistent` 单 bool 压平四值，消费者易把「UNVERIFIED」误读为「矛盾」 | `u2_upgrade_reconcile.py:706`；`u2_annotation_span.py:505-518` | `[设计缺失]` |
| F9 | 证据谓词不绑定 `content_fingerprint`/`evidence_ref`/witness，旧 allow 可永久支撑新内容 | `b7_readmodel.py:213-235`；`u2_annotation_span.py:192-215`；`u2_upgrade_reconcile.py:604-730` | `[设计缺失]` |
| F10 | `support_mask` 无时序（并集），无撤销/过期/latest-wins | `b7_readmodel.py:339-350,720`；`u2_annotation_span.py:498-518` | `[设计缺失]` |
| F11 | `reconcile` 表仅 20 行，与 86 锚点 / gauge 的 86 口径不一致（缓存/物化不完整） | sqlite `reconcile=20` vs `.anchors` 有效 86；`b7_worker.py:462-476`（无 fold 时 `KeyError` 跳过） | `[数据债]`（可能是上一次构建的残留） |
| F12 | `ref_fold` 960 refs 与 86 锚点差异大（orphan folds 被容忍） | `b7_readmodel.py:775-807`；`u2_upgrade_reconcile.py:655-661`（orphan 只 warning） | `[数据债]` |
| F13 | 账本 `closure_status` 大量为 `未闭合`（6,338）/`已闭合`（3,493），但均来自 `状态_标注`，不构成证据 | 账本统计；`b7_readmodel.py:230-234` 白名单 | `[数据债]` + `[设计缺失]`（负证据通道缺失） |

---

## 8. 不确定项 / 边界（不宣称闭合）

1. **未运行 live**：本报告的所有「当前」数据来自磁盘静态快照（账本最后 seq=10158、readmodel 最后写 2026-10-29 18:27）。运行中的 worker 可能已推进，结论需用同一复算脚本在最新快照上重跑。
2. **`reconcile` 表 20 行 vs 86 锚点**：本报告只陈述差异，未判定是「worker 只写了有 fold 的 20 个 ref」还是「后续构建未覆盖」；需要读 `b7_worker` 最近 trip 的 `status/result` 与 `ref_fold` join 才能定位，属未闭合项。
3. **`_write_checkpoint_anchor` 与 `produce_write_before_decision` 的 bootstrap 关系**：写锚点前要求支撑，而支撑事件又只在 anchor 上交批准时产生；本报告只指出「现网 0 marker」，未证明所有历史 `已闭合` 锚点都走了哪条写入路径（部分可能是 2026-10-19 闸门之前写入）。
4. **未验证修复方案**：§6 证据协议是设计建议，未实现、未跑测、未过 GN-004；不得当作已闭合结论。
5. **未覆盖**：`b7_protocol.py` 的 outbox 幂等细节、`u2_annotation_span.build_history_spans` 对历史注记的处理，本报告仅按调用链引用，未逐行审计。

**报告状态：未闭合 / 当前不可判定（只读诊断，证据充分但未做运行期修复验证）。**
