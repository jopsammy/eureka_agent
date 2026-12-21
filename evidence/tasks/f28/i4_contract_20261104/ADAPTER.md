# f28 I4 · 适配层设计（模块3 生产者 → public 契约 → 模块0 消费者）

> 目标：**模块0 不再 import 模块3 内部实现**；模块3 仍是能力语义的唯一权威源；模块0 只依赖 `public/schema/capability/capability_semantics.schema.json` 的形状读取/校验投影。
> 本文件是**设计稿**；拟落位代码见 `draft/`，未写入 `modules/`。

---

## 一、数据流（单向、可复算）

```text
┌─────────────────────────────────────────────────────────────────────┐
│ 模块3_控制面闸门（权威源，零改动）                                   │
│   capability_semantics.py  ← SEMANTIC_VERSION / KEY_SOURCE / 12 项  │
│   capability_keys.py       ← CAPABILITIES / CREATIVE / TARGET_REQ   │
└───────────────────────────────┬─────────────────────────────────────┘
                                │ build_projection() + validate_semantics()
                                ▼
┌─────────────────────────────────────────────────────────────────────┐
│ 模块3 生产者（新增）                                                 │
│   capability_semantics_projection.py                                │
│   - build_projection(semantics_module=None) -> dict                 │
│   - write_projection(path) 原子写（tmp -> os.replace）              │
│   - check_projection(path) 漂移门禁（磁盘 == 权威，否则 Assertion） │
│   - CLI: python -m ... --out <path> [--check]                       │
└───────────────────────────────┬─────────────────────────────────────┘
                                │ 原子写
                                ▼
┌─────────────────────────────────────────────────────────────────────┐
│ 派生投影（不是第二真相源）                                           │
│   modules/模块3_控制面闸门/data/capability_semantics.projection.json │
│   形状 = public schema 1.0.0；内容 = 12 项 + semanticVersion 1.1.0  │
└───────────────────────────────┬─────────────────────────────────────┘
                                │ 只读文件（无 import）
                                ▼
┌─────────────────────────────────────────────────────────────────────┐
│ 模块0 消费者（新增）                                                 │
│   u0_capability_semantics_consumer.py                                │
│   - projection_path() / schema_path()（env 可覆盖）                 │
│   - load_projection() -> schema 校验 + 跨字段守卫，失败 fail-closed │
│   - get_projection() mtime 缓存 + 深拷贝（端点热路径不跑校验器）    │
│   - 零 `模块3` import                                               │
└───────────────────────────────┬─────────────────────────────────────┘
                                │ get_projection()
                                ▼
┌─────────────────────────────────────────────────────────────────────┐
│ u0_http_bridge.py（改消费方式，不改路由）                            │
│   capability_semantics_projection() -> _consumer.get_projection()   │
│   CAPABILITY_SEMANTICS = capability_semantics_projection()          │
│   GET /api/capability/semantics -> _handle_capability_semantics     │
└─────────────────────────────────────────────────────────────────────┘
```

---

## 二、生产者（模块3）

### 2.1 拟落位

`modules/模块3_控制面闸门/capability_semantics_projection.py`（草案 = `draft/producer_capability_semantics_projection.py`）。

### 2.2 契约

| 函数 | 语义 |
|---|---|
| `build_projection(semantics_module=None)` | 先 `validate_semantics()`（fail-closed），再按**受控顺序**序列化 12 项；返回 `schemaVersion/semanticVersion/keySource/count/capabilities` |
| `render_projection(payload)` | 稳定序列化（UTF-8 / 2 空格 / 保留生产者顺序 / 末尾换行） |
| `write_projection(path)` | 原子写（同目录 tmp + `os.replace`），避免半写 |
| `check_projection(path)` | 磁盘投影 != 当前权威 → `AssertionError`（CI/测试漂移门禁） |
| CLI `--out PATH` | 生成；`--check` 只校验不写 |

### 2.3 硬约束

- **不 import 模块0**；只读同模块 `capability_semantics` / `capability_keys`。
- **不复制**能力清单/幂等分类；`idempotency` / `requiresTarget` 直接取自 `CapabilitySemantic`。
- `semanticVersion` **不 hardcode**，取 `SEMANTIC_VERSION`（当前 `1.1.0`）；`keySource` 取 `KEY_SOURCE`。
- `schemaVersion` = 公共契约结构版本（当前 `1.0.0`）；与内容版本正交。
- 输出前强制 `validate_semantics()`：语义表与 `capability_keys` 不一致 → 拒绝生成（fail-closed）。

### 2.4 发布物落位（待人类裁：见 `SUBMISSION.md §六`）

- 推荐：`modules/模块3_控制面闸门/data/capability_semantics.projection.json`（模块3 自有 data，生成后随仓提交；**派生投影**，由 `--check` 漂移门禁保证新鲜）。
- 覆盖：`EUREKA_CAPABILITY_SEMANTICS_PATH`（模块0 侧读取路径）。
- 备选：中性 runtime 目录 / 启动时由 launcher 重新生成。推荐“提交 + 漂移门禁”，因为语义是静态的、可确定性复算，避免启动顺序耦合。

---

## 三、消费者（模块0）

### 3.1 拟落位

`modules/模块0_核适配层/u0_capability_semantics_consumer.py`（草案 = `draft/consumer_u0_capability_semantics.py`）。

### 3.2 契约

| 函数 | 语义 |
|---|---|
| `projection_path(path=None)` | 显式参数 > `EUREKA_CAPABILITY_SEMANTICS_PATH` > 生产者默认发布位置 |
| `schema_path(path=None)` | 显式参数 > `EUREKA_CAPABILITY_SEMANTICS_SCHEMA` > `public/schema/capability/capability_semantics.schema.json` |
| `load_schema()` | 读公共契约 JSON；缺失/损坏 → `CapabilitySemanticsContractError` |
| `validate_payload(payload, schema=None)` | draft-07 校验 + 跨字段守卫；失败带精确 pointer |
| `load_projection(path=None, schema_file=None)` | 读文件 + 校验；失败 fail-closed |
| `get_projection(...)` | mtime 缓存（projection + schema）+ 深拷贝；端点热路径不重复跑校验器 |
| `clear_cache()` | 测试/热重载 |

### 3.3 跨字段守卫（draft-07 无法表达的部分）

| 守卫 | 失败 pointer |
|---|---|
| `count == capabilities.length` | `/count` |
| `schemaVersion == SUPPORTED_SCHEMA_VERSION`（`1.0.0`） | `/schemaVersion` |
| capability id 唯一（不是靠 `uniqueItems`：同 id 不同文本也要拒） | `/capabilities/<i>/capability` |
| `idempotency ∈ 6 类`（防御性重复校验） | `/capabilities/<i>/idempotency` |
| `requiresTarget` 为 bool | `/capabilities/<i>/requiresTarget` |
| `eurekaSemantic` 非空白 | `/capabilities/<i>/eurekaSemantic` |

> 说明：`capability` 的**集合等值**（= 模块3 `CAPABILITIES`）不在消费者里写死；由**契约测试**对生产者机判（`items_match_all_capabilities` / `set_matches_capability_keys` / `order_matches_capability_keys`）。这样模块0 不复制第二套清单，单一真相源仍在模块3。

### 3.4 为什么消费者不 import jsonschema 到热路径

模块0 既有纪律：SSE / 工具热路径不得依赖 jsonschema（见 `test_u0_subagent_signal.py::test_d5_hot_path_does_not_run_schema_validator`）。本消费者：

- `jsonschema` 在 `_schema_errors()` 内**懒导入**；
- `get_projection()` 只在首次 / 文件 mtime 变化时校验一次并缓存；
- `GET /api/capability/semantics` 返回**深拷贝**，不在每请求重复校验。

---

## 四、桥层改动（拟）

### 4.1 `u0_http_bridge.py`

**删除**：

```python
# f28 C2（2026-11-04）：能力语义只读消费者。
from 模块3_控制面闸门 import capability_semantics as _cap_semantics
```

**替换为**：

```python
# f28 I4（2026-11-04）：只依赖 public 契约读取能力语义投影；不 import 模块3。
from 模块0_核适配层 import u0_capability_semantics_consumer as _cap_semantics_consumer
```

**`capability_semantics_projection()`** 改为委托：

```python
def capability_semantics_projection() -> dict:
    """只读投影：public 契约校验后的能力语义 → 桥面 JSON（纯函数）。"""
    return _cap_semantics_consumer.get_projection()
```

**`CAPABILITY_SEMANTICS = capability_semantics_projection()`** 保持不变（导入期快照；缺失/不合法 → `CapabilitySemanticsContractError`，桥拒绝启动——与 C2 现有 fail-closed 行为一致）。

**路由 / handler 零改动**：

```python
(re.compile(r"^/api/capability/semantics$"), "GET", "_handle_capability_semantics"),
...
def _handle_capability_semantics(self, _params: dict) -> None:
    self._send_success(capability_semantics_projection())
```

### 4.2 载荷变化

| 字段 | 现状 | 契约化后 | 兼容性 |
|---|---|---|---|
| `semanticVersion` | 1.1.0 | 1.1.0（不变） | 兼容 |
| `keySource` | 模块3 指针 | 不变 | 兼容 |
| `count` | 12 | 12 | 兼容 |
| `capabilities[12]` | 4 字段 | 4 字段（不变） | 兼容 |
| `schemaVersion` | **无** | **新增 `"1.0.0"`** | **additive（MINOR）**；忽略未知字段的消费者不受影响 |

> 已知消费者只有 C2 自测 / 观测面；渲染层不消费该端点。实施批须更新 `test_f28_capability_semantics_consumer.py` 的快照断言。

---

## 五、I4 闭合的机判方式（实施批）

### 5.1 静态断言

- `u0_http_bridge.py` 源码不含 `from 模块3_控制面闸门 import capability_semantics`；
- `u0_capability_semantics_consumer.py` 源码不含 `模块3` import；
- 消费者只 import `json/os/threading/jsonschema/copy`。

### 5.2 运行时断言（子进程，避免测试自身污染 `sys.modules`）

```python
# 伪代码：fresh interpreter
import 模块0_核适配层.u0_http_bridge as bridge
assert "模块3_控制面闸门.capability_semantics" not in sys.modules
assert bridge.CAPABILITY_SEMANTICS["count"] == 12
assert bridge.CAPABILITY_SEMANTICS["schemaVersion"] == "1.0.0"
```

> 注意：`u0_http_bridge` 仍可能经其他路径 import 模块3（`u7_mode_runtime` / `u0_governance_consumer` / `u0_capability_ledger`）。I4 本次只闭合**能力语义**这条路径；其余跨模块 import 见 `SUBMISSION.md §六` 待裁点 4，不冒充已闭合。

### 5.3 契约测试（本包已机判）

- 生产者写 → schema → 消费者读回一致（`consumer_roundtrip.json`）；
- 2 正例 + 12 schema 反例 + 2 消费者守卫反例；
- 4 条红先证（放宽 schema / 删 required / 降 minItems / 关守卫均能被检测）；
- 器械自检（schema / fixture / producer / consumer 实际读入 > 0）。

---

## 六、迁移顺序（实施批，不可颠倒）

| # | 动作 | 前置 | 失败回退 |
|---:|---|---|---|
| 1 | Geass 落 `public/schema/capability/capability_semantics.schema.json` + CHANGELOG | 人类批准 | 删除新文件 + 撤销 CHANGELOG |
| 2 | 模块3 新增生产者 + 生成 `data/capability_semantics.projection.json` + 生产者测试 | #1（消费者需要 schema；生产者本身不依赖 schema，但同批便于验证） | 删除生产者 + artifact；模块3 语义文件零改动 |
| 3 | 模块0 新增消费者 + 改桥消费方式 + 更新 C2 测试 | #1 #2（artifact 必须存在） | 恢复桥的 `from 模块3...` import；删除消费者 |
| 4 | 回归：桥路由 / C2 / C3 / C6 测试；子进程 I4 断言 | #3 | 回退 #3 |
| 5 | （可选）协同重启共享桥 8770 使生产面生效 | #4 + 协同窗口 | 重启回旧码 |

> **阻断点**：在 #1 未落、#2 artifact 未生成前，#3 不得开始——否则桥导入消费者会 fail-closed，整桥不可用。

---

## 七、备选方案与否决理由

| 方案 | 否决理由 |
|---|---|
| 保持直接 import（现状） | 违反 I4 / f28 红线 5；人类已裁 B |
| 依赖注入（composition root import 模块3 后注册 provider） | composition root 仍在模块0 侧，严格读法下仍是模块间 import；且需要改 launcher，收益不大于文件投影 |
| 模块3 起 HTTP sidecar 供模块0 拉取 | 模块3 是纯库、无服务生命周期；引入端口/进程/共享面，过重 |
| 模块0 复制 12 项语义表 | 直接制造第二真相源，违反 I5 |
| 把 12 项写死进 public schema 的 `enum` | 契约与内容耦合；能力增减要同时改 schema + 模块3。本包选择“schema 钉形态与规模（12）+ 测试钉集合等值”，见 `SUBMISSION.md §六` 待裁点 2 |

---

## 八、风险与缓解

| 风险 | 缓解 | 残余 |
|---|---|---|
| artifact 过期（模块3 改语义但未重生成） | `--check` 漂移门禁进测试/CI；`semanticVersion` 可观测 | 运行期若未跑门禁会短暂服务旧投影；语义静态、影响低 |
| artifact 缺失导致桥启动失败 | artifact 随仓提交；启动前 `--check`；env 覆盖路径 | 部署漏文件 → 整桥 fail-closed（与 C2 现有行为一致，不静默） |
| 路径耦合（模块0 知道模块3 的 data 路径） | 只用 data 路径，不 import 实现；env 可覆盖；路径写入 README/部署说明 | 仍是位置耦合，非实现耦合 |
| 消费者 schema 校验跑在热路径 | mtime 缓存 + 深拷贝；仅冷路径 `jsonschema` | 文件 mtime 变化时一次校验（低频） |
| I4 只闭合语义一条路径 | 明确登记其余 `模块0→模块3` import 为**待裁点 4**；不冒充全闭合 | 残余 import 仍在，需后续契约 |
| 共享桥 8770 未重启 | 实施批完成后走协同重启窗口；本 prep 叶不重启 | 生产面生效延迟 |
