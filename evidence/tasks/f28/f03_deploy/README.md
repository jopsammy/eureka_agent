# F03-DEPLOY · 共享桥 8770 W4-M2/head 部署窗 · 证据索引

> 组织：F03-DEPLOY（人类裁决 **F-03 = A**，2026-11-09 窗口）。
> 约束遵守：**未碰 23333**（当前本就无监听）；**未重启共享核 4096**（owner 全程 21340）；只按授权窗口重启桥 8770；**未改 `public/` / `current-note.md` / 用户 `DECISION_SHEET.md` / `opencode/`**。
> 非声明：本包**不宣称** f28 / C3 / C5 / C6 / C7 / C8 或 f24 闭合；不宣称任何超出已取证范围的产品 PASS。

---

## 零、首屏结论

| 项 | 结论 |
|---|---|
| **W4-M2 是否已生产生效** | **是（部署窗口前即已生效）**：8770 进程 14904（00:17:07 由他线从 DOWN 拉起）运行的就是 W4-M2 head（11-08 06:55 版）；**Q3 语义载荷行为证据**：`revert` 返回 `{code,category,retryable,message,capability,status,internal}`（旧码为无 category/retryable 的通用形）。 |
| **本次窗口动作** | 00:51 受控重启 8770 → 新进程 **7544**，加载 **current head = W4-M2 + F05-D10**（后者为人类 **F-05=D** 授权变更，f24 已 RELEASED、其 brief 自记「生产侧同步发布未 live 生效」）。 |
| **共享核 4096** | **未重启**：owner 21340 前后不变；`/api/health` 200；租约 `state=ready/actualPort=4096`。 |
| **23333** | **前后均无监听**（人类 Cherry 未启动，未触碰）。 |
| **F40 验证** | **PASS**（`f40_verify/`，wall 1.565s；19 项核心检查全 PASS；Q6-live 1 项 UNDECIDABLE，见 §四）。 |
| **DF-1（4 条旧键 tombstone）** | **已消解为 0**：活跃旧格式 compact 键 = **0**（coord 卷的「4」是原始行数，含 2 条已 `invalidated`）；迁移 `migrate()` 两跑均 `[]`、账本行数不变。**无不逆数据损失**。 |
| **DF-2（无 pre-W4M2 字节基线）** | **仍为残余（未消除）**：无 git、无备份、无 pre 快照（已核实）。补救 = 部署目标 head 字节快照（R0）+ F05-D10/W4-M2 反向改码配方（R1）。**未伪造「重建字节基线」。** |
| **f28 整体** | **仍未闭合、不可签收**（本包只解部署面）。 |

---

## 一、进程 / 端口事实（部署前 → 部署后）

| 对象 | 部署前（pre_deploy/preflight.json） | 部署后（verify/verify_result.json） |
|---|---|---|
| 8770 桥 | PID **14904**（python, 00:17:07） | PID **7544**（python, 00:51:26） |
| 4096 核 | PID **21340**（opencode, 00:17:11），guardian 13600 | **21340 / 13600 不变** |
| 23333 | 无监听 | 无监听 |
| 8770 已建立客户端 | **0** | （验证期 3 SSE attach 短暂占用，已释放） |
| 空闲内存 | 17140MB | 17197MB |

- **桥子树精确停止**：14904 的子进程 `[15424(b7_worker), 12636]` 与 14904 本身；**显式排除** kernel(21340)/guardian(13600)；未按名、未 `taskkill /T` 于核。
- 新桥启动：`PYTHONPATH=d:\eureka_agent\modules`，`EUREKA_SPECTRUM_OFFSET=0`，detached，`python -m 模块0_核适配层.u0_http_bridge`。

---

## 二、验证（F40 唯一入口）

命令（唯一入口）：

```
python test_reports/_harness/test_entry_adapter.py \
  --script test_reports/f28/f03_deploy/verify_deploy.py \
  --case-id verify_deploy --case-timeout-s 120 --whole-timeout-s 120 \
  --evidence-dir test_reports/f28/f03_deploy/f40_verify
```

结果：`counts={'PASS':1,...}`，`wall_actual=1.565s`，`exit 0`。逐项见 `verify/verify_result.json`：

| # | 检查 | 结果 |
|---|---|---|
| 1 | `healthz_200` | PASS |
| 2 | `kernelChannel_up` | PASS（首访前为 `unknown`，一次路由读后 `up`——见 §五 器械说明） |
| 3 | `bridge_pid_matches_listener`（8770 owner == healthz.pid == 7544） | PASS |
| 4 | `semantics_200_12` | PASS（count=12） |
| 5 | `semantics_versions`（schema 1.0.0 / semantic 1.1.0） | PASS |
| 6 | `q3_semantic_payload` | PASS（`code/category/retryable/message/internal` 齐） |
| 7 | `q3_not_503_madoka_gate_pass` | PASS（eureka 态不 503） |
| 8 | `q6_active_legacy_zero` | PASS（active_legacy=0） |
| 9 | `q6_migration_idempotent` | PASS（mig1=[] / mig2=[]） |
| 10 | `q6_no_ledger_growth`（迁移步） | PASS（50→50） |
| 11 | `q6_live_v2_key` | **UNDECIDABLE**（见 §四；非产品红） |
| 12 | `madoka_eureka` | PASS（enabled=true / phase=eureka / rev 12） |
| 13 | `multi_ui_sse_3` | PASS（3×HTTP 200；accepted 99→103） |
| 14 | `lease_ready_4096` | PASS（state=ready/actualPort=4096/guardPid=13600/pid=21340） |
| 15 | `bridge_uses_lease_baseurl` | PASS（healthz kernelBaseUrl == lease） |
| 16 | `single_kernel_listener_4096` | PASS（4096..4115 仅 4096=21340） |
| 17 | `kernel_health_200` | PASS |
| 18 | `23333_absent` | PASS |
| 19 | `head_markers` | PASS（W4-M2 4 标记 + F05-D10 2 标记全在） |

---

## 三、鲁棒性（多 UI / 多桥 / 隔离核 / 自适应）——「不是简单拉闸换电路」

人类关切已核：

1. **单一发现源（f36 D15 租约）在部署后仍成立**：桥 `kernelBaseUrl` 取自租约（`kernel_instance.json`，`state=ready`、`actualPort=4096`），**不硬编码、不扫描**；守护 `guardPid=13600` 为租约唯一写方，桥为只读消费方。重启桥**未**触发核迁移/换口。
2. **多 UI attach**：3 条并发 SSE（`GET /api/event`）均 HTTP 200，`bridgeCounters.accepted` 递增；桥容量参数（worker 24 / SSE 池 48 / backlog 128）不变。人类 Cherry 23333 当前未启动，故未做真人 UI attach；以并发 SSE 覆盖「多客户端同时挂接」。
3. **多桥 / 隔离核**：全机共享核仅 1 个（4096=21340，区间 4096..4115 无第二核）；SI 深隔离核（base+20000，如 24096）与私有桥（28770/28778）与本次共享 8770 互不影响；本次只重启共享桥，未触碰任何隔离核/私有桥。
4. **自适应说明**：`kernelChannel` 语义为「有核路由后才有 up/down」（首访前 `unknown`），故**就绪判据不能只看 healthz 字段**——本包以「一次真实路由读 + 字段复检」为准（见 §五）。这是对部署脚本就绪门的一次口径修正。

---

## 四、Q6 live compact = UNDECIDABLE（如实登记，非产品红）

- 探针创建临时会话 `ses_e43eb9e2cffe24UwQ2Gigqd54O`（200）→ `POST /summarize {}` → **403 `compaction_not_exposed`**（"madoka 关闭或档位 常规 不暴露"）。
- 原因：当前档位（常规）不暴露自压缩；暴露门控属 **f26/档位**（非 f28 部署面），**未擅自切换档位/未碰 f26 madoka 写面**。
- 结论：W4-M2 **Q6 代码已加载**（`content-v2`/`migrate_legacy_compact_keys` 标记 + 迁移幂等 PASS + lease 不变），但 **Q6「同边界回放/编辑 part 改键」的 8770 生产 live 未在本窗取证** → 该子项 `UNDECIDABLE`。W5 已在私有桥 28778（指挥档）证过 Q6 live；生产面复证可另开指挥档窗口。
- 临时会话已删除（核侧 404），账本因 delete 追加 2 行（`cap.session.delete` + tombstone，正常语义），非迁移。

---

## 五、器械说明：`restart/restart_result.json` 的 `verdict=FAIL` 是**就绪判据过严（D-T1）**，非产品红

- 重启脚本把就绪判据写成「45s 内 `kernelChannel=="up"`」；但 `kernelChannel` 在**首次核路由前恒为 `unknown`**（`u0_kernel_adapter.KERNEL_CHANNEL_STATE` 初始 `unknown`），设计如此。
- 事实：新桥 **7544 正常起来**（healthz 200、semantics 200、kernelBaseUrl=4096），一次 `GET /api/session/status` 后 `kernelChannel=up`；F40 复验全 PASS。
- 处置：**登记为器械口径缺陷（判据过严），不改产品**；权威结论以 `f40_verify/` + `verify/verify_result.json` 为准。

---

## 六、DF-1 / DF-2 处置

- **DF-1（不可逆账本）**：coord 卷「4 条旧键」为原始行数口径；**活跃旧格式 compact 键 = 0**（2 条已 `invalidated`，另有 1 条 `:session` 旧形非迁移目标）。迁移 `migrate()` 两跑 `[]`、账本行数不变 → **本次重启无不可逆账本副作用**。见 `verify_result.json.checks.q6_*` 与 `pre_deploy/preflight.json.ledger_diag`。
- **DF-2（无 pre-W4M2 字节基线）**：**核实不可消除**——仓库无 commit、文件未跟踪、无 `.bak/.orig/pre` 快照、11-04 快照为 pre-I4/F3A（隔离不出 W4-M2 段）。补救见 `rollback/ROLLBACK.md`：部署目标 head 字节快照（`pre_deploy/snapshot/`）+ F05-D10/W4-M2 反向改码配方。**不伪造重建基线。**

---

## 七、文件清单

- `preflight_capture.py` / `pre_deploy/preflight.json` / `pre_deploy/snapshot/*`（部署目标字节快照 + sha256）
- `ledger_diag.py`（活跃旧键判定）
- `restart_bridge.py` / `restart/restart_result.json` / `restart/bridge_stdout.log` / `restart/bridge_stderr.log` / `restart/README.md`
- `verify_deploy.py` / `verify/verify_result.json` / `f40_verify/**`（F40 证据：result/time_wall/preflight/cmd/stdout/stderr/progress/resources/orphans）
- `rollback/ROLLBACK.md` / `rollback/rollback_readiness.json`

## 八、三段交接

- (1) **工程过程**：读四锚 + PRE_LIVE_DESIGN_FORKS F-03 + w4m2/w5 brief + s_c3 部署包 + f36 D15 + coord 卷 → 只读实测（发现 W4-M2 已 live、head 增量=F05-D10）→ 静默窗确认（0 客户端）→ 部署前字节快照 + 账本活跃键判定（0 旧键）→ 按 PID 精确重启桥（排除核/守护）→ F40 复验 → 清理临时会话 → 证据落盘。
- (2) **交接状态**：**部署面已达成（W4-M2 生产生效；head 已上桥）；Q6-live 与 DF-2 为显式残余；f28 未闭合。**
- (3) **最终结果**：见 §零/§二；共享核与 23333 未被波及；`public/current-note/DECISION_SHEET` 未改。

## 九、wall

| 项 | 值 |
|---|---|
| 重启停旧→新就绪 | 秒级（就绪读回闭环，非固定等待） |
| F40 验证 case | **1.565s**（≤120s；无 STALL/TIMEOUT/超墙） |
| 全部探针 | 单次 ≤5min；无无界循环；无跨线 kill |
