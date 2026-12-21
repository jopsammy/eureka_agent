# S2 扩样 · 方法（同 UI / 同方法 / 同模型 / 同采样节奏）

> 2026-11-19（本地）。S2 = **prokaryon 新核** @24097（`EUREKA_PROKARYON_PORT`；私有 truth DB `per_stack/s2/truth/truth_eureka.db`）+ `start_dev.py --self-iteration`（offset 20001 → vite 25174 / CDP 29334 / api 43334）+ bridge 28771，eureka/Madoka ON，模型 `deepseek-flash`。
> 采样判据与器械**直接复用 S1**（`s1_scale/METHOD_FIXED.md` + `ui_unblock/METHOD.md`），未改判据；每 case 仍经唯一入口 `test_reports/_harness/test_entry_adapter.py`。
> 只读产品；未改 `modules/**`、`public/**`、`cherry-studio-v1.9/**`、`final/REPORT.*`。

## 0. 结论先行（三值）

| 端点 | n | p50 | p95 | 状态 |
|---|---|---|---|---|
| **H1** 发送→首字可见 | 0 | — | — | **BLOCKED(ui_precondition_agent_model_unbound)** |
| **H2** 发送→完成可见 | 0 | — | — | **BLOCKED(ui_precondition_agent_model_unbound)** |
| **H4** 点击停止→终止可见 | 5 | **1068.9 ms** | 1131.4 ms | **OK**（内核侧 5/5 `terminal_reason=interrupted`） |

- H1/H2 不是「慢」，而是**渲染层前置未满足**：该栈 cherry 数据面未绑定模型，聊天面板显示「Eureka Agent 未绑定模型 / 请在设置→服务商（Provider）中配置模型」，任何回合都**不挂载 `.message-assistant` 节点**（body 恒 671 字），首字无从可见。
- 同批 3 条真实回合在内核真值面**已正常完成**：user→assistant（"OK"）**681 / 855 / 867 ms**，落 `terminal_reason=completed` → 与「内核内新核 ~0.69–0.95 s」吻合；阻塞纯在渲染前置。
- H4 逐样本 D_total：902.8 / 1068.9 / 1095.6 / 1038.9 / 1140.4 ms；`stop_seen→click` 1525.7–1659.5 ms。5/5 内核会话 `row_delta={user:1, assistant:0}` + `terminal_reason=interrupted`（assistant 行未提交即中止）。
- 与 S1 同 UI 差：H4 p50 1068.9 vs 1602.0 → **−533.1 ms**（仅 H4 可同口径比）。

## 1. 前置核对（本栈实测）

| 项 | 结果 |
|---|---|
| bridge `/healthz` | **200**（`EurekaU0Bridge/1.0`） |
| bridge `kernelBaseUrl` | **http://127.0.0.1:24097** ✓ |
| prokaryon sidecar | `per_stack/s2/kernel-logs/prokaryon_kernel_s2.json`：pid/port/base_url/truth_db 均指向私有核与私有 DB ✓ |
| `POST /session`（内核） | **201/200 可建**（需 `{agent, model:{provider, model_id}}`） ✓ |
| UI `#/agents` + textarea | 可达（`textareas=1`） ✓ |
| Madoka | 真实 UI 开关置 ON（`madokaEnabled=true`）✓ |
| **provider/model/apiKey（Cherry 渲染面）** | **未绑定** → H1/H2 前置阻断（见 §3）|

## 2. 采样流程（与 S1 一致）

1. boot keeper：`launch_stack_v2.py --stack s2 --keep` → `per_stack/s2_ready.json`（本轮 ~28–34 s）。
2. adapter cases（串行）：h1h2 A `n=11 start=100`（2 warmup）→ h1h2 B `n=10 start=200` → h4 `n=5 start=0`。
3. 每样本：新建会话（activeSessionId 变化 + 800 ms）→ 安装 MutationObserver（baseline=`.message-assistant` 数）→ native setter 填 `.inputbar textarea` → 点 `.inputbar .icon-ic_send` → 等首字（≤30 s）→ 等完成（≤30 s）→ 1.5 s 节流 → 核 `GET /session/<sid>/message` 行数核对（user +1 / assistant +1）。
4. H4：等 `.inputbar` 作用域内可见 `lucide-circle-pause` → 运行至 send+2000 ms → 新鲜 rect 中心 CDP 鼠标点击 → stop 消失 + 尾稳定。
5. finally：写 `s2.stop`，按 keeper/`s2_boot.json` 记录 PID 树 `taskkill /PID /T /F`；共享 4096/8770/23336/23333 不触碰。

## 3. 本轮器械修正（中途发现，均为仪器缺陷，非产品判据变更）

- **FIX-1 `GET /session` 解析**：prokaryon 列表行字段为 `session_id`（opencode 为 `id`），旧 `kernel_sessions()` 只认 `id` → 全部样本落 `UNDECIDABLE(kernel_unavailable)`、行数核对失效。已改为 `id or session_id`；修复后 H4 5/5 完成行核对（`user+1`）。
- **FIX-2 `POST /session` 预检体**：prokaryon 要求 `{agent, model:{provider, model_id}}`，空体 400；预检改为 `{"agent":"eureka","model":{"provider":"deepseek","model_id":"deepseek-flash"}}`，通过。
- **FIX-3 资源门**：S2 栈起来后系统 avail 落到 5776 MB（< 6144 硬门），首个 adapter 直接 `BLOCKED(resource_avail_low)`。经人类授权的内存纾困（`--mem-cleaner` WinMemoryCleaner，非阻断语义）把 avail 抬到 7116 MB 后放行，**未下调 `avail_floor_mb`**。
- 未改任何 H1/H2/H4 的判定语义。

## 4. 时间墙与证据

- 适配器：`case ≤290 s`、`whole ≤295 s`、`step ≤30 s`、`stall ≤30 s`、`--approved-overrun --approval-ref wave5b-s2-scale`；probe 内 `threading.Timer` 代码级 watchdog（`--wall`）。
- 协调器整轮 `≤1500 s`；外层 `subprocess.run(timeout)` 仅作第二层。
- 证据：`s2_scale/f40_runs/{h1h2_a,h1h2_b,h4,h4_retry}/**`、`raw/*.json`、`kernel_aux.json`、`preflight.json`、`samples.jsonl`、`summary.json`、`cleanup.json`、`runner.log`。

## 5. 清理

- 自有 5 口（24097 / 25174 / 29334 / 43334 / 28771）全部 FREE；`own_all_free=true`。
- 共享 8770 / 23336 运行前后 owner 未变（`shared_touched_by_runner=[]`）；未触碰 4096/23333。

## 6. 残留 / 未闭合

1. **H1/H2 需先补渲染面 provider/model 绑定**（同一 UI、同一方法复跑即可），本轮不伪造数值。
2. H4 的「尾稳定」腿在本栈为空文本（无渲染）→ 属**弱判据**；但输入栏真实停止键点击 + 内核 `interrupted` 双证据成立。
3. 首回合冷启动口径未与 S1 对齐（本轮 H1/H2 无有效样本，无可比 warmup）。
4. 内核 aux 681/855/867 ms 是**真值面时间戳**，不作 H1 端点替代。
