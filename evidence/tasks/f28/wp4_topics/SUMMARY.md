# f28 WP4 · 会话栏回滚/分叉态呈现（纯呈现层）

- **执行叶**：f28 WP4（cherry 渲染层）
- **时间**：2026-11-02（CST）
- **授权**：AGENTS §4.2.1 H 组（2026-11-02 批#3）
- **性质**：纯呈现层改动；**不改数据链**；**不接命名链**（f29）；无 live
- **结论状态**：**已闭合（离线 / 通道 A 静态层）**；live 观感与行为链未验（按指令不启 dev、不连 CDP）

---

## 一、文件清单

| 文件 | 动作 | 说明 |
|---|---|---|
| `cherry-studio-v1.9/src/renderer/src/pages/home/Tabs/components/Topics.tsx` | 改 | 新增可选 `getSessionState` + 回滚/分叉徽标呈现 |
| `cherry-studio-v1.9/src/renderer/src/i18n/locales/zh-cn.json` | 改（仅追加） | `chat.topics.eureka.{revertState,forkState}` |
| `cherry-studio-v1.9/src/renderer/src/i18n/locales/en-us.json` | 改（仅追加） | 同上 |
| `cherry-studio-v1.9/src/renderer/src/i18n/locales/zh-tw.json` | 改（仅追加） | 同上 |
| `cherry-studio-v1.9/src/renderer/src/pages/home/Tabs/components/__tests__/topics.f28.test.ts` | 新增 | 源码静态断言（6 用例） |
| `test_reports/f28/wp4_topics/**` | 新增 | 测试/红先证/自检证据 |

---

## 二、判据逐条

| # | 判据 | 结果 | 证据 |
|---|---|---|---|
| 1 | `Topics.tsx` 存在呈现锚 `data-eureka-topic-state`，映射 `revert` / `fork` | **通过** | 源码命中 3 次（1 处渲染属性 + 2 处样式选择器）；测试用例 1 |
| 2 | 接受可选 `getSessionState?: (topic) => 'revert' \| 'fork' \| null`，默认 null | **通过** | `Topics.tsx:72` / `:82` 回退 `?? null`；测试用例 2 |
| 3 | 优先读取话题既有字段（`revert` / `forkedFrom` / `parentSessionId`），字段不存在才回退 prop | **通过** | `resolveTopicSessionState`（`Topics.tsx:75-83`）；读类型确认 `Topic` 当前**不含**这些字段 |
| 4 | i18n 引用 `chat.topics.eureka.revertState` / `.forkState` | **通过** | 源码各命中 1 次；测试用例 3 |
| 5 | 三语 key 集一致（均 = `forkState` / `revertState`，值非空） | **通过** | 三语 JSON 解析后各 2 key；测试用例 4 |
| 6 | `useTopic.ts` 零改动 / 无新增 eureka 命名逻辑 | **通过** | `useTopic.ts` 内 `eureka` 匹配数 = 0；测试用例 5 |
| 7 | `Topics.tsx` 对 `useTopic` 的既有导入面未扩张 | **通过** | 仍为 `finishTopicRenaming, startTopicRenaming, TopicManager`，导入声明 1 处；测试用例 6 |
| 8 | 既有行为零回归（重命名/导出/自动重命名/固定/清除/删除） | **通过（静态）** | 仅插入徽标与可选 prop，未改任何 handler / 数据链；既有 `topicKnowledge` 回归 4/4 通过 |
| 9 | 三语删除/改他支线 key | **未发生** | 仅在 `chat.topics` 内新增 `eureka` 子段（排序位于 `edit` 与 `export` 之间） |

---

## 三、呈现锚与 i18n key

- **呈现锚**：`data-eureka-topic-state="revert" | "fork"`（仅在状态非空时渲染）。
- **i18n 路径**：`chat.topics.eureka.revertState` / `chat.topics.eureka.forkState`
  - 说明：locale 文件无顶层 `topics` 对象，`topics` 区段即 `chat.topics`（与既有 `chat.topics.*` 同源），故实际路径为 `chat.topics.eureka.*`；只新增 `eureka` 子段，未触碰 `eureka.*` / `messageMenubar.*` / 他支线 key。
- **数据来源顺序**：话题自带 `revert` / `forkedFrom` / `parentSessionId`（当前类型未声明，按可选字段防御式读取）→ 否则 `getSessionState` prop → 否则 `null`。

---

## 四、测试命令 / 真实计数 / 退出码

| 项 | 命令（经 Python subprocess） | 真实计数 | 退出码 |
|---|---|---|---|
| 新测试 | `python run_pnpm.py vitest run --project renderer src/renderer/src/pages/home/Tabs/components/__tests__/topics.f28.test.ts` | Test Files **1 passed**；Tests **6 passed**；2.74s | **0** |
| 既有 Topics 相关测试 | `python run_pnpm.py vitest run --project renderer src/renderer/src/utils/__tests__/topicKnowledge.test.ts` | Test Files **1 passed**；Tests **4 passed**；10.53s | **0** |
| 类型检查（web） | `python run_pnpm.py typecheck:web` | 5 errors，**均在本次写面之外** | **2** |
| i18n 检查 | `python run_pnpm.py i18n:check` | 排序红，**均在本次写面之外** | **1** |

> `typecheck:web` 5 条错误：`useMessageOperations.ts`（3，f28 WP3 车道）/ `R2C1DetailSafe.r2c1.test.tsx`（2，既有）。**`Topics.tsx` 与新增测试无任何 typecheck 错误**（证据：`test_reports/f28/wp4_topics/typecheck_web.txt`）。
>
> `i18n:check` 红点为**已存在/他车道未排序**：`message.subagent`（既有）与 `messageMenubar.eureka`（WP3 车道）；`chat.topics.eureka` 自身排序正确（`edit` < `eureka` < `export`）。按禁区约束**未修改**他支线文件（证据：`i18n_check.txt`）。

---

## 五、红先证（两跑）

- **RED（实现前）**：先落测试、后写实现；同一命令运行 → **EXIT_CODE = 1**。可见 FAIL 用例含「Topics.tsx 引用 chat.topics.eureka 两个 i18n key」「三语 key 集一致」（编号 [3/4]、[4/4]），呈现锚/接口断言同属未实现态。完整计数行被 `run_pnpm.py` 的末 50 行截断（工具限制，非判据问题）。
- **GREEN（实现后）**：同一命令 → **EXIT_CODE = 0**，`Test Files 1 passed / Tests 6 passed`。
- **证据路径**：`test_reports/f28/wp4_topics/red_first.txt`（RED 段 + 分隔符 + GREEN 段）；GREEN 单独副本 `green_run.txt` / `pytest.txt`。

---

## 六、器械自检（观测动作发生性）

| 观测类型 | 自检项 | 实测 | 结论 |
|---|---|---|---|
| 静态读源 | `Topics.tsx` raw 读取成功且长度 > 0 | 30,860 chars | 观测成立 |
| DOM/锚点类（静态等价） | 目标 anchor 命中数 > 0 | `data-eureka-topic-state` = 3 | 观测成立（非 0 命中假红） |
| 静态读源 | `useTopic.ts` raw 读取成功 | 8,099 chars；`eureka` 匹配 0 | 观测成立（非空文件上的 0 命中，判据有区分力） |
| 配置类 | 三语 JSON 可解析且目标对象存在 | 3/3 解析成功；各 `eureka` 2 key | 观测成立 |
| 判据区分力 | 红先证两跑 | RED exit 1 → GREEN exit 0（6/6） | 判据非恒真 |

---

## 七、未闭合项

1. **数据源未就绪（接口已备、未接线）**：当前 `Topic` 类型无 `revert` / `forkedFrom` / `parentSessionId` 字段；呈现层 `getSessionState` 可选接口与内置字段防御读取均已实现，但**没有任何调用方注入状态**。→ 徽标当前默认不显示；接入需 f28 机制/桥链或后续会话数据补字段。
2. **命名链归 f29**：`useTopic.ts` 零改动，`topics.*` 命名 key 与 f29 不冲突（只加 `chat.topics.eureka.` 子段）。
3. **无 live（通道 B 缺省）**：按指令未启 dev、未连 CDP、未碰共享核/桥 → 徽标视觉与真实会话行为链未做机械活测；本轮仅通道 A 静态层闭合。
4. **全局 i18n:check 红为他车道/既有排序问题**：`messageMenubar.eureka`（WP3）与 `message.subagent`（既有）未排序；修正需其归属方处理，本叶禁改。

---

## 八、禁区未触碰声明

- **`useTopic.ts` 零写入**（未调用任何写工具；eureka 匹配 0）。
- 未写：`MessageMenubar.tsx`、`useMessageOperations.ts`、`config/agent.ts`、`public/**`、`modules/**`、cherry 主进程 / preload、alias 三文件、`.trae/**`、`.eureka/**`。
- i18n 仅在 `chat.topics` 内新增 `eureka` 子段；未删改 `eureka.*` / `messageMenubar.*` / 他支线 key。
- 未启 dev、未连 CDP、未触碰共享核/桥。
