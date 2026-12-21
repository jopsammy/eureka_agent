#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""f38 W8 D6=C1: RT-U-19 producer (real restore, CUI-E-202 accepted).

Reproduces the real restore-with-missing-blob path (the same product exercise as
``executable.rt_u_19``) and evaluates the D6=C1-aligned clause:

    false_recovery==0 and (restore_success==1 or err_code=='CUI-E-202' or err_9xx==1)
    and neighbor_md5_unchanged==true

Product is UNCHANGED; only the scenario clause was aligned (CUI-E-202 = cas_miss,
HTTP 409, retry=no, per cui/errors.py). Writes the registry evidence fixture.
Exit 0 iff the clause holds (PASS fixture written).
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
MODULE_ROOT = os.path.join(PROJECT_ROOT, "modules", "模块14_崔判官系统")
if MODULE_ROOT not in sys.path:
    sys.path.insert(0, MODULE_ROOT)


def _progress(line):
    path = os.environ.get("TEST_WALL_PROGRESS_FILE")
    if not path:
        return
    try:
        with open(path, "a", encoding="utf-8") as fh:
            fh.write(line + "\n")
            fh.flush()
    except OSError:
        pass


def _md5(data):
    return hashlib.md5(data).hexdigest()


def _write_json(path, obj):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(obj, fh, ensure_ascii=False, indent=2, sort_keys=True)
        fh.flush()
    os.replace(tmp, path)


def main(argv=None):
    parser = argparse.ArgumentParser(description="RT-U-19 real restore producer (D6=C1)")
    parser.add_argument("--evidence-root", default=os.path.join(MODULE_ROOT, "evidence", "oracle"))
    parser.add_argument("--mirror-dir", default=HERE)
    args = parser.parse_args(argv)

    import cui.api as api
    from cui.types import HostEvent

    _progress("PROGRESS %s" % json.dumps({"phase": "start"}))
    tmp = tempfile.mkdtemp(prefix="f38-rt-u-19-")
    workspace = os.path.join(tmp, "wt")
    data_dir = os.path.join(tmp, "data")
    os.makedirs(workspace)
    try:
        with open(os.path.join(workspace, "victim.txt"), "wb") as h:
            h.write(b"v1")
        with open(os.path.join(workspace, "neighbor.txt"), "wb") as h:
            h.write(b"keep")

        runtime = api.create_runtime(
            workspace=workspace, data_dir=data_dir, backend="fs",
            attach=True, enable_write_lock=False,
        )
        try:
            runtime.ingest(HostEvent(
                event_type="fs.changed", ts="1", source="watcher", source_seq=1,
                workspace_id="ws",
                payload={"path": "victim.txt", "op": "change", "data": b"v1"},
                attribution="in_band", idempotency_key="u19-1",
            ))
            cp1 = runtime.checkpoint("cp1")
            cp1_ref = runtime.runtime.publisher.root_ref
            cp1_entry = runtime.tree.get(cp1_ref, "victim.txt") or {}
            blob_oid = str(cp1_entry.get("object_oid") or "")
            with open(os.path.join(workspace, "victim.txt"), "wb") as h:
                h.write(b"v2")
            runtime.ingest(HostEvent(
                event_type="fs.changed", ts="2", source="watcher", source_seq=2,
                workspace_id="ws",
                payload={"path": "victim.txt", "op": "change", "data": b"v2",
                         "before": b"v1"},
                attribution="in_band", idempotency_key="u19-2",
            ))
            runtime.checkpoint("cp2")
        finally:
            runtime.close()

        blob_path = os.path.join(data_dir, "objects", blob_oid[:2], blob_oid)
        if not os.path.isfile(blob_path):
            raise RuntimeError("checkpoint_blob_missing_before_injection")
        os.remove(blob_path)

        runtime = api.create_runtime(
            workspace=workspace, data_dir=data_dir, backend="fs",
            attach=True, enable_write_lock=False,
        )
        try:
            control = api.create_control(runtime)
            receipt = control.restore({
                "v": "eureka.restore.intent/1",
                "request_id": "u19",
                "checkpoint_ref": {"seq": 1, "root": cp1.root},
            })
        finally:
            runtime.close()

        with open(os.path.join(workspace, "victim.txt"), "rb") as h:
            victim = h.read()
        with open(os.path.join(workspace, "neighbor.txt"), "rb") as h:
            neighbor = h.read()

        status = str(receipt.get("status") or "")
        conflict = list(receipt.get("conflict") or [])
        err_code = str(conflict[0].get("reason")) if conflict else None
        restore_success = 1 if status == "applied" else 0
        err_9xx = 1 if err_code and err_code.startswith("CUI-E-9") else 0
        restored_v1 = _md5(victim) == _md5(b"v1")
        false_recovery = int(restored_v1 != (status == "applied"))
        neighbor_unchanged = _md5(neighbor) == _md5(b"keep")

        ok = (false_recovery == 0
              and (restore_success == 1 or err_code == "CUI-E-202" or err_9xx == 1)
              and neighbor_unchanged)
        red = (false_recovery != 0)
        detail = ("status=%s err_code=%s restore_success=%d err_9xx=%d "
                  "false_recovery=%d neighbor_unchanged=%s ruling=D6=C1"
                  % (status, err_code, restore_success, err_9xx,
                     false_recovery, neighbor_unchanged))
        fixture = {
            "case_id": "RT-U-19",
            "assertion_id": "RT-U-19-a2",
            "passed": bool(ok and not red),
            "detail": detail,
            "reason": "all_measurable_clauses_true" if ok else "measurable_clause_false",
            "red": {"passed": bool(red), "detail": "counterfactual: false recovery claimed"},
            "green": {"passed": bool(ok), "detail": detail},
            "selfcheck": {"observation_occurred": True, "witness": {
                "functions": ["CuiRuntime.restore", "WorkspaceRuntime.reverse_deltas_at_target"],
                "files": ["victim.txt", "neighbor.txt"],
                "observed": {"status": status, "err_code": err_code,
                             "restore_success": restore_success, "err_9xx": err_9xx,
                             "false_recovery": false_recovery,
                             "neighbor_unchanged": neighbor_unchanged}}},
            "evidence": {"status": status, "err_code": err_code,
                         "restore_success": restore_success, "err_9xx": err_9xx,
                         "false_recovery": false_recovery,
                         "neighbor_unchanged": neighbor_unchanged,
                         "ruling": "D6=C1"},
            "generated_by": "f38.w8_b2_redteam.gen_rt_u_19",
            "generated_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        }
        out = os.path.join(args.evidence_root, "RT-U-19", "RT-U-19-a2.json")
        _write_json(out, fixture)
        _write_json(os.path.join(args.mirror_dir, "rt_u_19_result.json"),
                    {"fixture_path": out, "fixture": fixture})
        _progress("PROGRESS %s" % json.dumps({"phase": "done", "passed": bool(fixture["passed"])}))
        print(json.dumps({"passed": fixture["passed"], "detail": detail,
                          "fixture_path": out}, ensure_ascii=False, indent=2))
        return 0 if fixture["passed"] else 1
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    sys.exit(main())
