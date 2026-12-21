# f28 C4/C5 · 全量补干净叶（2026-11-04，offset 32）

> **性质**：S5 W1 f28「全量补干净」批 **C4/C5 叶**产出。批次档 = `.trae/documents/20261104_模块0_f28全量补干净.md`（L-C45）。
> **边界**：只写 §4.2.1 H 组列名文件（实际改写 2 个：`hooks/useTopicState.ts`、`hooks/useMessageOperations.ts`）；新增/更新 f28 自有测试资产；未写 `public/`、`opencode/`、`modules/`、`useTopic.ts`、`Sessions.tsx`、`AgentNavbar`、未列名 cherry 文件；未 git；未重启共享核 4096 / 桥 8770 / 人类 Cherry 23333；dev 仅 offset 32；按 PID 精确清理；未调用 question。
> **不自宣 f28 闭合、不代人类签收。**

> **S1 · 授权原文（人类 2026-11-04 任务指令，非执行者自裁）**：「C4 按 rev.2 口径**收窄并机判**」；本批 C4 范围为 **eureka 新增融汇项 = revert / compact / fork 接桥 + 原生项零回归**，「会话标题」= 不适用（归 f29）。**原 spec 更宽口径（把原生项也接桥）已显式不在本批范围**，留作后续授权范围。
>
> **S6 · 两跑制契约**：`check_c4.py` / `check_item_sets.py` 的 `--red` 为 **expected-fail** 模式——反事实断言失败时输出 `VERDICT = FAIL` 且 **退出码 rc=1**；GREEN 输出 `VERDICT = PASS` 且 **rc=0**。`collect_red_green.py` 对两侧 rc 做显式断言。

## 一、三值判定

| 判据 | 三值 | 证据 | 说明 |
|---|---|---|---|
| **C4** 渲染层 chatbox 融汇（**rev.2 收窄口径**） | **已闭合（rev.2 收窄，授权留痕）** | `c4_narrowed.json`（GREEN 4/4，rc=0）+ `red_first.txt`（RED 2 反事实，rc=1） | 新增项集合 = `{revert, compact, fork}`；原生 9 项零回归；每项接线到桥端点（`capabilityPath` 覆盖）；「会话标题」= 不适用（归 f29）；授权见文首 S1 |
| **C5-1** 项集合 ↔ **冻结矩阵**逐项一致 | **已闭合（冻结矩阵）** | `item_sets.json`（GREEN 4/4，rc=0；`matrix_source=wp0_design/capability_matrix_frozen.md`）+ `red_first.txt`（遗漏/多余两反事实，rc=1） | 冻结 C5 表 9 行 / in 5 / out(native) 4（含 `f28_wiring`）；in 项存在且接线、out(native) 原生存在且不接桥、矩阵外 UI 项全部有 out 分类 |
| **C5-2** reload 后 `[data-eureka-topic-state]` 持久化 | **未闭合（实现 + 单测达成；真机 MDLT = BLOCKED）** | `diff.patch` + `pytest_or_vitest.txt`（4 文件 40 tests 绿；RED 1 failed）+ `mdlt_live.json`（BLOCKED） | localStorage **UI 投影缓存**已落地并单测覆盖；真机四值 = **BLOCKED**（free < 6144MB 硬门），未执行 revert/reload，不报假绿 |
| **C5-3** 与 f29 命名链对账（只读） | **已闭合** | `f29_reconcile.md` + `post_manifest.json` | `useTopic.ts` SHA256 前后一致（`D940EF5C…`）；字段/区段/导入面三重隔离，无撞面 |
| **C5 整体** | **未闭合** | 上述 | 2/3 子项达成；C5-2 真机证据因资源门 BLOCKED，不得冒充闭合 |

## 二、C4 收窄口径机判（`check_c4.py`）

| 断言 | GREEN | RED（反事实） |
|---|---|---|
| C4-1 `data-eureka-capability` 锚集合 = `{revert, compact, fork}` | PASS | RED-1 期望多 `unrevert` → FAIL ✅ |
| C4-2 原生项零回归（edit/delete/export/multiselect/branch/regenerate/translate/copy/save） | PASS | RED-2 期望 translate 缺失 → FAIL ✅ |
| C4-3 每新增项接线桥端点（`eurekaActions.*` + `capabilityPath` 覆盖；compact→summarize） | PASS | — |
| C4-4 新增项独立于既有 scope allow-list | PASS | — |

**授权（S1）**：C4 的收窄范围来自**人类 2026-11-04 任务指令**「C4 按 rev.2 口径收窄并机判」，不是执行者自裁；原 spec 的宽口径（原生项也接桥）**显式不在本批范围**。

**红先证（S6）**：RED 两反事实均 `VERDICT = FAIL` 且 **rc=1**；GREEN 4/4 `VERDICT = PASS` 且 **rc=0**（见 `red_first.txt` / `pytest_or_vitest.txt`）。

## 三、C5-1 项集合机判（`check_item_sets.py`）

- **矩阵唯一真相源**：`test_reports/f28/wp0_design/capability_matrix_frozen.md` §四-2（**冻结矩阵**，含 `f28_wiring`）。`test_reports/f28/w0/f28_w0_capability_matrix.md` **仅为历史输入**，不再作为 C5-1 判据源；两者冲突时以冻结矩阵为准。
- 冻结表计数（机判）：**9 行 / `in` 5 / `out(native)` 4**；能力 id 唯一、wiring ∈ {`in`, `out(native)`}。
- `in`（必须存在且接线；**接线类型按冻结矩阵落点**）：`title.update/rename`（f29 命名链路径，f28 只透传/不改写）、`export/export`（矩阵归口，cherry 原生，无桥）、`session.delete/delete`（cherry 原生删除路径）、`revert.state` + `fork.state`（**f28 新增呈现接线**：`data-eureka-topic-state` 双面锚 + `useTopicState → getSessionState → Topics/SessionItem` 链路）。
- `out(native)`（必须原生存在、不接桥）：`title.autorename/auto-rename`、`topic.pin/pin`、`topic.clear/clear-messages`、`topic.prompt.edit/topic-prompt`；Topics 整体无 `useEurekaCapabilityActions` / `callEurekaCapability` / `capabilityPath`。
- 矩阵外 UI 根级项：`copy / move / notes / save / topic-position`，全部落在冻结矩阵 §四 out 分类 → `unclassified = []`（无多余）。
- 断言：H1-1 矩阵结构 / H1-2 in 存在且接线 / H1-3 out(native) 原生且不接桥 / H1-4 无未分类多余。
- RED（S6）：模拟遗漏 `rename`（H1-2 FAIL）+ 注入 `ghost-item`（H1-4 FAIL）→ `VERDICT = FAIL` 且 **rc=1**（区分力成立）。

## 四、C5-2 reload 持久化实现

### 4.1 改动（仅 H 组列名文件）

| 文件 | 改动 | pre SHA256 → post SHA256 |
|---|---|---|
| `hooks/useTopicState.ts` | 新增 `EUREKA_TOPIC_STATE_STORAGE_PREFIX` / `topicStateStorageKey` / `readPersistedTopicState` / `writePersistedTopicState` / `clearPersistedTopicState`；`selectTopicSessionState` 在 topic 字段与 messages metadata 均未命中时回落缓存 | `65A8C7EB…` → `68DCD090…` |
| `hooks/useMessageOperations.ts` | `writeTopicStateMarker(topicId, messageId, state)` 同步写 localStorage；`clearTopicStateMarkers(topicId)` 同步清；revert/fork/unrevert 接线传 topicId；导出两函数供单测 | `D86474AB…` → `28D1832D…` |

- **口径**：localStorage 是 **UI 投影缓存**，不是第二套能力实现（I5 不破）。服务端权威仍是核/session；缓存仅在 reload 后 messages store 未回填时兜底恢复徽标。
- 键：`eureka:topic-state:<topicId>`，值仅 `revert|fork`；非法值读取为 `null`。
- 回滚：`pre/` 覆盖 + 删除新增函数即可；`diff.patch` 为逐字节差异。

### 4.2 单测（含红先证）

- 文件：`hooks/__tests__/useMessageOperations.f28.test.ts`（15 → 16 tests）、`hooks/__tests__/useTopicState.f28.test.ts`（12 tests）。
- 覆盖：写标记→localStorage 同步→**清空 messages store 后 selector 仍返回 revert/fork**；unrevert→store+缓存双清；topic id 隔离；非法值拒绝。
- GREEN：4 个 f28 测试文件 **40 passed / 0 failed**（`pytest_or_vitest.txt`）。
- RED：`F28_C5_PERSIST_RED=1` → `AssertionError: expected 'revert' to be null`，1 failed（`red_first.txt`），判据非恒真。
- **环境说明（如实登记）**：按 AGENTS §4.8 首选 `renderer-browser`，但其 include 列表位于 A 组 token 文件 `vitest.config.ts`（本叶不可写）；本组测试为**纯函数/选择器**（无 React 组件渲染），沿用 f28 既有先例 `--project renderer`（jsdom）并经 Python `run_pnpm.py` 调 `node.exe` 执行。jsdom React 双实例失效模式不作用于纯函数测试。

### 4.3 真机 MDLT v2（四值 = BLOCKED）

- 实例：offset **32**（vite 5205 / cdp 9365 / api 23365），登记与释放见 `OFFSET_REGISTRY.md`。
- 前置门（`preflight.json`）：端口三源一致 ✅、agent API `/health`+`/v1/agents` 200 ✅、eureka `madokaEnabled=true`（真实 UI 开关）✅、路由 `#/agents` ✅、provider/model/apiKey ✅、输入口 ✅、**资源 ❌（free 3468MB < 6144MB 硬门）**。
- 判定：**`BLOCKED(resource)`**；未执行 revert / reload / unrevert，**不报假红/假绿**。240s 窗口轮询（12 采样）未出现 ≥6144MB 窗口（见 `mdlt_live.json.steps[1]`；该轮询为本叶首次执行记录，T3 整改轮**未重跑**）。
- **T3 整改轮资源复检（单次，不启 dev）**：`2026-11-04T…` free = **4828MB < 6144MB** → 维持 `BLOCKED`，**未启动 dev**；采样追加于 `mdlt_live.json.resource_recheck`（MDLT v2 单案 ≤120s，未做长轮询）。
- 器械自检（观测动作确实发生）：CDP 连接 OK、页面 URL `http://127.0.0.1:5205/#/agents`、madoka switch 锚命中、端口 owner=29676、preflight evaluate 成功。
- 因此 C5-2 **真机持久化未验证**；实现与单测结论不等价于真机绿。

## 五、C5-3 f29 对账（只读）

详见 `f29_reconcile.md`。要点：`useTopic.ts` 零改动（SHA256 一致）；f28 状态键（`metadata.eurekaTopicState` + localStorage）与 f29 命名键（`topic.name` / `isRenaming`) 完全不同；`Topics.tsx` 共享文件内菜单定义区段（f29）与徽标渲染区段（f28）不重叠；导入面未扩张。

## 六、证据索引

| 文件 | 内容 |
|---|---|
| `c4_narrowed.json` / `c4_narrowed_red.json` | C4 收窄机判 GREEN / RED |
| `check_c4.py` | C4 机判脚本（`--red` 红先证） |
| `item_sets.json` / `item_sets_red.json` | C5-1 项集合 GREEN / RED（`matrix_source=wp0_design/capability_matrix_frozen.md`） |
| `check_item_sets.py` | C5-1 机判脚本（运行时解析冻结矩阵 §四-2） |
| `red_first.txt` | C4/C5/持久化单测三处红先证 |
| `pytest_or_vitest.txt` | C4/C5 GREEN + 4 个 f28 测试文件 40 passed |
| `mdlt_live.json` | 真机四值（BLOCKED）+ 前置门/器械自检/资源采样 |
| `preflight.json` / `selfcheck_preflight.json` | 前置门原始证据 |
| `pre/` + `diff.patch` + `post_manifest.json` | 8 文件改前字节备份 / 差异 / 前后哈希 |
| `f29_reconcile.md` | f29 命名链只读对账 |
| `cleanup.json` | dev-32 精确清理（PASS；共享面 owner 不变） |
| `OFFSET_REGISTRY.md` | offset 32 领用/释放登记（`test_reports/instances/`） |

## 七、复算命令

```powershell
python test_reports/f28/w1/c45_20261104/check_c4.py            # GREEN, VERDICT=PASS, rc=0
python test_reports/f28/w1/c45_20261104/check_c4.py --red      # expected-fail, VERDICT=FAIL, rc=1
python test_reports/f28/w1/c45_20261104/check_item_sets.py     # GREEN, VERDICT=PASS, rc=0
python test_reports/f28/w1/c45_20261104/check_item_sets.py --red  # expected-fail, VERDICT=FAIL, rc=1
python test_reports/f28/w1/c45_20261104/collect_red_green.py   # 重采 red_first/pytest（断言 red rc=1 / green rc=0）
python test_reports/f28/w1/c45_20261104/make_diff.py           # 重算 diff/manifest
python run_pnpm.py run typecheck:web                            # 仅 2 条既有测试文件错误
```

## 七-2、GN-004 T3 整改（H1 / S6 / S1）

| 项 | 处置 | 证据 |
|---|---|---|
| **H1** 矩阵源冲突 | `check_item_sets.py` 矩阵源改为 **`test_reports/f28/wp0_design/capability_matrix_frozen.md` §四-2**（9 行 / in 5 / out(native) 4）；w0 旧矩阵降为历史输入；`item_sets.json.matrix_source` 已指向冻结矩阵 | `item_sets.json`、GREEN 4/4 |
| **S6** RED 退出码 | 两个机判脚本 `--red` 改 expected-fail：`VERDICT=FAIL` 时 **rc=1**；GREEN `VERDICT=PASS` 时 **rc=0**；`collect_red_green.py` 显式断言两侧 rc | `red_first.txt`（rc=1）、`pytest_or_vitest.txt`（rc=0） |
| **S1** 收窄授权留痕 | 文首与 §二记录人类 2026-11-04 指令原文；明确原 spec 宽口径（原生项也接桥）不在本批范围 | 本 README §文首 / §二；`f29_reconcile.md` §五 |

## 八、残余 / 闸门包

| # | 残余 | 性质 | 归属 |
|---|---|---|---|
| R1 | C5-2 真机 reload 持久化未验证（资源门 BLOCKED；T3 整改轮复检 4828MB 仍 <6144） | 环境阻塞（非产品红） | 待资源窗口 ≥6144MB 后按 `preflight.py` → `mdlt_v2.py` 复跑（≤120s） |
| R2 | MDLT 未执行 = C5 整体不可闭合 | 三值登记，不冒充 | 上级 / 人类 |
| R3 | `renderer-browser` include 列表为 A 组 token 文件，本叶不可写；单测走 `--project renderer` | 授权边界（如实登记） | 集成叶 / 上级 |
| R4 | `required: 本实例 RSS <1GB` 已按 harness 进程口径判定（49.4MB）；dev 树 RSS（~1.8GB）单列报告 | 口径说明 | 与 f38 先例一致 |
| R5 | 缓存生命周期：topic 删除时不主动清缓存（按 topic id 隔离，残留无害但不回收）；若 revert 在 UI 外被恢复（外部 unrevert），缓存不会自动对账，需经 UI unrevert 清除 | 已知边界（UI 投影缓存非权威） | 后续批（如需） |

## 九、三段交接（rules-5 §二）

- **(1) 工程过程**：首轮（矩阵 w0 源 / C4 收窄 / C5-2 实现+单测 / offset 32 前置门 BLOCKED / 清理 / f29 对账）→ **GN-004 T3 整改**：H1 矩阵源切冻结矩阵、S6 RED 改 rc=1、S1 授权留痕、C5-2 单次资源复检（4828MB，维持 BLOCKED，不启 dev）。
- **(2) 交接状态**：**未闭合**。C4（rev.2 收窄，授权留痕）= 已闭合；C5-1（冻结矩阵）= 已闭合；C5-2 = **BLOCKED(resource)**；C5-3 = 已闭合；C5 整体未闭合；f28 整体仍不可签收。
- **(3) 最终结果**：2 个 H 组文件改动（哈希见 `post_manifest.json`，其余 6 文件零改动）；C4/C5-1 机判 GREEN rc=0 + RED rc=1；单测 40 passed；MDLT BLOCKED（无假绿）；`useTopic.ts` 零改动；dev-32 已释放、共享面 owner 不变；未写 `public/` / `opencode/` / `modules/`；未 git。
