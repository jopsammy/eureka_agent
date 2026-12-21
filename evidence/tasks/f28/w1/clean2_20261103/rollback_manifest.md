# f28 clean2 回退清单与演练口径（2026-11-04）

> **重要**：本清单**取代** `test_reports/f28/w1/clean_20261103/rollback_manifest.md` 与 `rollback_drill.py` 的回退结论。旧演练的 `routes_removed` 判定为**假绿**（见 §四）。本批**不宣称 C8 回退判据达成**。

## 一、drill 范围（实际做了什么）

| 层 | 动作 | 判定 |
|---|---|---|
| 模块0（clean2 增量） | 从 `pre/` 恢复 `u0_http_bridge.py` / `u0_session_capability_bridge.py` | byte-identical=true，且 `current != pre` |
| 模块0（特性禁用） | 从**当前**源码物理切除 f28 路由条目 + 能力 handler 块 + f28 import/注册 + `_build_capability_request` | 标记全消失 + `py_compile` OK |
| 渲染层 | 恢复 6 个 pre 快照（MessageMenubar / useMessageOperations / Topics / Tabs index / TopicsTab / SessionItem） | byte-identical=true；**但 MessageMenubar/Topics 的 pre == current（无 delta）** |
| i18n | 仅删除 `messageMenubar.eureka` 与 `chat.topics.eureka` | f28 key 消失 + 其它 key 保留 + JSON 合法 |
| RED | 伪造 pre == current，要求增量判定为 false | `fake_pre_equal_current_ok=false`（非恒真） |

- **drill verdict = true**（上述范围全通过）；**C8 回退判据 = 未达成**：未做「回退到 cherry/核原生能力（未融汇）」的全量演练，也未做回退后能力冒烟；渲染层 2/6 文件的 pre 快照本身已含 f28 内容（`pre==current`）。
- 复算：`python test_reports/f28/w1/clean2_20261103/rollback_drill2.py` → `rollback_drill.json`。

## 二、回退清单（f28 全量，供后续真演练）

### 模块0（f28 自有）
- `modules/模块0_核适配层/u0_http_bridge.py`（clean2 增量：路由表消费；历史 f28：能力路由块、`_forward_kernel`、compact 模型解析）
- `modules/模块0_核适配层/u0_session_capability_bridge.py`
- `modules/模块0_核适配层/u0_capability_ledger.py`
- `modules/模块0_核适配层/test_f28_route_coverage.py` / `test_f28_capability_ledger.py`
- **不删除** `u0_capability_exposure.py`（f26 产物，旧清单误列）

### 渲染层（H 组授权面）
- `MessageMenubar.tsx`（eureka 3 项菜单）
- `useMessageOperations.ts`（`callEurekaCapability` + fork 头 + metadata 投影）
- `Topics.tsx` / `Tabs/index.tsx` / `TopicsTab.tsx`（状态透传）
- `SessionItem.tsx`（agents 徽标）
- `hooks/useTopicState.ts`（新增，需删除）

### i18n（仅 f28 key）
- `i18n/locales/{zh-cn,en-us,zh-tw}.json` 的 `messageMenubar.eureka` 与 `chat.topics.eureka`；**不得删除整个 `messageMenubar` 命名空间**（他支线 key 共存）。

## 三、回退后的原生能力（预期）

- 核 `revert/unrevert/summarize/fork/title/delete/edit` 仍经 U0 桥既有路由可用（未融汇前核原生按钮/端点）；cherry 原生 chatbox 菜单（删除/编辑/导出/多选/分支/重生成）与话题栏保持现状。
- **未验证**：回退后 UI 功能冒烟（本批未执行）。

## 四、旧演练假绿更正

- 旧 `clean_20261103/rollback_drill.py` 用 `start = text.find("        # f28 WP2 能力端点")` 切割，生产实际注释为 `# f28 WP2：核能力端点`（含 `----` 与全角冒号）→ `start=-1`，未切割；随后 `routes_removed = "f28 WP2 能力端点" not in text` 因字符串本就不存在而恒真 → **无操作即通过**。
- 本批已删除该判定，改为标记存在性 + `py_compile` + 非自指 RED。
