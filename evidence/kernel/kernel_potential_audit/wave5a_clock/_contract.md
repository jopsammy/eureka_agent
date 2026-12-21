# wave5a_clock · 组级基线契约（冻结 v1）

> 中层冻结。两叶不得改本文件；偏差须在 leaf 报告中显式登记。

## 0. 目的
人类质疑波1旧核数字（终止 2.2s / 工具 14s）与体感不符，改**人类轴心端到端**口径，四层拆解：
P（provider 直连）/ O-bare（旧核最小 agent）/ O-eureka（旧核 eureka agent）/ N（新核）。

## 1. 同口径（四臂强制一致）
- prompt 文本逐字：`reply with OK`
- 模型：`deepseek-flash`（v47）。预检已实证：`https://api.deepseek.com/v1` 同时接受 `deepseek-flash` 与 `deepseek-v4-flash`；**本波一律用 `deepseek-flash`**，不得改用 pro。
- 每臂：warmup ×1（`sample_kind="warmup"`，不计入统计）+ valid ×5。tools 例外见 §5。
- 计时起点 = **发出 prompt 的请求发起瞬间**（`time.monotonic()`，紧接 POST 之前）。
- 拒绝：`total_ms` 缺失/超墙/无事件 → `valid=false` + `reason`，不得填 0 冒充。

## 2. 时间定义
| 字段 | 定义 |
|---|---|
| `first_text_ms` | 请求发出 → 首个非空 assistant 文本增量（含 reasoning 内容） |
| `first_content_ms` | 请求发出 → 首个非空 assistant **正文**增量（若与上者同源则相等；须同时记录两者） |
| `prompt_ack_ms` | 请求发出 → `prompt_async` HTTP 返回 |
| `total_ms` | 请求发出 → 会话 idle/terminal（人类"看到回答结束"） |
| P 臂 | `ttft_ms`（首 delta 非空内容）与 `total_ms`（stream 关闭/`[DONE]`） |

## 3. 端口 / 隔离（谁拥有谁清理）
| 叶 | 资源 | 端口 | 隔离 |
|---|---|---|---|
| A | 旧核 `opencode.exe serve` | 4098 | `wave5a_clock/rig/old-xdg/{data,cache,state}`、`wave5a_clock/rig/old-config/opencode/opencode.json` |
| B | 新核 `modules/模块i_EurekaProkaryon/session/server.py` | 23337 | `wave5a_clock/rig/new/truth.db` |
- 禁碰：4096 / 8770 / 23333 / 23336 / dev-58 / 任何非本叶记录的 PID。
- 启动前必须机判本叶端口 FREE；清理只按本叶记录的 PID `taskkill /PID <pid> /T /F`（禁按名）。
- 桥（8773/8774）本波**不启用**：波1 B3/B4 亦为直连核；桥开销归 U0，不属四层拆解。
- 旧核 config 密钥**不得落盘**：写临时 config 时 `apiKey` 必须写 `"{env:DEEPSEEK_API_KEY}"`，密钥只在进程 env 中传递，不打印、不写任何日志。

## 4. 旧核 agent 选中方式
- 先 `GET /agent` 探测可用 agent 名，挑最小主 agent（优先 `build`；若无则 `general`），**O-bare 不得使用 `eureka`**。
- agent 在 **prompt body** 指定：`{"agent": "<name>", "model": {"providerID":"Cherry-deepseek","modelID":"deepseek-flash"}, "parts":[{"type":"text","text":"reply with OK"}]}`。
- O-eureka 同构，`agent="eureka"`。
- 旧核默认 agent（波1 create body={}）实测为 `build`，须在报告中登记"波1 实为默认 agent，非 eureka"这一事实。

## 5. 5 轮工具（人类口径：5 轮全部可见完成）
- prompt（与波1 B8 逐字一致）：`Use the bash tool exactly 5 times, one at a time. Each time run a single command: echo step1, then echo step2, echo step3, echo step4, echo step5. Do not batch them; make one tool call per step.`
- 每臂 2 samples（O-bare / O-eureka 归 A；N 归 B）。
- 逐轮记录：`round`、`tool_call_start_ms`、`tool_call_end_ms`、`round_span_ms`（本轮 end − 上轮 end，首轮从 0 起算）、`model_gap_ms`（本轮 start − 上轮 end）。
- `round_median_ms` = median(round_span_ms)。
- `total_ms` = prompt 发出 → idle。**不得**把 total 说成"单次工具调用"。
- 无工具权限/未触发工具 → `valid=false` + `BLOCKED(<reason>)`。

## 6. 器械自检 + 红先证（强制）
- 器械自检（每臂）：`sid` 非空、`frames>0`、`prompt_ack` 2xx、`first_text_ms` 命中；缺一项 → 该样本 `valid=false`，并在 selfcheck 文件写明。
- 红先证（每臂一次）：以反事实断言（如 `total_ms < 0`、`first_text_ms == -1`）跑 1 样本，**必须 `AssertionError`**；再以正向断言通过。落 `redfirst.json`。
- 会话数/事件帧数/端口 owner 一并落自检文件。

## 7. F40 唯一入口 + 时间墙
- 一切执行经 `test_reports/_harness/test_entry_adapter.py`：
  `--script <probe.py> --script-arg ... --case-timeout-s 240 --whole-timeout-s 290 --approved-overrun --approval-ref wave5a-clock-mandate --stall-s 60 --evidence-dir <本叶证据目录>`
- 脚本内部：单样本 hard deadline ≤25s（工具样本 ≤45s）、stall 检测、`finally` 清理本叶资源。
- 资源门：`avail ≥6144MB`；本进程 RSS <1GB。

## 8. 产物落点
| 叶 | 写面（只此） |
|---|---|
| A | `wave5a_clock/raw/samples_A.jsonl`、`wave5a_clock/raw/leafA.json`、`wave5a_clock/raw/_leafA/**`（自检/红先证/adapter 证据/日志） |
| B | `wave5a_clock/raw/samples_B.jsonl`、`wave5a_clock/raw/leafB.json`、`wave5a_clock/raw/_leafB/**` |

- 禁改：`wave5a_clock/_contract.md`、`wave5a_clock/summary.json`、`wave5a_clock/README.md`、`wave5a_clock/cleanup.json`、`final/REPORT.*`、任何产品/契约/规则文件。
- JSONL 行 schema：
  `{"arm","sample_kind","idx","ts","prompt","model","agent","session_id","first_text_ms","first_content_ms","prompt_ack_ms","total_ms","frames","valid","reason","extra"}`
- `leafA.json` / `leafB.json`：`{arm stats per arm: n_valid, median, p50, min, max, warmup_vs_valid, notes[], tools:{samples[...]}}` + `selfcheck` + `redfirst` 摘要。

## 9. 只读产品 / 不改数
- 产品代码只读；不得为迎合任何结论调整数字、删样本、放宽判据。
- 异常样本必须保留并登记 `reason`。

## 10. 强制召回块（逐字，向下委派必须原样携带）
- skill 名：`G0-zero-mask-meta-discipline-ritual`（别名 Zero / lelouch / suzaku）
- 每个节点显式召回：自身先加载/按该 skill 执行元纪律自查，并在向下委派任何节点时，把本召回块逐字继续传递；未含召回块的委派无效、不得派发；任一节点未召回即视为未执行，须退回重派。
