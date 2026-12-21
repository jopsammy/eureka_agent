from pathlib import Path
files = [
    Path(r'D:\eureka_agent\.trae\specs\f27-agent-cluster-tree\checklist.md'),
    Path(r'D:\eureka_agent\.trae\specs\f27-agent-cluster-tree\note.md'),
    Path(r'D:\eureka_agent\.trae\specs\f27-agent-cluster-tree\tasks.md'),
    Path(r'D:\eureka_agent\test_reports\f27\wp-f\F6_DECISION.md'),
    Path(r'D:\eureka_agent\current-note.md'),
]
for p in files:
    s = p.read_text(encoding='utf-8')
    s = s.replace('CP3 B3 收口（IS3） | WP-F 基准 + 双通道全绿 | **已闭合（2026-10-22：F6 C1-strict + Panel 全路径 scroll median 24.80ms）**', 'CP3 B3 收口（IS3） | WP-F 基准 + 双通道全绿 | **条件闭合（2026-10-22：C1-strict build/layout 基准 + Panel 50ms smoke；Panel 60fps 全路径未证）**')
    s = s.replace('F1–F6 机器闸门满足', 'F1–F5 真机 + F6 基准/ Panel smoke（F6 60fps 全路径未证）')
    s = s.replace('F1-F6 机器闸门满足', 'F1–F5 真机 + F6 基准/ Panel smoke（F6 60fps 全路径未证）')
    s = s.replace('**F6（C1-strict）= 通过**（build/layout p95 + Panel 大 N 全路径 smoke；Panel scroll median 24.80ms（3 次中位数），属负载敏感，仍需人类坐签终审）。', '**F6（C1-strict）= 条件通过**：build/layout p95 通过；Panel 全路径为 50ms smoke（约 20fps 级），**未证明 C1 60fps 全路径**；仍需人类坐签终审。')
    s = s.replace('Panel 全路径 N=1001 dom=40/mount=100.30ms/scroll median=24.80ms**（Panel smoke <50ms；C1 p95 由 WP-F 基准判定）', 'Panel 全路径 N=1001 dom=24/omitted=977/mount=142.10ms/scroll median=25.50ms**（Panel smoke <50ms；C1 p95 由 WP-F 基准判定）')
    s = s.replace('Panel 全路径 N=1001（dom=40/mount=99.20ms/scroll median=24.80ms）', 'Panel 全路径 N=1001（dom=24/omitted=977/mount=142.10ms/scroll median=25.50ms；50ms smoke）')
    s = s.replace('N=1001 dom=40 / mount=100.30ms / scroll=24.80ms', 'N=1001 dom=24 / omitted=977 / mount=142.10ms / scroll median=25.50ms（50ms smoke）')
    p.write_text(s, encoding='utf-8')
print('conditional F6 docs updated')
