# schema_version 策略与版本判定（TX-1 草案 · V2 待批）

## 一、版本载体

| 载体 | 当前 | 本批目标 | 说明 |
|---|---|---|---|
| `public/interface_stub/U0_kernel_adapter.pyi` | `@version 2.0.0` | **`2.1.0`（建议 MINOR）** | 新增终止类型 + 新增函数；不改既有签名/字段类型 |
| `public/schema/terminal/*.schema.json` | 不存在 | **`1.0.0`（全新增）** | 六 schema + 目录（`termination_request` / `terminal_transaction` / `terminal_event` / `terminal_view` / `session_state_view` / `terminal_error` / `terminal_error_codes`） |
| `public/schema/CHANGELOG.md` | — | 追加一条 | 见 `CHANGELOG_entry_proposal.md` |
| 各对象实例 `schema_version` | 草案 `1.0.0` | `1.0.0` | 运行期载荷内字段（semver 字符串） |

## 二、判定规则（对齐 rules-3 §六 + `AGENTS.md §4.12`）

| 变更 | 版本动作 | 依据 |
|---|---|---|
| 新增对象/类型/函数 | **MINOR** | 纯新增，向后兼容 |
| 新增**必填**字段（如 `scope.targets[]`，D6） | **MINOR + 迁移说明**（若存量载荷为空则按 MAJOR 处理） | 纯新增目录内文件、零存量消费者时可 MINOR，但必须写明旧载荷需补字段 |
| 新增可选字段（可为 null，且旧消费者可忽略） | **MINOR** | 不得要求旧消费者适配 |
| 收紧校验（如新增 `const`/`required`/enum 收窄） | **按 MAJOR 处理**，除非证明零存量消费者并显式声明 | rules-3 §六（f26 有先例：显式声明后按 MINOR，且注明理由） |
| 删除/改名字段、类型变更、必填性反转 | **MAJOR** | 破坏性 |
| 仅描述/注释/默认值说明修订 | **PATCH** | 无结构语义变化 |

## 三、运行期兼容纪律

1. 读者遇未知 **MAJOR** → `TX_SCHEMA_UNSUPPORTED`（415）；不得按旧解释继续。
2. **MINOR 新增字段必须可忽略**；不得静默丢弃已知字段（T-A3）。
3. `schema_version` 必须与实际结构一致；不得"结构改了版本不动"。
4. 全字段 required + 可空显式 `null` 是本契约的**结构纪律**：新增可空字段时，旧载荷缺该键 **不合法**——因此新增字段必须同时给 `schema_version` 升 MINOR，并在 CHANGELOG 写明"旧 1.0.0 载荷需补 null"。
   > **风险登记（V2 需裁）**：这是"严格显式 null"策略的代价。替代方案 = 可空字段改为 optional（省略即 null）——更宽容但削弱"不得省略字段"的可机判性。**建议保留严格版**（TX 语义要求可对账，不允许静默缺省）。

## 四、版本推进顺序（防双源漂移）

1. V2 人类裁决 → 2. s0601 变更清单批准 → 3. Geass 写 `public/schema/terminal/**` → 4. Geass 改 `U0_kernel_adapter.pyi`（同批 s0601）→ 5. CHANGELOG 追加 → 6. 契约测试复跑（落位后文件哈希比对草案）。
   **任一步未完成 → 不得开工 TX-2..7 的原生实现**（`checklist.md §三` TX-CP1）。
