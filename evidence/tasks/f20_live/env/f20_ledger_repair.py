# -*- coding: utf-8 -*-
"""F20: 修复 submission_events.jsonl 的双写竞态行（f20b63-gov-1yoe3h seq6 重号）。

- 唯一异常 = (id,seq) 重复 1 对：line1377 recovery_required(seq6, 14:26:49, madoka)
  vs line1387 execution_failed(seq6, 14:28:39, governance_agent, 迟到写者)。
- 修复 = line1387 按设计序重建: sequence 6->7, expected_version 5->6
  （_TRANSITIONS: recovery_required -> execution_failed 为设计径；两事件均保留）。
- 配方: 整档备份 + 逐字隔离原始行入 quarantine + 复载验证（前例 f20w3b）。
"""
import hashlib
import json
import os
import shutil
import sys

sys.stdout.reconfigure(encoding="utf-8")

DATA = r"d:\eureka_agent\modules\模块3_控制面闸门\data"
P = os.path.join(DATA, "submission_events.jsonl")
BAK = os.path.join(DATA, "submission_events.jsonl.bak-20261007-f20b63")
QUA = os.path.join(DATA, "submission_events.quarantine_20261007_f20b63-gov-1yoe3h.jsonl")
TMP = P + ".tmp_f20repair"

TARGET_ID = b"f20b63-gov-1yoe3h"
TARGET_TS = b"2026-10-07T14:28:39.193459+08:00"


def sha256(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest().upper()


raw = open(P, "rb").read()
before = sha256(P)
print("before sha256:", before[:16], "... size:", len(raw))

lines = raw.split(b"\n")
# 末尾若有空串（尾随 \n），保持
trailing_empty = lines and lines[-1] == b""
body = lines[:-1] if trailing_empty else lines
print("rows:", len(body))

# 定位目标行（含 TARGET_ID 与 TARGET_TS 且 event_type=execution_failed）
hits = [i for i, ln in enumerate(body) if TARGET_ID in ln and TARGET_TS in ln]
assert len(hits) == 1, "expect exactly 1 target row, got %s" % hits
idx = hits[0]
orig = body[idx]
assert b'"event_type": "execution_failed"' in orig, "target row type mismatch"

# 断言唯一性与当前值
assert orig.count(b'"sequence": 6') == 1, "sequence occurrences"
assert orig.count(b'"expected_version": 5') == 1, "expected_version occurrences"

fixed = orig.replace(b'"sequence": 6', b'"sequence": 7', 1).replace(
    b'"expected_version": 5', b'"expected_version": 6', 1)

# 隔离原始行（原文保真）
with open(QUA, "wb") as f:
    f.write(orig + b"\n")

# 备份整档
shutil.copy2(P, BAK)

# 重写
body[idx] = fixed
out = b"\n".join(body) + (b"\n" if trailing_empty else b"")
with open(TMP, "wb") as f:
    f.write(out)
os.replace(TMP, P)

after = sha256(P)
print("after  sha256:", after[:16], "... size:", len(out))
print("backup:", BAK)
print("quarantine(original row):", QUA)

# ---- 复载验证 ----
sys.path.insert(0, r"d:\eureka_agent\modules")
from 模块3_控制面闸门.submission_store import SubmissionStore  # noqa: E402

try:
    s = SubmissionStore()
    snap = s.snapshot("f20b63-gov-1yoe3h")
    print("LOAD OK; f20b63 status=%s version=%s" % (snap.get("status"), snap.get("version")))
except Exception as e:  # noqa: BLE001
    print("LOAD FAIL:", type(e).__name__, str(e)[:300])
    raise SystemExit(2)

# ---- 重扫 (id,seq) 重复 ----
from collections import defaultdict  # noqa: E402

by = defaultdict(list)
for i, ln in enumerate(open(P, encoding="utf-8"), 1):
    ln = ln.strip()
    if not ln:
        continue
    j = json.loads(ln)
    by[(j.get("submission_id"), j.get("sequence"))].append(i)
dups = {k: v for k, v in by.items() if len(v) > 1}
print("dup (id,seq) pairs after repair:", len(dups), dups if dups else "")
