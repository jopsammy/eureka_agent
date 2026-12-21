# -*- coding: utf-8 -*-
"""多窗口 live 前置门（offset 参数化）：实例归属 / 端口三源 / owner / API / UI / 资源。

- `--offset N`（缺省 45，保持 dev-45 兼容）
- 端口从 `test_reports/runtime_ports_dev-N.json` 读，CDP 只连本实例；
- provider/model/key = 共享核配置（只读）就绪判定；
- 输出 `preflight_<N>.json`；四值 PASS / BLOCKED / UNDECIDABLE。

只读 attach：不启动/停止 dev、核、桥；不写产品/契约/锚点。
"""
from __future__ import annotations

import argparse
import asyncio
import json
import os
import sys
import time
import traceback
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
from live_ports import prepare_live, resolve  # noqa: E402

AVAIL_FLOOR_MB = 6144
RSS_LIMIT_MB = 1024
WHOLE_S = 90


def _http_json(method: str, url: str, timeout: float = 8.0) -> dict:
    try:
        req = urllib.request.Request(url, method=method)
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            body = resp.read().decode("utf-8", "replace")
            code = resp.status
    except urllib.error.HTTPError as exc:  # noqa: PERF203
        return {"code": exc.code, "body": ""}
    except Exception as exc:  # noqa: BLE001
        return {"code": 0, "body": "", "error": str(exc)[:200]}
    try:
        return {"code": code, "body": json.loads(body)}
    except Exception:  # noqa: BLE001
        return {"code": code, "body": body[:500]}


def _provider_model_key() -> dict:
    """共享核 provider/model/key（只读）—— 多窗口共用同一共享核配置。"""
    home = os.path.expanduser("~")
    cfg_path = os.path.join(home, ".config", "opencode", "opencode.json")
    auth_path = os.path.join(home, ".local", "share", "opencode", "auth.json")
    out = {"config_path": cfg_path, "auth_path": auth_path,
           "model": None, "provider": None, "api_key": False, "auth_present": os.path.isfile(auth_path)}
    try:
        with open(cfg_path, "r", encoding="utf-8") as fh:
            cfg = json.load(fh)
        model = cfg.get("model")
        out["model"] = model
        prov = str(model).split("/")[0] if model else None
        out["provider"] = prov
        pconf = (cfg.get("provider") or {}).get(prov) or {}
        out["api_key"] = bool((pconf.get("options") or {}).get("apiKey"))
    except Exception as exc:  # noqa: BLE001
        out["error"] = str(exc)[:200]
    out["ready"] = bool(out["model"]) and bool(out["api_key"])
    return out


async def run(offset: int) -> dict:
    t0 = time.monotonic()
    out = {"offset": offset, "checks": {}, "detail": {}, "ts": time.strftime("%Y-%m-%dT%H:%M:%S")}
    L, p = prepare_live(offset, out_dir=HERE)
    ports = p["ports"]
    exp = p["expected"]
    out["detail"]["resolved"] = {k: p[k] for k in ("offset", "tag", "ports", "expected", "rp_path",
                                                   "rp_exists", "source", "instance_dir", "cherry_db")}
    out["detail"]["runtime_ports"] = p["runtime_ports"]

    # 1) 实例归属 + 端口三源（runtime 文件 == 谱 base+offset）
    out["checks"]["instance_ownership"] = (
        p["runtime_ports"].get("instanceTag") == p["tag"]
        and int(p["runtime_ports"].get("spectrumOffset", -1)) == offset
    )
    out["checks"]["ports_match_spectrum"] = all(ports.get(k) == exp[k] for k in exp)

    # 2) 实际 owner（IPv4/IPv6 去重）
    probe_ports = [ports["vite"], ports["cdp"], ports["api"], ports["kernel"], ports["bridge"], 23333]
    owners = {str(x): sorted({r.get("pid") for r in L.netstat_listen(x)}) for x in probe_ports}
    out["detail"]["owners"] = owners
    out["checks"]["ports_owned_live"] = all(
        len(owners[str(ports[k])]) > 0 for k in ("vite", "cdp", "api", "kernel", "bridge")
    )
    instance_pid = p["runtime_ports"].get("pid")
    out["detail"]["instance_pid"] = instance_pid
    out["checks"]["owner_matches_instance"] = (
        instance_pid in owners.get(str(ports["cdp"]), [])
        and instance_pid in owners.get(str(ports["api"]), [])
    )
    out["checks"]["human_cherry_untouched"] = instance_pid not in (owners.get("23333") or [])

    # 3) 核 / agent API
    kr = L.http_json("GET", L.KERNEL + "/session/status" + L.ROOT_QUERY, timeout=8)
    out["detail"]["kernel"] = {"code": kr.get("code"), "body_head": str(kr.get("body") or "")[:120]}
    out["checks"]["kernel_api"] = int(kr.get("code") or 0) == 200

    api_ok = False
    for path in ("/health", "/"):
        r = L.http_json("GET", "http://127.0.0.1:%d%s" % (ports["api"], path), timeout=6)
        if r.get("code") and 200 <= int(r["code"]) < 500:
            api_ok = True
            out["detail"]["agent_api"] = {"path": path, "code": r.get("code")}
            break
    out["checks"]["agent_api"] = api_ok

    # 4) UI：真实 UI 动作开 eureka（Madoka）+ 进 #/agents（禁止直改 store/localStorage）
    async with L.C.Cdp() as cdp:
        out["detail"]["madoka_enable"] = await L.ensure_madoka_eureka(cdp, 60)
        await L.ensure_agents(cdp, 20)
        ui = await L.snap(cdp) or {}
        out["detail"]["ui"] = {k: ui.get(k) for k in ("href", "timeOrigin", "panelOpen", "textareaPresent",
                                                      "textareaDisabled", "bodyHasEureka", "nodeCount")}
        out["checks"]["route_agents"] = str(ui.get("href") or "").endswith("#/agents")
        out["checks"]["textarea_ready"] = bool(ui.get("textareaPresent")) and ui.get("textareaDisabled") is False
        m = await cdp.eval(L.MADOKA_JS) or {}
        out["detail"]["madoka"] = m
        out["checks"]["madoka_eureka"] = m.get("state") == "eureka" and m.get("phase") == "idle"

    # 5) provider / model / key（共享核只读）
    pmk = _provider_model_key()
    out["detail"]["provider_model_key"] = pmk
    out["checks"]["provider_model_key"] = bool(pmk.get("ready")) and bool(pmk.get("auth_present"))

    # 6) 资源
    avail = L.free_mb()
    probe_rss = L.proc_rss_mb(os.getpid())
    inst_rss = L.proc_rss_mb(instance_pid) if instance_pid else None
    out["detail"]["resources"] = {"avail_mb": avail, "probe_rss_mb": probe_rss,
                                  "instance_rss_mb": inst_rss, "elapsed_s": round(time.monotonic() - t0, 1)}
    out["checks"]["avail_floor"] = avail >= AVAIL_FLOOR_MB
    out["checks"]["probe_rss_under_1g"] = probe_rss is None or probe_rss < RSS_LIMIT_MB
    out["checks"]["instance_rss_under_1g"] = inst_rss is None or inst_rss < RSS_LIMIT_MB

    out["value"] = "PASS" if all(out["checks"].values()) else "BLOCKED"
    out["elapsed_s"] = round(time.monotonic() - t0, 1)
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--offset", type=int, default=45)
    ap.add_argument("--out", default="")
    args = ap.parse_args()
    out_path = args.out or os.path.join(HERE, "preflight_%d.json" % args.offset)
    try:
        res = asyncio.run(asyncio.wait_for(run(args.offset), timeout=WHOLE_S))
    except Exception as exc:  # noqa: BLE001
        res = {"offset": args.offset, "value": "UNDECIDABLE",
               "error": "%s: %s" % (type(exc).__name__, exc),
               "traceback": traceback.format_exc()[-1500:]}
    os.makedirs(os.path.dirname(out_path) or ".", exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as fh:
        json.dump(res, fh, ensure_ascii=False, indent=1)
    print(json.dumps({"offset": args.offset, "value": res.get("value"),
                      "checks": res.get("checks"), "out": out_path}, ensure_ascii=False))
    return 0 if res.get("value") == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
