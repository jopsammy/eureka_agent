import hashlib, os, shutil, io
root = r"D:\eureka_agent"
snap = os.path.join(root, "test_reports", "f24", "close_gap", "p4p5_presnap")
os.makedirs(snap, exist_ok=True)
targets = [
 r"modules\模块3_控制面闸门\a3_declaration.py",
 r"modules\模块3_控制面闸门\test_a3.py",
 r"modules\模块3_控制面闸门\test_madoka_compiler.py",
 r"modules\模块3_控制面闸门\u3_control_plane_gate.py",
 r"modules\模块0_核适配层\u0_governance_consumer.py",
 r"modules\模块0_核适配层\test_u0_governance_submission.py",
 r"modules\模块2_状态投影引擎\test_u2_write_before_decision.py",
 r"modules\模块5_独立评测调度\agent_config\GN-004\GN-004_config.json",
 os.path.join(os.path.expanduser("~"), ".config", "opencode", "opencode.json"),
]
lines = []
for t in targets:
    src = t if os.path.isabs(t) else os.path.join(root, t)
    if not os.path.exists(src):
        lines.append(t + " | MISSING"); continue
    flat = t.replace("\\", "__").replace(":", "_")
    dst = os.path.join(snap, flat)
    shutil.copy2(src, dst)
    h = hashlib.sha256(open(src, "rb").read()).hexdigest()
    lines.append(t + " | " + h)
io.open(os.path.join(snap, "MANIFEST.txt"), "w", encoding="utf-8").write("\n".join(lines))
print("\n".join(lines))
