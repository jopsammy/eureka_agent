# f28 WP2 · 桥层核能力路由适配（证据）

- **批次**：S5 W1 · W0-MODE · f28 WP2（先行）+ f26 WP3（后行，证据另见 `test_reports/f26/wp3_compaction/`）
- **时间**：2026-11-02（CST）
- **性质**：通道 A 单测 + 红先证两跑；**未启 dev、未连共享核 4096 / 桥 8770**
- **结论状态**：本叶交付（能力 id → 核路由形状 + 异常分型 + 暴露过滤 hook）**已闭合**；f28-C3 桥端点**实际接入**与渲染层接线**未闭合**

---

## 一、交付物与导出签名

### 1.1 `modules/模块0_核适配层/u0_session_capability_bridge.py`（新建）

| 导出 | 签名 / 形状 |
|---|---|
| `CAPABILITIES` | `tuple[str, ...]`，12 项（与 `模块3.capability_keys.CAPABILITIES` 逐项相等） |
| `CAPABILITY_ROUTES` | `dict[str, dict]`（`method` / `path` / `idempotent` / `reuse` / `note`） |
| `build_request` | `(capability, session_id, *, message_id=None, part_id=None, request_id=None, body=None, idempotency_key=None) -> dict`，返回 `{capability, method, path, idempotency_key, body}` |
| `map_error` | `(status_code: int \| None, body: Any) -> {category, retryable, status, message}` |
| `is_idempotent` | `(capability) -> bool` |
| `normalize_capability` | `(capability) -> str`（未知即抛 `UnknownCapabilityError`） |
| `register_key_deriver` / `get_key_deriver` / `reset_key_deriver` | 幂等键派生函数注入点（未注入且未显式传键 → `BridgeCapabilityError`） |
| `BridgeCapabilityError` / `UnknownCapabilityError` | 后者是前者子类（`ValueError` 语义），**不 import** `模块3` 生产实现 |

### 1.2 `modules/模块0_核适配层/u0_capability_exposure.py`（新建）

| 导出 | 签名 / 形状 |
|---|---|
| `COMPACTION_TOOL_NAMES` | `frozenset({"compact", "summarize"})` |
| `register_compaction_gate` / `get_compaction_gate` / `reset_gate` | 门控注入与重置（非 callable → `TypeError`） |
| `filter_exposed_tools` | `(tools, mode_name, gate=None) -> list`（保持原对象、原顺序，不去重/重排） |
| `is_tool_exposed` | `(tool, mode_name, gate=None) -> bool`（非压缩工具恒 True） |
| `last_gate_status` | `() -> "injected" \| "fail_closed" \| None` |

## 二、12 项能力路由表

| # | capability id | method | 核形状 path | 幂等 | 说明 |
|---|---|---|---|---|---|
| 1 | `revert` | POST | `/session/{session_id}/revert` | ✅ | message_id 进载荷/幂等键 |
| 2 | `unrevert` | POST | `/session/{session_id}/unrevert` | ✅ | 会话级恢复 |
| 3 | `compact` | POST | `/session/{session_id}/summarize` | ✅ | **显式映射**：对外 id=compact，核路由名=summarize |
| 4 | `fork` | POST | `/session/{session_id}/fork` | ✅ | 创造型（必须 request_id） |
| 5 | `title.update` | PATCH | `/session/{session_id}` | ✅ | 标题进 body，参与键派生 |
| 6 | `session.delete` | DELETE | `/session/{session_id}` | ✅ | 终态幂等 |
| 7 | `message.delete` | DELETE | `/session/{session_id}/message/{message_id}` | ✅ | — |
| 8 | `part.delete` | DELETE | `/session/{session_id}/message/{message_id}/part/{part_id}` | ✅ | — |
| 9 | `part.update` | PATCH | `/session/{session_id}/message/{message_id}/part/{part_id}` | ✅ | — |
| 10 | `regenerate` | POST | `/session/{session_id}/prompt` | ❌ | **reuse** 既有 prompt 通道；创造型 |
| 11 | `branch` | POST | `/session/{session_id}/fork` | ✅ | **reuse** fork 路由；capability id 保留 `branch`（UI 分支与核 fork 语义不同） |
| 12 | `export` | — | `None` | ❌ | 无核路由，本地能力；`build_request` 拒构造 |

- **compact→summarize 说明**：能力 id 与 f26 `self_compaction_gate` 词表统一为 `compact`；核端点为 `POST /session/:sessionID/summarize`（`opencode/.../groups/session.ts` `SessionPaths.summarize`）。本模块**不加** `/api` 前缀——对外 `/api/session/...` 由 `u0_http_bridge` 统一前缀（避免双前缀漂移）。
- **幂等键同源**：本模块不拼串；测试注入 `模块3.capability_keys.idempotency_key` 并逐项比对派生结果；显式传键且已注入派生函数时执行同源校验（不一致即 `BridgeCapabilityError`）。

## 三、测试命令与真实结果

```
cd D:\eureka_agent
python -m pytest modules/模块0_核适配层/test_u0_session_capability_bridge.py modules/模块0_核适配层/test_u0_capability_exposure.py -q
```

| 跑次 | 命令 | 计数 | 退出码 | 证据 |
|---|---|---|---|---|
| 绿（正向，两文件全量） | 上述命令 | **27 passed, 2 skipped, 35 subtests passed** | **0** | `pytest.txt` |
| 红（f28 反事实） | `F28_RED_FIRST=1` + `-k red_first -vv` | **1 failed, 17 deselected** | **1** | `red_first.txt` |
| 红（f26 反事实） | `F26_RED_FIRST=1` + `-k red_first -vv` | **1 failed, 10 deselected** | **1** | `f26/wp3_compaction/red_first_hook.txt` |

**模块0 回归**（单次 239.81s，≤5min）：

```
python -m pytest modules/模块0_核适配层 -q
```

| 结果 | 计数 | 退出码 | 证据 |
|---|---|---|---|
| **既有红（与本叶写面无关）** | **1 failed, 931 passed, 5 skipped, 89 subtests passed** | 1 | `regression_module0.txt` |

- 唯一失败 = `test_f36_w5a_gaps.py::test_A10f_resolve_shared_kernel_port_static_no_runtime_ports`，断言对象为 cherry TS 文件 `resolveSharedKernelPort` 源码文本；本叶未改 cherry/TS，判定 **既有红**（非本叶引入），按三值口径记「既有红/当前不可判定」，**未伪绿**。

## 四、判据逐条

| # | 判据 | 断言实现 | 结果 |
|---|---|---|---|
| B1 | 12 能力路由全覆盖（无漏无余） | 集合 = `capability_keys.CAPABILITIES`（逐项元组相等 + 长度 12） | 绿 |
| B2 | compact→summarize 显式映射 | 路由 path / `build_request` path / capability id 保留 | 绿 |
| B3 | path 占位替换（session/message/part） | part.update、message.delete、title.update 三条 | 绿 |
| B4 | 幂等键注入（派生结果与机制层一致） | 5 类能力与 `capability_keys.idempotency_key` 逐项等值 | 绿 |
| B5 | 未注入派生函数 → 抛错 | `BridgeCapabilityError` | 绿 |
| B6 | 显式传键：无派生函数可用；有派生函数则同源校验 | 匹配通过 / 不一致抛错 | 绿 |
| B7 | `map_error` 五类（404/400/422/409/5xx/None） | category + retryable + status + message | 绿 |
| B8 | `is_idempotent` | 仅 `regenerate`/`export` 为 False | 绿 |
| B9 | `export` 无核路由 | route path=None + `build_request` 抛错 | 绿 |
| B10 | `branch` 复用 fork 路由且保留 id | path 相等 + `reuse="fork"` + capability=`branch` | 绿 |
| E1 | 门控 False → 仅移除 compact/summarize，顺序不变 | 字符串 + dict 两形态 | 绿 |
| E2 | 门控 True → 全保留原顺序 | 同上 | 绿 |
| E3 | 无门控 → fail-closed（可观测） | `last_gate_status()=="fail_closed"` | 绿 |
| E4 | 门控抛错 → fail-closed 且不吞其它工具 | `RuntimeError` 场景 | 绿 |
| E5 | `is_tool_exposed` / dict `name` / `id` 识别 | — | 绿 |

## 五、红先证（两跑制 · 判据非恒真）

- **f28 反事实**：`test_red_first_compact_path_is_compact` 故意断言 compact 的 path 为 `/session/sid/compact`；实测 `AssertionError: '/session/sid/summarize' != '/session/sid/compact'`（`red_first.txt`，退出码 1）。正向同名判据（summarize）绿跑通过。
- **f26 反事实**：`test_red_first_gate_false_keeps_compact` 故意断言门控 False 时 `compact` 仍保留；实测 `AssertionError: 'compact' not found in ['read', 'bash']`（`red_first_hook.txt`，退出码 1）。正向同名判据（移除）绿跑通过。
- **两跑同时成立 ⇒ 判据具区分力、非恒真。**
- 复算：
  - `$env:F28_RED_FIRST="1"; python -m pytest modules/模块0_核适配层/test_u0_session_capability_bridge.py -q -k red_first -vv`
  - `$env:F26_RED_FIRST="1"; python -m pytest modules/模块0_核适配层/test_u0_capability_exposure.py -q -k red_first -vv`

## 六、器械自检（观测动作发生性）

| 自检项 | 证据 | 成立 |
|---|---|---|
| 测试确实被收集 | 绿跑 `27 passed, 2 skipped`；红跑 `18/11 collected` | ✅ |
| 红侧失败类型 = `AssertionError`（非导入/语法错误） | 两份红跑原文含 `E AssertionError` | ✅ |
| 判据非恒真 | 红绿两跑同案不同结论 | ✅ |
| 顺序/类型保真非假绿 | dict 工具断言对象身份（`assertIs`） | ✅ |
| 能力清单非手抄漂移 | 与 `capability_keys.CAPABILITIES` 代码级集合/元组相等 | ✅ |
| 未触碰共享面 | 未启 dev、未连 4096/8770、未改既有模块0 文件 | ✅ |

## 七、未闭合项

1. **桥端点未接入 `u0_http_bridge` 实际路由**：本叶只交付请求描述层（能力 id → 核形状）与异常分型；把 `_ROUTES` / `do_PATCH` / handler 装配进桥需 f28 WP2 **收口授权**（`u0_http_bridge.py` 零改动）。
2. **桥层幂等账本未实现**：设计基线为「机制层纯函数派生键 + 桥层持久化去重账本」；账本落点/契约待 WP0 收口裁决（不得自行裁决）。
3. **渲染层未接**：chatbox 菜单 / 会话栏（f28 WP3/WP4）未接线；compact 暴露过滤 hook 也尚未被桥或渲染层调用。
4. **f26 WP1 门控未接线**：`register_compaction_gate` 需由 `模块7.self_compaction_gate` 注入；当前仅以测试门控验证语义。
5. **既有红**：`test_f36_w5a_gaps.py::test_A10f_*`（cherry TS 源码断言）非本叶引入，按「既有红/当前不可判定」登记。

## 八、禁区未触碰声明

未触碰：`u0_http_bridge.py`、`u0_kernel_adapter.py` 及模块0 其余既有文件（**零改动**）、`public/**`、`modules/模块3/**`（仅测试只读 import `capability_keys`）、`modules/模块7/**`、cherry、opencode、`.trae/**`、`.eureka/**`。未启 dev 实例，未连共享核 4096 / 桥 8770。


---

## 2026-11-04 ??????

- ? SUMMARY ? 2026-11-01 ????????f28-C3 ????????????????????compact ? 200?**????????**?
  - compact??????? 28770?? ??? 4096?? body ? **200 true**?`test_reports/f28/w1/clean_20261103/channel_b_live.json`??
  - ???`modules/??0_????/u0_capability_ledger.py`???????? = `??3.capability_keys`?
  - fork ???? key ?? ? ?? child???? child??????
- **C3 ??????**??? handler ???? `u0_session_capability_bridge` ? 12 ??????????? compact/??/???????
