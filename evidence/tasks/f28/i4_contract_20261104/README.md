# f28 I4 · 能力语义 public 契约化（prep / s0601 送审包）

> **性质**：**准备叶产出**（草案 + 送审包）。本包**未写 `public/`**、未改生产代码、未起 dev、未碰共享核/桥、未 git。
> **人类裁决（2026-11-04）**：I4 取 **B = 改 public 契约 + s0601**——模块0 不再直接 import 模块3 内部实现，改为只依赖 public 契约。
> **当前状态（三值）**：**未闭合**——方案与机判已就绪；**待人类批准契约要点 → Geass 落 `public/` → 实施批改 modules → GN-004 复审**。
> **机判结论**：`validation.json` = **PASS**（schema 1/1；fixture 16/16；生产者→消费者全回路一致；红先证 4/4；器械自检通过）。

---

## 一、一句话方案

模块3 仍是能力语义的**唯一权威源**；新增一个**生产者**把语义表序列化为公共契约形状的 JSON 投影；模块0 新增一个**消费者**只读该投影 + 按 `public/schema/capability/capability_semantics.schema.json` 校验；桥 `GET /api/capability/semantics` 返回校验后的投影。**模块0 零 `模块3.capability_semantics` import。**

```text
模块3 capability_semantics.py（权威值）
  └─ producer: capability_semantics_projection.py --out <artifact>
        └─ data/capability_semantics.projection.json（派生投影，漂移门禁）
              └─ consumer: u0_capability_semantics_consumer.py（只读 + public schema 校验）
                    └─ u0_http_bridge.capability_semantics_projection()
                          └─ GET /api/capability/semantics
```

---

## 二、本包文件索引

| 文件 | 内容 |
|---|---|
| `schema/capability_semantics.schema.json` | **public 契约草案**（draft-07，1.0.0，`additionalProperties:false`） |
| `draft/producer_capability_semantics_projection.py` | 模块3 生产者草案（拟落位；原子写 + `--check` 漂移门禁） |
| `draft/consumer_u0_capability_semantics.py` | 模块0 消费者草案（零模块3 import；schema + 跨字段守卫 + mtime 缓存） |
| `ADAPTER.md` | 适配层设计、数据流、失败模式、迁移顺序、备选方案否决 |
| `SUBMISSION.md` | **s0601 送审包**：变更原因 / 影响面 / 版本推进 / 契约测试 / 交接 |
| `BOUNDARY.md` | 与既有 `public/schema/**` 的边界、命名/路径决策、单一真相源论证、I4 范围 |
| `ROLLBACK.md` | 回滚触发条件、步骤、不可逆点预防 |
| `ACCEPTANCE.md` | 验收清单、复算命令、红先证、落位后追加验收 |
| `CHANGELOG_ENTRY.md` | 根 `public/schema/CHANGELOG.md` 条目 + `public/schema/capability/CHANGELOG.md` 草案 |
| `GN004_PACKAGE.md` | 独立审查包（可验证性 / 单一真相源 / 无未授权改动 / 风险 / 待裁问题） |
| `fixtures/` | 2 正例 + 12 schema 反例 + 2 消费者守卫反例 + `index.json` |
| `tools/make_fixtures.py` | 确定性 fixture 生成器 |
| `tools/validate_submission.py` | 送审包校验器（全回路 + 红先证 + 器械自检） |
| `validation.json` / `red_first.json` / `manifest.json` | 机判证据 |
| `producer_projection.json` / `consumer_roundtrip.json` | 真实生产者投影 / 消费回读证据 |

---

## 三、关键结论

| 判据 | 结论 | 证据 |
|---|---|---|
| schema 自校验（draft-07） | **1/1 PASS** | `validation.json.schema.check_schema` |
| 正例通过 | **2/2** | `valid_01`（真实 12 项）/ `valid_02`（合成 12 项，证明不写死 id） |
| 反例拒绝（精确 pointer） | **12/12** | `validation.json.fixtures` |
| 消费者跨字段守卫拒绝 | **2/2**（count 不等 / id 重复但文本不同） | `invalid_13` / `invalid_14` |
| 生产者写 → 消费者校验全回路 | **一致**（12 项 / `semanticVersion=1.1.0` / `keySource` 透传） | `consumer_roundtrip.json` |
| 红先证非恒真 | **4/4 detected** | `red_first.json` |
| 器械自检 | schema 4,787B / fixture 16 个 54,436B / producer 12 / consumer 12 | `validation.json.instrument_self_check` |
| 生产代码 / public 改动 | **零** | 本叶边界（§四） |

---

## 四、本叶边界（未做）

1. **未写 `public/`**（任何字节）；未签契约；未改 `public/schema/CHANGELOG.md`。`public/` 只能由 **Geass 在人类批准后**写入。
2. **未改生产代码**：`modules/模块3` / `modules/模块0` / cherry / `opencode/` 均零改动；`draft/` 是拟落位文件，不在生产 import 路径。
3. **未写** `current-note.md`、s5 四锚、f28 四锚；未 git。
4. **未起 dev**、未碰共享核 4096 / 桥 8770 / 人类 Cherry 23333。
5. **未自宣 I4 闭合**；未自报 task_id；`f28 整体` 仍未闭合、不可签收。

---

## 五、三段交接（rules-5 §二）

- **(1) 工程过程**：读 f28 四锚 / C2 证据 / `capability_semantics.py` / `capability_keys.py` / `u0_http_bridge.py` 消费点 / 既有 public schema 风格 → 定义契约边界 → 写 schema 草案 → 写生产者/消费者草案 → 生成 16 fixture → 跑全回路 + 红先证 + 器械自检（PASS）→ 写 s0601 / 边界 / 回滚 / 验收 / GN-004 材料 + rules-6 变更档。
- **(2) 交接状态**：**未闭合**——**待人类批准 5 项契约要点（见 `SUBMISSION.md §六`）**；批准后走 `governance_submit(submission_type="contract")`（Geass 写 public）→ 实施批（模块3 生产者 + artifact；模块0 消费者 + 桥替换）→ GN-004 复审。
- **(3) 最终结果**：schema 草案 = `schema/capability_semantics.schema.json`；机判 = `validation.json` PASS；适配设计 = `ADAPTER.md`；s0601 包 = `SUBMISSION.md`；GN-004 材料 = `GN004_PACKAGE.md`；回滚 = `ROLLBACK.md`；变更档 = `.trae/documents/20261104_模块0_f28I4契约化.md`。

---

## 六、复算（repo root）

```powershell
python test_reports/f28/i4_contract_20261104/tools/make_fixtures.py
python test_reports/f28/i4_contract_20261104/tools/validate_submission.py
```

> 说明：`validation.json` / `red_first.json` / `manifest.json` / `producer_projection.json` / `consumer_roundtrip.json` 由校验器重写；`fixtures/*.json` 由 `make_fixtures.py` 重写（确定性）。
