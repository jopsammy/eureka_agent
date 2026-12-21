# f27 技术收尾叶 · 交付报告（final_tech）

> 支线：S5 · f27 agent 集群树 · W1-β 技术收尾叶
> 范围：只做 f27 剩余**技术项**；未改 `public/**`、未改核/桥、未启动 dev。
> 状态：**技术项已交付；本叶不宣称支线闭合，不宣称可进人类坐签。**
> 变更档：[20261021_模块0_f27技术收尾节点动作与基准.md](file:///d:/eureka_agent/.trae/documents/20261021_模块0_f27技术收尾节点动作与基准.md)

---

## 一、改动清单

### 产品代码 / 测试（cherry-studio-v1.9）

| 文件 | 改动 |
|---|---|
| `src/renderer/src/pages/agents/components/ClusterTreeNode.tsx` | F3/F4 动作面：非根节点「终止」入口（node/subtree + 可选上级留言确认条）、busy/notice/error 状态（错误 `role="alert"`）；根节点无入口；已终止节点禁用；动作点击不冒泡导航；行改 `role="button"` + Enter/Space 点进（保留既有 data-* 锚点） |
| `src/renderer/src/pages/agents/components/ClusterTreePanel.tsx` | `actions`（C2 冻结字段）透传到节点；无新 IPC |
| `src/renderer/src/pages/agents/hooks/useClusterTreeActions.ts` | 补导出 `ClusterTerminateRequest` / `ClusterParentMessageRequest`（纯类型投影，运行时行为不变） |
| `src/renderer/src/pages/agents/components/__tests__/ClusterTreeActions.f27f.test.tsx` | 新增：9 案动作面 browser 测试（入口域/空留言/有留言/失败/部分成功/busy/红先证） |
| `src/main/services/agents/services/channels/__tests__/clusterActionsContract.test.ts` | 新增：public schema 1.0.0 投影锁定（12 案；合法双通过 + 非法双拒绝） |
| `vitest.config.ts` | renderer-browser include 追加 `ClusterTreeActions.f27f.test.tsx`（仅追加） |

### 证据域（test_reports/f27）

| 文件 | 内容 |
|---|---|
| `final_tech/run1_red_actions_browser.log` | 实现前 RED：8 failed / 1 passed（动作锚点缺席） |
| `final_tech/run2_green_actions_browser.log` | 新套件 GREEN 9/9 |
| `final_tech/run3_green_browser_merged.log` | f27 合并批 4 files / 36 tests passed（既有 27 + 新 9；首次） |
| `final_tech/run3b_green_browser_merged.log` | 最终代码复跑：4 files / **36 passed**（与 run3 同计数） |
| `final_tech/run4_red_counterfactual_browser.log` | 动作套件反事实红先证两跑（2 passed / 7 skipped） |
| `final_tech/run4b_red_counterfactual_browser.log` | 最终代码复跑反事实红先证（2 passed / 7 skipped） |
| `final_tech/contract_green.log` | 契约投影套件 12/12 |
| `final_tech/contract_red_schema_unreadable.log` | 器械红：schema 不可读 ⇒ ENOENT（不静默跳过） |
| `final_tech/contract_red_counterfactual.log` | 契约反事实红先证（2 passed / 10 skipped） |
| `final_tech/typecheck_web.log` / `typecheck_node.log` | tsgo exit 0 / exit 0 |
| `wp-f/bench.ts` / `run_bench.py` / `bench.log` / `bench.json` / `CONCLUSION.md` | WP-F 大 N 基准（N=500/2000/5000）+ 结论/候选阈值 |
| `final_tech/run_vitest.py` / `run_typecheck.py` | Python subprocess runner（240s/280s deadline + 无窗旗标） |

> 未改 `public/schema/subagent/subagent_cluster_actions.schema.json`（只读消费）；未改主进程/preload 通道。

---

## 二、测试结果（命令可复算）

所有命令经 Python `subprocess` 调 `node.exe`（AGENTS.md 工具链约束），带 `timeout` 与 `creationflags=0x08000000`。

| # | 命令（摘要） | 结果 |
|---|---|---|
| 1 | `python test_reports/f27/final_tech/run_vitest.py run1_red_actions_browser browser src/renderer/src/pages/agents/components/__tests__/ClusterTreeActions.f27f.test.tsx` | **exit=1**；1 file，**8 failed \| 1 passed**（RED；唯一通过 = 根节点无入口反事实） |
| 2 | `python ... run2_green_actions_browser browser <同一文件>` | **exit=0**；1 file / **9 passed** |
| 3 | `python ... run3b_green_browser_merged browser <Panel> <Trigger> <Viewport> <Actions>` | **exit=0**；4 files / **36 passed**（run3 首次同计数） |
| 4 | `python ... run4_red_counterfactual_browser browser <Actions> --testNamePattern 红先证` | **exit=0**；**2 passed \| 7 skipped**（反事实断言如期抛 `AssertionError`） |
| 5 | `python ... contract_green main src/main/services/agents/services/channels/__tests__/clusterActionsContract.test.ts` | **exit=0**；1 file / **12 passed** |
| 5b | `$env:F27_CLUSTER_SCHEMA_DIR=<不存在目录>; python ... contract_red_schema_unreadable main <同一文件>` | **exit=1**；ENOENT（`contract_red_schema_unreadable.log`）——证明 schema 读取不可静默跳过 |
| 6 | `python ... contract_red_counterfactual main <同一文件> --testNamePattern 红先证` | **exit=0**；**2 passed \| 10 skipped** |
| 7 | `python test_reports/f27/final_tech/run_typecheck.py web .../typecheck_web.log` | **exit=0** |
| 8 | `python test_reports/f27/final_tech/run_typecheck.py node .../typecheck_node.log` | **exit=0**（含契约测试的 `@ts-expect-error` 校验） |
| 9 | `python test_reports/f27/wp-f/run_bench.py` | **exit=0**；`bench.json` 已产出 |

### 红先证（两跑制）说明

- **F3/F4 新判据**：先写测试 → `run1` 真 RED（动作锚点 null，8 案失败）→ 实现后 `run2/run3` GREEN；套件内保留 4 处反事实断言（`expect(() => expect(错误事实).toThrow())`），`run4` 单独复跑证明非恒真。
- **契约投影判据**：schema 已在库（无「实现前」RED），采用**双向锁**——合法样例 TS 类型标注 + ajv 通过；非法样例 ajv 拒绝 + `@ts-expect-error` 编译期拒绝（tsgo node exit 0 证明指令被消费、未悬空）。`contract_red_counterfactual` 复跑反事实侧。
- **WP-F 器械**：`bench.ts` 内置反事实断言「N=5000 应慢于 N=500」，实测抛 `AssertionError` 后记录 `counterfactualAssertionThrown=true`；样本数 120/72/48 全 >0（观测确实发生）。

---

## 三、WP-F 跟手基准（`wp-f/bench.json`）

环境：AMD Ryzen 7 7840HS（16 线程）/ 28GB / Node v24.18.0 / win32-x64。
方法：确定性 PRNG 夹具（root + N 子会话，父节点恒为更早节点或 root，无环）；warmup 5；3 轮 × 每轮 40/24/16 次（N=500/2000/5000）；`performance.now()`；内存 = gc 前后 heapUsed/RSS 差 ÷ 同时持有的 VM+布局份数。

| N | build p50 / p95 (ms) | layout p50 / p95 (ms) | combined p95 (ms) | combined p95 / 60fps | heap/vm |
|---|---|---|---|---|---|
| 500 | 2.531 / 3.304 | 0.071 / 0.113 | 3.389 | 0.20× | ~0.13 MiB |
| 2000 | 9.077 / 11.144 | 0.353 / 0.420 | 11.489 | 0.69× | ~0.53 MiB |
| 5000 | 23.080 / 27.123 | 1.094 / 1.375 | 28.184 | 1.69× | ~1.27 MiB |

判读（只描述数据，不判通过）：
- 构建（含 9 态桶派生）是主导项（约占组合 96%+）；`layoutClusterTree` 纯函数非常轻（N=5000 p95 1.375ms ≈ 0.08× 60fps 帧）。
- 实测值落在候选 C1（N=2000 combined p95 ≤ 16.7ms；N=5000 ≤ 33.3ms；heap ≤ 32MiB）范围内，但**阈值未裁定**，`verdict.f6 = 当前不可判定`（checklist §三红线：标定前不得预设通过）。
- 整帧/滚动交互延迟不在本脚本范围；WP-E 合并批记录 N=1001 `mountMs=5.40 / scrollUpdateMs=5.70`（`run3b`；同批 `run3` = 6.50/21.10，历史 = 4.90/10.30——单样本波动明显，仅参考，不作阈值）。
- `bench.json.thresholdCandidates` 已列 C1-strict / C2-standard / C3-layout-only 三组候选（含 60fps/30fps 口径），**待人类/产品裁决后钉死**。

---

## 四、契约投影锁定（防双源漂移）

- 权威：`public/schema/subagent/subagent_cluster_actions.schema.json` 1.0.0（只读；本批未改）。
- 投影：`useClusterTreeActions.ts` 请求类型（`ClusterTerminateRequest` / `ClusterParentMessageRequest`）+ 既有响应类型。
- 测试锁面：
  - 顶层文档：`namespace` 常量、2 条 invokeHandler、3 个错误码、`minItems` / enum；
  - 子 schema：终止请求/响应、留言请求/响应；
  - 合法样例：TS 标注 + ajv 双通过；非法样例：`@ts-expect-error` + ajv 双拒绝（scope / 缺 sessionId / ok 非布尔 / 缺 state / 空 parentSessionId / reason 非法 / additionalProperties / channel 非法 / 缺 errorCodes）。
- schema 路径解析：沿用 `idePanelContract.test.ts` 先例（`fileURLToPath` + 工程根 `public/schema/subagent`，8 级上跳）；`F27_CLUSTER_SCHEMA_DIR` 仅调试入口；读不到即红，不静默跳过。

---

## 五、未闭合项 / 人类裁决候选（本叶不自行决定）

| # | 项 | 性质 | 候选（供裁决） |
|---|---|---|---|
| 1 | **BV `[V]` 图例/几何风造型** | 价值判断（裁决⑱） | A 保持现状「先序缩进树 + 状态点」；B 几何风画布（需新增布局/渲染）；C 缩进树 + 连接线折中。**须 GN-004 + AskUserQuestion 双闸门** |
| 2 | **BV `[V]` 呼吸态阈值** | 价值判断（F5） | a) `running ≥ 1`（现默认）；b) `running ≥ 2`；c) 按比例/上限动态。**须双闸门；坐签③定** |
| 3 | **F6 阈值裁定** | 产品/性能裁决 | C1-strict（16.7ms/33.3ms/32MiB）；C2-standard（33.3ms/66.7ms/48MiB）；C3-layout-only（8.3ms/16.7ms）。选定后钉入 checklist |
| 4 | **F3/F4 交互/视觉形态** | 视觉 UX（视觉权威归 f30） | 现状 = 行内确认条（作用域 + 可选留言）；备选 = 行尾弹出菜单 / 模态确认框。当前实现可工作，最终形态待 f30/BV 收敛 |
| 5 | **F6 全路径（WP-E 接入）** | 技术未闭合 | 现状 `ClusterTreePanel` 全量行渲染，`ClusterTreeViewport` 未接入；需决定 a) Panel 改用 Viewport（动作面需经 `renderItem` 透传）或 b) 保留列表 + 限量展开 |
| 6 | **contract CHANGELOG 登记** | 流程未闭合 | Geass contract 执行器强制 JSON 校验，`.md` 无法经该路径写入。候选：a) 人类授权专用流程补写；b) 为 CHANGELOG 增加 JSON 载体（需 s0601/Geass 支持）；c) 暂缓并保持未闭合登记 |
| 7 | **通道 B（MDLT）** | 测试未执行（本叶约束：不启动 dev） | 多委派 → 开树 → 点进 → 终止+留言全链提示词注入；需 dev 实例与人类成本豁免。**通道 B 未绿前不得进入人类坐签** |
| 8 | **GN-004 T2** | 独立审查未调度 | 技术收尾交付检查点（上级/主线程拉起） |
| 9 | **B6 F34 仲裁联动** | 跨支线协同未启动 | 按协同锚点共识 + D1=A 获裁后作为追加批；本批未触碰 C1 `state` 语义 |

---

## 六、结论

- 本叶完成 f27 剩余技术项：**F3/F4 节点动作 UI 接入**（复用既有 hook/IPC）、**契约投影锁定测试**、**WP-F 大 N 基准**，并留存可复算命令与两级红先证证据。
- 既有 27 案 + 新增 9 案 = **36/36 绿**；契约 12/12 绿；web/node typecheck exit 0。
- **不宣称 f27 支线闭合**：F6 阈值未裁定、WP-E 未接入面板、通道 B/MDLT 未执行、BV `[V]` 未裁决、CHANGELOG 未登记、GN-004 T2 未调度。
- 无 `public/**` 写入；无核/桥/dev 启停；无主进程/preload 改动。
