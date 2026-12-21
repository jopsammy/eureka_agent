---
timestamp: "2026-10-03 16:20:00"
issue_id: "模块0-20261003-02"
status: 已完成（携未闭合项：E51-c 会话级未兑现，红证在案，待人类裁决）
related_files:
  - "d:/eureka_agent/test_reports/lib/onboarding.py"
  - "d:/eureka_agent/test_reports/e51b_live/e51c_rerun_arm.py"
  - "d:/eureka_agent/test_reports/e51b_live/e51c_rerun_sequence.py"
  - "d:/eureka_agent/.trae/documents/f14-session-abstraction/evidence/SB7+/e50/00_勘误_20261003_onboarding遮蔽.md"
  - "d:/eureka_agent/.trae/documents/f14-session-abstraction/evidence/SB7+/e57/00_勘误_20261003_onboarding遮蔽.md"
affected_modules: ["模块0"]
---

> 【档位说明】本档承接两个上游：① E51-c 补全修复档
> `.trae/documents/20261002_模块0_会话复用残块锁修复E51c.md` 未决项③
> （会话级 T6 复验未执行——GN-004 F14a_67 §6-1 挂账「补全修复后重跑」）；
> ② GN-004 `ledger/F14a_73_Onboarding污染审计.md` §3.2 观察项 R1/R3/R5 处置。
> E51c 主档（已完成态）不改动；本档为独立验证+处置档，其结果对 E51c 未决项③回填闭合指针。

# E51-c 四臂全量重跑（补全修复后）与 Onboarding 审计处置

## 第一章：问题分析

### 1.1 任务构成（三线）

1. **E51-c 四臂全量重跑（w5 挂账）**：在补全修复码在位（`AgentChat.tsx` RESTORE_GRACE_MS:77
   + 逐批变更对账 T1/T2 :160-240，GN-004 F14a_67 警示放行）的 dev HEAD 上重跑 E51-b
   第二轮同型四臂矩阵，取得 E51-c「修复兑现」的**会话级绿证**（spec §14.4 +
   F14a_61 裁定②：T6 转阴 = subWriting>0 恒真消失 + 提交不被锁）。
2. **Onboarding 审计 R1/R2/R3/R5 处置**（F14a_73 §3.2）：R2/R5 勘误标注（e50/e57）、
   R1 复测口径钉死（E50-d 须在已置标实例上执行）、R3 本批纪律（渲染面臂前置
   ensure_onboarded + 复用旧 userData 显式声明）。
3. **ensure_onboarded 公共库提取（w8）**：`test_reports/lib/onboarding.py`，供本批与
   后续活测 import。

### 1.2 红基线（既有红引用，F14a_61/F14a_67 登记——本批不重造红）

| 轮次 | run | 红（T6 阳性）形态 | 代码形态 | 登记处 |
|---|---|---|---|---|
| 第一轮 | run_A3 / run_B3 | subWriting=9/9、9/8 恒真；submit_locked=true；rounds 0/8 aborted r2-locked | 修前码 | F14a_61 维度D（2/2 确定性复现） |
| 第二轮（批次5） | run_C1 / run_C2 | subWriting=6/7 恒真（t_subwriting_zero_s=null，485 轮询/301s）；r2 submit_locked=true；disease_confirmed | **首轮修复码在位、补全修-A/B 未上** | E51c 主档 §7.1 + F14a_65 O-A（阻断级） |

绿判据（本批）：C 臂 V-C1（subBlocks 首现后 60s 内 subWriting 归 0，窗口标定沿
e51b2 docstring ④：修前 291s 恒不收敛 vs 修后预期 <5s，60s=12× 余量）+ V-C2（r2
提交不被锁）→ `lock_T6_negative=true`；A/B/D 臂 = 修复不劣化回归面（轮完成、无
异常锁、live 委派不误清）。

### 1.3 Onboarding 屏障（本批硬约束）

`Router.tsx:78-80`：全新 userData 必触发引导页整树替换 → 渲染面断言恒空（假阴）/
负向断言恒真（假阳）。本批纪律（R3）：凡渲染面臂 `wait_page_ready` 前必过
`ensure_onboarded`；本批全部 run 复用 **e51_userdata 谱系**（F14a_73 §1.3 字节取证：
run_A9 于 2026-10-02 置标持久化，000031.ldb @byte120——已置标态，显式声明于此），
每 run 记录 onboarding_state_before/after 发生性自检。

## 第二章：处置方案

### 2.1 公共库（w8）

`test_reports/lib/onboarding.py`：自 `e51b_run_arm.py` 提取 `ONBOARD_JS`/`wait_store`/
`ensure_onboarded` 三件（逐字等价，原件不动）；新增只读探针 `probe_onboarding`
（R3 发生性自检）。接口适配独立 cdp helper（仅需 `async ev(expr)` 方法）。
README 级 docstring 写明屏障机制（Router.tsx:78 整树替换、可用/不可用面）、用法、
各 userData 谱系置标事实（e51 已置标 / dev-10/dev-20/主 dev 已置标 / e50/e57 未置标）。

### 2.2 四臂重跑器械

- `e51c_rerun_arm.py`：e51b2_run_arm.py 同型驱动器，差异 = ① onboarding 三件改
  import 公共库；② run 前后 probe_onboarding 发生性自检；③ rec 标注 round=3 /
  rerun_context / userdata_lineage；④ 断言增 `onboarding_prepositioned`。
  四臂定义、判据窗口（V-C1=60s）、事件钩子、核侧探针、端口双写对齐、可见性对齐
  全部沿第二轮口径。
- `e51c_rerun_sequence.py`：序列编排（种子复原[Data+IndexedDB，C 臂疾病前态=9 个
  WRITING 残块] + api 端口缓存对齐 + 桥自管[只回收自 spawn pid 树] + launch/shutdown
  沿用 e51b2 器械）。tag 第三轮：C21/A21/B21/D21。
- 执行序：C21 先行（核心判据，渐进验证器械链），测通后 A21/B21/D21。

### 2.3 R1/R2/R5 处置（已完成部分）

- R2/R5：`evidence/SB7+/e50/00_勘误_20261003_onboarding遮蔽.md` +
  `evidence/SB7+/e57/00_勘误_20261003_onboarding遮蔽.md`（真因修正 + 结论维持 +
  不重跑声明 + 谱系标注）。落位依据：两目录无既有 00_* 主报告（叙事在 ledger/43），
  按主报告位新建；live_README.txt 为产品导出包实物快照，**不往 raw 实物上追加**。
- R1：e50 勘误档第三章（E50-d 接续须在已置标实例上执行——「rendererProbe 在场且
  两数组非空」判据在遮蔽实例上结构性永不可达成）+ 本档第五章未决项。

## 第三章：实现步骤

- [x] 3.1 必读档直读（F14a_67 / E51c 主档 / F14a_73 / e51b_run_arm.py / e51b2_run_arm.py /
      e51b2_launch_dev.py / e51b2_sequence.py / e51b_shutdown_own.py / 43 收口审查 /
      F14a_61 裁定②；不采信摘要）
- [x] 3.2 环境勘察（端口残留：仅 23333 被用户进程占用[勿动]，9333/5174/8770 空闲；
      修复码在位 grep：RESTORE_GRACE_MS:77 / blockFirstSeenRef:177 / reconcile:209 /
      isRestored:218；种子三件在盘；C_SESSION 映射在 Data_seed/agents.db 确认
      ses_f0f968ad3ffe8fQQt199wieJjn）
- [x] 3.3 公共库 lib/onboarding.py（编译 + import 自检通过）
- [x] 3.4 驱动器 + 编排器（py_compile 通过）
- [x] 3.5 R2/R5 勘误档 ×2 + R1 登记（e50/e57）
- [x] 3.6 C21 run（C 臂：V-C1/V-C2 主判据）
- [x] 3.7 A21/B21/D21 run（回归面）
- [x] 3.8 证据落盘 evidence/SB7+/e51/e51c_rerun/（红绿对照 + I7 + 六步骨架留痕）
- [x] 3.9 结果回填（第六章）

## 第四章：预期效果

- **C 臂绿证**：`lock_T_C1_subwriting_cleared_60s=true` + `lock_V_C2_r2_submit_not_locked=true`
  → `lock_T6_negative=true`——E51-c 修复兑现的会话级判据闭合（F14a_67 §3 表第二行
  从「当前不可判定」推进至可判定）。
- **A/B/D 回归面**：轮完成（rounds_completed 无 aborted:locked）、live 委派块
  subagent_block_seen=true 且不误清（G1 面）、无「启动即有 writing 残留」异常。
- **发生性自检**：每 run onboarding_state_before.flag='true'（谱系已置标）+
  onboarding_fix={set:false}（幂等直通，不 reload）——证明 R3 纪律真实执行且
  e51_userdata 置标态持续有效。
- **回滚方案**：零产品码改动（活测+探针+文档），无需回滚；若 C21 复现红
  （disease_confirmed），则 E51-c 修复未兑现，按 F14a_65 O-A 同型升级主线程。

## 第五章：验证与证据

### 5.1 四臂重跑结果（`test_reports/e51b_live/run_{A21,B21,C21,D21}.json`）

| 臂 | run | rounds | subagent_block_seen | 判据 | 三值 |
|---|---|---|---|---|---|
| A21（无委派基线） | 2026-10-03T16:31 | 8/8 | — | 全绿无异常 | 绿 |
| B21（真 live 委派） | 16:38 | 8/8 | true×6 轮 | 修复不误清实时块（**G1 守护成立**） | 绿 |
| C21（锁线疾病，复用种子会话） | 16:23 | 0/3 (aborted r2-locked) | true | **V-C1=false / V-C2=false / T6 阴性=false** | **红** |
| D21（混合 r3+r6） | 16:49 | 7/8 | true×6 轮 | r2 流超时（end_snap `subWriting=0`，非锁线） | 基本绿 |

### 5.2 C21 红证（`red_attribution_C21.md` 三件套）

- **红事实**：`lock_V_C1_subwriting_cleared_60s=false` + `lock_V_C2_r2_submit_not_locked=false`；r1 `subWriting=5` 恒真 75s 不收敛（`t_subwriting_zero_s=null`）；r2 `submit_locked=true`。
- **归因**：kernel 历史重放瞬时新建块（块 id ts≈提交+2.8s、`createdAt≈首见`）→ 同时逃逸补全修复 T1（30min 陈旧）/T2（>60s grace）→ 无收敛路径 → `delegatedRunning` 恒真 → r2 锁。形态 = E51c 主档 §11 未决项②「fresh 孤立残块」。
- **二次自检排除**：① 引导墙假阴（`onboarding flag=true`，未遮蔽）；② 真 live 委派（kernel 侧 child 零 assistant 产出，仅主回复）；③ 修复码不在位（grep `RESTORE_GRACE_MS:77`/`blockFirstSeenRef:177`/`reconcile:209`/`isRestored:218` 在位）。

### 5.3 I7 器械自检

`baseline_pack_ok=true` / `final_pack_ok=true` / `event_hook_ok=true` / `api_port_aligned=true` / `kernel_probe_found=true` / `onboarding_prepositioned=true`（4 run 全绿）；`polls_nonzero=false`、`visibility_hidden=false` 为预期形态并登记。

## 第六章：结果（收口回填）

- **E51-c「修复兑现」会话级判据 = 未闭合**（由 F14a_67「当前不可判定」推进为**红证在案**）：C21 会话级疾病复现（`V-C1/V-C2` 双 false），与修前红（run_C1 subWriting=6 / run_C2=7）逐字段同构；单测机制级维持 F14a_67 判定（已闭合）——单测夹具形态（`createdAt` 早于首见>60s）与 C 臂实测主导形态（`createdAt≈首见`）之间的缝隙 = 本红根源。
- **修复不劣化正常场景 = 成立**：A21 8/8 / B21 8/8（G1 守护：`subBlocks=2` 持续 6 轮未误清）/ D21 7/8（r2 流超时非锁线）。
- **R1/R2/R3/R5 处置 = 完成**：R2/R5 勘误档（e50/e57）+ R1 登记（E50-d 须已置标实例）+ R3 本批纪律（渲染面臂前置 `ensure_onboarded`，公共库 `test_reports/lib/onboarding.py`，w8 完成）。
- **缺陷处置归属**：修复方向涉产品码（帧投递侧修复 / 委派 liveness 面产品化）→ **升级人类裁决**（候选见骨架 §⑥）。台账登记 = **OB-61**。
- **GN-004 审查 = `F14a_74`（警示放行）**：E51-c 会话级判「未闭合」独立复核一致；携 8 项提示级观察（计数/路径笔误/结果章回填等，已处置）。
- **未决项**：① E51-c 会话级修复方向（人类裁决）；② C21 5 个 child 是否曾在 kernel 侧存在的逐 child 取证（实例已关，未留档）；③ `visibility_hidden=false` 环境差异（与第二轮 C1 同型，判据不依赖可见性）。
