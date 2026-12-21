from pathlib import Path
p = Path(r'D:\eureka_agent\.trae\specs\f27-agent-cluster-tree\checklist.md')
s = p.read_text(encoding='utf-8')
s = s.replace(
    '| F6 C1-strict | **通过**：N=2000 combined p95 11.489ms ≤16.7ms；N=5000 28.184ms ≤33.3ms；heap <32MiB | `test_reports/f27/wp-f/F6_DECISION.md` + `bench.json` |',
    '| F6 C1-strict | **条件通过**：N=2000 combined p95 11.489ms ≤16.7ms；N=5000 28.184ms ≤33.3ms；heap <32MiB；Panel 50ms smoke，C1 60fps 全路径未证 | `test_reports/f27/wp-f/F6_DECISION.md` + `bench.json` |',
)
s = s.replace(
    '| WP-E 全路径 | **通过**：大 N 走 `ClusterTreeViewport` fallback，DOM 数受窗口约束；N=1001 mount/scroll 5.40/5.70ms | `test_reports/f27/final_tech/run3b_green_browser_merged.log` |',
    '| WP-E 全路径 | **条件通过**：大 N 走 `ClusterTreeViewport` fallback；Panel N=1001 dom=24/omitted=977/mount=142.10ms/scroll median=25.50ms（50ms smoke）；独立 Viewport 5.40/5.70ms | `test_reports/f27/b6/f6_panel_24.log` + `run3b...` |',
)
s = s.replace(
    'f27 机器闸门（F1–F6）已满足；**CP5 人类坐签未执行**。',
    'f27 机器闸门：F1–F5 真机满足；F6 基准通过、Panel 50ms smoke 通过、C1 60fps 全路径未证。**CP5 人类坐签未执行**。',
)
p.write_text(s, encoding='utf-8')
print('checklist f6 rows fixed')
