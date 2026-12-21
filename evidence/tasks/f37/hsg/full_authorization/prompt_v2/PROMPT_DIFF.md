# Homura prompt v2 — 段级差异（PROMPT_DIFF）

> **性质**：staging 差异说明与三份镜像同步 / hash 对账计划。**本文件不实际改写三份运行期 prompt**；不调用 Homura；不迁移；不改 `public/`、`.eureka/`、`.anchors/`、schema、Cherry、四锚、`current-note.md`。
>
> **日期**：2026-11-19
> **输入**：`01_homura_contract_audit.md` §2（M1–M16）/§5；`04_full_authorization_plan.md` §6；三份当前 prompt；f37 spec §5/§6.4/§6.5；f37-anchor-discovery §13.1/§13.2.4；`public/schema/anchor/anchor_header.schema.json`；`u0_anchor_d2.py`；`u0_hsg_signal.py`/`signal_api/push.py`。
> **staging**：`homura_prompt_v2.staging.md`（本目录）。

## 0. 目标与实测（staging 文件，非运行期）

| 指标 | 当前三份（各） | staging v2 | 变化 |
|---|---:|---:|---:|
| 字节 | 23,381 | 6,328 | −17,053（≈−73%） |
| 行 | 344 | 89（含末尾空行；88 内容行） | −255 |
| SHA-256 | `bd7adea8…cb29` | `bc52c625a23ba9ede9d1f7be37bcb3592c3ca384abe592637f67470bb8a26141` | 待冻结重算 |

- 目标：**≤100 行业务文本**（实测 89 行，满足）。行/字节为 staging 实测；冻结后以三份写入后的实际 hash 为准，**不得把 staging hash 当作运行期生效证据**。
- 三份当前逐字节一致（`bd7adea897e1b0f8…` / 23,381 B / 344 行），见 `01` §1.1。

## 1. 段级差异（对应 01 §2 的 M1–M16）

处置口径：**移除**=删掉不写；**压缩**=保留必要业务、删细节；**外链**=只留指针；**新增**=原 prompt 缺失的业务合同。

| M | 原位置 | 处置 | v2 落点 | 说明 |
|---|---|---|---|---|
| M1 | `:12-16` | 压缩 | §1 末句 | 「事实支撑 / 可追溯 / 不得无声覆盖」压成一句；删除「最高权力/认知权力」自我正当化叙述 |
| M2 | `:18` | 压缩+外链 | §1、§2 | 保留「你是正式化者」；`governance_submit`/不得 `task` 直拉属调度面，外链 agent config/治理规则 |
| M3 | `:29-33` | 替换 | §1 写面 3 行 | 本域/他域闸门元话语 → 可写/只读/契约走 s0601 三行表 |
| M4 | `:35-46` | **移除** | — | 锚点净化（`X1-anchor-purification`）属净化 skill/调度，非正式化；整节删除 |
| M5 | `:59-77` | **移除** | — | AGENTS.md 生成/稽核属 G2 skill；整节删除（由外部派发触发） |
| M6 | `:84-106` | 移除细节 | §2「缺依据即 escalate / 保持当前不可判定」 | T0/T1/T2 allow/escalate/deny 写前引擎细节删去；只留「先调用正式接口；不可用则 escalate，不自降级」语义 |
| M7 | `:110-126` | **替换（最高优先）** | §3 两载体表 | 运行态 16 项与文档 header 14 项拆成两个载体小节，明确禁止互写 |
| M8 | `:139-144` | 移除 | §2、§8 | 删除 S2/S3b 旧阶段语言；语义充分性归 GN-004/人类独立观察 |
| M9 | `:153-157` | 替换 | §4 首行 + §9 引用 | 「现行/2026-11-16」日期口径 → 稳定版本指针（schema `$id`/spec 节）；`craft` 仅作投影分类 |
| M10 | `:174-239` | 移除模板 | §4 字段清单 + schema 指针 | 两个带假 hash/时间的完整 JSON 模板删除，防模型复制示例值；字段权威回 schema |
| M11 | `:244-254` | 移除代码表 | §5 一行 V 语义 + 指针 | `state_vector.py` VSCI token 映射表不复制；只保留「V=声明 token，不叫验证」 |
| M12 | `:256-265` | 压缩 | §4 supersedes/craft 两条 | `supersedes=self` 明确禁止（现状 44/44 为 no-op）；`craft` 非闭合权威 |
| M13 | `:281-320` | **移除全文** | §9 引用 spec §6.4 | 11 条硬规则不逐字复制；保留「必须满足 §6.4 + 写后 validator」 |
| M14 | `:322-333` | 压缩 | §3（唯一 header/顶部）+ §8.2（block 级回滚） | AH-POS 五码细节压成两句；细码留 validator README |
| M15 | `:335-344` | **移除** | §3 载体表替代 | 删「并列不覆盖」元解释；用「运行态 16 / 文档 header 14+relations」表表达 |
| M16 | 原缺失 | **新增** | §5 IRPSG、§6 relations、§7 push、§2 pending 责任 | 人类投影 / 关系录入 / push 合同 / D2 pending→正式化 责任分界 |

### 1.1 保留（kept）

- 身份隔离与无知之幕（§0 头注 + §1）。
- 写面边界（`.anchors` 可写；`public`/`modules` 只读）。
- 三值闭合（§2「当前不可判定」；§8 回滚）。
- 写后 `anchor_validate` + block 回滚/隔离（§8）。
- `body_hash` 剔除块重算、notary 派生不进 header（§4）。

### 1.2 新增（added）

- IRPSG 人类投影（§5）与「V 不叫验证」（§5）。
- relations 六类/方向/target claim id/max 8/unresolved/不写派生边/不自动推断（§6）。
- push 合同：只读 fold card、meaning/action、critical、关系不进 push（§7）。
- D2 pending → Homura 正式化的责任分界（§2）。

## 2. 三份镜像同步步骤（计划；本文件不执行）

三份路径：

1. `.opencode/agents/Homura/prompt.md`
2. `.eureka/agents/Homura/prompt.md`（只读遗产面，需单次人类授权 G-PROMPT-EUREKA）
3. `modules/模块2_状态投影引擎/agent_config/Homura/Homura_prompt.md`

步骤（单 owner、同批、先快照后写入）：

1. **pre-freeze 快照**：对三份分别记录 `SHA-256 / 字节 / 行数` + 备份字节到 staging 旁 `pre_freeze/`（不改原文件）。
2. **确认授权**：`.eureka/agents/**` 未获单次授权时，**只冻结另外两份并显式登记「三份未同文」**，不得宣称 D3 完成。
3. **同批写入**：以本目录 `homura_prompt_v2.staging.md` 为唯一源，同批覆盖三份（保持 UTF-8/LF）。
4. **三向对账**：写后立即重算三份 `SHA-256 / 字节 / 行数`，要求三者**全等**且等于本次冻结 hash；不等即回退到 pre-freeze 字节并停止。
5. **运行时生效验证**（W4 之后、迁移前）：终端重启后读取**运行时实际加载**的 Homura prompt hash，须等于冻结 hash；仅磁盘变化不算生效。
6. **留痕**：pre-freeze manifest、三向对账结果、运行时 hash、授权记录写入迁移 ledger。

## 3. hash 对账口径

| 项 | 口径 |
|---|---|
| 源真值 | `homura_prompt_v2.staging.md` 冻结时 SHA-256（本次 staging 为 `bc52c625…6141`，仅草案） |
| 三份一致 | 三份 SHA-256 三者相等且等于冻结 hash |
| 字节/行 | 三份字节、行数与冻结记录逐项相等 |
| 运行时 | 新会话实际加载 hash = 冻结 hash（≠ 仅磁盘 hash） |
| 失败 | 任一不等 → 恢复 pre-freeze 字节 + 再次重启；不得用摘要续跑 |

## 4. 未闭合 / 停点

- staging **未冻结、未写入运行期三份、未重启、未生效**。
- `.eureka/agents/**` 写入授权**未取**（G-PROMPT-EUREKA）。
- 关系 v2 schema **未批准、未落 public**；本 prompt 关系节为设计口径，需与 v2 契约同步冻结。
- 迁移停点：`HSG-MIG-STOP-01 = WAIT_USER_PROMPT_REFRESH_AND_TERMINAL_RESTART`；停点前不得调用 Homura 做任何迁移写入。
