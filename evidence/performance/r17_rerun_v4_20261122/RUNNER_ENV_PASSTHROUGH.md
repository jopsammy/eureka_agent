# R17-RERUN-V4 · Leaf R — runner 可配置化与环境透传

> 写面：仅 `test_reports/r17_rerun_v4_20261122/**`。本叶未采样、未启停栈、未触碰 dev-77 / 共享核桥 / Cherry / public / current-note。
> 属性：harness 改动 + 离线性红先证。**不构成任何产品闭合结论。**

## 1. 改动清单（file:line）

### 1.1 `_harness/run_r17_root_n21_v4.py`

| 位置 | 改动 |
|---|---|
| `:63` | `DEFAULT_BATCH_NAME = BATCH_NAME`（默认名保持 `R17_ROOT_N21V4`） |
| `:113-114` | `DEFAULT_MAX_SEGMENTS` / `DEFAULT_MAX_ATTEMPTS`（默认 8 / 60） |
| `:129-137` | `PASSTHROUGH_ENV_KEYS`（6 键）与 `ARGS_EFFECTIVE` |
| `:183-197` | `env_passthrough_report()` / `apply_env_passthrough()`：只透传父进程已存在的键；缺失/空值不注入空键；报告只含键名 + 是否设置 |
| `:199-259` | `configure_run()`：`--batch-name` → `OUT_ROOT = runs/<NAME>`；`--max-segments` / `--max-attempts` 覆盖；拒绝路径分隔符/相对名/保留设备名/尾点尾空格（`:211-222`）；同步 `STOP_CONDITIONS`、`R17_CDP_CACHE`、`rp.CACHE_PATH` |
| `:504-528` | `_restart_env(source=None)`：默认父进程 env，返回前 `apply_env_passthrough(env)`（`:528`）；kernel_launcher / start_dev / launch_dev70 / bridge 共用此 env，每次受控重启重新构造 |
| `:771-788` | `_case_env(source=None)` 同样透传（`:788`）；`source` 仅为离线测试 seam，生产恒为父进程 env |
| `:895` | `SUMMARY.json` 顶层 `args_effective` / `env_passthrough` |
| `:958-980` | `run_batch()`：未配置时补默认；**非空 OUT_ROOT 直接 REFUSE（rc=2）**；`makedirs` 失败也转 rc=2 而非 traceback |
| `:984-989` | `preflight.json` 写入 `args_effective` / `env_passthrough`（键名 + bool，不写值） |
| `:1485` | `--check-only` 输出 `batch_name` / `args_effective` / `env_passthrough` |
| `:1497-1510` | CLI 新增 `--batch-name` / `--max-segments` / `--max-attempts`；非法值返回 rc=2 |

### 1.2 `_harness/run_p5_ss_n21_v4.py`

同构改动（默认名保持 `P5_SS_N21V4`）：

| 位置 | 改动 |
|---|---|
| `:62` / `:110-111` | 默认名、默认预算常量 |
| `:127-135` | 透传键与 `ARGS_EFFECTIVE` |
| `:186-262` | 三个纯函数（与 root 同语义；保留名校验 `:212-225`） |
| `:499-523` / `:765-782` | `_restart_env()` / `_case_env()` 透传 |
| `:899` / `:987-992` | summary / preflight 字段 |
| `:961-980` | `run_batch()` 非空目录拒绝 + `makedirs` 兜底 |
| `:1511` / `:1523-1536` | check-only 字段 / CLI |

### 1.3 新增 `_harness/redfirst_env_v4.py`

离线红先证脚本；产物 `_harness/redfirst_env_v4.json`。

## 2. CLI 示例

```powershell
# 语法/路径/端口守卫自检（不接触栈）
python test_reports/r17_rerun_v4_20261122/_harness/run_r17_root_n21_v4.py --check-only
python test_reports/r17_rerun_v4_20261122/_harness/run_p5_ss_n21_v4.py --check-only

# 新 run 使用新 batch 目录（不得复用已存在目录）
python test_reports/r17_rerun_v4_20261122/_harness/run_r17_root_n21_v4.py `
  --batch-name R17_ROOT_N21V5 --max-segments 8 --max-attempts 60

python test_reports/r17_rerun_v4_20261122/_harness/run_p5_ss_n21_v4.py `
  --batch-name P5_SS_N21V5 --max-segments 8 --max-attempts 60

# 操作者注入透传键（值由上层决定；runner 不硬编码）
$env:EUREKA_LEASE_TTL_MS = "180000"
$env:EUREKA_KERNEL_CONFIG_PATH = "D:\path\to\kernel_config_70.json"
$env:EUREKA_KERNEL_WRITE_LAG_MS_MAX = "5000"
$env:TASK_MAX_DEPTH = "3"
$env:MAX_TOOL_ROUNDS = "12"
$env:MAX_MODEL_CALLS = "16"
```

- `OUT_ROOT = test_reports/r17_rerun_v4_20261122/runs/<batch-name>`。
- 默认名不变：省略 `--batch-name` 时仍是 `R17_ROOT_N21V4` / `P5_SS_N21V4`。
- 已存在且非空的 `OUT_ROOT`（含旧 samples/segments）→ 直接 REFUSE，rc=2；不做续跑合并。

## 3. 透传键与语义

| 键 | 语义 |
|---|---|
| `EUREKA_LEASE_TTL_MS` | AEP 写租约 TTL（由操作者/上层给值） |
| `EUREKA_KERNEL_CONFIG_PATH` | 核配置绝对路径（供启动链/守护链定位 config） |
| `EUREKA_KERNEL_WRITE_LAG_MS_MAX` | 写平面 lag 上限 |
| `TASK_MAX_DEPTH` | 工具调度深度上限 |
| `MAX_TOOL_ROUNDS` | 工具轮次上限 |
| `MAX_MODEL_CALLS` | 模型调用上限 |

- **只透传，不赋值**：`apply_env_passthrough` 仅复制 `source` 中已存在且非空的键；缺失或空串**不创建空键**。
- **每次受控重启保持**：`restart_instance()` 每次重新调用 `_restart_env()`；kernel_launcher / `start_dev --stop` / `launch_dev70` / bridge 启动均使用该 env。
- **证据不落值**：`preflight.json` / `SUMMARY.json` / `--check-only` 只记录 `键 -> true|false`，不写值（避免密钥/路径泄露语义之外的敏感值）。

## 4. 复算命令与证据

### 4.1 语法自检

```powershell
python -c "import ast,io; [ast.parse(io.open(f,encoding='utf-8').read()) for f in [r'test_reports\r17_rerun_v4_20261122\_harness\run_r17_root_n21_v4.py', r'test_reports\r17_rerun_v4_20261122\_harness\run_p5_ss_n21_v4.py', r'test_reports\r17_rerun_v4_20261122\_harness\redfirst_env_v4.py']]; print('AST_OK')"
```

结果：三文件 `AST_OK`。

### 4.2 红先证（离线）

```powershell
python test_reports/r17_rerun_v4_20261122/_harness/redfirst_env_v4.py
```

产物 `_harness/redfirst_env_v4.json`（控制台副本 `_harness/evidence_env_v4/redfirst_console.json`），实测：

```text
green_n=14  green_fail_n=0  red_n=10  red_fail_n=0  all_ok=true  wall_s≈0.09
```

| 类别 | 用例 | 观测 |
|---|---|---|
| GREEN | 6 键逐字复制 / 未列变量不复制（源中含额外键）/ 缺失或空值不注入 / **builder 接线（spy 证明真调用）** / 报告仅 bool / batch+预算覆盖+全部路径 globals+`rp.CACHE_PATH` / 非法名拒绝 | 全部 pass |
| RED（反事实） | 删除 `EUREKA_LEASE_TTL_MS` 后“键存在”断言必须失败 | `AssertionError` 如期发生 |
| RED（反事实） | 空实现（不复制）被判失败 | `AssertionError` 如期发生 |
| RED（反事实） | 半实现（仅 3/6 键）被判失败 | `AssertionError` 如期发生 |
| RED（反事实） | **未接线的 restart builder**（不调用 passthrough）被判失败 | `AssertionError` 如期发生 |
| RED（反事实） | **未接线的 case builder** 被判失败 | `AssertionError` 如期发生 |

关键修正：两个 builder 都以 `dict(source)` 为基底，因此「输出里能看到键」本身可能是平凡真（继承而非透传）。`_assert_builder_is_wired` 用 **spy 替换 `apply_env_passthrough`** 并令其成为唯一供值方：若 builder 未调用它，键就会消失、断言失败。对应的两个 RED 用「未接线 builder」证明该断言能红。

RED 在 `redfirst_env_v4.json` 中记为 `observed="assertion_error_as_expected"`；若 RED 未抛断言，脚本整体 `all_ok=false`。这证明 GREEN 断言非恒真。

### 4.3 `--check-only`（离线）

原始输出落 `_harness/evidence_env_v4/check_only_{root,p5}_{default,probe}.json`；`AST_OK` 落 `ast_parse.txt`；文件 SHA256 落 `sha256.txt`。

| 命令 | 结果 |
|---|---|
| root 默认 | `ok=true`，`out_root=runs/R17_ROOT_N21V4`，8/60 |
| P5 默认 | `ok=true`，`out_root=runs/P5_SS_N21V4`，8/60 |
| root `--batch-name R17_LEAF_R_PROBE --max-segments 2 --max-attempts 5` | `ok=true`，`runs/R17_LEAF_R_PROBE`，2/5；**未创建目录** |
| P5 `--batch-name P5_LEAF_R_PROBE --max-segments 3 --max-attempts 7` | `ok=true`，`runs/P5_LEAF_R_PROBE`，3/7；**未创建目录** |

### 4.4 透传证据（布尔，无值）

注入 6 个 env 后 `--check-only`（原文 `evidence_env_v4/check_only_root_envset.json`）：

```text
env_passthrough = {EUREKA_LEASE_TTL_MS:true, EUREKA_KERNEL_CONFIG_PATH:true,
                   EUREKA_KERNEL_WRITE_LAG_MS_MAX:true, TASK_MAX_DEPTH:true,
                   MAX_TOOL_ROUNDS:true, MAX_MODEL_CALLS:true}
NO_VALUE_LEAK   # 输出中检索不到注入的路径值
```

### 4.5 拒绝复用已存在目录

| 场景 | 结果 | 证据 |
|---|---|---|
| 默认目录已有 samples/segments | `REFUSE: sampling artifacts already exist`，rc=2（两 runner） | `refuse_root_default.txt` / `refuse_p5_default.txt` |
| `--batch-name _LEAF_R_REFUSE_PROBE` + 预置非空目录 | `REFUSE: output dir already exists and is not empty`，rc=2 | `refuse_nonempty_batch.txt` |
| `--batch-name CON`（保留设备名） | `bad_cli_args`，rc=2 | `cli_reject_reserved.txt` |

所有调用均在 readiness / 栈接触之前返回；未启动/停止任何进程。

## 5. 未闭合项（明确列出）

1. **`EUREKA_LEASE_TTL_MS` 在 kernel_launcher 路径被硬编码覆盖**：`test_reports/r17/_harness/kernel_launcher_r17.py:97-99` 定义 `WINDOW_ENV = {"EUREKA_LEASE_TTL_MS": "180000"}`，并在 `:244` `env.update(WINDOW_ENV)`。该文件不在本叶写面（仅 V4 目录可写），因此 runner 层虽逐字透传，初始核启动链仍会把该键覆盖为 180000。若上层需要其它值，须另行授权修改该 launcher（产品/测试链侧）。
2. **guardian respawn 的 config 选择仍未被本叶证实**（口径已按独立复核修正）：`modules/模块0_核适配层/kernel_guardian.py` 的生产 respawn 路径是 `_spawn_and_bind` → `sanitize_kernel_env(self.env, port, self.config_path, ...)`（`:2212`）。该函数先 pop `INSTANCE_ENV_KEYS`（`:987-988`，`EUREKA_KERNEL_CONFIG_PATH` 列于 `:165`），随后**重新注入** `EUREKA_KERNEL_CONFIG_PATH`（`:997-998`），且 `self.config_path` 会读操作者 env（`:1491-1492`）。因此「该键进不了核子进程 env」的说法**不成立**，已删除。剩余真实缺口：prokaryon 后端 `spawn_cmd`（`:1348-1350`）既不传 `--config` 也不传 `EUREKA_EXEC_CONFIG`，而 prokaryon server 只从 `--config` 或 `EUREKA_EXEC_CONFIG` 选配置（`modules/模块i_EurekaProkaryon/session/server.py:129`）；`EUREKA_KERNEL_CONFIG_PATH` 对该 server 是惰性键。**结论：harness 透传只能保证键到达 guardian 进程 env；respawn 核是否加载 `kernel_config_70.json`、`instance.offset` 是否修复，当前不可判定**（需栈侧只读回读；本叶禁启停栈）。`prepare_env`（`:1356-1375`）仅有测试调用者，不是本缺口依据。
3. **三个调度上限键的消费端未核验**：`TASK_MAX_DEPTH` / `MAX_TOOL_ROUNDS` / `MAX_MODEL_CALLS` 已逐字透传；`kernel_guardian.py:991-993`（`sanitize_kernel_env` 内）只 pop `EUREKA_` 前缀旧键（F701-a），不 pop 无前缀键。`modules/模块0_核适配层` 与 `modules/模块i_EurekaProkaryon` 中未检索到这三个无前缀名的读取点；运行期是否生效未回读 → **当前不可判定**。
3a. **`EUREKA_KERNEL_WRITE_LAG_MS_MAX` 的读取点在 guardian 进程侧**：`kernel_guardian.py:1151-1153` 的 `_write_lag_ms_max()` 读 guardian 自身 `os.environ`；harness 透传可到达该进程，但「重启后实际值」仍属运行期证据，未回读。
4. **未做真实重启回读**：`_restart_env` 每次重启重新构造并有离线断言，但「重启后子进程 env 实际值」属运行期证据，本叶按写面/纪律不采样、不启停栈，未取证。
5. **`EUREKA_EXEC_CONFIG` 不在本任务透传清单**：若后续要直接覆盖 prokaryon respawn 的 config，操作者可自行注入该键；是否纳入 runner 正式透传清单需上层裁决（本叶未擅自扩展清单）。
6. 默认目录已存在旧产物，因此默认 run 现在会立即 REFUSE（与既有拒绝语义一致，仅更早、更严格）。

## 6. 边界声明

- 本文件与改动均为 **harness 层**；未采样、未启停栈、未修改产品 / `public/` / `current-note` / dev-77 / 共享面 / Cherry。
- `redfirst_env_v4.json` 为离线红先证证据，不是 MDLT 跑数，不产生 PASS/FAIL 产品结论。
- 未宣称产品闭合、未宣称 R17 验收通过。


---

## 7. 追加（v5 · 2026-11-22，叶 N21-R2）

> 以下为追加记录；上文 §3/§5 中「6 键」「EUREKA_EXEC_CONFIG 不在清单」为 v4 当时状态，原文保留不回改。

### 7.1 改动

- 
un_r17_root_n21_v4.py / 
un_p5_ss_n21_v4.py：PASSTHROUGH_ENV_KEYS 增加第 7 键 EUREKA_EXEC_CONFIG（只加键；值由父进程注入；缺失/空串不注入空键），模块 docstring 同步。
- 
edfirst_env_v4.py：EXPECTED_KEYS 增加该键；新增 green_exec_config_passthrough（入清单 + 逐字复制 + absent/empty/None 不注入）与两条 RED 反事实（
ed_exec_config_absent_assert_fails、
ed_exec_config_unlisted_detected）。

### 7.2 离线验证

`	ext
ast.parse: 3 files AST_OK
redfirst_env_v4.py: green_n=16 green_fail_n=0 red_n=14 red_fail_n=0 all_ok=true
--check-only (env set): env_passthrough.EUREKA_EXEC_CONFIG = true
`

原文证据：_harness/redfirst_env_v4.json、_harness/evidence_env_v4/check_only_root_exec_env_v5.json。

### 7.3 probe（R17_ROOT_N21_PROBE，max-attempts 6 / max-segments 2）

`	ext
valid_n=1 / attempts=6 / invalid_n=5
invalid_by_class = {invalid(gate_not_reached):3, invalid(dom_flip_missing):1, invalid(wall_artifact):1}
invalid_raw_by_reason = {gate_not_reached_while_busy:1, no_terminal_dom_flip_observed:1,
                         invalid(root_idle_before_gate):2, probe_total_wall_exceeded_100.0s:1}
verdict = UNDECIDABLE(insufficient_valid_samples)
`

- probe 门（valid_n>=4 才进 full）未过 → **未跑 full**，未额外采样。
- 透传有效性正面证据：probe 期间核发生 respawn（PID 变更为 26620），GET :23342/healthz 仍返回 instance.offset=70；probe 证据中检索无 lease_expired。
- EUREKA_EXEC_CONFIG 在 preflight.json / SUMMARY.json / --check-only 中均只记录 	rue（不落值）。

### 7.4 边界

- 本追加未跑 P5；未宣称产品闭合 / R17 验收通过。
