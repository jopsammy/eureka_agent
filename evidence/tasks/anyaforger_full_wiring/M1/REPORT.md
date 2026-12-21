# M1 · 模块17 anyaforger core 实现证据报告

## 结论（叶自评，不越级宣称全局闭合）

- **范围**：`modules/模块17_anyaforger-system/**` 已从 Phase1 shadow/桩重写为 canonical 策略/信封/阈值/传输层；按 `public/interface_stub/anyaforger_api.pyi` 1.0.0 实现全部公开导出。
- **红先证两跑**：
  - RED（旧实现，测试先行）：`red_before_green/RED_pre_impl.log` → `47 failed, 2 passed`
  - GREEN（新实现）：`red_before_green/GREEN_post_impl.log` → `49 passed, 2 warnings`（warnings 为测试 helper 的 jsonschema RefResolver DeprecationWarning）
- **静态自检**：`verify_m1.log` → pyi 36 个公开名字全部存在，`problems: []`；`no_stub_marker.log` → 生产文件桩标记 0 命中。
- **偏差/越界**：无（未写 `public/**`、核/模块0/cherry/rules/冻结锚点；仅写 `modules/模块17_anyaforger-system/**`、`test_reports/anyaforger_full_wiring/M1/**`、变更档 `20261215_模块17_anyaforger核心实现.md`）。

## 文件清单

- 生产：
  - `modules/模块17_anyaforger-system/state_envelope.py`（重写）
  - `modules/模块17_anyaforger-system/anyaforger_public.py`（新增稳定公开入口）
- 测试：
  - `test_canonical_envelope.py`（新增；schema 合法/非法、四轴/三态/null、旧 shadow 拒绝、transport-never-terminal、axes payload）
  - `test_policy_decision.py`（新增；阈值单源、provider 工厂、豁免、decide 不变式、反事实 RED）
  - `test_transport_port.py`（新增；注入 port、增量/无变化、旧代拒收、await 超时 unknown、结构化错误）
  - `test_state_envelope_stub.py`（改写迁移；closed≠dead/unknown 不压扁/is_stale_delta/兼容别名）
  - `m17_test_helpers.py`（测试 schema validator 与帧构造器）
- 证据：
  - `verify_m1.py` / `verify_m1.log`
  - `no_stub_marker.log`
  - `red_before_green/RED_pre_impl.log`
  - `red_before_green/GREEN_post_impl.log`

## 公开装载入口（下游消费叶统一口径）

目录名含中文与 `-`，沿用仓内 `sys.path` 惯例（不做 dotted package import）：

```python
import os, sys
_M17 = os.path.join("<repo_root>", "modules", "模块17_anyaforger-system")
if _M17 not in sys.path:
    sys.path.insert(0, _M17)
from anyaforger_public import create_provider, AnyAForgerProvider
# 等价：from state_envelope import create_provider

provider = create_provider({  # ProviderConfig 均为可选键
    "transport_health_view": None,   # comm_health.transport_health_view() 映射或 None
    "transport_channel": None,       # 主通道 id
    "kernel_client": None,           # KernelClientPort 注入（fetch_child_frame / fetch_session_state）
})
```

下游消费建议：
- **K1a/K2**：`build_envelope(frame)` / `provider.build_envelope(frame)` 把核 `/state` 帧映射为 canonical envelope；`provider.axes_payload(env)` 产出 `session_state_view` 1.4.0 `axes` 载荷；`provider.decide(envelope=env, evidence=..., now_ms=..., exemptions=...)` 取策略动作（K2 可另读 `get_thresholds()` / `get_policy_thresholds()` / `get_pace_contract()`）。
- **G1**：`u0_kernel_adapter.py` / `u0_http_bridge.py` 在启动/适配入口按 pyi 构造并注入 provider；compat/native 透传 `axes`；`comm_health.py` 用 `map_transport_health(view)` 映射 A 轴（非法/缺失→abnormal，绝不 disconnected_confirmed）。
- **G2/C1**：守护/watchdog 读 `provider.decide(...)` 与阈值单源；`lease_expired` → `fence` 非死亡；`independent_death_evidence` 才 `reclaim`（`allow_terminate/allow_restart=true`）；可续中断 → `allow_resume`；豁免经 `Exemption` 具名/有界/可审计（wall 名 `safety_progress`/`safety_wall_clock`/`safety_resource`，亦兼容 `safety`/`*`/`threshold`）。

## canonical envelope 关键行为

- 只接受 canonical 四轴事实（顶层 `lifecycle/liveness/suspend_kind/terminal_resumable`，或嵌套 canonical `axes`）；缺字段/非法值/出现旧 shadow 枚举（`alive/unknown/dead`、`active/closed`）→ `ShadowNotAvailable`，不伪造。
- `axes_shadow` 若在帧中存在仅作非轴辅助字段来源（observer/coverage/progress/isolation/last_action/reason_code 等），不参与 canonical 四轴判定；`to_legacy_shadow_projection` 仅提供旧三轴兼容投影。
- 归一化：非 running 的 `liveness/suspend_kind` 置 null；非 interrupted 的 `terminal_resumable` 置 null；`interrupted` 缺省/null 保真为 null（legacy 不臆测 false）。
- 输出 18 字段与 `public/schema/module17/state_envelope.schema.json` 1.0.0 对齐（测试经 Draft-07 + terminal-view 1.2.0 resolver 双向验证）。

## 阈值单源

- `THRESHOLD_VERSION = DEFAULT_THRESHOLD_VERSION = "anyaforger-thresholds/1"`；`DEFAULT_POLICY_VERSION = "anyaforger-policy/1"`。
- `get_thresholds()`（ThresholdSet 严格 9 键，副本返回）：`lease_ttl_ms=30000`、`lease_defer_max_s=120.0`、`safety_progress_timeout_s=300.0`、`safety_run_wall_clock_s=7200.0`、`safety_rss_limit_mb=4096`、`safety_avail_floor_mb=1024`、`safety_check_interval_s=5.0`、`comm_sample_ttl_ms=5000`。
- `get_policy_thresholds()` 额外：`f34_guard_window_ms=900000`、`f34_transport_observe_log_interval_ms=60000`、`f34_transport_escalate_interval_ms=300000`、`guardian_kernel_miss_threshold=3`、`guardian_bridge_miss_threshold=2`、`guardian_poll_interval_s=5.0`、`guardian_pacing_retry_attempts=7`、`guardian_pacing_retry_interval_s=1.0`、`guardian_aux_miss_threshold=3`、`guardian_aux_max_restarts_per_window=5`、`guardian_aux_restart_window_s=3600.0`。
- `get_pace_contract()` 返回 `PaceContract`（`contract_version="pace/1"`、根起搏前提清单等）。

## decide 动作表（证据键见 state_envelope.py 模块 docstring）

| 情形 | action | terminal | resumable | evidence 关键位 |
|---|---|---|---|---|
| lifecycle completed/failed | `no_op` | false | null | `not_death=true` |
| lifecycle interrupted + resumable=true | `allow_resume` | false | true | `auto_resume=true` |
| lifecycle interrupted + resumable=false | `no_op` | false | false | `auto_resume=false` |
| lifecycle interrupted + resumable=null | `escalate` | false | null | `auto_resume=null` |
| 独立死亡证据（independent_death_evidence / death_evidence.independent / independent_death） | `reclaim` | true | null | `allow_terminate/allow_restart=true`、`death_reason` |
| lease_expired / lease_fenced（含 last_action/reason_code） | `fence` | false | null | `not_death=true`、`fencing_only=true`、`auto_resume_recommended=true` |
| liveness=suspended（合法等待） | `wait` | false | null | `legitimate_wait=true` |
| stalled / V1 进度墙 / V2 墙钟（observer healthy + coverage complete） | `mark_interrupted` | true | true | `auto_resume=true`、`threshold_ms` |
| V3 资源（rss>4096 / avail<1024） | `mark_interrupted` | true | null | `proposed_terminal_lifecycle=failed`、`error_code=resource` |
| observer unknown/stalled 或 coverage != complete 阻止终止 | `escalate` | false | null | `blocked_action/blocked_reason` |
| observer degraded 阻止终止 | `wait` | false | null | `blocked_action` |
| 有效豁免命中 wall | `wait` | false | null | `exemption_active`、`exemption_id`、`suppressed_action` |
| transport 降级且无其它触发 | `observe` | false | null | `transport_degraded=true` |
| 健康无触发 | `observe` | false | null | — |

## 传输端行为

- `KernelClientPort` 注入：`get_child_state` 优先 `fetch_child_frame(session_id)`，缺失时回退 `fetch_session_state(session_id)`；不 import 核/模块0 内部。
- `state_rev` 由 provider 消费侧维护：首见 = 1；内容变化 +1；无变化保持；`changed` 按 envelope 字段顺序（不含 `state_rev`）；`since_rev >= state_rev` → `changed=[]`（不伪造变化）；大幅落后保守返回全字段。
- 旧代 generation：port 返回 generation < 当前缓存 → `StaleGenerationError`（`reason_code="stale_generation_rejected"`，含 `current_generation/delta_generation/session_id`，不覆盖缓存）。
- port 未配置/取帧异常/非映射/帧缺 canonical → `TransportUnavailable(reason_code, session_id, detail)`（`ShadowNotAvailable` 子类）：`transport_port_not_configured` / `transport_fetch_failed` / `transport_invalid_frame`。
- `await_child_outcome`：有界轮询（deadline + max_polls）；终态映射：completed/failed/interrupted → `closed`（closed≠dead），`closed_cause` ∈ 死亡原因集合 → `dead`，isolation=superseded → `superseded`；超时 → `outcome="unknown"` + 最后完整信封 + `reason_code="await_timeout"`；绝不返回 failed；无缓存且取帧失败抛结构化错误。

## 复算命令

```powershell
python -m pytest modules/模块17_anyaforger-system -q
python test_reports/anyaforger_full_wiring/M1/verify_m1.py
```

## 未闭合/留给下游

- M1 仅完成模块17 自身；FC2 的“真实生产调用点”需 K1a/K2/G1/G2/C1/U1 按公开入口接线后由 V1 复核（M1 不写其它模块）。
- 通道 B 隔离活测/真实运行栈验收未做（属 V1/人类活测停点）。
- 测试 helper 使用 `jsonschema.RefResolver`（DeprecationWarning，仅测试侧）。
- `state_rev`/`changed` 缓存为单份最新状态（不保留历史序列）；落后 since_rev 保守返回全字段——如下游需要完整历史增量，需在传输层扩展事件存储。
