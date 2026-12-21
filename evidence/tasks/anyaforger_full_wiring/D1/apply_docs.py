# -*- coding: utf-8 -*-
"""D1 文档收口：追加/补写 .trae/documents/**（不动历史正文）。"""
import os, sys, io

ROOT = r'D:\eureka_agent'
DOCS = os.path.join(ROOT, '.trae', 'documents')
REP = r'test_reports/anyaforger_full_wiring/verify.md'

def read(p):
    return open(p, encoding='utf-8').read()

def write(p, t):
    with open(p, 'w', encoding='utf-8', newline='\n') as f:
        f.write(t)

def set_status_done(path, marker):
    p = os.path.join(DOCS, path)
    t = read(p)
    assert 'status: "分析中"' in t, (path, 'no 分析中')
    t = t.replace('status: "分析中"', 'status: "已完成"', 1)
    write(p, t)

def append_block(path, block, marker):
    p = os.path.join(DOCS, path)
    t = read(p)
    if marker in t:
        print('SKIP already:', path); return False
    if not t.endswith('\n'):
        t += '\n'
    write(p, t + '\n' + block.strip() + '\n')
    print('APPEND:', path); return True

# ---------------- 1. 新变更档收尾 ----------------

# 1.1 总档
p = os.path.join(DOCS, '20261215_模块17_anyaforger全面接线.md')
t = read(p)
t = t.replace('status: "分析中"', 'status: "已完成"', 1)
placeholder = '- （待实现与验证完成后填写实际修改、测试结果、剩余项）'
assert placeholder in t, 'zongdang placeholder missing'
final_zong = '''- **实际修改（按分支摘要）**：
  - P0 契约与写面：`public/**` 7 项契约经 Geass/s0601 落盘（`session_state_view` 1.4.0、`module17/state_envelope` 1.0.0、`anyaforger_api.pyi` 1.0.0、`rm_session_columns` 1.2.0、`rm_terminal_columns` 2.0.0、`rm_terminal_quarantine_columns` 1.0.0、`event_envelope` 1.4.0；`session_lifecycle` 2.0.0 no-change），CHANGELOG 齐；`cherry-write-surface.md` 追加 BG 组（逐文件列名）；详见 `20261215_模块17_anyaforger契约与写面.md`。
  - M1 模块17：重建 `state_envelope.py`/`anyaforger_public.py`（canonical envelope / decision / exemption / threshold / transport port，无生产桩、无反向 import）；详见 `20261215_模块17_anyaforger核心实现.md`。
  - 内核（K1a/K1b/K2）：live/durable/fallback 四轴同形、`terminal_resumable` 三态、`run_id=rs<seq>` 单源、readmodel/rewind 对齐、`run_opener_seq` 透传、shadow 三轴退役为兼容投影、reclaim/V1/V2/V3 走 module17 policy、读面默认无 reclaim、父接口消费 `StateEnvelope`；详见三份 K1a/K1b/K2 变更档。
  - 模块0（G1/G2）：U0/桥/comm 透传 canonical `axes` 与 healthz 显式 unknown、pin 1.4.0；f34e 退役旧 terminate、bridge_guardian/kernel_guardian/aux guardian 统一「仅独立死亡证据」判死、guardian_config 阈值单源、start_dev chatbox guardian coverage；详见 `20261215_模块0_u0桥comm契约接线.md`、`20261215_模块0_守护统一与f34退役.md`。
  - Cherry/模块12/10（C1/U1a/U1b）：主进程/renderer 消费 canonical 四轴 + 三态（可续中断等待不 abort、lease fencing、awaiting-human）、模块12/10 展示与词汇对齐（黑盒仅观察）；详见 `20261215_模块0_Cherry主进程canonical状态对齐.md`、`20261215_模块8_Cherry渲染canonical状态对齐.md`、`20261215_模块12_canonical状态消费对齐.md`、`20261215_模块10_黑盒canonical词汇对齐.md`。
  - 验证与文档：V1 独立验证（`test_reports/anyaforger_full_wiring/verify.md`、`audit_reconciliation.md`、`runs/**`）；D1 文档收口（本批，`D1/DOCS_REPORT.md`）。
- **测试结果（引用 V1 独立复跑，不采信自述）**：通道 A 经 `test_entry_adapter.py` 全部目标套件条件通过——`verify.md` §10：`K_M17` 49、`K_NEW` 87、`K_MOD17_SESSION` 83、`K_READMODEL_EVENT` 250→252、`K_SESSION_REG` 80+1skip、`M0_G1_TARGET` 121、`M0_G1_REG` 119+2skip、`M0_G2_NEW` 26、`M0_G2_REG_GUARDIANS` 145、`M0_G2_REG_F34` 209、`M0_G2_REG_STARTDEV` 20、`C1_BG3_BG4` 92、`U1A_RENDERER_NEW` 62、`U1A_RENDERER_REG`（HARD-1 返修后）245、`K_K1B_NEW` 42、`K_EVENT` 128、`M12_NEW` 42、`M12_REC_LIGHT` 39、`M10_NEW` 92、`M10_FULL` 453、`TSC_M12/M10` PASS；证据目录 `runs/adapter_evidence/**`。
- **HARD / 关闭项**：HARD-1（C1 主镜像 `subagentState.ts` 破坏 renderer R-A12）已由 C1 返修 + V1 复跑 245/92 关闭；SOFT-1（`run_opener_seq` 透传）已由 K1b 追加批 + V1 复跑 42/128/252 关闭；开放 HARD = 无。FC8 代码/契约对账完成（`audit_reconciliation.md` O1–O8/S1–S11/B-C1..B-C13/C-C1..C-C10/D§⑤ 全量）。
- **未闭合 / 残余（显式，不写全部绿 / 全局闭合）**：
  1. **通道 B（MDLT 隔离活测）= BLOCKED(资源门/环境)**：未启动实例、未注入提示词，见 `lived/BLOCKED.md`（12 项人类活测清单 + `lived/manifest.md`）；未伪造 PASS。
  2. **人类活测 V6（重启后签收 / GUI 观感 / 真实 provider / 真实复活等）未发生**（停点 ③）。
  3. **模块12 f27 独占区段 `src/domain/sessionStatusView.ts` owner ack 未取得**（SOFT-2，仅登记 `module12_domain_owner_ack.md`）。
  4. **模块12 全量 68 文件 vitest 未获独立复跑**（SOFT-4：适配器 RSS 门 1024MB，`M12_FULL*`/`M12_REC` BLOCKED）；U1b 自报全量 644 passed/2 既有失败未获 V1 独立复现；`M12_BASELINE_E1` 1 failed（既有 `terminalViewFact` E1）。
  5. **既有失败/预存项**：Cherry `tsc` node 18 / web 20 条既有错误（改动/新增文件 0 命中）；`test_f34_eureka_guard_standalone.py` 3、`test_start_dev_chatbox_hsg.py` 3、`test_start_dev_startup_defects.py` 2、`test_f36_w5a_gaps.py::test_A10f` 1、`test_start_dev_reclaim_on_start.py::test_wired_before_dev_spawn`（12-02 f43 起预存）等。
  6. **契约/采样/参数残余**：comm 五通道真实采样（sse/cherry_to_bridge）未全接（unwired→unknown 诚实）；N1 300ms timeout / BRG 状态迁移持久化未走契约；O8 6h/3 次/7 次阈值仍为本地常量；`anyaforger_api.pyi` 公开面无缺失但模块17 `__all__` 多 24 个扩展符号（SOFT-7）；`rm_terminal_columns` 2.0.0 为 MAJOR；L2-4/L3 未实现/未证实；两 BOM `.py` 留存；`.eureka` D4 例外表未同步（治理项）。
  7. **并发漂移**：`session/router.py`、`session/http_api.py`、`u0_kernel_adapter.py`、`u0_http_bridge.py` 属并发任务 `20261215_模块0_桥全局事件流尾随修复.md` 所致（V1 当前文件复跑全绿，不回退；SOFT-5）；cherry 另有 7 个非本任务并发改动文件（SOFT-6）。
  8. **锚点/全局收口**：四锚状态、Homura 续更、`current-note.md` G2 closeout 归主线程/Homura（本 D1 叶不写；建议要点见 `test_reports/anyaforger_full_wiring/D1/DOCS_REPORT.md`）。'''
t = t.replace(placeholder, final_zong, 1)
write(p, t)
print('UPDATED:', '20261215_模块17_anyaforger全面接线.md')

# 1.2 契约与写面
set_status_done('20261215_模块17_anyaforger契约与写面.md', None)
append_block('20261215_模块17_anyaforger契约与写面.md', '''### D1 收口补充（2026-12-15）

- **契约已落盘（Geass 2026-12-15）**：V1 独立核验 FC1 PASS（`verify.md` §2，`runs/fc1_verify.log`、`runs/pins_surface_verify.log`）——7 项契约与 CHANGELOG 齐、版本 pin 由 K1a/G1 同步至 1.4.0、B04 xfail 移除并转绿；原「待 V5 人类裁决」已由人类 2026-12-15 直接授权落盘关闭（参见 `P0/contract_proposal.md` 顶部状态行与 `public/schema/CHANGELOG.md`）。
- **残余**：`anyaforger_api.pyi` 声明符号全部导出（missing=[]）但模块17 `__all__` 额外含 24 个扩展符号（SOFT-7，非阻断）；Geass 事务终态 JSON 未按 submission_id 独立查询（以 public 落盘实态+CHANGELOG 为证）；`rm_terminal_columns` 2.0.0 为 MAJOR；`session_lifecycle` 2.0.0 no-change；新增测试文件由各叶写前逐文件追加；通道 B = BLOCKED（资源门）、人类活测 V6 未发生；本档仅程序级/文档收尾，非全局闭合。''', 'D1 收口补充（2026-12-15）')

# 1.3 其余新变更档
new_addenda = {
'20261215_模块17_anyaforger核心实现.md': '''### D1 收口补充（2026-12-15）

- V1 独立核验 FC2 PASS（`test_reports/anyaforger_full_wiring/verify.md` §3）：模块17 包 60 导出含 stub 全量（missing=[]）、`create_provider({})` 直构与 `build_envelope` 正常、无生产 `NotImplementedError`、无反向 import；`K_M17` 49 passed（`runs/adapter_evidence/kernel/20261215_221935/K_M17`）。
- 残余：`__all__` 多 24 个扩展符号（`PaceContract`/policy thresholds 等，SOFT-7）；通道 B = BLOCKED（资源门，`lived/BLOCKED.md`）；人类活测 V6 未发生；生产消费点由 K1a/K2/G1/G2 接线（见各变更档）。本档仅代表模块17 叶级闭合，非全局闭合。''',
'20261215_模块i_K1a内核状态读面四轴.md': '''### D1 收口补充（2026-12-15）

- V1 独立核验 FC3/FC6：经适配器复跑 `K_NEW` 87、`K_MOD17_SESSION` 83、`K_READMODEL_EVENT` 250（返修后 252）、`K_SESSION_REG` 80 passed + 1 skipped（`verify.md` §4/§10；`runs/adapter_evidence/kernel/20261215_221935/**` 与 `fix1/20261215_225526/**`）。
- 残余：`router.py`/`http_api.py` 实施后并发漂移（归属 `20261215_模块0_桥全局事件流尾随修复.md`，V1 当前文件复跑全绿、不回退；SOFT-5）；`execution.py` 后续由 K2 继续修改（最终 sha 见 K2 档）；bare `SessionMeta` 无可派生 lifecycle 时不产 `axes`、fallback `run_start_seq=0` 等 K1a 报告残差保留；通道 B = BLOCKED（资源门），人类活测 V6 未发生。''',
'20261215_模块i_K1b读模型投影契约对齐.md': '''### D1 收口补充（2026-12-15）

- V1 独立核验 FC3/FC8：返修后 `K_K1B_NEW` 42 passed、`K_EVENT` 128 passed、`K_READMODEL_EVENT` 252 passed、定向 `-k run_opener_seq` 4 passed（`verify.md` §1/§10；`runs/adapter_evidence/fix1/20261215_225526/{K_K1B_NEW,K_EVENT,K_READMODEL_EVENT}`）；SOFT-1 已关闭。
- 残余：L2-4/L3 未实现/未证实（原样登记）；`cold/test_rotation.py`、`_tmp_q.py` 两 BOM `.py` 未剥；`event/port.py`/`event/gateway.py` 属返修令范围扩展（已在本档追加批与 K1b 报告登记）；通道 B = BLOCKED（资源门），人类活测 V6 未发生。''',
'20261215_模块i_K2执行器策略统一与父接口.md': '''### D1 收口补充（2026-12-15）

- V1 独立核验 FC3/FC4：`K_NEW` 87、`K_SESSION_REG` 80 passed + 1 skipped（含 `test_phase0_reclaim_lock_decoupling.py`、`test_r15_e12_lease_reclaim.py` 等）、`M0_G1_TARGET` 121（`verify.md` §4/§10，`runs/adapter_evidence/**`）；`config.py` 旧 F34 15min 注释矛盾已清（B-C5 关闭）。
- 残余：O8 参数（6h/3 次/7 次）仍为本地常量、未入模块17 阈值单源；V3 fail-safe、`await_child_outcome` 单帧消费等 K2 报告残差保留；`execution.py` 后续并发改动经 V1 复跑全绿（不回退）；通道 B = BLOCKED（资源门），人类活测 V6 未发生。''',
'20261215_模块0_u0桥comm契约接线.md': '''### D1 收口补充（2026-12-15）

- V1 独立核验 FC5：`M0_G1_TARGET` 121 passed、`M0_G1_REG` 119 passed + 2 skipped（`verify.md` §6/§10；`runs/adapter_evidence/module0/20261215_222133/{M0_G1_TARGET,M0_G1_REG}`）；`u0_http_bridge.py` pin 1.4.0、`comm_healthz_block` 不覆盖真实采样、axes 校验/透传已复核。
- 残余：comm 五通道真实采样（sse/cherry_to_bridge）未全接（unwired→unknown 诚实）；N1 timeout 300ms / BRG 状态迁移持久化未走契约；O8 参数未单源；`u0_kernel_adapter.py`/`u0_http_bridge.py` 后续并发漂移归属 `20261215_模块0_桥全局事件流尾随修复.md`（SOFT-5，V1 复跑全绿）；通道 B = BLOCKED，人类活测 V6 未发生。''',
'20261215_模块0_守护统一与f34退役.md': '''### D1 收口补充（2026-12-15）

- V1 独立核验 FC4：`M0_G2_NEW` 26、`M0_G2_REG_GUARDIANS` 145、`M0_G2_REG_F34` 209、`M0_G2_REG_STARTDEV` 20（`verify.md` §5/§10；`runs/adapter_evidence/module0/20261215_222133/**`）；f34 旧 terminate 符号 0 命中、start_dev 无漂移（`4cff647e…`）。
- 残余：既有失败 `test_f34_eureka_guard_standalone.py` 3、`test_start_dev_chatbox_hsg.py` 3、`test_start_dev_startup_defects.py` 2、`test_f36_w5a_gaps.py::test_A10f` 1（均非本批引入）；真实活测未做（通道 B = BLOCKED(资源门)，`lived/BLOCKED.md`）；人类活测 V6 未发生。''',
'20261215_模块0_Cherry主进程canonical状态对齐.md': '''### D1 收口补充（2026-12-15）

- V1 独立核验 FC6：`C1_BG3_BG4` 8 files / 92 passed（返修复跑 `runs/adapter_evidence/fix1/20261215_225526/C1_BG3_BG4`）；HARD-1 已由 C1 恢复 `case 'interrupted':` 单行 + helper 关闭（`subagentState.ts` sha256 `1921620d…`），V1 复跑 `U1A_RENDERER_REG` 13 files / 245 passed。
- 残余：`BridgeProcessManager.ts` 保持 exit/error-only（packaged 真机活测未做）；pre-1.3 legacy 帧保留旧映射；`TSC_CHERRY_NODE` 18 条既有错误（改动/新增文件 0 条）；通道 B = BLOCKED（资源门），人类活测 V6 未发生。''',
'20261215_模块12_canonical状态消费对齐.md': '''### D1 收口补充（2026-12-15）

- V1 独立核验 FC7：`M12_NEW` 4 files / 42 passed、`M12_REC_LIGHT` 4 files / 39 passed；`M12_BASELINE_E1` 1 failed / 10 passed 与改前既有基线一致（`verify.md` §8/§10；`runs/adapter_evidence/cherry7/20261215_223745/**`）。
- 残余：**SOFT-2 模块12 `src/domain/sessionStatusView.ts`（f27 独占区段）owner ack 未取得**（仅登记 `module12_domain_owner_ack.md`，需主线程/owner 追认或补 ack）；**SOFT-4 模块12 全量 68 文件未获独立复跑**（`M12_FULL*`/`M12_REC` 适配器 RSS 门 1024MB 阻断；U1b 自报 644 passed/2 既有失败未获 V1 独立复现）；通道 B = BLOCKED，人类活测 V6 未发生。''',
'20261215_模块10_黑盒canonical词汇对齐.md': '''### D1 收口补充（2026-12-15）

- V1 独立核验 FC7：`M10_NEW` 5 files / 92 passed、`M10_FULL` 39 files / 453 passed、`TSC_M10` PASS（`verify.md` §8/§10；`runs/adapter_evidence/**`）；`M10_NEW`/`M10_FULL` 与 U1b 数字一致。
- 残余：blackbox 仅观察/词汇对齐不判死；N1 timeout 300ms / BRG 状态迁移持久化契约仍为残余（未走 s0601）；`blackbox/index.ts` 归 U1a 写面（本叶未触）；通道 B = BLOCKED（资源门），人类活测 V6 未发生。''',
}
for fn, block in new_addenda.items():
    append_block(fn, block, 'D1 收口补充（2026-12-15）')

# 1.4 模块8_Cherry渲染：补第五章（原最终结果在第四章中）
append_block('20261215_模块8_Cherry渲染canonical状态对齐.md', '''## 第五章：实际修改与最终结果（D1 收口补充 2026-12-15）

- **实际修改**：见第四章「最终结果」（7 个 renderer 文件 + `blackbox/index.ts`；本叶未改主镜像 `channels/subagentState.ts`）。
- **V1 独立核验（FC7）**：`U1A_RENDERER_NEW` 4 files / 62 passed、`U1A_MAIN_LEXICON` 4 passed、`U1A_RENDERER_REG`（C1 HARD-1 返修后）13 files / 245 passed（`verify.md` §8/§10；`runs/adapter_evidence/cherry2/20261215_222602/**` 与 `runs/adapter_evidence/fix1/20261215_225526/**`）；`TSC_CHERRY_WEB` 20 条既有错误（改动/新增文件 0 命中，2048MB 例外审批引用 AGENTS-4.16-cherry-web-typecheck-2026-11-16）。
- **未闭合 / 残余**：renderer-browser 组件套件未跑；`out/` 未重建；通道 B = BLOCKED（资源门，`lived/BLOCKED.md`）；人类活测 V6 未发生；本档仅叶级闭合，非全局闭合。''', '## 第五章：实际修改与最终结果（D1 收口补充 2026-12-15）')

# 1.5 P0 提案顶部状态说明（追加不改原文）
p0p = os.path.join(ROOT, 'test_reports', 'anyaforger_full_wiring', 'P0', 'contract_proposal.md')
t = read(p0p)
if '已落盘（Geass 2026-12-15）' not in t:
    t = t.replace('# P0 契约变更提案（anyaforger-full-wiring）\n',
                  '# P0 契约变更提案（anyaforger-full-wiring）\n\n> **状态（2026-12-15 追加）：已落盘（Geass 2026-12-15）** —— 7 项契约经 s0601/Geass 落盘 `public/**` 并经 V1 FC1 独立核验 PASS（`verify.md` §2；`public/schema/CHANGELOG.md`）；本提案正文保留为提案时原文。\n', 1)
    write(p0p, t)
    print('UPDATED: P0/contract_proposal.md')
else:
    print('SKIP already: P0/contract_proposal.md')

# ---------------- 2. 旧档 superseded/更新指针（只追加） ----------------
old_ptrs = {
'20261211_模块17_anyaforger-system_设计立项.md': '''## 2026-12-15 更新指针（anyaforger-full-wiring）

- **Phase0–4 现况**：Phase0/1（止血 + shadow 地基 + 写平面鲁棒化）的语义已被 12-13 四轴与 12-15 全面接线吸收——canonical = 四轴（`lifecycle/liveness/suspend_kind/transport` + `terminal_resumable` 三态）+ 模块17 `StateEnvelope` 1.0.0；模块17 已重建为真实策略/决策/信封/阈值单源并生产接线（核/模块0 经 `anyaforger_public` 消费）；旧三轴 shadow 退役为兼容投影（`canonical=False/deprecated=True`）。
- **Phase4 写平面独立仍未做**（残差）。见 `.trae/documents/20261215_模块17_anyaforger全面接线.md`、`20261215_模块17_anyaforger核心实现.md`、`test_reports/anyaforger_full_wiring/verify.md`。''',
'20261211_模块17_anyaforger-Phase1-shadow地基.md': '''## 2026-12-15 更新指针（anyaforger-full-wiring）

- 三轴 shadow（`alive/unknown/dead`、`active/closed`）已退役为兼容投影（`state_axes_shadow.compute_axes` 显式 `canonical=False/deprecated=True`）；**canonical = 四轴 + 模块17 envelope 1.0.0**（`public/schema/module17/state_envelope.schema.json`）。
- 旧 `EUREKA_STATE_AXES_SHADOW` 旁路与 `axes_shadow` 消费不再是判死/展示真相；见 `20261215_模块17_anyaforger核心实现.md`、`20261215_模块i_K1a内核状态读面四轴.md`、`test_reports/anyaforger_full_wiring/verify.md` §3/§4。''',
'20261211_模块i_anyaforger-Phase0核止血.md': '''## 2026-12-15 更新指针（anyaforger-full-wiring）

- lease/reclaim/读面语义已由 K2 统一到 module17 policy（`lease_expired=fence` 非死亡、仅独立死亡证据 `reclaim`→`interrupted(resumable=true)`+自动续跑；读面默认无 reclaim，`EUREKA_RECLAIM_ON_READ=1` 仅显式回退）；live/durable/fallback 四轴同形见 K1a/K1b。
- 见 `20261215_模块i_K2执行器策略统一与父接口.md`、`20261215_模块i_K1a内核状态读面四轴.md`、`test_reports/anyaforger_full_wiring/verify.md` §4。''',
'20261211_模块i_anyaforger-写平面鲁棒化.md': '''## 2026-12-15 更新指针（anyaforger-full-wiring）

- `classify_renew_failure`/`lease_fenced`/`defer` 语义已保留并纳入 K2 policy 统一；阈值来自模块17 `get_thresholds`/`threshold_version` 单源（`session/config.py`）。
- 见 `20261215_模块17_anyaforger核心实现.md`、`20261215_模块i_K2执行器策略统一与父接口.md`、`test_reports/anyaforger_full_wiring/verify.md` §4。''',
'20261211_模块8_anyaforger-Phase0-cherry止血.md': '''## 2026-12-15 更新指针（anyaforger-full-wiring）

- cherry 主进程/renderer 状态机已由 C1/U1a 对齐 canonical 四轴 + `terminal_resumable` 三态（`interrupted(resumable=true/null)` 等待不 abort、`lease_expired` 仅 fencing、awaiting-human 等待人类）；HARD-1 返修后 `U1A_RENDERER_REG` 245 passed、`C1_BG3_BG4` 92 passed。
- 见 `20261215_模块0_Cherry主进程canonical状态对齐.md`、`20261215_模块8_Cherry渲染canonical状态对齐.md`、`test_reports/anyaforger_full_wiring/verify.md` §7。''',
'20261212_模块17_波动非死亡_连接韧性架构.md': '''## 2026-12-15 更新指针（anyaforger-full-wiring）

- **已被取代**：`SessionLifecycle.abnormal` 枚举已由 12-13 四轴取消（`abnormal` 仅存在于 transport 轴）；`state_envelope` 不恢复 `lifecycle=abnormal`（1.0.0 实测拒绝）。
- **保留**：A 轴 `TransportHealth` 与「不杀 / 传输不终态 / unknown≠dead」原则；模块17 信封已真实接线（`state_envelope.schema.json` 1.0.0 + 核/模块0/守护消费），五通道真实采样（sse/cherry_to_bridge）仍为残余。
- 见 `20261215_模块17_anyaforger核心实现.md`、`20261215_模块0_u0桥comm契约接线.md`、`test_reports/anyaforger_full_wiring/verify.md` §5。''',
'20261213_模块17_会话状态机四轴reducer设计.md': '''## 2026-12-15 更新指针（anyaforger-full-wiring）

- 契约已由 P0/Geass 落盘：`session_state_view` 1.4.0（optional `axes`、run_id pattern 收紧）、`session_lifecycle` 2.0.0 no-change、`rm_session_columns` 1.2.0、`rm_terminal_columns` 2.0.0（7 列）、`rm_terminal_quarantine_columns` 1.0.0、`event_envelope` 1.4.0。
- 残差更新：K1b rewind 四轴重算已与 projector 对拍对齐（R3 关闭）；`run_opener_seq` 写通道透传已补（SOFT-1 关闭）；真实运行期活测未做（通道 B BLOCKED）。见 `test_reports/anyaforger_full_wiring/verify.md`、`20261215_模块17_anyaforger契约与写面.md`。''',
'20261213_模块17_会话状态机四轴实施组级包.md': '''## 2026-12-15 更新指针（anyaforger-full-wiring）

- `rm_terminal` 列契约漂移已以 `rm_terminal_columns` 2.0.0 对齐实际 7 列（不补 DB 列）；`rm_session.run_start_seq`/quarantine 契约补齐（P0 落盘）；投影/rewind 对拍通过。
- live/durable/fallback 同形与读面无 reclaim 落于 K1a/K1b/K2；真实活测未做（通道 B BLOCKED）。见 `test_reports/anyaforger_full_wiring/verify.md` §3/§4、`audit_reconciliation.md` S1/S6。''',
'20261213_模块17_状态机联动点与接线改造.md': '''## 2026-12-15 更新指针（anyaforger-full-wiring）

- 状态：**分析中 → 已由 12-15 全面接线关闭**——`/session/status` 活体四轴+`run_id`+`axes`、模块12/10 与 Cherry 渲染/主进程消费 canonical；旧 `NodeLifecycle`/transport 数据源仍按 B-2 残差登记。
- 见 `20261215_模块8_Cherry渲染canonical状态对齐.md`、`20261215_模块12_canonical状态消费对齐.md`、`20261215_模块10_黑盒canonical词汇对齐.md`、`test_reports/anyaforger_full_wiring/verify.md` §3/§8。''',
'20261213_模块17_三套状态词汇映射基线.md': '''## 2026-12-15 更新指针（anyaforger-full-wiring）

- R-1 cherry 授权缺口已由 `cherry-write-surface.md`（AW/BG 组逐文件）关闭；U1a/U1b/C1 已按 canonical 四轴 + 三态对齐消费（B-1 unknown 不压终态、B-2 `NodeLifecycle` 粒度仅 lifecycle、B-5 suspend_kind 仅 suspended）。
- 另：`abnormal` 仅 transport；可续/不可续/不可判定三态已进 UI/registry。见 `20261215_模块8_Cherry渲染canonical状态对齐.md`、`20261215_模块12_canonical状态消费对齐.md`、`test_reports/anyaforger_full_wiring/verify.md` §7/§8。''',
'20261213_模块17_红队边缘剧本与漏洞清单.md': '''## 2026-12-15 更新指针（anyaforger-full-wiring）

- 六漏洞（RT-V1/V2/V3/V4/GF1/GF2）均已修复并转绿；`rm_terminal` 契约经 P0 以 2.0.0 对齐 7 列（复合键 `(session_id, run_id)`）；FINDING 测试已翻 GREEN。
- OBS-1（question 等待重启语义）仍按现状登记残差；见 `20261213_模块17_红队六漏洞修复.md`、`20261215_模块17_anyaforger契约与写面.md`、`test_reports/anyaforger_full_wiring/verify.md` §3/§4。''',
'20261213_模块17_红队六漏洞修复.md': '''## 2026-12-15 更新指针（anyaforger-full-wiring）

- 残留更新：R3 rewind 四轴对拍已由 K1b `test_k1b_envelope_contract.py`/`test_k1b_contract_alignment.py` 锁定（`test_rewind_derive_axes_matches_projector` 等通过）；R1 两 BOM `.py` 仍保留；R2 event 并发偶发仍为既有残余；R4 TS6307 为既有。
- 状态：原「分析中」元数据滞后，现已由 V1 通道 A 覆盖（`verify.md` §3/§4、`audit_reconciliation.md` S4）；通道 B BLOCKED。''',
'20261214_模块17_会话终态run维与UI复活一致性.md': '''## 2026-12-15 更新指针（anyaforger-full-wiring）

- 状态/残差更新：**L1-3 契约已补**（`rm_session_columns` 1.2.0 `run_start_seq`、`rm_terminal_columns` 2.0.0 7 列、`rm_terminal_quarantine_columns` 1.0.0、`event_envelope` 1.4.0；`run_opener_seq` 经 port/gateway 透传 SOFT-1 已关闭）；L2 已由 C1/U1a 消费 canonical/lifecycle/stale 对齐（L2-2/3 由 12-15 加固覆盖）。
- L2-4（synthetic 标记 + stalled→resuming）与 L3 持久遥测仍未实现/未证实（原样登记）；真实复活场景活测未做（通道 B BLOCKED）。见 `test_reports/anyaforger_full_wiring/audit_reconciliation.md` S6、D§⑤-8。''',
'20261212_模块12_会话双态显式徽标.md': '''## 2026-12-15 更新指针（anyaforger-full-wiring）

- **`resumable` 依赖已过时**：核 `/state` 现由 canonical 四轴 + `terminal_resumable` 三态承载（`session_state_view` 1.4.0 optional `axes`）；模块12 `sessionStatusView`/`SessionStatusStrip` 已消费 canonical axes 并含 `unknown` 不可判定，不再依赖顶层旧键；续跑入口仍未接后端（残差）。
- 见 `20261215_模块12_canonical状态消费对齐.md`、`20261215_模块8_Cherry渲染canonical状态对齐.md`、`test_reports/anyaforger_full_wiring/verify.md` §8；模块12 f27 owner ack 仍缺（SOFT-2）。''',
'20261210_模块0_语义统一模型.md': '''## 2026-12-15 更新指针（anyaforger-full-wiring）

- 已被四轴/新接线取代的条目：D1 `idle+lease_expired` 无 terminal → `lease_expired=fence`（非死亡）、reclaim→`interrupted(resumable=true)`+自动续跑；12-12 旧 stalled/reclaimed fail-close → 只升级等待（awaiting-human）；f34 旧 terminate → 退役（仅独立死亡证据）；健康/观测以模块17 `StateEnvelope`/`map_transport_health` 与 `comm_health` unknown/unwired 诚实为准。
- 未变项（TTFT/idle 标定、真实 provider、D6 待拒绝/忽略）仍登记；见 `test_reports/anyaforger_full_wiring/audit_reconciliation.md` O6/O7、`20261215_模块i_K2执行器策略统一与父接口.md`。''',
'20261210_模块0_核鲁棒性根修_总台账.md': '''## 2026-12-15 更新指针（anyaforger-full-wiring）

- 已被取代条目指针：watchdog 树豁免/多路 fail-close → 仅 failed fail-close，stalled/reclaimed/interrupted(resumable)/awaiting-human 等待升级；f34 terminate → 退役；reclaim→`interrupted(resumable=true)`；readmodel O(历史) → 增量/游标（属他批）。余下未变项（truth DB retention、慢失败 watchdog、MDLT live、failed_without_code 口径）仍为残差/待办。
- 见 `test_reports/anyaforger_full_wiring/audit_reconciliation.md` O7、`20261215_模块0_守护统一与f34退役.md`、`test_reports/anyaforger_full_wiring/verify.md` §4/§5。''',
'20261215_模块0_f34e守卫传输接线与到期终止.md': '''## 2026-12-15 更新指针（anyaforger-full-wiring）

- **人类 2026-12-15 裁决：统一不杀、退役旧 terminate**——G2 已物理/逻辑退役 `f34_eureka_guard` 旧 transport/rootStrict/opt-in terminate 与基类无独立死亡证据 terminate（`refused_retired`/`terminate_suppressed`），rootStrict 默认仅抑制+升级+`awaiting_human_arbitration`；阈值经 `guardian_config` 模块17 单源。
- 迁移/覆盖见 `20261215_模块0_守护统一与f34退役.md`、`test_reports/anyaforger_full_wiring/module0/G2/REPORT.md`、`verify.md` §5；真实活测未做（通道 B BLOCKED）。''',
'20261215_模块0_桥守护覆盖活而失联.md': '''## 2026-12-15 更新指针（anyaforger-full-wiring）

- 本档的 `SharedBridgeSupervisor` owned-hung terminate/restart 语义已被 G2 统一判死原则覆盖：health-miss×2/端口监听不再 terminate，仅 `owned_unhealthy_observed` 观察升级；仅进程退出/sidecar 已死+端口未监听才重启（旧 `_terminate_owned_hung_proc`/`owned_hung_detected` 0 命中）；chatbox ensure 保留。
- 见 `20261215_模块0_守护统一与f34退役.md`、`test_reports/anyaforger_full_wiring/module0/G2/REPORT.md`、`verify.md` §5；真实栈活测未做（通道 B BLOCKED）。''',
'20261215_模块0_watchdog等待人类语义修复.md': '''## 2026-12-15 更新指针（anyaforger-full-wiring）

- 本档 awaiting-human 分支已被 C1 canonical 状态机整合并保留：`awaitingHumanOfState` + canonical axes/`suspend_kind=question` + relay 双证据，`interrupted(resumable=true/null)` 等待不 abort、`lease_expired` 仅 fencing；C1_BG3_BG4 8 文件 92 passed（含 `watchdogAwaitingHuman`）。
- 见 `20261215_模块0_Cherry主进程canonical状态对齐.md`、`test_reports/anyaforger_full_wiring/verify.md` §7；真实活测未做（通道 B BLOCKED）。''',
'20261215_模块0_桥healthz通道真值修复.md': '''## 2026-12-15 更新指针（anyaforger-full-wiring）

- 已被 G1 接线覆盖：`comm_healthz_block` 仅在无真实采样时填显式 `unknown`、不覆盖真实采样（`rtt_ms` 覆盖问题修复），transport axis 经 module17 `map_transport_health`；`session_state_view` pin 1.4.0。见 `20261215_模块0_u0桥comm契约接线.md`、`test_reports/anyaforger_full_wiring/verify.md` §6。''',
'20261215_模块10_blackbox判别与历史窗口修复.md': '''## 2026-12-15 更新指针（anyaforger-full-wiring）

- B04 schema pattern 已由 `session_state_view` 1.4.0 收紧关闭（`rs3\\n` REJECT）；blackbox 仅观察词汇边界已在 U1a/U1b 对齐；N1 timeout 300ms / BRG 状态迁移持久化契约仍为残余（未走 s0601）。见 `20261215_模块10_黑盒canonical词汇对齐.md`、`test_reports/anyaforger_full_wiring/verify.md` §8。''',
}
for fn, block in old_ptrs.items():
    p = os.path.join(DOCS, fn)
    if not os.path.exists(p):
        print('MISSING OLD:', fn); continue
    t = read(p)
    if '2026-12-15 更新指针（anyaforger-full-wiring）' in t:
        print('SKIP already:', fn); continue
    if not t.endswith('\n'):
        t += '\n'
    write(p, t + '\n---\n\n' + block.strip() + '\n')
    print('APPEND OLD:', fn)
