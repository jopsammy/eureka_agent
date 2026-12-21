# mdlt · f45 机器活测（B7a · 真实 driver，未执行）

> 状态：**7 条 recipe 已从 P14 骨架升级为真实可执行 driver**；`recipes.yaml` status =
> `driver_ready_not_executed`，`last_verified = not_yet_executed`。**本波不启实例、不跑 live，
> 无 PASS**。语义/义务 = `.opencode/rules/rules-MDLT.md`；操作细则 = `mdlt-machinery/references/runbook.md`。
> 唯一入口 = `test_reports/_harness/test_entry_adapter.py`。

## 1. 7 条 driver（`scripts/`，v1.0.0）

| # | recipe_id | driver | 核心断言 |
|---|---|---|---|
| 1 | `f45_gui_settings_fields` | `gui_settings_fields.py` | 逐控件×逐状态：可信指针(`Input.dispatchMouseEvent`)+遮挡 self+读回；oracle 四联 = save_status / `GET /api/agent` / `.eureka/agents/<id>.md` / 重进持久化；非法/保留名不落盘 |
| 2 | `f45_gui_inputbar_agent` | `gui_inputbar_agent.py` | 按钮→弹层→badge==id→`Network.requestWillBeSent` body.agent==id→退出→发送回 eureka→新会话重置→回合中按钮 disabled 且 bind 409 |
| 3 | `f45_tui_agent_cmd` | `tui_agent_cmd.py` | headless ConPTY；`/agent info\|list\|set\|off`、`/agents` 别名、badge `agent <id>`、发送后会话 agent、busy 冻结(V3)+409；`--case` 拆分 ≤120s |
| 4 | `f45_prompt_assembly_e2e` | `prompt_assembly_e2e.py` | capture 模式（fake upstream dump）：marker==1、位于末尾、重绑幂等、退出清除、治理前缀；行为模式为退化探针 |
| 5 | `f45_model_lock_live` | `model_lock_live.py` | 锁 M1 vs 继承 M2、variant 生效、缺件 typed 不回落、新会话重置 |
| 6 | `f45_tool_restrict_live` | `tool_restrict_live.py` | allow-list 精确、0 工具不可写(MD5 不变)、写面边界(`.anchors/` 拒绝；`public/` 只读抑制)、未知 agent 4xx、未知工具 fail-loud |
| 7 | `f45_task_exposure_live` | `task_exposure_live.py` | task 工具存在、subagent-only 不可直绑、child parent_id/自身 agent/codeword、primary 不暴露、四治理族回归 smoke |

> 文件命名：canonical = 无 `f45_` 前缀的实现文件（manifest `provenance` 指向它们）；同目录另有
> `f45_<recipe_id>.py` 薄别名（直接转发到 canonical `main`），两种名字均可被适配器 `--script` 调用。

**诚实性约定（编进框架）**：

- `P0` 只读；`P1` 仅建 `f45t-*` agent/session；`P3` 只删本 run 创建的 agent；不 spawn 长驻进程（TUI case 除外，按自身 PTY pid 精确关闭）。
- 四值冻结：`PASS/FAIL/BLOCKED/UNDECIDABLE`；`rc` / `needle>0` / UI 点选均不当结论。
- 自检不成立或观测未发生 → `UNDECIDABLE`；前置不满足 → `BLOCKED`；**不产假 PASS**。
- 行为型 recipe 需要真实 provider/model（`--model provider/modelId` 或 `F45_MODEL`）；缺失时相关环 `UNDECIDABLE`，不写产品红绿。

## 2. 共享框架 `scripts/driver_lib.py`

- 代码级墙：case 默认 115s、step 30s、stall 30s（`Wall`）。
- 证据落盘：`result.json` / `preflight.json` / `phases.jsonl`(P0–P3) / `selfcheck.json` / `red_first.json` / `time_wall.json` / `resources.json` / `orphans.json` + recipe 专属文件；同时写适配器 `TEST_WALL_CASE_RESULT_FILE`。
- 端点解析：`runtime_ports_dev-<offset>.json`（权威）→ offset 数学（full：bridge 8770+N / kernel 23336+N）→ env；**不硬编码 9413/5253**。
- 红先证：`two_run_from_facts()` —— RED=`assert not fact` 必须 `AssertionError`，GREEN=`assert fact` 通过。
- 重依赖惰性导入：`py_compile` / `--plan` 不加载 websockets / winpty / psutil。

## 3. GUI 通道 A 拆分（renderer-browser ≤120s）

- `../channelA/split_renderer_browser.py`：解析 cherry `vitest.config.ts` 的 `renderer-browser` include（153 文件），每文件 = 一个 ≤120s 适配器 case，产出 `channelA/gui_split/{plan.json,plan.jsonl,run_gui_channelA.ps1}`。
- `../channelA/_drivers/run_vitest_file.py`：单文件执行（Python subprocess 调 `node.exe vitest.mjs`，内建 watchdog；超时=UNDECIDABLE、rc≠0=FAIL）。
- 不改产品代码；单文件仍超 120s 的文件登记为 gap（需手工 `-t` 再拆），**不合并成大批**。

## 4. 静态自检（本波已做）

```text
python -m py_compile test_reports/f45_custom_agent/mdlt/scripts/{driver_lib,gui_settings_fields,gui_inputbar_agent,tui_agent_cmd,prompt_assembly_e2e,model_lock_live,tool_restrict_live,task_exposure_live}.py
python test_reports/f45_custom_agent/mdlt/_verify_manifests.py        # 7/7 结构 hard 可解析
python test_reports/f45_custom_agent/mdlt/scripts/<driver>.py --plan   # 不加载重依赖，rc=0
python test_reports/f45_custom_agent/channelA/split_renderer_browser.py --emit all
```

**只证明结构/编译，不证明判据成立、不产 PASS。**

## 5. B7b 运行命令（未执行；先刷新实例构建）

> 前置：经协同后以当前 HEAD 起 full 隔离实例（B6 已记录 dev-307 为陈旧构建），记录 `offset`。
> provider 固定 `deepseek-flash`（AGENTS §4.13），密钥只读注入不打印/不落盘。

```powershell
# 通用：offset 传真实值；--model 用 "provider/modelId"
python test_reports/_harness/test_entry_adapter.py `
  --script test_reports/f45_custom_agent/mdlt/scripts/model_lock_live.py `
  --script-arg --offset --script-arg 307 `
  --script-arg --model --script-arg deepseek/deepseek-flash `
  --case-id f45_model_lock_live `
  --evidence-dir test_reports/f45_custom_agent/mdlt/run-<UTC>__f45_model_lock_live__dev-307 `
  --mdlt-gate hard `
  --manifest test_reports/f45_custom_agent/mdlt/manifests/f45_model_lock_live.md

# TUI 每个 --case 单独一次（各自 ≤120s）
python test_reports/_harness/test_entry_adapter.py `
  --script test_reports/f45_custom_agent/mdlt/scripts/tui_agent_cmd.py `
  --script-arg --offset --script-arg 307 --script-arg --case --script-arg set `
  --script-arg --model --script-arg deepseek/deepseek-flash `
  --case-id f45_tui_set --evidence-dir ... --mdlt-gate hard --manifest .../f45_tui_agent_cmd.md

# prompt 装配：优先 capture（fake upstream dump 已产出）
python ... --script .../prompt_assembly_e2e.py `
  --script-arg --capture-dir --script-arg <dumps-dir> --script-arg --capture-static ...

# GUI 通道 A（逐文件）
powershell -File test_reports/f45_custom_agent/channelA/gui_split/run_gui_channelA.ps1
```

> `--mdlt-gate hard` 在 canonical registry 晋升前会 `recipe_unknown`（草案 registry 在本地）；
> 晋升 7 条 + 镜像 manifest 属 B7b/FC12 内容（本波不做）。

## 6. 风险 / 未闭合

- **未执行**：7 recipe 无 PASS/FAIL，全部 `driver_ready_not_executed`。
- **选择器依赖**：GUI 控件 `data-testid` 需与 P10/P11 实现对齐；缺失定位器 → 该控件 `UNDECIDABLE`（P0 页面根/按钮缺失 → `BLOCKED`）。
- **模型依赖环**：行为型 recipe 需真实模型；无模型时相关环 `UNDECIDABLE`。
- **TUI 时序**：ConPTY + 回合 busy 冻结窗口需实跑标定；已按 `--case` 拆分控时。
- **public/ 写测试抑制**：自动 live 不向 `public/` 发起写，边界由 `.anchors/` 分支 + 通道 A 单测覆盖。
