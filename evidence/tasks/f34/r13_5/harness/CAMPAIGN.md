# R13.5 · 叶 P6 预注册：single-tier 因果臂 campaign

> 冻结时间：2026-11-13（跑前写死）。依据 `R13_5_GUIDE.md` §5/§6/§7/§9/§10 + `contract.md` + `arms.json` + `hypotheses.json` + `metrics_schema.json`。
> **本文件不因结果改判据。** 探测模式只产异常候选；结论走红归因锚 + 先红后绿。

## 0. 范围与前置

- 只跑 **single tier**。不跑 7 tier。不改产品代码 / public / cherry / U0 / N++ 默认。
- A0-wiring 已 PASS：`wiring_fix/wiring_audit_post.json`（W-A..W-E 全 true；red FAIL / green PASS 非恒真）。
- 端到端真 turn 已 PASS：`provider_fix/e2e/e2e_result.json`（sid `ses_dnsu6mklcled52cnu2zupzq5`，cleanup PASS，old kernel 404）。
- 只写 `test_reports/f34/r13_5/**`。共享核 4096 / 桥 8770 / 人类 Cherry 23333 **只读、不重启**。
- 独立实例 dev-51（offset 51：vite 5224 / cdp 9384 / api 23384）。**B-old 与 B-new 是两次独立起栈**，禁止同实例切 arm。
- 资源门：avail ≥ 6144MB；本进程 RSS < 1GB；单 case ≤120s、whole ≤120s、step ≤30s、stall 30s；总 ≤60min。
- key 只从 `~/.config/opencode/opencode.json` 只读进内存/子进程 env，不打印、不落盘、不进 argv。

## 1. 测量对象与判据（与 contract 一致）

- 恒等式（逐样本）：`B_render = frame_to_stream + stream_to_store + store_to_commit + commit_to_ui`（同 probe `r11_segments` 语义）。
- 未归属 = 逐样本 `|B_render − sum(4 段)|`；取该 arm 的**最大**值；**>30ms ⇒ 该 arm `UNDECIDABLE`**。
- 分析必须逐样本段分解 + p50/p95；**禁止 p50 相加冒充逐样本分解**。
- 缺失字段 = `null` + `null_reason`；**禁止填 0**；ESTIMATE 不得写成 MEASURED。
- `A_main = t_frame_emit − t_decide`（F34 语义）。
- `A_main_kernel` = U0 bridge `/healthz.kernel_timing.last.a_main_kernel_ms`（F701 新核语义，**与 F34 A_main 分开记录，不混**）。

## 2. 臂与样本量

| arm | 栈 | 驱动 | 计划样本 |
|---|---|---|---|
| `B-old` | dev-51 → 旧桥 8770 → 旧核 4096（`EUREKA_BRIDGE_PORT=8770`，不设 prokaryon env） | `probe_round13.py --tier single`，7 个 F40 case × 3 samples | 21 |
| `B-new` | dev-51 → bridge 8771（backend=prokaryon）→ prokaryon 23336（provider contract + key 只读注入） | 见 §3 工具事实 | F34 A_main：见 §3；A_main_kernel：7 个 F40 case × 3 interrupt samples = 21 |
| `B-new-nplus` | 同 B-new + `__eureka_r13_nplus=on` | 仅当 B-new `A_main` 中位数 < B-old 中位数 | 条件不满足 ⇒ `SKIPPED(condition)` |

## 3. 预注册的器械事实（跑前静态勘察；决定 B-new 的忠实测量面）

`probe_round13.py`（只读复用）的核侧观测面硬编码于旧核：

- `r13/harness/probe_round13.py` → `f02deep_common_r11.KERNEL = "http://127.0.0.1:4096"`，`find_nonce_sessions` /
  `fresh_children_of` / `wait_root_idle` / `kernel_children` 均直连 4096。
- `read_t_record_anywhere` 读 `~/.local/share/opencode/opencode-dev.db` 的 `part` 表（旧核库）。
- 已验证：e2e 新核 session `ses_dnsu6mklcled52cnu2zupzq5` 在旧库 `session`/`part` 中 **0 行**；prokaryon 账本为独立 `truth.db`（event 表）。

⇒ **B-new 的 F34 `A_main` / `B_render` / 段分解无忠实观测面**（probe 无法看到 new-kernel session / child / record；若强行跑只会 `no_fresh_busy_child`，不是产品红绿）。
预注册处置（在跑前写死）：

1. B-new 跑 **1 个 probe smoke case**（F40）作为「F34 A_main 不可测」的实证；其样本预期 `UNDECIDABLE(no_fresh_busy_child)`，**不写成产品红/绿**。
2. B-new 的 `A_main_kernel` 用**忠实专用驱动** `harness/probe_amain_kernel.py`：经 bridge 8771 建真 session → 真 prompt → 等 prokaryon terminal → bridge interrupt（产品自身路径，A_main_kernel 的定义点）→ 读 `/healthz.kernel_timing`。7 个 F40 case × 3 samples = 21。
3. 因此 B-new 的 F34 `A_main` 记 `BLOCKED(no_faithful_instrumentation)`；`A_main_kernel` 记 `PASS`（若器械自检成立）。二者分表，不混。
4. `B-new-nplus` 条件判据用的是 F34 `A_main`；B-new F34 `A_main` 不可测 ⇒ 条件无法成立 ⇒ `SKIPPED(condition)`，理由写明「F34 A_main BLOCKED，不以 A_main_kernel 冒充」。

## 4. A0-static / A1-frame-only / A2-quiescent（先查忠实开关）

预注册规则：能忠实执行才跑；否则 `BLOCKED(no_faithful_instrumentation)`，写明缺什么；**禁止近似开关冒充**。

跑前静态勘察要求（结果写入 `analysis/arms.json` 与 `analysis/causal_ledger.md`）：

- A0-static（无核、无流式、无 observer 的静态 SVG 单节点变化）：是否存在 headless Chromium 的单组件静态夹具？
- A1-frame-only（只发终态帧、无流式 token、无悬浮/动画）：probe flags 中是否存在真正抑制流式 token 的开关？

  已知：`--terminal-channel` 只切换 terminal 路由（dedicated/chunk）；`--facts-store` / `--mirror-wake` / `--stable-nodes` 与流式无关；`F701_MODEL_STREAM=0` 只属 prokaryon 模型路径，且会改变被测行为而非仅测量面。
- A2-quiescent（live 会话但停止流式/其他更新）：是否有停止 post-commit 流式/observer 而不改产品的开关？

预注册默认结论：若静态勘察无忠实开关，三者均 `BLOCKED(no_faithful_instrumentation)`；**慢模式阈值 = `null`**（不以 200ms 顶替）；快/慢只作描述，不作判据。

## 5. 每 arm 红先证 / 器械自检（先红后绿）

判据（`analyze_arms.py` 内，可复算）：

- `arm_consistency(sample, arm)`：`arm=b_old` ⇒ bridge base 必须是 `127.0.0.1:8770` 且 kernel base 4096；`arm=b_new*` ⇒ bridge base 必须是 `127.0.0.1:8771` 且 kernel backend = prokaryon / base 23336。违者断言失败。
- `frame_pairing(sample)`：`t_frame_emit ∈ [t_decide, t_ui]` 且 frame 的 child id == sample `child_cherry`；无帧/多帧/旧帧 ⇒ 断言失败。
- **红侧**：构造「arm=b_old 但 base=23336」样本 → 期望 `AssertionError`；构造「frame/turn id 不配对」样本 → 期望 `AssertionError`。
- **绿侧**：同判据喂正确 arm / 正确 pairing 的 fixture → 通过（证明判据非恒真）。
- 器械自检（每 arm）：CDP 连的是本实例 9384；帧日志有本次 turn id；prompt nonce 在核侧可检索（B-old 4096 / B-new 23336）；样本数/失败数如实。
- 任一自检不成立 ⇒ 该 arm `UNDECIDABLE`，不报红/绿。

## 6. 四值状态与「不可判定」纪律

- `PASS`：前置 PASS + 器械自检 PASS + 逐环判据满足。
- `FAIL`：观测成立但产品行为不符期望。
- `BLOCKED`：前置/实例/忠实器械不满足（不得写成产品红）。
- `UNDECIDABLE`：观测动作未发生 / 自检不成立 / 证据不足。
- `SKIPPED(condition)`：预注册条件未满足。
- 逐样本未归属 >30ms ⇒ 因果账本 `UNDECIDABLE`。

## 7. 时间墙与清理

- 每 case 经 F40（`test_reports/_harness/test_entry_adapter.py`），外层 `run_r13_5.py` 只编排；case 120s / whole 120s / step 30s / stall 30s；外层 subprocess timeout 135s（第二层）。
- 清理只按自己记录的 PID 树（launcher tree / 本 arm bridge / prokaryon），禁按名杀；清理后验证 dev 端口 FREE、4096/8770/23333 owner 不变。
- 超时停手留 partial；不重试同一失败形态超过一次。

## 8. 产物

- `r13_5/raw/<arm>/*.jsonl`（每样本一行）、`raw/<arm>/<case>.frame_delta.log`（帧日志增量，审计用）
- `r13_5/out/**`、`r13_5/f40/**`（F40 证据 + `kernel_sidechannel.json`）
- `r13_5/analysis/arms.json`、`r13_5/analysis/causal_ledger.md`
- `r13_5/redfirst.json`（追加本叶先红/器械自检）
- `r13_5/harness/CAMPAIGN.md`（本文件）
