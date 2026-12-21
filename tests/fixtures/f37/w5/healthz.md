# f37 W5-01 · `healthz.b7` 块传输契约（add-only）

> 归属：f37 B7 重构 · W5（可观测 / guard / 日志 / telemetry）。**W5-01 只做传输 / 单位 / 缺省 / stale**。
> 上游：`test_reports/f37/CONTRACT.md §5`、`spec.md §六.1 / §七.4`、`tasks.md §六`。
> 下游：W3B（桥宿主 `u0_http_bridge.py` 单写者）按 `test_reports/f37/w5/w3b_requirements.md` 接线；
> W5 不改桥。**本文件不是 `public/` 契约**，不升 schema（无跨角色消费者，见 `spec.md §六.1`）。

## 1. 范围与不解释声明（硬边界）

- 本契约只定义：`healthz.b7` **是否存在**、**字段类型**、**单位**、**缺省投影**、**stale 传输判定**、**非法拒绝**。
- **不解释 `reason_code`**：其取值词汇与分类语义归 W4；本契约与 fixture **不出现**任何 `R-*` 取值作为判据。
- **不定义计数规则**：`persistentInconsistencies` / `supportedCount` 只定义为「W4 给出的计数的**不透明透传**」——
  本契约只校验 `int >= 0`，不解释来源、不定义分类、不做「12」「0」等常量断言。
- W5 不把 `b7` 块用于任何「一致性」判断；`wire` 层不得把 `degraded` / `failed` / 缺失升级为 `ok`。

## 2. 信封与 add-only

桥 `GET /healthz` 现有应答经 `_send_success` 包一层 `{"data": {...}}`。`b7` 是 `data` 内的**可选**键：

```json
{"data": {"pid": 1234, "uptimeMs": 5000, "version": "1.0.0",
          "b7": { ... }}}
```

- **add-only**：`b7` **可以缺席**（旧桥 / B7 未启用）。缺席时旧消费者完全无感；新消费者按 §4 缺省投影处理。
- `b7` 存在时必须是 JSON object；**额外未知字段允许**（向前兼容，消费者必须忽略）。
- `b7` 块内部**不嵌套**另一个 envelope；不允许 `b7.b7`。

## 3. 字段契约（存在时全部必填）

| 字段 | 类型 | 单位 / 取值 | 说明（仅传输） |
|---|---|---|---|
| `state` | string | `idle` \| `running` \| `degraded` \| `failed` | worker 状态枚举；`failed` = 停更/不可用，**不得**被读取方改写为 `ok` |
| `lagMs` | int | 毫秒，`>= 0` | worker 距账本水位的滞后；**不是**心跳时间戳 |
| `queueDepth` | int | `0` 或 `1` | tick 容量 1（latest-wins）的观测值；`>1` 视为非法 |
| `coalesced` | int | `>= 0` | 合并次数（不透明计数） |
| `annotationsEmitted` | int | `>= 0` | 注记发射数（不透明计数） |
| `persistentInconsistencies` | int | `>= 0` | **W4 计数的不透明透传**（不解释、不定规则） |
| `supportedCount` | int | `>= 0` | **W4 计数的不透明透传**（同上） |
| `watermark` | object | 见下 | `{last_seq:int>=0, committed_bytes:int>=0}`；其余键允许；**两键必填** |
| `integrity` | string | `ok` \| `off` \| `failed` | `off` = B7 未启用；`failed` = 完整性失败（不得输出「一致」） |
| `pid` | int | `>= 0` | worker PID；`0` = 未知/不可用（stale） |
| `startedAt` | string | ISO-8601；未知时 **空串** `""` | worker 启动时刻；**不得**用作心跳/新鲜度阈值 |

数值字段一律用 JSON int（**拒收** bool、float、字符串数字）；字符串字段拒收非字符串。

## 4. 缺省投影（add-only 兼容）

消费者读不到 `b7` 时，**不得**失败、不得 synthesize 状态、不得沿用上一次缓存值。传输投影固定为：

```json
{"present": false, "integrity": "off", "stale": false}
```

- `present=false` 表示「本桥未提供 B7 观测面」，**不等于**「B7 一致」也不等于「B7 失败」。
- 除 `present/integrity/stale` 外，缺省投影**不提供**任何 gauge（不得补 0 冒充真实观测）。

## 5. stale 传输规则

`stale` 是**传输层派生布尔**（不是线上字段），按以下规则判定，不做任何语义推断：

```
stale := (b7.pid == 0) OR (b7.state == "failed") OR (b7.integrity == "failed")
```

- `b7` 缺席 ⇒ `stale=false`（不适用，而不是「过期」）。
- `state == "degraded"` **不**判 stale：它是诚实的滞后观测，读取方按原值呈现。
- 桥在**当次请求**读不到 `b7/status.json` 时（文件缺失/损坏），必须输出 `state="failed"`、
  `integrity="failed"`、`pid=0`、`startedAt=""`；**禁止**回放上一份成功应答（无缓存兜底）。
- 桥侧读 status 失败**不得**让 `/healthz` 非 200（N1 契约 = 桥自身死活，见 `w3b_requirements.md §2`）。

## 6. 非法输入（双拒绝）

以下任一情况 **拒收**（fixture 语料 `test_reports/f37/w5/fixtures/` 提供正/反例）：

1. `b7` 非 object（数组/字符串/数字/null）。
2. 缺失 §3 任一必填字段（含 `watermark.last_seq` / `watermark.committed_bytes`）。
3. 类型错误：bool/float/字符串冒充 int；int 冒充 string。
4. 取值越界：`lagMs < 0`；`queueDepth ∉ {0,1}`；计数 `< 0`；`pid < 0`。
5. 枚举外取值：`state` / `integrity`。
6. `startedAt` 非空且非 ISO-8601。

合法扩展（**必须通过**）：未知字段（含未来 `reason_code` 等 W4 字段）、`watermark` 额外键、空串 `startedAt`。

## 7. Fixture 语料（契约可机判）

| 文件 | 预期 | 覆盖 |
|---|---|---|
| `fixtures/healthz_b7_valid_full.json` | **通过** | 全字段、`running` |
| `fixtures/healthz_b7_valid_stale.json` | **通过** | `failed` / `pid=0` / `startedAt=""` / `integrity=failed` ⇒ `stale=true` |
| `fixtures/healthz_b7_valid_absent.json` | **通过** | add-only 缺席 ⇒ 缺省投影 |
| `fixtures/healthz_b7_valid_extra_fields.json` | **通过** | 未知字段（含 `reason_code`）/ `watermark` 额外键 / `Z` 结尾时间 |
| `fixtures/healthz_b7_invalid_state.json` | **拒绝** | 枚举外 `state` |
| `fixtures/healthz_b7_invalid_negative_lag.json` | **拒绝** | `lagMs < 0` |
| `fixtures/healthz_b7_invalid_queue_depth.json` | **拒绝** | `queueDepth=2` |
| `fixtures/healthz_b7_invalid_missing_watermark.json` | **拒绝** | 缺 `watermark` |
| `fixtures/healthz_b7_invalid_not_object.json` | **拒绝** | `b7="ok"` |
| `fixtures/healthz_b7_invalid_started_at.json` | **拒绝** | 非 ISO-8601 |

校验实现与两跑红先证：`modules/模块0_核适配层/test_u0_b7_guard_healthz.py`（fixture 双通过 / 双拒绝 + RED/GREEN）。

## 8. 接线需求（不在本文件实现）

桥侧读取 + 发射顺序、大小上限、超时/无阻塞要求、日志接线 → `test_reports/f37/w5/w3b_requirements.md`。
本契约不授权 W5 修改 `u0_http_bridge.py`（W3B 单写者，`topology.md §三`）。

> W5-05 接线核验（2026-10-29）发现的桥侧线格式差异 D1（`startedAt` 空格被接受）与
> D2（legacy 报 `failed` 而非 `off`）登记在 `w3b_requirements.md §7`，待 W3B 处理后回归本契约；
> 契约本身未放宽。
