# F701-a TX · 独立复核叶 H · VERDICT（E-9 修正包）

- 角色：独立复核叶 H（fresh，只读对方草案/产品/public）
- 日期：2026-11-15
- 纪律：G0-zero-mask-meta-discipline-ritual（leaf）每节点召回 + popper-sword 骨架 + popper-sword-coding（对照/消融、红先证、器械自检）
- 写面：仅 `test_reports/f701a/tx/review/H/**`；**未改**草案 / schema / payload / public / 产品 / `.anchors` / `current-note`
- 边界：V2 = `awaiting_human`；`public/` 零写入；**不宣称** V2 已修正 / 已批准 / 契约冻结 / TX 闭合 / F701-a 闭合
- F40：一切闭合证据经 `test_reports/_harness/test_entry_adapter.py` 运行（直跑仅作开发迭代，不采信）

## 结论（先行）

| 项 | 结论 | 值 |
|---|---|---|
| H1 最小性 | **成立**（1/7 schema；差异可字节级还原） | 已闭合（本读面内） |
| H2 语义 + 红先证 | **成立**（null 过 / 空串拒 / 缺键拒 / 旧语义拒 / 消融变红） | 已闭合 |
| H3 落账未破 | **成立**（landing 25/25；契约套件 17/22 两跑一致） | 已闭合 |
| H4 边界 / 未提交 | **成立**，但 `-01` 全量 content_hash 的权威记录在本叶读面之外 | 已闭合 + 一项 `当前不可判定` |

---

## H1 最小性（成立）

1. **只有 1/7 schema 变化**：对 6 份非 event schema 逐份算 sha256，与 pre-E9 基线
   （`contract/evidence/TX1-V2-CONFORMANCE-04/TX1-V2-CONFORMANCE-04/fixture.json` 的 `inputs.schemas`）
   **逐字节一致（6/6）**；仅 `terminal_event.schema.json` 变化（基线 `ade652d7…3615` → 现 `7e7ba99a…429a`）。
2. **差异恰为两字段（字节级硬证明）**：把当前文本的两字段块替换为 4 行式旧形态
   （`"type": "string"` + `"minLength": 1`，各 4 行）后，整文件 sha256 **精确命中** pre-E9 基线
   `sha256:ade652d7…3615`，且 **6603 B / 273 L** 与 `e9_check/e9_result.json` 的器械记录一致
   ⇒ 文件其余每一字节都未变。反事实（还原块中再多改一处 minLength）不命中基线（RED 通过）。
3. **required 未增减**：`required` 长度 27，且 **集合 == properties 键集合**（双向差集为空），两键仍在列。
4. **两字段形态**：`type=["string","null"]` + `minLength:1`（null 合法、空串仍拒）。
5. **`$id` 未变**：`urn:eureka:terminal:terminal-event:1.0.0`。
6. **事件 schema 其余结构逐项未变**：`additionalProperties=false`、`x-order-invariants` 4 项、
   `type.const=session.terminal`、`reason/scope_kind/cascade_policy/cascade_ordering` 枚举、
   `durable const=true`、`error_code type=["string","null"] + pattern`、`executor_shard_id` 可空、
   `seq/fencing_token` 下界、四时间 `$ref`、`failed⇔error_code` 双向 allOf、payload 保留名 22 项、
   `x-v2-decisions` / `x-c1-lock` 注记。
7. **测试资产侧也是加法**（与 14/21 → 17/22 相符）：新套件断言 ID 对旧集是**严格超集**
   （删 0 项；仅新增 R15/R16/R17/G22）；`inputs.invalid` 32→33（仅新增 `event_empty_causation.json`）、
   `examples` 10→11（仅新增 null 样例），**既有夹具哈希 0 变化**。

**最小性唯一缺口（文档面，不破契约）**：`V2_CORRECTION_PACKAGE.md §一` 的改动清单**未列**
`tests/tx1_contract_redgreen.py`（mtime 20:24:40，实际新增 R15–R17 + G22 + 1 条 INVALID 映射）。
该改动经上条证明为纯加法，但清单与实物不一致。

## H2 语义与红先证（成立）

自建探针 `review/H/probe_h.py`（经 F40，case `TX1-REVIEW-H-02`，最终跑 `TX1-REVIEW-H-02-FINAL`）：
**GREEN 20/20、RED 5/5、器械自检 5/5、verdict PASS**。

| 断言 | 实测 |
|---|---|
| 新 schema：`null` | **合法**（jsonschema 与自写手判双实现一致） |
| 新 schema：`""` | **拒**，错误路径 `causation_id`（`'' should be non-empty`）；`correlation_id=""` 对称拒 |
| 新 schema：缺键 | **拒**（required；两键分别验） |
| null/非 null 混用 | 合法（两方向都验） |
| 旧语义副本（两字段 `type:"string"`） | 同一 null 载荷**被拒**（路径两字段）⇒ 本次放宽**承重**；该副本与字节级还原的 pre-E9 schema **语义全等** |
| 非 null 合法样例 | `child` / `parent` terminal event 仍合法（套件 11/11 examples 全过） |
| 非法夹具 | 目录 **30** 个 + `fixtures/v2` 里被套件当反例的 3 个 = **33** 个，全部仍拒 |
| 消融（两字段改回 `"string"`） | null 由**合法变拒**，非 null 仍合法 ⇒ 判据非恒真（另设 RED 反事实验证） |

**计数口径更正**：任务简报称「非法 fixture 31→32」；实测为
**`fixtures/invalid` 29→30**、**套件反例集 32→33**（后者含 `fixtures/v2` 的 3 个反例）。
修正包 `§七` 的「33 个」与实测一致，简报数字不成立。

## H3 落账未破（成立）

1. `v2_landing_check.py` 复跑：**total 25 / failed 0 / verdict PASS**（输出存 `review/H/v2_landing_check_rerun.json`）。
   逐项核过、并**独立重算**（不只看 PASS 字样）：D1 `maxItems=256`（request+txn）、D3 `maximum=600000`、
   D4 `conflict_scope` 可空、D5 txn `cause`/`pending_at` required、D6 `targets` required + `uniqueItems`、
   D7 错误码 **20** 且无 `TX_ACCEPTED_CONFIRMED`、C-1 event/state 注记 + 校验函数在位 ⇒ **未见放宽**。
   另：D5 在 event 上仍成立（27 字段全 required，`causation/correlation` 仍 required）。
2. 契约套件经 F40 复跑（新 case `TX1-REVIEW-H-01`，两次 `-R1`/`-R2`）：
   **RED 17/17、GREEN 22/22、器械自检 3/3、oracle_hash 相同、`assertions.json` 内容 sha 相同**
   （`16070416a04723ff`），两跑**完全一致**；且与对方 `TX1-E9-01/02` 的 `assertions.json` sha **相同**
   ⇒ 我方独立复跑复现其证据。九件套 9/9、`orphans=[]`、wall ≈0.55s / 上限 120s。

**观察（非缺陷，但为残余）**：`v2_landing_check.py` 的「contract two-run evidence」一项仍绑 pre-E9 的
`TX1-V2-CONFORMANCE-04`（14/21），**不校验**新的 17/22；故 landing 的 PASS 本身不 attest 新套件，
新套件的证据由本叶独立重跑来补。

## H4 边界与「未提交」（成立；含一项不可判定）

| 项 | 实测 |
|---|---|
| `public/schema/terminal` | **不存在**（glob 0 命中；盲复算叶独立同判） |
| `U0_kernel_adapter.pyi` | `# @version 2.0.0`；mtime `2026-10-15 12:43:03`（E-9 期间未动）；不含 `causation_id` |
| `V2_SUBMIT_PAYLOAD_DRAFT_02.json` | `status="draft"`、`submitted=false`、`previous.action=NONE`、含 `NOT SUBMITTED`；无 `已提交成功`/`submitted_at`/`已获批准` 字样 |
| 提交痕迹 | `GOVERNANCE_SUBMIT_ATTEMPT.md` 仍是 `BLOCKED(governance_unreachable)`、指向 `-01`；contract 目录内无新增提交尝试文件 |
| `-01` content_hash | 修正包 `§六` 声明「`8692cd97…2dbd` 未动、未重提」；`S0601_PACKAGE.md` 仍指向 `-01`、SHA256 落位口径在位 |

**H4 唯一 `当前不可判定`**：`-01` 的**全量** content_hash 在 `tx/` 子树内**没有权威副本**
（仅修正包出现截断 `8692cd97…2dbd`；`S0601_PACKAGE.md` 无 hash 字面量）。故只能证明
「未新增/未改写任何承载该 hash 的仓内文件」，**不能**在治理账本层面独立确认 `-01` 未被重算——
其权威记录在 `.anchors`/治理层（本叶读面外）。

---

## 独立复核（自建器械的外置核对）

- 盲复算叶（fresh，未读本叶结论）：`task_id = ses_e20ccc60dffeOxCUaJXwPIBF5j`（`general`，来源 = task 工具返回 `task_id` 字段；第二落点 = 本文件 + `review/H/xcheck/blind_recompute.json`）。
- 其独立结论（自主实现，不看本叶结果）：6/6 非 event schema same、event differ（同两哈希）；required 27 且集合==properties；`$id` 一致；null 合法 / 空串拒（`causation_id`）/ 缺键拒（root）/ 消融拒；`fixtures/invalid=30`、`v2=4`、`examples=11`；`public/schema/terminal=False`、pyi `@version 2.0.0`；payload `draft/false`、修正包含 `8692cd97`。
- 与本叶数值**逐项一致** ⇒ 器械假红/假绿风险已由「第二实现 + 独立叶」双重对冲。

## 三值与残余

| 项 | 三值 | 说明 |
|---|---|---|
| H1 | **已闭合** | 字节级还原 + 6/6 哈希 + required 集合全等 |
| H2 | **已闭合** | 三态 + 旧语义承重 + 33 反例全拒 + 消融变红 |
| H3 | **已闭合** | landing 25/25（独立重算）+ 两跑 17/22 同 digest |
| H4 | **已闭合（含 1 项不可判定）** | public/pyi/draft 已核；`-01` 全量 hash 权威在本叶读面外 |
| 文档完整性 | **未闭合（低危）** | 修正包改动清单漏列测试脚本；简报「31→32」与实测不符 |

**最高风险一条**：`V2_CORRECTION_PACKAGE.md §一`「改动仅 5 项」与实物不同（漏 `tests/tx1_contract_redgreen.py`）——本次经证为加法、无放宽，但**清单漂移会削弱后续审批/落位时的 diff 与 SHA256 对账**（易把"审批物"与"最终落位物"对错对象）。建议提交 `-02` 前把该文件补入改动列表（并同步 `§七` 计数口径）。

**其它残余**（不构成本叶判红）：
1. `v2_landing_check.py` 仍绑旧 14/21 证据，不覆盖新套件（见 H3 观察）。
2. 消费侧「null 不得转成 `""` / `null` 视为无上游」属行为面，**离线不可验证**，留待 BP/INT 阶段。
3. `x-v2-decisions.D5` 注记未加「可空字段显式 null」措辞（顶层 description 已含该句），属措辞一致性，非语义缺口。

## 明确不主张

- 不宣称 V2 已修正 / 已批准；不宣称契约已冻结、TX 闭合、F701-a 闭合；
- 不宣称 `-01` 已撤回或被替换；未做任何治理提交（`governance_submit` 全程未调用）；
- 本结论仅覆盖本叶读面与离线判据，不含真实 provider / 运行时行为。
