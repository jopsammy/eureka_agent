# B8 / G19 · tool_intent 策略（V5=A 默认给工具）· VERDICT

> **三值：`未闭合（机制级 + live 达标；判定 owner ≠ 实现者 → 待独立复核）`**
> 叶 = F702 面-B ⑥执行引擎 **B8（G19）**，T-exec（`session/execution.py`）+ T-toolintent（`session/tool_intent.py`）唯一写者。
> 裁决依据 = V5=A（人类 2026-11-24）：**默认给工具，除非明显不需要；5 步任务 `tools=None`=0**。
> run = `20261126T043149Z`；证据 = `test_reports/f702/b/b8/run-20261126T043149Z/`。

## 一、P0：「硬门」代价量化（`p0/adapter/`）

- 词表未命中（`has_tool_intent=False`）但**需工具**的提示词 7 条（「帮我读一下这个文件」/「跑一下测试看看结果」/「/tmp 目录下有什么」/「把结论写到 output.txt」/「执行一下这个脚本」/「列出当前工作目录」/「搜索一下这个关键字」）→ **7/7 未命中**，旧硬门下 `tools=None` **触发率 = 1.0**。
- 5 步工具任务在 `tools=None` 下的**失败形态**：真实 provider 无工具可调 ⇒ `tool_call=0` ⇒ **0/5**（turn 仍 terminal completed，但任务未推进）。RED 复现见 `p1/red_v2/m1_red`。

## 二、「明显不需要」最终定义

**仅空 / 纯空白文本**（`is_obviously_no_tool`）。其余一律给工具。理由：窄（不猜语义）、确定性（纯字符串判定）、可辩护（对齐 V5=A，不扩词表当裁决）。运维开关 `EUREKA_TOOL_POLICY=legacy` 逐字回退旧硬门。详见 `p2/impl.md §一`。

## 三、改动（sha256 前后 + 回退）

| 文件 | pre → post sha256 | 改动 |
|---|---|---|
| `session/execution.py` | `5cd25bdf…` → `d77c8f3d…` | L29 import；L1308–1314 `tools = TOOL_SPECS if should_provide_tools(user_text) else None`；`tool_intent` 降为观测（L1638 字段保留） |
| `session/tool_intent.py` | `abb873af…` → `c3546e91…` | 新增 `resolve_tool_policy`/`is_obviously_no_tool`/`should_provide_tools` + 常量（L94–129）；`has_tool_intent` 不变 |
| `test_a1_model.py` / `test_tool_intent.py` | （测试） | legacy 显式化 + default 用例 + policy 单测；`multi_task` 4 例走 legacy 避免 fake 递归 |

- **回退**：`EUREKA_TOOL_POLICY=legacy`（逐字旧门）；场景回退点 = `face-topology §六 B8`「维持硬门（仅异常）」。
- **未回退**：E2 delta_sink/写路、B1 安全阀、B3 release、B9 淘汰（回归全绿佐证）。

## 四、m1–m6 四值

| 判据 | 四值 | 度量 / 证据 |
|---|---|---|
| **m1** 5 步工具任务 5/5 + `tools=None`=0 | **PASS**（机制）；live 亦 5/5 | `p3/green/m1_green`：`5/5`、`tools_none_count=0`；RED `p1/red_v2/m1_red`：`0/5`、`tools_none=6` |
| **m2** 需工具但词表未命中 → 工具可见且可推进 | **PASS**（机制 + live） | `p3/green/m2_green`：`tools_visible=true`、`tool_call=1`、`tool_result_ok=1`；RED `tools_visible=false`；LIVE：`miss_used_tools=2/2` |
| **m3** legacy 逐字旧行为 | **PASS** | `p3/green/m3_legacy`：miss→`tools_none=1`/`tool_call=0`；hit→`tools_present=2`/`tool_call=1` |
| **m4** `tool_intent` 字段可观测 | **PASS** | `p3/green/m4_observable`：字段在；miss→False（工具仍给）；hit→True |
| **m5** E2/B1/B3/B9 回归全绿 | **PASS** | **179 passed**：a1_model 37 / exec 26 / revival 6 / toolintent 92 / e12 8 / txfence 2 / r15 8（`p3/regress_r1b`、`p3/regress_r2`） |
| **m6** live（真模型 deepseek-flash） | **PASS** | `live_v3/live_summary.json`：`miss_tools_offered=true`、`step5_completed=5/5`、`step5_tool_used=5/5`、`step5_tool_feedback=5/5`、`tools_none_observed=0`、`all_requests_have_tools=true` |

## 五、红先证（RED → GREEN）

- **RED**（改前硬门，adapter=`p1/red_v2/`）：m1 `FAIL 0/5`（`tools_none=6`）、m2 `FAIL tools_visible=false`。
- **GREEN**（改后，adapter=`p3/green/`）：m1/m2/m3/m4 全 `PASS`。
- **非恒真**：同一 `b8_probe.py` + 同一 fake runner，改前红、改后绿。详见 `p1/red_first.md`。

## 六、LIVE（m6 · 人类已批 live 窗口）

- 隔离：**专用 prokaryon 核 23480 + 本地录制代理 18480**（无 dev/electron/vite/cdp/api/桥）；**1 固定分片、关闭 autoscaler**（避免 idle_shrink drain 打断在飞 turn）；独立 truth DB `live_v3/truth_b8.db`；offset 140 登记 `OFFSET_REGISTRY.md`（IN USE → RELEASED）。
- 真模型：`deepseek-flash`（密钥只读注入，不打印/落盘）；`F701_MODEL_BASE` 指向本地录制代理，代理**转发真实 DeepSeek API** 并记录请求是否携带 `tools`（V5=A 的判据在「真实请求是否携带 tools」，机制探头无法自证该点，故用录制代理取证）。
- 结果：**MISS 臂 2/2** 词表未命中提示 → 真实请求 `tools` 存在 → 模型主动调用 `f701_echo` → 工具结果回灌（`tool_messages=1`）→ turn `completed`；**STEP 臂 5/5** 完成、5/5 用工具、5/5 工具结果回灌；**全部请求 `has_tools=true`、`tools_none_observed=0`**（`live_v3/provider_requests.jsonl`）。
- 清场：`live_v3/cleanup.json` = kernel `taskkill /PID /T /F` + proxy stopped；**23480/18480 FREE**；**共享 23336/8770/23333/4096 全未触碰**（前后均 FREE）。
- 说明：live 采用非流式（`F701_MODEL_STREAM=0`）以简化录制代理；B8 不涉流式，E2 流式由 m5 回归覆盖。

## 七、残余 / 未闭合

- **token 成本**：`TOOL_SPECS` 现每轮（非空文本，含纯文本与 task 子会话）随请求发送 → prompt token 上升；属 V5=A 接受的权衡，未设为硬门、未量化。
- **子会话也默认带工具**：V5=A 的自然结果（真模型下良性）；`test_a1_model` 的多轮 fake provider 因此对 `multi_task` 4 例显式走 legacy（仅测试夹具问题，非产品缺陷）。
- **并发外部改动**（非 B8）：`session/http_api.py`、`u0_http_bridge.py` 在本叶窗口内被面-B 其它并行叶修改；B8 写面仅 `execution.py`+`tool_intent.py`（+两测试）。`builtin_tools.py`/`router.py`/`model_runner.py`/`config.py`/`u0_kernel_adapter.py`/`public/**` 快照前后同字节。
- **判定 owner ≠ 实现者**：整体 `待独立复核`（本 verdict 不自宣产品终验）。
