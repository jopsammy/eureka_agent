# INDEPENDENT_REVIEW_V2 — startup-remediation / Lane D 独立复核

> 角色：Lane D independent-verifier（只读复核叶）。
> 复核对象：Lane A（`ses_e08a4c0bcffessoviWzUNSOEzA`）、Lane B（`ses_e08a49a3effewfYhxPn6mmEkI1`）、Lane C（`ses_e08a4710affeMEtkHvWBMFnaq5`）。
> 写面：仅本文件 + `test_reports/start_dev/w4/verify_v2/**`。未写 `current-note.md`、`public/`、`.eureka/`、`.anchors/`、产品/启动器代码；未启停/杀任何共享面或他支线实例。
> 四值口径：`PASS / FAIL / BLOCKED / UNDECIDABLE`；`rc=0` ≠ PASS；缺证据不 PASS；外部前提 `BLOCKED` 不写成产品 FAIL。
> 结论边界：本文是独立复核意见，不替主张者闭合，不宣称整体 PASS。
> 修订 2026-11-20 13:58：原阻断 #1（V1 文档口径）/#2（A F41 `case_result`）已复核关闭，见 §7；当前阻断数 = 0（保留若干警示与外部 BLOCKED/UNDECIDABLE）。

## 0. 已读输入与基线

- `test_reports/start_dev/w4/GROUP_CONTRACT_V2.md`（组契约 V2）
- `.trae/documents/20261120_模块0_startup无痛与R17启动器分文件修复.md`（变更档）
- `test_reports/start_dev/w4/freeze/FREEZE.json`
- A/B/C 三份报告：`test_reports/start_dev/w4/a2/REPORT.md`、`test_reports/r17/_harness/b2/REPORT.md`、`test_reports/r17/instance_env/LANE_C_REPORT.md`
- 相关源码原文：`start_dev.py`、`launch_dev70_r17.py`、`provision_arm_r17.py`、`run_r17.py`、`kernel_launcher_r17.py`、`shared_infra_r17.py`、A/B/C 探针。
- 说明：本任务是组级复核，不适用单任务四锚（spec/topology/tasks/checklist）重入闸门；已读组契约、变更档与冻结基线原文。

基线哈希（2026-11-20 复核时实测）：

| 文件 | bytes | sha256 |
|---|---:|---|
| `start_dev.py` | 145102 | `8ACE927C6412E9DA89D53903BB585B8B2B1A0492648B6F664761F4ED93D56757` |
| `launch_dev70_r17.py` | 35242 | `CA4C381224FECA569BC3EE791EB984B6E929E0C03493B94D5C00A7BCE31C7778` |
| `provision_arm_r17.py` | 22135 | `42BE500857C6DDCB5BF55E73E86428AC7977F065365C1436D8226F996D01DE8C` |
| `run_r17.py` | 105442 | `6F6B4CCA0D510F1C26231DE47A551AE2DC4AC63D109986CFD17D31EE6D951FFA` |
| `kernel_launcher_r17.py` | 12949 | `2AF3DE38F37F38932442FE17A638410F6BC6F48D68ADEB3F9A380F9754924345` |
| `shared_infra_r17.py` | 7370 | `5771A218812BDC65711B4099326249304C3598BCE7BBAB3EA29FDAF1342491EE` |

---

## 1. 逐项判定

### 1) 冻结一致性 — **PASS**

- 当前 `start_dev.py`：145102 B / `8ACE...D56757`。
- `FREEZE.json`：`sha256=8ACE...D56757`、`bytes=145102`、`owner=startup-remediation-middle-2 (single writer)`、`snapshot=start_dev.8ACE...py`。
- 快照文件实测：`start_dev.8ACE...py` = 145102 B / `8ACE...D56757`，与当前文件逐字一致。
- 未发现复核窗口内的 hash 漂移；`2904...` / `01076...` 为历史/中间留痕，未删除。
- 未发现第二写者证据（A/B/C 报告、mtime、hash 交叉一致）。
- 证据：`FREEZE.json`、`freeze/start_dev.8ACE...py`、`evidence/a2_20261120T051749Z_final/CODE_HASH.txt`。

### 2) 文件边界 — **PASS**

- A：只写 `start_dev.py`、`STARTUP.md`、`freeze/**`、`a2/**`、`evidence/a2_*`。首笔 A 写入 13:12:59；`current-note.md` mtime 13:10:07（早于 A/B/C 写入），未变。
- B：只写 `launch_dev70_r17.py`、`_harness/b2/**`、`gate/launch_plan_*` / `launch_*` 运行产物。未改 `start_dev.py` / A/C 文件。
- C：只写 `provision_arm_r17.py`、`run_r17.py`、`kernel_launcher_r17.py`、`shared_infra_r17.py`、`instance_env/**`、`arms/clean/userData-75|76`、`kernel-data-75|76`、`provision-75|76.json`。
- `public/**`、`.eureka/**` 在 13:10 后无写入；`.trae/specs/f38/**` mtime 13:10:07（早于 A/B/C）；`.trae/documents/20261120_模块0_磁盘空间审计_*.md`（13:27/13:31）内容为**另一条磁盘审计工作线**，不归 A/B/C。
- 交叉核对：A/B/C 文件 hash 与报告/证据一致；A 自述「未触碰 R17 harness」、B/C 自述「未改 start_dev」与 mtime/hash 相容。
- 证据：`test_reports/start_dev/w4/verify_v2/**`（本次 run 目录）、A/B/C 报告、`FREEZE.json`。

### 3) provider fail-closed（真实命令，只读无 spawn） — **PASS**

- 复算：`verify_v2/indep_provider.py`（经 F40 适配器，offset 75）。
- `--require-provider --json` → rc=1、`status=failed`、`reason=provider_absent`、`provider.status=absent`、`requireProvider=true`。
- 默认 `--json`（无 flag）→ rc=1、`status=failed`、`reason=provider_absent`。
- `--allow-no-provider --require-provider` → rc=2（参数冲突）。
- 三个 case 前后：offset-75 目标端口（5248/9408/23408/23409/8781/8782/23342/23343）监听集合不变；无新增 `start_dev.py` 进程；无 `test_reports/instances/dev-75/start_dev_state.json`（child 未起）；共享面 owner 不变；输出不含非空 apiKey 值。
- 说明：产品按设计写 `instances/dev-75/start_dev_parent_result.json`（父结果），不是 child spawn。
- 证据：`test_reports/start_dev/w4/verify_v2/run_provider2/provider_failclosed/case_result.json`（PASS）。

### 4) 无伪造就绪（`_wait_child_ready` + owner） — **PASS**（真实 live 路径仍 UNDECIDABLE）

- 源码原文（`start_dev.py:1775-1885`）：就绪需 `child alive + state.status ready/degraded + core_healthy + state.pid==child_pid + vite/api(含 api+1) LISTEN owner ∈ child 递归树`；child 退出（含 exit=0）且不健康 → `failed/dev_bringup`（`child_exited`），不是 ready/stall；`owner_check.ok=None` → `degraded`，不伪造 ready；owner 连续 2 次 mismatch → `dev_bringup(port_owner_mismatch)`。
- child 主体 `dev.wait()` 非 0 → `state.fail('dev_bringup...')` + 非零返回（`start_dev.py:2855-2860`）。
- owner 实为 psutil：`_child_tree_pids` 用 `psutil.Process(...).children(recursive=True)`；`_listen_owner_pid` 用 `psutil.net_connections(kind='inet')`；`_pid_alive` 用 psutil/Win32 兜底。
- 独立实算：`verify_v2/indep_owner.py` 用真实 listener + 真实子进程验证 `_listen_owner_pid` / `_child_tree_pids` / `_verify_child_port_owners`（child 自有端口 → ok=True；外部 owner → ok=False）→ PASS。
- A 的 `probe_a2_child_ready.py` 是真实断言（exit0、ready-claim-stall、owner-unavailable、owner-mismatch），并用旧快照做 RED；其中 owner 分支 monkeypatch 了 `_child_tree_pids` / `_listen_owner_pid`，**真实 dev 的 owner 正向路径未活测**（A 报告已如实标 UNDECIDABLE）。
- 证据：`run_owner/owner_psutil_tree/case_result.json`；`run_a_probes/a_child_ready/result.json`；源码 `start_dev.py:1717-1744, 1775-1885`。

### 5) R17 preflight（offset 75/76，不启 dev、不劫持共享） — **PASS**

- 复算：`verify_v2/indep_r17.py`（经 F40 适配器，`R17_OFFSET=75/76`，`--preflight-only`）。
- 75：`BLOCKED(reason_class=infra_absent, reason=dedicated_bridge_not_healthy:8781=ERR)`；cache 目标 23408 / host 127.0.0.1；userData=`arms/clean/userData-75`；kernel-data=`arms/clean/kernel-data-75`；junction realpath 指向 `userData-75`；`port_checks` 覆盖 5248/9408/23408/23409；`forbidden_23407.port=23407, owners=[], instance_busy=false`；reconcile=20000/10。
- 76：`BLOCKED(reason_class=port_occupied, reason=instance_port_not_bindable:[9409])`（外部 `FlClashCore.exe` 以源端口 9409 建立 ESTABLISHED；非 LISTEN；未杀、未改端口）。cache 23409 / host 127.0.0.1；userData-76 / kernel-data-76；junction 正确；`port_checks` 5249/9409(bindable=false)/23409/23410；23407 只读；reconcile 20000/10。按任务口径，76 外部占用 → 如实 `BLOCKED`，不判产品 FAIL。
- pre 证据完整：`api_config_cache` / `port_checks` / `forbidden_23407` / `record_only_owners` / `dedicated_bridge` / `kernel_status` / `kernel_session_status` / `disk` / `paths`。
- 注意：75/76 的 `dedicated_bridge/kernel_port` 默认均为 8781/23342；76 若并行使用，须调用方设置 `R17_BRIDGE_PORT=8782 / R17_KERNEL_PORT=23343`（见 §3 警示）。
- 证据：`run_r17c/r17_preflight_launch/case_result.json`（51/51 checks PASS）；`verify_v2/preflight_snapshots/off75_launch_blocked_75.json`、`off76_launch_blocked_76.json`。

### 6) 真实 launch（provider 空） — **PASS**

- 复算：`launch_dev70_r17.py --arm clean`（`R17_OFFSET=75`，provider key len=0）。
- 结果：rc=2、`value=BLOCKED`、`reason=provider_absent`、`reason_class=provider_absent`、`spawned=false`、`offset=75`、`instance_tag=dev-75`。
- 前后：无新增 offset 监听端口；无新增 `start_dev.py` 进程；共享面 owner 不变；无 dev-75 child state。
- 未自起 8781/23342；未劫持共享核/桥/HSG/Cherry。
- 证据：同 `run_r17c/r17_preflight_launch/case_result.json` 的 `launch_provider_absent` 段。

### 7) 跨叶契约 — **PASS**（1 项警示）

- `run_r17.py` 期望：`R17_GATE_DIR` / `R17_LAUNCH_JSON`；默认读 `gate/launch_dev70_<offset>.json`、`gate/kernel_launch_<offset>.json`（源码 `run_r17.py:115-119, 698, 733`）。
- 新 launcher：`R17_LAUNCH_JSON` 优先且只写该路径；否则写 `GATE/launch_dev70_<offset>.json`、`GATE/launch_dev<offset>.json`、`GATE/launch_state_<offset>.json`；75/76 不覆盖 legacy `launch_dev70.json`（源码 `launch_dev70_r17.py:557-577`）。实跑覆盖：`R17_LAUNCH_JSON=<tmp>/custom_launch.json` 得到 `{value:BLOCKED, reason:provider_absent, offset:75, instance_tag:dev-75}`，且未在 tmp gate 生成 `launch_dev70_75.json`。
- `kernel_launcher_r17.py` 写 `ARM_ROOT/gate/kernel_launch_<offset>.json`（line 72）；`run_r17.py` 读同一路径（line 119）→ 一致。
- per-offset 公式：`provision_arm_r17.py` 与 launcher 均为 `arms/<arm>/userData-<offset>` / `kernel-data-<offset>`；`run_r17` 同公式；junction `instances/dev-<offset>/userData -> arms/<arm>/userData-<offset>` 实算一致。
- **警示**：`launch_dev70_r17.py` 的 dedicated bridge/kernel 默认对 75/76 都是 8781/23342（`R17_BRIDGE_PORT`/`R17_KERNEL_PORT` 可覆盖）；C 的 `lane_c_checks.formula_*` 对 76 显式用 8782/23343。合同 §4.5 写「默认 8781/23342，env 可覆盖；并行 offset 必须各用一组」，因此这是**调用方责任**，但 B/C 报告表格对 76 的端口描述不一致，并行 launch 存在撞口风险。建议 lead 明确「launcher 是否应按 offset 自动派生 8782/23343」，或在 run_r17 默认注入。
- 证据：源码原文 + `run_r17c` 的 `launch_json_override` 段 + `preflight_snapshots/`。

### 8) 红先证强度（抽查 6 条） — **PASS**（2 项警示）

| # | 项 | 判定 | 复算/证据 |
|---|---|---|---|
| 1 | provider | PASS | A `probe_a2_provider.py`：旧快照源码缺 `provider_absent` / `--allow-no-provider` / 仍含 degraded 分支，三处 `die_unless_red`；新行为真实 rc=1/absent。本次适配器重跑 PASS（`run_a_probes/a_provider`）。 |
| 2 | exit0-unhealthy | PASS | A `probe_a2_child_ready.py` 真断言：exit0 + 不健康 → `failed/dev_bringup/child_exited`；旧快照 RED 失败。重跑 PASS（`run_a_probes/a_child_ready`）。 |
| 3 | cache-mismatch | PASS | B `case_cache_repair` 真跑 legacy launcher：23404 vs 23403 → `BLOCKED(api_config_cache_port_mismatch)`；新 launcher 就地 repair → 23408，字段/apiKey 长度不变。重跑 PASS（`run_b_probes/b_cache_repair`）。 |
| 4 | per-offset-userData | PASS | C `case_per_offset(red)` 断言 legacy 75/76 同路径必失败；green 实跑 provision 75/76，路径/cache 分离。重跑 red+green PASS（`run_c_probes/c_per_offset_red|green`）。 |
| 5 | port-occupied | PASS | C `case_port_occupied(red)` 真绑 23409、`port_open(23409)=True`，断言 `not observed` 失败；green 实跑 provision+preflight 均 BLOCKED。重跑 red/green PASS（`run_c_probes/c_port_red`；`run_c_port_green`，见注）。 |
| 6 | reconcile 20/10 | PASS* | B `case_reconcile` green：默认 20000/10，env 25000/11 生效；重跑 PASS。**警示**：其 RED 是 legacy 源码字符串缺失检查（3600000/0），不是运行时反事实；建议补一条真跑旧 launcher 的 runtime red。 |

注：C 的 `port-occupied green` 原始证据 wall=29.77s，贴近 30s stall 边界；本次首次重跑触发 `STALL`（过程态，非产品结论），以 `--stall-s 0` 重跑 35.9s PASS（`run_c_port_green/c_port_green/case_result.json`）。建议 C 在长网络等待中写 `TEST_WALL_PROGRESS_FILE` heartbeat。

其他警示：C 的 `preflight-infra` / `kernel-ready` 的 red 分支只返回 `red_proven=true` 与 counterfactual 文本，**没有真实断言**；B 的 `per_offset` / `provider_absent` red 为源码级检查（非运行时），虽不是纯 formatted string，但强度低于 A/C 的行为级 red。

### 9) F40 合规 — **PASS**（A F41 缺口已复核关闭）

- run-scoped：A `evidence/a2_20261120T051749Z_final`、B `arms/clean/f40/b2_resume_20261120T133358`、C `instance_env/f40_*`。
- 结构：A/B/C 的 case 目录均含 `preflight.json` / `time_wall.json` / `orphans.json` / `resources.json` / `stdout|stderr`；run 级有 `summary.json`；A 有 `CODE_HASH.txt`，B 的 `code_hash` 内嵌每个 `b2_*.json`，C 有 `instance_env/code_hash.json`。
- 资源/时间：A 总 22.6s、max child RSS 141.3MB、min avail≈9234MB；B 总 88.9s、max child 78.6MB、min avail 13350MB；C `f40_port` 29.8s / 89.1MB / 8993.7MB，`f40_green_core3` 10.1s。均 ≤120s/案、≤300s/轮、RSS≤1GB、avail≥6144MB。
- 未发现以直跑探针冒充 F40 正式证据：B/C 均经适配器；A 的正式证据在 `evidence/a2_*`。
- **F41（2026-11-20 13:58 复核关闭）**：A 新 run `evidence/a2_20261120T055635Z_f41` 的 4 个 case 均有 `case_result.json`（`schema=eureka-f41-case-result/v1`、`case_id`、`status`、`case_verdict`、`verdict` 齐备），`summary.json` = `PASS 4 / FAIL 0 / BLOCKED 0 / UNDECIDABLE 0 / STALL 0 / TIMEOUT 0`、`exit_code=0`、`wall_actual_total=24.303s`；本次经 F40 重跑 `probe_a2_provider.py` 得 `adapter_status=PASS`、`case_verdict=PASS`、`verdict_source.source=script_result_json`、无 conflict。原「null ≠ PASS」缺口已闭合；旧 run `a2_20261120T051749Z_final` 保留为历史。
- **警示**：A 报告 §4.1 的「复算命令」是直跑 `python probe_*.py`；这些不是 F40 正式证据（正式证据仍是 `evidence/a2_*`），但报告措辞易被误读，建议标明「仅复算，不作为 F40 证据」。

### 10) 密钥卫生 — **PASS**（1 项警示）

- 扫描根：`test_reports/start_dev/**`、`test_reports/r17/instance_env/**`、`test_reports/r17/_harness/b2/**`、`test_reports/r17/arms/clean/gate/**`；共 1927 个文件。
- 以当前 `arms/clean/userData` cache 的非空 apiKey（len=42，hash8 36d76ac5，**未打印值**）为 needle：**0 命中**。
- 非空 `apiKey` 命中仅为：A `a2/tmp/provider_*.json` 的 `dummy-not-real-key`（18 字符假 key）、B `b2/fixtures/userData-75|76` 的 `B2_DUMMY...`（32 字符假 key）、以及 `<redacted>` / `x` 占位符；无真实凭据命中。
- C 早前披露的 singleton 泄漏已 scrub：`f40_green_core/green_singleton` 现为 `"apiKey": "<redacted>"`。
- **警示**：`arms/clean/userData-75|76/api-server-config-cache.json` 含与旧 `arms/clean/userData` **相同**的 42 字符 apiKey（provision 按合同「逐字保留」复制）。它不在本次证据扫描根内、未被写入证据，但属于测试数据中的凭据传播面；建议 lead 在 R17 数据清理时按「不打印、只删自建 offset 目录」处置。
- 证据：`run_secret2/secret_scan/case_result.json`（PASS）。

### 11) 共享面 — **PASS**

- 本次所有复算前后 owner 一致：
  `5232=[5160]`、`9392=[22648]`、`23392=[22648]`、`8770=[23188]`、`23336=[10508]`、`8779=[11108]`、`23333=[]`、`23407=[]`。
- R17 dedicated `8781/8782/23342/23343` 全程无监听；未自起、未停止、未杀。
- `9409` 有外部 `FlClashCore.exe` 源端口 ESTABLISHED（非 LISTEN），未杀；76 因此 `BLOCKED(port_occupied)`，如实记录。
- 未发现按名/端口模糊杀；未触碰 dev-59、共享桥 8770、共享核 23336、HSG 8779、Cherry 23333。
- 证据：`run_provider2` / `run_r17c` 的 before/after snapshot；`preflight_snapshots/off*`；C `baseline_owners.json` / `final_evidence.json`；B `resume2_protected_owner_drift.json`（注：B 的 drift 以 PID 键混排端口键，`all_same=true` 但 schema 有瑕疵，本复核以自己快照为准）。

### 12) 残差诚实性 — **PASS（A/B/C）**（组级 V1 文档阻断已复核关闭）

- A：明确标 `UNDECIDABLE / BLOCKED`（真实 provider/owner 正向路径、真实 dev 故障注入、无 psutil 环境），未把未做写成 PASS；旧探针期望已注明需 lead 切换。
- B：明确 R1 真实 dev `BLOCKED(provider_absent)`、R2 `BLOCKED(infra_absent)`、R4 23407 占用分支 `UNDECIDABLE`；未伪造 live。
- C：明确 76 `BLOCKED(9409)`、75 cdp 9408 外部风险、provider 真实 dev 未跑、旧 offset-70 自测未改、早前 apiKey 泄漏已 scrub。
- **V1 文档口径（2026-11-20 13:58 已复核关闭）**：`REPORT.md` / `REVIEW.md` 顶部已加 `⚠️ SUPERSEDED（2026-11-20 V2）` 横幅，新增 `SUPERSEDED.md` 明确 V1「provider 默认降级 / 40 case PASS」作废、现行权威 = V2；V1 不再作为验收依据。保留 2 项文档警示：`SUPERSEDED.md` 引用的 `GROUP_REPORT_V2.md` 当前不存在；`REPORT.md` 正文第 130 行仍含旧「当前权威」标题（建议行内标注）。
- **警示**：A `a2/REPORT.md §2` 第 4 项把中间快照 `01076...` 列为「新快照」，与 §1 / FREEZE 的最终 `8ACE...` 不一致；属文档笔误。

---

## 2. A / B / C 判定

| Lane | 判定 | 说明 |
|---|---|---|
| A | **PASS**（F41 缺口已复核关闭） | provider fail-closed / 默认 / 冲突、exit0-unhealthy→dev_bringup、owner psutil 真实；新 run `a2_20261120T055635Z_f41` 4/4 `case_result.json` 合法（PASS 4、exit 0）；本次重跑 provider PASS 可复现。真实 provider/HSG/detached E2E 仍 BLOCKED/UNDECIDABLE（外部前提）。 |
| B | **PASS** | 8/8 F40 PASS；cache repair、per-offset 路径、launch-json/env、provider-absent 无 spawn 均复算通过；R1/R2 BLOCKED、R4 UNDECIDABLE 如实；reconcile red 为源码级（警示）。 |
| C | **PASS** | per-offset / junction / cache / port / archive / kernel provider 呈现复算通过；76 外部 9409 BLOCKED、75 9408 外部风险如实；preflight/kernel red 弱（警示）；per-offset cache 携带旧 apiKey（警示）。 |
| 跨叶契约 | **PASS**（1 警示） | `R17_LAUNCH_JSON`/`R17_GATE_DIR`、`launch_dev70_<offset>`、`kernel_launch_<offset>`、userData/kernel-data 公式一致；76 的 dedicated 8782/23343 需调用方 env，未自动派生。 |

---

## 3. 发现的问题

### 原阻断 #1/#2 — 已复核关闭（2026-11-20 13:58）

1. **V1 文档口径 → PASS（附 2 项警示）**：`REPORT.md` / `REVIEW.md` 顶部均有 `⚠️ SUPERSEDED（2026-11-20 V2）` 横幅，明确「V1 收口包 / provider 默认降级 / 40 case PASS 已作废、原文仅历史回溯、不得作为当前验收依据」；新增 `test_reports/start_dev/w4/SUPERSEDED.md` 明确现行权威 = `GROUP_CONTRACT_V2.md` + 变更档 + `INDEPENDENT_REVIEW_V2.md`（并列出 `GROUP_REPORT_V2.md`）。三处标记存在、语义明确，V1 不再作为验收依据。
   - 警示 a：`SUPERSEDED.md` 引用的 `test_reports/start_dev/w4/GROUP_REPORT_V2.md` **当前不存在**（截至 13:58）；若为待建文件，请补齐或删去该行。
   - 警示 b：`REPORT.md` 正文第 130 行仍有「…（当前权威）」旧标题（文件已被顶部横幅整体标为历史）；建议对该行加行内 superseded 标注，消除滚动误读。
2. **A F41 `case_result` 缺口 → PASS**：新 run `evidence/a2_20261120T055635Z_f41` 4/4 case 均有 `case_result.json`，结构含 `schema / case_id / status / case_verdict / verdict`；`summary.json` = PASS 4 / FAIL 0 / BLOCKED 0 / UNDECIDABLE 0 / STALL 0 / TIMEOUT 0、`exit_code=0`；本次经 F40 重跑 `probe_a2_provider.py` 得 `case_verdict=PASS`（`source=script_result_json`、无 conflict）。旧 run 保留为历史。

### 剩余阻断

- **无（0）**。

### 警示

3. **76 dedicated bridge/kernel 未按 offset 自动派生**：launcher 对 75/76 默认均 8781/23342；合同要求并行 offset 各用一组（76 用 8782/23343）。当前依赖调用方 env；B/C 报告表格对 76 端口描述不一致。建议 lead 明确责任方或在 run_r17 默认注入。
4. **部分红先证强度不足**：B `reconcile` / `per_offset` / `provider_absent` 的 RED 为源码字符串检查；C `preflight-infra` / `kernel-ready` 的 RED 仅返回 `red_proven=true` + 文本，无真实断言。抽查的 6 条中 reconcile 属此弱形态。
5. **C port green 贴近 stall 边界**：原始 29.77s，重跑触发 30s `STALL`；建议 `lane_c_checks` 写 `TEST_WALL_PROGRESS_FILE` heartbeat，避免长网络等待被误判。
6. **A 报告快照笔误**：`a2/REPORT.md §2` 第 4 项列中间快照 `01076...`，最终应为 `8ACE...`。
7. **凭据传播**：`arms/clean/userData-75|76` cache 含与旧 `userData` 相同的 42 字符 apiKey；未进证据、未打印，但属测试数据凭据面，建议 lead 清理时处置。
8. **B protected-owner drift schema**：以 PID 键混排端口键（`23188/10508/11108` 永远空），`all_same=true` 不可单独作端口 owner 证据；本复核以自采端口快照为准。

---

## 4. 未覆盖 / 残差（如实）

- 真实 provider 下 dev/kernel/bridge 端到端（本机 apiKey len=0）→ `BLOCKED(provider_absent)`，未伪造。
- offset 75 真实 launch（8781/23342 未起）→ 仅 preflight `BLOCKED(infra_absent)`；真实 READY 路径未走。
- offset 76 真实 launch（外部 9409）→ `BLOCKED(port_occupied)`；未杀外部、未改端口。
- 真实 dev 的 owner 正向路径（本复核用真实子进程/listener 验证 psutil 函数，但没有真实 Electron dev 全链）。
- HSG 8779 disable / failed 的真实 dev 运行分支（A 仅单元级/合成）。
- 23407 占用分支（当前空闲，未占用该禁用口）。
- A 的 KeyboardInterrupt / `--replace` live 注入（A 已标 UNDECIDABLE / 未单独活测）。

---

## 5. 本次复算命令（均可复跑；证据在 `test_reports/start_dev/w4/verify_v2/`）

```powershell
# provider fail-closed（真实 start_dev，无 spawn）
python test_reports\_harness\test_entry_adapter.py --cwd D:\eureka_agent `
  --evidence-dir test_reports\start_dev\w4\verify_v2\run_provider2 `
  --case-timeout-s 120 --whole-timeout-s 120 --case-id provider_failclosed `
  --script test_reports\start_dev\w4\verify_v2\indep_provider.py

# R17 preflight 75/76 + provider-absent launch + R17_LAUNCH_JSON/GATE 覆盖
python test_reports\_harness\test_entry_adapter.py --cwd D:\eureka_agent `
  --evidence-dir test_reports\start_dev\w4\verify_v2\run_r17c `
  --case-timeout-s 120 --whole-timeout-s 120 --case-id r17_preflight_launch `
  --script test_reports\start_dev\w4\verify_v2\indep_r17.py

# 真实 psutil owner 检查
python test_reports\_harness\test_entry_adapter.py --cwd D:\eureka_agent `
  --evidence-dir test_reports\start_dev\w4\verify_v2\run_owner `
  --case-timeout-s 120 --whole-timeout-s 120 --case-id owner_psutil_tree `
  --script test_reports\start_dev\w4\verify_v2\indep_owner.py

# 密钥卫生（counts only）
python test_reports\_harness\test_entry_adapter.py --cwd D:\eureka_agent `
  --evidence-dir test_reports\start_dev\w4\verify_v2\run_secret2 `
  --case-timeout-s 120 --whole-timeout-s 120 --case-id secret_scan `
  --script test_reports\start_dev\w4\verify_v2\indep_secret.py

# A 红先证样本
python test_reports\_harness\test_entry_adapter.py --cwd D:\eureka_agent `
  --evidence-dir test_reports\start_dev\w4\verify_v2\run_a_probes `
  --case-timeout-s 120 --whole-timeout-s 120 `
  --case-id a_provider --script test_reports\start_dev\w4\a2\probe_a2_provider.py `
  --case-id a_child_ready --script test_reports\start_dev\w4\a2\probe_a2_child_ready.py

# B 红先证样本
python test_reports\_harness\test_entry_adapter.py --cwd D:\eureka_agent `
  --evidence-dir test_reports\start_dev\w4\verify_v2\run_b_probes `
  --case-timeout-s 120 --whole-timeout-s 120 `
  --case-id b_cache_repair --script test_reports\r17\_harness\b2\b2_launcher_tests.py --script-arg case=cache_repair `
  --case-id b_reconcile --script test_reports\r17\_harness\b2\b2_launcher_tests.py --script-arg case=reconcile

# C 红先证样本（port green 因 30s 边界，本次以 --stall-s 0 复跑并在报告注明）
python test_reports\_harness\test_entry_adapter.py --cwd D:\eureka_agent `
  --evidence-dir test_reports\start_dev\w4\verify_v2\run_c_probes `
  --case-timeout-s 120 --whole-timeout-s 120 `
  --case-id c_per_offset_red --script test_reports\r17\instance_env\lane_c_checks.py --script-arg per-offset-userdata --script-arg red `
  --case-id c_per_offset_green --script test_reports\r17\instance_env\lane_c_checks.py --script-arg per-offset-userdata --script-arg green `
  --case-id c_port_red --script test_reports\r17\instance_env\lane_c_checks.py --script-arg port-occupied --script-arg red
```

---

## 6. 总结论

- **未发现产品级 FAIL**：provider fail-closed、exit0-unhealthy→`dev_bringup`、owner psutil、R17 preflight/launch 的 `BLOCKED` 语义与无 spawn 均按 V2 契约工作。
- **不宣称整体 PASS / 不替主张者闭合**。现状 = 12 项复核无 FAIL、**剩余阻断 0**（原阻断 #1/#2 已复核关闭），但仍有若干警示，且真实 provider / 75 真 launch / 76 launch / HSG live 仍为 `BLOCKED` / `UNDECIDABLE`。
- 建议：① 补齐或删去 `SUPERSEDED.md` 对 `GROUP_REPORT_V2.md` 的引用，并给 `REPORT.md` 正文「当前权威」行加行内 superseded；② 明确 76 dedicated 8782/23343 的责任方；③ C 补 heartbeat、补 B reconcile 的 runtime red；④ 再交主线程/人类做最终裁决。

---

## 7. 2026-11-20 13:58 续接复核（仅阻断 #1 / #2 + hash/owner）

> 本轮只复核组 lead 处理的两个阻断项及相关 hash/owner；其余警示、未覆盖项与上一轮结论保持不变。未改产品代码，未写 `current-note.md`。

### 7.1 阻断 #1（V1 文档口径）— **PASS**（附 2 项警示）

- `REPORT.md` 第 1-5 行：`⚠️ SUPERSEDED（2026-11-20 V2）` 横幅，明确本文件是 V1 收口包，「provider 缺失默认降级」与「40 case PASS」已作废、原文仅历史回溯、不得作为当前验收依据。
- `REVIEW.md` 第 1-3 行：`⚠️ SUPERSEDED（2026-11-20 V2）` 横幅，明确 provider「默认降级」基线已被 `GROUP_CONTRACT_V2.md` 作废（现行 = 默认 fail-closed）。
- `test_reports/start_dev/w4/SUPERSEDED.md`：列明 V1 产物（REPORT/REVIEW/GROUP_CONTRACT）作废；现行权威 = `GROUP_CONTRACT_V2.md` + 变更档 + `INDEPENDENT_REVIEW_V2.md`（并列出 `GROUP_REPORT_V2.md`）；写明关键口径差异（fail-closed / hash `8ACE...` / 40 case 不再引用）。
- 判定：三处标记存在、语义明确，V1 不再可被误读为当前验收依据。
- 警示 a：`GROUP_REPORT_V2.md` 当前不存在（`Test-Path=False`，13:58）；`SUPERSEDED.md` 对其的引用是悬空指针，建议补齐或删去该行。
- 警示 b：`REPORT.md` 第 130 行正文仍含「…（当前权威）」旧标题；顶部横幅已整体覆盖，但建议加行内 superseded 以消除滚动误读。
- 证据：`REPORT.md:1-5`、`REVIEW.md:1-3`、`SUPERSEDED.md:1-28`。

### 7.2 阻断 #2（A F41 `case_result` 缺口）— **PASS**

- 新 run：`test_reports/start_dev/w4/evidence/a2_20261120T055635Z_f41/`。
- 4 个 case 均有 `case_result.json`，结构为 `eureka-f41-case-result/v1`，含 `case_id` / `status` / `case_verdict` / `verdict` / `key_assertions` / `recompute`：

| case | case_id | status | case_verdict |
|---|---|---|---|
| `01_probe_a2_static.py` | `a2_static` | PASS | PASS |
| `02_probe_a2_provider.py` | `a2_provider` | PASS | PASS |
| `03_probe_a2_child_ready.py` | `a2_child_ready` | PASS | PASS |
| `04_probe_a2_hsg.py` | `a2_hsg` | PASS | PASS |

- `summary.json`：`counts={PASS:4, FAIL:0, BLOCKED:0, UNDECIDABLE:0, STALL:0, TIMEOUT:0}`、`exit_code=0`、`wall_actual_total=24.303s`、`preflight.avail_mb=8648.7`；4 个 case 的 `case_verdict` 均为 `PASS`、`verdict_conflict=false`。
- 独立重跑（经 F40 唯一入口）：`verify_v2/run_a_provider_f41/a2_provider_recheck/` → `adapter_status=PASS`、`case_verdict=PASS`、`verdict_source={exists:true, verdict:PASS, source:script_result_json}`、`verdict_conflict=false`、`exit_code=0`、wall≈5.26s。可复现。
- 旧 run `a2_20261120T051749Z_final` 保留，未删除（历史）。
- 证据：`evidence/a2_20261120T055635Z_f41/{summary.json,CODE_HASH.txt,0*_probe_a2_*/case_result.json}`；`verify_v2/run_a_provider_f41/a2_provider_recheck/{result.json,case_result.json}`；机器可读汇总 `verify_v2/f41_recheck.json`（4 case 四值 + summary + rerun + hash/FREEZE + owner 快照）。

### 7.3 相关 hash / FREEZE / owner

| 项 | 实测 | 判定 |
|---|---|---|
| `start_dev.py` | 145102 B / `8ACE927C6412E9DA89D53903BB585B8B2B1A0492648B6F664761F4ED93D56757` | 与任务给定一致 |
| `FREEZE.json` | `sha256=8ACE...D56757` / `bytes=145102` / `owner=startup-remediation-middle-2 (single writer)` / `snapshot=start_dev.8ACE...py` | PASS |
| 冻结快照 | `freeze/start_dev.8ACE...py` = 145102 B / `8ACE...D56757` | 与当前逐字一致 |
| A `CODE_HASH.txt` | `sha256=8ACE...D56757` / `bytes=145102` | PASS |

### 7.4 共享面 owner（本轮复核前后）

`5232=[5160]`、`9392=[22648]`、`23392=[22648]`、`8770=[23188]`、`23336=[10508]`、`8779=[11108]`、`23333=[]`、`23407=[]`；R17 `8781/8782/23342/23343` 无监听。**未变化**。本轮运行前后 `avail` 分别为 7863.4MB（≥6144），无新增 offset 监听、无 start_dev 残留。

### 7.5 本轮四值

| 复核项 | 判定 | 说明 |
|---|---|---|
| 阻断 #1（V1 文档口径） | **PASS** | 三处标记齐备、语义明确；2 项文档警示（悬空 `GROUP_REPORT_V2.md`、正文「当前权威」行）。 |
| 阻断 #2（A F41） | **PASS** | 4/4 `case_result.json` 合法、summary 4 PASS/exit 0、provider 重跑 PASS 可复现。 |
| 相关 hash/FREEZE/owner | **PASS** | `8ACE...` / 145102 / owner 单写；共享面 owner 不变。 |
| 剩余阻断 | **0** | 原 #1/#2 关闭。 |
| 剩余警示 | 保留 | 76 dedicated 端口分工、弱 red、C stall 边界、A 报告笔误、凭据传播、B drift schema + 新增 2 项文档警示。 |

- 整体结论：**0 阻断、无产品级 FAIL**；但仍有外部 `BLOCKED`（真实 provider / 75 launch / 76 9409 / HSG live）与若干警示，**不写整体 PASS、不替主张者闭合**。

