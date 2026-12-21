# F03-DEPLOY · 8770 部署窗（F-03=A）· 部署 brief（2026-11-09）

> **角色**：F03-DEPLOY（共享桥 8770 部署窗执行叶）。
> **人类裁决**：**F-03 = A**（授权 8770 部署窗口重启）；附加要求「充分考虑多 UI/多桥/隔离核等整体鲁棒性自适应设计是否跟上，不是简单拉闸换电路」。
> **硬约束**：不碰 23333；不重启共享核 4096；只按授权窗口部署桥 8770；不改 `public/` / `current-note.md` / 用户 `DECISION_SHEET.md`。
> **四锚已读**：`spec.md` / `topology.md` / `tasks.md` / `checklist.md`（`.trae/specs/f28-capability-fusion/`）+ `note.md`；另读 `PRE_LIVE_DESIGN_FORKS.md F-03`、`ledger/{w4m2_impl_brief,w5_live_brief,s_c3_package}.md`、`s5-finalization/ledger/decision_reconciliation/coord_8770_deploy.md`、`f36/ledger/D15_canonical_lease_ports.md`、桥源码区段、账本。
> **非声明**：本 brief **不宣称** f28 / C3 / C5 / C6 / C7 / C8 闭合，不宣称 f24 F05-D10 闭合；不宣称任何超出取证范围的产品 PASS。f28 整体**仍未闭合、不可签收**。

---

## 〇、首屏结论（逐项）

| 项 | 结论 | 证据 |
|---|---|---|
| **W4-M2 是否已生产生效** | **是（本窗之前即已生效）**：窗口前 8770=14904（00:17:07 由他线从 DOWN 拉起）已在 W4-M2 head 上运行；`revert` 返回新语义载荷（`code/category/retryable/message/capability/status/internal`）。 | `test_reports/f28/f03_deploy/pre_deploy/preflight.json` §q3；对照 W5 brief 旧码无 category/retryable |
| **本窗实际动作** | 00:51 受控重启 8770（精确 PID 树）→ 新进程 **7544**，加载 **current head = W4-M2 + F05-D10**。 | `restart/restart_result.json`、`restart/README.md` |
| **head 增量的归属** | 仅 **F05-D10（f24，人类 F-05=D）**：`u0_http_bridge.py` 加 `bus_publish_sync_fn` 接线、`u0_governance_consumer.py` 加同步发布。f24 已 RELEASED；其 brief 自记「生产侧同步发布未 live 生效」。 | head markers PASS；F05-D10 brief |
| **共享核 4096** | **未重启**：21340/guardian 13600 前后不变；`/api/health` 200；lease ready/4096。 | verify_result |
| **23333** | 前后均无监听（未触碰）。 | verify_result |
| **F40 验证** | **PASS**（19 核心项全过；1 项 Q6-live UNDECIDABLE）。 | `f40_verify/`、`verify/verify_result.json` |
| **DF-1** | **消解为 0**：活跃旧 compact 键 **0**；迁移两跑 `[]`；账本行数不变。**无不可逆数据损失**。 | verify_result.q6_* |
| **DF-2** | **残余（未消除）**：无 git/无备份/无 pre 快照。补救 = head 字节快照（R0）+ 反向改码配方（R1）。**不伪造重建基线。** | `rollback/ROLLBACK.md` |
| **f28 整体** | **未闭合、不可签收**（本 brief 只解部署面）。 | — |

---

## 一、部署前基线（只读，`pre_deploy/preflight.json`）

- **端口 owner**：8770=**14904**（python，00:17:07）；4096=**21340**（opencode，00:17:11，guardian 13600）；23333=**无监听**。
- **8770 已建立客户端 = 0**；无 dev-range 监听（5173+/9333+/23333+）；无 electron → **静默窗成立**。
- **健康/语义**：`/healthz` 200、kernelChannel up；`/api/capability/semantics` 200/12（schema 1.0.0 / semantic 1.1.0）。
- **Q3 行为**：`POST /api/session/<nonexistent>/revert {}` → 400，载荷含 `code/category/retryable/message/capability/status/internal` ⇒ **W4-M2 Q3 已在 14904 生效**（关键新事实，推翻「8770 仍旧码」的过期口径）。
- **账本**：`data/capability_ledger.jsonl` 原始 50 行；**活跃 compact 键 1 条且为 `:session` 旧形（非迁移目标）**；**活跃旧格式 `content-<n>-<hash>` compact = 0** ⇒ **预期迁移 tombstone = 0**。
- **源码 head**：`u0_http_bridge.py` mtime **2026-11-09 00:18:21**、289841B、sha256 `CC3422B4…A7DCF71`；`u0_governance_consumer.py` mtime 00:18:19（F05-D10）。运行进程 start 00:17:07 **早于**二者 ⇒ 运行态 = W4-M2、**不含 F05-D10**。
- **资源**：avail 17140MB（≥6144）。**git**：无 commit、模块0 整树 `??` 未跟踪。

### 1.1 前置结论修正（重要口径）
- coord 卷「8770 仍旧码 / W4-M2 未生效 / 4 条旧键 tombstone」三处均**已过期**：
  1. 00:17 他线「从 DOWN 拉起」时已把 **W4-M2 带上生产**（Q3 可证）；
  2. 「4 条旧键」是**原始行数**，其中 2 条已 `invalidated`、1 条为 `:session` 旧形 ⇒ **迁移实际 tombstone = 0**；
  3. 因此本窗**真正增量 = F05-D10（f24）**，不是 W4-M2。
- 本 brief 以实测为准，不沿用过期口径。

---

## 二、部署动作（`restart/`）

1. **静默窗确认**：0 客户端、无 dev 实例、无 electron、f24/f34 支线在 OFFSET_REGISTRY 标 RELEASED。
2. **精确停止旧桥**：枚举 14904 子进程 `[15424(b7_worker),12636]` + 14904 本身，逐个精确 kill；**排除 kernel 21340 / guardian 13600**；未按名、未对核 `/T`。
3. **端口释放**：8770 free（≤15s 有界读回）。
4. **启动新桥**：`PYTHONPATH=d:\eureka_agent\modules`、`EUREKA_SPECTRUM_OFFSET=0`、detached、`python -m 模块0_核适配层.u0_http_bridge` → PID **7544**；b7_worker 22824。
5. **核未受影响**：停止后与启动后 4096 owner 均 21340，guardian 13600 存活。
- 就绪门槛说明：脚本的 `kernelChannel=="up"` 判据过严（首访前恒 `unknown`），故 `restart_result.json.verdict=FAIL` 是**器械口径缺陷（D-T1）**，非产品红；权威结论以 F40 复验为准（见 §三、`restart/README.md`）。

---

## 三、验证（F40 唯一入口：`f40_verify/`，wall 1.565s，exit 0）

`verify/verify_result.json` 逐项（核心 19 项）：

- healthz 200 / **kernelChannel=up**（一次路由读后）/ 8770 owner == healthz.pid(7544)；
- semantics 200/12/1.0.0/1.1.0；
- **Q3**：语义载荷四字段齐（`code/category/retryable/message/internal`），且非 503（madoka eureka 通过）；
- **Q6**：活跃旧键 0；`migrate()` 两跑 `[]`；账本行数不变；
- **madoka**：enabled=true / phase=eureka / rev 12；eureka 态能力不被门控拒；
- **多 UI**：3 条并发 SSE `/api/event` 全 200，`accepted` 99→103；
- **租约路由**：lease ready/actualPort=4096/guardPid=13600/pid=21340；bridge kernelBaseUrl == lease；4096..4115 仅 4096=21340；kernel `/api/health` 200；
- **23333 absent**；
- **head markers**：W4-M2（Q3/Q6-v2/migrate/madoka）×4 + F05-D10（sync publish wire/impl）×2 全在。

**Q6-live compact = UNDECIDABLE（如实登记）**：临时会话 `POST /summarize {}` → **403 `compaction_not_exposed`**（常规档位不暴露自压缩）。该暴露门控属 f26/档位，**未擅自切换**、未碰 f26 madoka 写面。故 W4-M2 Q6 代码已加载（标记 + 迁移幂等）但「同边界回放/编辑 part 改键」的 8770 生产 live 未在本窗取证（W5 已在私有桥 28778 指挥档证过）。临时会话已删（核 404），账本 +2 行为正常 `session.delete` 语义，非迁移。

---

## 四、鲁棒性（多 UI / 多桥 / 隔离核 / 自适应）——回应「不是简单拉闸换电路」

1. **单一发现源（f36 D15）成立**：桥 `kernelBaseUrl` 读租约，不扫描、不硬编码；守护为租约唯一写方，桥只读消费。重启桥**未**触发核迁移/换口，`fallback.used=false`。
2. **多 UI attach**：并发 SSE 3 连全 200；容量参数（worker24/SSE48/backlog128）不变。人类 Cherry 23333 本窗未启动，未做真人 UI attach，以并发 SSE 覆盖「多客户端挂接」。
3. **多桥 / 隔离核**：全机共享核仅 1（4096=21340；区间无第二核）；SI 深隔离核（base+20000）与私有桥（28770/28778）不受影响；本窗只重启共享桥。
4. **自适应判据修正**：确认 `kernelChannel` 语义为「有路由才有 up」——部署就绪门必须「真实路由读 + 字段复检」，不能只看初始字段。此为本窗对部署脚本就绪门的口径修正（器械层，不改产品）。

---

## 五、回滚（`rollback/ROLLBACK.md` + `rollback_readiness.json`）

- **R0**：head 再拉（首选）。`rollback_readiness.json` 证明**全部代码文件 snapshot == current head（all_code_match=True）**；`capability_ledger.jsonl` / `kernel_instance.json` 为运行时可变文件，漂移属正常、不参与代码回滚。
- **R1**：按 F05-D10 → W4-M2 反向改码（具体文件/区段见 ROLLBACK），重测后 R0 重启。**代码级回退，非字节恢复**。
- **R2**：仅停桥止血（核不动）。
- **不可逆点**：本窗账本迁移 tombstone=0 ⇒ **无不可逆账本副作用**；唯一残余为 DF-2（无原始字节基线）。

---

## 六、残余 / 闸门（显式三值）

| # | 项 | 三值 | 归属 |
|---|---|---|---|
| R1 | Q6 live compact（8770 生产面同边界回放/part 改键） | **UNDECIDABLE（档位不暴露）** | 需指挥档窗口（f26 档位域） |
| R2 | DF-2 pre-W4M2/pre-F05D10 原始字节基线 | **残余（不可得）** | 人类/后续批 |
| R3 | F05-D10 生产侧 sync publish 的 live 行为验证 | **未验证（超本叶；仅静态+启动无回归）** | f24 F05-D10 / 其 live 窗 |
| R4 | 人类 Cherry 23333 真人 UI attach | **未执行（23333 未启动，未触碰）** | 人类活测 |
| R5 | madoka chat 态 503 的 UI 呈现 live | **未验证（未切 chat，避免碰 f26 状态）** | f26/后续 |

**不改判**：C3 部署面 = 8770 已服务 Q3 语义（生产）；C6 部署面 = 新码已加载 + 迁移幂等已证、compact live 未证；C2 semantics 200/12 已在 8770；f28 整体仍**未闭合、不可签收**。

---

## 七、改文件清单（本叶）

- **新增**：`test_reports/f28/f03_deploy/{preflight_capture.py,ledger_diag.py,restart_bridge.py,verify_deploy.py,README.md}`、`pre_deploy/**`、`restart/**`、`verify/**`、`f40_verify/**`、`rollback/**`、本 brief。
- **append-only**：`spec.md` / `tasks.md` / `checklist.md` / `topology.md` / `note.md`（f28 四锚 + note，见 §八）；`coord_8770_deploy.md` §十二（协同回执）。
- **未改**：`public/**`、`current-note.md`、`DECISION_SHEET.md`、`opencode/**`、f26 madoka 写面、`modules/模块3`、cherry 源码、共享核 4096、23333。

---

## 八、三段交接

- **(1) 工程过程**：读四锚 + F-03 + 三 brief + s_c3 部署包 + f36 D15 + coord → 只读基线与账本活跃键判定（发现 W4-M2 已 live、head 增量=F05-D10、预期 tombstone=0）→ 静默窗确认 → head 字节快照 → 精确 PID 重启桥（排除核/守护）→ F40 复验 → 清理临时会话 → 证据 + 四锚 append。
- **(2) 交接状态**：**部署面已达成**（W4-M2 生产生效；current head 已上 8770）；Q6-live / DF-2 / F05-D10-live 为显式残余；**f28 未闭合、不可签收**。
- **(3) 最终结果**：见 §〇/§三；核 4096 与 23333 未被波及；`public/current-note/DECISION_SHEET` 未改。

## 九、wall

- F40 验证 case **1.565s**（≤120s；无 STALL/TIMEOUT/超墙）；重启为秒级读回闭环（非固定等待）；全部探针单次 ≤5min；无无界循环；无按名/跨线 kill。
