import hashlib, os, shutil
root = r"D:\eureka_agent"
snap = os.path.join(root, "test_reports", "f24", "close_gap", "presnap")
os.makedirs(snap, exist_ok=True)
targets = [
 r"tests\contract\blackbox\test_blackbox_contract.py",
 r"modules\模块0_核适配层\test_u0_blackbox.py",
 r"modules\模块0_核适配层\test_u0_timing.py",
 r"tests\integration\test_gn004_chain.py",
 r"tests\integration\test_fault_injection.py",
 r"cherry-studio-v1.9\src\main\services\__tests__\EurekaInstanceLauncher.r8.test.ts",
 r"cherry-studio-v1.9\vitest.config.ts",
 r"cherry-studio-v1.9\src\main\services\__tests__\OpenCodeKernelManager.providersReadFailure.test.ts",
 r"modules\模块5_独立评测调度\agent_config\GN-004\GN-004_config.json",
 r"modules\模块5_独立评测调度\test_gn004_config.py",
 r"modules\模块5_独立评测调度\test_gn004_permissions.py",
]
import io
lines = []
for t in targets:
    src = os.path.join(root, t)
    if not os.path.exists(src):
        lines.append(t + " | MISSING"); continue
    flat = t.replace("\\", "__")
    dst = os.path.join(snap, flat)
    shutil.copy2(src, dst)
    h = hashlib.sha256(open(src, "rb").read()).hexdigest()
    lines.append(t + " | " + h)
io.open(os.path.join(snap, "MANIFEST.txt"), "w", encoding="utf-8").write("\n".join(lines))
print("\n".join(lines))
