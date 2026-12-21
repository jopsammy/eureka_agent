# 通道 B 活测叶 · 核侧 SSE 事件序（Eureka 思考链尾部乱序修复）

- 角色：通道 B 活测叶（live verification leaf）
- 断面时间：2026-12-05 00:15 ~ 00:25（本机）
- 元纪律：已显式召回 `G0-zero-mask-meta-discipline-ritual`（别名 Zero / lelouch），按叶角色执行；未越级宣称全局闭合。
- 三值状态：
  - **阶段 1（隔离核 live SSE 取证）：已闭合（PASS）**
  - **阶段 2（共享核重启到修复版）：未闭合 —— BLOCKED 停手，未重启**（原因见 §3，涉跨支线共享面冻结）

> 本叶只对「核侧 live 事件序」这一闭合单元负责。**未声称 GUI/渲染层已生效**（渲染层需 rebuild，本叶未触碰渲染层）。

---

## 1. 结论摘要

| 项 | 结果 |
|---|---|
| 修复点 | `modules/模块i_EurekaProkaryon/session/execution.py::_flush_reasoning_before_text()`（首个 text 增量前收口 reasoning） |
| 通道 B 判据 | **2/2 长轮 PASS**：`reason_after_text==0` 且 `reason_ended_before_text==true` 且 `reason_not_lost==true` |
| 证据双通道 | SSE 捕获序（`frame_types`）与核真相 DB 序（`db_frame_types`）**逐帧一致**（唯一差异 = SSE 回放窗口未含尾部 `session.terminal`） |
| 共享核重启 | **未执行**：23336 旧核 pid 5504 已在外部 incident 处理中死亡，且 `incident_eureka_death` 组契约 §3 明令**禁止重启共享核 23336/桥 8770** |

---

## 2. 阶段 1 · 隔离核 live SSE 取证（PASS）

### 2.1 运行方式（复用现成探针，未重写）

- 探针：`test_reports/perf_resp_20261130/iso/iso_probe.py`（原样复用；隔离核 23350、真实模型、代码级 deadline、只清自身 PID 树）。
- **关键环境修正**：探针内硬编码的 `PROVIDER="Cherry-deepseek"` / `MODEL_REF="Cherry-deepseek/deepseek-v4-flash"` 已**过期**——当前 `contracts/provider_contract.json` 只暴露 `deepseek` / `eureka-local` 两 provider，`Cherry-deepseek` 已不存在。若照旧跑，分片 worker 在 `ModelRunner.from_provider_contract` 处崩溃：
  `provider_contract_provider_missing: provider 契约中不存在 provider：Cherry-deepseek`
  （已由 `_dbg_shard.py` 独立复现确认，见 §4）。
- 修正方式：**未改原探针**，新增薄驱动 `_run_probe.py`，仅把上列两个常量覆盖为 live 实际值（`start_dev.py` 同源）：
  - `PROVIDER="deepseek"`、`MODEL_REF="deepseek/deepseek-v4-flash"`、`KERNEL_DEFAULT_MODEL="deepseek:deepseek-flash"`、`MODEL="deepseek-flash"`（模型 ID 仍固定 `deepseek-flash`，未换模型）。
- 命令（cwd=`D:\eureka_agent`，`--db/--out` 用绝对路径以避开 server cwd=MODULE_DIR 的相对路径错位）：
  ```
  python test_reports\thinking-chain-anomaly\_run_probe.py --mode on_default --n 2 --n-short 1 \
    --deadline-s 110 --port 23350 \
    --db  D:\eureka_agent\test_reports\thinking-chain-anomaly\live_probe.db \
    --out D:\eureka_agent\test_reports\thinking-chain-anomaly\live_probe.json
  ```
- 输出：`live_probe.json`（每轮 `frame_types`/`db_frame_types`/推理长度）+ 分析 `live_probe_analysis.json`。

### 2.2 每轮事件序摘录与判定

以核真相 DB 序（`db_frame_types`，按 `seq`）为准；SSE 序（`frame_types`）交叉一致。

**轮 long1**（sid `ses_com52ewddzc2okwxf5spfopm`，frames=25）
- `first_text_idx = 14`；`reasoning_indices = [3,4,5,6,7,8,9,10,11,12,13]`；`reasoning.ended idx = 13`
- `reason_after_text = 0` ✅；`reason_ended_before_text = true` ✅；`reason_not_lost = true`（推理长度 SSE=DB=783 字）✅
- 序：session.created → message.user → session.status → **reasoning.started → reasoning.delta×9 → reasoning.ended** → **text.started → text.delta×7 → text.ended** → message.assistant → session.terminal

**轮 long2**（sid `ses_zgb5hemwwuzqzctzbh7rc3mt`，frames=22）
- `first_text_idx = 12`；`reasoning_indices = [3,4,5,6,7,8,9,10,11]`；`reasoning.ended idx = 11`
- `reason_after_text = 0` ✅；`reason_ended_before_text = true` ✅；`reason_not_lost = true`（推理长度 SSE=DB=506 字）✅
- 序：session.created → message.user → session.status → **reasoning.started → reasoning.delta×7 → reasoning.ended** → **text.started → text.delta×6 → text.ended** → message.assistant → session.terminal

**轮 short1**（sid `ses_l3yxdst6exg6lebdyrm75dwv`，frames=6）
- 无 reasoning（`1+1=?` 直答、非流式）；`reasoning_indices=[]`、无 `text.started`（仅有 `part.text`）。
- 按任务约定：**无 reasoning 的轮次跳过该断言并标注**，不计入 PASS 判定。

### 2.3 判定

- 长轮中有 reasoning 者：**2/2 PASS**。
- 全轮 `reason_after_text=0`；`part.reasoning.ended` 均在 `part.text.started` 之前；推理正文未丢失（783 / 506 字）。
- **阶段 1 = PASS。**

> 对照：2026-12-01 的旧证据 `perf_resp_20261130/iso/run_on_default.json` 显示**修复前**的乱序形态（`part.text.started → …text.delta… → part.reasoning.delta → part.reasoning.ended → part.text.delta`，即推理尾部落在正文之后）。本次为修复后，已无该形态。

---

## 3. 阶段 2 · 共享核重启 —— BLOCKED（停手，未执行）

### 3.1 触发停手的硬事实

| # | 事实 | 证据 |
|---|---|---|
| P1 | 开工时 23336 owner = pid 5504、healthz=200（与任务前提一致） | 初始勘察 `Get-NetTCPConnection` + healthz |
| P2 | 执行阶段 1 后复核：**23336 已 DOWN**，pid 5504 进程不存在；连续 2s×多轮轮询恒为 DOWN | `Get-NetTCPConnection -LocalPort 23336`；`Get-Process -Id 5504` 空 |
| P3 | 唯一在跑的核是 **dev-322 / 23658 / pid 36304**，属**他支线 offset 实例**（truth DB 在 `test_reports/instances/dev-322/kernel-data/`），非本默认实例 | `Get-CimInstance` server.py 进程；`runtime_ports_dev-322.json`；`dev-322/bridge/bridge_instance.json`(kernelBaseUrl=23658) |
| P4 | 存在**并行事故组** `test_reports/instances/incident_eureka_death/`（23:53~ 断面，**早于本叶探针**），其 `GROUP_CONTRACT.md §3` 明令：**「禁止：改共享运行期 DB、重启共享核 23336 / 桥 8770 / HSG 8779 / 用户 electron」** | `incident_eureka_death/GROUP_CONTRACT.md:37` |
| P5 | 该事故组已复制真相 DB（`baseline/db/truth_copy.db` ≈110.6MB）证明其在处理共享核/DB | 同目录文件事实 |
| P6 | 默认 dev launcher `start_dev.py --foreground`(pid 7688) 仍在，但默认核未被自动拉起（23336 持续 DOWN） | 进程树 + 轮询 |
| P7 | 保护面仍在：桥 8770(pid 34824)、用户 Electron/API 23333(pid 8568) 存活，本叶**全程未触碰** | 端口复核 |

### 3.2 决策

阶段 2 的**前提已失效**（旧 owner 5504 已死），且任务自带的停手条件「23336 owner 不符 ⇒ 停止并报告，不盲杀」成立；同时 `incident_eureka_death` 事故组对共享核/桥**已冻结并明令禁止重启**。二者叠加为**跨支线共享面冲突**（AGENTS §4.15）。故：

- **未执行 `taskkill`（5504 已不存在，无可杀）；未启动新核于 23336；未触碰 8770/8779/23333/Electron；未向任何共享核发测试 prompt。**
- 本叶**不单方处理**共享核重启，按叶纪律**返回闸门包**给上级/主线程，由主线程与事故组协调（事故解除、且明确由谁以修复版 env 重启 23336）。

### 3.3 供协调方就绪的重启要点（解除冻结后可直接用）

若事故组解除冻结并要求以修复版重启默认核，必须使用**live 实际 provider env**（不能用探针旧常量），否则分片 worker 会因 `provider_contract_provider_missing` 崩溃（§4 已实证）：

```
EUREKA_MODEL_REF=deepseek/deepseek-v4-flash
EUREKA_KERNEL_DEFAULT_MODEL=deepseek:deepseek-flash
EUREKA_PROVIDER_CONTRACT=D:\eureka_agent\modules\模块i_EurekaProkaryon\contracts\provider_contract.json
EUREKA_MODEL_RUNNER=active ; F701_MODEL_STREAM=1 ; EUREKA_DELTA_SINK=1   # DELTA_SINK 使修复的流式路径生效
DEEPSEEK_API_KEY=<从 ~/.config/opencode/opencode.json 读，禁打印>
PYTHONPATH=D:\eureka_agent\modules ; PYTHONUTF8=1 ; PYTHONIOENCODING=utf-8
# 不设 EUREKA_GATEWAY_WRITE_URL → server.py 在 truth_eureka.db 上自起 inline gateway
# 保留侧车：test_reports/logs/prokaryon_kernel_dev-default.json（pid/port/truth_db/owned=true/reused=false）
```
> 注意：`start_dev.build_prokaryon_kernel_env` **不设** `EUREKA_DELTA_SINK`；要让「思考链尾部乱序」流式修复在 GUI 生效，需显式 `EUREKA_DELTA_SINK=1`（否则走非流式单事件路径，修复路径不触发）。
> 侧车 `prokaryon_kernel_dev-default.json` 当前仍为 `pid=23064 / startedAt 2026-12-03` 的**陈旧值**（与 5504 不符）；本叶未覆盖它（重启未发生，不伪造 owned/pid）。

---

## 4. 诊断链（可复用工艺 · 已实证）

隔离核起不来的根因不是修复代码，而是**探针 provider 常量过期**：

1. 首跑 23350：核 `state=not-ready(EUREKA_SHARD_DOWN: 分片 shard-1 就绪协议非法)`，从未进入被测路径（属 BLOCKED，非产品红）。
2. `_dbg_shard.py`（隔离、真 inline WriteGateway、按 PID 杀）复现分片启动，捕获到分片首个 stdout 为空 + stderr 真因：
   `ModelRunner.from_provider_contract → ProviderContractError: provider 契约中不存在 provider：Cherry-deepseek`。
3. 核对 `contracts/provider_contract.json`：providers = `deepseek`(含 `deepseek-flash`/`deepseek-v4-flash`) + `eureka-local`；无 `Cherry-deepseek`。`start_dev.py` 默认 `MODEL_REF=deepseek/deepseek-v4-flash`。
4. 以 `_run_probe.py` 覆盖常量为 `deepseek` 后，分片正常起，2 轮长 + 1 轮短跑通 → 阶段 1 PASS。

产物（均在允许写面内）：`_run_probe.py`、`_dbg_shard.py`、`_analyze_live.py`、`live_probe.json`、`live_probe_analysis.json`、`live_probe.db`。

---

## 5. 资源门与清理核对

| 项 | 结果 |
|---|---|
| 起跑资源门 | avail≈11180MB ≥ 6144MB ✅ |
| 隔离核清理 | 23350 已释放（listeners=0）；无 `shard-dbg`/`23350`/`23351` 残留 Python 进程；探针自报 `still_alive_after_cleanup=[]` ✅ |
| 共享面 | 桥 8770(34824)、API/Electron 23333(8568) 全程在跑、**未触碰**；dev-322/23658 为他支线，**未触碰** ✅ |
| 运行末资源 | **avail 降至 5383MB（<6144 硬门）** —— 外部并行支线（dev-322 / incident 组）加载所致，**非本叶新增**；已停止一切新增负载 ✅ |

---

## 6. 残差（未闭合项，逐条）

1. **共享核未重启到修复版**：因 §3 前提失效 + 事故组冻结。→ 待 `incident_eureka_death` 解除冻结后，由主线程协调方以 §3.3 env 重启 23336；本叶不越级处理共享面。
2. **GUI/渲染层未验证生效**：本叶只验证「核侧 SSE 事件序」；渲染层需 rebuild 后另测。**不声称 UI 已生效**。
3. **陈旧侧车**：`prokaryon_kernel_dev-default.json`（pid=23064/2026-12-03）未随实际 5504 更新，重启发生时由重启方写入权威值。
4. **探针 provider 常量过期**：原 `iso_probe.py` 仍含 `Cherry-deepseek`；本叶以 `_run_probe.py` 覆盖规避、**未改原文件**。建议探针 owner 后续把常量统一到 `deepseek`（属他支线资产）。
5. **诊断残留**：`_dbg_shard.db` 等为可复现证据保留于本目录，无运行期占用。

---

## 7. 复算命令（一跳可达）

```powershell
# 重新跑阶段 1（隔离 23350）
python test_reports\thinking-chain-anomaly\_run_probe.py --mode on_default --n 2 --n-short 1 `
  --deadline-s 110 --port 23350 `
  --db  D:\eureka_agent\test_reports\thinking-chain-anomaly\live_probe.db `
  --out D:\eureka_agent\test_reports\thinking-chain-anomaly\live_probe.json
# 解析判定（输出每轮索引 + PASS/FAIL）
python test_reports\thinking-chain-anomaly\_analyze_live.py
```
