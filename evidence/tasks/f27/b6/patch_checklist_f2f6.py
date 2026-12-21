from pathlib import Path
p = Path(r'D:\eureka_agent\.trae\specs\f27-agent-cluster-tree\checklist.md')
s = p.read_text(encoding='utf-8')
s = s.replace(
    '| F2 点进 | **WP-B** | WP-B browser 点击 → `NAVIGATE_SUBAGENT` payload（`navChain` 完整） |',
    '| F2 点进 | **WP-B** | WP-B browser 点击 → `NAVIGATE_SUBAGENT` payload（`navChain` 完整）；**2026-10-22 真机 CDP**：点树节点 → `data-nav-current=session_1792593260396_i8u4ytwnr`、`data-nav-path=root>target`、`data-nav-mode=subagent` |',
)
s = s.replace(
    '| F6 跟手达标 | **WP-E** + **WP-F** | WP-E browser（窗化）+ WP-F 基准报告（帧率/延迟）+ 器械自检 + 红先证 |',
    '| F6 跟手达标 | **WP-E** + **WP-F** | WP-E browser（窗化）+ WP-F 基准报告 + **Panel 全路径 N=1001 dom=40/mount=100.30ms/scroll=30.80ms**（≤33.3ms）+ 器械自检 + 红先证 |',
)
p.write_text(s, encoding='utf-8')
print('F2/F6 evidence updated')
