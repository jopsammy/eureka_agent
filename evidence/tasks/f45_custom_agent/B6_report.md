# f45 B6 · 测试总攻中层 报告（2026-12-03）

> 角色：B-test group lead（中层）。召回：G0-zero-mask-meta-discipline-ritual（lelouch/Zero）+ mdlt-machinery。四锚已读：spec/topology/tasks/checklist（`.eureka/.anchors/specs/f45-custom-agent/`）。
> current-note 归主线程，本层不写；结论落本文件 + test_reports 证据。

## 〇、子代理调度（失败留痕，rules-7-a）

4 叶并行派发即返回系统级失败 `unknown certificate verification error`（子代理模型调用层不可用），本层按中层接管规则转直接执行。

| 叶 | subagent_type | task_id（真实） | 状态 | 失败原因 |
|---|---|---|---|---|
| A 通道A | general | `ses_dc7beeb55ffeIrO4lgobPvZPnu` | 失败→接管 | unknown certificate verification error |
| B GUI MDLT | general | `ses_dc7becc0cffeHI7nBIhrLsHdfh` | 失败→接管 | 同上 |
| C TUI MDLT | general | `ses_dc7beb314ffeIdxoUj4OjMSkcJ` | 失败→接管 | 同上 |
| D 行为 MDLT | general | `ses_dc7be975affeMJPy3zL2Kg6W7Z` | 失败→接管 | 同上 |

## 一、组级基线（冻结）

- 隔离实例 **dev-307**（复用现存 live full 隔离实例；非本层启动，不 kill/restart）：bridge 9077 / kernel 23643 / api 23640 / vite 5480 / cdp 9640；offset 307（非保留段）。
- 资源：avail≈11.4–12.6GB（≥6144 ✔）；适配器 RSS 峰 31.9MB / child 峰 81.6MB（≤1024 ✔）；无资源门触发。
- 唯一入口：`test_reports/_harness/test_entry_adapter.py`。证据 run-scoped 唯一。

## 二、通道 A（FC11）

### 2.1 陈旧断言修正（仅测试，不改产品语义）

1. `modules/模块i_EurekaProkaryon/session/test_execution.py::test_create_session_and_idempotent_replay`
   - 旧：`POST /session`（缺 agent）→ 期望 `400 EUREKA_BAD_REQUEST`。
   - 新（按 P6 规格「缺 agent 缺省 eureka→201」，源码 execution.py:1277 + creation_frame 带 agent）：期望 `201` 且 `frame["agent"]=="eureka"`。
   - 实证：修前 `assert 201 == 400`（RED）；修后全绿。
2. `modules/模块0_核适配层/test_u0_gb2_endpoints.py::TestGb2RoutePlacement::test_new_routes_only_in_bp2_native_list`
   - 旧：`len(_BP2_NATIVE_ROUTES)==8`。
   - 新：`==15`（实测 15 = 原 8 + 7 条 add-only：3 hsg[injection/segment,snapshot,pending] + 1 session 列表 + 3 files[GET/POST/DELETE]）；`_ROUTES` 仍 42。
   - 实证：修前 `AssertionError: 15 != 8`（RED）；修后全绿。

> 未发现其他 f45 core/bridge 口径过时失败。产品代码零改动。

### 2.2 通道 A 结果（经适配器，`--mdlt-gate off`）

| 用例 | 覆盖 | 结果 | 证据 |
|---|---|---|---|
| f45-core-bridge-suite | P1/P2/P3/P4/P5/P6/P7/P8/P9 单测（agent_registry/api/execution_bind/prompt_suffix/cache/provider_pool/builtin_tools_agent/governance_file_tools/task_bash/execution/f45_p3_bridge/provider_catalog/spawn_default_model/gb2） | **PASS**（228 passed） | `channelA/run-20261202T194456Z/` |
| red-first-two-run | 上述两处修正判据 RED+GREEN 两跑 | **PASS** | `channelA/run-20261202T194456Z/` |
| f45-tui-agent-unit | 模块16 TUI `/agent` 相关 24 单测（app.rs f45 P13 区段） | **PASS**（24 passed） | `channelA/run-20261202T194634Z-tui-agent/` |
| GUI renderer-browser | cherry renderer 组件 | **BLOCKED** | 见 §四 |

- 首轮全量 cargo 套件曾出现 **无关** 的完成查询性能预算测试 `portsel_query_budget_large_index_red_first`（≤30ms，适配器监控开销下 30.84ms）FAIL；该测试非 f45，独立运行通过（430 passed），故通道 A 的 TUI 范围收窄到 f45 `/agent` 测试（24 passed）。
- 适配器退出码：core-bridge 0、red-first 0、tui-agent 0。

## 三、MDLT（FC12）— 7 recipe 四值

> 本轮 **driver 仍为 P14 骨架**（`scripts/*.py` 恒发 `UNDECIDABLE(draft_not_implemented)`，永不 PASS）。经适配器跑 7 条，run-scoped 证据 `mdlt/run-20261202T194725Z-skeletons/`。

| # | recipe | 四值 | 证据 | 备注 |
|---|---|---|---|---|
| 1 | f45_gui_settings_fields | **UNDECIDABLE** | `mdlt/run-20261202T194725Z-skeletons/f45_gui_settings_fields/` | driver 未实现 |
| 2 | f45_gui_inputbar_agent | **UNDECIDABLE** | 同上 | driver 未实现 |
| 3 | f45_tui_agent_cmd | **UNDECIDABLE** | 同上 | driver 未实现 |
| 4 | f45_prompt_assembly_e2e | **UNDECIDABLE** | 同上 | driver 未实现 |
| 5 | f45_model_lock_live | **UNDECIDABLE** | 同上 | driver 未实现 |
| 6 | f45_tool_restrict_live | **UNDECIDABLE** | 同上 | driver 未实现 |
| 7 | f45_task_exposure_live | **UNDECIDABLE** | 同上 | driver 未实现 |

- 适配器退出码 4（非内部 UNDECIDABLE）——**按纪律未写成红绿**；本轮不产出任何 MDLT PASS。

## 四、FAIL / BLOCKED / UNDECIDABLE 清单

- **BLOCKED**：
  - GUI 通道 A（renderer-browser）：需 node/pnpm 渲染层编排，超单案 ≤120s 墙且属重装/构建型装置；本 pass 未在墙内跑（诚实 BLOCKED，非产品红）。
  - GUI MDLT ×2：driver 未实现（同时依赖真实 CDP UI 指针链，须先实现 P0–P3 driver）。
- **UNDECIDABLE**：上述 7 recipe（P14 骨架 / driver 未实现）。
- **FAIL**：无（未产出产品红；未把过程态当产品结论）。

## 五、运行时风险（必须上抛）

**dev-307 运行构建陈旧**：实测 `POST :23643/session`（缺 agent）返回 `400 agent缺失`，而 **HEAD 源码**（execution.py:1277 缺省 eureka）与进程内测试（修后 201）均为 eureka 缺省。⇒ dev-307 是对应 f45 早期构建（缺 P6 缺省改动）。若后续对 dev-307 跑 MDLT，verdict 反映的是该陈旧构建而非 HEAD。**建议主线程在跑正式 MDLT 前，用当前源码重启一个 full 隔离实例（走协同，勿单方重启共享面）。**

## 六、清理

- 本层未启动任何持久实例/核/桥/PTY；适配器各案 `orphans=[]`，按自身 PID 精确结束。
- 机器上现存 **dev-307**（本次复用）与 **dev-308**（他支线：kernel 23644 / bridge 9078 / Homura UI 9087）均**非本层启动，保持原状，未触碰**。未按名/端口模糊杀。
- 未改动产品代码（仅 2 处测试断言）。

## 七、未闭合项 / 下一步

1. **FC12 未闭合**：7 MDLT driver 仍为骨架，需按各 manifest 实现真实 P0–P3（GUI=gh_lib_f45 CDP 真实指针；TUI=ConPTY pty_driver；行为=kernel/bridge HTTP 行为链+器械自检），再经 `--mdlt-gate hard` 跑；并先刷新实例构建。
2. GUI 通道 A（renderer-browser）未跑（BLOCKED）。
3. 子代理层不可用（cert error）——本轮已接管直接执行，后续若恢复可再并行攻坚 MDLT。
4. recipe 仍未晋升到 canonical registry（`.opencode/skills/mdlt-machinery/references/recipes.yaml`）——`--mdlt-gate hard` 前需 append 7 条 + 镜像 manifests（B6/FC12 内容）。
