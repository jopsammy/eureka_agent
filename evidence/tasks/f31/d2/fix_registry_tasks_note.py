# -*- coding: utf-8 -*-
"""修复 here-string 管道导致的 mojibake（registry / tasks / note 三处登记）。"""
BASE = r'D:/eureka_agent'

# ---- 1. registry repair ----
reg = BASE + '/test_reports/instances/OFFSET_REGISTRY.md'
lines = open(reg, encoding='utf-8').read().split('\n')
kept = [l for l in lines if not l.startswith('| 33')]
row = ('| 33 | dev 隔离实例（f31 D2 引导切除验证） | f31（B2 执行批） | **已释放** | '
       '2026-10-19 02:36（实际；前一登记时间 23:45 为笔误） | 2026-10-19 05:22 | '
       '两次拉起：首起 02:36 被工具超时连带终止；二起 02:43 成功并存活至释放。'
       '计划端口：vite 5206 / cdp 9366 / api 23366（领用前 BIND_OK）；共享核 4096 + 共享桥 8770（attach）。'
       '按自起 vite owner 31960 `/T` 受控终止（三口 LISTENING 清零；TIME_WAIT 自然消退）；'
       '共享核 4096 与 f24 dev-11（5184/9344）未受扰；'
       '**共享桥 8770 收尾发现 DOWN（见 f31/d2/incident_bridge_8770.md；未自行重启）**。'
       '数据落点 test_reports/instances/dev-33/ |')
open(reg, 'w', encoding='utf-8').write('\n'.join([x for x in (kept + [row]) if x != '']) + '\n')
print('registry repaired (dropped old 33 rows, wrote 1 consolidated row)')

# ---- 2. tasks repair ----
tp = BASE + '/.trae/specs/f31-architecture-audit/tasks.md'
L = open(tp, encoding='utf-8').read().split('\n')
row_exec = ('| L3-D2-EXEC | B2 | f31 L1（内联，非subagent） | D2 执行：Router.tsx 引导门切除 + LIVE RED/GREEN + 核侧检索 | '
            '已放行方案（b）；offset-33 fresh 实例 | `Router.tsx`（post-SHA256 `8F4B86…3A69`）+ `test_reports/f31/d2/**` | '
            '`test_reports/f31/snapshots/d2_pre/` | 快照回滚 | f31 L1（内联，非subagent） | 已完成（RED/GREEN/核侧命中；实例已释放） |')
rev15 = ('> **修订记录 v15（2026-10-19，D2 执行完成）**：Router.tsx 引导门切除落地（4 处；post-SHA256 `8F4B86…3A69`）；'
         'LIVE RED→GREEN 两跑 + 核侧命中（session `ses_eaf1c6fa1ffehrK0nVaxM48BVh`）；offset-33 实例已释放；变更档第五章已回填。'
         '**共享桥 8770 当前 DOWN**（收尾发现；按 §4.15 未自行重启，已上报协调——见 `test_reports/f31/d2/incident_bridge_8770.md`）。'
         'P1-A1/B1 按「不适则另批」暂缓。仅改本支线目录。')
out = []
done_exec = False
done_rev = False
for ln in L:
    if ln.startswith('| L3-D2-EXEC |'):
        if not done_exec:
            out.append(row_exec)
            done_exec = True
        continue
    if ln.startswith('> **修订记录 v14') and not done_rev:
        out.append(ln)
        out.append(rev15)
        done_rev = True
        continue
    out.append(ln)
open(tp, 'w', encoding='utf-8').write('\n'.join(out))
print('tasks exec/rev:', done_exec, done_rev)

# ---- 3. note repair ----
npm = BASE + '/.trae/specs/f31-architecture-audit/note.md'
L = open(npm, encoding='utf-8').read().split('\n')
rev10 = ('> **修订记录 v10（2026-10-19，D2 执行完成登记）**：Router.tsx 引导门切除（post `8F4B86…`）；'
         'LIVE RED→GREEN + 核侧命中；offset-33 实例释放；**共享桥 8770 DOWN（待协调恢复）**；P1-A1/B1 暂缓另批。'
         '③/⑥ 同步。仅改本支线目录。')
cont_new = ('- **二轮裁定后的接续（2026-10-18 / 更新 10-19）**：① **T6 切除裁定**（A/B/C 三案待选，`exec_t6_cherry_route.md`）'
            '② **D2 执行 = 已完成（2026-10-19）**（Router.tsx 引导门已切；RED→GREEN+核侧命中；证据 `test_reports/f31/d2/**`）'
            '③ **P1-A1/B1 深审**（立案完成；枚举批暂缓另批）'
            '④ **共享桥 8770 恢复**（收尾发现 DOWN；按 §4.15 待主线程协调；`incident_bridge_8770.md`）'
            '⑤ **D3 执行批**（方案档在案待放行）⑥ **C-03 收口**；GN-004 T2/T3 由主线程拉起。')
add3 = ('**D2 执行完成（2026-10-19）**：引导门切除落地（`Router.tsx`：删两 imports/hook/早退门；post-SHA256 `8F4B86…`；D5b 守卫未触）；'
        '**LIVE RED**（旧码 fresh：onboarding/textarea=0/NO_TEXTAREA）→ **GREEN**（新码：mainUi/textarea×2/FILLED+ENTER_SENT/键仍 null）→ '
        '**核侧命中**（session `ses_eaf1c6fa1ffehrK0nVaxM48BVh`）；offset-33 实例已受控释放。'
        '**收尾新发现：共享桥 8770 DOWN**（按 §4.15 未自行重启，已上报协调）。')
out = []
done_rev = False
done_cont = False
done_3 = False
for ln in L:
    if ln.startswith('> **修订记录 v9') and not done_rev:
        out.append(ln)
        out.append(rev10)
        done_rev = True
        continue
    if ln.startswith('- **二轮裁定后的接续（2026-10-18）**') and not done_cont:
        out.append(cont_new)
        done_cont = True
        continue
    if ln.startswith('支线 spec 已成型') and not done_3:
        out.append(ln + add3)
        done_3 = True
        continue
    out.append(ln)
open(npm, 'w', encoding='utf-8').write('\n'.join(out))
print('note rev/cont/3:', done_rev, done_cont, done_3)
