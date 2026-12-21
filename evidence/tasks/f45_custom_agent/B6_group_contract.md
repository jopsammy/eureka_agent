# f45 B6 · 测试总攻中层（test group lead）组级契约

> 生成：2026-12-03 · 角色：中层（B-test group lead）。子代理只读本文件；current-note 归主线程，本层不写。
> 召回：本节点已加载 G0-zero-mask-meta-discipline-ritual（lelouch/Zero）+ mdlt-machinery。四锚已读：spec.md / topology.md / tasks.md / checklist.md（`.eureka/.anchors/specs/f45-custom-agent/`）。

## 一、组级基线（冻结）

| 项 | 值 |
|---|---|
| 目标 | FC11（通道 A）+ FC12（7 recipe 四值） |
| 隔离实例 | **dev-307（复用现存 live full 隔离实例，非本层启动，不得 kill/restart）** |
| offset | 307（非保留段 1–10） |
| 端口 | bridge 9077 / kernel 23643 / api 23640 / vite 5480 / **cdp 9640** |
| 资源门 | avail=11380MB（≥6144 ✔）；单进程 RSS ≤1024MB；单案≤120s、整轮≤300s |
| 证据根 | `test_reports/f45_custom_agent/channelA/run-<UTC>/` 与 `test_reports/f45_custom_agent/mdlt/run-<UTC>__<recipe>__dev-307/`（run-scoped 唯一） |
| 唯一入口 | `test_reports/_harness/test_entry_adapter.py`（通道A `--mdlt-gate off`；MDLT `--mdlt-gate hard --manifest ...`） |
| 四值 | PASS/FAIL/BLOCKED/UNDECIDABLE，不压扁；红先证两跑（RED=期望 AssertionError；GREEN=通过） |
| 测试 agent id | 一律 `f45t-*`（topology §六）；经核/桥 API 创建，结束清理 |
| 边界 | 只写 `test_reports/f45_custom_agent/**`；**不改产品代码**；不改共享核/桥；不按名/端口模糊杀；不碰人类 Cherry |

## 二、叶清单（4 叶并行）

| 叶 | 范围 | 交付物 | task_id |
|---|---|---|---|
| A | 通道 A：修陈旧断言 + core/bridge(+GUI/TUI 若可) adapter run + 红先证 | 通道A result.json + red_first.json | 待回填 |
| B | GUI MDLT：f45_gui_settings_fields + f45_gui_inputbar_agent | 2 recipe 四值 + run-scoped 证据 | 待回填 |
| C | TUI MDLT：f45_tui_agent_cmd | 1 recipe 四值 + 证据 | 待回填 |
| D | 行为 MDLT：prompt_assembly/model_lock/tool_restrict/task_exposure | 4 recipe 四值 + 证据 | 待回填 |

## 三、验收口径（诚实优先）

- 能真实观测（器械自检成立）→ 按判据给 PASS/FAIL。
- 前置/资源/实例不满足未进被测路径 → BLOCKED(reason)。
- 观测未发生/器械自检不成立 → UNDECIDABLE(reason)。
- **禁止**把 BLOCKED/UNDECIDABLE 写成红绿；**禁止**为绿改产品；**禁止**虚构 PASS。
- 每叶返回：逐 recipe 四值 + 证据路径 + 未闭合项 + 清理状态。

## 四、已知事实（供叶 P0）

- `GET 9077/api/agent` → `{"agents":[],"errors":[]}`；`GET 23643/api/agent/tools` → 含动态 `task` 工具（enum 说明含 custom ids）。
- `.eureka/agents/` 现存仅 Geass/Homura/GN-004（治理族只读）；自定义 agent 需经 API 创建 `f45t-*`。
- TUI exe：`modules/模块16_TUI终端面/target/release/eureka-tui.exe`（sha256 3AD8C859…CE5F7）。
- python 有 websockets 16.0 / psutil 7.2.2 / winpty(pywinpty)。
