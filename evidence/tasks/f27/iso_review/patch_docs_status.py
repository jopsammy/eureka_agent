from pathlib import Path
p = Path(r'D:\eureka_agent\.trae\documents\20261021_模块0_A+C_GN004阻断与再裁.md')
s = p.read_text(encoding='utf-8')
s = s.replace('status: "修复中"', 'status: "已完成"')
s = s.replace(
    '- 仍残余：`driveTo/settleFromEvidence` 无证据终态→failed 静默 no-op、subtree 后代动作收据、action receipt 不纠正 DONE 块、桥重启丢 birth、真实 UI/GN-004 重跑。',
    '- 两项 P0 已闭环：A finish status 完整映射；C 无证据终态→failed 默认 fail-loud（显式 allowTerminalNoop 才 no-op）。GN-004 终审 = CAUTION-PASS。\n- 残余：subtree 后代动作收据、action receipt 不纠正 DONE 块、桥重启丢 birth、真实 UI/桥、F4/F6/F34、s0601 账本。'
)
p.write_text(s, encoding='utf-8')

p = Path(r'D:\eureka_agent\.trae\documents\20261021_模块0_subagent_state_110动作收据契约.md')
s = p.read_text(encoding='utf-8')
s = s.replace('status: "修复中"', 'status: "已完成"')
s = s.replace('待 GN-004 复审', 'GN-004 终审 CAUTION-PASS（两项 P0 已闭环）')
p.write_text(s, encoding='utf-8')
print('docs status updated')
