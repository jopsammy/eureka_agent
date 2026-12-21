# f28 I4 · 验收测试清单（含红先证）

> 复算入口：
> ```powershell
> python test_reports/f28/i4_contract_20261104/tools/make_fixtures.py
> python test_reports/f28/i4_contract_20261104/tools/validate_submission.py
> ```
> 产物：`validation.json`、`red_first.json`、`manifest.json`、`producer_projection.json`、`consumer_roundtrip.json`。

---

## 一、送审前机器判据（全绿才可送审）

| # | 判据 | 期望 | 实测（2026-11-04） |
|---|---|---|---|
| A-1 | schema `Draft7Validator.check_schema` | 1/1 PASS | **1/1 PASS** |
| A-2 | 正例：真实生产者投影（12 项） | 通过 | **PASS** |
| A-3 | 正例：合成 12 项（证明 schema 不写死 id） | 通过 | **PASS** |
| A-4 | 反例：12 条 schema 拒绝，pointer 精确 | 12/12 | **12/12**（逐条见 `validation.json.fixtures`） |
| A-5 | 反例：2 条消费者跨字段守卫拒绝 | 2/2 | **2/2**（`count` / 重复 id 不同文本） |
| A-6 | 生产者值 == 模块3 权威（12 / 顺序 / 集合 / creative / requiresTarget / semanticVersion / keySource） | 10/10 | **10/10** |
| A-7 | 快照新鲜（`fixtures/valid_01` == 当前生产者输出） | true | **true** |
| A-8 | 生产者写 → schema → 消费者读回 | 一致 | **一致** |
| A-9 | 红先证 4/4 | detected | **4/4** |
| A-10 | 器械自检 | schema / fixture / producer / consumer 均实际读入 | **全部 > 0** |

---

## 二、红先证（反事实，必须成立）

| 案 | 构造 | 期望 | 实测 |
|---|---|---|---|
| **R-1** | 根 `additionalProperties -> true` | 额外字段夹具**不再被拒** → 判据能感知 schema 放宽 | `accepted_under_loose_schema=true` → **detected** |
| **R-2** | 删 item `required: eurekaSemantic` | 缺字段夹具**不再被拒** | `accepted=true` → **detected** |
| **R-3** | `capabilities.minItems -> 1` | 11 项夹具**不再被拒** | `accepted=true` → **detected** |
| **R-4** | 关消费者跨字段守卫 | `count` 不匹配夹具**不再被拒** | `accepted_with_guard_disabled=true` → **detected** |

> 器械自检：R-1/R-2/R-3 均基于**实际读入**的 schema 与 fixture；R-4 基于**实际调用**消费者；非纯文本断言。

---

## 三、落位后必做的追加验收（Geass / 实施批）

| # | 项 | 方法 |
|---|---|---|
| B-1 | public 落位前后快照 | 新 schema sha256 与 `manifest.json` 一致；`public/schema/CHANGELOG.md` 与 `CHANGELOG_ENTRY.md §一` 一致 |
| B-2 | 家族 CHANGELOG | `public/schema/capability/CHANGELOG.md` 与 `CHANGELOG_ENTRY.md §二` 一致 |
| B-3 | 生产者落位 | 模块3 生产者文件存在；`python -m 模块3_控制面闸门.capability_semantics_projection --out ... --check` 绿 |
| B-4 | artifact 落位 | `data/capability_semantics.projection.json` 存在、12 项、`--check` 绿 |
| B-5 | 消费者落位 | `u0_capability_semantics_consumer.py` 导入不加载 `模块3_控制面闸门.capability_semantics`（子进程断言） |
| B-6 | 桥替换 | `u0_http_bridge.py` 无 `from 模块3_控制面闸门 import capability_semantics`；`capability_semantics_projection()` 委托消费者；路由/handler 不变 |
| B-7 | 桥回归 | `test_u0_http_bridge.py` 全绿；`test_f28_capability_semantics_consumer.py` 更新后全绿；C3/C6 生产面回归 |
| B-8 | 运行时 | 新生产进程 `GET /api/capability/semantics` → 200 / 12 项 / `schemaVersion=1.0.0` / `semanticVersion=1.1.0`；`8770` 旧码为负对照（需协同重启窗口） |
| B-9 | 双源漂移 | 生产者 `--check` + `snapshot_fresh` 各跑一次；改模块3 语义后不重生成应红 |
| B-10 | 契约测试回填 | 本包 `validate_submission.py` 重跑 PASS；`manifest.json` 哈希更新 |

---

## 四、不作为验收项（防范围膨胀）

- 不改 `ide_panel/**`、`blackbox/**`、`subagent/**`、`kernel/**`、`anchor/**`、`governance_event_log/**`；
- 不改 cherry 渲染层（不消费该端点）；
- 不覆盖 `u0_capability_ledger → capability_keys` / `u0_governance_consumer → module3`（另批，见 `BOUNDARY.md §五`）；
- 不要求模块3 `capability_semantics.py` / `capability_keys.py` 改值；
- 不要求 f28 其他判据（C3/C4/C5/C6/C8）在本 prep 叶闭合；
- 不要求本 prep 叶重启共享桥 8770。

---

## 五、当前验收结论

| 项 | 结论 |
|---|---|
| 送审包机判 | **PASS**（`validation.json`） |
| public 落位 | **未执行**（待人类批准 + Geass） |
| 生产代码 | **未改**（草案在 `draft/`） |
| I4 状态 | **未闭合**（能力语义路径待实施批；其余残余另批） |
| f28 整体 | **未闭合、不可签收** |
