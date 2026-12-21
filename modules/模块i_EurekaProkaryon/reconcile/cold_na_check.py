#!/usr/bin/env python3
"""冷面状态声明的机判脚本（A0-COLD · F701 · 判据 FC-11；FULL-BUILD 组 B 更新）。

用途
----
1. 静态扫描 `modules/模块i_EurekaProkaryon/{session,aep,event,readmodel}` 是否
   import / 调用 `reconcile`（期望 0）——即「执行路径零依赖冷面」的可机判证据。
2. 校验 `COLD_NA_DECLARATION.md` 的机判字段存在且取值合法：
   - **未实现态**（`cold/consumer.py` 等缺失）：`cold_plane_status="N/A"`；
   - **实现态**（FULL-BUILD 组 B 落地后）：`cold_plane_status="IMPLEMENTED"`，
     且历史 `N/A` 原文必须**逐字节保留**（sha256 + 字节数复算）。
   两种状态都要求 `blocking_assertions=0` 与
   `metrics_impact={"M1":"none","M2":"none","M3":"none","M4":"none"}`。
3. 校验声明含 F0 复核义务（S-13）、BLOCKED 触发条件、四指标逐项论证。

输出（stdout，纯 JSON）
----------------------
    {"blocking_assertions": int, "imports_found": [...], "status": "PASS"|"FAIL",
     "checks": {...}, "scanned": {...}, "elapsed_ms": int, "timed_out": bool}

退出码
------
0 = PASS；1 = FAIL（断言不成立，含声明缺失/字段非法/依赖命中）；
2 = 不可预期前置错误或超墙（读文件失败、超时等；声明缺失按 FAIL=1 处理）。

约束
----
- 只读文件：不启实例、不发网络请求、不写任何文件。
- 代码级时间墙：整轮默认 ≤ 60s（`--deadline-s`）；单文件 ≤ 2MB；逐文件/逐条目检查 deadline。
- 纯注释行（strip 后以 `#` 开头）不计入命中：注释不可执行，不构成依赖。
- 目录不存在（如 `readmodel/` 尚未建立）记为 `missing_dirs`，不视为错误。
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
import time
from pathlib import Path

DEADLINE_DEFAULT_S = 60.0
MAX_FILE_BYTES = 2 * 1024 * 1024
MAX_LINES_PER_FILE = 200_000

SCAN_DIRS = ("session", "aep", "event", "readmodel")
EXCLUDE_DIR_PARTS = {"__pycache__", ".git", "node_modules", ".pytest_cache"}
SCAN_SUFFIXES = {".py"}

# 命中模式（顺序即分类）。注释行在匹配前被剔除。
HIT_PATTERNS = (
    (re.compile(r"^\s*import\s+[^\n#]*\breconcile\b"), "import"),
    (re.compile(r"^\s*from\s+\.*[\w.]*\breconcile\b"), "from-import"),
    (re.compile(r"\bimport_module\s*\([^)\n]*reconcile"), "importlib"),
    (re.compile(r"\b__import__\s*\([^)\n]*reconcile"), "dunder-import"),
    (re.compile(r"\breconcile\s*\.\s*[A-Za-z_]"), "attribute-call"),
)

FENCE_JSON = re.compile(r"```json\s*\n(.*?)```", re.S)
INLINE_STATUS = re.compile(r'cold_plane_status\s*=\s*"([^"]*)"')
INLINE_BLOCKING = re.compile(r"blocking_assertions\s*=\s*(-?\d+)")

FORBIDDEN_STATUS = {"done", "complete", "completed", "finished", "已完成", "完成", "pass", "ok", "yes"}
REQUIRED_METRICS = ("M1", "M2", "M3", "M4")

#: 实现态（FULL-BUILD 组 B）判定：冷面代码是否已落地
IMPLEMENTATION_FILES = (("cold", "store.py"), ("cold", "consumer.py"), ("reconcile", "reconcile.py"))

#: N/A 时代原文的历史保留锚（逐字节复算；append-only 证据）
HISTORY_HEADING = "# COLD_NA_DECLARATION · A0 真相冷面 `N/A` 声明"
HISTORY_SHA256 = "bf19678bf77272ea110339aa9f022f17ae4f2a79627aec90af5d36f674ae115e"
HISTORY_BYTES = 14836

REQUIRED_MARKERS = {
    "S-13（F0 复核义务）": "S-13",
    "BLOCKED 触发条件": "BLOCKED",
    "F0 复核": "F0",
}


class Deadline:
    """代码级时间墙：整轮 hard deadline + 单步剩余检查。"""

    def __init__(self, seconds: float) -> None:
        self.t0 = time.monotonic()
        self.limit = seconds

    def remaining(self) -> float:
        return self.limit - (time.monotonic() - self.t0)

    def expired(self) -> bool:
        return self.remaining() <= 0.0

    def elapsed_ms(self) -> int:
        return int((time.monotonic() - self.t0) * 1000)


def _read_text(path: Path, deadline: Deadline) -> str:
    """读文件；带 deadline 与大小上限。"""
    if deadline.expired():
        raise TimeoutError("deadline exceeded before reading %s" % path)
    size = path.stat().st_size
    if size > MAX_FILE_BYTES:
        raise ValueError("file too large: %s (%d bytes)" % (path, size))
    text = path.read_text(encoding="utf-8", errors="replace")
    if deadline.expired():
        raise TimeoutError("deadline exceeded while reading %s" % path)
    return text


def _strip_comment_lines(text: str) -> list[str]:
    lines = []
    for idx, line in enumerate(text.splitlines()[:MAX_LINES_PER_FILE], start=1):
        if line.lstrip().startswith("#"):
            lines.append((idx, ""))
        else:
            lines.append((idx, line))
    return lines


def scan_plane_imports(module_root: Path, deadline: Deadline) -> dict:
    """扫描执行/热/读面是否 import 或调用 reconcile。"""
    imports_found: list[dict] = []
    scanned_files: list[str] = []
    missing_dirs: list[str] = []
    bytes_scanned = 0

    for dirname in SCAN_DIRS:
        target = module_root / dirname
        if not target.is_dir():
            missing_dirs.append(dirname)
            continue
        for path in sorted(target.rglob("*")):
            if deadline.expired():
                raise TimeoutError("deadline exceeded while walking %s" % target)
            if not path.is_file() or path.suffix not in SCAN_SUFFIXES:
                continue
            if any(part in EXCLUDE_DIR_PARTS for part in path.parts):
                continue
            text = _read_text(path, deadline)
            bytes_scanned += len(text.encode("utf-8", errors="replace"))
            rel = path.relative_to(module_root).as_posix()
            scanned_files.append(rel)
            for lineno, line in _strip_comment_lines(text):
                if not line:
                    continue
                for pattern, kind in HIT_PATTERNS:
                    if pattern.search(line):
                        imports_found.append(
                            {
                                "path": rel,
                                "line": lineno,
                                "kind": kind,
                                "snippet": line.strip()[:200],
                            }
                        )
                        break

    return {
        "imports_found": imports_found,
        "scanned_files": scanned_files,
        "missing_dirs": missing_dirs,
        "bytes_scanned": bytes_scanned,
    }


def _find_machine_block(text: str) -> tuple[dict | None, str | None]:
    """取含 cold_plane_status 的 ```json 块。"""
    blocks = FENCE_JSON.findall(text)
    for block in blocks:
        try:
            payload = json.loads(block)
        except json.JSONDecodeError:
            continue
        if isinstance(payload, dict) and "cold_plane_status" in payload:
            return payload, None
    return None, "未找到含 cold_plane_status 的 ```json 机判字段块"


def _implementation_present(module_root: Path) -> bool:
    return all((module_root / part / name).is_file() for part, name in IMPLEMENTATION_FILES)


def validate_declaration(
    decl_path: Path, deadline: Deadline, *, expected_status: str = "N/A"
) -> dict:
    """校验 COLD_NA_DECLARATION.md 的机判字段与必备段落（N/A / IMPLEMENTED 双态）。"""
    result = {
        "path": str(decl_path),
        "exists": decl_path.is_file(),
        "expected_status": expected_status,
        "field_errors": [],
        "marker_errors": [],
        "fields": None,
    }
    if not result["exists"]:
        result["field_errors"].append("声明文件不存在")
        return result

    text = _read_text(decl_path, deadline)

    payload, err = _find_machine_block(text)
    if err:
        result["field_errors"].append(err)
    else:
        result["fields"] = payload
        status = payload.get("cold_plane_status")
        if not isinstance(status, str) or status.strip() != expected_status:
            result["field_errors"].append(
                'cold_plane_status 必须为字符串 "%s"，实际 = %r' % (expected_status, status)
            )
        elif status.strip().lower() in FORBIDDEN_STATUS:
            result["field_errors"].append('cold_plane_status 不得写成完成态（%r）' % (status,))

        blocking = payload.get("blocking_assertions")
        if isinstance(blocking, bool) or not isinstance(blocking, int):
            result["field_errors"].append(
                "blocking_assertions 必须为整数，实际 = %r" % (blocking,)
            )
        elif blocking != 0:
            result["field_errors"].append(
                "blocking_assertions 必须为 0，实际 = %r" % (blocking,)
            )

        impact = payload.get("metrics_impact")
        if not isinstance(impact, dict):
            result["field_errors"].append("metrics_impact 必须为对象，实际 = %r" % (impact,))
        else:
            if tuple(sorted(impact.keys())) != tuple(sorted(REQUIRED_METRICS)):
                result["field_errors"].append(
                    "metrics_impact 键必须恰为 M1..M4，实际 = %r" % (sorted(impact.keys()),)
                )
            for key in REQUIRED_METRICS:
                if impact.get(key) != "none":
                    result["field_errors"].append(
                        'metrics_impact["%s"] 必须为 "none"，实际 = %r' % (key, impact.get(key))
                    )

    inline_status = INLINE_STATUS.search(text)
    if not inline_status or inline_status.group(1).strip() != expected_status:
        result["field_errors"].append(
            '缺少人读行 `cold_plane_status="%s"`' % expected_status
        )

    if expected_status == "IMPLEMENTED":
        # 历史 `N/A` 原文必须逐字节保留（append-only，不删除原文）
        raw = decl_path.read_bytes()
        marker = HISTORY_HEADING.encode("utf-8")
        index = raw.find(marker)
        if index < 0:
            result["field_errors"].append("缺少历史原文（N/A 声明标题未保留）")
        else:
            history = raw[index:]
            digest = hashlib.sha256(history).hexdigest()
            result["history"] = {
                "bytes": len(history),
                "sha256": digest,
                "expected_bytes": HISTORY_BYTES,
                "expected_sha256": HISTORY_SHA256,
                "preserved": len(history) == HISTORY_BYTES and digest == HISTORY_SHA256,
            }
            if not result["history"]["preserved"]:
                result["field_errors"].append(
                    "历史 N/A 原文未逐字节保留（sha256/bytes 不匹配）"
                )

    inline_blocking = INLINE_BLOCKING.search(text)
    if not inline_blocking or int(inline_blocking.group(1)) != 0:
        result["field_errors"].append("缺少人读行 `blocking_assertions=0`")

    for label, marker in REQUIRED_MARKERS.items():
        if marker not in text:
            result["marker_errors"].append("缺少必备标记：%s（`%s`）" % (label, marker))

    for key in REQUIRED_METRICS:
        if not re.search(r"\b%s\b" % key, text):
            result["marker_errors"].append("缺少指标 %s 的逐项论证" % key)

    return result


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="A0-COLD N/A 声明机判（FC-11）")
    parser.add_argument("--deadline-s", type=float, default=DEADLINE_DEFAULT_S)
    parser.add_argument(
        "--module-root",
        default=str(Path(__file__).resolve().parent.parent),
        help="模块根（默认 = 本脚本上级目录）",
    )
    parser.add_argument(
        "--declaration",
        default=str(Path(__file__).resolve().parent / "COLD_NA_DECLARATION.md"),
    )
    args = parser.parse_args(argv)

    deadline = Deadline(args.deadline_s)
    module_root = Path(args.module_root).resolve()
    decl_path = Path(args.declaration).resolve()
    implementation_present = _implementation_present(module_root)
    expected_status = "IMPLEMENTED" if implementation_present else "N/A"

    report = {
        "blocking_assertions": 0,
        "imports_found": [],
        "status": "FAIL",
        "cold_plane_status": expected_status,
        "implementation_present": implementation_present,
        "checks": {},
        "scanned": {},
        "declaration": {},
        "elapsed_ms": 0,
        "timed_out": False,
        "deadline_s": args.deadline_s,
    }

    try:
        scan = scan_plane_imports(module_root, deadline)
        report["imports_found"] = scan["imports_found"]
        report["scanned"] = {
            "module_root": str(module_root),
            "dirs": list(SCAN_DIRS),
            "files": scan["scanned_files"],
            "file_count": len(scan["scanned_files"]),
            "missing_dirs": scan["missing_dirs"],
            "bytes_scanned": scan["bytes_scanned"],
        }
        decl = validate_declaration(decl_path, deadline, expected_status=expected_status)
        report["declaration"] = decl

        imports_ok = len(scan["imports_found"]) == 0
        decl_ok = decl["exists"] and not decl["field_errors"] and not decl["marker_errors"]

        report["checks"] = {
            "no_reconcile_dependency": imports_ok,
            "declaration_machine_fields_valid": decl_ok,
            "declaration_exists": decl["exists"],
        }
        report["blocking_assertions"] = sum(
            1 for value in report["checks"].values() if value is False
        )
        report["status"] = "PASS" if report["blocking_assertions"] == 0 else "FAIL"
        exit_code = 0 if report["status"] == "PASS" else 1

    except TimeoutError as exc:
        report["timed_out"] = True
        report["status"] = "FAIL"
        report["checks"] = {"time_wall": False}
        report["error"] = str(exc)
        report["blocking_assertions"] = 1
        exit_code = 2
    except Exception as exc:  # 前置错误（声明不可解析 / 文件不可读等）
        report["status"] = "FAIL"
        report["error"] = "%s: %s" % (type(exc).__name__, exc)
        report["checks"] = {"precondition": False}
        report["blocking_assertions"] = 1
        exit_code = 2

    report["elapsed_ms"] = deadline.elapsed_ms()
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return exit_code


if __name__ == "__main__":
    sys.exit(main())
