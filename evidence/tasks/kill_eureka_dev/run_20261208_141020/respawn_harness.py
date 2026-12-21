#!/usr/bin/env python3
"""respawn_harness.py — 带重生者的合成栈，验证多轮收敛 + 误杀抑制（唯一 TOKEN 硬隔离）。

合成：
  R_guardian  python，cmd 含 kernel_guardian，循环重生一个假 kernel 子进程（非其杀即重生）
  fake kernel python，cmd 含 <ROOT>/modules/.../server.py（仓库路径）+ TOKEN（eureka）
  R_bridge    python，cmd 含 u0_http_bridge + TOKEN
  R_hsg       python，cmd 含 u0_hsg_standalone + TOKEN
  R_control   普通 python + TOKEN（无 eureka 特征）——必须存活

步骤：
  1) 起 guardian，拿到第一个 kernel K1；
  2) 自己 taskkill K1，等待 guardian 重生出 K2（K2 != K1）⇒ 证明重生机制生效；
  3) 起 bridge/hsg/control；
  4) 跑 `--sandbox-only --sandbox-token TOKEN`（只可能杀 TOKEN 命中者）；
  5) 断言：guardian/bridge/hsg/全部（含重生）kernel 最终全死；ok=true；remaining=[]；
     无任何 TOKEN+eureka 残留；control 存活。

退出码：0=全断言通过；2=有失败。
"""
import json
import os
import subprocess
import sys
import time
import uuid

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

import psutil  # type: ignore

NO_WINDOW = 0x08000000 if os.name == "nt" else 0
PY = sys.executable
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
KILL = os.path.join(ROOT, "kill_eureka_dev.py")
TOKEN = "KE_SANDBOX_" + uuid.uuid4().hex[:12]
SLEEP = "import time;time.sleep(300)"
KERNEL_SCRIPT = os.path.join(ROOT, "modules", "模块i_EurekaProkaryon", "session", "server.py")

results = {"token": TOKEN, "spawned": {}, "assertions": [], "artifacts": {}}


def record_assert(name, ok, detail=""):
    results["assertions"].append({"name": name, "pass": bool(ok), "detail": detail})
    print(("[PASS] " if ok else "[FAIL] ") + name + ((" :: " + str(detail)) if detail else ""))


def spawn(tag, argv, expect):
    p = subprocess.Popen(argv, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                         stderr=subprocess.DEVNULL, creationflags=NO_WINDOW)
    ct = None
    for _ in range(20):
        try:
            ct = psutil.Process(p.pid).create_time(); break
        except Exception:
            time.sleep(0.02)
    results["spawned"][tag] = {"pid": p.pid, "create_time": ct, "expect": expect}
    return p


def alive(pid, ct):
    try:
        pr = psutil.Process(pid)
        if not pr.is_running():
            return False
        if ct is not None and abs(pr.create_time() - ct) > 0.001:
            return False
        return True
    except Exception:
        return False


def child_python_pids(pid):
    try:
        return [c.pid for c in psutil.Process(pid).children(recursive=False)
                if (c.name() or "").lower() == "python.exe"]
    except Exception:
        return []


def wait_new_python_child(pid, exclude, timeout=6.0):
    end = time.time() + timeout
    while time.time() < end:
        for cp in child_python_pids(pid):
            if cp not in exclude:
                try:
                    return cp, psutil.Process(cp).create_time()
                except Exception:
                    pass
        time.sleep(0.1)
    return None, None


def leftover_eureka_token():
    tok = TOKEN.lower()
    out = []
    for p in psutil.process_iter(["pid", "name", "cmdline"]):
        try:
            cmd = " ".join(p.info.get("cmdline") or []).lower().replace("/", "\\")
        except Exception:
            continue
        if tok in cmd and any(t in cmd for t in
                              ["kernel_guardian", "u0_http_bridge", "u0_hsg_standalone", "eureka_agent\\modules"]):
            out.append([p.info.get("pid"), p.info.get("name")])
    return out


def main():
    try:
        os.makedirs(HERE, exist_ok=True)

        guard_code = (
            "import sys,subprocess,time\n"
            "TOK=" + repr(TOKEN) + "\n"
            "KARG=[sys.executable,'-c','import time;time.sleep(300)','dummy',"
            + repr(KERNEL_SCRIPT) + ",TOK]\n"
            "child=None\n"
            "while True:\n"
            "    if child is None or child.poll() is not None:\n"
            "        child=subprocess.Popen(KARG,creationflags=0x08000000)\n"
            "    time.sleep(0.35)\n"
        )
        guardian = spawn("R_guardian",
                         [PY, "-c", guard_code, "dummy", "-m", "模块0_核适配层.kernel_guardian", TOKEN],
                         "dead")

        k1, k1_ct = wait_new_python_child(guardian.pid, set(), timeout=6.0)
        record_assert("kernel_K1_spawned", bool(k1), "pid=%s" % k1)

        # 主动杀 K1，逼 guardian 重生 K2（证明重生机制生效）
        if k1:
            subprocess.run(["taskkill", "/PID", str(k1), "/F"],
                           capture_output=True, creationflags=NO_WINDOW, timeout=10)
        k2, k2_ct = wait_new_python_child(guardian.pid, {k1}, timeout=6.0)
        record_assert("kernel_respawned_K2", bool(k2) and k2 != k1, "K1=%s K2=%s" % (k1, k2))
        results["artifacts"]["K1"] = k1
        results["artifacts"]["K2"] = k2

        spawn("R_bridge", [PY, "-c", SLEEP, "dummy", "-m", "模块0_核适配层.u0_http_bridge", TOKEN], "dead")
        spawn("R_hsg", [PY, "-c", SLEEP, "dummy", "u0_hsg_standalone", TOKEN], "dead")
        spawn("R_control_plain", [PY, "-c", SLEEP, "dummy", TOKEN], "alive")

        time.sleep(0.6)

        # 跑 kill（sandbox，只可能命中 TOKEN）
        run = subprocess.run(
            [PY, KILL, "--json", "--sandbox-only", "--sandbox-token", TOKEN,
             "--max-rounds", "8", "--timeout-s", "30"],
            capture_output=True, text=True, encoding="utf-8", errors="replace",
            creationflags=NO_WINDOW, timeout=120,
        )
        try:
            runj = json.loads(run.stdout)
        except Exception:
            runj = {}
        results["artifacts"]["run"] = runj
        time.sleep(1.0)

        record_assert("run_ok_true", runj.get("ok") is True, "ok=%s" % runj.get("ok"))
        record_assert("run_remaining_empty", runj.get("remaining_procs") == [],
                      "remaining=%s" % [r.get("pid") for r in runj.get("remaining_procs", [])])
        record_assert("run_no_kill_failures", runj.get("kill_failures") == [],
                      "kill_failures=%s" % runj.get("kill_failures"))
        record_assert("reached_multiple_rounds", len(runj.get("rounds", [])) >= 2,
                      "rounds=%s" % len(runj.get("rounds", [])))

        # 独立断言：guardian 及全部（含重生）kernel 均死
        record_assert("guardian_dead", not alive(guardian.pid, results["spawned"]["R_guardian"]["create_time"]),
                      "pid=%s" % guardian.pid)
        left = leftover_eureka_token()
        record_assert("no_eureka_token_residual", not left, "leftover=%s" % left)

        for tag in ("R_bridge", "R_hsg"):
            v = results["spawned"][tag]
            record_assert(tag + "_dead", not alive(v["pid"], v["create_time"]), "pid=%s" % v["pid"])

        cv = results["spawned"]["R_control_plain"]
        record_assert("control_alive", alive(cv["pid"], cv["create_time"]), "pid=%s" % cv["pid"])

    finally:
        for v in results["spawned"].values():
            pid = v.get("pid")
            if not pid:
                continue
            try:
                subprocess.run(["taskkill", "/PID", str(pid), "/T", "/F"],
                               capture_output=True, creationflags=NO_WINDOW, timeout=10)
            except Exception:
                pass
        try:
            with open(os.path.join(HERE, "respawn_result.json"), "w", encoding="utf-8") as f:
                json.dump(results, f, ensure_ascii=False, indent=2)
        except Exception:
            pass
        all_pass = bool(results["assertions"]) and all(a["pass"] for a in results["assertions"])
        print("\nRESPAWN_ALL_PASS=%s" % all_pass)
        sys.exit(0 if all_pass else 2)


if __name__ == "__main__":
    main()
