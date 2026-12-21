from pathlib import Path
files = [
    Path(r'D:\eureka_agent\.trae\specs\f27-agent-cluster-tree\checklist.md'),
    Path(r'D:\eureka_agent\.trae\specs\f27-agent-cluster-tree\note.md'),
    Path(r'D:\eureka_agent\.trae\specs\f27-agent-cluster-tree\tasks.md'),
    Path(r'D:\eureka_agent\current-note.md'),
]
for p in files:
    s = p.read_text(encoding='utf-8')
    s = s.replace(
        'CP3 B3 收口（IS3） | WP-F 基准 + 双通道全绿 | **条件闭合（2026-10-22：C1-strict build/layout 基准 + Panel 50ms smoke；Panel 60fps 全路径未证）**',
        'CP3 B3 收口（IS3） | WP-F 基准 + 双通道全绿 | **已闭合（2026-10-22：C1-strict build/layout + Panel N=1001 scroll median 16.10/16.40ms ≤16.7ms）**',
    )
    s = s.replace('| F6 C1-strict | **条件通过**：N=2000 combined p95 11.489ms ≤16.7ms；N=5000 28.184ms ≤33.3ms；heap <32MiB；Panel 50ms smoke，C1 60fps 全路径未证 |', '| F6 C1-strict | **通过**：N=2000 combined p95 11.489ms ≤16.7ms；N=5000 28.184ms ≤33.3ms；heap <32MiB；Panel N=1001 scroll median 16.10/16.40ms |')
    s = s.replace('| F6 C1-strict | **条件通过**：N=2000 combined p95 11.489ms ≤16.7ms；N=5000 28.184ms ≤33.3ms；heap <32MiB |', '| F6 C1-strict | **通过**：N=2000 combined p95 11.489ms ≤16.7ms；N=5000 28.184ms ≤33.3ms；heap <32MiB；Panel median 16.10/16.40ms |')
    s = s.replace('Panel 全路径 N=1001 dom=24/omitted=977/mount=142.10ms/scroll median=25.50ms（50ms smoke）', 'Panel 全路径 N=1001 dom=24/omitted=977/mount=96.30ms/scroll median=16.10/16.40ms')
    s = s.replace('F1–F5 真机 + F6 条件（60fps 全路径未证）', 'F1–F6 机器闸门满足')
    s = s.replace('F1–F5 真机 + F6 条件', 'F1–F6 机器闸门满足')
    s = s.replace('F6 基准通过、Panel 50ms smoke 通过、C1 60fps 全路径未证。', 'F6 C1-strict 基准 + Panel 全路径通过。')
    s = s.replace('F6 CP3 仍为**条件**（C1 build/layout + Panel 50ms smoke；C1 60fps 全路径未证）。', 'F6 CP3 = C1-strict build/layout + Panel N=1001 scroll median 16.10/16.40ms 通过。')
    p.write_text(s, encoding='utf-8')
print('F6 pass docs updated')
