# -*- coding: utf-8 -*-
"""F21/E4 R.4.2 主控：红先证 + 绿断言两跑 + 端口基线前后对比。"""
import json
import os
import subprocess
import sys

ROOT = r"D:\eureka_agent"
PROBE = os.path.join(ROOT, "test_reports", "f21", "e4", "probe_instance_env.py")

GREEN_EXPECT = {
    "offset": 100,
    "instance_tag": "dev-100",
    "vite": 5273,
    "cdp": 9433,
    "api": 23433,
    "kernel": 4196,
    "bridge_no_offset": 8770,
}
RED_EXPECT = dict(GREEN_EXPECT, vite=5274)  # 反事实：故意错 1


def make_env():
    env = dict(os.environ)
    env["EUREKA_SPECTRUM_OFFSET"] = "100"
    env["EUREKA_PROJECT_ROOT"] = ROOT
    env.pop("EUREKA_INSTANCE_TAG", None)
    env.pop("EUREKA_SELF_ITERATION", None)
    return env


def run(expect, label):
    r = subprocess.run(
        [sys.executable, PROBE, json.dumps(expect)],
        env=make_env(), capture_output=True, text=True, encoding="utf-8",
     creationflags=(0x08000000 if os.name == "nt" else 0))
    print(f"=== {label} ===")
    print("exit_code:", r.returncode)
    for line in (r.stdout or "").splitlines():
        print(line)
    err_tail = (r.stderr or "").strip().splitlines()
    if err_tail:
        print("stderr_tail:", err_tail[-1])
    return r


def snapshot_ports(tag):
    out = subprocess.run(["netstat", "-ano"], capture_output=True, text=True, creationflags=(0x08000000 if os.name == "nt" else 0)).stdout
    watch = {
        5173: "vite-live", 9333: "cdp-live", 4096: "kernel-live",
        23333: "api-human", 23334: "api-dev-live", 8770: "bridge-live",
        5273: "cand-vite", 9433: "cand-cdp", 23433: "cand-api", 4196: "cand-kernel",
    }
    owners = {}
    for line in out.splitlines():
        t = line.split()
        if len(t) >= 5 and "LISTENING" in t[3]:
            for p in watch:
                if t[1].endswith(":" + str(p)):
                    owners.setdefault(p, set()).add(t[4])
    snap = {str(p): {"name": n, "owners": sorted(owners.get(p, []))} for p, n in sorted(watch.items())}
    path = os.path.join(ROOT, "test_reports", "f21", "e4", f"ports_{tag}.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(snap, f, ensure_ascii=False, indent=1)
    print(f"[ports:{tag}]", json.dumps(snap, ensure_ascii=False))
    return snap


before = snapshot_ports("before")

red = run(RED_EXPECT, "RED run（反事实 vite=5274，期望 AssertionError）")
assert red.returncode != 0 and "AssertionError" in (red.stderr or ""), \
    "红先证失败：反事实断言未触发 AssertionError——判据恒真嫌疑"
print("RED_PROOF_OK")

green = run(GREEN_EXPECT, "GREEN run（正确期望）")
assert green.returncode == 0 and "ALL_EXPECTATIONS_HOLD" in (green.stdout or ""), \
    "绿断言失败"
assert "runtime_ports_dev-100.json" in green.stdout, "runtime_ports 落点未按 tag 分置"
print("GREEN_PROOF_OK")

after = snapshot_ports("after")
assert before == after, "端口基线前后不一致——有进程/端口副作用"
print("PORTS_BASELINE_UNCHANGED")
print("PROBE_PASS")
