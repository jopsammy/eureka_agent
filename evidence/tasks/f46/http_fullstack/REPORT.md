# f46 P5c-httpfull · HTTP 全栈端到端尝试报告（FC9）

> 角色：f46 lead 拉起的 **HTTP 全栈端到端尝试叶（general，叶角色）**；不自闭合，完成后返回 f46 lead。
> 召回：本节点已显式加载并召回 `G0-zero-mask-meta-discipline-ritual`（Zero/lelouch），按「叶」执行。
> 边界：仅写 `test_reports/f46/http_fullstack/**`；未改产品代码、测试文件、conftest、`.eureka/**`、`public/**`、`current-note.md`。

## 一、结论（四值）

**HTTP 全栈 = PASS**（FC9 在真实 `server.py` HTTP 路径上成立：on 含提示 / off 不含）。

- 本次为「尽量做、非唯一通道 B」的探索项；已成功走通真实 HTTP 全栈，**不宣称 f46 整体闭合**。
- adapter 与脚本结论一致：`adapter_status=PASS`、`case_verdict=PASS`、`verdict_conflict=false`、`exit_code=0`。
- 无 BLOCKED：两臂均进入被测路径并观测到真实模型请求。

## 二、路径类型（明确记录）

**真实 HTTP 全栈 prokaryon（非 in-process、非纯单测）**：

- 起真实 `modules/模块i_EurekaProkaryon/session/server.py` 子进程：inline gateway + exec router + 真实 `aep.shard_worker` 分片子进程（`AEP_MODE=fixed / AEP_MIN=AEP_MAX=1`）；
- 经真实 HTTP `POST /session`（`agent=eureka`, `model={provider:capture, model_id:capmodel}`）→ `POST /session/:id/prompt`（`{"text":"hello"}`）驱动；
- `EUREKA_PROVIDER_CONTRACT` 指向本地 capture provider（OpenAI 兼容，`/chat/completions`），捕获实际模型请求体；
- 两臂（on / off）各起独立 server 子进程；每臂结束按自身 PID 树 `taskkill /T /F` 清理。

## 三、判据与结果（FC9）

| 项 | ON（`EUREKA_SYSTEM_HINT=on`） | OFF（`EUREKA_SYSTEM_HINT=off`） |
|---|---|---|
| server state（stdout） | `ready` | `ready` |
| `/healthz` | 200 ready | 200 ready |
| `POST /session` | 201 | 201 |
| `POST /session/:id/prompt` | 202 | 202 |
| capture 收到请求数 | 1 | 1 |
| 请求路径 / model / stream | `/chat/completions` / `capture-model` / `false` | 同左 |
| `messages[0].role` | `system` | `system` |
| system 长度 | 89639 | 89614 |
| 是否含环境提示 | **是** | **否** |
| 会话终态 | `terminal` | `terminal` |

- 环境提示文本（本机实测，UTF-8）：`本系统属于 windows 系统，是中文系统。`
- ON system 尾部逐字：`...</available_skills>\n\n本系统属于 windows 系统，是中文系统。`
- OFF system 尾部逐字：`...</available_skills>`（无提示块）
- 六项 checks 全 true：`on_capture_ge_1` / `off_capture_ge_1` / `on_first_role_system` / `off_first_role_system` / `on_system_contains_hint` / `off_system_absent_hint`。

## 四、启动日志旁证（`EUREKA_KERNEL_LOG_PATH`）

`startup_log_on.txt`：
```
system_hint: enabled=True os=windows chinese=True text='本系统属于 windows 系统，是中文系统。'
[exec] listening http://127.0.0.1:9112 shards=1 state=ready
```
`startup_log_off.txt`：
```
system_hint: enabled=False os=windows chinese=True text=None
[exec] listening http://127.0.0.1:9130 shards=1 state=ready
```

## 五、正式执行（经唯一入口适配器）

权威 run（`run_20261203T093312Z`）：

```
D:\miniconda3\python.exe test_reports\_harness\test_entry_adapter.py `
  --script D:\miniconda3\python.exe `
  --script-arg D:\eureka_agent\test_reports\f46\http_fullstack\http_fullstack_capture.py `
  --cwd D:\eureka_agent `
  --evidence-dir test_reports/f46/http_fullstack/run_20261203T093312Z `
  --case-id f46-P5c-httpfull --case-timeout-s 120 --whole-timeout-s 120 --avail-floor-mb 6144 --parallel 1
```

- 结果：`adapter_status=PASS`、`case_verdict=PASS`、`verdict_conflict=false`、`exit_code=0`、`wall≈3.1s`。
- 资源：`avail` 前 ≈12852.8MB → 后 ≈12811.7MB（≥6144MB）；脚本 RSS ≈35.9MB（≤1024MB）；`orphans=[]`。

> 历史（透明记录）：首跑 `run_20261203T093230Z` 因**脚本自身判定分支 bug**（成功路径未置非-UNDECIDABLE 状态，导致 on 臂被提前判 UNDECIDABLE，empty reason）而以 `exit_code=4` 结束。该臂证据本身已显示 on 捕获到含提示的 system；修复脚本后重跑得上表 PASS。该首跑仅作调试留痕，**不是**产品红。

## 六、证据文件

目录：`test_reports/f46/http_fullstack/`

- `http_fullstack_capture.py` — 采集脚本（代码级 deadline + 资源断言 + finally PID 树清理）。
- `capture_on.json` / `capture_off.json` — 两臂证据（server 端口/state、healthz、session、prompt、capture 请求数、messages 角色、system 是否含提示、system 长度/尾部、清理记录）。
- `http_fullstack_result.json` — 汇总（checks / verdict / reason / 资源读数 / tmpdir）。
- `startup_log_on.txt` / `startup_log_off.txt` — 核启动日志（`system_hint:` 行）。
- `run_20261203T093312Z/` — 适配器 run-scoped 证据：
  - `f46-P5c-httpfull/result.json`（单案终态）、`.../case_result.json`（脚本四值）、`.../phases.jsonl`、`.../preflight.json`、`.../time_wall.json`、`.../resources.json`、`.../orphans.json`、`stdout.log`、`stderr.log`。
  - `summary.json`（聚合）、`adapter.log`。

> 注：证据 JSON 以 UTF-8 写入；在部分中文控制台用默认代码页查看会显示乱码，但文件内容与上述逐字一致（已用等值断言复核：`on_tail.endswith(期望文本)=True`、`期望文本 in off_tail=False`）。

## 七、清理与资源

- 每臂 server 子进程（含其分片子进程）按**自身根 PID** `taskkill /T /F` 精确清理（`cleanup.method=taskkill`）。
- 适配器 `orphans.json` = `{"orphans": []}`；跑后核对了 `python.exe` 中 `server.py` / `aep.shard_worker` / `f46_httpfull` 无残留进程。
- 未触碰共享核/桥、人类 Cherry；未按进程名全局杀。
- 临时目录 `C:\Users\jopsa\AppData\Local\Temp\f46_httpfull_5txmxp1u\`（truth DB / contract / kernel log）为本次 run 产物，保留（不影响工程树）。

## 八、未闭合 / 边界（如实）

- 本叶只证 **FC9 的 on/off 二态**在**真实 HTTP 全栈**请求体上成立；不覆盖 FC1–FC8、FC10–FC13（检测矩阵、配置优先级、缓存失效、作用域、持久化、回归等）——归其他叶/单测。
- 使用本地 capture provider，不依赖真实 DeepSeek；因此不含真实模型回答行为。
- 会话级 `agent=eureka` 默认路径；未覆盖治理三族 / 自定义 agent / `scope=all`。
- 本叶**不宣称整体闭合**；整体闭合由 f46 lead 汇总裁决。
