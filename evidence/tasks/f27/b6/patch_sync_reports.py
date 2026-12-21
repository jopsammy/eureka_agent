from pathlib import Path
p = Path(r'D:\eureka_agent\test_reports\f34\f34e\b6_live\REPORT.md')
s = p.read_text(encoding='utf-8')
s = s.replace('Python 27 logic / 35 D 回归 / 17 E 全绿', 'Python 28 logic / 36 D 回归 / 17 E 全绿')
p.write_text(s, encoding='utf-8')

p = Path(r'D:\eureka_agent\.trae\specs\f27-agent-cluster-tree\checklist.md')
s = p.read_text(encoding='utf-8')
s = s.replace(
    'N=1001 mount/scroll 5.40/5.70ms | `test_reports/f27/final_tech/run3b_green_browser_merged.log`',
    'N=1001 Panel dom=24/omitted=977/mount=142.10ms/scroll median=25.50ms（50ms smoke）；独立 Viewport 5.40/5.70ms | `test_reports/f27/b6/f6_panel_24.log` + `run3b...`',
)
p.write_text(s, encoding='utf-8')
print('reports synced')
