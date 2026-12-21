# -*- coding: utf-8 -*-
"""R16.5 C4 arm provisioning (DATA ONLY) -- SAME semantics as N2 `provision_arm_r165`
"clean" (sessions 0), but the target arm root is `test_reports/r16_5/arms/C4`.

New file: the N2 provisioner (provision_arm_r165.py) is imported read-only for its
helpers/constants; it is NOT modified. This exists only because the N2 provisioner
hard-rejects any arm name other than clean|storm and the C4 write surface is arms/C4/**.
"""
from __future__ import annotations

import json
import pathlib
import sqlite3
import sys
import time

HERE = pathlib.Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import provision_arm_r165 as PV  # noqa: E402

ROOT = pathlib.Path(r"D:\eureka_agent")
R165 = ROOT / "test_reports" / "r16_5"
ARM = "C4"
ARM_ROOT = R165 / "arms" / ARM


def provision():
    busy = [p for p in PV.INSTANCE_PORTS if PV.port_open(p)]
    if busy:
        raise PV.Blocked("arm_provision_instance_running:%s" % busy)
    if not PV.SRC_AGENTS_DB.is_file():
        raise PV.Blocked("source_agents_db_missing:%s" % PV.SRC_AGENTS_DB)

    ud = ARM_ROOT / "userData"
    kd = ARM_ROOT / "kernel-data"
    PV._reset_dir(ud)
    (ud / "Data").mkdir(parents=True, exist_ok=True)
    PV._reset_dir(kd)

    copied_ud, missing_ud = [], []
    for name in PV.UD_FILES:
        src = PV.SRC_USER_DATA / name
        if not src.is_file():
            missing_ud.append(name)
            continue
        import shutil
        shutil.copy2(src, ud / name)
        copied_ud.append({"name": name, "bytes": src.stat().st_size})

    src_sha = PV.sha256_file(PV.SRC_AGENTS_DB)
    src_counts = PV.counts(PV.SRC_AGENTS_DB)
    import shutil
    shutil.copy2(PV.SRC_AGENTS_DB, ud / "Data" / "agents.db")

    con = sqlite3.connect(str(ud / "Data" / "agents.db"))
    deleted = {}
    try:
        con.execute("PRAGMA foreign_keys=OFF")
        tabs = {r[0] for r in con.execute("select name from sqlite_master where type='table'")}
        for t in PV.CLEAN_TABLES:
            if t in tabs:
                deleted[t] = con.execute("delete from " + t).rowcount
        con.commit()
    finally:
        con.close()
    dst_sha = PV.sha256_file(ud / "Data" / "agents.db")
    dst_counts = PV.counts(ud / "Data" / "agents.db")

    settings_copied = False
    src_settings = PV.SRC_KERNEL_DATA / "settings.json"
    if src_settings.is_file():
        shutil.copy2(src_settings, kd / "settings.json")
        settings_copied = True

    api_cache = ud / "api-server-config-cache.json"
    api_cache_info = {"present": api_cache.is_file()}
    if api_cache.is_file():
        cache = json.loads(api_cache.read_text(encoding="utf-8"))
        api_cache_info["port_before"] = cache.get("port")
        cache["port"] = PV.API_PORT
        cache["host"] = "127.0.0.1"
        api_cache.write_text(json.dumps(cache, ensure_ascii=False, indent=2), encoding="utf-8")
        api_cache_info["port_after"] = PV.API_PORT
        api_cache_info["ok"] = True
    if not api_cache_info.get("ok"):
        raise PV.Blocked("api_config_cache_not_rewritable:%s" % api_cache_info)

    link = PV._ensure_link(ud)

    out = {
        "value": "PROVISIONED", "ts": time.strftime("%Y-%m-%dT%H:%M:%S"), "arm": ARM,
        "sources": {"user_data": str(PV.SRC_USER_DATA), "agents_db": str(PV.SRC_AGENTS_DB),
                    "kernel_data": str(PV.SRC_KERNEL_DATA)},
        "targets": {"arm_root": str(ARM_ROOT), "user_data": str(ud), "kernel_data": str(kd),
                    "instance_user_data_link": str(PV.LINK_USER_DATA)},
        "user_data_link": link, "user_data_files": copied_ud, "user_data_missing": missing_ud,
        "api_server_config_cache": api_cache_info,
        "agents_db": {"sha256_before": src_sha, "sha256_after": dst_sha,
                      "counts_before": src_counts, "counts_after": dst_counts,
                      "deleted_rows": deleted},
        "kernel_data": {"settings_json_copied": settings_copied, "truth_db_absent_by_design": True},
        "expected": {"sessions": 0},
        "api_key_logged": False,
        "note": "clean semantics (sessions/session_messages/channel_task_subscriptions emptied); "
                "config.json copied byte-for-byte, never opened",
    }
    if dst_counts.get("sessions") != 0:
        raise PV.Blocked("clean_sessions_not_zero:%s" % dst_counts.get("sessions"))
    PV.write_json(ARM_ROOT / "provision.json", out)
    return out


if __name__ == "__main__":
    print(json.dumps(provision(), ensure_ascii=False, indent=1, default=str))
