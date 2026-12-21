# R16.6 · N-harness（器械叶）— `test_reports/r16_6/_harness`

> **角色**：R16.6 器械叶（N-harness）。**唯一来源** = `test_reports/r16_5/_harness/**`
> （**只读基线，未修改任何 r16_5 文件**）；本目录是 **copy-modify** 改造件。
> **语义权威** = `.trae/documents/20261119_模块0_R16_6_Dtotal攻坚与D_DOM根因补刀指导.md`
> §0/§2/§4/§5/§7/§8/§9/§11；任务四锚 = `.trae/specs/r16_6-dtotal-ddom-causal/`。
> **纪律**：G0（Zero/lelouch）→ `popper-sword` → `popper-sword-coding`（先布探针后判定、
> 红归因锚三件套、红先证、四值）；**M4/TSL**：本节点为单线 harness 执行 → 记「不适用」。

---

## 0. 冻结重定向（R16.6 / offset 69 / dev-69）

| 项 | R16.5（源） | **R16.6（本目录）** |
|---|---|---|
| offset / tag | 68 / `dev-68` | **69 / `dev-69`** |
| vite / cdp / api | 5241 / 9401 / 23401 | **5242 / 9402 / 23402**（**api+1 = 23403 也校验**） |
| 专用桥 | 8778 | **8780** |
| 隔离核 | 23340 | **23341** |
| 证据根 | `r16_5/arms` | **`r16_6/arms`** |
| 实例目录 | `instances/dev-68` | **`instances/dev-69`** |
| per-arm 核数据 | `r16_5/arms/<arm>/kernel-data/**` | **`r16_6/arms/<arm>/kernel-data/**`** |
| truth DB | `r16_5/arms/<arm>/kernel-data/truth_eureka.db` | **`r16_6/arms/<arm>/kernel-data/truth_eureka.db`** |
| runtime ports | `runtime_ports_dev-68.json` | **`runtime_ports_dev-69.json`**（由 `start_dev` 在启动时写） |
| 共享面（**只读 attach，永不重启**） | kernel 23336 / bridge 8770 / Cherry 23333 / 4096 | 不变；**R16.6 无 start/stop 代码路径**（`shared_infra_r166.py --start/--stop` 一律 `BLOCKED(shared_restart_forbidden)`） |

**residue 作用域**：`cleanup()` 只把 `dev-69` / `dev69` / `kernel-r166` / `launch_dev69_r166`
/ `r16_6\arms` 视为本栈残留，并显式排除 `r16_6\shared`（共享面不是本栈产物）。
**清理只按自起 PID/PID 树**，禁止按名/按端口模糊杀。

## 0.1 fixture 臂（rep / micro）

> 目的：让 B1b「代表树 C0-OFF」与「2-node 对照」用真实产品树，而不是 R16.5 的 2-node 空 seeds。
> 数据由 N-fixture 交付，本叶只提供**臂 provisioning 路径**；**不清空 sessions**。

| 臂 | `agents.db` 源（整库覆盖，不 merge） | sessions | kernel-data | 预期树 |
|---|---|---|---|---|
| `rep` | `test_reports/r16_6/fixture/rep_tree/userData/Data/agents.db`（sha256 `be0d1557…d486e1`） | **不删除**（3870） | clean 风格（settings.json if present；**新 truth DB**） | root `session_1793630831973_zltz278vw`，直接子 **6**，子树 **12**，depth **3**；全屏 `label_count≈6`、`node_count=12` |
| `micro` | `test_reports/r16_6/fixture/micro_2node/userData/Data/agents.db`（sha256 `cab5d131…ef589a`） | **不删除**（122） | 同上 | root `session_1795045083239_mgzi3qkc4`，直接子 **1**，子树 **2**；`node_count=2` |

与 `clean` / `storm` 的差异：

- `clean`：复制 dev-64 agents.db 后**清空** `sessions/session_messages/channel_task_subscriptions`；`storm`：复制 E14 agents.db 并逐字复制 kernel-data。
- `rep` / `micro`：**agents.db 整库覆盖为 fixture**，**跳过清空**，**不打开**目标 DB（因此目标 sha256 == fixture sha256），并清掉目标侧 `agents.db-wal/-shm`；kernel-data 按 **clean 风格**（仅 settings.json（若源存在）+ 新 truth DB）。
- `config.json` / `api-server-config-cache.json` 仍从 `instances/dev-64/userData` 复制（cache 端口改写为 23402）；与 clean/storm 完全一致。
- 证据隔离：`arms/rep/**`、`arms/micro/**` 各自拥有 case/f40/kernel-data/logs/trace，与 clean/storm 不共享目录。

用法：

```powershell
python test_reports\r16_6\_harness\run_r166.py --arm rep   --provision
python test_reports\r16_6\_harness\run_r166.py --arm rep   --start
python test_reports\r16_6\_harness\run_r166.py --arm rep   --preflight-only
python test_reports\r16_6\_harness\run_r166.py --arm rep   --cases 21 --observer off --case-prefix rep_
python test_reports\r16_6\_harness\run_r166.py --arm rep   --aggregate
python test_reports\r16_6\_harness\run_r166.py --arm rep   --stop
# micro 同（--arm micro）
```

复算/隔离开关（默认关闭，不改变 clean/storm）：

- `R166_SRC_AGENTS_DB=<abs path>`：最高优先级 agents.db 源；
- `R166_PROVISION_NO_EMPTY_SESSIONS=1`：clean 也跳过清空 sessions（用于复算/自测）。

自检：`python test_reports\r16_6\_harness\fixture_arm_selftest.py`
→ `fixture_arm_selftest.json`（纯 Python；临时 arms 根 + 端口门/junction 隔离；**不 spawn** dev/bridge/kernel）。

> **环境事实（需 lead 注意）**：`test_reports/r15/w1/e14/kernel-data/settings.json` 当前**不存在**，
> 因此 rep/micro 的 kernel-data 与现行 clean 一样**没有 settings.json**（provision 记录
> `settings_json_copied=false`）。若 lead 希望显式注入 settings，需先提供该源文件或另行裁决；
> 本叶不伪造 settings。

## 0.2 既有 root 模式（B1b 代表树测量）

> 默认 `--root-mode new` **完全保留** R16.5/R16.6-new 行为（新建/切换 root）；以下仅在
> `--root-mode existing` 下生效。

| 开关 | 取值 | 行为 |
|---|---|---|
| `--root-mode` | `new`（默认） / `existing` | existing = 在既有代表树 root 上测量 |
| `--root-session-id` | cherry session id | existing 必填；new 下**被忽略**（不改变任何行为） |
| `--cluster-fullscreen` | `off`（默认） / `on` | existing + on：点 `[data-cluster-fs-toggle]` 进全屏并读回「退出」 |

existing 模式点击序列（只真实 UI click，禁止改 store/localStorage/redux）：

1. `[data-testid="session-item-<root-session-id>"]` 存在 → `click()`；等待激活（≤20s）；
2. `ensure_panel_open()`（点 `[data-cluster-tree-trigger]`）；
3. `--cluster-fullscreen on` → 点 `[data-cluster-fs-toggle]`，读回 `data-cluster-fs-label`/
   `title`/`text` 含「退出」（≤10s）；
4. **H-T 门（注入前）**：`node_count = [data-cluster-node],[data-cluster-render-node] ≥ 10`
   且 `label_count = [data-label] ≥ 2`；不满足 → `BLOCKED(representative_tree_gate:node_count=X,label_count=Y)`。

BLOCKED 原因串：

- `root_session_not_in_sidebar`：侧栏无 `session-item-<id>`；
- `root_session_activate_timeout`：点击后 20s 内既无 item 选中态、也无集群树 root 节点；
- `fullscreen_toggle_failed`：点了 `[data-cluster-fs-toggle]` 但 10s 内未读回「退出」。

证据：case.json 顶层 `root_mode/root_session_id/cluster_fullscreen/node_count_pre/label_count_pre`，
`layout` 内同名字段；`analysis/run_params.json` + `aggregate.json.run_params`。

> 全屏是唯一让 `[data-label]` 常驻的路径（非全屏 label=0）；因此 existing 模式通常必须
> `--cluster-fullscreen on` 才能过 H-T 门（否则 `BLOCKED(representative_tree_gate:...label_count=0)`）。

## 1. 文件清单

| 文件 | 作用 |
|---|---|
| `run_r166.py` | 唯一编排器：`--provision/--start/--preflight-only/--cases/--aggregate/--stop/--redfirst/--smoke/--selftest` + R16.6 新参数 |
| `probe_r166.py` | MDLT 探针 copy-modify：observer OFF/ON、PAINT-IND、INSTR、synthetic-postmo；保留 OBS_MULTI / 七度量 / 器械自检 |
| `c3_metrics_r166.py` | C3 层扩展：`D_DOM_MO` / `D_DOM_paint` / `t_paint_ind` / `t_first_feedback_visible` + identity/counts/selfcheck + 红先证 |
| `r166_analysis.py` | **纯函数**分析层（identity / strata / paint / paired / instr）+ 红先证；被聚合器与 selftest 共用（同一 oracle） |
| `redfirst_r166.py` | 红先证 bundle（原判据 + C3 + R16.6 分析门） |
| `selftest_r166.py` | 纯 Python 合成数据自测（无 dev/CDP/桥/核） |
| `fixture_arm_selftest.py` | **rep/micro fixture 臂**自测：fixture 只读反查 + 临时 arms 根 provision + sha/counts/root/children 对账（无 spawn） |
| `f02deep_common_r166.py` | 探针辅助库副本（端口/tag 重定向；不改产品） |
| `kernel_launcher_r166.py` | 隔离核 23341（per-arm kernel-data；`--stop` owner 校验） |
| `launch_dev69_r166.py` | dev-69 启动（junction gate / api 缓存端口 gate / bridge→23341 gate / 残差族） |
| `provision_arm_r166.py` | 生成 `arms/<arm>/{userData,kernel-data}` + `instances/dev-69/userData` junction |
| `trace_sidecar_r166.py` | 采样侧车（原样复制，端口由参数传入） |
| `shared_infra_r166.py` | 共享面**只读** owner/health 记录与漂移校验（无 start/stop） |
| `r11_defaults_r166.json` | 探针默认 flags 原样 |

> C4 相关文件（`c4_*.py`）**未复制**：R16.6 明确不重跑 C4（指导书 §4.1）。

## 2. observer OFF/ON（H-O）

| 面 | `--observer off`（**默认 = 产品基线**） | `--observer on` |
|---|---|---|
| C3 first-feedback observer | **不安装** | 安装 |
| 产品 paint mark（rAF） | **不作为 D_DOM_paint 读取**（`D_DOM_paint = null + observer_off_paint_mark_not_read`） | 读取 |
| longtask / CDP Profiler | **不安装 / 不启用**（`prof` 与 `observer on` 强绑定，否则 `BLOCKED(prof_requires_observer_on)`） | 安装 / 可用 |
| terminal MO flip（`OBS_MULTI`） | **保留**（`t_ui` 必需） | 保留 |
| identity / `A_main` / `B_render` / `t_decide` / `t_frame_emit` / `post_idle` | **保留** | 保留 |

- 每 case 写 `observer_mode`；**ON/OFF 不混池**：`aggregate.json.pool_policy` 在混合时写
  `FORBIDDEN_MIXED_OBSERVER`，且 `variants` 分列。
- 例外（H-8 同案同采）：`--paint-ind on` 时，为对照需要，**探针额外读取一次已存在的 rAF mark
  作为参考**（`paint_ind.t_paint_raf_abs`）；它**不**改变 `D_DOM_paint` 在 OFF 下的 null 语义。

## 3. 指标口径（每 case）

| 指标 | 定义 | 来源 | 缺失行为 |
|---|---|---|---|
| `D_total` | `t_ui − t_decide`（**产品 KPI，首屏**） | 探针 r13_metrics | 数值或 `null_reason` |
| `D_DOM_MO` | `t_ui − t_commit`（MutationObserver） | marks | `null + reason` |
| `D_DOM_paint` | `t_paint_raf − t_commit` | observer ON 的产品 paint mark | OFF → `observer_off_paint_mark_not_read` |
| `t_paint_ind` | **独立画面**首次变化：`t_paint_ind_abs`（截图返回时=上界）减 `t_commit` | PAINT-IND 截图哈希 | `null + reason`（见 §4） |
| `t_first_feedback_visible` | 点击 → 停止键/spinner/消息区首个可见变化（surface） | C3 observer（ON） | OFF → `observer_off_first_feedback_not_armed` |
| `A_main` | `t_frame_emit − t_decide` | 主进程 stdout 帧日志 | `null + reason` |
| `B_render` | `t_ui − t_frame_emit` | 同上 | `null + reason` |
| `D_commit` | `t_commit − t_store_post` | marks | `null + reason` |
| `identity` | `abs((A_main+B_render) − D_total) ≤ 2ms` | 纯函数 | 不可评估 → `ok=false + reason` |
| `root/subtree_commit_count` | React DevTools hook 包装计数 | INSTR（见 §5） | hook 不存在 → `null + reason` |
| `commit_seq` | 产品 `__f02seq` 中目标 commit 的索引 | INSTR / C3 | 无源 → `null + reason` |
| `instrument_seq` | **器械**单调序号（**不是产品 seq**） | INSTR | hook 不存在 → `null + reason` |
| `notify_sources` | `eureka:cluster-terminal` / `eureka:session-terminal` dispatch 计数 | INSTR | 未装 → `null + reason` |

**硬规则**：缺失一律 `null + null_reason`，**绝不以 0 / False 冒充**；invalid 不计入分母；
报告 `attempted / valid`。

## 4. PAINT-IND（H-8）实现与自检

1. **commit 前**：对目标节点 bbox 取基线截图（CDP `Page.captureScreenshot`，
   `format=jpeg, quality=40, fromSurface=true, clip=bbox±8px, scale=1`；`clip_mode=bbox`；
   bbox 不可用 → 全视口 `clip_mode=viewport` 并记 reason）。
2. **confirm 后**：与 MO/flip 观测**并发**轮询同一 clip（目标 ~20ms 间隔，上限 **4000ms**）；
   第一张**字节 MD5 与基线不同**的截图即 `t_paint_ind_abs`。
3. **自检**（`paint_ind.selfcheck`）：`bytes_ok`（前后字节长度非空）、`hash_ok`（两哈希非空且不同）、
   `clip_ok`（clip 模式有效）、`elapsed_ms`、`shots`、`uncertainty_ms`（截图往返跨度）。
   `selfcheck.ok != true` → 该 row 不进入 paint 分母（`null_reason=paint_ind_selfcheck_failed`）。
4. **开关语义**：`--paint-ind` 默认 **off**；关闭时**零额外 CDP 拍照**。
5. **`--synthetic-postmo MS`**（H-A 反证）：在 `OBS_MULTI` 的 MutationObserver 回调内
   （= **post-MO by construction**）执行 MS 毫秒忙循环，并记录 `synth{ms,start,end,iters}`；
   用于验证「200ms 阻塞 → 独立画面后移 ~200ms」。默认 0 = 不做。
6. **已知限制**：截图为 **upper bound** 时间戳；渲染主线程被长任务占用时，截图命令本身可能被
   推迟（这正是 224.7ms 窗口）。出现 `no_frame_change_within_4000ms` / `screenshot_empty` /
   `baseline_error` 时该 case 的 paint 面为 `null + reason`，**不得写成 0 或产品红/绿**。

## 5. INSTR（H-5）实现（只读）

- **root/subtree commit**：包装 `__REACT_DEVTOOLS_GLOBAL_HOOK__.onCommitFiberRoot`
  （调用原函数并**原样返回**），统计 `instrument_seq` / `root_commit_count`；对 fiber 树做
  有界 BFS（≤8000 fiber），命中 `data-cluster-canvas` / `data-cluster-node` /
  `data-cluster-render-node`（props 或 host stateNode）则计 `subtree_commit_count`。
  **hook 不存在** → `hook_present=false`，`root/subtree/instrument_seq = null + reason`
  （`no_react_devtools_global_hook` 或 `hook_present_but_no_onCommitFiberRoot`），**不写 0**。
- **commit seq**：优先产品 `window.__f02seq`（`INSTR_READ` 同时回传）；无则 `null + reason`。
  `instrument_seq` **明确标注** `kind=device_ordinal_not_product_seq`。
- **notify 源**：包装 `EventTarget.prototype.dispatchEvent`（原样转发）分别计数两个事件；
  `subagentStateRegistry` 监听器触发数**无法只读取得** → 固定 `null + reason`
  （`registry_listener_invocations_not_readonly_observable`），不写 0。
- **runId/terminalId**：从 truth DB（`--truth-db` 或 `F34_KERNEL_DB`，指向 arm kernel-data）
  只读查询 `event(type='session.terminal')` 的 data；无字段/无库 → `null + reason`。
- 每 case 写 `cases/<case>/instr.json`（字段全部「有值或 null+reason」），并随 `case.json`
  保留 `instr` / `paint_ind` 原始面。
- **卸载**：`INSTR_UNINSTALL` 在 `finally` 中恢复 hook 与 dispatch 原函数（即使样本异常）。

## 6. 批次编排 / paired / 聚合

```powershell
python test_reports\r16_6\_harness\run_r166.py --arm clean --provision
python test_reports\r16_6\_harness\run_r166.py --arm clean --start
python test_reports\r16_6\_harness\run_r166.py --arm clean --preflight-only
# B1a（同实例交错；off 为产品基线）
python test_reports\r16_6\_harness\run_r166.py --arm clean --cases 42 --paired-order C0-OFF,C0-ON
# B1d（PAINT-IND；可与 OFF 基线同臂）
python test_reports\r16_6\_harness\run_r166.py --arm clean --cases 21 --case-start 100 --paired-order PAINT-IND
# B1e（C2 vs C0；C2 switch = globalThis.__eureka_r16_6_c2，由 N-c2 实现，default OFF）
python test_reports\r16_6\_harness\run_r166.py --arm clean --cases 14 --case-start 200 --paired-order C0,C2
python test_reports\r16_6\_harness\run_r166.py --arm clean --aggregate --pair C0,C2
python test_reports\r16_6\_harness\run_r166.py --arm clean --stop
```

- `--paired-order` = **按给定交错序列循环采样**；每 case 记 `order_index`（0 起）与 `variant`。
- 变体（`VARIANT_MAP`）：`C0-OFF` / `C0-ON` / `C0` / `C2` / `C2-CTRL` / `PAINT-IND` / `INSTR`。
  未知变体 → `BLOCKED(unknown_variant:...)`（在任何样本消耗前失败）。
- `--aggregate` 仅用 **valid** 样本；额外产出：
  - `analysis/identity.json`：逐样本 `|D_total − (A_main+B_render)|`（**2ms 主判据**，另附 2% 参考）
  - `analysis/paired.json`：`auto` / `observer`（C0-OFF vs C0-ON，含 15ms 门）/ `c2`（≥90ms、≥45ms 门）
  - `analysis/strata.json`（= `invalid_strata.json`）：invalid 按 reason 分层 + 每层 `D_total`/`D_DOM_MO` 均值
  - `analysis/paint.json`：`t_paint_ind` vs rAF mark 差、≤15ms/≤5% 命中率、≥90% 门
  - `analysis/instr_summary.json`：commit 计数 / notify 源 / runId / terminalId / commit seq 汇总
  - `aggregate.json.variants`：逐变体 p50（ON/OFF 不混池）
- 配对规则：按**同一变体出现序**配对（保留交错顺序）；不完整对丢弃；`n<2 → UNDECIDABLE`；
  `diff = B − A`，`gain = −diff`。

## 7. 时间墙 / 资源 / 清理（代码级）

- 单案 **≤120s**（`case-timeout-s`）、整轮 **≤120s**（F40 适配器）、批处理 **≤300s**
  （`BATCH_WALL_S=300`，循环在 `300−70`s 前主动收尾）、单步 **≤30s**、stall **≤30s**。
- 资源门：`avail ≥ 6144MB`、本进程 RSS `<1024MB`；不满足 → `BLOCKED(resource)`；`BLOCKED` 也清场。
- 所有 spawn 带 `CREATE_NO_WINDOW (0x08000000)`；`finally` 按**自起 PID/PID 树**精确清理；
  **禁止按名/按端口模糊杀**；共享面只读、不重启、owner 前后比对。
- 唯一测试入口：`test_reports/_harness/test_entry_adapter.py`（F40）。`run_f40()` 负责把
  `--case/--whole/--step/--stall/--avail` 墙传给适配器。

## 8. 红先证结论（`redfirst.json`）

运行：`python test_reports\r16_6\_harness\run_r166.py --redfirst`

- 原判据：**5 RED / 5 GREEN** 全过（含 `missing D_DOM` 不得读 0、`n<5` 不得给 band 判据）。
- C3 新增：`t_paint_ind` / `D_DOM_MO` / `D_DOM_paint` / `t_first_feedback` / root/subtree /
  notify / commit_seq / observer OFF 语义 / instrument_seq 标注 —— **11 项**（RED+GREEN）。
- R16.6 分析门：paint 15ms/5%/90%、root/subtree/notify/commit_seq 缺失不得读 0、observer 15ms 门、
  paired 小 n / 增益不足不得 PASS、identity 3ms 必须失败、strata 分层 —— **18 项**（RED+GREEN）。
- 关键反事实：任何 RED 均以故意错误的期望触发 `AssertionError`；GREEN 为正向通过。
  `ok=true` 才允许进入采样（`--cases` 内再次校验 `redfirst_not_ok` 即 `BLOCKED`）。

## 9. Selftest（`selftest.json`）

运行：`python test_reports\r16_6\_harness\run_r166.py --selftest`

覆盖：identity（0 / 3ms）、strata（分层 + 空指标不得为 0）、paint（15ms / 5% / 90% / 空分母）、
observer 15ms、paired（occurrence 配对 / 小 n / 低增益 / 不完整对）、instr（null 契约）、
variant 纯度（OFF/ON 不混池）、静态 token 与 **default-OFF** 守卫、全模块 `py_compile`。
纯 Python，不 spawn dev / bridge / kernel。

## 10. 失效条件（何时本器械结论不再成立）

1. 端口/tag/offset 变更（5242/9402/23402+23403 / 8780 / 23341 / dev-69）；
2. 产品 `__f02m` / `__f02seq` / `data-cluster-*` 锚点或 `EUREKA_F02_INSTRUMENT` 语义变更；
3. React DevTools global hook 出现/消失（改变 `root/subtree_commit_count` 可得性）；
4. 产品 paint mark 语义或 C3 surface 选择器变更；
5. `arms/<arm>/kernel-data` 或 runtime_ports 路径变更；
6. 共享核/桥 owner 漂移（→ `BLOCKED(shared_owner_drift)`，结论作废而非「产品红/绿」）。

## 11. 残余风险 / 仍未验证（如实登记）

| # | 项 | 状态 |
|---|---|---|
| R1 | **React DevTools hook 在生产 renderer 是否存在** | **未在 live 验证**（本叶不 spawn）。不存在时 root/subtree/instrument_seq = `null + reason`，不得当 0。 |
| R2 | **truth DB 是否含 runId/terminalId** | **未验证**（prokaryon truth DB 历史为无该字段）。无则 `null + reason`。 |
| R3 | **screenshot clip 坐标空间**（viewport CSS vs page CSS） | 采用 viewport CSS + `captureBeyondViewport` 默认；bbox 不可用回退全视口并记录。live 需比对 `paint_ind` 与视觉变化是否同一区域。 |
| R4 | **截图时间戳为上界** | 主线程长任务会推迟截图返回；`uncertainty_ms` 逐案记录，分析不把差值当精确值。 |
| R5 | **并发 CDP 命令**（flip 轮询 + 截图） | 依赖 websockets 并发 send；未在 live 压测。若见 `paint_poll_timeout` / 连接错，按 `null + reason`。 |
| R6 | **C2 开关名** | 本叶只注入 `globalThis.__eureka_r16_6_c2=on`；**N-c2 必须实现同名 default-OFF 开关**，否则 `C2` 变体等于 C0（需 lead 在 B1e 前核对 readback）。 |
| R7 | **代表树 fixture** | 由 N-fixture / lead 提供；本器械只记录 `label_count/node_count/layout_hash`。 |
| R8 | **B1a/B1d/B1e 实际运行** | 本叶**未运行**任何 live 采样（按任务边界）；`--provision/--start/--cases/--stop` 留给 lead。 |

## 12. 写面声明

可写：`test_reports/r16_6/**`（本叶只写了 `_harness/**`）。**未写**：`r16_5/**`、`public/**`、
`cherry-studio-v1.9/**`、`modules/**`、主进程、桥、核、`.trae/specs/**`、`current-note.md`、
`.trae/documents/**`、`test_reports/instances/**`（本叶未 provision）。
本叶**未 spawn** dev / bridge / kernel；**未重启**共享面。
