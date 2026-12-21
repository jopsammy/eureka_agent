# DEFAULT_ON_W76 — `F1 v2` 默认开 + 产品栈接线 + fail-closed 链

> **性质 / claim 上限**：`model-conditional`。**不宣称**产品可用 / 九成 / causal / 已闭合。
> 三值口径：**已确认 / 未闭合 / 当前不可判定**（逐项标注，不压扁）。
> **人类裁决（2026-12-01，W76）**：`F1 v2` **默认开**；把默认从 `S0` 切到 `F1 v2` 并把产品栈接线补完整。
> **召回（逐字）**：`G0-zero-mask-meta-discipline-ritual`（显式调用，中层 ref）＋ `M4-ringofamphoreus`（本支线授权写模块0/14 + `start_dev.py`；涉共享核/桥只读、不重启）＋ `cross-branch-coordination`（TSL：共享面只读，不重启、不起重实例）。
> **上游**：`E12/WIRING_F1_W64.md`（F1 接线 + 存储字段残留）、`E12/F1_SPEC.md`（固定点/只追加）、`E14/V2_ROLLOUT_W74.md`（v2 信号层）、`E14/LIVE_E2E_W75.md`（活体线程）。

---

## §0 交接摘要（三段）

- **(1) 工程过程**：读四份上游 → `strategy_arms` 增 `F1-v1`/`F1-v2` 臂并设 `DEFAULT_ARM=F1-v2` → `f1_strategy` 增默认 v2 冷启动快照解析 + `EUREKA_F1_DISABLE` → `producer` 臂归一/v2 解析/禁用开关/F1 臂族存储字段 → `u0_cui_producer` 默认 `--arm F1-v2` → `start_dev` 新增 producer 默认拉起（无窗、自身 PID 清理、`--no-cui` 关）→ 生成随仓冷启动快照 → 9 对单元红先证 + 7 对真实栈红先证 → 真实栈活测（共享桥/核只读 attach）。
- **(2) 交接状态**：`未闭合`（实现 + 自检 + 真实栈活测 OK；**全 electron `start_dev` 实例启动 = BLOCKED(resource)**，见 §5.2；正式 MDLT 适配器入口与人类闭环未做）。
- **(3) 最终结果**：默认臂 = `F1-v2` 可跑、可回 `S0`、fail-closed；真实栈 3 决策 + 1 step 打点（`arm_id=F1-v2`）+ 固定点不减 + `EUREKA_F1_DISABLE=1 → S0` 全成立；证据 `test_reports/f38/f38b_w76_default/20261201T095147Z/`。

---

## §1 默认臂：`F1-v2`（保留 S0/S2/S3/F1-v1 可切）

### 1.1 改动

| 文件 | 改动 |
|---|---|
| `cui/strategy_arms.py` | 新增 `ARM_F1_V1="F1-v1"` / `ARM_F1_V2="F1-v2"`；`F1_ARMS`；`DEFAULT_ARM=ARM_F1_V2`；`normalize_arm` / `is_f1_arm` / `resolves_v2`；`validate_config` 默认 `enabled=True, arm=DEFAULT_ARM`；`is_strategy_active` 纳入全部 F1 臂 |
| `cui/f1_strategy.py` | `F1_DISABLE_ENV="EUREKA_F1_DISABLE"`；`f1_disabled()`；`DEFAULT_V2_SNAPSHOT_FILENAME`；`default_v2_snapshot_path()`（随仓冷启动快照） |
| `cui/producer.py` | `EUREKA_F1_DISABLE` 一键关（强制 S0 + `f1_disabled_by_env` 告警，不静默）；臂→v2 解析（`F1-v2`→v2 / `F1-v1`→v1 / legacy `F1` 看 `f1_v2` 旗标）；`F1-v2` 无显式快照时解析随仓冷启动快照；存储 `trace_fields` 与决策分支改按 **F1 臂族**（`F1_ARMS`），`arm_id` 记真实臂名 |
| `modules/模块0_核适配层/u0_cui_producer.py` | `--arm` 默认 `F1-v2`，choices 含 `S0/S2/S3/F1/F1-v1/F1-v2`；F1 臂自动开启策略；post-exec write 剥离门纳入 `F1-v1/F1-v2`；启动即写 `f1_arm_state.json` 活体标记 |
| `start_dev.py` | 产品栈默认拉起 producer（§3） |

### 1.2 默认语义（关键）

- **产品入口默认**：`u0_cui_producer --arm` 默认 `F1-v2`；`strategy_arms.validate_config()` 默认 `enabled=True, arm="F1-v2"`。
- **库默认不变（保护 S0 回归）**：`CheckpointProducer(ws, dd)` 仍默认 `arm=ARM_S0`（显式传参），S0 路径 byte-for-byte 不变（`test_f38b_wiring_s0_regression` 3/3 绿）。
- **冷启动**：`F1-v2` 无 `--f1-snapshot` → 用随仓 `cui/f1/snapshots/cold_start_v2.json`（`F1PolicyV2` + 稀疏结构先验 `p0≈0.0638`）。该文件缺失/损坏/版本不符 → **fail-closed 回 S0 并告警**（§2）。

---

## §2 fail-closed 链（缺失 / 损坏 / 版本不符 → S0 + 告警；一键关）

| 触发 | 行为 | 证据（单元） |
|---|---|---|
| 显式/默认快照**缺失** | `F1Unavailable` → `_arm="S0"` + `f1_load_failed` 告警，不伪造决策 | W76 Pair2 |
| 快照**损坏**（非法 JSON） | 同上 → S0 + 告警 | W76 Pair3 |
| 快照**版本不符**（`F1PolicyV2.load` 版本/bucket_spec 校验失败） | 同上 → S0 + 告警 | W76 Pair4 / 真实栈 redfirst `snapshot_version_guard` |
| **`EUREKA_F1_DISABLE=1`**（一键关） | 构造期强制 `arm=S0`、`enabled=False` + `f1_disabled_by_env` 告警 | W76 Pair5 + 真实栈 disable 探针（marker `arm=S0, disabled=true`） |
| 运行期 `p()` 异常 | 该步跳过 + `f1_decision_failed`，不中断整轮（W64 既有） | W64 |

> 纪律：**无一静默** —— 每次回退都留 `f1_load_failed` / `f1_disabled_by_env` 历史记录，且 `f1_arm_state.json` 活体标记如实反映最终生效臂。

---

## §3 `start_dev.py` 最小 diff（producer 自启、默认开、可 `--no-cui` 关）

**新增函数（无窗 spawn + 全程报告路径）**：

```python
CUI_PRODUCER_MODULE = '模块0_核适配层.u0_cui_producer'
CUI_DEFAULT_ARM = 'F1-v2'

def _resolve_cui_data_dir(env, tag, offset):
    override = (env.get('EUREKA_CUI_DATA_DIR') or '').strip()
    data_dir = os.path.abspath(override) if override else os.path.join(instance_dir(tag), 'cui')
    os.makedirs(data_dir, exist_ok=True)
    return data_dir

def _spawn_cui_producer(env, bridge_url, data_dir, log_path, *, arm=CUI_DEFAULT_ARM,
                        snapshot='', seed=0):
    startup = subprocess.STARTUPINFO(); startup.dwFlags |= subprocess.STARTF_USESHOWWINDOW
    startup.wShowWindow = 0  # SW_HIDE
    log_handle = open(log_path, 'a', encoding='utf-8', errors='replace')
    try:
        argv = [sys.executable, '-m', CUI_PRODUCER_MODULE,
                '--bridge-url', bridge_url, '--workspace', ROOT, '--data-dir', data_dir,
                '--arm', str(arm), '--timeout', '86400', '--idle-timeout', '86400',
                '--report', cui_producer_report_path(os.path.basename(os.path.dirname(log_path)))]
        if snapshot: argv += ['--f1-snapshot', str(snapshot)]
        if seed:     argv += ['--seed', str(int(seed))]
        return subprocess.Popen(argv, cwd=ROOT, env=env, stdout=log_handle,
                                stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL,
                                creationflags=_NO_WINDOW, startupinfo=startup)
    finally:
        log_handle.close()
```

**拉起点（dev 起来且未早退后、桥已就绪）**：

```python
if not getattr(args, 'no_cui', False):
    cui_arm = (getattr(args, 'cui_arm', None) or CUI_DEFAULT_ARM)
    cui_data_dir = _resolve_cui_data_dir(env, tag, offset)
    env['EUREKA_CUI_DATA_DIR'] = cui_data_dir
    cui_proc = _spawn_cui_producer(env, f'http://127.0.0.1:{actual_bridge_port}',
                                   cui_data_dir, log_path, arm=cui_arm,
                                   snapshot=(args.cui_snapshot or ''),
                                   seed=int(os.environ.get('EUREKA_CUI_SEED', '0') or 0))
    RUNTIME['cui_producer'] = cui_proc
    state.update(cui={'pid': cui_proc.pid, 'arm': cui_arm, 'data_dir': cui_data_dir, ...})
# else: --no-cui → 不拉起（state.cui.disabled='no-cui'）
```

**清理（按自身 PID 树，禁按名）**：`_cleanup_runtime()` 新增

```python
cui_proc = RUNTIME.get('cui_producer')
if cui_proc is not None:
    _terminate_pid_tree(getattr(cui_proc, 'pid', None), 'CUI producer')
```

**CLI**：`--no-cui`（默认不设 = 拉起）、`--cui-arm`（默认 `F1-v2`）、`--cui-snapshot`（默认空 → 随仓冷启动快照）。
**env 单点**：`build_instance_env` 设 `EUREKA_CUI_DATA_DIR = test_reports/instances/<tag>/cui`（producer `--data-dir` 与桥 rollback 面同源、每实例隔离）。
**无窗**：`CREATE_NO_WINDOW (0x08000000)` + `STARTUPINFO SW_HIDE` + `stdin=DEVNULL`（与 `_spawn_prokaryon_server` 同法）。

---

## §4 存储字段（F1 记录必带 + W64 残留语义）

F1 臂族（`F1` / `F1-v1` / `F1-v2`）发布的 checkpoint 记录必带：

| 字段 | 值（实例） |
|---|---|
| `arm_id` | `"F1-v2"`（真实臂名，非硬编码 `"F1"`） |
| `decision_rule` | `"f1_probability"`（step）/ `"window_close"`（turn） |
| `seed` | 真实 seed（如 `20261201`） |
| `propensity` | **字符串**（`format(p,".12g")`，如 `"0.0638"`）；turn 点为 `null` |
| `verified` | **`null`**（W64 残留：verify 是 publish 后回读，记录为 digest 不可变行） |
| `counted` | **`null`**（同上） |

**W64 残留处理**（`E12/WIRING_F1_W64.md §7 人类裁点 1`）：记录级 `verified/counted = null` 为占位；**权威真值**在 `PublishResult.verified`（publish 后回读）与派生 `counted ⟺ persisted ∧ verified`。W76 沿用该语义，**不把 null 当"已验证"**。

真实栈存储实证（`data_f1v2/checkpoints.jsonl`）：
```
{"arm_id":"F1-v2","decision_rule":"f1_probability","seed":20261201,"propensity":"0.0638",
 "verified":null,"counted":null,"trigger":"step:ses_…:1", ...}
{"arm_id":"F1-v2","decision_rule":"window_close","seed":20261201,"propensity":null,
 "verified":null,"counted":null,"trigger":"turn:ses_…:1", ...}
```

---

## §5 验证记录（真实栈，共享核/桥只读 attach）

### 5.1 执行与结果（`test_reports/f38/f38b_w76_default/20261201T095147Z/`）

复现入口：
```
python .trae/specs/f38-b-cui-strategy-search/execution/E14/w76_default_on_e2e.py \
  --out test_reports/f38/f38b_w76_default/<ts> --max-turn-wait-s 45
```

| 环 | 结果 | 判读 |
|---|---|---|
| **产品栈拉起 producer**（`start_dev._spawn_cui_producer` 真实路径） | marker `arm=F1-v2, strategy_active=true, f1_v2=true, f1_version=f1-policy-v2/2.0.0`（pid 24892，随后按自身 PID 停止） | **已确认**（producer 由产品 spawn 函数拉起且默认臂 F1-v2） |
| **live 真实 agent 回合**（真实 session + prompt 200） | 46 帧回放；`boundaries=1`；决策 **3**（全 `arm_id=F1-v2`）；**step 打点 1**（`step:…:1`）；turn 点 `turn:…:1` | **有打点**（决策点 + step 打点） |
| **固定点不减** | S0 回放 turn 集 `{turn:…:1}` ⊆ F1-v2 turn 集 `{turn:…:1}`；`fixed_points_preserved=true`；F1 额外 step=1 | **已确认** |
| **关掉后回 S0** | `EUREKA_F1_DISABLE=1` 探针 marker `arm=S0, disabled=true, strategy_active=false` | **已确认** |
| red-first | 7/7 `all_ok=true`（含 `default_arm_is_f1v2`、`snapshot_missing_fails_closed`、`eureka_f1_disable_to_s0`、`fixed_points_not_reduced`、`snapshot_version_guard`、`s3_feature_forbidden`、`shipped_cold_start_snapshot`） | **全绿** |
| 资源 / 时间墙 | preflight `avail_mb=4429`；`elapsed_s=30.5`（≪120s 案墙） | 时间墙内跑完 |

### 5.2 未闭合 / 当前不可判定

- **全 electron `start_dev` 实例启动 = `BLOCKED(resource_avail_low)`**：本次 `avail_mb=4429 < 6144` 硬门（他支线 dev-121/122 等 22 个 node/electron 在飞，未触碰）。故**未起 electron 渲染层实例**；生产者「被产品栈拉起」以 `start_dev._spawn_cui_producer` 真实路径（同一函数、同一 `u0_cui_producer`、同一默认臂）验证，真实 agent 回合与帧回放跑在**共享核/桥只读 attach**（未重启、未领用 offset 端口）。资源满足（`avail≥6144`）时按 §5.3 可补跑全栈。
- **step 打点稀疏**：本次 3 决策命中 1 step（`p≈6.4%` 下随机）；`emit_rate` 不作"密度"结论（真实密度属 W74 O5 离线判据）。
- **`turn` 固定点来源**：producer 窗口收口（`session.idle` 本次捕获到 1 次，另有一次来自 stop-file 断连收口）；**人类回合起点级固定点 = 当前不可判定**（W75 §7 同口径）。
- **全 electron 栈下 UI/Cherry 侧链路**：`当前不可判定`（未起实例）。
- **共享核 flap（既有现象，非本支线所致）**：活测期内共享核健康（preflight `/healthz=11.16ms`；live 回合真实执行）。活测后观察到 lease `pid=48304 state=degraded`（`kernel_guardian_events.log` 连续 `probe_miss: lease_pid_dead`），随后 guardian/self-heal 于 `17:58:16` 起新核（`pid=11224 generation=1 state=ready`，`/healthz=200`）。`模块i_EurekaProkaryon/data/logs/kernel.log` 显示自 `17:01` 起即反复出现 `listening … state=ready`（既有 flapping，W75 亦记录过 `shard-3` 瞬断 / owner 漂移）。**本支线未 start/stop/restart 共享核**（仅 `GET /healthz` + 经桥建会话跑一轮 + 终止自有 producer PID）；flap 按 §4.15 属共享面既有故障观测，需跨线留意，不归本支线处置。

### 5.3 全栈补跑（资源满足时）
```
set EUREKA_SPECTRUM_OFFSET=186
python start_dev.py --foreground            # 默认拉起 producer(arm=F1-v2)；--no-cui 可关
# 核对：test_reports/instances/dev-186/start_dev_state.json → cui.arm=F1-v2, cui.pid
# 核对：test_reports/instances/dev-186/cui/f1_arm_state.json → arm=F1-v2
# 关断：EUREKA_F1_DISABLE=1 python start_dev.py  → marker arm=S0
```
（全栈需 `avail≥6144MB`；`start_dev --stop` 按自身 PID 树精确清理，含 producer。）

---

## §6 回退规程（一键 / 分级）

| 场景 | 操作 | 结果 |
|---|---|---|
| 运行期一键关 F1 | `EUREKA_F1_DISABLE=1` | producer 回 S0 + 告警，无需改码/重启栈（重启 producer 即生效） |
| 单实例回 S0 | `start_dev.py --cui-arm S0` 或 `--no-cui` | producer 跑 S0 / 不拉起 |
| 显式回 v1 | `--arm F1-v1 --f1-snapshot <v1快照>` | 冻结 W63 v1 策略 |
| 快照坏 | 删除/损坏冷启动快照 | fail-closed 自动 S0 + 告警（不静默） |
| 代码级回退 | 撤销本档代码改动（§9 文件清单） | 默认回 `S0`（旧行为） |

---

## §7 红先证（≥6 对）

**单元（`tests/test_f38b_w76_default_on.py`，9/9 绿）**：默认臂 F1-v2（RED=默认非 F1 必抛）/ 缺失快照回退（RED=不回退必抛）/ 损坏快照 / 版本不符 / `EUREKA_F1_DISABLE` / F1-v2 存储字段 + 固定点不减 / `start_dev` 无窗 spawn + 自身 PID 清理 / `--no-cui` / 随仓冷启动快照可载入。
**真实栈（harness red-first，7/7 绿）**：见 §5.1 red-first 行。

---

## §8 三值状态（不宣称闭合）

- **已确认（model-conditional）**：默认臂 = `F1-v2`（入口 + strategy_arms）；fail-closed 三态（缺失/损坏/版本不符）+ 一键关；producer 由产品 spawn 函数拉起且 arm=F1-v2；live 3 决策 + 1 step 打点（`arm_id=F1-v2`）；固定点不减；`EUREKA_F1_DISABLE→S0`；存储字段齐备（verified/counted=null 占位，权威在 PublishResult）；单元 9 对 + 真实栈 7 对红先证全绿。
- **未闭合**：全 electron `start_dev` 实例启动（资源门 BLOCKED）；正式 MDLT 适配器入口（`test_entry_adapter.py`）与人类闭环；step 密度结论。
- **当前不可判定**：全 electron 栈 UI/Cherry 链路；人类回合起点级固定点；真实密度。
- **不宣称**：产品可用 / 九成 / causal / 已闭合。

---

## §9 文件清单 / task_id 台账

**改动 / 新增**：
- `modules/模块14_崔判官系统/cui/strategy_arms.py`（改）
- `modules/模块14_崔判官系统/cui/f1_strategy.py`（改）
- `modules/模块14_崔判官系统/cui/producer.py`（改）
- `modules/模块0_核适配层/u0_cui_producer.py`（改）
- `start_dev.py`（改）
- `modules/模块14_崔判官系统/cui/f1/snapshots/cold_start_v2.json`（新增，随仓冷启动快照）
- `modules/模块14_崔判官系统/tests/test_f38b_w76_default_on.py`（新增，9 对）
- `.trae/specs/f38-b-cui-strategy-search/execution/E14/w76_default_on_e2e.py`（新增，真实栈 harness）
- 本文件 + 证据 `test_reports/f38/f38b_w76_default/20261201T095147Z/`

| 角色 | subagent_type | actual_agent_id（逐字） | 交付物 | 状态 |
|---|---|---|---|---|
| 本会话（W76 中层，直接执行） | — | `当前不可判定`（本会话未见自身 `task` 工具返回的 `ses_…`；由拉起方回填） | 本文件 + 代码 + 测试 + 证据 | 不宣称闭合 |
