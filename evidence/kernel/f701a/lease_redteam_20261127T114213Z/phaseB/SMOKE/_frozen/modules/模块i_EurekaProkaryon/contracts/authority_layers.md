# authority_layers.md · 权威层级与四本账差异归因（FC-05）

> **判据**：`FC-05` = 权威层级表（`spec.md §九` 四行）+ 四本账差异**逐条归因**（差异计数 = 0，或每条带归因 + 处置）。
> **本文件性质**：A0-ARCH 交付的**归因口径与复算方法**。实际差异计数属运行期证据，本包不启实例 ⇒ 现状 = `[UNMEASURED]`（**不得写成 0**）。
> **闭合条件**：任一差异未归因 ⇒ FC-05 不闭合（`checklist.md §一`）。

## 一、权威层级（维度分权威；`spec.md §九` 四行）

| 维度 | 权威 | 载体 | 反例（判 FAIL） |
|---|---|---|---|
| **技术事实（session/message/part）** | **V2 事实源**（durable event 日志 + 派生投影） | 核真相热面（`event` 表）；`session`/`message`/`part` 为其投影 | 以 legacy V1 覆盖技术事实；以读模型当事实源 |
| **治理决策 / 闭合 / 锚点** | **Eukaryon**（`.anchors` + 模块1 + 模块3） | `.eureka/.anchors/*.json`；`events.jsonl`；`submission_events.jsonl` | 执行面写终态/闭合；用核事件替代治理账 |
| **legacy `SessionV1`** | **只读兼容，不再裁决** | 兼容层 | 以 legacy 作新裁决/新写入权威 |
| **读模型** | **派生投影，非权威** | 读模型全部产物（`rm_*`） | 任何以读模型作真相的路径 |

**AEP 与该表的关系**：进程扩缩/迁移**不改变**权威——技术事实仍在真相面；执行面只回答「谁在跑」，不回答「什么是真的」。

**维度冲突裁决顺序（写死）**：技术事实 → V2 事实源；治理结论 → Eukaryon 账；两者**互不覆盖**（`I-2` 状态-权力不可互代）。冲突时**不是**选一个覆盖另一个，而是登记为「跨维不一致」并按 §四 归因。

## 二、四本账（+ 锚点区）定义

| # | 账 | 载体 | 记录什么 | 粒度 | 权威域 |
|---|---|---|---|---|---|
| B1 | **legacy V1** | 兼容层 / `SessionV1` 结构（历史库） | 旧会话与消息结构 | session/message | **只读兼容，不裁决** |
| B2 | **V2 事实源** | 核 `event` 表（`event_id/aggregate_id/seq`）+ `session/message/part` 投影 | 技术事实（发生了什么） | event | 技术事实**唯一权威** |
| B3 | **治理账** | `modules/模块1_治理事件日志/data/events.jsonl` | 治理裁决（decision/action/resource/source） | 裁决事件 | 治理决策权威 |
| B4 | **提交账** | `modules/模块3_控制面闸门/data/submission_events.jsonl` | 上交事务链（accepted/question_asked/human_*/dispatch/execution_*） | 事务 | 提交-裁决-执行链权威 |
| B5 | **锚点区** | `.eureka/.anchors/*.json` | 状态锚点（三值/交接/闭合判据） | checkpoint | 状态权威（B3 的子域延伸） |

> **关键**：B1–B5 **不是同一件事的五个副本**，而是**不同维度的账**。因此"四本账差异"不是要求每本行数相等，而是要求**同一维度内**（尤其是 B2 内部：`event` ↔ 投影 ↔ 读模型）差异 = 0 或逐条归因，且**跨维度引用**不得互相冒充。

## 三、必须对账的三组（同维度）

| 组 | A 侧 | B 侧 | 期望 | 允许差异 |
|---|---|---|---|---|
| **R1 事件 ↔ 投影** | `event` 表（B2） | `session`/`message`/`part` 投影（同一事务写入） | 每个 `event.type` 的投影结果与事件载荷一致 | 允许**瞬态**（同事务提交前不可见）；提交后不允许 |
| **R2 事件 ↔ 读模型** | `event` 表（B2） | `rm_*`（`readmodel_contract@0`） | `rm_watermark` 追上 `max(seq)` 后内容一致 | 允许**滞后 ≤ 1000ms**；超时 = 违规 |
| **R3 治理 ↔ 提交** | `events.jsonl`（B3） | `submission_events.jsonl`（B4） | 每个治理裁决都能回链到一条提交/执行链；反之每个 `execution_*` 终态都有对应裁决或显式豁免 | 允许**无裁决的纯执行记录**（须带 `source` 说明）；不允许**裁决无链** |

**跨维度不作等值对账**（B2 与 B3 的行数天然不等）；只做**引用完整性**：治理账引用的 `session_id` / `submission_id` 必须能在技术账或提交账中找到，否则归因。

## 四、差异归因（规则 + 模板）

### 4.1 归因类别（闭集，不得新增未登记类别）

| 代码 | 类别 | 允许处置 |
|---|---|---|
| `A-MIG` | legacy V1 未迁移 / 已退役 | 登记退役清单；不计入技术事实差异 |
| `A-FILTER` | 空串 / NULL id 行被过滤（对账口径） | 校正口径后重算（如 `totalCount = 行数 − 空/NULL`） |
| `A-LAG` | 读模型滞后（≤ 1000ms） | 等水位追平后复算；超时升级为缺陷 |
| `A-DEAD` | 已删除 / 幽灵会话（C2K 口径） | 登记来源；不得回写复活 |
| `A-DUAL` | 迁移窗口双写（`aep_lease` handoff / 双发字段） | 以 `fencing_token` 判唯一写者；旧写行标记 superseded |
| `A-PROJ` | 投影缺陷（事件有、投影缺/错） | 重建读模型/投影；缺陷登记，不得改账本 |
| `A-REG` | 登记缺口（技术账有、登记簿无） | **判红**（D1 口径：K2C 非 0 且未归因即红）；修复登记路径 |
| `A-BRG` | 桥/客户端丢帧或去重差异 | 以 B2 为真值；修桥侧过滤器 |
| `A-TEST` | 器械/夹具缺陷（`D-T1..D-T5`） | 修测试，不判产品；重做红先证 |

### 4.2 差异条目模板（每条必填）

```json
{
  "diff_id": "D-<run>-<nnn>",
  "group": "R1|R2|R3",
  "layer_a": "B2.event",
  "layer_b": "B2.projection|B5.rm_*|B3.events.jsonl|B4.submission_events.jsonl",
  "object_key": "session_id / event_id / submission_id",
  "count": 1,
  "category": "A-MIG|A-FILTER|A-LAG|A-DEAD|A-DUAL|A-PROJ|A-REG|A-BRG|A-TEST",
  "cause": "一句话可证伪说明",
  "disposition": "已校正口径 | 已重建 | 已登记退役 | 已修复登记路径 | 升级缺陷",
  "owner": "模块/包",
  "evidence": "查询命令 + 输出摘要路径",
  "status": "已归因 | 未归因"
}
```

**闭合规则**：`status == "未归因"` 的条目数必须为 **0**；`A-REG` 类条目即使已归因，也必须在缺陷台账登记（登记缺口本身是红，不是"可接受差异"）。

### 4.3 复算查询（示例，A0-READ / A0-METER 实现）

```sql
-- R1/R2: 水位与行数
SELECT aggregate_id, max(seq) FROM event GROUP BY aggregate_id;
SELECT aggregate_id, projected_seq FROM rm_watermark;
SELECT count(*) FROM event;
SELECT count(*) FROM rm_message;

-- R1: 终态唯一性（run 级；键 = (aggregate_id, run_start_seq)，与 event/ddl.sql 的
-- event_run_terminal 主键 / event_run_terminal_once 唯一索引同口径）。
-- 每 run 恰好 1 条 session.terminal；旧历史单 run 仍成立（run 1 的 run_start_seq = 0）。
-- run 复活后同一 aggregate 可有多条 terminal（分属不同 run）——属正常，不是差异。
-- (1) 正向：event 里每条 session.terminal 必须被 run 终态账登记（未登记 → A-PROJ / A-REG）
SELECT e.aggregate_id, e.seq, e.event_id
FROM event e
LEFT JOIN event_run_terminal r
  ON r.aggregate_id = e.aggregate_id
 AND r.terminal_event_id = e.event_id
WHERE e.type = 'session.terminal' AND r.aggregate_id IS NULL;
-- (2) 反向：每个 (aggregate_id, run_start_seq) 账行恰好对应 1 条 session.terminal
SELECT r.aggregate_id, r.run_start_seq, count(e.event_id) AS terminal_count
FROM event_run_terminal r
LEFT JOIN event e
  ON e.aggregate_id = r.aggregate_id
 AND e.event_id = r.terminal_event_id
 AND e.seq = r.terminal_seq
 AND e.type = 'session.terminal'
GROUP BY r.aggregate_id, r.run_start_seq
HAVING count(e.event_id) <> 1;

-- R2: seq 空洞
WITH s AS (SELECT aggregate_id, seq, row_number() OVER (PARTITION BY aggregate_id ORDER BY seq) - 1 AS expect
           FROM event)
SELECT aggregate_id, seq, expect FROM s WHERE seq <> expect;
```

```powershell
# R3: 裁决是否有链（示意；路径按模块实际落点）
Select-String -Path "modules\模块1_治理事件日志\data\events.jsonl" -Pattern '"decision"'
Select-String -Path "modules\模块3_控制面闸门\data\submission_events.jsonl" -Pattern '"execution_'
```

**核侧三方对账（cherry↔核）** 的既有工艺（`AGENTS.md §4.14`）在本支线只作**只读参照**，不作为 M1–M4 的证据源。

## 五、当前状态（诚实标注）

| 项 | 状态 | 说明 |
|---|---|---|
| 权威层级表（四行） | **已交付** | 本文件 §一 |
| 四本账定义与差异类别 | **已交付** | §二 / §四 |
| 实际差异计数 | **`[UNMEASURED]`** | 本包不启实例、不跑 live；须在 CP1（A0 可运行）/E0 采集后填 |
| 未归因条目数 | **`[UNMEASURED]`** | 闭合要求 = 0；实测前不得声称通过 |

> **不得**把本文件当作"FC-05 已闭合"的证据；它只闭合「表 + 归因口径」这一半。差异清单须由运行期证据填充后追加。
