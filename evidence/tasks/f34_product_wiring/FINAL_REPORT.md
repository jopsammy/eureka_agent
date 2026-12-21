# F34 产品接线 · 最终报告（2026-12-03）

> 任务：`f34-product-wiring`；人类 2026-12-02 指令「全面接线、端到端落地、全面测试，直至可宣称产品接线落地」。
> 四锚：`.trae/specs/f34-product-wiring/{spec,topology,tasks,checklist,note}.md`；设计勘察：`DESIGN_RECON.md`；审计：`test_reports/f34_audit_20261202/F34_ANTI_STALL_AUDIT.md`。
> 角色：主线程 G2 收口；独立验证 = G6（≠实现者）；全程逐节点召回 G0-zero-mask-meta-discipline-ritual（Zero/lelouch）。

## 0. 一句话结论

**F34 产品接线已落地并可独立验证：守卫宿主/生命周期、prokaryon 适配、命令进程树、时间墙 grant、exemption 契约与 consumer、守卫重启、双通道证据均到位；默认 300s bash 墙长测 PASS（10 分钟静默命令 ~307s 被掐断，JobObject 树杀，orphan 0）。**
**默认 15min 守卫窗口长测已 PASS（受控 provider 边界）**：守卫 900.7s 仲裁、`terminal=interrupted`、`cancelReason.source=arbiter`、`job_object` 树杀、orphan 0；证据 `G6_final/long_wall_311_fake/`。真实模型对 1200s 静默命令仍拒跑（模型策略），故 15min 长测不验证真实模型行为。因此：**可宣称「产品接线落地（核心 + 默认 300s 墙 + 15min 守卫窗受控验证 + 审批通道 503 修复）」**；受控 provider 边界与真实模型行为另记残余。

## 1. 已落地（代码 + 证据）

| 面 | 内容 | 证据 |
|---|---|---|
| WP-A 守卫宿主/生命周期 | `f34_eureka_guard_standalone.py`（supervisor + `--watch` + 跨进程锁 + 精确 stop）；`start_dev.ensure_hang_guard`（ensure-only，默认 on，`--require-f34-guard` fail-loud）；full 隔离路径键 | `tests/test_f34_eureka_guard_standalone.py` 90P/1S；G6 C1 PASS；`runs/w3_guard_20261202_230358/` |
| WP-B prokaryon 适配 | inventory `{sessions}`/`session_id`；parentID 建树；permission/question 缺失空集；messages 适配；V2 terminate（`requester={kind:system,actor_id:f34e}` + `session_id`）+ 202→poll idle；SSE 200 即 ready、帧静默不盲、断连才盲；cancelReason 合成 | `test_f34_prokaryon_adapter.py` 21P；`test_f34_stream_ready_semantics.py` 7P；G6 C2 PASS；`runs/w3_e2e3_20261202_230331/` |
| WP-C 命令进程树 | Windows JobObject 主 + `taskkill /T` 兜底；halt 返回 ~21ms（<500ms join）；树 PID 以 spawn 时创建时间锁定；`bash_kills.jsonl` 审计 | `test_bash_process_tree.py` 26P；G6 C3 PASS；`long_wall_304/bash_wall/evidence/bash_wall.json` |
| WP-D 时间墙特批 | `time_wall_grant.py`（单次+命令指纹+TTL+续租+跨进程锁+审计）；`governance_submit(exemption)` tool/consumer/madoka；public schema 2.2.0 已 Geass 落盘；503 → 200 awaiting_human | `test_time_wall_grant.py` 10P；`test_u0_governance_exemption.py` 9P；`G6_final/long_wall_305/exemption_regress_console.log` |
| WP-E 活动语义 | `part.text.delta`/`part.reasoning.delta`/`tool.call`/`tool.result` 计活动；`: hb`/`session.status` 不计；E1 语义卡死不判（7200s 核墙兜底，accepted residual） | 同 WP-B 测试 |
| 核 `/session/status` | 改为权威 `service.state(sid)`（busy 正确传播），修复守卫「no eligible candidate」 | `session/test_w3_session_status.py` 6P；G6 C2 PASS |
| 双通道 | 通道 A 514P/3S/0F；通道 B `f34_hang_guard_live` hard：e2e PASS / guard_restart PASS / grant PASS；红先证齐 | `G6_final/FINAL_VERDICT.md`；`redgreen/**` |

## 2. 长墙实机

| 长测 | 结果 | 关键实测 |
|---|---|---|
| A 默认 300s bash 墙（600s 静默命令） | **PASS** | elapsed 307.3s；`bash_timeout`；`kill_method=job_object`；`tree_kill=true`；PIDs [16348,23556,36600] 全 GONE；orphans=[]；守卫未仲裁（300<900） |
| B 默认 15min 守卫窗（1200s 命令 + bash grant 1200s） | **PASS（受控 provider 边界）** | G6-L8：`effective_sse_read_timeout=45s`、`readyFrontierMs` 全程未重置、`reconnects=0`；DUT 实跑 1200s；`silenceMs=900702`；`terminal=interrupted`；`cancelReason.source=arbiter`；`terminate confirmed=true`；`job_object` 树杀、`orphan_count=0`、PIDs 全 gone；证据 `G6_final/long_wall_311_fake/` |

## 3. 契约 / 治理

- `public/config_template/governance_submission.schema.json` 2.1.0→2.2.0 已由 Geass 落盘，sha256 `FED12DD3FFC3141BF9FCCEC7005DFFD7242979010DA3D777B10F49433145BB17`；Draft-07/正反样例 20/20 PASS。
- `governance_submit(exemption)` 隔离栈回归：HTTP **200 + awaiting_human**（不再 503）；ledger `accepted + question_asked`。
- 治理事务 `f34-time-wall-exemption-20261202` 工具层仍显示 `awaiting_human`（人类已在对话中批准并落盘；卡片 UI 未点）。属工具台账口径残余，不是产品失败。

## 4. 残余（显式登记，不伪填）

1. **15min 默认守卫窗长测 = PASS（受控 provider 边界）**；真实模型对 1200s 仍拒跑（模型策略），该长测不验证真实模型行为。受控 provider 接线（SSE fake）与 fixture contract 仅 test 域，未改产品契约。
2. **E1 语义卡死不判**：持续 delta 但无实际进展；仅 7200s 核墙兜底。
3. **治理事务 awaiting_human**：人类已批准，Geass 已落盘；工具事务未回写，卡片 UI 未点。
4. **`orphan_count="unknown"`**：additive 类型；外部消费方若硬断言 int 需适配。
5. **probe 长臂提示词/跨跑污染**：G6-L2/L3 的 DUT 拒跑与陈旧 PID 误拉；装置侧残留，不是产品红。
6. **共享孤儿守卫**：2026-12-02 23:14 前后出现/消失的 shared f34 guard（34288/21796）非本任务启动，未触碰；待对应支线归因。

## 5. 红线 / 清理

- 共享核 23336(pid 25248) / 共享桥 8770(pid 26840) owner 全程未变；人类 Cherry 23333、baseline 9333 未触碰。
- 隔离 offset 301/302/303/304/305 均已 IN USE→RELEASED；端口全 FREE；无 sleep(600/1200) 残留。
- public/ 仅 Geass 落盘 2 个文件（schema + CHANGELOG）；其余未动。
- V=0：各 WP 改前快照 + SHA256SUMS 已落 `test_reports/f34_product_wiring/snapshots/`。

## 6. 最终判断

**可宣称：F34 产品接线已落地（核心链路 + 默认 300s 墙 + 15min 守卫窗受控验证 + 审批通道 503 修复 + 双通道 + 守卫重启）。**
**边界：15min 守卫窗为受控 provider 验证（fake SSE，非真实模型）；真实模型对 1200s 静默命令拒跑属模型策略，不是守卫缺陷。**
