# -*- coding: utf-8 -*-
"""P4 证据生成：presnap→current 统一 diff + final SHA256 + presnap 完整性核对。

只写 f24 证据目录（test_reports/f24/close_gap/），不改任何代码文件。
"""
import difflib
import hashlib
import pathlib

ROOT = pathlib.Path(r"D:\eureka_agent")
EVID = ROOT / "test_reports" / "f24" / "close_gap"
PRESNAP = EVID / "p4p5_presnap"

TARGETS = [
    ("a3_declaration.py", ROOT / "modules" / "模块3_控制面闸门" / "a3_declaration.py"),
    ("test_a3.py", ROOT / "modules" / "模块3_控制面闸门" / "test_a3.py"),
    ("test_madoka_compiler.py", ROOT / "modules" / "模块3_控制面闸门" / "test_madoka_compiler.py"),
]


def sha256(path: pathlib.Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def find_presnap(suffix: str) -> pathlib.Path:
    hits = [p for p in PRESNAP.iterdir() if p.is_file() and p.name.endswith("__" + suffix)]
    assert len(hits) == 1, f"presnap 副本定位不唯一：{suffix} -> {hits}"
    return hits[0]


def manifest_hash(name: str) -> str:
    text = (PRESNAP / "MANIFEST.txt").read_text(encoding="utf-8")
    for line in text.splitlines():
        if "|" not in line:
            continue
        path_part, hash_part = line.rsplit("|", 1)
        if path_part.strip().replace("\\", "/").endswith("/" + name):
            return hash_part.strip()
    raise AssertionError(f"MANIFEST 未登记：{name}")


rows = []
diff_parts = []
for name, cur in TARGETS:
    snap = find_presnap(name)
    h_snap, h_cur = sha256(snap), sha256(cur)
    m_hash = manifest_hash(name)
    snap_ok = h_snap == m_hash
    rows.append(f"{name}: presnap={h_snap} (MANIFEST核对={'OK' if snap_ok else 'MISMATCH'} vs {m_hash}) -> current={h_cur}")
    diff_parts.append(f"===== {name}  (presnap -> current) =====")
    diff_parts.extend(
        difflib.unified_diff(
            snap.read_text(encoding="utf-8").splitlines(),
            cur.read_text(encoding="utf-8").splitlines(),
            fromfile="presnap/" + name,
            tofile="current/" + name,
            lineterm="",
            n=2,
        )
    )
    diff_parts.append("")

(EVID / "p4_hashes.txt").write_text("\n".join(rows) + "\n", encoding="utf-8")
(EVID / "p4_code_diff.txt").write_text("\n".join(diff_parts) + "\n", encoding="utf-8")
print("\n".join(rows))
print("diff lines:", len("\n".join(diff_parts)))
