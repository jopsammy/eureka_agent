# f31 D3 G-SET-API · 器械自检 + 红先证（设置面板 API key MDLT · offset 12）

> 依据：`AGENTS.md` §4.13（器械自检 / 红先证）、§4.15（offset 登记 / 禁可见窗）、§4.16（≤5min / deadline / 资源护栏）、`.trae/documents/20261019_模块0_subagent卡死归因与防卡规范.md`（R1~R6）。
> 证据目录：`test_reports/f31/provider/settings_api/**`。**密钥纪律**：全程只记录长度 / 掩码；`_secret_scan.py` 复核 `exact_key_matches=0 / sk_pattern_files=[]`。

## 一、器械自检四类（观测动作发生性断言）

| 类 | 取法 | 结果 | 证据 |
|---|---|---|---|
| **DOM** | `querySelectorAll('input[type=password]')` 命中数 | **通过**（hits=1；placeholder=`API 密钥`）；注入后助手节点 `.message-assistant .message-content-container` 命中 1 | `dom_anchors.json`、`selfcheck.py`、`l3_validate.json` |
| **注入** | store 值 === `deepseekapi.md` key（页内比较，仅返回布尔）+ 核侧 marker/role 检索 | **通过**（`equal=true, len=35, enabled=true`；user part 含 marker；assistant role part 文本 `OK`） | `machinery_selfcheck.json`、`l3_validate.json`、`log_fingerprints.txt` |
| **进程** | 各口 LISTENING owner（IPv4 全 owner 去重，不用 `-First 1`） | **通过**（5185=18452[dev node]；9345=27528[electron，= runtime_ports.pid]；23345=27528；共享核 4096=21676；桥 8770=5860，均非本树） | `machinery_selfcheck.json`、`cleanup.json` |
| **CDP 口** | 连接口与页面 target | **通过**（连本实例 9345，页面 `http://127.0.0.1:5185/...`，非 baseline 9333） | `machinery_selfcheck.json`、`wait_ready.py` |

**过程/脱离自检**：launcher flags=`0x8000208`（DETACHED_PROCESS|CREATE_NEW_PROCESS_GROUP|CREATE_NO_WINDOW）、`close_fds=true`、`stdin=DEVNULL`、stdout/stderr 重定向到文件、launcher 秒退；就绪由**单发短查**轮询（34.2s，≤150s deadline）。全程无可见窗。

## 二、红先证（两跑制）

| 判据 | RED（反事实，期望 `AssertionError`） | GREEN（正向，期望通过） | 结果 |
|---|---|---|---|
| **key 非空** | 未录入前断言 `store.provider.apiKey` 非空 → **AssertionError（EXPECTED）** | 录入后断言非空 + enabled=true → 通过 | `red.txt` / `green.txt` |
| **L3 助手输出（role 正确）** | 把 user echo（marker 文本）当作 assistant 输出并断言「assistant 输出存在且 ≠ user prompt」→ **AssertionError（EXPECTED）** | assistant role 的 text part 非空且 ≠ user prompt（`OK`）→ 通过 | `l3_red_first.txt` / `l3_green.txt` / `l3_validate.json` |
| **L2 核同步** | run 1（未绑定模型）：断言 `synced/already-synced Δ ≥ 1` → 实际 Δ=0 + `no bound model Δ=1`（FAIL，真实反证） | run 2（UI 绑定模型后）：`already synced Δ=1` 且 `no bound model Δ=0` → PASS | `chain_result.json` / `chain2_result.json` / `log_fingerprints.txt` |

**器械假绿纠错记录（本次实证）**：首版 `prompt_chain.py` 在「任一含 marker 的 text part 出现」即提前退出，把 **user echo** 当成了助手输出（假绿）。`validate_chain.py` 改为按 `message.data.role` 区分 user/assistant，并补 role-correct 红先证；结论随之修正为「assistant `OK` 存在」且归属另判（见 `result.json`）。

## 三、关键日志指纹（原文行）

```
22:33:40 [WARN ] [EurekaAgentService] Eureka session has no bound model; kernel will fall back to its default { sessionId: 'session_1792420001093_0dgh6gppr', model: '' }
22:42:32 [INFO ] [EurekaAgentService] Eureka kernel provider already synced { providerKey: 'Cherry-deepseek' }
22:33:38 [INFO ] [OpenCodeKernelManager] Synced providers to opencode config { ... }
22:33:38 [INFO ] [OpenCodeKernelManager] Kernel config changed, restarting serve { providers: 1 }
```
（全文见 `log_fingerprints.txt`。`start_dev_dev-12.log` 中一行无关 `sk-…` token 已就地脱敏为 `***REDACTED***`。）

## 四、边界

- 未向**共享**全局核配置写入新 key 值（该文件为跨支线共享，超出本任务写面）；因此本测试证明「UI→store→绑定→同步调用」路径，不证明「新 key 传播进共享核配置」。
- `runtime_ports_dev-12.json` 报 kernel=4097，实际共享核监听在 4096（netstat + `/config`）——侧观察，非本任务结论。
