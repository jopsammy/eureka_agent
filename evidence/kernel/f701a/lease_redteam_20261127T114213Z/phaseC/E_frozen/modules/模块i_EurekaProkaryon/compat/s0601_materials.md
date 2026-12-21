# s0601 变更单材料 · F701 / A0-COMPAT（**提案，未提交**）

> **性质**：s0601（适配契约变更）材料包。**本文件是材料，不是变更单，也不是已批准的契约。**
> **本支线（A0-COMPAT）明确声明**：
> 1. **未写 `public/`** —— 本目录之外零写入；`public/**` 直改在工具调用路径上被 `ec7_action_gate` 阻断。
> 2. **未提交 `governance_submit`** —— 本工作包不持有提交授权（D-3：由 group lead 决定是否提交）。故 **submission_id = 未提交（N/A）**。
> 3. 全部映射条目 `status=proposal`；未取得 **V2 批准**前，下游**不得按新名编码**。
>
> 机器可读映射：`rename_map.json`（39 条 / 10 面）。兼容套件：`test_compat.py`。

---

## 一、变更动机

F701 要把 eureka 的核侧口径从「opencode 透传」收敛为「Eureka Prokaryon 自有契约」。动机有三：

1. **产品面零 opencode 名词**（`spec §八`）：面向用户的表现层不得暴露上游项目名，否则产品身份与上游实现耦合。
2. **API 契约冻结**（D-3 / V2）：F701 的核心增量（`event_id`、`session.terminal`、lease/fencing、`GET /session/{id}/state`、`POST /session/{id}/interrupt`、`/healthz` 扩展）必须先固化为契约，才能进入 A0-EXEC / A0-HOT 的并行实现——否则实现各自定义字段，返工成本高于冻结成本。
3. **不可逆面必须提前治理**：配置键、数据目录、DB 文件名/列名的改名是**单向**的。若不在 V2 一次性把「双写 / 兼容窗口 / 回滚」钉死，后续任何改名都会以「运维事故」形态出现。

> 反向约束（demand-first，`spec §八` 只要求产品面零 opencode 名词）：**内核面最小改名**。模型可见的工具名、表名、Context Epoch 语义一律不动——没有需求驱动的破坏性变更不做。

---

## 二、影响面（10 面逐条）

> 变更级别：`none` / `PATCH` / `MINOR` / `MAJOR`。逐条明细见 `rename_map.json`（`surface_id` 1–10）。

### 面 1 · HTTP 端点（11 条 · 零路径改名）

| 对象 | 处置 | 级别 |
|---|---|---|
| `POST /session`、`POST /session/{id}/prompt`、`POST /session/{id}/permission/{reqID}/reply`、`POST /session/{id}/question/{reqID}/reply`、`GET /api/event`、`GET /session`、`GET /session/{id}/message`、`/config*` | 路径与必填字段**不变** | none |
| `POST /session/{id}/interrupt`、`GET /session/{id}/state` | **新增**（与旧 abort 语义并存一个 MINOR） | MINOR |
| `GET /healthz` | 路径不变，`pool` / `counters` 字段 additive | MINOR |

**下游影响**：cherry 主进程、SDK/探针可继续用旧端点；新端点纯增量，旧客户端不受影响。错误码闭集（11 个 `EUREKA_*`）不变。

### 面 2 · 事件帧 / schema（6 条）

| 对象 | 处置 | 级别 |
|---|---|---|
| 信封 `id` → `event_id` | **改名**，双发窗口内 `id` 为只读别名同值 | **MAJOR** |
| `type` / `data` / `durable` | 路径不变；`durable` 可选→必填（缺省 `true`） | MINOR |
| `causation_id` / `correlation_id` / `fencing_token` / `schema_version` / `appended_at_ms` | **新增** | MINOR |
| 事件类型名、`session`/`message`/`part` 结构 | 不变 | none |
| 非法载荷判据 | 两侧同判据：双拒绝 | none |

**下游影响**：所有读事件流的消费者（SSE、U1 事件日志、读模型、blackbox 快照）。旧客户端在窗口内仍能读 `id`；新客户端从第一天就有 `event_id`。

### 面 3 · 工具 API（2 条 · 不改）

`task` / `bash` / `edit` / `write` / `read` / `grep` / `glob` 与 permission 动作名 `allow/deny/ask` **一律不改**。理由：名称不含 `opencode`；模型可见标识改名会改变行为语义，收益为零（demand-first）。

### 面 4 · 权限 / 裁决（3 条）

字段 `permission.action/resource/decision` 与 ask/reply 语义**不变**；仅产品文案「权限」→「授权」（PATCH，显示层可逆）。

### 面 5 · Context Epoch（1 条 · 冻结不改）

`admit` / `promote` / `baseline_seq` / compaction 边界语义与 opencode 对齐，**不改名**（内核契约，改名无收益）。

### 面 6 · 桥 / U0（3 条）

桥 8770 路由**不变**（A0 纪律）；`bridgeCounters` 旧名永久保留，可**可选**新增 `eurekaBridgeCounters` 别名（MINOR）；U0 对外 HTTP 契约不变。桥的任何改动须走跨支线协同（`§4.15`）。

### 面 7 · 产品面词表（**不可逆面** · 2 条）

- 渲染层 / i18n / 设置页中的 `opencode` → `prokaryon` / 「Eureka 内核」（PATCH，显示层可逆）。
- `OpenCode` 品牌图标 / 关于页 → `Eureka Prokaryon`。

**现状基线（机判）**：默认产品面扫描 **8 处命中 / 4 个文件**（见 §六）。FC-09 的「0 命中」是**替换后**的目标值；本工作包不改产品面代码，故当前非 0 属预期。

### 面 8 · 配置键（**不可逆面 · 迁移风险最高** · 4 条）

| 对象 | 处置 | 级别 |
|---|---|---|
| `opencode.json` / `opencode.jsonc` → `prokaryon.json` / `prokaryon.jsonc` | 双读：新优先→旧回退；写新不删旧 | **MAJOR** |
| env 前缀 `OPENCODE_*` → `PROKARYON_*` | 双读 + deprecated 提示 | **MAJOR** |
| 数据目录 `~/.local/share/opencode` → `~/.local/share/eureka-prokaryon` | 复制不移动；双目录并存告警 | **MAJOR** |
| 默认模型 / agent 配置键名 | 不变 | none |

### 面 9 · 持久化布局（**不可逆面** · 4 条）

| 对象 | 处置 | 级别 |
|---|---|---|
| DB 文件 `opencode-dev.db` / `opencode.db` → `prokaryon.db` | 文件级 copy + `PRAGMA integrity_check` + 行数对账 | **MAJOR** |
| 表名 `session`/`message`/`part`/`permission`/`event` | **不改**（词表不含 opencode；改名破坏全部查询） | none |
| 新增表 `aep_lease` / `aep_fencing_counter` / `rm_*` | additive，幂等建表 | MINOR |
| 事件表列 `id` → `event_id` | 与面 2 同批；旧列以 VIEW 别名可读 | **MAJOR（单向）** |

### 面 10 · 外部生成客户端（**不可逆边界** · 3 条）

- cherry 主进程 `EurekaAgentService`：**不改代码**，仅适配字段。
- SDK 生成物 / 脚本 / 探针：版本头 `x-prokaryon-api: 0`，未知字段忽略。
- 已固化第三方调用方：兼容窗口 ≥ 1 MINOR，破坏性字段双发。

**纪律**：面 10 的任何改名都必须先有「已固化客户端清单」（谁在调、调什么字段）。**清单缺失 = `BLOCKED`**，不得凭猜测改名。

---

## 三、兼容窗口

| 面 | 窗口 | 关闭条件 |
|---|---|---|
| 2（`id→event_id`） | ≥ 1 个 MINOR | 所有已登记消费者改用 `event_id`，且 `id` 别名读取计数归零 |
| 8（配置文件 / env / 数据目录） | ≥ 1 个 MINOR（建议 2 个 MINOR 更稳） | 启动日志不再出现旧文件/旧前缀命中；迁移提示连续 N 次为零 |
| 9（DB 文件 / 列） | ≥ 1 个 release | 旧库只读副本完成一轮完整回归；`migration.jsonl` 无失败项 |
| 10（外部客户端） | 随面 2 同步 | 客户端清单逐条确认已切新字段 |
| 7（产品词表） | PATCH 周期 | 二次扫描 0 命中 |
| 1 / 6 | 新增端点与字段**永久并存**（不设关闭） | — |

**窗口期铁律**：窗口内**旧名仍是可运行口径**；新名是 additive 或双发，不得让旧客户端在窗口内失效。

---

## 四、双写与回滚

| 面 | 双写策略 | 回滚 |
|---|---|---|
| 2 | `id` 与 `event_id` **同值双发** | 保留 `id` 为 canonical（窗口内可逆） |
| 7 | 显示层无持久化；i18n 旧 key 保留回退值 | 文案/资源回滚 |
| 8 | 配置**双读**（新优先），写新不删旧；数据目录**复制**不移动 | 删除新文件 / 只读旧前缀 / 指回旧目录 |
| 9 | 文件级 copy + 旧库只读；列以 VIEW 别名双读 | 切回旧文件路径；**列重命名单向不可回滚**，只能回退到旧库副本 |
| 10 | 新字段并行下发，旧字段保留 | 关闭新字段开关 / 固定旧版本头 |

**不可逆边界声明**：面 9 的**列重命名**与**文件重命名**是单向的；必须在窗口期保留旧文件/旧库只读副本，并写 `migration.jsonl` 迁移日志。任何"先删旧再改新"的方案 = 提案退回。

---

## 五、回归用例清单（39 条映射 → 58 个用例 ID）

| 套件 | 用例 |
|---|---|
| HTTP（17） | C-HTTP-01…C-HTTP-17 |
| schema / 事件帧（7） | C-SCH-01…C-SCH-07 |
| 工具 API（3） | C-TOOL-01…C-TOOL-03 |
| 权限 / 裁决（4） | C-PERM-01…C-PERM-04 |
| Context Epoch（2） | C-EPOCH-01、C-EPOCH-02 |
| 桥 / U0（4） | C-BRG-01…C-BRG-04 |
| 产品词表（4） | C-VOC-01…C-VOC-04 |
| 配置键（8） | C-CFG-01…C-CFG-08 |
| 持久化（6） | C-DB-01…C-DB-06 |
| 外部客户端（5） | C-CLI-01…C-CLI-05 |

**当前已落地（离线可跑）**：样例载荷双通过（C-SCH-06）、非法载荷双拒绝（C-SCH-07）、签名匹配（C-HTTP 子集 + `execution_contract@0 §二`）、映射全覆盖、产品面扫描器（C-VOC 的机判器）。
**待实现（需真实服务/迁移脚本，属 A0-EXEC / A0-HOT 或 FULL 阶段）**：C-HTTP 运行时用例、C-CFG / C-DB 迁移演练、C-CLI 客户端回放。**不得把「离线套件绿」写成「全部回归绿」。**

---

## 六、需 Geass 写入的 `public/` 目标路径清单（逐条）

> **本支线零直写**。以下路径是**提案**；实际写入唯一合法路径 = `governance_submit(submission_type=contract)` → Geass 执行 → 人类 V2 批准。
> `semver` / `impact` 为提交时建议参数（group lead 可调整）。

| # | 目标路径（提案） | 动作 | 建议 semver | impact（下游适配提示） |
|---|---|---|---|---|
| G-1 | `public/schema/prokaryon/event_envelope.schema.json` | **已落盘（create → 1.1.0；2026-11-25 F702-E1）** | `0.0.0→1.0.0→1.1.0` | 事件信封权威正本已落盘 **1.1.0**（F702-E1 MINOR：`type` 枚举新增 `part.text.started` / `part.text.ended`，`part.text.delta` 由「仅合成」升为生产事件集成员；11 必填字段/类型/必填性不变）；`event_id` canonical + `id` 只读别名（窗口期）；所有事件消费者须按已落盘的 1.1.0 校验 |
| G-2 | `public/schema/prokaryon/session_state.schema.json` | **create** | `0.0.0→1.0.0` | `GET /session/{id}/state` 响应帧：`state/version/seq/fencing_token/terminal_*`；读侧滞后 >1000ms 视为违约 |
| G-3 | `public/schema/prokaryon/http_api.schema.json` | **create** | `0.0.0→1.0.0` | 8 个公共端点 + 11 个 `EUREKA_*` 错误码闭集；新增 interrupt/state 端点备案 |
| G-4 | `public/schema/prokaryon/config_keys.schema.json` | **create** | `0.0.0→1.0.0` | 配置键权威正本：新旧文件名/env 前缀/数据目录双读规则与优先级 |
| G-5 | `public/schema/prokaryon/CHANGELOG.md` | **create** | — | 逐条对应面 1–10 的变更记录（MAJOR/MINOR 标注） |
| G-6 | `public/interface_stub/U0_kernel_adapter.pyi` | **modify（条件项）** | `1.x→2.0.0` | 仅当 V2 决定把 interrupt/state 纳入 U0 适配层签名时；**需单独 V2 裁决**，不与前 5 项捆绑 |

**未列入的前置条件**：
- 目录名 `public/schema/prokaryon/` 为提案（备选：并入既有 `public/schema/kernel/`）——**目录归属须 V2 确认**。
- 本清单**不含** `public/schema/ide_panel/**` 等既有契约的改动；面 2 的新字段若需投影到 ide_panel，须另立 s0601。

**若 group lead 决定提交，建议调用形态（示意，本支线不执行）**：

```python
governance_submit(
    submission_type="contract",
    submission_id="f701-a0-compat-v2-001",
    initiator="A0-COMPAT",
    target="public/schema/prokaryon/event_envelope.schema.json",
    what="新增 Eureka Prokaryon 事件信封契约（event_id canonical，id 只读别名）",
    why="FC-09 / spec §八：事件帧契约冻结；A0-HOT 并行实现的前提",
    excluded_alternatives=["继续沿用 id 且不冻结（实现各自定义，返工）", "一步改名为 event_id 且不设双发窗口（破坏已固化客户端）"],
    contract={"semver": "0.0.0->1.0.0", "impact": "事件消费者须按新 schema 校验；窗口期保留 id 别名"},
)
```

---

## 七、需人类 V2 批准的项（闸门清单）

> 未获批准前一律 `proposal`。以下**不得由执行者自裁**（`§4.11` 奠基性权衡 + `rules-0 §四-5 [V]`）。

| # | 批准项 | 理由 | 关联条目 |
|---|---|---|---|
| V2-1 | 事件信封 `id → event_id` 的 MAJOR 改名 + 双发窗口 | 不可逆边界；影响所有事件消费者 | S2-01 |
| V2-2 | 配置文件名 / env 前缀 / 数据目录三项 MAJOR 改名 | 迁移风险最高；需旧物保留与回滚演练 | S8-01 / S8-02 / S8-03 |
| V2-3 | DB 文件名改名 + 事件列改名（单向） | 列重命名不可回滚，只能回退旧库 | S9-01 / S9-04 |
| V2-4 | 已固化第三方客户端改名窗口 ≥ 1 MINOR | 需客户端清单；清单缺失 = BLOCKED | S10-03 |
| V2-5 | 新增端点 `interrupt` / `state` 与 `/healthz` 字段扩展备案 | MINOR 但属对外 API 面 | S1-03 / S1-04 / S1-11 |
| V2-6 | `public/schema/prokaryon/` 目录归属与 5 个新契约文件的落盘 | 契约落位须 V2 确认（备选 kernel/） | G-1…G-5 |
| V2-7 | 是否把 interrupt/state 纳入 `U0_kernel_adapter.pyi` | 修改既有受保护契约，需单独裁决 | G-6 |
| V2-8 | 产品面词表替换的执行批次与 owner 分配 | 本支线不改产品面代码；替换owner 需明确 | S7-01 / S7-02 |

---

## 八、证据与复现

```powershell
# 兼容套件（离线；不启实例）
python -m pytest "D:\eureka_agent\modules\模块i_EurekaProkaryon\compat" -q

# 产品面 opencode 名词扫描（机判；--fail-on-hit 可作 FC-09 闸门）
python "D:\eureka_agent\modules\模块i_EurekaProkaryon\compat\scan_product_terms.py"
python "D:\eureka_agent\modules\模块i_EurekaProkaryon\compat\scan_product_terms.py" --fail-on-hit

# 证明本支线未写 public/（改动前后对比）
Get-FileHash "D:\eureka_agent\public\schema\ide_panel\types.schema.json" -Algorithm MD5
```

**当前扫描基线**：`count=8`（4 个文件：`EurekaMigrationDialog.tsx`、`useEurekaProbe.ts`、`EurekaConfigSettings.tsx`、`AgentMessageDataSource.ts`）。该非 0 是**替换前**的真实基线，也是扫描器的**红先证**：注释中的 `opencode` 已被正确排除（`AgentMessageDataSource.ts` 的 5 处注释未计入），说明判据有区分力、非恒真。

---

## 九、未决问题（不自行裁）

1. `public/schema/prokaryon/` 目录名 vs 并入 `kernel/` —— 需 V2 确认（G-1…G-5 的落位依赖此项）。
2. 面 10「已固化客户端清单」当前**不存在**；按提案纪律，未取得清单前面 10 不得进入实现（`BLOCKED`）。
3. 面 8 的兼容窗口长度（1 个 vs 2 个 MINOR）无实测依据，需 V2 选择。
4. `U0_kernel_adapter.pyi` 是否承载 interrupt/state（G-6）—— 与 A0-EXEC 的签名落点存在耦合，需 group lead 协调。
5. 产品面 8 处命中的替换 owner（面 7）不属于本支线写面，需 group lead 指派。
