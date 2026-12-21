#!/usr/bin/env python
"""F44-D3 read-face probe: where is workspace_root exposed for a session created at A?
Creates one session (no model call needed), dumps create body metadata, GET /session/:id,
and session.created event data. Full isolation (own gateway/exec/db). <=60s."""
from __future__ import annotations
import json, os, sys, time, threading
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = r"D:\eureka_agent"
for _p in (os.path.join(REPO, "modules", "模块i_EurekaProkaryon", "session"),
           os.path.join(REPO, "modules", "模块i_EurekaProkaryon", "arms"),
           REPO, os.path.join(REPO, "modules")):
    if _p not in sys.path:
        sys.path.insert(0, _p)


def main():
    def _fire():
        os._exit(99)
    t = threading.Timer(60.0, _fire); t.daemon = True; t.start()
    from e2e_harness import http, start_exec, start_gateway, stop_exec, temp_db
    db = temp_db("f44_d3_rf")
    gw, token = start_gateway(db)
    stack = None
    try:
        stack = start_exec(gateway_url=gw.write_url, token=token, shards=1,
                           worker_env={"EUREKA_MODEL_RUNNER": "legacy",
                                       "EUREKA_REPO_ROOT": REPO})
        host, port = stack["host"], stack["http_port"]
        A = str(HERE / "tmp" / "a")
        st, created = http(host, port, "POST", "/session",
                           {"agent": "eureka",
                            "model": {"provider": "deepseek", "model_id": "deepseek-v4-pro"},
                            "location": {"directory": A}})
        sid = created.get("session_id") or created.get("id")
        md = created.get("metadata")
        getst, getbody = http(host, port, "GET", f"/session/{sid}", timeout=5)
        try:
            evs = stack["port"].fetch_events(session_id=sid, after_seq=-1, limit=200)
        except Exception as e:
            evs = []
            out_ev_err = str(e)[:160]
        created_ev = [e for e in evs if e.get("type") == "session.created"]
        out = {
            "create_http": st,
            "session_id": sid,
            "create_metadata": md,
            "create_workspace_root_top": created.get("workspace_root"),
            "get_http": getst,
            "get_workspace_root": (getbody or {}).get("workspace_root"),
            "get_metadata_workspace_root": ((getbody or {}).get("metadata") or {}).get("workspace_root"),
            "session_created_event_workspace_root": (
                (created_ev[-1].get("data") or {}).get("workspace_root") if created_ev else None),
            "A": A,
        }
        print(json.dumps(out, ensure_ascii=False, indent=2))
        Path(HERE / "readface_result.json").write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    finally:
        try:
            if stack is not None: stop_exec(stack)
        except Exception: pass
        try: gw.stop()
        except Exception: pass
        for suf in ("", "-wal", "-shm"):
            try: os.remove(db + suf)
            except OSError: pass
        t.cancel()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
