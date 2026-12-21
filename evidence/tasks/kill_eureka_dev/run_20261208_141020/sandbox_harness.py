#!/usr/bin/env python3
"""sandbox_harness.py — kill_eureka_dev.py 的安全功能/误杀沙箱验证（含二级/非解释器后代）。

安全前提：
  - 唯一 TOKEN（KE_SANDBOX_<随机>），所有被测/对照进程都带该 TOKEN；
  - 被测脚本用 --sandbox-only --sandbox-token TOKEN 运行 => 只可能杀 TOKEN 命中者，
    逻辑上无法触达无 TOKEN 的 live 共享栈（AGENTS §4.15）；
  - 全程不裸跑非 dry-run 的普通清理；不调用 graceful（sandbox 自动跳过）。

覆盖链：
  S1..S6   假 eureka（解释器 + 路径/模块令牌 + TOKEN）=> 应被杀
  S7       eureka seed 拉起 cmd 子壳（TOKEN+特征）=> 子壳是 shell，应存活（子树跳过 shell）
  链 A     seed(解释器,eureka) -> child(普通 python,非eureka) -> grandchild(普通 python,非eureka)
           => child & grandchild 仅能经子树被杀（证明二级/更深后代完整性），应全死
  链 B     seed(解释器,eureka) -> wscript.exe(非解释器、非 shell, TOKEN)
           => 证明非解释器后代被纳入杀集（/T 等价），应死
  对照     C1 普通 python(TOKEN,非eureka) / C2 独立 cmd 壳(TOKEN+eureka 特征) /
           C4 pytest 哨兵 python(TOKEN+eureka 特征) => 均应存活

产物：run_*/sandbox_result.json。退出码：0=全断言通过；2=有失败。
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
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))  # D:\eureka_agent
KILL = os.path.join(ROOT, "kill_eureka_dev.py")
WSCRIPT = os.path.join(os.environ.get("SystemRoot", r"C:\WINDOWS"), "System32", "wscript.exe")
TOKEN = "KE_SANDBOX_" + uuid.uuid4().hex[:12]
SLEEP = "import time;time.sleep(300)"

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
            ct = psutil.Process(p.pid).create_time()
            break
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


def py_fake(tag, extra_args, expect="dead"):
    argv = [PY, "-c", SLEEP, "dummy"] + list(extra_args) + [TOKEN]
    return spawn(tag, argv, expect)


def wait_child(parent_pid, name_eq, timeout=7.0):
    """轮询 parent_pid 的直接子进程，返回首个 name==name_eq 的 (pid, create_time)。"""
    deadline = time.time() + timeout
    while time.time() < deadline:
        try:
            for ch in psutil.Process(parent_pid).children(recursive=False):
                if (ch.name() or "").lower() == name_eq:
                    return ch.pid, ch.create_time()
        except Exception:
            pass
        time.sleep(0.1)
    return None, None


def record_discovered(tag, pid, ct, expect, note=""):
    results["spawned"][tag] = {"pid": pid, "create_time": ct, "expect": expect, "note": note}


def spawn_code(inner_code):
    return (
        "import sys,subprocess,time\n"
        "subprocess.Popen([sys.executable,'-c'," + repr(inner_code) + ",'dummy'," + repr(TOKEN) + "])\n"
        "time.sleep(300)\n"
    )


def main():
    try:
        os.makedirs(HERE, exist_ok=True)
        vbs = os.path.join(HERE, "sleep_%s.vbs" % TOKEN)
        with open(vbs, "w", encoding="utf-8") as f:
            f.write("WScript.Sleep 300000\n")

        # ---- 期望被杀：假 eureka 直命中 ----
        py_fake("S1_hsg", ["-m", "模块0_核适配层.u0_hsg_standalone"])
        py_fake("S2_module13", [os.path.join(ROOT, "modules", "模块13_Homura-s-gun锚点契约", "ui", "serve.py"), "homura-s-gun"])
        py_fake("S3_electron_vite", ["electron-vite"])
        py_fake("S4_b7_worker", ["-m", "模块0_核适配层.b7_worker"])
        py_fake("S5_f34_guard", ["f34_eureka_guard"])
        py_fake("S6_u0_cui", ["u0_cui"])

        # ---- 期望存活对照 ----
        py_fake("C1_plain_py", [], expect="alive")
        py_fake("C4_pytest", ["-m", "pytest", "模块0_核适配层.u0_http_bridge"], expect="alive")
        child_cmd = ("ping -n 300 127.0.0.1 >nul & rem "
                     "eureka_agent\\modules\\模块i_EurekaProkaryon " + TOKEN)
        spawn("C2_shell_standalone", ["cmd", "/c", child_cmd], "alive")

        # ---- S7：eureka seed 拉起 cmd 子壳（shell，应存活）----
        seed_code = (
            "import subprocess,time\n"
            "subprocess.Popen(['cmd','/c'," + repr(child_cmd) + "])\n"
            "time.sleep(300)\n"
        )
        s7 = spawn("S7_seed_with_shellchild",
                   [PY, "-c", seed_code, "dummy", "-m", "模块0_核适配层.u0_hsg_standalone", TOKEN],
                   "dead")
        c3_pid, c3_ct = wait_child(s7.pid, "cmd.exe")
        record_discovered("C3_shell_child_of_seed", c3_pid, c3_ct, "alive",
                          "cmd child of S7; subtree must skip shell")

        # ---- 链 A：eureka seed -> 普通 python -> 普通 python（仅经子树被杀，深度 2）----
        grand_code = "import time;time.sleep(300)"
        child_a_code = spawn_code(grand_code)          # childA: 普通 python,非eureka
        seed_a_code = spawn_code(child_a_code)         # seedA: 拉起 childA
        sa = spawn("A_seed", [PY, "-c", seed_a_code, "dummy",
                              "-m", "模块0_核适配层.u0_hsg_standalone", TOKEN], "dead")
        ca_pid, ca_ct = wait_child(sa.pid, "python.exe")
        record_discovered("A_child_plain_py", ca_pid, ca_ct, "dead",
                          "非eureka 普通 python, seedA 直接子进程")
        ga_pid, ga_ct = (None, None)
        if ca_pid:
            ga_pid, ga_ct = wait_child(ca_pid, "python.exe")
        record_discovered("A_grandchild_plain_py", ga_pid, ga_ct, "dead",
                          "非eureka 普通 python, 深度 2 后代")

        # ---- 链 B：eureka seed -> wscript.exe（非解释器、非 shell，应死）----
        seed_b_code = (
            "import subprocess,time\n"
            "subprocess.Popen([" + ",".join(repr(x) for x in [WSCRIPT, "//B", vbs, TOKEN]) + "])\n"
            "time.sleep(300)\n"
        )
        sb = spawn("B_seed", [PY, "-c", seed_b_code, "dummy",
                              "-m", "模块0_核适配层.b7_worker", TOKEN], "dead")
        wb_pid, wb_ct = wait_child(sb.pid, "wscript.exe", timeout=8.0)
        record_discovered("B_wscript_child", wb_pid, wb_ct, "dead",
                          "非解释器非shell 后代; 证明非解释器后代纳入杀集")

        record_assert("A_child_discovered", bool(ca_pid), "pid=%s" % ca_pid)
        record_assert("A_grandchild_discovered", bool(ga_pid), "pid=%s" % ga_pid)
        record_assert("B_wscript_discovered", bool(wb_pid), "pid=%s" % wb_pid)
        record_assert("C3_child_discovered", bool(c3_pid), "pid=%s" % c3_pid)

        time.sleep(0.8)  # 让 cmdline 就绪

        known = {v["pid"] for v in results["spawned"].values() if v["pid"]}

        # ---- 步骤 1：dry-run（sandbox）----
        dry = subprocess.run(
            [PY, KILL, "--dry-run", "--json", "--sandbox-only", "--sandbox-token", TOKEN],
            capture_output=True, text=True, encoding="utf-8", errors="replace",
            creationflags=NO_WINDOW, timeout=60,
        )
        try:
            dryj = json.loads(dry.stdout)
        except Exception:
            dryj = {}
        results["artifacts"]["dryrun"] = dryj
        would = set(r["pid"] for r in dryj.get("would_kill", []))
        dead_pids = {v["pid"] for v in results["spawned"].values()
                     if v.get("expect") == "dead" and v.get("pid")}
        alive_pids = {v["pid"] for v in results["spawned"].values()
                      if v.get("expect") == "alive" and v.get("pid")}

        record_assert("dryrun_rc0", dry.returncode == 0, "rc=%s" % dry.returncode)
        record_assert("dryrun_lists_all_dead_targets", dead_pids.issubset(would),
                      "missing=%s" % sorted(dead_pids - would))
        record_assert("dryrun_excludes_controls", (would & alive_pids) == set(),
                      "leaked=%s" % sorted(would & alive_pids))
        record_assert("dryrun_only_token_spawned", would.issubset(known),
                      "foreign=%s" % sorted(would - known))

        # ---- 步骤 2：非 dry-run（sandbox）----
        run = subprocess.run(
            [PY, KILL, "--json", "--sandbox-only", "--sandbox-token", TOKEN,
             "--no-graceful", "--max-rounds", "4", "--timeout-s", "30"],
            capture_output=True, text=True, encoding="utf-8", errors="replace",
            creationflags=NO_WINDOW, timeout=90,
        )
        try:
            runj = json.loads(run.stdout)
        except Exception:
            runj = {}
        results["artifacts"]["run"] = runj
        time.sleep(1.0)

        dead_still = {t: v["pid"] for t, v in results["spawned"].items()
                      if v.get("expect") == "dead" and alive(v["pid"], v.get("create_time"))}
        record_assert("all_dead_targets_killed", not dead_still, "still_alive=%s" % dead_still)

        # 关键：二级/非解释器后代确实被杀
        record_assert("A_child_killed", bool(ca_pid) and not alive(ca_pid, ca_ct), "pid=%s" % ca_pid)
        record_assert("A_grandchild_killed", bool(ga_pid) and not alive(ga_pid, ga_ct), "pid=%s" % ga_pid)
        record_assert("B_wscript_noninterp_killed", bool(wb_pid) and not alive(wb_pid, wb_ct), "pid=%s" % wb_pid)

        alive_dead = {t: v["pid"] for t, v in results["spawned"].items()
                      if v.get("expect") == "alive" and not alive(v["pid"], v.get("create_time"))}
        record_assert("controls_all_alive", not alive_dead, "wrongly_killed=%s" % alive_dead)

        record_assert("run_clean_ok", bool(runj.get("ok")),
                      "ok=%s remaining=%s" % (runj.get("ok"),
                                              [r.get("pid") for r in runj.get("remaining_procs", [])]))

        shell_ok = (alive(results["spawned"]["C2_shell_standalone"]["pid"],
                          results["spawned"]["C2_shell_standalone"]["create_time"]) and
                    (c3_pid is None or alive(c3_pid, c3_ct)))
        record_assert("shells_not_dragged", shell_ok, "C2/C3 survival")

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
            with open(os.path.join(HERE, "sandbox_result.json"), "w", encoding="utf-8") as f:
                json.dump(results, f, ensure_ascii=False, indent=2)
        except Exception:
            pass
        all_pass = bool(results["assertions"]) and all(a["pass"] for a in results["assertions"])
        print("\nSANDBOX_ALL_PASS=%s" % all_pass)
        sys.exit(0 if all_pass else 2)


if __name__ == "__main__":
    main()
