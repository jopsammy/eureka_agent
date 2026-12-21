# MB-1（N 扫描）· 交付报告

> **AD-1 意图对齐（首段，必读）**：本叶服务 **FC-MB-1**（F701-a 的 N 扫描基线）。**用户可观测结果** = 在 N ∈ {10,20,50,100,160,200} 档位下的 **FPS / long task / commit / label / camera 基线可用性**（以及 VM rebuild / DOM 规模），即"大 N 时 UI 侧到底付多少代价"。四问：①**回答哪个设计问题** —— 大 N 是否值得架构级投入（是否必须先做对象级增量 / 换底座）；②**服务谁的哪个决策** —— IS 的 N 目标与底座选择（先分层/窗口/对象增量，还是上 WebGL/Canvas）；③**结论翻转会改变什么** —— 若大 N 代价远低于预期，IS 的优先级与底座可下调；若代价高，则 IS 增量与底座重估提前；④**是否仍是输入而非 gate** —— **是**，MB 只出基线，阈值由 V4 冻结，MB 不阻断 TX/BP/IS 设计起步，也不产出产品红/绿。

---

## 一、三值状态（一句话）

**MB-1 = `未闭合`** —— live N 扫描在当前环境 **必然 BLOCKED**（无 dev 实例、共享核 4096 DOWN、共享桥 8770 DOWN）；
离线分析器与红先证/器械自检 **已真实跑通**（GREEN exit 0、RED 真实 `AssertionError` exit 1、探针消融双向可判），但
**live 采样数据的 6×7 矩阵本轮为 0 条**，故 FC-MB-1 的"N 档位数据齐"未达成；**不伪造任何数字**。

> **adapter 状态 ≠ artifact 状态**（本叶最易误读处）：
>
> | case | adapter 状态 | artifact 状态 | 说明 |
> |---|---|---|---|
> | analyze GREEN | `PASS` (exit 0) | `PASS`（`measurement_scope=fixture`） | 分析器对 **合成样本** 复算成功；**不是 live 基线** |
> | analyze RED | `FAIL` (exit 1) | 无（故意不产 artifact） | **RED 的期望形态**：`AssertionError` 非零退出 = 红先证成立 |
> | run_n_scan（live） | `PASS` (exit 0) | **`BLOCKED(no_dev_instance)`** | 脚本按设计完成（preflight 拒绝、未注入、不伪造）；adapter PASS 只代表"脚本自然结束" |
> | instrument self-check | `PASS` (exit 0) | `PASS` | 探针正/负双向可判（消融） |

---

## 二、交付物（文件名固定，均在 `test_reports/f701a/mb/n_scan/`）

| # | 文件 | 状态 | 说明 |
|---|---|---|---|
| 1 | `run_n_scan.py` | 交付 | CDP 采样器 + 11 道前置配置门；**live 路径本轮不可执行**（见 §六 残差） |
| 2 | `analyze_n_scan.py` | 交付并跑通 | 纯离线复算（nearest-rank、不插值、不跨 env、不补样本、不剔离群）；`--red` 反事实模式 |
| 3 | `fixtures/fixture_samples_N{10,20,50,100,160,200}.json` + `fixtures/README.md` + `fixtures/make_fixtures.py` | 交付 | `measurement_scope="fixture"`，规则与 seed（`701000+N`）可复算 |
| 4 | `n_scan_result.json` | 交付 | live 臂结果：`BLOCKED(no_dev_instance)`，带 preflight 证据路径，`samples=[]`（**无伪造数字**） |
| 5 | `n_scan_summary.json` / `n_scan_summary.csv` | 交付 | 由 **fixture** 复算出的 6 档 × 14 metric 的 `n/p50/p95/max`；`measurement_scope="fixture"` |
| 6 | `redfirst_n_scan.json` | 交付 | RF-MB-1 RED/GREEN 两跑登记（含命令、exit、观测原文、证据目录） |
| 7 | `instrument_self_check.json` | 交付 | 探针**消融自检**（live listener vs 已关闭端口） |
| 8 | `evidence_index.json` | 交付 | 18 份产物 `sha256` + 备注 + 权威证据目录（供 lead 拼 final manifest） |
| — | `segment/README.md` | **未建** | 本叶无 trace 分段需求（segmentation 属 MB-2），建空目录即越界，故不建 |

---

## 三、器械自检：观测动作**确实发生**的证据（不是"已检查"）

### 3.1 live 臂（观测动作 = 前置探针；采样观测未发生，**未声称**）

| 观测类型 | 原始证据（原文，可复算） | 位置 |
|---|---|---|
| 端口 owner 观测 | `23333 -> [{"addr":"127.0.0.1","pid":27940,"name":"Cherry Studio.exe"}]`（psutil，未触碰） | `n_scan_result.json#instrument_self_check.checks[0]` |
| 实例归属（三源之一） | `runtime_ports.json`：`pid=27360, asOf=2026-10-30T19:30:06.625Z`；`psutil`：`NoSuchProcess: process PID not found (pid=27360)` | `preflight/preflight_20261115T073821Z_28808.json#gates[1]` |
| CDP 连接尝试（**失败原始错误**） | `target=127.0.0.1:9333, opened=false, latency_ms=2031.96, error="ConnectionRefusedError: [WinError 10061] 由于目标计算机积极拒绝，无法连接。"` | 同上 `#gates[3]` |
| 核健康 | `GET http://127.0.0.1:4096/global/health -> status=null, error="URLError ... WinError 10061"` | 同上 `#gates[4]` |
| 桥健康 | `GET http://127.0.0.1:8770/healthz -> status=null, error="URLError ... WinError 10061"` | 同上 `#gates[5]` |
| 资源门 | `avail_mb=14666.4 (psutil), self_rss_mb=27.61, floor=6144, rss_limit=1024` | 同上 `#gates[0]` |

> **明确未声称**：`querySelector` 命中数、`performance.timeOrigin`、注入内容核侧可检索性 —— 本轮 **CDP 不可达、未注入**，
> 因此这些观测**没有发生**，`instrument_self_check.observed=false`，artifact 判 `BLOCKED` 而非 `FAIL`。
> 这是 §4.13「锚点命中数为 0 时不得报成渲染缺陷」口径的直接执行。

### 3.2 离线分析器（观测动作 = 文件读取，内容寻址自证）

`n_scan_summary.json#instrument_self_check.checks` 记录 6 份 fixture 的 `sha256 + bytes + sample_count + tier_counts + rep_min/max`：

```text
fixture_samples_N10.json   cc536b34…23bc8  samples=7  tier_counts={"10":7}  rep 0..6
fixture_samples_N100.json  622293e4…dcd05  samples=7  tier_counts={"100":7} rep 0..6
…（其余 4 份同型；合计 42 samples，tier_counts 各档均为 7）
```

`observed=true` 的判据 = **全部输入文件被读到且每个文件 sample_count>0**；`sha256` 使"读到的是哪一版"可独立复核。

### 3.3 探针判别力（消融：正/负双向都可判，破"恒真/恒假 oracle"）

`test_reports/f701a/mb/n_scan/instrument_self_check.json`（adapter `PASS`）：

| check | 期望 | 实际 |
|---|---|---|
| `tcp_probe_positive` | `opened=true` | `true`（真实 listener `127.0.0.1:2172`，latency 0.45ms） |
| `tcp_probe_negative` | `opened=false` + 原始错误 | `false` / `TimeoutError: timed out`（已关闭口 2174） |
| `http_probe_positive` | `200` | `200`（一次性 server `127.0.0.1:2176`，body `ok`，latency 42.01ms） |
| `http_probe_negative` | `status=null` + 原始错误 | `null` / `URLError: <urlopen error timed out>` |

> 说明：负侧的原始错误是 **timeout** 而非 refused（Windows 对已关闭端口两类都出现）；live 臂对 9333/4096/8770 拿到的
> 是 **confirmed refused（WinError 10061）**，属"确认不存在"，不是超时未定。

---

## 四、红先证（RED 实际红 + GREEN 实际绿，两跑均留证据）

**断言 rf-mb-1（采样完整性）**：`require_seven()` —— 同一函数同时被 RED / GREEN 使用（`analyze_n_scan.py:123-132`）。

| 跑 | 命令（经唯一入口） | adapter | 脚本 exit | 实际观测（原文） | 证据目录 |
|---|---|---|---|---|---|
| **RED** | `… --script analyze_n_scan.py --script-arg --red --script-arg --fixture-dir … --case-id mb_n_scan_analyze_red …` | `FAIL`（期望） | **1** | `AssertionError: tier N=10 requires 7 samples, got 3`（stderr 原文；stdout 见 `RED_MODE ARMED` / `RED_EXPECT AssertionError`） | `runs/20261115T073257Z_n_scan_red/mb_n_scan_analyze_red`（九件套 9/9） |
| **GREEN** | `… --script analyze_n_scan.py --script-arg --fixture-dir … --out n_scan_summary.json --csv n_scan_summary.csv --script-arg --redfirst-ref redfirst_n_scan.json …` | `PASS` | **0** | `SUMMARY_STATUS PASS`；`SCHEMA_PROBLEMS 0`；6 档 × 7 = 42 samples；`admissibility={samples_ok:true, env_consistent:true, red_first_ok:true}` | `runs/20261115T073339Z_n_scan_green_final/mb_n_scan_analyze_green`（九件套 9/9） |
| **live 复算** | `… --script analyze_n_scan.py --script-arg --input --script-arg n_scan_result.json --out n_scan_summary_from_live.json …` | `PASS` | **0** | `SUMMARY_STATUS UNDECIDABLE UNDECIDABLE(insufficient_samples)`；`observed=false`；**sample 数为 0 时不出任何分布数字** | `runs/20261115T074016Z_n_scan_analyze_live_final/mb_n_scan_analyze_live`（九件套 9/9） |

结论：断言**非恒真**（截断到 3 必红）+ **非恒假**（完整 7 通过）。RED 的 adapter `FAIL` 是**期望形态**，不是产品红。

> **p95 = max 的说明**（防误读）：nearest-rank 在 `n=7` 时 `p95 → ceil(0.95×7)=7 → 第 7 小 = max`。这是**近秩定义**
> 的必然结果，不是插值/不是 bug；`n` 增大后 p95 与 max 才会分离。

---

## 五、复算命令（可直接复制执行）

```powershell
# 0) 前置事实（只读）：共享核/桥是否在
$ports=@(4096,8770,23333); foreach($p in $ports){ $c=Get-NetTCPConnection -LocalPort $p -State Listen -ErrorAction SilentlyContinue; if($c){$c|%{"PORT $p LISTEN pid=$($_.OwningProcess)"}}else{"PORT $p NO_LISTEN"} }

# 1) 生成 fixture（幂等）
python test_reports\f701a\mb\n_scan\fixtures\make_fixtures.py

# 2) GREEN：从 samples[] 复算（经唯一入口）
python test_reports\_harness\test_entry_adapter.py --script test_reports/f701a/mb/n_scan/analyze_n_scan.py --script-arg --fixture-dir --script-arg test_reports/f701a/mb/n_scan/fixtures --script-arg --out --script-arg test_reports/f701a/mb/n_scan/n_scan_summary.json --script-arg --csv --script-arg test_reports/f701a/mb/n_scan/n_scan_summary.csv --script-arg --redfirst-ref --script-arg test_reports/f701a/mb/n_scan/redfirst_n_scan.json --case-id mb_n_scan_analyze_green --evidence-dir test_reports/f701a/mb/runs/<utc>_n_scan_green --cwd D:\eureka_agent --case-timeout-s 120 --whole-timeout-s 120 --step-timeout-s 30 --stall-s 30

# 3) RED：反事实（期望 adapter FAIL / exit 1 / AssertionError）
python test_reports\_harness\test_entry_adapter.py --script test_reports/f701a/mb/n_scan/analyze_n_scan.py --script-arg --red --script-arg --fixture-dir --script-arg test_reports/f701a/mb/n_scan/fixtures --case-id mb_n_scan_analyze_red --evidence-dir test_reports/f701a/mb/runs/<utc>_n_scan_red --cwd D:\eureka_agent --case-timeout-s 120 --whole-timeout-s 120 --step-timeout-s 30 --stall-s 30

# 4) 探针消融自检
python test_reports\_harness\test_entry_adapter.py --script test_reports/f701a/mb/n_scan/run_n_scan.py --script-arg --instrument-selfcheck --case-id mb_n_scan_instrument_selfcheck --evidence-dir test_reports/f701a/mb/runs/<utc>_n_scan_selfcheck --cwd D:\eureka_agent --case-timeout-s 120 --whole-timeout-s 120 --step-timeout-s 30 --stall-s 30

# 5) live 臂（当前必然 artifact BLOCKED、adapter PASS exit 0）
python test_reports\_harness\test_entry_adapter.py --script test_reports/f701a/mb/n_scan/run_n_scan.py --case-id mb_n_scan_live_n_scan --evidence-dir test_reports/f701a/mb/runs/<utc>_n_scan_live --cwd D:\eureka_agent --case-timeout-s 120 --whole-timeout-s 120 --step-timeout-s 30 --stall-s 30

# 6) 从 live artifact 复算（当前 samples=[] → UNDECIDABLE(insufficient_samples)，不伪造）
python test_reports\_harness\test_entry_adapter.py --script test_reports/f701a/mb/n_scan/analyze_n_scan.py --script-arg --input --script-arg test_reports/f701a/mb/n_scan/n_scan_result.json --script-arg --out --script-arg test_reports/f701a/mb/n_scan/n_scan_summary_from_live.json --case-id mb_n_scan_analyze_live --evidence-dir test_reports/f701a/mb/runs/<utc>_n_scan_analyze_live --cwd D:\eureka_agent --case-timeout-s 120 --whole-timeout-s 120 --step-timeout-s 30 --stall-s 30
```

---

## 六、未闭合项 / 阻塞门（如实）

| # | 项 | 判读 | 依据 |
|---|---|---|---|
| 1 | live N 扫描 6 档 × 7 样本 | **`BLOCKED(no_dev_instance)`** | `runtime_ports.json` 记录 pid=27360 已死；CDP 9333 / 核 4096 / 桥 8770 均 confirmed refused（WinError 10061）；本叶**不启动 dev、不重启共享核/桥、不碰 23333** |
| 2 | 即使环境恢复，live 注入仍缺外部面 | **`UNDECIDABLE(live_injection_surface_unavailable)`**（结构性） | 采样器需 `window.__eureka_nscan`（`mountTree/warmup/fitToTree/tickStatus/startCapture/stopCapture`）。产品侧现无此 hook（只读 grep：模块12 仅有 `__f02m` 读取插桩）。MB-1 **只读产品**，无权新建 hook → 需 IS/PL 决定是否暴露测试面（E2 接口裁决），**MB-1 不自裁** |
| 3 | 应用级计数器（vm_rebuild/dirty/commit/label/camera） | 依赖 #2 | 无 hook 时这些字段不采集（绝不用标准 Web API 冒充）；`fps/long task/dom/frame→paint` 可由标准 API 采（CDP 通时） |
| 4 | `p95` 与 `max` 在 n=7 相同 | 已知、非缺陷 | nearest-rank 定义；`n` 增大后分离 |
| 5 | FC-MB-1 整体 | **未达成** | 6 档 live 数据 0 条；仅有 fixture 复算与红先证/自检绿 |
| 6 | 阈值 / SLO judgement | 不属本叶 | 阈值归 V4；MB-4 派生，本叶只出分布（fixture 现状不含 live 分布） |
| 7 | RF-MB-2（段可区分性）/ RF-MB-3（超时≠不存在） | 不属本叶 | 分别属 MB-2 / MB-5；本叶只交 RF-MB-1 |

**写面自检**：本叶只写 `test_reports/f701a/mb/n_scan/**` 与 `test_reports/f701a/mb/runs/**`（自有证据目录）；
未写产品源码 / `public/**` / `.eureka/**` / 根 `AGENTS.md` / `current-note.md` / `mb/{schema,env,cp0}/**` / 他叶目录。

**time_wall 实测**（本叶契约：case 120s / stall 30s / RSS≤1024MB / avail≥6144MB / finally 清理自有 PID）：

| case | wall_actual | avail_min | child_rss_max | orphans |
|---|---|---|---|---|
| red | 0.534s | 15759.2MB | 8.8MB | `[]` |
| green1 / green_final | 0.544s / 0.533s | 15753.7 / 15535.5MB | 9.3 / 8.4MB | `[]` |
| live1 / live2 / live_final | 6.744s / 6.784s / 6.788s | 15780.7 / 16112.5 / 14323.1MB | 37.7 / 37.5 / 38.4MB | `[]` |
| self-check（final） | 4.718s | 14594.3MB | 37.6MB | `[]` |

> 注：`live1`（`…073346Z…`）为 api 门修正前的旧组，`live2`（`…073416Z…`）为时钟偏差修正前的组，**均保留不覆盖**；现行权威组 = `live_final`（`…073821Z_n_scan_live_final`，与交付脚本同版本）。各组的 artifact 状态相同（`BLOCKED(no_dev_instance)`）。

---

## 七、返回给 lead 的机器可判摘要

- 三值：**`未闭合`**（artifact：live=`BLOCKED(no_dev_instance)`；fixture 分析器=`PASS(scope=fixture)`；RED=真实红）。
- 九件套：red / green1 / green_final / live / live2 / live_final / selfcheck / selfcheck_final / analyze_live / analyze_live_final **各 9/9 齐**（逐 case 目录见 §四/§三.3 与 `evidence_index.json`）。
- 复算：§五 命令可直接复制。
- 阻塞：`BLOCKED(no_dev_instance)`（环境）+ `UNDECIDABLE(live_injection_surface_unavailable)`（结构性，需接口裁决）。
- **MB-1 未闭合；不是 gate；不写产品红/绿。**
