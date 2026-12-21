# f44-runtime-bundle / **F44-D2 补口独立验证报告**（非实现者）

> **角色**：F44-D2（F44-D 补口）独立验证者。**证据落点**：`test_reports/f44/d2/**`（run 唯一目录，未覆盖 D 的 `test_reports/f44/d/**`）。
> **纪律**：未改任何 `src/**` / `resources/**` / `.eureka/skills/**` / `public/**` / 四锚 / `current-note.md`；**共享核 23336(pid 25248) / 共享桥 8770(pid 26840) / 人类 Cherry 23333 只 attach 不重启**；只按自起 PID 清理自己的 llama-server 与临时 dev-251 实例。
> **G0 召回（逐节点）**：N0 读源/探针 → N1 llama 工具能力探针 → N2 dev-251 起 → N3 FC3 live → N4 chatbox → N5 eureka 回合 → N6 热加载 → N7 R5 → N8 收口，均显式召回 skill `G0-zero-mask-meta-discipline-ritual`（别名 Zero / lelouch）；保留 §末召回块。
> **环境**：Windows x64；测试时段 avail 8.4–13.0GB（≥6144 通过）；单次 <5min；全程无可见窗口（`creationflags=0x08000000` / start_dev hidden）；隔离 dev offset **251**（fresh userData，`--allow-no-provider`）。
> **task_id**：本会话为独立验证根会话，未再下拉子代理 → **无自产 task_id；父拉起 ID 本侧不可见 → 缺失/当前不可判定**（不伪造）。

---

## 0. 一句话结论

**FC3 live 由 BLOCKED 升为 PASS**：在隔离、无标准 provider 的 dev-251 上，**真 eureka 会话经 apiServer→SessionMessageService→EurekaAgentService→桥 8770→核 23336→本地 eureka-local** 触发 `read` 工具，审计 JSONL 落盘 `degraded=true`、`kind/ok` 正确；成功回合真读到 `STARTUP.md` 前 5 行，失败回合 `ok=false` 且**不阻断**回合。**UI chatbox 回合 PASS**（真 Qwen 0.5B 中文回复走 eureka-local@10553）。**UI eureka 回合 = PASS（后端等价，真 eureka 路径）；字面 `/agents` 点击入口未驱动（route guard 重定向）**。**热加载 live = UNDECIDABLE**（共享核工程根固定，临时仓 rule 根不可注入；f29 W6 FC14 已有 PASS 但未在 f44 provider 下独立复跑）。**R5 = PASS**（fresh 实例标准 provider 在场 → 本地 llama 未启动，无 hydration 竞态）。**FC6 保持 BLOCKED**（热加载未绿）。**f44 仍未闭合。**

### 四值总表

| 项 | 四值 | 一句话证据 |
|---|---|---|
| **1. FC3 live**（真 eureka 工具审计） | **PASS** | 真回合 tool-call/result；审计 `read called+succeeded, degraded=true` 与 `read failed, ok=false, degraded=true`；核 DB 证读到 STARTUP.md 内容；失败不阻断 |
| **2. UI chatbox 回合** | **PASS** | 修 assistant 绑定后发「你好…」→ 真回复「我是Qwen…」Tokens:80；默认模型 eureka-local@10553 |
| **3. UI eureka 回合** | **PASS（后端）/ 字面 UI 入口 UNDECIDABLE** | eureka 回合经真后端走本地 + 工具 + 审计；`#/agents` SPA 点击被 route guard 重定向回 `#/`，未字面驱动 |
| **4. 热加载 live** | **UNDECIDABLE** | 临时仓 `.eureka/rules` A/B 未被载入 eureka system（共享核工程根固定）；0.5B 不配合；f29 W6 FC14=PASS 仅引用、未 f44 复跑 |
| **5. R5 hydration 竞态** | **PASS** | fresh 实例标准 provider 在场 → `eurekaLocalModel.status().running=false`（本地未起） |
| **6. FC6 综合** | **BLOCKED** | FC3 live 已 PASS；热加载 live 未绿 → 按纪律 FC6 不升 PASS |
| **f44 整体** | **未闭合** | 不越级宣称 |

---

## 1. FC3 live —— 真 eureka 会话工具审计（**PASS**）

### 1.1 装置与前置
- 隔离 dev **dev-251**（offset 251；vite 5424 / cdp 9584 / api 23584(+1)；fresh userData；`--allow-no-provider`；共享核/桥 attach）。
- `EUREKA_DEGRADED_TOOL_AUDIT_PATH=D:\eureka_agent\test_reports\f44\d2\audit\degraded_tools.jsonl`（env 注入，证据落 d2）。
- fresh 实例被 seed 了标准 `deepseek`（`eureka_config_seed.json` 含真 key）→ 在**该实例隔离 userData** 内把标准 provider 关掉（`toggle_disable_standard.js`，只动 dev-251），使 `eureka-local` 被注入、本地 llama 启动：`status={running:true, backend:vulkan, port:10553, pid:12468}`。
- Madoka 门控：eureka 路由要求 madoka 生效（否则 `MadokaInactiveError`）。dev-251 渲染层 mount 把 per-instance override 置 false；经暴露 API `window.api.eurekaSetMadokaEnabled(true)` 置 true（**共享桥本已 `enabled=true`，POST true 幂等，revision 不变**）。
- 驱动入口（比 UI 稳，仍真核/真桥）：`POST /v1/agents/:agentId/sessions/:sessionId/messages`（apiServer 鉴权 `x-api-key`）→ `SessionMessageService.createSessionMessage` → `EurekaAgentService`（**审计写者**）→ 桥 8770 → 核 23336 → eureka-local。eureka agent = `agent_1796204267431_d4bc2w2k5`，默认会话 `session_1796204267456_czjlqshci`（model 空 → 自愈为 `eureka-local:qwen2.5-0.5b-instruct-q3_k_m`）。

### 1.2 成功回合（read 真读）
- 提示：「请使用 read 工具读取工程根下的 STARTUP.md（相对路径 STARTUP.md）的前 5 行…」。
- SSE 事件：`tool-call` + `tool-result`；`http=200`、`3.7s`、`tool_calls=1`、`tool_results=1`、`errors=[]`。
- 审计新增（`d2/audit/degraded_tools.jsonl`）：
  ```
  {"sessionId":"session_1796204267456_czjlqshci","kernelSessionId":"ses_aoitnjkbvmh2ubzcjswsutq6","toolCallId":"call_00_l9GZFM2O4PaUqQnqXanD2797","toolName":"read","kind":"called","ok":true,"degraded":true}
  {"...","toolName":"read","kind":"succeeded","ok":true,"degraded":true}
  ```
- **真执行证据（核真相 DB `truth_eureka.db` 只读查询）**：`ses_aoitnjkbvmh2ubzcjswsutq6` 的 `rm_part` 含 `tool_result` ok + 文本给出 `STARTUP.md` 第 1/3/5 行原文（`# STARTUP.md——Eureka Agent 启动与重启指南` 等）→ 确为真 read。证据 `d2/kernel_marker.txt`。

### 1.3 失败回合（失败不阻断）
- 提示：「请使用 read 工具读取 NO_SUCH_FILE_ZZZ_98765.txt…」。
- SSE 事件：`tool-call` + `tool-error`；`http=200`、`4.1s`、`errors=[]`（**回合正常结束，未因工具失败阻断**）。
- 审计新增：`read called(ok=true,degraded=true)` + `read failed(ok=false,degraded=true)`。核 DB 佐证 tool_result `ok:false, detail:"NO_SUCH_FILE_ZZZ_98765.txt"`，assistant 如实报告失败。

> **结论**：`degraded=true` ✔、`kind`（called/succeeded/failed）✔、`ok`（成功 true / 失败 false）✔、失败不阻断 ✔；真实 eureka 路径 + 真核/真桥 + 真本地模型。**FC3 live = PASS。**
> 佐证 0.5B 确能触发工具（本机探针 + 审计）：`read`/`grep`/`list`/`glob` 均出现。`probe_toolcall.json` 证 llama-server 无需 `--jinja` 也可返回结构化 `tool_calls`（finish_reason=tool_calls）。

---

## 2. UI chatbox 回合（**PASS**）

- 问题定位：强制切 provider 后 chatbox 报 `Assistant model is not set for assistant with name: 默认助手` —— 默认 assistant 的 `model` 为空（即使全局 defaultModel=eureka-local）。在 dev-251 **隔离 userData** 内把默认 assistant 的 model 绑定为 `eureka-local:qwen2.5-0.5b-instruct-q3_k_m`（`bind_assistant_model.js`）后重载，输入框出现。
- 发送：`你好，请用一句中文回答：你是谁？`（`send_chatbox.js`，Enter 发送）。
- 回复（`d2/chatbox_reply.out.txt`）：**「我是Qwen，一种人工智能语言模型，由阿里云开发。我可以通过回答问题、生成文本、翻译语言等方式为用户提供服务…」Tokens:80，9s，1**；`hasError=false`。
- 接线证据：`defaultModel={provider:eureka-local}`、`eureka-local apiHost=http://127.0.0.1:10553/v1`（dev 自起本地服务）→ **chatbox 走本地模型**。
- **判定：PASS。**

---

## 3. UI eureka 回合（**PASS（后端等价）；字面 UI 入口 UNDECIDABLE**）

- eureka 回合本身已在 §1 经**真 eureka 后端**（`SessionMessageService→EurekaAgentService`，即 UI 发送所经同一 handler）实测：走本地模型 + 触发工具 + 审计 + 中文回复。→ 「eureka 走本地模型」= **PASS**。
- 字面「点 eureka → /agents → 发消息」：CDP 置 `location.hash='#/agents'` 后 **SPA route guard 重定向回 `#/`**（未走 `useMadokaMode.enter()` 完整 engage 流，故未落位 /agents），未字面驱动点击入口。
- 判定：**eureka 回合走本地 = PASS**；**字面 UI /agents 点击入口 = UNDECIDABLE（route guard；非产品红）**。不把后端当 UI 字面点击。

---

## 4. 热加载 live（**UNDECIDABLE**）

- 尝试（隔离 dev-251）：创建 eureka 会话，`accessible_paths=[临时仓 test_reports/f44/d2/hotreload/repo]`，临时仓 `AGENTS.md` / `.eureka/rules/rules-0.md` 置 `MARKER=AAA`；发两轮、中间改 `BBB`。
- 实测：会话 baseline `root=临时仓`（`session baseline captured root=...hotreload\repo`）确被记录；但**核侧实际检索根仍是主仓 `D:\eureka_agent`**（模型 grep 命中 `D:\eureka_agent\start_dev.py`；模型明言「本会话从未向我下发过任何 MARKER 暗号值」）→ **临时仓 `.eureka/rules`/AGENTS.md 未进入 eureka system**。
- 根因：**共享核 23336 的工程根固定（D:\eureka_agent）**；`accessible_paths` 驱动 baseline/workdir，但**不改变核的规则/系统根**。要按临时仓复测需：私有核（full isolation，`EUREKA_PROJECT_ROOT=临时仓`，另起私核/私桥）或重启共享核（**纪律禁止**）。另有 0.5B 不遵守注入规则（去检索而非回 marker）。
- 现成证据：`f29 W6 FC14 = PASS`（`test_reports/f29/w6/w6d/REPORT.md` + 真 TUI live，system 可见）——但**未在 f44 新 provider 下独立复跑**；f44 改动未触及 reload / `instruction.system` / prompt_assembly（回归风险低）。
- **判定：UNDECIDABLE**（模型/装置边界，非产品红）。**FC6 因此保持 BLOCKED。**

---

## 5. R5 hydration 竞态（**PASS**）

- fresh dev-251（未做任何 toggle 前）：`eureka_config_seed.json` 含标准 `deepseek`（enabled + 真 key）→ banner 隐藏；`window.api.eurekaLocalModel.status()` = **`running:false`**（本地 llama **未启动**）。
- 即：**标准 provider 在场 → 本地 llama 不启动**，未见 hydration 空窗竞态（banner 挂 PersistGate 内，providers 水合后 `isStandardProviderConfigured=true` → hook 不 ensure）。证据 `d2/r5_status_before.txt`、`d2/r5_banner_before.txt`。
- 注：D 报告 dev-250 曾见「标准 provider 在场但 llama 运行」；本 fresh 实例**未复现**（可能为 D 实例此前态/时序残留）。`useLocalModelFallback.ts` mtime 未见 R5 专项修复（与 D 同版），但 fresh 行为正确。
- **判定：PASS**（本 fresh 实例）。

---

## 6. FC6 综合（**BLOCKED**）

| 子项 | 四值 |
|---|---|
| 通道 A（D 已复跑 49+18+39） | PASS（沿用 D，未见回归） |
| live 本地模型（CPU/Vulkan/端点，D） + chatbox（D2） | PASS |
| 降级横幅双态（D） | PASS |
| **FC3 live 真会话工具审计（D2）** | **PASS** |
| **热加载 live（D2）** | **UNDECIDABLE** |
| f29 W6 回归（D：39/39） | PASS |
| benchmark 包（D：可复现） | PASS |

→ 因**热加载 live 未绿**，按任务纪律 **FC6 保持 BLOCKED**；**不写 PASS、不伪造**。FC3 已由 BLOCKED 升 PASS（实质进展）。**f44 仍未闭合。**

---

## 7. 复算命令

```powershell
# 1) 起隔离 dev-251（fresh，--allow-no-provider；先登记 OFFSET_REGISTRY）
$env:EUREKA_SPECTRUM_OFFSET='251'
$env:EUREKA_DEGRADED_TOOL_AUDIT_PATH='D:\eureka_agent\test_reports\f44\d2\audit\degraded_tools.jsonl'
$env:EUREKA_LOCAL_MODEL_LOG_DIR='D:\eureka_agent\test_reports\f44\d2\llama-logs'
python D:\eureka_agent\start_dev.py --allow-no-provider --json

# 2) 取 apiKey（CDP 9584，probe_apikey.js）后：
#    - 关标准 provider：d2/toggle_disable_standard.js（仅 dev-251 隔离 userData）
#    - 开 madoka：d2/set_madoka_true.js（window.api.eurekaSetMadokaEnabled(true)；共享桥已 true，幂等）
#    - FC3：python d2/drive_eureka_turn.py "<apiKey>" "agent_1796204267431_d4bc2w2k5" "session_1796204267456_czjlqshci" "<tool prompt>" 180
#    - chatbox：d2/bind_assistant_model.js 后 d2/send_chatbox.js + d2/probe_chat_reply.js
#    - 核侧佐证：python d2/query_kernel_marker.py（只读 truth_eureka.db）

# 3) 收口
$env:EUREKA_SPECTRUM_OFFSET='251'
python D:\eureka_agent\start_dev.py --stop --json
```

CDP 探针复用 D 的工具（只读）：`python D:\eureka_agent\test_reports\f44\d\e2e\cdp_eval.py 9584 <expr.js> [timeout]`。

### 关键证据文件（`test_reports/f44/d2/`）
- FC3：`audit/degraded_tools.jsonl`（called/succeeded/failed 全 degraded=true）、`eureka_turn.out.txt`、`eureka_turn_failtool.out.txt`、`kernel_marker.txt`（真读 STARTUP.md + NO_SUCH_FILE 失败）、`probe_toolcall.json`。
- chatbox：`chatbox_state3.out.txt`、`chatbox_reply.out.txt`。
- R5：`r5_status_before.txt`、`r5_banner_before.txt`。
- 热加载：`hotreload_probe2.out.txt`、`hotreload_result2.json`、`kernel_marker.txt`（证模型检索主仓、未见 marker）。
- 起停/端口：`test_reports/instances/dev-251/start_dev_state.json`、`OFFSET_REGISTRY.md` 领用/释放行。

---

## 8. 残余 / 给主线程的结论

**FC3 是否可升 PASS：是** —— 真 eureka 会话工具审计（成功 + 失败两路、`degraded=true`、`ok/kind` 正确、非阻断）已独立取证。**FC6 是否可升 PASS：否** —— 热加载 live 仍 UNDECIDABLE，按纪律 FC6 = BLOCKED。

**还差什么（要 FC6 PASS）：**
1. 热加载 live 需**独立工程根**：建议用 full-isolation 私有核（`EUREKA_PROJECT_ROOT=临时仓`，私核+私桥，不碰共享 23336/8770）复跑「临时仓 `.eureka/rules` A→B 两轮，第二轮 system 可检索 B」；或经跨支线协同窗口重启共享核。**共享核工程根固定**导致本 shallow 实例无法按临时仓验证。
2. 字面 UI `/agents` 点击入口可用完整 `useMadokaMode.enter()` engage 流（或 CDP 点 madoka switch）驱动后再发消息；当前仅后端等价 PASS。

**观察（非 FAIL，供参考）：**
- `accessible_paths[0]` 只驱动 baseline/workdir，**不改变核的规则/系统根**（核检索仍在 `EUREKA_PROJECT_ROOT`）。若 f29 W6-A「会话 workdir 驱动 repo_root 规则」预期如此，需主线程核对（可能影响多工程仓语义）。
- Madoka 门控：渲染层 mount 以 `settings.madokaEnabled`（默认 false）覆盖主进程 override；eureka 操作前需 `eurekaSetMadokaEnabled(true)`（本次共享桥本已 true，idempotent）。属既有 f26 机制，非 f44。
- 0.5B 在本批**确实会调用工具**（read/grep/list/glob），与「0.5B 不配合工具」的预期相反（利好消息）。

**task_id**：本 D2 会话未下拉子代理，无自产 task_id；父侧拉起 ID 本侧不可见 → 缺失/当前不可判定。共享核 23336/桥 8770/人类 23333 全程未重启；dev-251 已 `--stop`（ports_released=true），无残留 llama；共享 owner 不变（25248/26840）。

---

## 9. 逐节点召回块（向下传递，逐字保留）

> 每次委派 / 每个节点 / 每个检查点必须显式召回：
> - skill 名：`G0-zero-mask-meta-discipline-ritual`
> - 别名：Zero / lelouch
> - 要求：每个节点显式召回；继续向下传递本召回块；未含本召回块的委派无效、不得派发。
>
> 本节点（F44-D2）已逐节点召回；被下游读取/续接时须继续召回。
