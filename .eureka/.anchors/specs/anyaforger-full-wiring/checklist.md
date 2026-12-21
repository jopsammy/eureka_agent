# anyaforger-full-wiring · 证据面（checklist.md）

```anchor-header
{
  "schema": "anchor-header/v1",
  "scope": "anyaforger-full-wiring",
  "claims": [
    {
      "id": "anyaforger-full-wiring.doc.checklist",
      "subject": {
        "kind": "document",
        "id": ".eureka/.anchors/specs/anyaforger-full-wiring/checklist.md"
      },
      "claim_type": "closure",
      "asserted_status": "已闭合",
      "asserted_by": {
        "kind": "agent",
        "actor": "Homura"
      },
      "asserted_at": "2026-12-19T17:51:28+08:00",
      "generation": 3,
      "supersedes": "anyaforger-full-wiring.doc.checklist",
      "status": "closed",
      "body_hash": "sha256:d3a098e4e6d9351c70196aa33d5134f20ff5a277704a15afc3d275ad4b47fbf6",
      "evidence": [
        {
          "kind": "file",
          "ref": ".eureka/specs/_draft-archive/anyaforger-full-wiring/checklist.md",
          "hash": "sha256:d3a098e4e6d9351c70196aa33d5134f20ff5a277704a15afc3d275ad4b47fbf6"
        }
      ],
      "authority": {
        "kind": "human",
        "actor": "human",
        "decided_at": "2026-12-19T17:51:28+08:00"
      },
      "valid_until": {
        "dependency": "sha256:d3a098e4e6d9351c70196aa33d5134f20ff5a277704a15afc3d275ad4b47fbf6"
      },
      "provenance": "declared"
    }
  ]
}
```
## 一、闭合判据 → 工作包 → 独立证据映射（双向覆盖）

| 判据 | 承载工作包 | 独立证据（可复算） | 复算命令/方式 |
|---|---|---|---|
| FC1 | P0 | public schema 新版本 + CHANGELOG（`public/schema/CHANGELOG.md` + session/terminal 域）+ Geass/s0601 记录 + validate_contract 测试输出 + cherry-write-surface 追加行 | 读 schema/CHANGELOG；`python -m pytest` 对应 schema 契约测试（如 `modules/模块i_EurekaProkaryon/session/test_mod17_leaf4_schema_contract.py` + 新 module17 契约测试）；核对 Geass 事务与 surface 表 |
| FC2 | M1, K1a, K2, G1 | 模块17 包文件 + 生产调用点 grep/file:line + 集成测试输出（无 `NotImplementedError` 生产桩） | `python -m pytest modules/模块17_anyaforger-system`（新包测试目录）；`grep "NotImplementedError" modules/模块17_anyaforger-system/*.py`（生产文件 0 命中）；按约定公开标识/类型 grep（`AnyAForgerProvider`、`create_provider`、公开 envelope/transport 映射符号）`modules/模块0_核适配层/{u0_kernel_adapter,u0_http_bridge,comm_health}.py` 与 `modules/模块i_EurekaProkaryon/session/{execution,builtin_tools}.py` 有生产命中 + file:line 断言；V1 记录实际 grep 输出 |
| FC3 | K1a, K1b, K2 | pytest 输出 + `/state` vs `/session/status` 对拍记录 + 红先证记录 + 读面无 reclaim 测试 | `python -m pytest modules/模块i_EurekaProkaryon/session/test_mod17_*.py modules/模块i_EurekaProkaryon/readmodel/test_mod17_*.py modules/模块i_EurekaProkaryon/session/test_redteam_20261215_*.py`（隔离 DB）；隔离实例 HTTP 对拍（由 V1 记录） |
| FC4 | K2, G2, C1, U1 | 执行器逐项处置表（含辅助 HSG/CUI、BridgeProcessManager、blackbox 仅观察）+ 对抗测试输出 + grep 旧 terminate/health-miss kill 路径不可达证据 | `python -m pytest tests/test_bridge_guardian.py tests/test_bridge_guardian_owned_hung.py modules/模块0_核适配层/test_bridge_guardian_config.py modules/模块0_核适配层/test_f34*.py modules/模块0_核适配层/test_u0_kernel_guardian*.py modules/模块0_核适配层/test_u0_aux_guardian*.py`；`python -m pytest modules/模块i_EurekaProkaryon/session/test_anyaforger_lease_stall_robustness.py`；`pnpm vitest run <cherry 目标>`（经适配器） |
| FC5 | G1 | pytest 输出 + healthz 响应/comm 通道对拍 + schema pin 检查 | `python -m pytest modules/模块0_核适配层/test_u0_compat_state_axes_passthrough.py modules/模块0_核适配层/test_healthz_channel_truth.py modules/模块0_核适配层/test_comm_health*.py`；隔离实例 `/healthz` 读面（V1） |
| FC6 | C1 | vitest/node 输出 + 红先证记录 + 独立复跑 | `pnpm vitest run src/main/services/agents/services/__tests__/EurekaAgentService.*`（经适配器/隔离） |
| FC7 | U1 | vitest/tsc 输出 + 映射表/组件测试 | `pnpm vitest run src/renderer/src/pages/agents/hooks/__tests__/useSessionStatusView*` + 模块12/10 vitest + `tsc --noEmit` |
| FC8 | P0, M1, K1a, K1b, K2, G1, G2, C1, U1, D1 | `audit_reconciliation.md` 逐项表（`O1–O8`、`S1–S11`、`B-C1..B-C13`、`C-C1..C-C10` 消歧全集 + D 报告 §⑤ 潜在冲突表全部条目）+ 文档 superseded 指针 + 变更档 | 对账表逐条核对证据链接 |
| FC9 | V1, D1 | `verify.md` + `_harness/runs/<run>/` 适配器证据 + 隔离活测记录/BLOCKED 说明 + 独立复核；V1 在 `verify.md` 固化 `test_entry_adapter.py` 调用参数块与 run 目录/证据判定命令（按 `--help` 实际参数，不臆造） | 按 verify.md 复算命令块重跑/核对 run 目录（manifest + 证据文件齐） |
| FC10 | D1 | 四锚/note 三值 + 交付前校验清单勾选 + current-note G2 + Homura 固定/续更记录 + 变更档 hash/清单 | 按 checklist §七 逐项读锚点/current-note；核对 Homura `anchor_freeze.py` 记录/事务与文件 hash 清单 |

**双向覆盖核对**：
- 判据→工作包：FC1→P0；FC2→M1,K1a,K2,G1；FC3→K1a,K1b,K2；FC4→K2,G2,C1,U1；FC5→G1；FC6→C1；FC7→U1；FC8→P0/M1/K1a/K1b/K2/G1/G2/C1/U1/D1（横切）；FC9→V1,D1；FC10→D1。无漏。
- 工作包→判据：P0→FC1,FC8；M1→FC2,FC8；K1a→FC2,FC3,FC8；K1b→FC3,FC8；K2→FC2,FC3,FC4,FC8；G1→FC2,FC5,FC8；G2→FC4,FC8；C1→FC4,FC6,FC8；U1→FC4,FC7,FC8；V1→FC9；D1→FC8,FC9,FC10。无余。
- 跨点判据：FC8 横切全部实现点+D1；FC2/FC3/FC4 跨核/模块0/Cherry 接口点，由 V1 集成复核。

## 二、逐工作包闭合信号（三值）

| 工作包 | 闭合信号（可机判/可复算） | 三值 | 证据路径 |
|---|---|---|---|
| **P0** | schema/interface_stub 新版本落盘、CHANGELOG 记录、validate 测试通过、surface 逐文件行（无通配）+ 回溯登记清单齐 | `未闭合` | `public/schema/**`、`public/interface_stub/anyaforger_api.pyi`、surface 表、变更档 |
| **M1** | 模块17 测试红先证转绿；接口无生产 NotImplementedError；生产调用点存在 | `未闭合` | 模块17 包/测试 |
| **K1a** | live/durable `/state` 字段集合一致；轴补全；三态正确；读面无 reclaim；旧锁测试改并红先证 | `未闭合` | kernel 测试 + 对拍 |
| **K1b** | 投影/rewind/query 与 schema 对齐；契约测试红先证转绿；无新增失败 | `未闭合` | kernel readmodel/event 测试 |
| **K2** | policy 统一；读面无 reclaim；矛盾清除；红先证测试 | `未闭合` | execution/config 测试 |
| **G1** | U0/bridge axes 透传 + module17 生产消费（envelope/transport 映射校验）存在；健康面单真；测试红先证 | `未闭合` | `modules/模块0_核适配层/test_u0_compat_state_axes_passthrough.py` / `test_healthz_channel_truth.py` / `test_comm_health*.py` |
| **G2** | f34e terminate 退役断言；bridge_guardian 不 health-miss 杀；kernel_guardian 对齐；`u0_aux_guardian.py` 辅助守护处置+测试；chatbox ensure 覆盖测试 | `未闭合` | `modules/模块0_核适配层/test_f34*` / `test_bridge_guardian*` / `test_u0_kernel_guardian*` / `test_u0_aux_guardian*` |
| **C1** | watchdog/reconcile 可续中断不 abort、lease_expired 非死亡、reclaimed 对齐、awaiting-human、task truth/parse axes、BridgeProcessManager 处置；测试红先证转绿 | `未闭合` | `cherry-studio-v1.9/src/main/services/agents/services/__tests__/EurekaAgentService.*` |
| **U1** | U1a/U1b 两子叶：renderer/黑盒/模块12/10 消费 canonical 轴、黑盒仅观察映射、legacy 并集清理，测试/tsc 通过 | `未闭合` | `cherry.../hooks/__tests__/useSessionStatusView.*`、模块12/10 vitest + tsc |
| **V1** | 独立验证报告 PASS/条件 PASS；通道 A 经 `test_reports/_harness/test_entry_adapter.py` 证据；通道 B `recipe_id=anyaforger_full_wiring_live@v1` + manifest 证据 PASS/BLOCKED 有据；发现已处置 | `未闭合` | `test_reports/anyaforger_full_wiring/verify.md` |
| **D1** | 变更档/对账/四锚/current-note/Homura 完成 | `未闭合` | 文档/锚点 |

> 证据缺失或器械自检不成立 → `当前不可判定`；同一检查点连续 2 次不可判定 → 升级请示。

## 三、检查点（三值）

| 检查点 | 判据 | 状态 |
|---|---|---|
| **CP0** 规划产物齐备 + GN-004 无 HARD | 四锚+note 齐；自检视图逐条；GN-004 反馈 | `未闭合` |
| **CP0b** 人类 [V] + Homura 固定 | 人类批准记录（V4）+ `.eureka/.anchors/specs/anyaforger-full-wiring/` 固定指纹 | `未闭合` |
| **CP1** 契约+模块17+并行分支收口 | P0/M1/W2 判据满足（或如实阻塞） | `未闭合` |
| **CP2** 实现全收口 + V1 | K2/D1 前置 + V1 PASS/条件 PASS | `未闭合` |
| **CP3** 交付 | 全部 FC + 未闭合项显式登记 + G2/Homura | `未闭合` |

## 四、重开条件

| 触发 | 动作 |
|---|---|
| 人类拒绝 schema/授权 | 重评 P0 及下游；转最小内部接线或回滚 |
| 勘察证据与实际不符 | 更新对应点拓扑/写面/回退；向主线程报 |
| 新设计分叉 | 停相关点 → question 人类裁决 |
| 资源门/活栈不允许 | 保持实现、登记 BLOCKED、输出人类活测清单，不伪造 PASS |

## 五、对照物清单（独立审查必备输入）

- [x] `spec.md`（定形面）
- [x] `topology.md`（结构面）
- [x] `tasks.md`（执行面）
- [x] `checklist.md`（证据面，本文件）
- [x] 点级矩阵
- [x] 冲突图 + 最大独立集
- [x] 调度设计
- [x] 逐次委派台账（勘察四叶已回填；执行叶待启动）
- [x] 双通道测试计划
- [x] 假设清单（已验证 vs 推断）
- [x] 回退点清单
- [x] 逐点委派就绪 brief
- [x] `note.md`（三段交接）
- [x] **变更记录**：`.trae/documents/20261215_模块17_anyaforger全面接线.md`（总变更档，含问题分析/方案/步骤/预期/结果待回填）+ 实施叶各自 `.trae/documents/20261215_*.md`
- [x] **勘察证据**：`test_reports/anyaforger_audit/{A_core,B_guardians,C_statemachine,D_docs_surface}.md`

## 六、双通道测试要点

- 通道 A（过饱和机械化）+ 通道 B（提示词注入 → 端到端行为链 → 逐环机判）；两通道全绿才进人类活测。通道 B 经 `mdlt-machinery` 声明 `recipe_id=anyaforger_full_wiring_live@v1` + manifest（`recipe_id/version/applies_to/phases{P0,P1,P2,P3}/evidence`）；缺 manifest → BLOCKED，不静默降档；正式执行/取证走 `test_entry_adapter.py`。
- 器械自检：报红/绿前提交观测发生证据（注入可检索、reload timeOrigin、锚点命中、PID/端口 owner）；不成立→不可判定。
- 红先证两跑制；行为系统必须提示词注入，不得以纯 UI 点选代替（纯 UI 形态类单独标注）。
- 本计划无法执行时（无装置窗口/无 live 分配）登记 `当前不可判定` + 理由，禁止静态断言冒充实测。

## 七、交付前校验清单

- [ ] 全部闭合判据闭合信号满足
- [ ] 审计对账（`O1–O8`/`S1–S11`/`B-C1..B-C13`/`C-C1..C-C10` + D 报告 §⑤ 潜在冲突表全部条目 消歧全集）逐项有处置/证据、无未归因
- [ ] `note.md` 终态处理已标注
- [ ] 变更档四章+最终结果完整
- [ ] 三段交接完整（过程+状态+结果）
- [ ] 未闭合项显式标记（含人类活测未发生/资源 BLOCKED）
- [ ] 锚点更新含 `topology.md`
- [ ] `[V]` 节点记录在案（V1–V3 已过；V4 人类批准；V5 契约；V6 活测）
- [ ] cherry-write-surface 台账与实际改动逐文件一致
- [ ] Homura 固定/续更完成（关键进展）

## 八、证据落点

| 判据/工作包 | 主落点（证据文件） | 第二落点（台账/note） |
|---|---|---|
| FC1 | `public/schema/**` + CHANGELOG + Geass 事务 | `tasks.md` 台账 |
| FC2 | 模块17 包 + 集成测试 | `test_reports/anyaforger_full_wiring/` |
| FC3–FC7 | 各模块测试输出 + `_harness/runs/` | 台账/note |
| FC8 | `test_reports/anyaforger_full_wiring/audit_reconciliation.md` | 变更档 |
| FC9 | `test_reports/anyaforger_full_wiring/verify.md` | checklist §九 |
| FC10 | 四锚/current-note/Homura 事务 | note |

## 九、交接（三段，强制）

- (1) 工程过程：勘察四叶→裁决→四锚 v1→GN-004 四轮修订至警示放行（v3）；未跑实现/验证。
- (2) 交接状态：CP0 已过 GN-004（无 HARD），待 V4 人类 [V] · 三值 = **未闭合**。
- (3) 最终结果：判据/证据映射齐；接续 = GN-004 → V4 → Homura 固定 → P0 开工。
