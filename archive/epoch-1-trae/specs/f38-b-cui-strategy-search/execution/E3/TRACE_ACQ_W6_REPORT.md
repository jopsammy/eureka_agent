# f38-b · W6-B · 生产规模真实 live trace 重采（续接 W5-A）

> **执行叶**：f38-b W6-B（叶；G0 点名锚定 #1「上级指定角色=叶」）。**证据类别**：`通道A采集（非MDLT正式证据，recipe未注册）`；`source=live-optin`。
> **live 定性（按复核修正）**：**真实核 + 真 provider live trace（prokaryon 直连）**，**不叫 CUI**。
> **run 根**：`test_reports/f38/f38b_w6_trace_20261124T161218Z/`　**W5**（`test_reports/f38/f38b_w5_trace_20261124T154806Z/`）= **SUPERSEDED-BY-W6 / HISTORICAL**（原样保留，未删未改）。
> **唯一入口**：`test_reports/_harness/test_entry_adapter.py`（`--mdlt-gate off`，各 run `adapter/*/summary.json`）。

## 召回记录（逐节点三项点名）

- **启动/检测**：M4=叶（不建代表/不裁定）｜TSL#detect/I-7 各锚其锚（人类免协同手续，硬红线保留）｜lelouch#role=叶（上级指定，读 leaf.md）。
- **建栈/preflight**：M4=叶执行｜TSL#I-7 只写 W6 写面｜lelouch#code-level deadlines。
- **采集（smoke/prompt 调优 + 6 轮）**：M4=叶交付不裁定｜TSL#I-7｜lelouch#自建结论交 group lead 独立复核（不自审）。
- **收尾/closeout**：M4=叶产物=本报告+证据｜TSL#unfreeze（无停手面）｜lelouch#不自闭合、返回闸门包。

## 一句话结论

**达标**：每窗 tools **中位 6**（直方图 6×11、8×2，13/13 窗≥6 ⇒ ≥6/8 满足）、**13 窗 ≥12**、**6 轮 ≥3**、成功写 **82** / 拒绝写 **0**、单次写 **1220–1364B（~1.3KB）**；真 provider `deepseek-flash`；§4 齐；provenance 全链 sha；清理只清自身 PID。仍是 probe 频率（每窗很短），**非 G3 / 非策略 / 非九成 / 非 causal**。

---

## §1 重采规格表（逐项可判）

| 指标 | 目标 | 实测 | 证据 | 三值 |
|---|---|---|---|---|
| 每窗 tools 中位 | ≥6 | **中位 6**（均值 6.308） | `run_manifest.json.tools_per_window` | **PASS** |
| ≥8 窗中≥6 窗 tools≥6 | ≥6/8 | **13/13 窗≥6**（远超 6/8） | 同上 `histogram={6:11,8:2}` | **PASS** |
| 每窗成功写 | ≥1 | 每窗 6–7 次成功写（合计 82） | `runs[].successful_writes` | **PASS** |
| 单次写内容 | 1200–1500B | **min 1220 / med 1320 / max 1364**（全部 ~1.3KB） | `disk_write_bytes`、各 run `driver_report.file_checks` | **PASS** |
| 窗口数 | ≥12 | **13**（smoke4 1 + round1..6 各 2） | `sample_counts.windows` | **PASS** |
| 轮次 | ≥3 | **6 轮**（round1..round6） | `rounds_count=6` | **PASS** |
| provider | deepseek-flash | driver ref `Cherry-deepseek:deepseek-v4-flash` → contract 映射 → **实际 deepseek-flash** | `kernel/provider_contract.json`、`run_manifest.model_alias_note` | **PASS** |
| trace §4 字段 | 全齐 | 13/13 records §4 齐（15 键） | 各 run `records_live_s0.jsonl` | **PASS** |
| provenance | 驱动+关键模块+kernel sha 逐项；seeds/端口/时间/计数 | 11 项 sha + seed/ports/counts（见 §2） | `run_manifest.json.code_sha` | **PASS** |
| 清理 | 只清自身 PID；不碰共享/Cherry | kernel 树 + 桥树精确 kill；24812/24813 FREE；23333 pid10524 未动 | `cleanup/cleanup_report.json` | **PASS** |

### 每窗 tools 直方图（0..8）

| tools/窗 | 0 | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8+ |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 窗数 | 0 | 0 | 0 | 0 | 0 | 0 | **11** | 0 | **2** |

tools 中位 = **6**；均值 = **6.308**。

### 成功写 / 拒绝写；写字节分布

- 成功写 **82**；拒绝/失败（治理 deny 或工具 error）**0**；write 尝试 **82 = 成功 82**。
- 写字节（**磁盘 stat size**，非累计逻辑量）：**min 1220 / median 1320 / max 1364**（每文件 ~1.3KB）。
- 说明：W5 复核指出 `bytes` 为累计逻辑量≠磁盘 size；本波字节分布**以 DUT 文件 stat size 为准**（`disk_sizes`）。

## §2 Provenance（code sha 逐字）

```
w6_driver.py                       sha256:ee62e44b178cf931e5522098a4f2de0254947e049901e3a06238ccbdddd6d51b
pilot_driver.py                    sha256:6d171b62aa35e9cf1f5c56908a5c277bc16dbd727d2d07bc84d254352805a0d4
trace_collector.py                 sha256:a458912eb70afd2006808845c2981993bdbc1e4215b9c37a52c9103a07ae1489
kernel/server.py                   sha256:5da7d207869aac4e269cda147d8e327e7ae6f2cc47ec684379a554c057e9c605
kernel/model_runner.py             sha256:136e3432a22e490e4246ec6cfbe720cf604caf3b3aaa773f97fc5964fb5ba989
kernel/builtin_tools.py            sha256:0e4c0c890c5f56dd06b029c9256b1f75fabff5e11eaa95bc72e50ad3ec07f16b
kernel/execution.py                sha256:3686d632e1d18a23866204b6de7922a9c4df6a992f4b64097713a2b160027596
kernel/provider_contract.json      sha256:f065b476c0a21bdc2f01860e63e6f36b39393cbce19f6414b42e232110f73345
bridge/u0_bridge_standalone.py     sha256:e49cbb1b22a8c8ac9c90371f16d3cd2b2522890cb1f8a9d01db5f9a6ca4cc77a
bridge/u0_http_bridge.py           sha256:55c17afdc86455520aef394d956c86399d5af8de7f94c750e7a51b3082962478
bridge/u0_kernel_adapter.py        sha256:dcaac1c2b977747f1546925dda0a8a859117ec71fa9c36c661cfb105089974cf
```
- **seeds**=7；**ports**=kernel 24812 / bridge 24813（私有；避开 23333/4096/8770）；**时间**见各 run `driver_report.ts`；**计数**见 §1。密钥只经 env `DEEPSEEK_API_KEY` 只读注入，不打印、不落盘。

## §3 三源器械自检（观测确实发生）

| 源 | 实测 | 证据 |
|---|---|---|
| trace 行 | **95 条** trace_events（含 13 idle_boundary / 82 write 工具事件） | `run_manifest.sample_counts.trace_events`、各 `trace.jsonl` |
| DUT 文件 stat size>0 | **78 个文件**（13 窗×6；smoke4 6 + 6 轮×12） | 各 run `driver_report.file_checks` |
| truth DB event 行>0 | `event` 表 **308 行**、`event_sequence`/`event_run_terminal`/`aep_lease` 各 **16**、`outbox` **308** | `run_manifest.three_source_selfcheck`、`kernel/truth_eureka.db` |

三源一致 ⇒ 观测确实发生，非 `UNDECIDABLE`。

## §4 四值

| 对象 | 四值 | 理由 |
|---|---|---|
| **W6 生产规模 live trace 重采（本叶规格）** | **PASS** | 真核+真 provider(deepseek-flash)+真写；每窗 tools 中位 6、13/13 窗≥6；13 窗、6 轮；成功写 82/拒绝 0；单写 1220–1364B；§4 齐；provenance 全；清理精确。 |
| G3 / 策略有效性 / 覆盖达标 / 九成 / causal | **NOT_RUN（不主张）** | 每窗仍很短（6–8 tools、6 文件），非生产频率/分布；无随机化 → causal 不可识别。 |

## §5 方法与关键修正（诚实登记）

1. **核/工具面（关键）**：prokaryon 执行面 `ALLOWED_TOOL_NAMES = (f701_echo, task, bash, read, write, governance_submit)` —— **无 edit/grep/glob**。W5 的"7 tools"prompt 里含 glob/grep，故只落到 ~3 tools（W5 复核 tools 中位 3 的根因）。
2. **prompt 工程（达标手段）**：改为**同一条回复一次性并行发起 6 个 `write` 调用**（各 ~1.3KB，路径/令牌各异），显式"少于 6 个即失败、完成前禁止总结"。模型稳定并行产出 **6（偶发 8）** 次 tool call ⇒ tools 中位 6、13/13 窗≥6。（smoke 调优：v1=2 tools、v2=3 writes，均 <6 被排除；v3=6 达标。见 §7 排除项。）
3. **采集竞态修正**：早期 collector 在回合真正结束前接入 → 只读到 3 个非工具帧（`quiet_timeout`）。修正：drive 用"见到 busy→转不 busy 两连"判 idle；采集前 `wait until /api/session/status 无 busy` + settle 7s；collect 最多 3 次重试。之后每窗稳定采到 6/8 tools + idle 边界。
4. **live 定性**：prokaryon 核 `model_runner` 直连 provider（`DEEPSEEK_API_KEY`，base deepseek），**非 Cherry CUI**；全文不称 CUI。

## §6 W5 关系

- **W5 = SUPERSEDED-BY-W6 / HISTORICAL**（`test_reports/f38/f38b_w5_trace_20261124T154806Z/` 原样保留，未删未改）。
- W5 结论（tools 中位 3、prokaryon-direct live）**由 W6 取代**：W6 在相同真核+真 provider 路径上把 tools 提到中位 6、窗口 13、并修正采集竞态与字节口径。

## §7 排除的调优试跑（透明，不计入）

`smoke`(v1, 2 tools)/`smoke2`(v2, 3 writes/采集空)/`smoke3`(v3 但采集竞态空) = BLOCKED 调优试跑，**不计入**统计；最终 PASS 集 = **smoke4 + round1..round6**（见 `run_manifest.excluded_trials`）。这些试跑的失败是 prompt/采集器械调优，**不是产品结论**。

## §8 未闭合 / 残差（交 group lead）

1. **规模口径**：每窗 6–8 tools、~6×1.3KB 写，属 probe 频率（非人类生产回合分布）；G1 生产对齐未跑、不主张。
2. **独立复核**：W6 trace/计数/§4 归一/直方图由本叶自建脚本产出，**需 group lead / GN-004 独立复跑**（自审不算独立验证）。
3. **recipe 未注册**：证据类别 = 通道A采集；候选 manifest 已更新（`execution/E3/manifests/f38b-trace-acq.md`），注册与否由人类裁决。
4. **字节口径**：本波用磁盘 stat size（修正 W5 逻辑量口径）；trace 内 `bytes` 仍为逻辑量，报告以 `disk_sizes` 为写字节分布依据。

## §9 证据索引

- Run 根：`test_reports/f38/f38b_w6_trace_20261124T161218Z/`
- manifest：`run_manifest.json`（code_sha / tools_per_window.histogram / disk_write_bytes / sample_counts / runs / excluded_trials / three_source_selfcheck / cleanup / w5_supersession）
- PASS run：`smoke4/ round1/..round6/`（`trace.jsonl`/`records_live_s0.jsonl`/`sessions.json`/`driver_report.json`）
- adapter 证据：`adapter/smoke4/ adapter/round1/..round6/`（`summary.json` 等）
- 栈与 provenance：`logs/kernel_prokaryon_report.json`、`logs/bridge_launch_report.json`、`logs/bridge_instance.json`、`logs/pids*.json`
- 清理：`cleanup/cleanup_report.json`
- 驱动：`driver/{w5a_launch_prokaryon.py,w6_launch_bridge.py,w6_driver.py,w6_manifest.py,w6_inspect.py,w6_finalize_manifest.py}`

---
**通道A采集（非MDLT正式证据，recipe未注册）｜source=live-optin｜真实核+真provider(deepseek-flash)｜非 CUI｜非 G3/非策略/非九成/非 causal｜W5=SUPERSEDED-BY-W6**
