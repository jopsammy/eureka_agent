# D3 · f24gb-local `fixture_prepare`（onboarding advisory + route/textarea + model-bound session）

> **角色**：f24 黄金基线 GB1 静态批 · D3 叶（人类裁决 D3=A：f24gb-local `fixture_prepare`，零产品/零共享改）。
> **三值（本 WP）**：**未闭合（fixture 完成；live 未执行）**。
> **不宣称**：GB1 / CP-GB-B / CP-GB-final / B2 / 136 / 基线可信闭合。
> **co-reference**：`test_reports/f24gb/gb1_static_20261116/GROUP_CONTRACT.md`（组级口径）；`.trae/specs/f24-golden-baseline/ledger/f24_d10_review_brief.md §九`（X1/X2 根因与修法设计）。
> **召回**：本节点已显式加载 `G0-zero-mask-meta-discipline-ritual`（叶角色）；**无嵌套委派**。

---

## 一、交付物

| 文件 | 内容 |
|---|---|
| `test_reports/f24gb/channelB/live/fixture_prepare.py` | 可复用 fixture：`prepare()`（live）+ `prepare_static()`（synthetic）+ `--red-first` 自检 CLI |
| `test_reports/f24gb/gb1_static_20261116/d3_fixture/red_first.json` | 静态红先证（RED/GREEN + 3 个区分性负例 + 复算命令） |
| `.../d3_fixture/redgreen.log` | 两次独立复跑的原始输出与退出码 |
| `.../d3_fixture/time_wall.json` | 墙 / 审批 / 资源 / 清理 / live 判定 |
| `.../d3_fixture/live_gate.json` | live 前置门逐项实测快照（含 src mtime 证据） |
| `.../d3_fixture/fixture_report.md` | 本文件 |

**写面合规**：仅在授权路径写入；`pw_e2lib.py`、产品源码、`public/`、rules、根 `AGENTS.md`、`test_reports/_harness/**` 均未改动（`pw_e2lib` 仅以 import 只读使用）。

---

## 二、`prepare()` 契约（X2 修复面）

```python
await prepare(page, *, offset=None, require_model_bound_session=True, mode="live")
# -> {"ok": bool, "reason": str|None,
#     "evidence": {"onboarding_flag", "route", "textarea_hits",
#                  "session_id", "model", "bound", "offset", "mode"}}
```

1. **onboarding 仅记录**：读 `localStorage['onboarding-completed']` → `evidence.onboarding_flag`；**null 不再阻断**（旧 `pw_e2lib.prepare` 在此返回 `ok=false / onboarding 屏障`）。
2. **真实 UI 就绪判据**：`location.hash` 含 `/agents` + agents textarea 命中 `>0`（本地只读镜像 `pw_e2lib.TA_SEL` 的三条 placeholder；不改共享库）。textarea 探测错误**不伪装成 0**。
3. **model-bound 会话（X1）**：经实例 agent API 以显式 `model="deepseek:deepseek-flash"` 创建会话（复刻 D10 已证路径：`POST /v1/agents/{id}/sessions`，`x-api-key` 取实例 `userData/api-server-config-cache.json`）；`bound` 以实例 `agents.db`（只读 URI）的 `sessions.model` 为准，回退 API 响应；API 端口取 `runtime_ports_dev-N.json` 事实面。创建失败时回退“识别已绑定会话”。
4. **静态孪生** `prepare_static(fake_page)`：同一状态机在 synthetic page 上运行；**不声称真实浏览器/DOM 证据**；`mode="static_synthetic"` 时 `prepare()` 委托它。
5. **无副作用**：不写/覆盖任何 snapshot，`finally` 无清理动作；所有轮询带 30s step 墙，超时返回 `ok=false / fixture_step_timeout`。

---

## 三、红先证（静态，`adapter_required=false`）

- **RED（旧 `pw_e2lib.prepare`，synthetic：flag=null / hash=`#/agents` / textarea=1）**
  - 反事实断言原文：`assert red_result.get('ok') is True, 'counterfactual: old pw_e2lib.prepare must NOT block on onboarding flag null (if it returns ok=True this pair is vacuous)'`
  - 实际输出：`{"ok": false, "reason": "onboarding 屏障", "onboarding": {"flag": null, "hash": "#/agents"}}`
  - `raised=true`（断言抛 `AssertionError`）+ `observed_blocked=true` ⇒ 判据有区分力，非恒真。
- **GREEN（新 `prepare_static`，同态）**：`ok=true`；`textarea_hits=1`；`onboarding_flag=null` 被记录且未阻断；`bound=true`。
- **区分性负例**（证明 GREEN 不空转）：textarea=0 → `textarea_no_hit`；hash=`#/` → `route_not_agents`；`bound=false` → `model_bound_unverified`。
- **`pair_ok = RED.raised ∧ RED.observed_blocked ∧ GREEN.passed = true`**（`negatives_ok=true`）。两次独立复跑均 `EXIT=0`，`wall=0.085s`（limit 120s）。
- **边界**：静态红先证只证明「onboarding 不再是硬门 + textarea 检测有效 + 绑定状态可判」，**不证明**真实浏览器/DOM；真实证据属 live。

---

## 四、live 是否执行

**结论：UNEXECUTED（停在静态，未起实例、未占 offset、未触共享面）**。

| 前置门 | 实测（2026-11-16T22:05:52 判定点） | 判定 |
|---|---|---|
| 1. FreePhysicalMemory ≥ 8,192,000 KB | `10,982,380 KB`（avail 10,725 MB） | PASS |
| 2. offset 45 三口 5218/9378/23378 FREE | 三口全 **FREE**（46 的 5219/9379/23379 亦 FREE） | PASS |
| 3. `cherry-studio-v1.9/src` 最近 60s 无 mtime 变化 | **FAIL**：`EurekaAgentService.ts` mtime `22:05:09`（此前 `22:03:07`、`useClusterTerminalFacts.ts 22:03:34`）——并发编辑批正在写（D10 修复面） | **FAIL** |
| 4. 共享核 4096 / 桥 8770 存活且只读 | 4096 owner `15880`、8770 owner `25864`（均 LISTEN，未重启） | PASS |

- 判定点（22:05:52）门 3 明确不满足 → 依任务约束停在静态，**未 launch、未 preflight、未跑 E12/E13**。
- **补充观测（22:07:00）**：src 在 60s 内新增 0 个文件（出现过 <60s 静默窗）。仍**未起实例**，理由（净收益判断，非伪称门失败）：
  1. E12/E13 本轮**未接入本 fixture**（禁止改探针），live 只会走旧 fixture 路径；据本 WP 契约其 unbound-model 障碍仍在 ⇒ 结果至多 `UNDECIDABLE`，不构成 D3 fixture 证据；
  2. 编辑批刚刚在同一产品文件（`EurekaAgentService.ts`，D10 修复面）连续写入（22:03–22:05），单次 60s 静默不足以保证树不再变；此时起 dev 有载入半写状态码与污染并发支线测量的风险。
- 两项判断与逐项快照保留在 `live_gate.json`；owner = GB-LIVE lead，最小下一步见 §六。

---

## 五、E01–F05 / E12 / E13 接入方式（仅示例，**未改任何探针**）

实时（真实浏览器）：

```python
import sys
sys.path.insert(0, r"D:\eureka_agent\test_reports\f24gb\channelB\live")
from fixture_prepare import prepare

fp = await prepare(page, offset=<offset>)   # 取代 pw_e2lib.prepare(page)
if not fp["ok"]:
    # fp["reason"] ∈ {route_not_agents, textarea_no_hit, instance_cfg_missing,
    #                 agent_id_unresolved, session_create_failed, model_bound_unverified,
    #                 fixture_step_timeout, probe_error_*}
    ...
ev = fp["evidence"]                          # onboarding_flag / route / textarea_hits /
                                             # session_id / model / bound / offset
```

纯 fixture / 单测（无浏览器）：

```python
from fixture_prepare import prepare_static
fp = prepare_static(fake_page)               # fake_page.evaluate(js) 同步 + .session_state
```

- **E01–F05**：把各自 `await pw_e2lib.prepare(...)` 换成 `await prepare(..., offset=N)`；其余断言不动。
- **E12（大文件）/ E13（账本高频）**：在现有 `--execute` 分支于 `ensure_agents/ensure_madoka_eureka` 之后、注入前调用 `await prepare(page, offset=args.offset)`；其 `evidence.session_id/model/bound` 可写入各自 `result.json` 作为 X1 旁证。**本 WP 未修改这两个探针**，接入属后续批（需各自 owner 授权）。
- **不建议**把 `prepare_static` 放进 live 路径——它只服务合成自检。

---

## 六、资源 / 清理 / 残差

- **资源**：静态执行（Python 3.13.5，单进程，无实例），avail 最低观测 `10,725 MB`（≥6144 MB）；无产品进程，RSS ≪1GB。
- **清理**：未 spawn 任何进程；`orphans=[]`；offset 未领用（无 registry append 需求）；共享核 4096 / 桥 8770 / 人类 Cherry 23333 均只读、未重启未停止（23333 本轮未运行）。
- **残差 / 未闭合**：
  1. **live 未执行** —— reason `source_tree_active_edits`；owner = GB-LIVE lead；最小下一步 = 并发编辑批结束后，按 §四 四项门复测（src 静默 ≥60s）→ `launch_instance.py --offset 45` → `preflight_offset.py` 须 14/14 → F40 适配器跑 E12/E13（`--case-timeout-s 100`，whole 300，按需 `--approved-overrun --approval-ref GB1-D3A-20261116`）。
  2. E12/E13 接入本 fixture 属后续批（本轮禁止改探针）；未接入前其 unbound-model 障碍仍可能导致 `UNDECIDABLE`。
  3. 本 WP 三值 = **未闭合**；不宣称 GB1 / CP-GB-B / B2 / 136 闭合。

---

## 七、复算命令

```powershell
# 静态红先证（可直跑；adapter_required=false）
python test_reports/f24gb/channelB/live/fixture_prepare.py --red-first --out test_reports/f24gb/gb1_static_20261116/d3_fixture
# 编译检查
python -m py_compile test_reports/f24gb/channelB/live/fixture_prepare.py
```
