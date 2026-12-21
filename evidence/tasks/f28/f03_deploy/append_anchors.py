# -*- coding: utf-8 -*-
"""F03-DEPLOY append-only records to f28 four anchors + note + coord anchor."""
import io, os

SPEC = r"d:\eureka_agent\.trae\specs\f28-capability-fusion\spec.md"
TASKS = r"d:\eureka_agent\.trae\specs\f28-capability-fusion\tasks.md"
CHECK = r"d:\eureka_agent\.trae\specs\f28-capability-fusion\checklist.md"
TOPO = r"d:\eureka_agent\.trae\specs\f28-capability-fusion\topology.md"
NOTE = r"d:\eureka_agent\.trae\specs\f28-capability-fusion\note.md"
COORD = r"d:\eureka_agent\.trae\specs\s5-finalization\ledger\decision_reconciliation\coord_8770_deploy.md"

SPEC_ADD = """

---

## 二十一、8770 部署窗（F-03=A）· W4-M2/head 生产生效（2026-11-09，append-only）

> 执行 = F03-DEPLOY。brief = `ledger/f03_deploy_brief.md`；证据 = `test_reports/f28/f03_deploy/**`。**不签收 f28。**

- **前置实测修正（过期口径）**：8770 自 11-09 00:17 由他线「从 DOWN 拉起」后**已运行 W4-M2**（Q3 语义载荷行为可证）；「8770 仍旧码 / W4-M2 未生效」不再成立。head 增量（00:18:21）仅 **F05-D10（f24，人类 F-05=D）**。
- **账本迁移口径修正**：coord 卷「4 条旧键 tombstone」为**原始行数**；**活跃旧格式 compact 键 = 0** ⇒ `migrate()` 两跑 `[]`、账本行数不变。**DF-1 不可逆损失 = 0**。
- **本窗动作**：00:51 精确 PID 重启桥（14904→**7544**；排除 kernel 21340 / guardian 13600）→ 加载 **current head = W4-M2 + F05-D10**。
- **F40 验证 PASS**（`f03_deploy/f40_verify`，1.565s）：healthz/kernelChannel up；semantics 200/12/1.0.0/1.1.0；Q3 语义载荷齐；Q6 活跃旧键 0 + 迁移幂等；madoka eureka；多 UI SSE 3×200；lease ready/4096；4096..4115 仅 21340；kernel health 200；23333 absent；head markers 全在。**Q6 live compact = UNDECIDABLE**（常规档位 `compaction_not_exposed`，未切档）。
- **共享面**：核 4096(21340) **未重启**、前后不变；23333 前后无监听、未触碰。
- **三值**：**C3 部署面 = 8770 已服务 Q3（生产）**；**C6 部署面 = 新码已加载 + 迁移幂等（compact live 未证）**；**C2 semantics 200/12 已在 8770**；C5/C7/C8 本窗未改判。**f28 整体仍未闭合、不可签收。**
- **残余**：Q6-live（档位）、DF-2（无 pre-W4M2/pre-F05D10 原始字节基线；补救=head 字节快照 + 反向改码配方）、F05-D10 live（f24）、23333 真人 UI attach、madoka chat 503 UI（f26）。
"""

TASKS_ADD = """

---

## F03-DEPLOY · 部署窗（F-03=A，2026-11-09，append-only）

- 动作：00:51 精确 PID 重启 8770（14904→7544），加载 current head（W4-M2 + F05-D10）；核 4096(21340) 未重启；23333 未触碰。
- 新事实：W4-M2 在本窗**之前**已由他线 00:17 重启带上生产（Q3 行为可证）；本窗增量 = F05-D10（f24）。
- 账本：**活跃旧键 0**，迁移 `[]`（DF-1 实际无不可逆损失）。
- 验证：F40 PASS（`test_reports/f28/f03_deploy/f40_verify`，1.565s）；Q6 live compact = UNDECIDABLE（常规档位不暴露）。
- 三值：C3 部署面达成；C6 部署面=新码加载+迁移幂等（compact live 未证）；**f28 仍未闭合、不可签收**。
- 证据/brief：`test_reports/f28/f03_deploy/**` / `ledger/f03_deploy_brief.md`。
"""

CHECK_ADD = """

---

## F03-DEPLOY · 部署窗证据闸门（F-03=A，2026-11-09，append-only）

- [x] 静默窗（0 客户端/无 dev/无 electron/相关支线 RELEASED）—— `f03_deploy/pre_deploy/preflight.json`
- [x] 精确 PID 停止桥树、排除 kernel/guardian —— `f03_deploy/restart/restart_result.json`
- [x] 核 4096 owner 前后 21340、23333 前后 absent —— `f03_deploy/verify/verify_result.json`
- [x] F40 PASS（healthz/semantics/Q3/Q6 迁移幂等/madoka/多 UI SSE/lease/单核）—— `f03_deploy/f40_verify/**`
- [x] DF-1：活跃旧键 0、迁移 `[]`、账本不增 —— `verify_result.json.checks.q6_*`
- [x] 回滚就绪：代码文件 snapshot==head（all_code_match=True）—— `f03_deploy/rollback/rollback_readiness.json`
- [ ] Q6 live compact（8770 生产面）—— **UNDECIDABLE**（常规档位 `compaction_not_exposed`；未切档）
- [ ] DF-2 原始字节基线 —— **残余（不可得）**，补救=head 字节快照 + 反向改码配方
- [ ] F05-D10 live —— 超本叶（f24）
- **结论：部署面达成；f28 仍未闭合、不可签收（本闸门不解 C5/C7/C8）。**
"""

TOPO_ADD = """

---

## F03-DEPLOY · 部署节点（F-03=A，2026-11-09，append-only）

- 节点：`DEPLOY-8770`（执行叶，主线程内联）→ 精确 PID 重启桥 → 加载 current head → F40 复验。
- 写面隔离：仅操作桥进程（7544 及其替换 14904 的子树）；**不触** 21340/13600/23333/`public`/`current-note`/`opencode`/模块3。
- 结构不变：WP/波次/独立集不变；部署节点属收口外挂面，不新增判据。
- 回退点：R0 head 再拉（byte-exact head）；R1 F05-D10/W4-M2 反向改码（code-level）；R2 停桥止血。DF-2 残余登记。
- 状态：部署面达成；C3 生产面（Q3）成立；C6 compact live 未证（UNDECIDABLE）；f28 未闭合。
"""

NOTE_ADD = """

---

## F03-DEPLOY · 8770 部署窗（F-03=A，2026-11-09，append-only）

- **(1) 工程过程**：读四锚 + F-03 + w4m2/w5 brief + s_c3 部署包 + f36 D15 + coord → 只读基线/账本 → 发现 8770 自 00:17 已运行 W4-M2（Q3 可证）、head 增量=F05-D10、活跃旧键=0 → 静默窗确认（0 客户端）→ head 字节快照 → 00:51 精确 PID 重启（14904→7544，排除核 21340/守护 13600）→ F40 复验 PASS → 清理临时会话 → 证据 + 四锚 append。
- **(2) 交接状态**：**部署面达成**（W4-M2 生产生效；current head 已上 8770）；残余：Q6 live compact（常规档位不暴露，UNDECIDABLE）、DF-2（无原始字节基线）、F05-D10 live（f24）、23333 真人 UI/madoka chat 503 UI。**f28 仍未闭合、不可签收。**
- **(3) 最终结果**：证据 `test_reports/f28/f03_deploy/**`；brief `ledger/f03_deploy_brief.md`；核 4096(21340) 与 23333 未被波及；`public/current-note/DECISION_SHEET` 未改。
- **接续入口**：Q6 live 需指挥档窗口（f26 档位域）；DF-2 需人类决定是否投资原始基线；F05-D10 live 由 f24 承接。
"""

COORD_ADD = """

---

## 十三、执行回执（F03-DEPLOY，2026-11-09）· 只追加

- **Q-WIN**：**人类裁决 F-03=A（授权窗口重启）**；本叶于 2026-11-09 00:51 执行。
- **前置实测修正**：8770 自 11-09 00:17 由他线「从 DOWN 拉起」后**已运行 W4-M2**（Q3 语义载荷可证）；**「8770 仍旧码」口径作废**。本窗真正增量 = **F05-D10（f24，人类 F-05=D）**。
- **DF-1**：**消解为 0**——活跃旧格式 compact 键 = 0（§二.1 的「4」为原始行数，含 2 条已 invalidated + 1 条 `:session` 旧形）；`migrate()` 两跑 `[]`、账本行数不变。**本次重启无不可逆账本副作用**。
- **DF-2**：**仍为残余**（无 git/无备份/无 pre 快照，已复核）；补救 = 部署目标 head 字节快照 + F05-D10/W4-M2 反向改码配方（`test_reports/f28/f03_deploy/rollback/ROLLBACK.md`）。
- **执行**：精确 PID 停止 8770 子树 [14904→(15424,12636)]，**排除** kernel 21340 / guardian 13600；新桥 **7544**；核 4096 与 23333 前后不变。
- **验收**：F40 PASS（healthz/kernelChannel up/semantics 200-12/Q3 语义载荷/Q6 迁移幂等/madoka eureka/多 UI SSE 3×200/lease 4096/单核/23333 absent/head markers）。**Q6 live compact = UNDECIDABLE**（常规档位 `compaction_not_exposed`，未切档）。
- **各自 owner ack**：f24 F05-D10 与 f34 F02-DEEP 在 `OFFSET_REGISTRY.md` 均标 **RELEASED**；本窗实测 **0 客户端、无 dev 实例、无 electron**，构成事实静默窗。**沉默不等于同意**——如任一方对「F05-D10 随 head 上桥」有异议，可用 `rollback/ROLLBACK.md` R1 回退；请在该节追加。
- **非声明**：本回执不宣称 f28/C3/C5/C6/C7/C8 或 f24 闭合；f28 仍未闭合、不可签收。
"""

def append(path, text):
    with io.open(path, "a", encoding="utf-8") as f:
        f.write(text)
    print("appended", path, len(text), "chars")

append(SPEC, SPEC_ADD)
append(TASKS, TASKS_ADD)
append(CHECK, CHECK_ADD)
append(TOPO, TOPO_ADD)
append(NOTE, NOTE_ADD)
append(COORD, COORD_ADD)
print("done")
