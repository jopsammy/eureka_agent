# Homura prompt v2 — 测试与生效计划（PROMPT_TEST_PLAN）

> **性质**：staging 期测试设计 + 人工评审 + 重启后 hash 验证 + 迁移停点。**本文件不执行测试、不改运行期 prompt、不调用 Homura、不迁移。**
>
> **日期**：2026-11-19
> **对象**：`homura_prompt_v2.staging.md`（staging）与冻结后的三份镜像。
> **判据**：静态文本判据（本阶段）；运行期行为由 W3/W4 双通道另行覆盖。凡正式执行须经 F40 唯一入口 `test_reports/_harness/test_entry_adapter.py`。

## 1. 红/绿测试设计（判据必须有区分力）

> 红先证两跑制：RED = 反事实断言（故意断言不成立，期望失败）+ GREEN = 正向断言（期望通过）。判据非恒真方可采信。

### 1.1 元污染不得复现（对「旧提示词含元污染」）

| ID | 断言（新 prompt 文本） | RED（旧 prompt 应命中→失败） | GREEN（staging 应通过） |
|---|---|---|---|
| T-META-01 | 不得含「锚点净化」整节职责 | `prompt` 含 `锚点净化` + `X1-anchor-purification` 职责段 → 断言 `absent` **失败** | staging `absent` 通过 |
| T-META-02 | 不得含 AGENTS.md 生成/稽核职责整节 | 旧含 `工程仓自我认知（AGENTS.md）` 职责段 → 断言 `absent` 失败 | staging 不含 → 通过 |
| T-META-03 | 不得逐字复制 11 条硬规则正文 | 旧含 `11 条硬规则（原文）` + 编号列表 → 断言 `absent` 失败 | staging 仅引用 `spec §6.4` → 通过 |
| T-META-04 | 不得含 T0/T1/T2 写前引擎细节 | 旧含 `T0 记录级`/`T1`/`T2` 分级细节 → 失败 | 仅「escalate/保持未判定」→ 通过 |
| T-META-05 | 不得含 AH-POS 五码全文 | 旧含 `AH-POS-1..5` → 失败 | 仅两句摘要 → 通过 |
| T-META-06 | 不得含 S2/S3b 旧阶段语言 | 旧含 `S2 阶段`/`S3b` → 失败 | 不含 → 通过 |
| T-META-07 | 不得含带假 hash 的完整模板 | 旧含 `sha256:0000…` 模板 >40 行 → 失败 | staging 无假 hash 模板 → 通过 |
| T-META-08 | 不得把 V 称「验证有效/已验证」 | 旧 VSCI 行含「验证」语义 → 需人工判 | staging 明写「禁止称已验证」→ 通过 |

### 1.2 新 prompt 必含字段/合同（对「新提示词缺失字段」）

| ID | 必含断言 | RED（删该段后应失败） | GREEN（staging 通过） |
|---|---|---|---|
| T-FIELD-01 | 含 14 必填字段全名 | 删除任一字段名 → `present` 失败 | 14 字段齐全 → 通过 |
| T-FIELD-02 | 含 `body_hash` 剔除块规则 | 删规则 → 失败 | 通过 |
| T-FIELD-03 | 含 notary 派生字段不手写 | 删 → 失败 | 通过 |
| T-FIELD-04 | 含 `supersedes` 首代 null / 修正新代 / 禁 self | 删任一 → 失败 | 通过 |
| T-FIELD-05 | 含两载体分离且「禁止混写 16→header」 | 删分离句 → 失败 | 通过 |
| T-IRPSG-01 | 含 **Identity / Relation / Progress / Standing / Grounds** 五词 | 删任一 → 失败 | 五词齐全 → 通过 |
| T-IRPSG-02 | 含「VSCI 内部、不作人类主进度」 | 删 → 失败 | 通过 |
| T-REL-01 | 含六类 relations 全名 | 删任一类型 → 失败 | 六类齐全 → 通过 |
| T-REL-02 | 含「方向 source→target claim id」 | 删 → 失败 | 通过 |
| T-REL-03 | 含 `maxItems=8` | 删 → 失败 | 通过 |
| T-REL-04 | 含 `unresolved` 语义 | 删 → 失败 | 通过 |
| T-REL-05 | 含「不写派生边」清单 | 删 → 失败 | 通过 |
| T-REL-06 | 含「不得自动推断 relations」 | 删 → 失败 | 通过 |
| T-PUSH-01 | 含「只读 fold card」+ `meaning`/`action` | 删 → 失败 | 通过 |
| T-PUSH-02 | 含 critical 保留 + 关系/叙事不进 push | 删 → 失败 | 通过 |
| T-WRITE-01 | 含「D2 只提案、Homura 唯一正式化」 | 删 → 失败 | 通过 |
| T-WRITE-02 | 含 `anchor_validate` 写后校验 + block 回滚 | 删 → 失败 | 通过 |

### 1.3 规模与稳定性

| ID | 判据 | RED | GREEN |
|---|---|---|---|
| T-SIZE-01 | 业务正文 ≤100 行 | 人为复制旧节 → >100 → 失败 | 89 行 → 通过 |
| T-SIZE-02 | 无易漂日期/版本写死（仅 schema `$id`/spec 节） | 注入 `2026-11-16` 角色口径 → 失败 | 通过 |
| T-UNI-01 | UTF-8 / LF | 注入 CRLF → 失败 | 通过 |

> 执行口径：静态文本检查可用一次性只读脚本；**凡作为闭合/委派/审查证据的正式执行，必须经 F40 `test_entry_adapter.py`**（含代码级墙、证据契约；虽静态检查 <1s，仍走唯一入口记录证据）。

## 2. 人工评审清单（业务正确性）

- [ ] **角色**：Homura=正式化者；写面仅 `.anchors` + 经授权 header；`public/modules` 只读。
- [ ] **责任分界**：D2/提取器只提案、不正式化；执行者不写锚点；不猜语义。
- [ ] **两载体**：运行态 16 项 vs 文档 header 14+可选 relations，明确不混写。
- [ ] **机械头**：14 字段/schema 指针/`body_hash` 剔除块/notary 不手写/`supersedes` 规则正确。
- [ ] **IRPSG**：五问映射合理；VSCI 仅内部；**V 不叫验证**；Standing 默认不列授权流水。
- [ ] **relations**：六类/方向/target claim id/max 8/unresolved/不写派生边/不自动推断。
- [ ] **push**：只读 fold card；meaning/action；critical 保留；关系与叙事不进 push。
- [ ] **校验**：写后 `anchor_validate`；block 回滚/隔离；同事务留痕。
- [ ] **去污染**：无元污染节、无规则全文复制、无假 hash 模板、无旧阶段语言、无易漂日期。
- [ ] **引用**：未复制规则全文，均指向 spec/schema/validator/skill。

## 3. 重启后 hash 验证（生效判据）

1. **三份一致**：`.opencode` / `.eureka` / 模块2 三份 SHA-256、字节、行数全等且等于冻结 hash。
2. **运行时生效**：终端重启后，新会话实际加载的 Homura prompt hash = 冻结 hash；**仅磁盘文件变化不算生效**。
3. **失败处置**：任一不等 → `BLOCKED(prompt_not_effective)`，恢复 pre-freeze 字节并再次重启；不得继续迁移。

| 项 | 期望 |
|---|---|
| 三份 SHA-256 | 三者相等 = 冻结 hash |
| 字节/行 | 三者相等 = 冻结记录 |
| 运行时加载 hash | = 冻结 hash |
| `.eureka` 授权 | 有单次授权或已登记「三份未同文」 |

## 4. 迁移停点

- **`HSG-MIG-STOP-01 = WAIT_USER_PROMPT_REFRESH_AND_TERMINAL_RESTART`**：三份冻结后一切迁移动作停在此点；用户重启终端、且运行时 hash 验证通过前，**不得调用 Homura 写任何锚点**。
- 重启前禁止：改源文档/44 篇/`.anchors`/`.eureka/.anchors`/`public`；调用 Homura/Geass（除已批准契约）；更新 `current-note`（主线程 G2 除外）。
- 停点解除条件：三份同文 hash 通过 + 运行时 hash 通过 + W3 机门 PASS；仍须逐批座签，不得半批。

## 5. 未闭合

- 本计划未执行；staging 未冻结、未写入三份、未重启。
- relations v2 schema 未批准；相关字段测试在 v2 契约落地前只能作为设计判据。
- 本阶段不覆盖模型行为层（通道 B 行为链属 W3/W4，另行设计）。
