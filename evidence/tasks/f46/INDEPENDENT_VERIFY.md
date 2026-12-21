# f46-system-env-hint · P5e 独立复核（独立叶）

> **角色**：P5e 独立复核叶（general，叶角色），与实现者身份隔离；**只凭固定四锚原文 + 代码 + 本叶新跑的原始运行事实**下判断，不采信实现者结论。
> **本叶写面**：仅写 `test_reports/f46/indep_verify_*` 与本文件；未改产品代码 / 测试 / conftest / `.eureka/**` / `public/**` / `current-note.md`。
> **闭环边界**：本叶**不宣称整体闭合**，不替代 GN-004 独立观察，也不替代人类裁决；本文件是 P5e 的独立取证记录，最终闭合交回 f46 lead 与人类。

---

## 一、四锚已读记录（原文逐份）

| 锚 | 路径 | 读取时间（UTC+8） |
|---|---|---|
| spec.md（定形面） | `.eureka/.anchors/specs/f46-system-env-hint/spec.md` | 2026-12-03 17:27 |
| topology.md（结构面） | `.eureka/.anchors/specs/f46-system-env-hint/topology.md` | 2026-12-03 17:27 |
| tasks.md（执行面） | `.eureka/.anchors/specs/f46-system-env-hint/tasks.md` | 2026-12-03 17:28 |
| checklist.md（证据面） | `.eureka/.anchors/specs/f46-system-env-hint/checklist.md` | 2026-12-03 17:28 |
| note.md（三段交接） | `.eureka/.anchors/specs/f46-system-env-hint/note.md` | 2026-12-03 17:28 |

**被读被测代码（只读）**：`modules/模块i_EurekaProkaryon/session/system_env_hint.py`、`prompt_assembly.py`、`config.py`、`server.py`、`conftest.py`；4 个 f46 测试文件 `test_system_env_hint.py` / `test_prompt_assembly_system_hint.py` / `test_execution_system_hint.py` / `test_server_system_hint.py`。

**说明**：`test_reports/f46/regression.txt`、`channel_b/REPORT.md`、`channel_b/capture_summary.json` 只用于了解脚本接口，**未作为本叶结论依据**。`test_reports/f46/indep_run_0_smoke/` 内的中断零填充证据（`case_result_capture.json` / `case_result_live.json` / `progress_capture.txt` / `progress_regoff.txt`）**未使用、未复用**。

**复跑批次**：evidence 根 = `test_reports/f46/indep_verify_20261203T092905Z/`（全新唯一 run-scoped 目录，并发 1，每脚本一次适配器调用，时间墙 case/whole 均 120s，avail 门 6144MB）。

---

## 二、五个独立脚本逐项结果

统一入口：`test_reports/_harness/test_entry_adapter.py`。以下每条命令均实跑一次。

### 2.1 matrix（FC1/FC2/FC3/FC13）

- 命令：
  ```
  D:\miniconda3\python.exe test_reports\_harness\test_entry_adapter.py --script D:\miniconda3\python.exe --script-arg D:\eureka_agent\test_reports\f46\independent_matrix.py --cwd D:\eureka_agent --evidence-dir test_reports/f46/indep_verify_20261203T092905Z/run_matrix --case-id f46-P5e-matrix --case-timeout-s 120 --whole-timeout-s 120 --avail-floor-mb 6144
  ```
- evidence 目录：`test_reports/f46/indep_verify_20261203T092905Z/run_matrix/f46-P5e-matrix/`
- adapter 结论：`exit_code=0`，`counts={PASS:1,FAIL:0,BLOCKED:0,UNDECIDABLE:0,STALL:0,TIMEOUT:0}`，`verdict_conflicts=0`，`total_wall≈0.578s`
- case_result：`status=PASS`，`case_result.json` 2863 bytes，合法 JSON；adapter `summary.json` case.status=PASS 且 case_verdict=PASS，无冲突。
- 关键 detail：`fc1_fc2_template_cells` 12 格（windows/mac/linux/unknown × True/False/None）全部逐字符合模板（unknown+None → `null`）；`fc3_config.bool_matrix={on/true/1/yes:true, off/false/0/no:false, BANANA:true, "":true}`；`scope_matrix` 非法 BOGUS→`eureka+subagents`；`os_matrix` WINDOWS→`windows`、bogus→`""`；`chinese_matrix` 非法→`""`；`text_strip=X`；`data_false=false`；`fc3_scope.default={eureka:T,general:T,Geass:F,Homura:F,GN-004:F,"":F}`；`fc13_detect_once={detect_calls:1,same_object:true,maxsize:1}`。

### 2.2 capture（FC9，通道 B）

- 命令：
  ```
  D:\miniconda3\python.exe test_reports\_harness\test_entry_adapter.py --script D:\miniconda3\python.exe --script-arg D:\eureka_agent\test_reports\f46\independent_capture.py --cwd D:\eureka_agent --evidence-dir test_reports/f46/indep_verify_20261203T092905Z/run_capture --case-id f46-P5e-capture --case-timeout-s 120 --whole-timeout-s 120 --avail-floor-mb 6144
  ```
- evidence 目录：`test_reports/f46/indep_verify_20261203T092905Z/run_capture/f46-P5e-capture/`
- adapter 结论：`exit_code=0`，`counts={PASS:1,...}`，`verdict_conflicts=0`，`total_wall≈0.586s`
- case_result：`status=PASS`，`case_result.json` 677 bytes，合法 JSON；summary case.status/case_verdict=PASS，无冲突。
- 关键 detail：本叶自起本地 OpenAI 兼容捕获服务 → 真实 `ModelRunner` + `ExecutionService` 发一次 prompt。on：`request_count=1`、`terminal_count=1`、`system_len=89639`、`system_has_hint=true`、捕获 system 首行=`本系统属于 windows 系统，是中文系统。`；off：`request_count=1`、`terminal_count=1`、`system_len=89614`、`system_has_hint=false`。器械自检成立（确实捕获到 `/chat/completions` 且 messages[0].role=system）。

### 2.3 live（FC8，Windows 真实检测）

- 命令：
  ```
  D:\miniconda3\python.exe test_reports\_harness\test_entry_adapter.py --script D:\miniconda3\python.exe --script-arg D:\eureka_agent\test_reports\f46\independent_live.py --cwd D:\eureka_agent --evidence-dir test_reports/f46/indep_verify_20261203T092905Z/run_live --case-id f46-P5e-live --case-timeout-s 120 --whole-timeout-s 120 --avail-floor-mb 6144
  ```
- evidence 目录：`test_reports/f46/indep_verify_20261203T092905Z/run_live/f46-P5e-live/`
- adapter 结论：`exit_code=0`，`counts={PASS:1,...}`，`verdict_conflicts=0`，`total_wall≈0.577s`
- case_result：`status=PASS`，`case_result.json` 675 bytes，合法 JSON；summary case.status/case_verdict=PASS，无冲突。
- 关键 detail：新起隔离子进程，真实 `setup_kernel_logging` + `ExecConfig.from_env` + `log_startup_hint`（无 monkeypatch）；`child_exit_code=0`、`child_stdout=LIVE_CHILD_OK`；日志行 `system_hint: enabled=True os=windows chinese=True text='本系统属于 windows 系统，是中文系统。'`；`matches_expected=true`。

### 2.4 reg_off（FC10，off 基线回归）

- 命令：
  ```
  D:\miniconda3\python.exe test_reports\_harness\test_entry_adapter.py --script D:\miniconda3\python.exe --script-arg D:\eureka_agent\test_reports\f46\independent_reg_off.py --cwd D:\eureka_agent --evidence-dir test_reports/f46/indep_verify_20261203T092905Z/run_reg_off --case-id f46-P5e-reg-off --case-timeout-s 120 --whole-timeout-s 120 --avail-floor-mb 6144
  ```
- evidence 目录：`test_reports/f46/indep_verify_20261203T092905Z/run_reg_off/f46-P5e-reg-off/`
- adapter 结论：`exit_code=0`，`counts={PASS:1,...}`，`verdict_conflicts=0`，`total_wall≈2.629s`
- case_result：`status=PASS`，`case_result.json` 689 bytes，合法 JSON；summary case.status/case_verdict=PASS，无冲突。
- 关键 detail：`EUREKA_SYSTEM_HINT=off` 跑 `test_prompt_assembly_suffix.py` + `test_prompt_assembly_cache.py` + `test_kernel_rules_skills.py`，`rc=0`，`summary="29 passed in 0.68s"`，`passed=29`。

### 2.5 reg_on（FC10，f46 新测试 on 组）

- 命令：
  ```
  D:\miniconda3\python.exe test_reports\_harness\test_entry_adapter.py --script D:\miniconda3\python.exe --script-arg D:\eureka_agent\test_reports\f46\independent_reg_on.py --cwd D:\eureka_agent --evidence-dir test_reports/f46/indep_verify_20261203T092905Z/run_reg_on --case-id f46-P5e-reg-on --case-timeout-s 120 --whole-timeout-s 120 --avail-floor-mb 6144
  ```
- evidence 目录：`test_reports/f46/indep_verify_20261203T092905Z/run_reg_on/f46-P5e-reg-on/`
- adapter 结论：`exit_code=0`，`counts={PASS:1,...}`，`verdict_conflicts=0`，`total_wall≈2.647s`
- case_result：`status=PASS`，`case_result.json` 762 bytes，合法 JSON；summary case.status/case_verdict=PASS，无冲突。
- 关键 detail：父环境不设 `EUREKA_SYSTEM_HINT`（用例自控 on/off），跑 `test_system_env_hint.py` + `test_prompt_assembly_system_hint.py` + `test_execution_system_hint.py` + `test_server_system_hint.py`，`rc=0`，`summary="88 passed in 0.73s"`，`passed=88`。

---

## 三、逐项状态汇总

| # | 脚本 | adapter | case_result status | bytes | 冲突 |
|---|---|---|---|---|---|
| 1 | matrix | PASS (exit 0) | PASS | 2863 | 无 |
| 2 | capture | PASS (exit 0) | PASS | 677 | 无 |
| 3 | live | PASS (exit 0) | PASS | 675 | 无 |
| 4 | reg_off | PASS (exit 0) | PASS | 689 | 无 |
| 5 | reg_on | PASS (exit 0) | PASS | 762 | 无 |

- 五项 `case_result.json` 均存在、非零字节、合法 JSON、`status` ∈ 四值（此处均 PASS）。
- adapter `summary.json` 与 `case_result.json` **一致**（case.status=case_verdict=PASS，`verdict_conflicts=0`），未出现零填充 / 截断，无需重跑。

---

## 四、独立结论

**overall = PASS**（5/5 项 PASS）。

本叶仅基于自己新跑的五次运行事实给出上述结论：
- FC1/FC2/FC3/FC13（matrix）：PASS
- FC9 真实路径 capture（on 含 / off 不含）：PASS
- FC8 Windows 真实检测启动日志：PASS
- FC10 off 基线回归（29 passed）：PASS
- FC10 f46 on 组（88 passed）：PASS

---

## 五、声明与残差

- **本叶不宣称整体闭合**，不替代 GN-004 独立观察与人类裁决；是否闭合由 f46 lead / 人类判定。
- **零填充证据无效**：本文件所有结论只引用本次全新 run-scoped 目录 `test_reports/f46/indep_verify_20261203T092905Z/` 下的产物；旧 `indep_run_0_smoke/` 中的中断零填充文件未被采信。
- **残差**：
  - 本轮只在 Windows 本机做真实 live；macOS / Linux 真实机器仍为 mock/override（四锚 V5 已裁“接受残余 + 后续真机批”），本叶未冒充全平台 live。
  - 家庭网络 / 真实 DeepSeek provider 行为未在本叶范围内作为证据；本轮 capture 使用本地捕获服务（通道 B 器械自检成立）。
  - 本叶只复核 P5e 范围内的 5 个独立脚本；未对四锚规划文档本身、也未对 FC11/FC12 文档/写面做独立审计。
