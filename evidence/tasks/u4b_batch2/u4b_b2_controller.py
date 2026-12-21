# -*- coding: utf-8 -*-
"""U-4b 乙+ 批2 受控控制器：核数据落点「模式条件化」红 / 绿 / 消融 / 复绿。

对端 = 核数据落点/隔离求值（确定性机制 + 活体链路）。
手法：7（变因对照/消融）+ 真进程（真 opencode serve 核）+ 真产品路径（start_dev.build_instance_env）。

判据：
  红    ：正常核 与 自迭代核 共用同一 DB（交叉会话可见）——违反 E61。
  绿    ：自迭代核 DB 路径 != 正常核；交叉可见性=空（双向）；且普通多开仍共用一份 DB。
  消融1 ：摘隔离注入（self-iteration env 去掉 XDG_DATA_HOME）→ 回红。
  消融2 ：摘模式条件化（把自迭代隔离 env 误加到 normal）→ 普通多开被误隔离 → 回红。
  复绿  ：重跑绿臂 → 绿。

**不启 electron**（核可 `opencode serve` 直接起，承任务授权）。
**不触人类全局库**：以 `<TMP_GLOBAL>/share` 受控替代真实 `~/.local/share`（stand-in），
正常核与自迭代核都以此为「全局根」基线；故红绿差异只由「模式条件化隔离」决定。
**严禁 kill 人类自有 Cherry Studio（PID 24952 / 端口 23333）**：仅终止本批自起核 pid。

用法：python u4b_b2_controller.py <scenario>   # red|green|ablate_isolation|ablate_mode_cond|regreen|all
raw 落 evidence/SB8/L3_e60_e61/U4b_batch2/<scenario>.json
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
GLOBAL_ROOT = os.path.join(TMP, "global", "share")          # 受控「全局根」stand-in
SI_BASE = os.path.join(ROOT, ".eureka-self-iteration", "self-iteration-20000")
SI_DATA = os.path.join(SI_BASE, "opencode-data")
EVID = os.path.join(
    ROOT, ".trae", "documents", "f14-session-abstraction", "evidence",
    "SB8", "L3_e60_e61", "U4b_batch2")
os.makedirs(EVID, exist_ok=True)
NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)

ENV_KEYS = ["XDG_DATA_HOME", "OPENCODE_DB", "OPENCODE_DATA_DIR", "EUREKA_SELF_ITERATION",
            "EUREKA_SPECTRUM_OFFSET", "EUREKA_INSTANCE_TAG", "EUREKA_KERNEL_PORT",
            "EUREKA_DEV_USER_DATA"]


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


def kernel_env(mode, extra=None, base_root=GLOBAL_ROOT):
    """组装核进程 env：受控全局根基线 + 本模式注入（取消注入则该键缺省）。"""
    e = dict(os.environ)
    for k in ("OPENCODE_DATA_DIR", "XDG_DATA_HOME", "OPENCODE_DB"):
        e.pop(k, None)
    e["XDG_DATA_HOME"] = base_root            # 受控全局根 stand-in
    e["EUREKA_PROJECT_ROOT"] = ROOT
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
            "proc": proc, "env_subset": {k: env.get(k) for k in ENV_KEYS}}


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
        return (json.loads(r.get("body", "")).get("data") or {}).get("id")
    except Exception:
        return None


def list_ids(port):
    r = http("GET", f"http://127.0.0.1:{port}/api/session")
    try:
        data = json.loads(r.get("body", "")).get("data") or []
        return [s.get("id") for s in data]
    except Exception:
        return []


def has_session(port, sid):
    return bool(sid) and sid in list_ids(port)


def find_dbs(root):
    found = []
    if not os.path.isdir(root):
        return found
    for dp, _dn, fn in os.walk(root):
        for f in fn:
            if f.endswith(".db"):
                found.append(os.path.join(dp, f))
    return sorted(found)


def write_raw(scenario, rec):
    path = os.path.join(EVID, f"{scenario}.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(rec, f, ensure_ascii=False, indent=2)
    print(f"[ctrl] wrote {path}", flush=True)
    return path


def reset_tmp():
    shutil.rmtree(TMP, ignore_errors=True)
    os.makedirs(GLOBAL_ROOT, exist_ok=True)
    shutil.rmtree(SI_DATA, ignore_errors=True)


# ---- 场景 ---------------------------------------------------------------------
def scenario_red_or_green(scenario):
    """红/绿/复绿：正常核 N + 自迭代核 S + 第二正常核 N2（验证 shared 共用）。"""
    reset_tmp()
    m_normal = mode_env(False)
    m_si = mode_env(True)
    rec = {"scenario": scenario, "started": time.strftime("%Y-%m-%d %H:%M:%S"),
           "mode_normal_env": m_normal["env"], "mode_si_env": m_si["env"],
           "si_base": SI_BASE, "global_root": GLOBAL_ROOT}

    n = start_kernel("N_normal", kernel_env(m_normal), os.path.join(TMP, "N"))
    s = start_kernel("S_selfiter", kernel_env(m_si), os.path.join(TMP, "S"))
    n2 = start_kernel("N2_normal", kernel_env(m_normal), os.path.join(TMP, "N2"))
    rec["kernels"] = {k["label"]: {kk: k[kk] for kk in ("port", "pid", "ready_s")}
                      for k in (n, s, n2)}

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
    rec["db_paths"] = {
        "global_root_dbs": find_dbs(GLOBAL_ROOT),
        "si_data_dbs": find_dbs(SI_DATA),
    }
    cv = rec["cross_visibility"]
    red_shared = cv["normal_sid_visible_in_selfiter"] and cv["selfiter_sid_visible_in_normal"]
    green_isolated = (not cv["normal_sid_visible_in_selfiter"]) and (not cv["selfiter_sid_visible_in_normal"])
    shared_ok = cv["normal_sid_visible_in_normal2"] and not cv["selfiter_sid_visible_in_normal2"]
    rec["verdict_bits"] = {"red_shared": red_shared, "green_isolated": green_isolated,
                           "shared_not_over_isolated": shared_ok}
    if scenario in ("red",):
        rec["verdict"] = "RED(E61违反:核数据共用)" if red_shared else "RED_UNEXPECTED"
    else:
        rec["verdict"] = ("GREEN(自迭代隔离+shared共用)"
                          if (green_isolated and shared_ok) else "GREEN_FAIL")

    for k in (n, s, n2):
        stop_kernel(k)
    rec["finished"] = time.strftime("%Y-%m-%d %H:%M:%S")
    write_raw(scenario, rec)
    return rec


def scenario_ablate_isolation():
    """消融1：摘隔离注入 —— self-iteration env 去掉 XDG_DATA_HOME ⇒ 应回红（与正常核共用）。"""
    reset_tmp()
    m_normal = mode_env(False)
    m_si = mode_env(True)
    m_si_ablated = {"env": {k: (None if k == "XDG_DATA_HOME" else v)
                            for k, v in m_si["env"].items()}}
    rec = {"scenario": "ablate_isolation",
           "note": "self-iteration env 摘除 XDG_DATA_HOME（模拟「摘隔离注入」）",
           "si_env_ablated": m_si_ablated["env"]}
    n = start_kernel("N_normal", kernel_env(m_normal), os.path.join(TMP, "N"))
    s = start_kernel("S_ablated", kernel_env(m_si_ablated), os.path.join(TMP, "S"))
    rec["kernels"] = {k["label"]: {"port": k["port"], "pid": k["pid"], "ready_s": k["ready_s"]}
                      for k in (n, s)}
    sid_n = create_session(n["port"])
    time.sleep(0.8)
    visible = has_session(s["port"], sid_n)
    rec["result"] = {"sid_normal": sid_n, "visible_in_ablated_selfiter": visible,
                     "shared": visible}
    rec["verdict"] = "ABLATION_RED(摘隔离→核数据复用)" if visible else "ABLATION_NO_EFFECT"
    for k in (n, s):
        stop_kernel(k)
    rec["finished"] = time.strftime("%Y-%m-%d %H:%M:%S")
    write_raw("ablate_isolation", rec)
    return rec


def scenario_ablate_mode_cond():
    """消融2：摘模式条件化 —— 把自迭代隔离 env 误加到 normal 实例 ⇒ 普通多开被误隔离 ⇒ 回红。

    判据：基线 normal(N) 与「被误隔离的 normal(Nw)」不再共用 ⇒ shared-sharing 破坏即回红。
    """
    reset_tmp()
    m_normal = mode_env(False)
    m_si = mode_env(True)
    # 模拟「无模式条件」：把 self-iteration 的隔离 env 强加给 normal 实例
    mis = {"XDG_DATA_HOME": m_si["env"].get("XDG_DATA_HOME")}
    rec = {"scenario": "ablate_mode_cond",
           "note": "把 self-iteration 隔离 env 误加到 normal（模拟「摘模式条件化」）",
           "misapplied_env": mis}
    n = start_kernel("N_baseline_normal", kernel_env(m_normal), os.path.join(TMP, "N"))
    nw = start_kernel("Nw_over_isolated", kernel_env(m_normal, extra=mis), os.path.join(TMP, "Nw"))
    rec["kernels"] = {k["label"]: {"port": k["port"], "pid": k["pid"], "ready_s": k["ready_s"]}
                      for k in (n, nw)}
    sid = create_session(n["port"])
    time.sleep(0.8)
    visible = has_session(nw["port"], sid)
    rec["result"] = {"sid_baseline_normal": sid, "visible_in_over_isolated": visible,
                     "shared_broken": not visible}
    rec["verdict"] = "ABLATION_RED(摘模式条件→普通多开被误隔离)" if not visible else "ABLATION_NO_EFFECT"
    for k in (n, nw):
        stop_kernel(k)
    rec["finished"] = time.strftime("%Y-%m-%d %H:%M:%S")
    write_raw("ablate_mode_cond", rec)
    return rec


def main():
    sc = sys.argv[1] if len(sys.argv) > 1 else "all"
    out = {}
    if sc in ("red", "all"):
        out["red"] = scenario_red_or_green("red")
    if sc in ("green", "all"):
        out["green"] = scenario_red_or_green("green")
    if sc in ("ablate_isolation", "all"):
        out["ablate_isolation"] = scenario_ablate_isolation()
    if sc in ("ablate_mode_cond", "all"):
        out["ablate_mode_cond"] = scenario_ablate_mode_cond()
    if sc in ("regreen", "all"):
        out["regreen"] = scenario_red_or_green("regreen")
    shutil.rmtree(SI_DATA, ignore_errors=True)
    print(json.dumps({k: v.get("verdict") for k, v in out.items()}, ensure_ascii=False), flush=True)


if __name__ == "__main__":
    main()
