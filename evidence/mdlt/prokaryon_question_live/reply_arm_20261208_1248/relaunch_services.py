# -*- coding: utf-8 -*-
"""Relaunch prokaryon kernel + U0 bridge + HSG for chatbox dev-default instance.

Reuses start_dev's own provider-config reader + prokaryon env builder (never prints key).
Launches each service via its detached launcher with hidden window; no name-based kills.
"""
import os
import sys
import json
import time
import subprocess
import urllib.request

ROOT = r"D:\eureka_agent"
MODULES = os.path.join(ROOT, "modules")
sys.path.insert(0, ROOT)
sys.path.insert(0, MODULES)

import start_dev as sd  # noqa: E402

TAG = "dev-default"
KPORT = 23336
BPORT = 8770
HPORT = 8779
LOG_DIR = os.path.join(ROOT, "test_reports", "logs")
os.makedirs(LOG_DIR, exist_ok=True)

base_env = dict(os.environ)
base_env["PYTHONPATH"] = MODULES + (
    (";" + os.environ["PYTHONPATH"]) if os.environ.get("PYTHONPATH") else "")
base_env.setdefault("EUREKA_INSTANCE_TAG", TAG)

paths = sd.resolve_prokaryon_paths(TAG, base_env)
provider = sd.read_provider_config()  # dict {api_key, base_url}, or raises
env = sd.build_prokaryon_kernel_env(
    base_env, KPORT, paths["truth_db"], provider,
    paths["contract_path"], paths["model_ref"])
env["EUREKA_KERNEL_BACKEND"] = "prokaryon"
env["EUREKA_KERNEL_BASE_URL"] = "http://127.0.0.1:%d" % KPORT
env["PYTHONPATH"] = MODULES

FLAGS = 0
if os.name == "nt":
    FLAGS = 0x00000008 | 0x00000200 | 0x08000000  # DETACHED|NEW_GROUP|NO_WINDOW


def spawn(args, logname):
    lf = open(os.path.join(LOG_DIR, logname), "a", encoding="utf-8", errors="replace")
    p = subprocess.Popen(
        [sys.executable, "-m"] + args, cwd=ROOT, env=env, creationflags=FLAGS,
        stdout=lf, stderr=lf, stdin=subprocess.DEVNULL, close_fds=True)
    return p.pid


def healthz(port):
    try:
        with urllib.request.urlopen("http://127.0.0.1:%d/healthz" % port, timeout=2) as r:
            return 200 <= int(r.status) < 300
    except Exception:
        return False


out = {"ts": time.strftime("%Y-%m-%dT%H:%M:%S"),
       "provider_present": bool((provider or {}).get("api_key")),
       "paths": {"truth_db": paths["truth_db"], "contract": paths["contract_path"],
                 "model_ref": paths["model_ref"]},
       "env_backend": env.get("EUREKA_KERNEL_BACKEND"),
       "env_base_url": env.get("EUREKA_KERNEL_BASE_URL")}

# 1) kernel via detached standalone launcher (guardian supervises server.py w/ fresh source)
out["kernel_launcher_pid"] = spawn(
    ["模块0_核适配层.u0_kernel_standalone", "--backend", "prokaryon",
     "--port", str(KPORT), "--truth-db", paths["truth_db"],
     "--provider-contract", paths["contract_path"],
     "--model-ref", paths["model_ref"]],
    "relaunch_kernel_launcher.log")

kup = False
deadline = time.time() + 60
while time.time() < deadline:
    if healthz(KPORT):
        kup = True
        break
    time.sleep(1.5)
out["kernel_up"] = kup

bup = False
hp = None
if kup:
    out["bridge_pid"] = spawn(["模块0_核适配层.u0_http_bridge"], "relaunch_bridge.log")
    deadline = time.time() + 45
    while time.time() < deadline:
        if healthz(BPORT):
            bup = True
            break
        time.sleep(1.5)
    out["bridge_up"] = bup
    if bup:
        hp = spawn(
            ["模块0_核适配层.u0_hsg_standalone", "--foreground", "--port", str(HPORT),
             "--bridge-url", "http://127.0.0.1:%d" % BPORT,
             "--kernel-url", "http://127.0.0.1:%d" % KPORT],
            "relaunch_hsg.log")
        out["hsg_pid"] = hp

print(json.dumps(out, ensure_ascii=False, indent=2))
