# -*- coding: utf-8 -*-
"""U-4b 乙+ 批4 受控控制器：opencode 四 XDG 根隔离补齐 —— 红 / 绿 / 消融×2 / 复绿。

对端 = opencode 运行时状态分置（隔离求值）+ 渲染层会话栏可见性（确定性机制 + 活体链路）。
手法：7（变因对照/消融）+ 真进程（真 opencode serve 核）+ 真产品路径（start_dev.build_instance_env）。

判据（四 XDG 根：data / cache / config / state；state 另承载全局 flock <state>/locks）：
  红    ：改前码等价（仅 XDG_DATA_HOME 隔离）⇒ cache/config/state 三根解析同址（共享）+ flock 命名空间共享
          + 真核交叉会话可见（共用 DB）。
  绿    ：四 XDG 根路径两两不同（与正常核）+ flock 根不重合 + 真核交叉不可见 + 两普通核仍共用（shared 未误隔离）
          + 真核启动验证（四根目录均创建于 per-instance 落点）。
  消融1 ：摘三根注入（self-iteration env 的 cache/config/state 复位为共享全局根）→ 回红。
  消融2 ：摘模式条件化（把自迭代四根误加到 normal）→ 普通多开被误隔离 → 回红。
  复绿  ：重跑绿臂 → 绿。

**不启 electron**（核可 `opencode serve` 直接起）。
**不触人类全局库**：controller 自身 env 把四 XDG 根显式指向 `<TMP>/global/*` stand-in
（normal 继承之；red-si 复位为同值；green-si 覆盖为 per-instance）⇒ 任何臂都不回落到 `~`，
不创建 `~/.cache/opencode`、`~/.config/opencode`、`~/.local/state/opencode`。
**严禁 kill 人类自有 Cherry Studio**：仅终止本批自起核 pid。

用法：python u4b_b4_controller.py <scenario>   # red|green|ablate_roots|ablate_mode_cond|regreen|all
raw 落 evidence/SB8/L3_e60_e61/U4b_batch4/raw/<scenario>.json
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import time
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
TEST_REPORTS = os.path.dirname(HERE)
ROOT = os.path.dirname(TEST_REPORTS)
sys.path.insert(0, TEST_REPORTS)
sys.path.insert(0, ROOT)

OPENCODE = os.path.join(
    ROOT, "opencode", "packages", "opencode", "dist",
    "opencode-windows-x64", "bin", "opencode.exe")
PY = sys.executable
TMP = os.path.join(HERE, "_kernel_tmp")
GLOBAL = os.path.join(TMP, "global")            # 受控「全局根」stand-in（四 XDG 根基线）
SI_BASE = os.path.join(ROOT, ".eureka-self-iteration", "self-iteration-20000")
EVID = os.path.join(
    ROOT, ".trae", "documents", "f14-session-abstraction", "evidence",
    "SB8", "L3_e60_e61", "U4b_batch4")
RAW = os.path.join(EVID, "raw")
os.makedirs(RAW, exist_ok=True)
NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)

XDG_ROOTS = ["XDG_DATA_HOME", "XDG_CACHE_HOME", "XDG_CONFIG_HOME", "XDG_STATE_HOME"]
NEW_ROOTS = ["XDG_CACHE_HOME", "XDG_CONFIG_HOME", "XDG_STATE_HOME"]
ENV_KEYS = XDG_ROOTS + ["OPENCODE_DB", "EUREKA_SELF_ITERATION", "EUREKA_SPECTRUM_OFFSET",
                        "EUREKA_INSTANCE_TAG", "EUREKA_KERNEL_PORT", "EUREKA_DEV_USER_DATA"]

# controller 自身 env 基线：四 XDG 根显式指向 stand-in（杜绝 `~` 回落 / 触碰人类全局库）
os.environ["EUREKA_PROJECT_ROOT"] = ROOT
os.environ.pop("EUREKA_SELF_ITERATION", None)
GLOBAL_ROOT_VALUES = {
    "XDG_DATA_HOME": os.path.join(GLOBAL, "data"),
    "XDG_CACHE_HOME": os.path.join(GLOBAL, "cache"),
    "XDG_CONFIG_HOME": os.path.join(GLOBAL, "config"),
    "XDG_STATE_HOME": os.path.join(GLOBAL, "state"),
}
for _k, _v in GLOBAL_ROOT_VALUES.items():
    os.environ[_k] = _v


# ---- 真产品路径：取 start_dev 注入 env -----------------------------------------
def mode_env(self_iteration):
    """子进程调用真 start_dev.build_instance_env，取本模式注入 env（非镜像）。"""
    code = (
        "import json,os,sys;"
        "sys.path.insert(0,%r);sys.path.insert(0,%r);"
        "os.environ.pop('EUREKA_SELF_ITERATION',None);"
        "import start_dev;"
        "env,ports,tag,offset,rp=start_dev.build_instance_env(%r);"
        "print(json.dumps({'env':{k:env.get(k) for k in %r},'ports':ports,"
        "'tag':tag,'offset':offset}))" % (ROOT, TEST_REPORTS, self_iteration, ENV_KEYS)
    )
    p = subprocess.run([PY, "-c", code], cwd=ROOT, capture_output=True, text=True,
                       encoding="utf-8", errors="replace", creationflags=NO_WINDOW)
    if p.returncode != 0:
        raise RuntimeError(f"mode_env 失败({self_iteration}): {p.stderr[-800:]}")
    return json.loads(p.stdout.strip().splitlines()[-1])


def reset_new_roots_to_global(env_subset):
    """改前码等价：self-iteration env 的 cache/config/state 复位为 controller 全局 stand-in。

    改前码 `build_instance_env` 只覆写 XDG_DATA_HOME，cache/config/state 原样继承父 env
    （= 全局 stand-in）⇒ 与本复位等价。
    """
    e = dict(env_subset)
    for k in NEW_ROOTS:
        e[k] = GLOBAL_ROOT_VALUES[k]
    return e


def kernel_env(mode, extra=None):
    """组装核进程 env：controller 全局根基线（继承 os.environ）+ 本模式注入覆盖。"""
    e = dict(os.environ)
    for k in ENV_KEYS:
        # 基线已含四 XDG 根；其余键清除，避免污染
        if k not in XDG_ROOTS:
            e.pop(k, None)
    e["EUREKA_PROJECT_ROOT"] = ROOT
    e["PATH"] = os.environ.get("PATH", "")
    inj = dict(mode.get("env") or {})
    for k, v in (extra or {}).items():
        if v is None:
            inj.pop(k, None)
        else:
            inj[k] = v
    for k, v in inj.items():
        if v:
            e[k] = v
    return e


# ---- 根路径解析（机制层，确定性） ---------------------------------------------
def resolve_roots(env_subset):
    """四 XDG 根的解析值 = env 值（控制器已保证四根显式在场）。"""
    return {k: env_subset.get(k) for k in XDG_ROOTS}


def opencode_root_dirs(env_subset):
    """opencode 启动时由四 XDG 根派生的落点（global.ts:11-14 + 35-43 mkdir）。"""
    return {
        "data": os.path.join(env_subset["XDG_DATA_HOME"], "opencode"),
        "cache_bin": os.path.join(env_subset["XDG_CACHE_HOME"], "opencode", "bin"),
        "config": os.path.join(env_subset["XDG_CONFIG_HOME"], "opencode"),
        "state": os.path.join(env_subset["XDG_STATE_HOME"], "opencode"),
    }


def flock_root(env_subset):
    """全局 flock 命名空间根 = <state>/opencode/locks（global.ts:33 + util/flock.ts:19-22）。"""
    return os.path.join(env_subset["XDG_STATE_HOME"], "opencode", "locks")


# ---- 核进程 -------------------------------------------------------------------
def free_port():
    import socket
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    p = s.getsockname()[1]
    s.close()
    return p


def http(method, url, body=None, timeout=8):
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(url, data=data,
                                 headers={"Content-Type": "application/json"}, method=method)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return {"ok": True, "status": r.status, "body": r.read().decode("utf-8", "replace")}
    except urllib.error.HTTPError as e:
        return {"ok": False, "status": e.code, "body": e.read(800).decode("utf-8", "replace")}
    except Exception as e:
        return {"ok": False, "status": None, "error": f"{type(e).__name__}: {e}"}


def start_kernel(label, env, logdir):
    os.makedirs(logdir, exist_ok=True)
    port = free_port()
    logf = open(os.path.join(logdir, f"ker_{label}.log"), "w", encoding="utf-8")
    proc = subprocess.Popen([OPENCODE, "serve", "--port", str(port)],
                            cwd=ROOT, env=env, stdout=logf, stderr=subprocess.STDOUT,
                            creationflags=NO_WINDOW)
    t0 = time.time()
    ok = None
    while time.time() - t0 < 60:
        if http("GET", f"http://127.0.0.1:{port}/api/session").get("status") == 200:
            ok = round(time.time() - t0, 2)
            break
        if proc.poll() is not None:
            break
        time.sleep(0.4)
    return {"label": label, "port": port, "pid": proc.pid, "ready_s": ok,
            "exit_code": proc.poll(), "proc": proc, "env_subset": {k: env.get(k) for k in ENV_KEYS}}


def stop_kernel(k):
    p = k.get("proc")
    try:
        if p and p.poll() is None:
            p.terminate()
            p.wait(timeout=6)
    except Exception:
        if p:
            subprocess.run(["taskkill", "/PID", str(p.pid), "/T", "/F"],
                           capture_output=True, creationflags=NO_WINDOW)


def create_session(port):
    r = http("POST", f"http://127.0.0.1:{port}/api/session", body={})
    try:
        return (json.loads(r.get("body", "").lstrip("\ufeff")).get("data") or {}).get("id")
    except Exception:
        return None


def list_ids(port):
    r = http("GET", f"http://127.0.0.1:{port}/api/session")
    try:
        data = json.loads(r.get("body", "").lstrip("\ufeff")).get("data") or []
        return [s.get("id") for s in data]
    except Exception:
        return []


def has_session(port, sid):
    return bool(sid) and sid in list_ids(port)


def dirs_exist(paths):
    return {name: os.path.isdir(p) for name, p in paths.items()}


def write_raw(scenario, rec):
    path = os.path.join(RAW, f"{scenario}.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(rec, f, ensure_ascii=False, indent=2)
    print(f"[ctrl] wrote {path}", flush=True)
    return path


def reset_tmp():
    shutil.rmtree(TMP, ignore_errors=True)
    for v in GLOBAL_ROOT_VALUES.values():
        os.makedirs(v, exist_ok=True)
    shutil.rmtree(SI_BASE, ignore_errors=True)


# ---- 场景 ---------------------------------------------------------------------
def _roots_table(env_dicts):
    """五根（四 XDG 根 + flock 命名空间根）路径对照表。"""
    rows = {}
    for name, e in env_dicts.items():
        roots = resolve_roots(e)
        row = dict(roots)
        row["flock_root"] = flock_root(e)
        rows[name] = row
    return rows


def scenario_green(scenario="green"):
    """绿/复绿：正常核 N + 自迭代核 S（真注入四根）+ 第二正常核 N2（验证 shared 共用）。"""
    reset_tmp()
    m_normal = mode_env(False)
    m_si = mode_env(True)
    rec = {"scenario": scenario, "started": time.strftime("%Y-%m-%d %H:%M:%S"),
           "mode_normal_env": m_normal["env"], "mode_si_env": m_si["env"],
           "si_base": SI_BASE, "global_standin": GLOBAL_ROOT_VALUES}

    rec["roots_table"] = _roots_table({"normal": m_normal["env"], "selfiter": m_si["env"]})
    nr, sr = resolve_roots(m_normal["env"]), resolve_roots(m_si["env"])
    rec["four_xdg_roots_disjoint"] = all(nr[k] != sr[k] for k in XDG_ROOTS)
    rec["flock_root_disjoint"] = flock_root(m_normal["env"]) != flock_root(m_si["env"])
    rec["five_roots_all_disjoint"] = rec["four_xdg_roots_disjoint"] and rec["flock_root_disjoint"]

    n = start_kernel("N_normal", kernel_env(m_normal), os.path.join(TMP, "N"))
    s = start_kernel("S_selfiter", kernel_env(m_si), os.path.join(TMP, "S"))
    n2 = start_kernel("N2_normal", kernel_env(m_normal), os.path.join(TMP, "N2"))
    rec["kernels"] = {k["label"]: {kk: k[kk] for kk in ("port", "pid", "ready_s", "exit_code")}
                      for k in (n, s, n2)}
    rec["kernels_started_ok"] = all(k["ready_s"] is not None for k in (n, s, n2))
    rec["kernel_dirs_created"] = {
        "normal": dirs_exist(opencode_root_dirs(m_normal["env"])),
        "selfiter": dirs_exist(opencode_root_dirs(m_si["env"])),
    }
    # 真核启动验证：自迭代核四根落点均创建于 per-instance（.eureka-self-iteration/<tag>/）位置
    si_dirs = opencode_root_dirs(m_si["env"])
    rec["selfiter_root_dirs"] = si_dirs
    rec["selfiter_roots_materialized_under_base"] = all(
        dirs_exist(si_dirs).values()
    ) and all(SI_BASE.lower() in p.lower() for p in si_dirs.values())

    sid_n = create_session(n["port"])
    sid_s = create_session(s["port"])
    time.sleep(0.8)
    rec["sessions"] = {"sid_normal": sid_n, "sid_selfiter": sid_s}
    rec["cross_visibility"] = {
        "normal_sid_visible_in_selfiter": has_session(s["port"], sid_n),
        "selfiter_sid_visible_in_normal": has_session(n["port"], sid_s),
        "normal_sid_visible_in_normal2": has_session(n2["port"], sid_n),
        "selfiter_sid_visible_in_normal2": has_session(n2["port"], sid_s),
    }
    cv = rec["cross_visibility"]
    rec["assert"] = {
        "isolated": (not cv["normal_sid_visible_in_selfiter"]) and (not cv["selfiter_sid_visible_in_normal"]),
        "shared_not_over_isolated": cv["normal_sid_visible_in_normal2"] and (not cv["selfiter_sid_visible_in_normal2"]),
        "five_roots_all_disjoint": rec["five_roots_all_disjoint"],
        "kernels_started_ok": rec["kernels_started_ok"],
        "selfiter_roots_materialized": rec["selfiter_roots_materialized_under_base"],
    }
    rec["verdict"] = ("GREEN(四XDG根全分置 + flock不重合 + 隔离/共用正确 + 真核启动)"
                      if all(rec["assert"].values()) else "GREEN_FAIL")
    for k in (n, s, n2):
        stop_kernel(k)
    rec["finished"] = time.strftime("%Y-%m-%d %H:%M:%S")
    write_raw(scenario, rec)
    return rec


def scenario_red(scenario="red"):
    """红：改前码等价（仅 XDG_DATA_HOME 隔离）⇒ cache/config/state 三根共享 + flock 共享 + 交叉可见。"""
    reset_tmp()
    m_normal = mode_env(False)
    m_si_full = mode_env(True)
    si_red_env = reset_new_roots_to_global(m_si_full["env"])
    rec = {"scenario": scenario, "started": time.strftime("%Y-%m-%d %H:%M:%S"),
           "note": "改前码等价：self-iteration env 的 cache/config/state 复位为全局 stand-in（=改前码未覆写）",
           "mode_normal_env": m_normal["env"], "mode_si_full_env": m_si_full["env"],
           "mode_si_red_env": si_red_env, "global_standin": GLOBAL_ROOT_VALUES}

    rec["roots_table"] = _roots_table({"normal": m_normal["env"], "si_red": si_red_env})
    nr, rr = resolve_roots(m_normal["env"]), resolve_roots(si_red_env)
    rec["shared_roots"] = [k for k in XDG_ROOTS if nr[k] == rr[k]]
    rec["disjoint_roots"] = [k for k in XDG_ROOTS if nr[k] != rr[k]]
    rec["flock_root_shared"] = flock_root(m_normal["env"]) == flock_root(si_red_env)

    n = start_kernel("N_normal", kernel_env(m_normal), os.path.join(TMP, "N"))
    s = start_kernel("S_red", kernel_env({"env": si_red_env}), os.path.join(TMP, "S"))
    rec["kernels"] = {k["label"]: {kk: k[kk] for kk in ("port", "pid", "ready_s", "exit_code")}
                      for k in (n, s)}
    sid_n = create_session(n["port"])
    sid_s = create_session(s["port"])
    time.sleep(0.8)
    rec["cross_visibility"] = {
        "normal_sid_visible_in_red_selfiter": has_session(s["port"], sid_n),
        "red_selfiter_sid_visible_in_normal": has_session(n["port"], sid_s),
    }
    nd = opencode_root_dirs(m_normal["env"])
    sd = opencode_root_dirs(si_red_env)
    rec["kernel_root_dirs"] = {"normal": nd, "si_red": sd}
    nd_created, sd_created = dirs_exist(nd), dirs_exist(sd)
    rec["kernel_dirs_created"] = {"normal": nd_created, "si_red": sd_created}
    rec["result"] = {"sid_normal": sid_n, "sid_si_red": sid_s,
                     "data_dir_shared": nd["data"] == sd["data"],
                     "cache_root_shared": si_red_env["XDG_CACHE_HOME"] == m_normal["env"]["XDG_CACHE_HOME"],
                     "config_root_shared": si_red_env["XDG_CONFIG_HOME"] == m_normal["env"]["XDG_CONFIG_HOME"],
                     "state_root_shared": si_red_env["XDG_STATE_HOME"] == m_normal["env"]["XDG_STATE_HOME"]}
    rec["assert"] = {
        "cache_config_state_shared": set(rec["shared_roots"]) == set(NEW_ROOTS),
        "data_isolated_only": rec["disjoint_roots"] == ["XDG_DATA_HOME"],
        "flock_root_shared": rec["flock_root_shared"],
        # 真核验证：si_red 的 cache/config/state 落点与正常核同址，且确被创建（共享可观测）
        "shared_roots_materialized_in_global": (sd_created["cache_bin"] and sd_created["config"]
                                                and sd_created["state"] and not rec["result"]["data_dir_shared"]),
        # data 仍隔离：si_red 的核 DB 独立 ⇒ 交叉不可见（红面不含 data）
        "si_data_dir_isolated": sd_created["data"] and sd["data"] != nd["data"],
        "data_cross_invisible": not rec["cross_visibility"]["normal_sid_visible_in_red_selfiter"],
    }
    rec["verdict"] = ("RED(改前码:仅data隔离; cache/config/state + flock 共享; 真核落点同址)"
                      if all(rec["assert"].values()) else "RED_UNEXPECTED")
    for k in (n, s):
        stop_kernel(k)
    rec["finished"] = time.strftime("%Y-%m-%d %H:%M:%S")
    write_raw(scenario, rec)
    return rec


def scenario_ablate_roots():
    """消融1：摘三根注入 —— self-iteration env 的 cache/config/state 复位为共享根 ⇒ 回红。"""
    rec = scenario_red("ablate_roots")
    rec["scenario"] = "ablate_roots"
    rec["note"] = "消融1：显式摘除批4新增三根注入（复位为共享全局根）⇒ 与正常核共享 cache/config/state"
    write_raw("ablate_roots", rec)
    return rec


def scenario_ablate_mode_cond():
    """消融2：摘模式条件化 —— 把自迭代四根误加到 normal ⇒ 普通多开被误隔离 ⇒ 回红。

    判据：基线 normal(N) 与「被误隔离的 normal(Nw, 带自迭代四根)」不再共用 ⇒ shared-sharing 破坏即回红。
    """
    reset_tmp()
    m_normal = mode_env(False)
    m_si = mode_env(True)
    mis = {k: m_si["env"].get(k) for k in XDG_ROOTS}
    rec = {"scenario": "ablate_mode_cond",
           "note": "把 self-iteration 四 XDG 根误加到 normal（模拟「摘模式条件化」）",
           "misapplied_env": mis, "global_standin": GLOBAL_ROOT_VALUES}
    n = start_kernel("N_baseline_normal", kernel_env(m_normal), os.path.join(TMP, "N"))
    nw = start_kernel("Nw_over_isolated", kernel_env(m_normal, extra=mis), os.path.join(TMP, "Nw"))
    rec["kernels"] = {k["label"]: {"port": k["port"], "pid": k["pid"], "ready_s": k["ready_s"]}
                      for k in (n, nw)}
    sid = create_session(n["port"])
    time.sleep(0.8)
    visible = has_session(nw["port"], sid)
    rec["result"] = {"sid_baseline_normal": sid, "visible_in_over_isolated": visible,
                     "shared_broken": not visible}
    rec["verdict"] = ("ABLATION_RED(摘模式条件→普通多开被误隔离)" if not visible else "ABLATION_NO_EFFECT")
    for k in (n, nw):
        stop_kernel(k)
    rec["finished"] = time.strftime("%Y-%m-%d %H:%M:%S")
    write_raw("ablate_mode_cond", rec)
    return rec


def main():
    sc = sys.argv[1] if len(sys.argv) > 1 else "all"
    out = {}
    if sc in ("red", "all"):
        out["red"] = scenario_red("red")
    if sc in ("green", "all"):
        out["green"] = scenario_green("green")
    if sc in ("ablate_roots", "all"):
        out["ablate_roots"] = scenario_ablate_roots()
    if sc in ("ablate_mode_cond", "all"):
        out["ablate_mode_cond"] = scenario_ablate_mode_cond()
    if sc in ("regreen", "all"):
        out["regreen"] = scenario_green("regreen")
    shutil.rmtree(SI_BASE, ignore_errors=True)
    print(json.dumps({k: v.get("verdict") for k, v in out.items()}, ensure_ascii=False), flush=True)


if __name__ == "__main__":
    main()
