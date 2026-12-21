"""F701-a V2 1.1.0 public 收尾 —— 前后快照（只读 public；证据写 test_reports）。

用法：
  python test_reports/f701a/s0601_w17_run_start_seq/finish_snapshot.py --phase pre
  python test_reports/f701a/s0601_w17_run_start_seq/finish_snapshot.py --phase post

判据：只读取 public/schema/terminal/*，不写 public、不写 .eureka、不写 modules。
pre 阶段额外把改前 CHANGELOG 字节复制到证据目录（回滚源，逐字）。
退出码：0 = 快照写出成功；1 = 环境不符（目录不存在等）。
"""
from __future__ import annotations

import argparse
import datetime
import hashlib
import json
import pathlib
import shutil
import sys

REPO = pathlib.Path(__file__).resolve().parents[3]
TERM = REPO / "public" / "schema" / "terminal"
PYC_DIR = TERM / "__pycache__"
PYC = PYC_DIR / "validate_contract.cpython-313.pyc"
OUT = REPO / "test_reports" / "f701a" / "s0601_w17_run_start_seq" / "evidence" / "finish_20261117"


def sha256(path: pathlib.Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def snapshot() -> dict:
    files: dict[str, dict] = {}
    for path in sorted(TERM.glob("*")):
        if path.is_file():
            files[path.name] = {"sha256": sha256(path), "size": path.stat().st_size}
    pyc = None
    if PYC.is_file():
        pyc = {
            "path": PYC.relative_to(REPO).as_posix(),
            "sha256": sha256(PYC),
            "size": PYC.stat().st_size,
        }
    return {
        "captured_at_local": datetime.datetime.now().astimezone().isoformat(timespec="seconds"),
        "terminal_dir": "public/schema/terminal",
        "files": files,
        "pyc": pyc,
        "pycache_dirs_under_public": sorted(
            p.relative_to(REPO).as_posix() for p in (REPO / "public").rglob("__pycache__")
        ),
    }


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--phase", choices=["pre", "post"], required=True)
    args = ap.parse_args()

    if not TERM.is_dir():
        print(f"FAIL: terminal dir missing: {TERM}")
        return 1
    OUT.mkdir(parents=True, exist_ok=True)
    data = snapshot()
    data["phase"] = args.phase

    if args.phase == "pre":
        src = TERM / "CHANGELOG.md"
        dst = OUT / "pre_CHANGELOG.md"
        shutil.copyfile(src, dst)
        data["rollback_source"] = {
            "path": dst.relative_to(REPO).as_posix(),
            "sha256": sha256(dst),
            "size": dst.stat().st_size,
            "note": "改前 CHANGELOG 字节；回滚 = 直接回拷到 public/schema/terminal/CHANGELOG.md",
        }

    out = OUT / f"{args.phase}_state.json"
    out.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({"phase": args.phase, "out": out.relative_to(REPO).as_posix(),
                      "files": len(data["files"]), "pyc": bool(data["pyc"]),
                      "pycache_dirs": len(data["pycache_dirs_under_public"])}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
