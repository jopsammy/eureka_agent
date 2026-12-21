---
recipe_id: f38b_trace_acq
version: 0.2.0
status: registered (W8-B; human-approved 2026-11-24; recipe_id normalized underscore per ^[a-z][a-z0-9_]{2,63}$)
supersedes: 0.1.0-candidate (W5; tools median 3)
applies_to: f38-b production-scale real kernel + real provider live trace acquisition (prokaryon direct, NOT CUI) on a private emit-only stack (prokaryon kernel + standalone bridge), producing rd-trace-1.0.0 + GROUP_CONTRACT §4 records with high per-window tool counts
evidence_run: test_reports/f38/f38b_w6_trace_20261124T161218Z/
---

```yaml
recipe_id: f38b_trace_acq
version: 0.2.0
applies_to: "f38-b production-scale real kernel + real provider live trace acquisition (prokaryon direct, NOT CUI), GROUP_CONTRACT §4 records"
phases:
  P0:
    steps: ["launch private prokaryon kernel on free non-reserved port", "bind standalone bridge to private kernel", "preflight health/provider/resource/consent"]
    evidence: ["preflight.json"]
    pass_criteria: ["kernel /api/health ok=true", "bridge /healthz 200", "provider deepseek-flash", "avail>=6144MB", "RSS<=1024MB"]
  P1:
    steps: ["drive eureka session via bridge POST /api/session + /prompt", "multi-write prompt to reach high tool count"]
    evidence: ["records_live_s0.jsonl"]
    pass_criteria: ["session created", "prompt accepted", "trace rows>0"]
  P2:
    steps: ["materialize GROUP_CONTRACT §4 records", "judge per-window success write / bytes / tools"]
    evidence: ["driver_report.json", "trace.jsonl"]
    pass_criteria: ["successful_writes>=1/window", "write 1200-1500B", "tools/window median>=6", "§4 15 fields present"]
  P3:
    steps: ["settle + collect retry", "cleanup own PID trees", "three-source selfcheck"]
    evidence: ["run_manifest.json", "selfcheck.json"]
    pass_criteria: ["three sources consistent", "ports freed", "Cherry 23333 untouched"]
evidence:
  preflight.json: "P0 preflight json"
  records_live_s0.jsonl: "live S0 §4 records"
  driver_report.json: "per-window driver report"
  trace.jsonl: "rd-trace-1.0.0 rows"
  run_manifest.json: "code sha + counts + tools histogram + cleanup"
  selfcheck.json: "three-source selfcheck"
```

# recipe manifest（v0.2.0 已注册）· f38b_trace_acq

> **已注册（v0.2.0，W8-B，人类授权 2026-11-24）**；`recipe_id` 归一为 `f38b_trace_acq`（schema 禁连字符，原名 `f38b-trace-acq`）。证据类别 = 通道A采集（非 MDLT 正式语义证据，但经 hard 结构闸门）。v0.2.0 由 W6 实证修订（W5 v0.1.0 的 tools 中位 3 不达标）。

## 1. 适用 / 不适用

- **适用**：私有 emit-only 栈（prokaryon 核 + standalone 桥，私有端口/私有 truth DB）驱动真实 eureka 会话做真实写，采 `rd-trace-1.0.0` + materialize `GROUP_CONTRACT §4`，并达到**每窗高工具数**（中位 6、多数窗≥6）。
- **不适用**：生产人类频率/分布 trace；G3 / 策略有效性 / 覆盖率达标 / causal。
- **前置事实（硬）**：① 桥/采集器需**持久 `seq` 事件尾**（`GET /api/event?session_id&after_seq` 帧带整数 seq）；**stock `opencode.exe serve` 不提供**（409 `TX_REPLAY_GAP`），**必须用 prokaryon 核** `modules/模块i_EurekaProkaryon/session/server.py`。② prokaryon 工具面 **仅** `{bash, read, write, task, governance_submit, f701_echo}`（**无 edit/grep/glob**）。

## 2. 字段契约（结构，冻结字段）

- manifest 5 冻结字段：`recipe_id / version / applies_to / phases{P0,P1,P2,P3} / evidence`。
- trace schema `rd-trace-1.0.0`（顶层键 `schema_version, ts, source, consent_ref, session, request, window, step, tool, write, bash, out_of_band, checkpoint, timepoint, cost, features`）。
- §4 决策记录 15 键：`window_index, step.seq, decision_event, arm_id, decision_rule, seed, bytes, counted, verified, emitted, coverage, trigger_id, propensity, consent_ref, features`。live 生产 S0：`arm_id=S0, decision_rule=idle, seed=<pairing>, propensity=null, decision_event=window_close, counted⟺persisted∧verified`。

## 3. phases（P0–P3）

| 阶段 | 通过条件 | 失败分类 | 产物 |
|---|---|---|---|
| **P0 preflight** | 私有端口空闲且非保留（非 23333/4096/8770）；prokaryon 核 `/api/health {ok:true,ready:true}`；桥 `/healthz` 200 且 `kernelBaseUrl`=私有核、`kernel_backend.state=up`；consent 有效；agent=`eureka`；provider `Cherry-deepseek`→模型 `deepseek-flash`；avail≥6144MB；RSS≤1024MB。任一不满足 ⇒ `BLOCKED` + 精确清理自身 PID，不注入。 | `BLOCKED(kernel_not_ready/bridge_health_fail/consent_invalid/port_in_use)` | `<run>/smoke4/preflight.json`、`logs/kernel_prokaryon_report.json` |
| **P1 drive** | 经桥 `POST /api/session`+`/prompt` 驱动**单窗高工具数 prompt**；空闲判定用「见到 busy→转不 busy 两连」（避免过早 idle）。 | `create/send_failed`、真正 idle 超时 | `sessions.json`、`adapter/<case>/progress.txt` |
| **P2 judge** | 每窗：成功写≥1、单写 1200–1500B（磁盘 stat）、tools/窗≥6；§4 齐；trace 行>0；磁盘独立验证；collector 回放 0 错误。 | `FAIL`（判据不满足）；`UNDECIDABLE`（观测未发生） | `driver_report.json`、`records_live_s0.jsonl`、`trace.jsonl` |
| **P3 closeout** | 采集前 `wait until /api/session/status 无 busy` + settle + collect 最多 3 次重试（修镜像竞态）；四值归并；只按自身 PID 树精确清理；三源自检（trace/磁盘 stat/核 DB）。 | `BLOCKED/UNDECIDABLE` 精确清理 + partial 证据 | `cleanup/cleanup_report.json`、`run_manifest.json` |

## 4. 可执行预制件与关键手法（W6 实证）

- **核**：`w5a_launch_prokaryon.py --run-dir <run> --port <P> --model-ref Cherry-deepseek/deepseek-v4-flash`（apiKey 从 `~/.config/opencode/opencode.json` 内存读取→env `DEEPSEEK_API_KEY`，不落盘；私有 `--db <run>/kernel/truth_eureka.db`；shard worker `NO_WINDOW`）。
- **桥**：`w6_launch_bridge.py --run-dir <run> --kernel-port <P> --bridge-port <B>`（prokaryon strict 绑私有核，无 4096 回落；私有 guard/sidecar/log/events）。
- **驱动**：`w6_driver.py --mode acquire`（复用 `pilot_driver.py`/`trace_collector.py` 只读）。
- **高工具数 prompt（达标手段）**：因工具面只有 bash/read/write，且模型倾向"平行一批后停"，**用"同一条回复一次性并行发起 6 个 write 调用（各 ~1.3KB，路径/令牌各异）+ 显式'少于 6 即失败/完成前禁总结'"** 稳定得到每窗 6（偶发 8）次 tool call。W6 实测：tools 直方图 {6:11,8:2}、中位 6、13/13 窗≥6。
- **采集竞态修正（必需）**：驱动须在回合真正结束后再采集——「见 busy→不 busy 两连」判 idle；采集前 `wait /api/session/status 无 busy` + settle（~7s）；`run_collect` 最多 3 次重试；否则早接会只读到 3 个非工具帧（quiet_timeout）。
- **manifest 聚合**：`w6_manifest.py`（code sha + seeds + provider/model + ports + 时间 + 计数 + tools 直方图 + 磁盘字节分布；**DEV-6**）。
- **唯一入口**：`test_reports/_harness/test_entry_adapter.py --script <driver> ... --mdlt-gate off --no-window --case-timeout-s 120 --whole-timeout-s 120 --stall-s 90`（进程内 collector 静默 >30s 会触发 adapter STALL，按案放宽 `--stall-s` 覆盖采集静默；driver 自带代码级 deadline）。

## 5. evidence（run-scoped）

- 根：`test_reports/f38/f38b_w6_trace_<真实UTC>/**`（每 run 唯一；禁跨 run 覆盖）。
- 必含：`run_manifest.json`（code_sha/sample_counts/tools_per_window.histogram/disk_write_bytes/runs/excluded_trials/three_source_selfcheck/cleanup/w5_supersession）、各 run `trace.jsonl`+`records_live_s0.jsonl`+`driver_report.json`、`adapter/<case>/summary.json`、`logs/*`、`cleanup/cleanup_report.json`。
- 三源自检：trace 行>0 + DUT 文件 stat size>0 + 核 DB event 行>0（W6 实证 308 事件行）。
- 密钥不入证据；tuning 试跑（BLOCKED）在 `excluded_trials` 显式登记，不计入。

## 6. 判定值与边界

- 四值 `PASS/FAIL/BLOCKED/UNDECIDABLE` 不压扁；`rc≠结论`；缺证据不得 `PASS`。
- 产 **trace 采集结论**（可作 §4 输入）；**不产** G3/策略/九成/causal；**不称 CUI**（真实核+真 provider live trace / prokaryon 直连）。
- 人类若批准注册 → 搬入 `.opencode/skills/mdlt-machinery/references/manifests/f38b-trace-acq.md` 并升 version。

---
**候选件 v0.2.0（未注册，未写 `.opencode/skills/**`）｜W5 v0.1.0 已被 W6 取代**
