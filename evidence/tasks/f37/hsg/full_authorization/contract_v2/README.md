# contract_v2 — anchor-header/v2 + relations + ChangeRecord source 契约包（DRAFT · NOT LANDED）

> 角色：lelouch/Zero 全面授权支线 · v2 契约包实现叶。
> 状态：**DRAFT**。未写 `public/**`、未改 44 篇、未启动迁移、未改 `.eureka/**`、未改 prompt/core/validator/producer/UI/Cherry。
> 目标：产出**可直接走 s0601/Geass** 的契约包与 Prokaryon `source` 扩枚举决策包。

## 文件索引

| 文件 | 作用 |
|---|---|
| `anchor_header_v2.schema.json` | `anchor-header/v2` 载体（14 字段 claim 同构 + 可选 `relations[]`，max 8） |
| `anchor_relations.schema.json` | relation item 子 schema（六类、方向、target claim id、target_generation、unresolved、`additionalProperties:false`） |
| `change_record_v2.schema.json` | `ChangeRecord` 候选 1.1.0（`source` 新增 `prokaryon_tool`；原地 MINOR） |
| `SOURCE_DECISION.md` | `ChangeRecord.source` 扩枚举选项/代价/推荐 + W1 适配影响 |
| `CONTRACT_DIFF.md` | v1→v2 字段/版本/兼容/不兼容、哈希/Merkle/oracle/state44 影响、下游消费者清单、回滚、最大风险 |
| `S0601_REQUEST.md` | s0601 提交请求：目标文件/版本/原因/影响/测试/回滚/gate 登记 |
| `contract_v2_test.py` | draft 契约 oracle：JSON Schema + 语义检查（self / duplicate supersedes / duplicate edge）+ 代码级墙 |
| `fixtures/_generate_fixtures.py` | fixture 生成器（合成 claim，仅结构，不代表真实关系） |
| `fixtures/valid/**` | 合法样例：v2 无关系/有关联/unresolved/独立 relation item/v1 header/ChangeRecord 新源+旧源 |
| `fixtures/invalid/**` | 非法样例：type、target path、超 8、self、note、source 字段、unresolved 类型、缺 target、v1 带 relations、重复 supersedes、非法 source |
| `evidence/**` | 测试证据（green / red-first 结果 + F40 adapter 九件套） |

## 关键决定（详见 CONTRACT_DIFF / SOURCE_DECISION）

1. **v1 冻结，并行 v2 + 双读**：新文件 + 新 `$id`；不改 v1 字节；v1 文档投影 `relations=[]`。
2. **relations 只放 claim→claim 边**：`type` 六值、方向固定、`target` 为 claim id（拒绝路径）、`maxItems=8`、`unresolved` 可选；**不放**派生边 / 备注 / 来源。
3. **机械名保留**：`evidence` / `claim_type=evidence` 不改名（UI 仅文案映射）。
4. **`ChangeRecord.source` 推荐新增 `prokaryon_tool`**（MINOR 1.1.0，`$id` 不变）；否决 `a1`/`reconcile` 伪装。
5. **不迁移 44 篇**：迁移触发全文件 SHA、Merkle root、oracle、state44 漂移，需独立审计 + 整批回滚，另立 B0/B1。

## 复跑测试（F40 唯一入口）

```powershell
cd D:\eureka_agent
python test_reports/_harness/test_entry_adapter.py `
  --script test_reports/f37/hsg/full_authorization/contract_v2/contract_v2_test.py `
  --script-arg --mode --script-arg green `
  --script-arg --out --script-arg "D:/eureka_agent/test_reports/f37/hsg/full_authorization/contract_v2/evidence/contract_v2_green.json" `
  --script test_reports/f37/hsg/full_authorization/contract_v2/contract_v2_test.py `
  --script-arg --mode --script-arg red `
  --script-arg --out --script-arg "D:/eureka_agent/test_reports/f37/hsg/full_authorization/contract_v2/evidence/contract_v2_red_first.json" `
  --case-id contract-v2-green --case-id contract-v2-red-first `
  --case-timeout-s 60 --whole-timeout-s 120 `
  --evidence-dir "test_reports/f37/hsg/full_authorization/contract_v2/evidence/adapter_run" `
  --cwd "D:/eureka_agent"
```

最近一次结果（2026-11-19）：**green 40/40 PASS；red-first 40/40 全部 `AssertionError`；adapter PASS 2/2，exit 0，total_wall≈1.07s**（jsonschema 4.25.1）。

## 明确未做

- 未提交/未落 `public/**`；所有 schema 句柄为 draft。
- 未改 44 篇机械头、未改 `state44`/`oracle`/root。
- 未启动 B0/B1/B2/B3 迁移。
- 未把 V3 demo 关系当真实关系；fixtures 的 claim id 全为合成 `fixture.claim.*`。
