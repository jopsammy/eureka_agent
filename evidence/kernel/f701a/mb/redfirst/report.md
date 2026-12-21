# MB-5 · 红先证 + 器械自检（report.md）

> 叶：`MB-5`（F701-a-MB · P-MB-3）；执行日 2026-11-15；证据域 `test_reports/f701a/mb/redfirst/**` 与 `test_reports/f701a/mb/runs/**`。
> 环境：共享核 4096 / 共享桥 8770 **DOWN**，无 dev 实例；`env_id=483ce87b`；本轮全部为 **fixture / 离线**，不启动 dev、不重启共享面、不碰 23333、不用真实 provider。

## 〇、AD-1 意图对齐（首段）

本叶服务 **FC-MB-5**（红先证 + 器械自检）。**用户可观测结果 = 后续 MB 分布结论是否可信**：若判据恒真/恒假，或观测动作其实没发生，则 MB-1/2/3/4 报出的任何 N 分布、段分解、桥可用性数字都不可采信。四问：**① 回答哪个设计问题**——这些判据是不是**非恒真/非恒假**（能否真的红、能否在真实输入上真的绿）；**② 服务谁的哪个决策**——IS/INT/GN-004 是否**可采信 MB 数字**（以及 final manifest 是否可引用）；**③ 结论翻转会改变什么**——若任一类判据被证明恒真/恒假，则对应 MB 指标判据作废（`D-T1`），依赖它的 IS 验收参照、INT 对账口径、SLO 基线全部降级为「不可用输入」；**④ 是否仍是输入而非 gate**——是。MB 只产出判据可信度证据，不阻断 TX/BP/IS 设计起步（spec J-MB-3 / IA-6），也不写产品红绿。

## 一、结论（三值）

| 项 | 值 | 依据 |
|---|---|---|
| 三类断言（采样完整性 / 可区分性 / 超时≠不存在） | **每类 RED 实际红 + GREEN 实际绿** | 6 次 adapter 运行（`result.json` 实读，见 §三/§五） |
| `redfirst.json` schema（`mb.redfirst/1.0.0`） | **0 问题**（自校 + 独立 `Draft7Validator` 双跑） | §六 |
| 器械自检（观测发生性） | **观察动作确实发生**（样本计数 / 11 个 mark / 真实 socket accept+timeout 日志） | §四 |
| **本叶三值** | **`未闭合`** | 产物面已满足 FC-MB-5；未闭合因由见 §八（GN-004 未审；checklist §六 的 `IS-MB-1/2/3` 需 dev 实例 → `当前不可判定`） |

> **不写产品红绿**：本叶证据只证明「判据可红可绿、观测确实发生」，不是 MB/IS/BP 的能力结论；也不是 gate。

## 二、三类断言表（RED 实际红 / GREEN 实际绿 / 证据路径）

| 断言 | 判据代码路径（导入，未复制） | RED（期望 `AssertionError`） | 实测 | GREEN | 实测 | 证据（case 目录） |
|---|---|---|---|---|---|---|
| **RF-MB-1** 采样完整性 | `n_scan/analyze_n_scan.py::require_seven`（sha256 `7d7e48bb…bcbf`） | 每档真实样本截断 3 → 断言 `n==7` | **`AssertionError: tier N=10 requires 7 samples, got 3`**，exit 1，adapter `FAIL` | 完整 7 样本 ×6 档 | **PASS**，exit 0，84 metric 全 `ok`，`min_n=7` | `runs/20261115T080304Z_rf_mb5_sampling_red/rf_mb5_sampling_red`；`…080315Z_rf_mb5_sampling_green/…` |
| **RF-MB-2** 段可区分性 | `profiler/analyze_trace.py::check_distinguishable` + `merge_commit_and_layout`（sha256 `d1d7c32a…33cd`） | 用 MB-2 自己的算子把 commit/layout/paint 合并成一段 → 断言「可区分」 | **`AssertionError: segment_not_distinguishable: layout_ms=8.710 != boundary_diff(1.688)`**，exit 1，adapter `FAIL` | 真实 `terminal.trace.json` 走 `analyze()` 全路径 | **PASS**，11 mark 齐，`abs_err_ms=0.0 ≤ 1.0` | `…080320Z_rf_mb5_distinguish_red/…`；`…080326Z_rf_mb5_distinguish_green/…` |
| **RF-MB-3** 超时≠不存在 | `bridge_probe/probe_bridge.py::classify_transport` + `attempt_http` + `listener_check` + `fetch_with_retry`（sha256 `9c79a8f1…55a4`） | 本地 socket **accept 后永不响应**，断言 `status=="unavailable"` | **`AssertionError: … observed 'need_confirm' (reason='connect_timeout_without_independent_confirmation')`**，exit 1，adapter `FAIL` | 同一输入断言 `status ∈ {need_confirm, UNDECIDABLE(timeout)}` | **PASS**，`need_confirm`，attempts=3，accepts=3 | `…080334Z_rf_mb5_timeout_red/…`；`…080355Z_rf_mb5_timeout_green/…` |

**RED 形态核对（防假红）**：三次 RED 均由聚合器机判 `stderr` 的**最后一个异常类 == `AssertionError`**，且 adapter `status=FAIL`、`exit_code=1`、`wall_violation=false`。排除了语法错误/导入失败/环境错误（`SyntaxError` / `ModuleNotFoundError` / `FileNotFoundError` / `TimeoutError` 等一律判不合格）。三次 RED 的 stderr 栈帧均落在**上游判据函数**（`analyze_n_scan.py:126` / `analyze_trace.py:234`），不是本叶脚本内自造断言。

**非恒真 / 非恒假（两向证据，同一函数）**：

| 断言 | 同一判据函数在「红侧输入」 | 同一判据函数在「绿侧输入」 | 结论 |
|---|---|---|---|
| RF-MB-1 | 3 样本 → AssertionError | 7 样本 → 通过 | 非常量（可变） |
| RF-MB-2 | 合并段 → AssertionError | 真实分段 → 通过 | 非常量（可变） |
| RF-MB-3 | `unavailable` 断言在静默 peer 上失败 | `need_confirm` 断言通过 | 非常量（**且**：`unavailable` 分支由 MB-3 自身 offline 矩阵的 `closed_port` 用例交叉见证——`bridge_probe/fixtures/offline_result.json`，本轮**引用不重跑**） |

**反事实完整性（RED 不是坏夹具）**：每类 RED 先自证「基线侧成立」再施加唯一的变因（截断 / 合并 / 静默 peer），所以 RED 若不变红只能是判据缺陷（`D-T1`），不会是输入坏了：
- 采样：截断前先断言源 6 档各 `7/7`（实测 `{10:7,20:7,50:7,100:7,160:7,200:7}`），再截断到 `3`；
- 可区分性：先在**未合并**分段上跑同一个 `check_distinguishable` 通过（`baseline_ok=true`），再跑合并段；
- 超时：先证明 socket **真的 accept 了**（3 次）且 transport **真的 timeout**（`kind=timeout`）且独立 LISTEN **真的看见**（`listening=true`），才做断言。

## 三、器械自检证据（观测动作确实发生）

完整机读件：`redfirst/instrument_self_check.json`（由聚合器把六个 run 的观测片段**原样嵌套**，无手抄数字，sha256 见 §六）。

**（1）采样类 —— 样本目录/文件实测计数 + run_id**

```text
fixture files read : 6   (fixture_samples_N{10,20,50,100,160,200}.json, 每个带 sha256 + bytes)
sample_count_total : 42
source_tier_counts : {"10":7,"20":7,"50":7,"100":7,"160":7,"200":7}
truncated(red)     : {"10":3,"20":3,"50":3,"100":3,"160":3,"200":3}
source_run_ids     : fixture_10_7064 / fixture_20_7064 / fixture_50_7064 / fixture_100_7064 /
                     fixture_160_7064 / fixture_200_7064
```

**（2）可区分性类 —— trace 实际 mark 列表 + `segment_sum_check.abs_err`**

```text
marks_found (11/11) : commit, frame_emit, iso, label_end, label_layout, paint, render_end,
                      render_start, store_post, store_pre, stream
commit_count       : 1  (与 marks.commit 计数一致)
abs_err_ms         : 0.0   tolerance_ms: 1.0
trace sha256       : 见 artifacts/rf_distinguish_{red,green}.json → trace.sha256
```

**（3）超时类 —— 真实 socket accept / timeout 日志（本地夹具端口）**

```text
port            : 24000        (range 24000-24999；forbidden 4096/4097/8770/23333 respected)
behaviour       : accept then never write a byte (silent peer)
accepts         : 3   → [{n:1, peer:"127.0.0.1:1523", t_mono_rel_s:0.004 },
                          {n:2, peer:"127.0.0.1:1524", t_mono_rel_s:5.034 },
                          {n:3, peer:"127.0.0.1:1542", t_mono_rel_s:10.057}]
attempts        : 3   (per-request 5s, max 2 retries —— 与 MB-3 同口径)
kind / raw_error: timeout / "TimeoutError: timed out"  (sha256 3a63579d…81bc)
LISTEN 独立确认 : listening=true, listeners=[{ip:127.0.0.1, port:24000, pid:<本进程>}]
elapsed_ms      : 15078.499 (green) / 15077.412 (red)
finally 清理    : 每条 accept 的 conn、server socket、acceptor 线程均已关闭/join(5s)
```

> 自检口径：上述任一项不成立时脚本**不进入断言**，打印 `INSTRUMENT_NOT_OBSERVED…` 并 `exit 2`；此时聚合器会把该断言判为 `instrument_self_check.observed=false` 并令 `redfirst.json` = `FAIL`。本轮六次运行全部 `observed=true`。

## 四、交付物与 sha256

| 文件 | 大小 | sha256 |
|---|---|---|
| `rf_common.py`（共用墙体/资源门/progress，非判据） | 3501 | `c109a40b1e44dc05dba7fa450f6422f211fdbda392341b058bbc2d74783f5afa` |
| `rf_sampling.py` | 11353 | `1ae4f0acd09861acb62b9b3cc01d6917f73e3f396d8dd10cc0651804359003a4` |
| `rf_distinguish.py` | 12025 | `a8afd535db71b816fbf96a348001a540abdd8bb467bf16b15cb2c3e6d31cf7a2` |
| `rf_timeout.py` | 12507 | `4b49acfc8411a7d550c678ccd0db5f09c33da632e4a66304252333878767d011` |
| `aggregate_redfirst.py` | 15576 | `2cf8bb291dc162c16ea19601a8f11a119e485154a75bfa4e02d9215a2698a92d` |
| `redfirst.json`（`mb.redfirst/1.0.0`） | 10550 | `bf571dacf3af4a9b1811f764898900af4118b52d0f281c46bb172ec2f1fc8d1e` |
| `instrument_self_check.json` | 20593 | `c46a86390ab73bf86254de9a10c91991bbcf64178bb703863c028c866f8759eb` |

判据来源（import，未复制；sha256 由脚本运行时自证并写入 artifact 的 `judgement_code`）：

| 上游判据文件 | sha256 |
|---|---|
| `n_scan/analyze_n_scan.py` | `7d7e48bb2f67982b64a411cbf0200f5325a512639d763bc3f0780e5066a9bcbf` |
| `profiler/analyze_trace.py` | `d1d7c32a17191c3c8ce0285f571d3a7db3b8331ca3c439a88ea7b7aa2c3733cd` |
| `bridge_probe/probe_bridge.py` | `9c79a8f14c226c6a0e04eab20d762709c9e5f3f8d9e77cbf5eaaeededb6d55a4` |
| `schema/redfirst.schema.json`（冻结） | `88d63d43821c4c3f317d5cb52872cf22f3fe8b0cad688349cd61ada5228c1d82` |

**辅助证据**：`redfirst/is/*.json`（6 个观测片段）、`redfirst/artifacts/*.json`（6 个 run 明细，含 fixture sha256 / marks / counters）。

## 五、七次 adapter 运行与九件套

全部经唯一入口 `test_reports/_harness/test_entry_adapter.py`；`case=120s / whole=120s / step=30s / stall=30s`，未加墙、未用 `PIPE`。

| # | case | adapter 状态 | exit | wall_actual | wall_violation | orphans | 九件套 |
|---|---|---|---|---|---|---|---|
| 1 | `rf_mb5_sampling_red` | FAIL（期望形态） | 1 | 0.526s | false | 0 | 齐 |
| 2 | `rf_mb5_sampling_green` | PASS | 0 | 0.523s | false | 0 | 齐 |
| 3 | `rf_mb5_distinguish_red` | FAIL（期望形态） | 1 | 0.529s | false | 0 | 齐 |
| 4 | `rf_mb5_distinguish_green` | PASS | 0 | 0.523s | false | 0 | 齐 |
| 5 | `rf_mb5_timeout_red` | FAIL（期望形态） | 1 | 15.463s | false | 0 | 齐 |
| 6 | `rf_mb5_timeout_green` | PASS | 0 | 15.424s | false | 0 | 齐 |
| 7 | `rf_mb5_aggregate`（**v3 = 最终**） | PASS | 0 | 0.522s | false | 0 | 齐 |

九件套 = `result.json / time_wall.json / preflight.json / cmd.json / stdout.log / stderr.log / progress.txt / resources.json / orphans.json`（逐 case 机判缺失列表 = 空）。

**运行沿革（如实登记，不删旧证据）**：
- 聚合跑过 3 次：`…080425Z_rf_mb5_aggregate`（首版，只写 `redfirst.json`）、`…080451Z_rf_mb5_aggregate_v2`（增加 `instrument_self_check.json` 合成）、`…080534Z_rf_mb5_aggregate_v3`（**最终**，修 stderr 解码）。
- 三次聚合的**六次 RED/GREEN 输入完全相同、断言未改**，输出 `redfirst.json` 仅 `RF-MB-2.red.observed` 一处由乱码恢复为原文（见 §七 `D-T2-1`）。旧目录保留可复算，**不择优**（不是分布样本，无「选好的一组」问题）。

## 六、`redfirst.json` schema 校验

- 聚合器内置 `Draft7Validator` + `check_schema`：`SCHEMA_PROBLEMS 0`。
- 独立复核（不同代码路径，直接 `jsonschema`）：`independent_schema_errors = 0`；`kind=mb.redfirst`、`env_id=483ce87b`、`status=PASS`、`assertions=3`。
- 每项断言均含 `red{cmd,expected,observed,exit_code,assertion_error,evidence}` / `green{cmd,observed,exit_code,pass,evidence}` / `falsifiable=true` / `instrument_self_check{observed,evidence,action_check,...}`。

## 七、缺陷登记（测试缺陷纪律）

| 类别 | 编号 | 内容 | 处置 |
|---|---|---|---|
| `D-T1` 判据恒真/恒假 | — | **无**（三类均两向可变，§二） | 不触发「判据作废」 |
| `D-T2` 器械/证据 | `D-T2-1` | 聚合器首版按 utf-8 读子进程 `stderr`，而上游 `analyze_trace.py` 的中文断言消息在本机按 cp936 落盘 → `observed` 出现替换字符 | 改为 utf-8 → cp936 回退解码；**不影响任何判定**（`stderr_last_exception`/`exit_code` 均未变），v1/v2 证据保留 |
| `D-T2` 器械/证据 | `D-T2-2` | `rf_timeout` 首版 `transport_really_timed_out` 的布尔表达式有冗余 `or`，结论虽同但可读性差 | 运行前已收敛为 `kind=="timeout" and attempts>=1`（未产生任何已判绿/红的错误证据） |
| `D-T3` fixture/环境 | — | 无（fixture 源 6 档均 7/7，trace 11 mark 齐，本地端口全在 24000-24999） | — |
| `D-T4` flake/负载 | — | 无观察（各 case wall ≤15.5s，「无 dev 实例」负载底噪稳定） | — |
| `D-T5` stale/契约漂移 | — | 无（schema 与 env 为 rc 冻结件，sha256 已记录；上游脚本三份 sha256 一致） | — |

## 八、未闭合项 / 阻塞门

1. **GN-004 独立复核未执行**（叶不自闭合）→ 由 MB lead / 上级发起。本叶结论只到「产物齐 + 判据可红可绿 + 观测发生」。
2. **`checklist.md §六` 的 `IS-MB-1/2/3` 未开始**：`IS-MB-1`（reload `timeOrigin` 前后值 + `nav_type`）、`IS-MB-2`（`querySelectorAll().length` 命中数）、`IS-MB-3`（注入文本核侧可检索）**均需 dev 实例**；本轮核/桥 DOWN、无 dev → **`当前不可判定`**（不写成通过，也不写成缺陷）。它们与本叶 §二的三类断言是**不同登记项**，不替代。
3. **`RF-MB-3` 的 `unavailable` 分支未在本叶重跑**（本轮只跑「静默 peer → need_confirm」这一对红/绿）：`closed_port → unavailable` 由 MB-3 offline 矩阵交叉见证（引用，非本轮证据）。若下游需要「unavailable 分支也在我方证据链内」，须另立一次 fixture 跑。
4. **上限口径**：本叶全部为 fixture；`measurement_scope=fixture`，任何下游引用必须与 live 证据分开表述，不得把 fixture 红先证冒充 live 器具已验。
5. **不加墙、不重启共享面**：本轮未触发任何 `BLOCKED` / `TIMEOUT` / `STALL` / `UNDECIDABLE`；若他支线需要 live 复核，须待核/桥恢复并按 §4.15 协同。

## 九、复算命令（逐条可跑）

```powershell
# RF-MB-1 RED（期望 adapter FAIL / exit 1 / stderr 末异常 = AssertionError）
python test_reports\_harness\test_entry_adapter.py --script test_reports/f701a/mb/redfirst/rf_sampling.py --script-arg --mode --script-arg red --case-id rf_mb5_sampling_red --evidence-dir test_reports/f701a/mb/runs/<utc>_rf_mb5_sampling_red --cwd D:\eureka_agent --case-timeout-s 120 --whole-timeout-s 120 --step-timeout-s 30 --stall-s 30

# RF-MB-1 GREEN（期望 PASS / exit 0）
python test_reports\_harness\test_entry_adapter.py --script test_reports/f701a/mb/redfirst/rf_sampling.py --script-arg --mode --script-arg green --case-id rf_mb5_sampling_green --evidence-dir test_reports/f701a/mb/runs/<utc>_rf_mb5_sampling_green --cwd D:\eureka_agent --case-timeout-s 120 --whole-timeout-s 120 --step-timeout-s 30 --stall-s 30

# RF-MB-2 RED / GREEN（同上模式，脚本换 rf_distinguish.py）
# RF-MB-3 RED / GREEN（同上模式，脚本换 rf_timeout.py；单跑约 15s = 3 × 5s timeout）

# 聚合（六次运行完成后；产出 redfirst.json + instrument_self_check.json）
python test_reports\_harness\test_entry_adapter.py --script test_reports/f701a/mb/redfirst/aggregate_redfirst.py `
  --script-arg --red-sampling --script-arg <red_sampling_case_dir> `
  --script-arg --green-sampling --script-arg <green_sampling_case_dir> `
  --script-arg --red-distinguish --script-arg <red_distinguish_case_dir> `
  --script-arg --green-distinguish --script-arg <green_distinguish_case_dir> `
  --script-arg --red-timeout --script-arg <red_timeout_case_dir> `
  --script-arg --green-timeout --script-arg <green_timeout_case_dir> `
  --case-id rf_mb5_aggregate --evidence-dir test_reports/f701a/mb/runs/<utc>_rf_mb5_aggregate --cwd D:\eureka_agent --case-timeout-s 120 --whole-timeout-s 120 --step-timeout-s 30 --stall-s 30
```

本轮实参（可直接复跑）：

```text
--red-sampling        test_reports/f701a/mb/runs/20261115T080304Z_rf_mb5_sampling_red/rf_mb5_sampling_red
--green-sampling      test_reports/f701a/mb/runs/20261115T080315Z_rf_mb5_sampling_green/rf_mb5_sampling_green
--red-distinguish     test_reports/f701a/mb/runs/20261115T080320Z_rf_mb5_distinguish_red/rf_mb5_distinguish_red
--green-distinguish   test_reports/f701a/mb/runs/20261115T080326Z_rf_mb5_distinguish_green/rf_mb5_distinguish_green
--red-timeout         test_reports/f701a/mb/runs/20261115T080334Z_rf_mb5_timeout_red/rf_mb5_timeout_red
--green-timeout       test_reports/f701a/mb/runs/20261115T080355Z_rf_mb5_timeout_green/rf_mb5_timeout_green
```

单条机判（不经 adapter，仅用于人工 10 分钟复核 `redfirst.json`）：

```powershell
python -c "import json,jsonschema; s=json.load(open(r'test_reports/f701a/mb/schema/redfirst.schema.json',encoding='utf-8')); d=json.load(open(r'test_reports/f701a/mb/redfirst/redfirst.json',encoding='utf-8')); print(len(list(jsonschema.Draft7Validator(s).iter_errors(d))))"
```

## 十、交接（三段）

- **(1) 工程过程**：读四锚 + 上游三叶产物 → 确认判据函数可 import（记录三份 sha256）→ 写 `rf_common/rf_sampling/rf_distinguish/rf_timeout` → 6 次 adapter 运行（3 RED 实际红、3 GREEN 实际绿）→ 聚合 v1/v2/v3 → schema 自校 + 独立复核 → 本报告。
- **(2) 交接状态**：MB-5 **产物面已达成**；叶三值 = **`未闭合`**（GN-004 未审 + `IS-MB-1/2/3` 需 live → `当前不可判定`）。**不是 gate**，不写产品红绿。
- **(3) 最终结果**：三类断言均「RED 期望 `AssertionError` 且实际红 / GREEN 正向通过」；器械自检含观测发生性证据（42 样本 / 11 mark / 3 次真实 accept + timeout）；`redfirst.json` 过 `mb.redfirst/1.0.0`（0 问题）；`D-T1` 无命中。未闭合项见 §八。
