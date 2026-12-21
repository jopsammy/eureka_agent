# S5 W1 · M 车道（f26 + f28）执行报告

- 组级 lead：GL-S5-W1-MODE
- 时间：2026-11-01
- 前置门：V3 契约已签发（`public/` 1.1.0，Geass，`test_reports/f26/wp0_contract/WRITE_REPORT.md`）
- 本轮性质：**仅通道 A**（单测 / 契约 / 静态断言 + 红先证两跑）。**未启 dev、未跑 live、未碰共享核 4096 / 桥 8770。**
- 结论：**M 车道未闭合**（叶级多交付；组级判据受写面/装置限制未达）

## 一、完成项（逐 WP + 证据）

### f26

| WP | 交付 | 证据 | 测试 |
|---|---|---|---|
| WP4 | `EurekaToggle.tsx` 三态扩展（同一组件）+ `hooks/useToggleTransition.ts`（纯函数状态机 + hook）；`madokaCore` 单向依赖且零改动 | `test_reports/f26/wp4_toggle/` | 新增 25 passed；两态回归 17 passed；红先证 RED 12F/13P → GREEN 25P |
| WP1 | `modules/模块7_档位配置器/{u7_mode_configurator.py,test_u7.py,__init__.py}`；三档真值源 = presets.json；`DISPLAY_TO_PRESET` 单点；缺失字段归一 False | `test_reports/f26/wp1_contract/` | 23 passed + 12 subtests；红先证 9/9 |
| WP2 | `u3_control_plane_gate` 增默认裁决 + EC-7 总开关（默认 allow/True，零行为变化）；`u7_mode_runtime.py`（review_court_active 恒真校验） | `test_reports/f26/wp2_governance/` | 20 passed/2 skipped；模块3 全量回归 353 passed/2 skipped |
| WP5 | 三档 UI（`permissionModeTool` / `AgentModal` / `config/agent.ts` / i18n 三语 5 key）；复用 WP4 toggle | `test_reports/f26/wp5_mode_ui/` | 19 passed；回归 38 passed |
| WP6 | `MadokaSwitch`/`useMadokaMode` 最小适配（`buildEnterPlan`、`resolveSwitchTitleKey`）；上下文保持静态断言 | `test_reports/f26/wp6_toggle/` | 14 passed |
| WP7 | madoka 构成清单 43 项（五组）+ 四层门控覆盖断言 + open 显式登记 | `test_reports/f26/wp7_capability/` | 11 passed；covered 13 / gated 7 / exempt 6 / open 30 |
| WP3（部分） | 压缩点纪律提示词段（关键节点/批准冻结后/批收口后）+ `u0_capability_exposure.py`（fail-closed 门控） | `test_reports/f26/wp3_compaction/` | 段断言 14 passed/3 skipped；hook 10 passed |
| WP9（部分） | 指挥模式行为纪律段（六锚点 + 五触发 + 三反义约束） | `test_reports/f26/wp9_command/` | 段断言绿 + 红先证 |

### f28

| WP | 交付 | 证据 | 测试 |
|---|---|---|---|
| WP1 | `modules/模块3_控制面闸门/capability_keys.py`（幂等键唯一派生点，12 能力） | `test_reports/f28/wp1_mechanism/` | 11 passed/1 skipped；红先证成立 |
| WP2 | `modules/模块0_核适配层/u0_session_capability_bridge.py`（12 路由，compact→summarize，错误分型） | `test_reports/f28/wp2_bridge/` | 27 passed/2 skipped |
| WP5 | 机制↔桥跨层幂等（同键同源、创造型收敛/分叉） | `test_reports/f28/wp5_idempotency/` | 8 passed |
| WP6 | 触核判定 = **不适用**（路由已在核内；`session.ts` sha256 留痕） | `test_reports/f28/wp6_kernel/` | — |
| WP7 | 收口三值报告 + 回退锚点 | `test_reports/f28/wp7_closure/`、`wp7_rollback/` | — |

## 二、未闭合项（三值）

| # | 项 | 状态 | 原因 / 下一入口 |
|---|---|---|---|
| 1 | f26-C2（UI 拨动 → U3 生效） | 未闭合 | WP5 仅接口占位；需 cherry 主进程/U0 写面授权 |
| 2 | f26-C3（审查庭在岗可观测） | 未闭合 | 需通道 B（live） |
| 3 | f26-C4（compact 暴露真实链路） | 未闭合 | hook 未接核工具暴露；需 U0 桥接 + live |
| 4 | f26-C5（eureka/chat 启闭端到端） | 未闭合 / **可能不可达** | 挂点 `Sidebar.tsx:74` / `TabContainer.tsx:240` 未授权（挂点后置） |
| 5 | f26-C7 / WP8（双通道 + 六组合） | 未开始 | 需单实例 dev + ≤5min/轮 |
| 6 | f26-C8（回退演练） | 部分 | 契约指纹已核（public 四文件逐字节一致）；回退演练未做 |
| 7 | WP7 门控缺口 | 未闭合 | 30 项 madoka 子部分无显隐门控（已显式 open，未静默算覆盖） |
| 8 | f28-C3（桥端点接 handler） | 部分 | `u0_http_bridge.py` 零改动；需 WP2 收口授权 |
| 9 | f28-C4/C5（渲染层融汇） | **阻塞** | `pages/home/Messages/**`、`pages/home/Tabs/**` 不在本轮允许写面 |
| 10 | f28-C6（三处同源） | 未闭合 | 渲染层缺位，仅机制↔桥两处 |
| 11 | f28-C8（双通道 + 回退演练） | 未闭合 | 本轮禁 dev/live |
| 12 | `auto_continue` 运行时对位 | 当前不可判定 | U3/核侧零消费方（S3 缺口，S5 不补） |

## 三、阻塞（含需跨车道窗口）

1. **cherry 写面授权**：f26 WP5↔WP2 应用通道（主进程/U0）、f26 挂点（`Sidebar`/`TabContainer`）、f28 渲染层（`Messages`/`Tabs`）均需人类/集成叶授权。
2. **装置窗口**：f26-C3/C5/C7、f28-C8 需 dev 单实例（offset 领用）+ 通道 B；另需共享核/桥可用。
3. **既有环境红**：`test_f36_w5a_gaps.py::test_A10f_*`（cherry `portSpectrum.ts` 静态断言，与本批无关，确定性红）；`typecheck:web` 2 条既有错误（`R2C1DetailSafe.r2c1.test.tsx` 缺模块12 导出）。

## 四、本轮子代理 task_id（逐字）

- `ses_e6958aa3effePAbV2xtT5BRwl2` — f26 WP1（模块7）
- `ses_e695842d0ffeR62zy5BPGz9OWh` — f26 WP3 压缩点纪律段 + WP9 指挥行为纪律段
- `ses_e695873b4ffeffl8VUkIhJ4BAV` — f26 WP4（三态拨动）
- `ses_e68538004ffetdR2IaJAmTTnBw` — f26 WP5（三档 UI）
- `ses_e685357b8ffeBZamvY1gd7t1ti` — f26 WP6 + WP7（Madoka 开关 / 构成清单）
- `ses_e6788b29dffeOSrIcZ2B9DaS9Q` — f28 WP2（桥层适配）+ f26 WP3 暴露 hook
- 主线程（非 subagent）：f26 WP2、f28 WP1、f28 WP5/WP6/WP7、本轮收口

## 五、写面与红线自检

- `public/**` 四文件（schema/pyi/CHANGELOG/presets）sha256 + bytes 与 `post_sha256.json` **全等**。
- `madokaCore.ts` / `Sidebar.tsx` / `TabContainer.tsx` / `AgentNavbar.tsx` / `electron.vite.config.ts` / `tsconfig.web.json` / `vitest.config.ts` mtime 均早于本批 → **未触碰**。
- 未写 `opencode/`、`u0_http_bridge.py`、`u0_kernel_adapter.py`；未起 dev；未连共享核/桥。
- 测试装置：全部经 Python subprocess 调 pnpm（node 绕行）；无长循环；单测批均 <5min（模块0 全量回归 239.81s）。

---

# 第二批（2026-11-02 · 挂点 + 应用接线 + 通道 B）

## 一、完成项

| 项 | 交付 | 证据 | 结果 |
|---|---|---|---|
| f26 WP6 | 挂点核实（`Sidebar:74` / `TabContainer:292` 已存在）+ `madokaMount.wp6.test.ts` | `test_reports/f26/wp6_toggle/` | 3 断言绿；通道 B 相位链绿 |
| f26 WP5 | `applyTierViaBridge` + permissionModeTool 接线（无主进程/preload 改动） | `test_reports/f26/wp5_mode_ui/` | agentTier 16 passed；live 接线+回滚绿 |
| f26 WP2 桥端点 | `u0_http_bridge` 尾部 append：`POST/GET /api/governance/mode` | `test_u0_bridge_f26_f28_routes.py` | 4 断言绿 |
| f28 WP2 | 9 条能力端点接入桥（路由 24→35；冻结 17 不动） | `test_reports/f28/wp2_bridge/` | 模块0 回归 951 passed / 1 既有红 |
| f28 WP3 | `MessageMenubar` 3 项 + `useMessageOperations` 能力客户端 + i18n | `test_reports/f28/wp3_chatbox/` | 16 passed |
| f28 WP4 | `Topics` 呈现锚 + i18n（`useTopic.ts` 零改动） | `test_reports/f28/wp4_topics/` | 6 passed |
| 通道 B | offset 25（CDP 9358）WP5/WP6/WP8 部分 | `wp6_toggle/channel_b_wp5_wp6.json`、`wp5_mode_ui/channel_b_wp5.json`、`wp8_matrix/channel_b_partial.json` | 见下 |

## 二、通道 B 关键事实（机判）

- **器械自检**：`[data-madoka-switch]` 命中 1；`[data-eureka-mode-tool]` 命中 1。
- **WP6**：`eureka idle → chatbox idle`（leaving/searching/to-chatbox 相位可见）→ `eureka idle`（engaging/arriving）+ 落位 `/#/agents`。截图 `wp6_after_leave.png`。
- **WP5**：三连点各发 `POST http://127.0.0.1:8770/api/governance/mode`，响应 **404**，档位保持 `sage`（失败回滚）。成功路径 blocked（共享桥旧码）。
- **WP8**：chat/sage、eureka/sage = observed；其余 4 组合 blocked（tier apply 404）。
- **f28 菜单**：打开会话后 `capabilities=0`（消息未加载）→ **当前不可判定**（无 fixture）。

## 三、设备
- offset 23 CDP 9356 `BIND_FAIL 10013`（幽灵）→ 换 offset 25；释放后 5198/9358/23358/23356 全 closed；共享核 4096 owner=34132、桥 8770 owner=12320 前后不变（`wp8_matrix/dev25_cleanup.json`）。

## 四、本轮 task_id
`ses_e63ce12edffeurGEbEclQUHe2n`（f28 WP3）／`ses_e63cdff17ffeSbEki1LAt9gug8`（f28 WP4）；其余主线程（非 subagent）。
