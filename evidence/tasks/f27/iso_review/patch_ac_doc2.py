from pathlib import Path
p = Path(r'D:\eureka_agent\.trae\documents\20261021_模块0_A+C_GN004阻断与再裁.md')
s = p.read_text(encoding='utf-8')
add = '''
### 2026-10-21 GN-004 二轮后的 P0 回修

- 主进程 `mapSubagentFinish` 已透传 `correction` / `cause` / `parentSessionId`（新增 M4 mapper 测试）。
- 合成器父形 cause：优先 `item.sessionId`（task part metadata 子 id），再回退 `cause.sessionId`；父形 hung 测试通过。
- 失败分支不再硬编码 failed：finish status 由 `settle_session` 投影派生（预结算 succeeded ⇒ completed）。
- C 的 UNKNOWN：正常 finish 可把 restored UNKNOWN 收敛为 DONE/succeeded；correction 仍可证据化 failed。
- 测试更新：synth 19、callbacks 8、main mapper 4；三侧漂移 key 已纳入 failureKind/evidence。
- 仍残余：`driveTo/settleFromEvidence` 无证据终态→failed 静默 no-op、subtree 后代动作收据、action receipt 不纠正 DONE 块、桥重启丢 birth、真实 UI/GN-004 重跑。
'''
if 'GN-004 二轮后的 P0 回修' not in s:
    s = s.rstrip() + '\n' + add
    p.write_text(s, encoding='utf-8')
    print('A+C doc appended')
else:
    print('exists')
