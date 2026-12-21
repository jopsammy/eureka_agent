p = r'D:\eureka_agent\current-note.md'
s = open(p, encoding='utf-8').read()
i = s.find('A+C')
j = s.find('**仍未闭合**', i)
new = '**A+C 已实现并真实复验显示，但 GN-004 复审 = BLOCKED**：真实终止后 bucket=terminated（`live_tree_panel_after_terminate.png`），但 A 未覆盖 cancelReason 后于 idle；C 的动作收据 `remove` 绕过终态不可逆契约。再裁档 = [20261021_模块0_A+C_GN004阻断与再裁.md](file:///d:/eureka_agent/.trae/documents/20261021_模块0_A+C_GN004阻断与再裁.md)（A 契约化 / B 延迟收口 / C 保留 / D 暂接受）。37 browser + 14 Python + typecheck 0 仍成立。'
assert i >= 0 and j > i
s = s[:i] + new + s[j:]
open(p, 'w', encoding='utf-8').write(s)
print('updated')
