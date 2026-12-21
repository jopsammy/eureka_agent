# `schema/module17/` 族内 CHANGELOG

> 依据 rules-3 §六：每条变更登记四要素 = 版本号 / 变更内容 / 变更原因 / 影响范围。
> 追加式：不删除历史条目。
> 执行写者 = Geass（唯一 `public/**` 写者）；冻结契约修改须走 s0601 正式流程。

## 2026-12-15 —— 模块17 canonical 状态信封首发：`state_envelope` **1.0.0（NEW）**（s0601/Geass）

> **状态：LANDED**。授权链：人类 2026-12-15 本会话直接授权（原话「直接批准，直接授权拉起Geass执行」；绑定本次单次使用，不泛化）；依据 = `test_reports/anyaforger_full_wiring/P0/contract_proposal.md` + `P0/drafts/state_envelope.1.0.0.schema.json`。执行 = **Geass** 单写 `public/**`。**拉起路径（如实登记）**：本批经人类显式授权直拉 Geass（非 `governance_submit` contract 型通道），仅本批、不泛化。
> 配套公开接口：`public/interface_stub/anyaforger_api.pyi` **1.0.0 NEW**（同批落盘；登记于根 `public/schema/CHANGELOG.md` 2026-12-15（续 2）条目）。

| 文件 | 版本 | 变更内容 | 变更原因 | 影响范围 |
|---|---|---|---|---|
| `state_envelope.schema.json` | **1.0.0 NEW** | Draft-07；`$id=urn:eureka:module17:state-envelope:1.0.0`；root = StateEnvelope，`additionalProperties:false`；字段：`state_rev/session_id/generation` + canonical 四轴 `lifecycle/liveness/suspend_kind/transport` + `terminal_resumable` 三态 + `transport_health` + `observer/coverage/progress/isolation/last_action/reason_code/terminal`（`$ref` terminal-view 1.2.0 或 null）/`closed_cause`/`detail_ref`；`definitions.state_delta` / `child_outcome`；3 条 allOf 不变量 + `x-invariants`（unknown≠dead / slow≠dead / transport-never-terminal / closed≠dead / 旧代 delta 拒收 / await 超时=unknown）；不恢复 12-12 已退役 `SessionLifecycle.abnormal` 枚举 | 模块17 从旁路桩接为生产 canonical 状态/策略层；公共契约单一真相（AGENTS §4.12）；枚举与 `session_lifecycle` 2.0.0 / `session_state_view` 1.4.0 axes 一致 | 新增契约，零存量破坏；M1 实现按此 schema；K1a/K2/G1 消费；sha256 `e4e9125d24f37d194433dd86f22b4e0cb0e71f30b369ff4e20a50321a030da95`（9538 B） |

**决策依据与排除的替代方案**：① 独立新目录 `public/schema/module17/` 承载模块17 canonical 信封（不并入 session 族），字段枚举与 `session_lifecycle` 2.0.0 / `session_state_view` 1.4.0 axes 对齐；② `terminal_resumable` 在 interrupted 下允许 `true|false|null`（null=不可判定/legacy 未回填）——否决压扁为 bool：会臆测 legacy 状态并与 `session_lifecycle` 新投影必须 bool 的分工冲突；③ 不恢复旧 `SessionLifecycle.abnormal` 枚举（`abnormal` 仅保留在 transport 轴）。

**契约测试（本批 Geass 落盘自检，55/55 PASS；`_validate_drafts.py` 全 PASS）**：文件与草案逐字节一致；JSON parse + Draft-07 meta PASS；合法 StateEnvelope（running+suspended+question）ACCEPT；非法（running+liveness=null / liveness=active+suspend_kind=task / completed+terminal_resumable=true / transport=bogus / 缺 observer）全 REJECT；terminal `$ref` terminal-view 1.2.0 经 registry 可解析；`x-invariants` 在场。证据 = 本批落盘自检（未另落 `test_reports/`）。

**回滚**：删除 `public/schema/module17/state_envelope.schema.json` + 本 CHANGELOG（含目录）并撤销根 `public/schema/CHANGELOG.md` 对应条目；不删历史条目。
