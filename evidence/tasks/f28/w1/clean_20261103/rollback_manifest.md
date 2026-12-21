# f28 回退清单（L1 功能禁用 / L2 全量删除）

> 生成：2026-11-04（f28 做干净批）。**回退锚点 = cherry/核原生能力（未融汇）**。
> 本清单补齐 rev.2 指出的缺口：渲染层 7 文件 + i18n 3 文件 + 模块层。
> 演练：`rollback_drill.py` → `rollback_drill.json`（沙箱副本，**未动生产树**）。

## 一、f28 写面清单

### 1.1 模块层（f28 自有模块）

| 文件 | 类型 | 回退动作 | 证据/备注 |
|---|---|---|---|
| `modules/模块0_核适配层/u0_session_capability_bridge.py` | 新增 | L2 删除；L1 可保留但无路由消费者 | `test_reports/f28/wp2_bridge/` |
| `modules/模块0_核适配层/u0_capability_exposure.py` | 新增 | L2 删除；f26 门控语义仍在模块7 | `test_reports/f28/wp2_bridge/` |
| `modules/模块0_核适配层/u0_capability_ledger.py` | 本轮新增 | L2 删除；L1 移除桥 import 即可 | 本轮证据 |
| `modules/模块0_核适配层/u0_http_bridge.py` | 修改（f28 routes + 本轮 compact/fork） | **L1 移除 `# f28 WP2 能力端点` 路由块 + `u0_capability_ledger` import**（沙箱演练通过，py_compile OK） | `diff.patch` |
| `modules/模块3_控制面闸门/capability_keys.py` | 新增 | L2 删除；桥层账本随之不可用（fail-closed） | `test_reports/f28/wp1_mechanism/` |
| `modules/模块0_核适配层/test_u0_session_capability_bridge.py` 等 4 个 f28 测试 | 新增 | L2 删除 | — |
| `modules/模块0_核适配层/test_f28_capability_ledger.py` | 本轮新增 | L2 删除 | 本轮证据 |

### 1.2 渲染层（H 组 7 文件）

| 文件 | pre 副本 | 回退动作 |
|---|---|---|
| `cherry-studio-v1.9/src/renderer/src/pages/home/Messages/MessageMenubar.tsx` | `test_reports/f28/w1/ui_fix_20261103/pre/MessageMenubar.tsx` | 覆盖还原 |
| `cherry-studio-v1.9/src/renderer/src/hooks/useMessageOperations.ts` | `test_reports/f28/w1/ui_fix_20261103/pre/useMessageOperations.ts` | 覆盖还原 |
| `cherry-studio-v1.9/src/renderer/src/pages/home/Tabs/components/Topics.tsx` | `test_reports/f28/w1/c5_wire_20261103/pre/Topics.tsx` | 覆盖还原 |
| `cherry-studio-v1.9/src/renderer/src/pages/home/Tabs/index.tsx` | `test_reports/f28/w1/c5_wire_20261103/pre/index.tsx` | 覆盖还原 |
| `cherry-studio-v1.9/src/renderer/src/pages/home/Tabs/TopicsTab.tsx` | `test_reports/f28/w1/c5_wire_20261103/pre/TopicsTab.tsx` | 覆盖还原 |
| `cherry-studio-v1.9/src/renderer/src/pages/agents/components/SessionItem.tsx` | `test_reports/f28/w1/c5_agents_20261103/pre/SessionItem.tsx` | 覆盖还原 |
| `cherry-studio-v1.9/src/renderer/src/hooks/useTopicState.ts` | 新增（无 pre） | 删除 |

### 1.3 i18n（3 文件）

| 文件 | 回退动作 |
|---|---|
| `.../i18n/locales/zh-cn.json` | 删除 `messageMenubar.eureka` 与 `chat.topics.eureka`；保留他支线 key |
| `.../i18n/locales/en-us.json` | 同上 |
| `.../i18n/locales/zh-tw.json` | 同上 |

> 注意：`message.subagent` 键序红属他车道（非 f28），回退时不处理；见 `i18n_order_compare.txt`。

## 二、回退等级

- **L1 功能禁用（推荐，可逆）**：移除桥层 f28 路由块 + 渲染层 7 文件还原 + 删除 i18n f28 key + 删除 `useTopicState.ts`。原生 cherry chatbox/会话栏与核原生能力不受影响。
- **L2 全量删除**：在 L1 基础上删除模块层 f28 新文件与 f28 测试文件。

## 三、演练结果（沙箱副本）

`rollback_drill.json`：

- 渲染层 6 个有 pre 的文件：**逐文件 SHA256 与 pre 完全一致**（`match=true`）。
- `useTopicState.ts`：标记删除。
- i18n 3 文件：`messageMenubar` / `chat.topics.eureka` 移除后 **JSON 合法**、f28 key 不存在。
- `u0_http_bridge.py`：移除 f28 路由块与 ledger import 后 **py_compile OK**，路由块不存在。
- `verdict=true`。

## 四、残余（不得假闭合）

1. **部分文件无 pre-f28 基线**：`useMessageOperations.ts` 的 pre 快照为 11-03 最新前态（已含 f28 早期增项），`MessageMenubar.tsx` pre 为 11-03 ui_fix 前态；**不是 f28 立项前基线**。完整 pre-f28 需从更早历史恢复，当前无证据。
2. **i18n 无 pre-f28 基线**：回退采用「删除 f28 key」而非字节还原；演练证明删除后 JSON 合法，但未做全量 i18n:check（他车道 `message.subagent` 仍红）。
3. 演练为**沙箱文件级**，未在生产树执行；未起 dev 验证回退态 UI。
