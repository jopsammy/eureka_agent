# MB-5-live · 器械自检 + 红先证 live 汇总报告

> **叶子**：`MB-5-live`（F701-a-MB 子支线，向 MB lead 汇报） · **日期**：2026-11-15
> **测量范围**：`measurement_scope="live"`，`env_id=594cc592`（dev-52 / offset 52；vite 5225 · CDP 9385 · API 23385；共享核 4096 pid 13844、共享桥 8770 pid 13364 只读；人类 Cherry 23333 pid 27940 未触碰）
> **定位**：本轮是 **live 增量**——只汇总上游已捕获的 live artifacts 并补做三类断言的红先证，不改上游产物、不重启共享面、不改产品代码。**不是 gate；不写产品红/绿。**

## 0. 三值与结论

| 项 | 值 |
|---|---|
| **三值状态** | **PASS**（红先证/可观测性判定，非产品判定） |
| 理由 | `RF-LIVE-1/2/3` 三条断言各自经**唯一入口适配器**跑出 RED（adapter `FAIL` + exit 1 + stderr 末异常 `AssertionError`，无 SyntaxError/ImportError/NameError 假红）与 GREEN（adapter `PASS` + exit 0）；4 个器械自检臂 `observed=true`；九件套 9/9 齐 |
| **是否 gate** | **否**（`is_gate=false`） |
| **是否产品红绿** | **否**（`not_product_verdict=true`） |

关键事实（全文数字均可在 `redfirst_live.json` / `instrument_self_check_live.json` 中复算）：

- `rendered_nodes == min(N,65)` 在 **6 档 × 7 样本 = 42 个 live 样本**上成立：10→10、20→20、50→50、100→65、160→65、200→65。
- 6/6 档 `Page.reload` 前后 `performance.timeOrigin` 均改变（Δ = 53.8s ~ 92.6s）。
- live `noop` trace：`commit_count=0`、`commit_events=[]`、11/11 个 mark 阶段计数为 0、`noop_quiet=true`。**`0/11` 是 idle 窗口（无终止事件驱动）的事实，不是观测失败**；观测本身由 CDP 连接、reload 改变、delta 检测器 sentinel 自检共同证成。
- 桥探针 5 类请求均真实发出（attempts=1），每份 raw 载荷在此**重新 sha256** 并与声明值逐条一致。
- 前置门三源端口一致、API 200、CDP 200；**dev-52 实例树 RSS 已从捕获时 897MB 增长到 ~1.9GB**（DUT 事实，见 §5 未闭合项）。

## 1. 逐断言：RED / GREEN 实际输出

> 全部经 `test_reports/_harness/test_entry_adapter.py`（唯一入口）。RED 的 adapter `FAIL` 是期望形态；判定条件 = **stderr 末异常确为 `AssertionError`**，且 traceback 尾部不含 `SyntaxError/ImportError/ModuleNotFoundError/NameError/KeyError/TypeError/ValueError` 等假红异常（聚合器逐条机判，`banned_exceptions=[]`）。

### RF-LIVE-1 — 渲染节点映射 `rendered_nodes == min(N,65)`

| 跑 | adapter | exit | 实际输出（stderr 末异常 / stdout marker） | 证据目录 |
|---|---|---|---|---|
| RED | `FAIL` | `1` | `AssertionError: RED_FALSE_CLAIM rendered_nodes(65) != seed N(200) on tier N=200 sample 0 [counterfactual claim 'rendered_nodes==N' is falsified as required]` | `test_reports/f701a/mb/redfirst/live/runs/20261115T105217Z_rf_live_1_render_red/rf_live_1_render_red` |
| GREEN | `PASS` | `0` | `GREEN_RENDER_OK tiers=6 samples=42 mapping=min(N,65)` | `.../runs/20261115T105217Z_rf_live_1_render_green/rf_live_1_render_green` |

- RED 形态：读真实 live N=200 档（7 样本全为 65），**故意断言 `rendered_nodes==seed N(200)`** → 必须 `AssertionError`；实际抛出，且断言前已记录观测（`RFMETA render_red_observed`：`rendered_nodes=[65]`、N200 sha256 `e39916bc…d399e6fe`）。
- GREEN 形态：同一 oracle 跑全部 42 样本，`rendered_nodes == min(N,65)` 全通过（per-tier 见 `RFMETA render_green_observed`）。
- 上游已有同判据的变体红先证（MB-1-live：篡改数据后跑同一 oracle）已注明复用路径与 sha256，见 §6；本轮**不依赖它**，自己两跑。

### RF-LIVE-2 — reload 观测发生性（`timeOrigin` 改变）

| 跑 | adapter | exit | 实际输出 | 证据目录 |
|---|---|---|---|---|
| RED | `FAIL` | `1` | `AssertionError: RED_FALSE_CLAIM timeOrigin unchanged (1794738226019.1 -> 1794738226019.1): cannot claim Page.reload happened [counterfactual 'reloaded' is falsified as required]` | `.../runs/20261115T105218Z_rf_live_2_reload_red/rf_live_2_reload_red` |
| GREEN | `PASS` | `0` | `GREEN_RELOAD_OK tiers=6 timeOrigin_changed=true` | `.../runs/20261115T105219Z_rf_live_2_reload_green/rf_live_2_reload_green` |

- RED：以真实观测值（N200：`1794738226019.1 → 1794738285413.2`，Δ≈59.39s）为底，构造「时间原点未变」的反事实并断言 `reloaded=True` → 必红；实际抛 `AssertionError`。
- GREEN：6 档逐档断言 `before != after` 且上游 `reload_timeOrigin_changed` 自检 `ok=true`：

| N | timeOrigin before → after | Δ (ms) |
|---|---|---|
| 10 | 1794737903863.7 → 1794737996511.2 | 92647.5 |
| 20 | 1794737996511.2 → 1794738054708.8 | 58197.6 |
| 50 | 1794738054708.8 → 1794738108488.4 | 53779.6 |
| 100 | 1794738108488.4 → 1794738165941.1 | 57452.7 |
| 160 | 1794738165941.1 → 1794738226019.1 | 60078.0 |
| 200 | 1794738226019.1 → 1794738285413.2 | 59394.1 |

### RF-LIVE-3 — noop `commit_count == 0`

| 跑 | adapter | exit | 实际输出 | 证据目录 |
|---|---|---|---|---|
| RED | `FAIL` | `1` | `AssertionError: RED_FALSE_CLAIM tampered commit_count=1 != 0 [counterfactual 'noop quiet' is falsified as required]` | `.../runs/20261115T105220Z_rf_live_3_noop_red/rf_live_3_noop_red` |
| GREEN | `PASS` | `0` | `GREEN_NOOP_OK commit_count=0 marks_present=0/11 noop_quiet=true` | `.../runs/20261115T105220Z_rf_live_3_noop_green/rf_live_3_noop_green` |

- RED：先把真实 trace 的静默事实记入 `RFMETA noop_red_observed`（`commit_count=0`、`commit_events=0`、11 个 mark 全 0、`instrument_flag=true`、`reload_changed=true`），再把**副本**的 `commit_count` 改为 1 并注入假 commit event，断言 `==0` → 必红；实际抛 `AssertionError`。源文件未被修改（sha256 `6e9c5a37…4b1d59`）。
- GREEN：真实 `noop.trace.json` 断言 `commit_count==0`、`commit_events==[]`、11/11 mark 计数为 0、`noop_quiet=true`。

## 2. 器械自检汇总（每臂 observed + 关键数值 + sha256）

汇总文件：`test_reports/f701a/mb/redfirst/live/instrument_self_check_live.json`
（sha256 `1630e766807ac4e654606fd617ac3a4647d6b1400659edf42c9f456fe090d6d5`；顶层 `observed=true`）

### 2.1 N 扫描臂（`observed=true`）

| N | rendered（实测） | seed 行 before→after | timeOrigin 改变 | `__eureka_f02_instrument` | artifact sha256（前 16） |
|---|---|---|---|---|---|
| 10 | 10 | 10→10 | ✓ | `true`（产品只读开关，CDP 置位） | `f0d9313112cae2d8` |
| 20 | 20 | 10→20 | ✓ | 同上 | `a026569fbe4af969` |
| 50 | 50 | 20→50 | ✓ | 同上 | `bbde449e919ee035` |
| 100 | 65 | 50→100 | ✓ | 同上 | `e789027c6a5afe33` |
| 160 | 65 | 100→160 | ✓ | 同上 | `577ce54ecb75d0e0` |
| 200 | 65 | 160→200 | ✓ | 同上 | `e39916bc1b36ef4b` |

- CDP 连接（6 档同一 target）：`ws://127.0.0.1:9385/devtools/page/55FC64751F4BDA1E8A25D8D9D36499AC`，页面 `http://127.0.0.1:5225/#/agents`。
- 每档 7 样本、共 42 样本；`render_mapping_ok=true`、`env_id` 全档一致、`measurement_scope=live`。
- 观测动作发生性：`Page.reload` 前后 `timeOrigin` 改变（上表 ✓，数值见 §1 RF-LIVE-2）；`rendered_nodes` 为 DOM 实测（`[data-cluster-node]` / `data-cluster-render-node`）；种子库行数按档递增并在每档记录 before/after。

### 2.2 Profiler 臂（`observed=true`）

- CDP：`9385`，页面 `#/agents`，`timeOrigin 1794739599566.8 → 1794739723279.2`（changed=true，reload_settle 7.47s）。
- `noop.trace.json` sha256 `6e9c5a370e4d8aac1b37b0bb62f7a2dac99745856cb12129a14d94fff74b1d59`：
  - `commit_count=0`、`commit_events=[]`、`noop_quiet=true`、`noop_window_ms=426.7`；
  - `mark_counts` 11/11 全为 0，`marks_present=0/11`，`instrument_flag=true`；
  - **写清**：0/11 是 idle 无终止事件的事实（`marks_absent_by_design` 列出全部 11 项），不是判据失败；差分检测器另以 sentinel 自检证明「差分不是恒空」（sentinel 置入→可见→删除，`delta_size_on_sentinel=1`）。
- 上游子臂（本叶不计入结论、不作红绿）：`state_only = UNDECIDABLE(no_injection_surface)`；`terminal = UNDECIDABLE(no_terminal_event_available)`。

### 2.3 桥探针臂（`observed=true`，raw 逐条重新 sha256 一致）

| probe | 传输 | attempts | latency (ms) | http | 上游判读 | raw sha256 复核 |
|---|---|---|---|---|---|---|
| `state` | HTTP `/state` | 1 | 4.765 | 404 | unavailable | ✓ `bb025dba5be70ff8…` |
| `terminal_fields` | HTTP `/state` 字段族 | 1 | 19.662 | 404 | unavailable | ✓ `bb025dba5be70ff8…` |
| `sse_replay` | SSE `/api/event` | 1 | 5051.29 | —（传输错误） | `need_confirm`（超时≠缺席） | ✓ `04504c30a27cd648…` |
| `message_after_seq` | HTTP `…/message?after_seq=0` | 1 | 27.402 | 200 | unavailable（`field_missing:after_seq`） | ✓ `79ae07153f6de689…` |
| `active_set` | HTTP `/state (active_set)` | 1 | 27.111 | 404 | unavailable | ✓ `bb025dba5be70ff8…` |

- 上游 `bridge_probe.json` sha256 `214333406bdce431…317887c`；`bridge_reachable=true`；结论汇总 `available=0 / unavailable=4 / need_confirm=1`——**availability 结论，不是产品红绿**。

### 2.4 前置门臂（`observed=true`，含 fresh 复读）

- 上游 `preflight_52.json`：`status=PASS`，10/10 checks（三端口监听、runtime_ports 匹配 offset、owner 匹配、API 200、CDP 可达、共享核/桥/人类 Cherry 未触碰、avail 门、实例 RSS 门）；`dev52_boot.json` `status=PASS`。
- fresh 复读（2026-11-15T10:53:37Z）：
  - 三源端口一致：`expected = runtime_ports = env_manifest = {vite:5225, cdp:9385, api:23385}`；实际 LISTEN owner：5225→node 28604、9385→electron 30016、23385→electron 30016（owner 与 `main_pid=30016` 一致）。
  - API `GET :23385/` → **200**；CDP `GET :9385/json/version` → **200**（Chrome/146.0.7680.188）。
  - 共享核 4096→pid 13844、共享桥 8770→pid 13364、人类 Cherry 23333→pid 27940：**均未变**。
  - 资源：`avail≈11.8GB ≥ 6144MB` ✓；**实例树 RSS（launcher 13324）≈1.9GB > 1024MB 参考上限**（捕获时 897MB，现测 1935–1981MB，随复读浮动）。这是 **DUT 的读数**，不是本叶测试进程（本叶各 case 子进程 RSS ≤ 9.73MB）。本轮仅只读文件，不注入、不新增负载，已捕获 artifacts 不受影响；**未来任何 live 注入须先按 `BLOCKED(resource_rss)` 处理，直到实例回收**。
- 上游文件 sha256：`preflight_52.json` `545dac14…36876cc`、`dev52_boot.json` `7fc7e84a…12afe36f`、`env_manifest_live.json` `aa042420…d708e3c9`、`runtime_ports_dev-52.json` `d77f3f86…c84268`。

## 3. 九件套（逐 case）

每个 case 均经适配器落 `result.json / time_wall.json / preflight.json / cmd.json / stdout.log / stderr.log / progress.txt / resources.json / orphans.json`（9/9），`orphans=[]`，无 TIMEOUT/STALL，`wall_violation=false`，单 case `wall_actual≈0.54–0.56s`（墙 120s / 整轮 300s），child RSS ≤ 9.73MB，`avail_min ≥ 11.4GB`。

| case | status | exit | nine | evidence dir |
|---|---|---|---|---|
| `rf_live_1_render_red` | FAIL（期望） | 1 | 9/9 | `.../runs/20261115T105217Z_rf_live_1_render_red/rf_live_1_render_red` |
| `rf_live_1_render_green` | PASS | 0 | 9/9 | `.../runs/20261115T105217Z_rf_live_1_render_green/rf_live_1_render_green` |
| `rf_live_2_reload_red` | FAIL（期望） | 1 | 9/9 | `.../runs/20261115T105218Z_rf_live_2_reload_red/rf_live_2_reload_red` |
| `rf_live_2_reload_green` | PASS | 0 | 9/9 | `.../runs/20261115T105219Z_rf_live_2_reload_green/rf_live_2_reload_green` |
| `rf_live_3_noop_red` | FAIL（期望） | 1 | 9/9 | `.../runs/20261115T105220Z_rf_live_3_noop_red/rf_live_3_noop_red` |
| `rf_live_3_noop_green` | PASS | 0 | 9/9 | `.../runs/20261115T105220Z_rf_live_3_noop_green/rf_live_3_noop_green` |
| `mb5_live_selfcheck`（规范跑） | PASS | 0 | 9/9 | `.../runs/20261115T105337Z_build_selfcheck/mb5_live_selfcheck` |
| `mb5_live_aggregate` | PASS | 0 | 9/9 | `.../runs/20261115T105340Z_aggregate_live/mb5_live_aggregate` |

> 说明：`20261115T105304Z_build_selfcheck` 是同一 `build_selfcheck.py` 的首次运行（f02 字段标注取到了开关名而非布尔值），随后修正并重跑为 `105337Z`；两次都 PASS，**规范证据取后者**，前者保留不删（追加式证据）。

## 4. 红先证的「非恒真」判据

| 断言 | 判据可红 | 判据可绿 | 判别力说明 |
|---|---|---|---|
| RF-LIVE-1 | ✓ `AssertionError`（65≠200） | ✓ 42/42 样本 `==min(N,65)` | 若把映射误写成 `rendered==N`，RED 必现；真实数据下该错误断言必红 |
| RF-LIVE-2 | ✓ `AssertionError`（未变 timeOrigin 不能称 reload） | ✓ 6/6 档 `before≠after` | 若 reload 未发生（timeOrigin 不变），GREEN 同样会红 |
| RF-LIVE-3 | ✓ `AssertionError`（篡改 commit=1 必须红） | ✓ 真实 noop `commit_count=0` | 若把「无观测」写成 0，RED 无法区分；本轮 RED 证明判据对 1 敏感，GREEN 证明真实 trace 为 0 |

## 5. 未闭合项

1. **Profiler 的 `state_only` / `terminal` 仍未观测**：上游 `UNDECIDABLE(no_injection_surface)` / `UNDECIDABLE(no_terminal_event_available)`。本叶**不**把这两臂写成红/绿，也不计入 PASS 依据；需要 live 注入面 / 真实终止事件才能闭合。
2. **`rendered_nodes` 的 N>65 上限是产品事实**：`MAX_SUBTREE_NODES=64` + 1 根 ⇒ N=100/160/200 只渲染 65；`fallback-large`（>160）在本环境不可达。这不是红，也不是绿，是映射口径的边界。
3. **dev-52 实例树 RSS ≈1.9GB > 1024MB 参考上限**（捕获时 897MB）：DUT 长期运行增长；本叶只读文件未新增负载。**后续 live 注入前置门应判 `BLOCKED(resource_rss)`**，需由 lead/实例 owner 决定是否回收重建。
4. **桥探针 availability 结论本身未闭合**：`/state`、`/state(active_set)`、`terminal_fields` 均 404，`message?after_seq` 200 但缺 `after_seq` 字段，SSE 超时归 `need_confirm`（超时≠缺席）。本叶只证「这 5 次观测确实发生且 raw 可复核」，**不对 bridge 的可用性下红绿结论**。
5. **`commit_count` 在产品侧是 first-only mark 语义**（N 扫描臂不可计数）——noop 的 0 来自 trace 的显式计数，不是把「无观测」填 0。
6. **本报告不替代 GN-004 / 人类闭合**；PASS 仅指「红先证机制成立 + 观测发生」，不是产品验收。

## 6. 复用上游（路径 + sha256）

| 复用对象 | 路径 | sha256 |
|---|---|---|
| fixture 三类红先证（env 483ce87b，不重跑） | `test_reports/f701a/mb/redfirst/redfirst.json` | `bf571dac…f1fc8d1e` |
| MB-1-live 渲染红先证（`analyze_live.py` 变体：篡改数据跑同一 oracle） | `test_reports/f701a/mb/n_scan/live/redfirst_render_live.json` | `d435e489…797ddf29` |
| 上游 N 扫描分析脚本（本叶复用其判据语义，不直跑） | `test_reports/f701a/mb/n_scan/live/analyze_live.py` | `e9553070…f8901ece` |
| 上游 N 扫描 live 采集脚本 | `test_reports/f701a/mb/n_scan/live/run_n_scan_live.py` | `a8255198…2bab8509` |
| 上游 profiler live 采集脚本 | `test_reports/f701a/mb/profiler/live/capture_trace_live.py` | `c974d322…5cde5b81` |
| 上游桥探针脚本 | `test_reports/f701a/mb/bridge_probe/probe_bridge.py` | `5d85ad37…7fb0d85` |

本叶新增（只写 `redfirst/live/**` 与 `runs/**`）：

- `rf_live.py`（三条断言 red/green）、`build_selfcheck.py`（器械自检聚合）、`aggregate_live.py`（红先证聚合 + schema 校验）
- 产物：`instrument_self_check_live.json`（sha256 `1630e766…90d6d5`）、`redfirst_live.json`（sha256 `45f54b74…119868d65`，schema 校验 0 problems，`env_id=594cc592`，`measurement_scope=live`）

## 7. 复算命令

```powershell
# 每个断言 RED（期望 adapter FAIL / exit 1 / AssertionError）
python test_reports/_harness/test_entry_adapter.py --script test_reports/f701a/mb/redfirst/live/rf_live.py `
  --script-arg --assertion --script-arg render --script-arg --mode --script-arg red `
  --case-id rf_live_1_render_red --evidence-dir test_reports/f701a/mb/redfirst/live/runs/<utc>_rf_live_1_render_red `
  --cwd D:\eureka_agent --case-timeout-s 120 --whole-timeout-s 300 --step-timeout-s 30 --stall-s 30 `
  --approved-overrun --approval-ref human-20261115-MB-live-300

# GREEN（同理：--mode green，case-id/evidence-dir 换成 green）
# 断言键：render / reload / noop

# 器械自检汇总
python test_reports/_harness/test_entry_adapter.py --script test_reports/f701a/mb/redfirst/live/build_selfcheck.py `
  --case-id mb5_live_selfcheck --evidence-dir test_reports/f701a/mb/redfirst/live/runs/<utc>_build_selfcheck `
  --cwd D:\eureka_agent --case-timeout-s 120 --whole-timeout-s 300 --step-timeout-s 30 --stall-s 30 `
  --approved-overrun --approval-ref human-20261115-MB-live-300

# 红先证聚合 + schema 校验
python test_reports/_harness/test_entry_adapter.py --script test_reports/f701a/mb/redfirst/live/aggregate_live.py `
  --case-id mb5_live_aggregate --evidence-dir test_reports/f701a/mb/redfirst/live/runs/<utc>_aggregate_live `
  --cwd D:\eureka_agent --case-timeout-s 120 --whole-timeout-s 300 --step-timeout-s 30 --stall-s 30 `
  --approved-overrun --approval-ref human-20261115-MB-live-300
```

## 8. 回 lead（摘要）

1. 三值：**PASS**（红先证/可观测性判定）；理由见 §0。**不是 gate，不写产品红绿。**
2. 逐断言：RF-LIVE-1/2/3 均 RED 实际红（adapter FAIL / exit 1 / `AssertionError`）+ GREEN 实际绿（adapter PASS / exit 0），证据目录见 §1、§3。
3. 器械自检：4 臂 `observed=true`（N 扫描 42 样本 / 6 档映射；Profiler CDP+0/11 mark 事实+commit=0；桥 5 请求 raw 逐条 sha 复核；前置门三源+200+200+资源，含 RSS 漂移事实）。
4. 九件套：8 个 case 全 9/9（6 断言跑 + selfcheck + aggregate）。
5. 复算：§7。
6. 未闭合：profiler `state_only`/`terminal` UNDECIDABLE；N>65 产品上限；dev-52 实例树 RSS 1.9GB 漂移（后续 live 注入应 BLOCKED）；桥 availability 未闭合。
7. **MB-5 live 增量已达成**（三断言 live 红先证 + 四臂器械自检 + 九件套）；**不是 gate；未写产品红/绿。**
