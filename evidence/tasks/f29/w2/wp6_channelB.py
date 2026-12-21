# -*- coding: utf-8 -*-
"""f29 WP6 通道 B（MDLT）· 轻/重两档 reload（共享核 4096，仅临时目录实例）。

FC6a（轻）：临时目录改 `opencode.json` → `reload_config_light(directory=tmp)` →
            `GET /config?directory=tmp` 读回新值；实例未处置（同目录 `/path` 状态不变）。
FC6b（重）：临时目录改 skill → 轻 reload 后 `GET /skill` **仍是旧内容**（缓存边界）→
            `reload_config_heavy(directory=tmp)`（reload + dispose 仅该目录）→ 新 skill。

红线：不 dispose 工程目录实例；不重启/不终止共享核 4096；仅 `?directory=<temp>`。

用法：python wp6_channelB.py
"""

import asyncio
import json
import os
import shutil
import subprocess
import sys
import time

import httpx

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..", "modules")))

import 模块0_核适配层.u0_kernel_adapter as kernel  # noqa: E402

BASE = "http://127.0.0.1:4096"
REPO = r"D:\eureka_agent"
OUTDIR = os.path.join(REPO, "test_reports", "f29", "w2")
FIXROOT = os.path.join(REPO, "test_reports", "instances", "f29-wp6")


def write_json(name, data):
    path = os.path.join(OUTDIR, name)
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(data, fh, ensure_ascii=False, indent=2)
    print("WROTE", path)


def listeners(port):
    out = subprocess.run(["netstat", "-ano", "-p", "TCP"], capture_output=True, text=True,
                         encoding="utf-8", errors="replace", timeout=20).stdout
    owners = set()
    for line in out.splitlines():
        parts = line.split()
        if len(parts) >= 5 and parts[0] == "TCP" and parts[3] == "LISTENING":
            if parts[1].rsplit(":", 1)[-1] == str(port):
                owners.add(int(parts[4]))
    return sorted(owners)


def write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(text)


def get_json(path, directory):
    with httpx.Client(base_url=BASE, timeout=20.0, trust_env=False) as client:
        resp = client.get(path, params={"directory": directory})
        return {"status": resp.status_code, "body": resp.json() if resp.content else None}


def find_skill(skills, name):
    for item in skills or []:
        if item.get("name") == name:
            return item
    return None


def eq(actual, expected):
    if actual != expected:
        raise AssertionError("expected %r got %r" % (expected, actual))


def red_green(name, actual, wrong, right):
    rec = {"criterion": name, "actual": actual, "red": None, "green": None}
    try:
        eq(actual, wrong)
        rec["red"] = "FAIL_NO_ASSERTION"
    except AssertionError:
        rec["red"] = "AssertionError"
    try:
        eq(actual, right)
        rec["green"] = "PASS"
    except AssertionError as exc:
        rec["green"] = "AssertionError:%s" % exc
    return rec


def make_light_fixture():
    root = os.path.join(FIXROOT, "light")
    if os.path.isdir(root):
        shutil.rmtree(root)
    os.makedirs(root, exist_ok=True)
    write(os.path.join(root, "opencode.json"), json.dumps({"model": "eureka/EUREKA-4096-v1"}, indent=2))
    return root


def make_skill_fixture():
    root = os.path.join(FIXROOT, "skill")
    if os.path.isdir(root):
        shutil.rmtree(root)
    os.makedirs(root, exist_ok=True)
    write(os.path.join(root, "opencode.json"), json.dumps({}, indent=2))
    write_skill(root, "v1")
    return root


def write_skill(root, version):
    write(
        os.path.join(root, ".opencode", "skills", "f29probe", "SKILL.md"),
        "---\nname: f29probe\ndescription: f29 probe skill %s\n---\n\n# f29 probe %s\n" % (version, version),
    )


async def main():
    os.makedirs(FIXROOT, exist_ok=True)
    light = make_light_fixture()
    skill = make_skill_fixture()

    machinery = {
        "kernel_4096_before": listeners(4096),
        "bridge_8770_before": listeners(8770),
        "kernel_base_url": kernel.KERNEL_BASE_URL,
        "checks": {},
    }

    # ---- machinery: isolated instance observable ----
    light_path = get_json("/path", light)
    state_before = (light_path.get("body") or {}).get("state")
    machinery["checks"]["path_200"] = light_path.get("status") == 200
    machinery["checks"]["directory_is_temp"] = (light_path.get("body") or {}).get("directory") == light
    machinery["checks"]["state_present"] = bool(state_before)
    machinery["checks"]["kernel_owner_present"] = bool(machinery["kernel_4096_before"])

    # ---- FC6a light ----
    cfg_v1 = get_json("/config", light)
    model_v1 = (cfg_v1.get("body") or {}).get("model")
    write(os.path.join(light, "opencode.json"), json.dumps({"model": "eureka/EUREKA-4096-v2"}, indent=2))
    cfg_before_reload = get_json("/config", light)
    model_before_reload = (cfg_before_reload.get("body") or {}).get("model")
    reloaded = await kernel.reload_config_light(directory=light)
    cfg_after = get_json("/config", light)
    model_after = (cfg_after.get("body") or {}).get("model")
    light_path_after = get_json("/path", light)
    state_after = (light_path_after.get("body") or {}).get("state")

    fc6a = {
        "model_v1": model_v1,
        "model_before_reload": model_before_reload,
        "reload_return_model": (reloaded or {}).get("model"),
        "model_after_reload": model_after,
        "instance_state_before": state_before,
        "instance_state_after": state_after,
        "checks": {
            "initial_v1": model_v1 == "eureka/EUREKA-4096-v1",
            "instance_cache_holds_v1_until_reload": model_before_reload == "eureka/EUREKA-4096-v1",
            "reload_returns_v2": (reloaded or {}).get("model") == "eureka/EUREKA-4096-v2",
            "readback_v2": model_after == "eureka/EUREKA-4096-v2",
            "instance_not_disposed": state_before == state_after and bool(state_after),
        },
    }
    fc6a["verdict"] = "PASS" if all(fc6a["checks"].values()) else "FAIL"

    # ---- FC6b heavy ----
    skills_v1 = await kernel.list_skills(directory=skill)
    first = find_skill(skills_v1, "f29probe")
    write_skill(skill, "v2")
    light_only = await kernel.reload_config_light(directory=skill)
    skills_after_light = await kernel.list_skills(directory=skill)
    after_light = find_skill(skills_after_light, "f29probe")
    heavy = await kernel.reload_config_heavy(directory=skill)
    skills_after_heavy = await kernel.list_skills(directory=skill)
    after_heavy = find_skill(skills_after_heavy, "f29probe")

    fc6b = {
        "skill_before": (first or {}).get("description"),
        "skill_after_light": (after_light or {}).get("description"),
        "skill_after_heavy": (after_heavy or {}).get("description"),
        "light_reload_return": (light_only or {}).get("model"),
        "heavy_disposed": bool((heavy or {}).get("disposed")),
        "checks": {
            "skill_visible_before": (first or {}).get("name") == "f29probe",
            "light_keeps_old_cache": (after_light or {}).get("description") == "f29 probe skill v1",
            "heavy_disposed": bool((heavy or {}).get("disposed")),
            "heavy_rebuilds_skill_v2": (after_heavy or {}).get("description") == "f29 probe skill v2",
        },
    }
    fc6b["verdict"] = "PASS" if all(fc6b["checks"].values()) else "FAIL"

    machinery["kernel_4096_after"] = listeners(4096)
    machinery["bridge_8770_after"] = listeners(8770)
    machinery["checks"]["shared_kernel_unchanged"] = machinery["kernel_4096_before"] == machinery["kernel_4096_after"]
    machinery["checks"]["shared_bridge_unchanged"] = machinery["bridge_8770_before"] == machinery["bridge_8770_after"]
    machinery["verdict"] = "PASS" if all(machinery["checks"].values()) else "FAIL"

    rg = [
        red_green("fc6a.readback-v2", model_after, "eureka/EUREKA-4096-v1", "eureka/EUREKA-4096-v2"),
        red_green("fc6a.instance-not-disposed", state_before == state_after, False, True),
        red_green("fc6b.light-keeps-v1", (after_light or {}).get("description"), "f29 probe skill v2",
                  "f29 probe skill v1"),
        red_green("fc6b.heavy-rebuilds-v2", (after_heavy or {}).get("description"), "f29 probe skill v1",
                  "f29 probe skill v2"),
        red_green("machinery.shared-kernel-unchanged", machinery["checks"]["shared_kernel_unchanged"], False, True),
        red_green("machinery.path-200", machinery["checks"]["path_200"], False, True),
    ]
    red_ok = all(r["red"] == "AssertionError" for r in rg)
    green_ok = all(r["green"] == "PASS" for r in rg)

    summary = {
        "asOf": time.strftime("%Y-%m-%dT%H:%M:%S"),
        "kernel": BASE,
        "fixtures": {"light": light, "skill": skill},
        "machinery": machinery,
        "fc6a": fc6a,
        "fc6b": fc6b,
        "red_first": {
            "criteria_count": len(rg),
            "red_all_assertion_error": red_ok,
            "green_all_pass": green_ok,
            "not_red": [r["criterion"] for r in rg if r["red"] != "AssertionError"],
            "not_green": [r["criterion"] for r in rg if r["green"] != "PASS"],
            "records": rg,
            "verdict": "PASS" if (red_ok and green_ok) else "FAIL",
        },
        "scope_note": "仅在临时目录实例上 dispose；工程目录与共享核生命周期未触；"
                      "FC6a 的“下一轮生效”以配置读回 + 实例未处置为证据，未跑真实模型回合。",
    }
    summary["verdict"] = "PASS" if (
        machinery["verdict"] == "PASS" and fc6a["verdict"] == "PASS"
        and fc6b["verdict"] == "PASS" and summary["red_first"]["verdict"] == "PASS"
    ) else "FAIL"
    write_json("wp6_channelB.json", summary)
    print(json.dumps({k: summary[k] for k in ("verdict", "fc6a", "fc6b", "machinery", "red_first")},
                     ensure_ascii=False, indent=2))
    return 0 if summary["verdict"] == "PASS" else 1


if __name__ == "__main__":
    try:
        sys.exit(asyncio.run(main()))
    except Exception as exc:
        import traceback
        traceback.print_exc()
        write_json("wp6_fatal.json", {"error": str(exc), "type": type(exc).__name__})
        sys.exit(3)
