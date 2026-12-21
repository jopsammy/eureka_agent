# f28 I4 · GN-004 独立审查包（capability_semantics public 契约）

> **审查对象**：`test_reports/f28/i4_contract_20261104/**`（草案 + s0601 送审包 + 机判证据）。
> **审查性质**：**契约落位前**的独立核验。本包**未写 `public/`**、**未改生产代码**；GN-004 审的是“这份契约与适配设计是否可验证、是否单一真相源、是否越权”，**不是**审“实现已闭合”。
> **建议审查 ID**：`f28-i4-capability-semantics-20261104`。
> **送审人**：f28 I4 准备叶（不自报 task_id；由拉起方登记）。
> **审查结论选项**：`通过` / `警示放行` / `阻断`（按 `rules-0 §四-8` 响应）。

---

## 一、审查范围与非范围

| 在范围 | 不在范围 |
|---|---|
| schema 草案的字段/约束/版本/`additionalProperties` | `public/` 是否已落位（未落位；由 Geass 批准后写） |
| 生产者→消费者全回路与非法载荷拒绝 | 模块3/模块0 生产代码是否已改（未改；草案在 `draft/`） |
| 单一真相源论证（值 / 结构 / 派生投影） | 8770 生产面是否已生效（未重启；实施批 + 协同窗口） |
| 影响面分级、迁移顺序、回滚 | f28 其他判据（C3/C4/C5/C6/C8）是否闭合 |
| 本叶边界（未写 public / 未起 dev / 未 git） | 全量 I4（键派生 / 治理接线）是否闭合 |

---

## 二、可验证性证据（可独立复算）

| # | 证据 | 位置 | 复算 |
|---|---|---|---|
| E-1 | schema 自校验 + fixture 正/反例 | `validation.json` | `python test_reports/f28/i4_contract_20261104/tools/validate_submission.py` |
| E-2 | 红先证 4/4 | `red_first.json` | 同上 |
| E-3 | 生产者→消费者全回路 | `consumer_roundtrip.json` | 同上 |
| E-4 | 真实生产者投影（12 项 / 1.1.0） | `producer_projection.json` | 同上 |
| E-5 | 静态文件哈希/字节清单 | `manifest.json` | 同上（重写） |
| E-6 | fixture 期望索引 | `fixtures/index.json` | `make_fixtures.py` 重生成 |
| E-7 | 适配层设计 / 迁移顺序 / 风险 | `ADAPTER.md` | 人工对照 `u0_http_bridge.py:160-189,3004,4095-4097` |
| E-8 | 边界 / 单一真相源 / I4 范围 | `BOUNDARY.md` | 人工对照现有 `public/schema/**` |
| E-9 | 回滚 | `ROLLBACK.md` | 人工对照 C2 基线 |
| E-10 | 变更档 | `.trae/documents/20261104_模块0_f28I4契约化.md` | 人工 |

**机判摘要（2026-11-04）**：

```text
verdict = PASS
schema_check = true
fixtures_all_ok = true（16/16）
producer_projection_schema_ok = true
producer_values_ok = true（10/10 值判据）
snapshot_fresh = true
producer_consumer_roundtrip_equal = true
red_first_all_detected = true（4/4）
instrument_self_check_ok = true
```

---

## 三、审查清单（逐条给结论）

### 3.1 契约可验证性

- [ ] schema 是否 draft-07 合法、自包含、`additionalProperties:false`？
- [ ] 必填/类型/枚举/pattern/长度/数组规模是否与描述一致？
- [ ] 非法载荷是否**精确 pointer** 拒绝，而不是笼统失败？
- [ ] 红先证是否证明判据**非恒真**（放宽 schema / 删 required / 降 minItems / 关守卫均能被检测）？
- [ ] 器械自检是否证明 schema / fixture / producer / consumer **实际读入**（非纯文本断言）？
- [ ] 跨字段约束（`count == length`、id 唯一）是否在 schema 外有**明确守卫**且可红？

### 3.2 单一真相源

- [ ] schema 是否**没有**复制 12 个 capability id / 语义文本？
- [ ] 模块0 消费者是否**没有**第二套能力清单？
- [ ] 值权威是否仍只在 `modules/模块3_控制面闸门/capability_semantics.py` + `capability_keys.py`？
- [ ] 派生 artifact 是否有**漂移门禁**（`--check` / `snapshot_fresh`）？
- [ ] `schemaVersion`（结构）与 `semanticVersion`（内容）是否两轴分离且不互相冒充？

### 3.3 适配层正确性

- [ ] 生产者是否先 `validate_semantics()` 再输出（fail-closed）？
- [ ] 生产者是否原子写、稳定顺序、不拼第二套语义？
- [ ] 消费者是否**零模块3 import**（静态 + 子进程运行时）？
- [ ] 消费者是否只读、不写 artifact/模块3、不改状态？
- [ ] `jsonschema` 是否只在冷路径（mtime 缓存），不在端点热路径？
- [ ] 桥替换是否只改消费方式，**路由/handler 不变**？
- [ ] 载荷新增 `schemaVersion` 是否被明确登记为 additive MINOR？

### 3.4 影响面 / 迁移 / 回滚

- [ ] 影响面是否覆盖 `public/schema`、模块3、模块0、测试、f28 证据？
- [ ] 是否明确“契约落位 → 生产者/artifact → 消费者/桥”的**顺序依赖**与阻断点？
- [ ] 是否区分“本契约闭合能力语义路径”与“I4 其余残余另批”？
- [ ] 回滚是否能回到 C2 已知有效状态，且不宣称 I4 已闭合？
- [ ] 是否登记 8770 需协同重启窗口，而不是冒充生产面已生效？

### 3.5 无未授权改动

- [ ] `public/**` 是否**零字节改动**？（本包只读；落位由 Geass 批准后执行）
- [ ] `opencode/**` / cherry / `current-note.md` / s5 四锚 是否零改动？
- [ ] 是否未起 dev / 未碰共享核 4096 / 桥 8770 / Cherry 23333 / 未 git？
- [ ] `draft/` 是否明确标注“拟落位，不在生产 import 路径”？

---

## 四、已知限制 / 非声明（防止过度解读）

1. **方案未实施**：生产者/消费者只在 `draft/`；`modules/` 未改。GN-004 不应把“送审包 PASS”读成“I4 已闭合”。
2. **public 未落位**：`schema/` 是草案；`public/schema/capability/**` 不存在。落位后需 B-1~B-10 追加验收。
3. **artifact 未生成**：`data/capability_semantics.projection.json` 未写入生产；由实施批生成。
4. **8770 未重启**：生产桥仍是 C2 旧码；运行时生效需协同窗口。
5. **I4 只覆盖语义路径**：`u0_capability_ledger → capability_keys`、`u0_governance_consumer → module3` 仍是残余，明确登记为“另批/待裁”。
6. **fixture 是提交时快照**：模块3 语义变化后需重生成 `valid_01`；`snapshot_fresh` 会红，属预期漂移门禁。

---

## 五、对抗性问题（请 GN-004 主动攻击）

1. **双源**：schema 的 `minItems/maxItems=12` 与 `capability_keys.CAPABILITIES` 是否构成两套“12 项”定义？若模块3 改成 13 项，谁先红？
2. **绕过**：消费者只校验 `capability` 形态与数量，不校验 id 集合；若生产者被篡改为 12 个错误 id，消费者会通过吗？（答案：会；但生产者是权威源，且生产者测试/契约测试对模块3 机判。请判断这个分工是否可接受，还是必须在消费者侧也钉集合。）
3. **路径耦合**：消费者默认路径写死 `modules/模块3_控制面闸门/data/...`，这是否仍是“依赖模块3 内部结构”？是否应改为中性 runtime 路径？
4. **新鲜度**：artifact 提交后，模块3 改语义但未重生成，运行期会服务旧投影；`--check` 只在测试/CI 跑。这个残余是否可接受？
5. **启动行为**：artifact 缺失 → 整桥 fail-closed。是否应改为仅该端点 503，避免一个观测面拖垮全桥？
6. **版本**：公共契约 1.0.0 + `semanticVersion` 1.1.0 是否会让下游误读“契约版本落后于语义版本”？两轴命名是否足够清晰？
7. **范围**：I4 只闭合语义路径是否足够？人类裁的“模块0 不再直接 import 模块3 内部实现”是否应覆盖键派生/治理接线？
8. **证据**：`validation.json` 是本叶自产；GN-004 是否应独立重跑 `validate_submission.py` 并核对 `manifest.json` 哈希？

---

## 六、建议审查结论模板

```yaml
审查对象: f28-i4-capability-semantics-20261104
审查类型: 契约落位前独立核验
契约可验证性: <通过 | 警示 | 阻断> + 理由
单一真相源: <通过 | 警示 | 阻断> + 理由
适配层正确性: <通过 | 警示 | 阻断> + 理由
影响面/回滚: <通过 | 警示 | 阻断> + 理由
无未授权改动: <通过 | 警示 | 阻断> + 理由
已知限制是否诚实登记: <是 | 否>
建议结论: <通过 | 警示放行 | 阻断>
必须修正项: [...]
可延后项: [...]
待人类裁决项: [§六 5 项 + 附加 3 项]
证据复算: <是否独立重跑 validate_submission.py>
```

---

## 七、结论边界

- 本包**不申请**“I4 闭合”或“f28 闭合”结论；只申请**契约落位前**的独立核验。
- 即使 GN-004 判 `通过`，契约落位仍须**人类批准**（`contract` 型禁止 `skip_human_review`）。
- 落位后的实施批须**再次** GN-004（或人类指定替代），审“生产代码是否按本设计落地 + 运行时是否生效”。
