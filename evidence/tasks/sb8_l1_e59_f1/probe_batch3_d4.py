# -*- coding: utf-8 -*-
"""F14d/SB8 · F-1 批3（D4）——runtime_ports.bridge_base() 优先 sidecar 实际口 探针。

对端 = 探针桥口寻址求值。手法：#7 变因对照（sidecar 在场 vs 缺席；记录口 vs 实际口）。

场景：offset=20000。谱期望口 = 8770+20000 = 28770；runtime 文件记录口 = 28770（旧主路径）；
      sidecar 实际口 = 28771（顺延）。绿判据：bridge_base() = sidecar 实际口 28771（≠ 记录口 28770）；
      缺席 sidecar → 回退记录口 28770（非主路径）。旧行为（红） = port('bridge') = 记录口 28770。
"""
import json
import os
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
LIB = os.path.join(ROOT, "test_reports", "lib")
sys.path.insert(0, LIB)

OFFSET = 20000
EXPECTED_PORT = 8770 + OFFSET  # 28770
ACTUAL_PORT = EXPECTED_PORT + 1  # 28771

tmpdir = tempfile.mkdtemp(prefix="sb8f1_b3_d4_")
sidecar = os.path.join(tmpdir, "bridge_instance.json")
runtime_file = os.path.join(tmpdir, "runtime_ports_test.json")

os.environ["EUREKA_SPECTRUM_OFFSET"] = str(OFFSET)
os.environ["EUREKA_BRIDGE_SIDECAR_PATH"] = sidecar
os.environ["EUREKA_RUNTIME_PORTS_FILE"] = runtime_file

# runtime 文件（记录口 = 期望口 28770，模拟「记录口≠实际口」的 F-2 形态）
with open(runtime_file, "w", encoding="utf-8") as f:
    json.dump({"instanceTag": f"dev-{OFFSET}", "ports": {"bridge": EXPECTED_PORT}}, f)

import runtime_ports as rp  # noqa: E402

# 1) sidecar 缺席
try:
    os.unlink(sidecar)
except OSError:
    pass
absent_actual = rp.discover_bridge()
absent_base = rp.bridge_base()

# 2) sidecar 在场（实际口 28771）
with open(sidecar, "w", encoding="utf-8") as f:
    json.dump(
        {"schemaVersion": "1.0.0", "ready": True, "bridgeHost": "127.0.0.1", "bridgePort": ACTUAL_PORT},
        f,
    )

actual = rp.discover_bridge()
base = rp.bridge_base()
legacy_base = f"http://127.0.0.1:{rp.port('bridge')}"  # 旧主路径（记录口优先）

counts = {
    "offset": OFFSET,
    "expectedPort": EXPECTED_PORT,
    "sidecarActualPort": ACTUAL_PORT,
    "absentDiscover": absent_actual,
    "absentBase": absent_base,
    "actual": actual,
    "base": base,
    "legacyBase": legacy_base,
}
print("[B3D4_COUNTS] " + json.dumps(counts, ensure_ascii=False, indent=2))

ok = (
    absent_actual is None
    and absent_base == f"http://127.0.0.1:{EXPECTED_PORT}"
    and actual == ACTUAL_PORT
    and base == f"http://127.0.0.1:{ACTUAL_PORT}"
)
print(f"[B3D4_MODE] green verdict={'PASS' if ok else 'FAIL'}")
sys.exit(0 if ok else 2)
