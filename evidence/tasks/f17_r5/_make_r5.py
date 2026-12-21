# -*- coding: utf-8 -*-
"""F17 R5 B1 器械生成器：从 R4C 器械生成 R5 副本（最小差异 + 每处替换 fail-loud）。

生成物：
  f17_r5_seq.py      ← f17_r4c_seq.py      （桥 8777 / 隔离 userdata f17_r5_userdata / f17_r5 路径）
  f17_r5_run_arm.py  ← f17_r4c_run_arm.py  （注入锚定主进程 prompt-submitted 日志 + error 后继续观察 success）
  f17_r5_i7check.py  ← f17_r4c_i7check.py  （own 口 8777）
纪律：不改原 assets（R4C 目录零触碰）。
"""
import shutil
from pathlib import Path

SRC = Path(r"d:\eureka_agent\test_reports\f17_r4\c")
DST = Path(r"d:\eureka_agent\test_reports\f17_r5")
DST.mkdir(parents=True, exist_ok=True)


def rep(txt: str, old: str, new: str, n: int = 1, tag: str = ""):
    c = txt.count(old)
    assert c == n, f"[{tag}] expected {n} occurrence(s), found {c}: {old[:80]!r}"
    return txt.replace(old, new)


# ---------------------------------------------------------------- seq
seq = (SRC / "f17_r4c_seq.py").read_text(encoding="utf-8")
seq = rep(seq, "HERE = Path(r\"d:\\eureka_agent\\test_reports\\f17_r4\\c\")",
          "HERE = Path(r\"d:\\eureka_agent\\test_reports\\f17_r5\")", 1, "seq.HERE")
seq = rep(seq, "USER_DATA = Path(r\"d:\\eureka_agent\\test_reports\\f17_r4c_userdata\")",
          "USER_DATA = Path(r\"d:\\eureka_agent\\test_reports\\f17_r5_userdata\")", 1, "seq.USER_DATA")
seq = rep(seq, "SEED_SRC = Path(r\"d:\\eureka_agent\\test_reports\\f17_r3_userdata\")",
          "SEED_SRC = Path(r\"d:\\eureka_agent\\test_reports\\f17_r4c_userdata\")", 1, "seq.SEED_SRC")
seq = rep(seq, "BRIDGE_PORT = 8776", "BRIDGE_PORT = 8777", 1, "seq.BRIDGE_PORT")
# F17 R5 B1：本机 5174 被 OS 级阻塞（EACCES，裸 node listen 探针实证：5174 ERR / 5175+ OK）
# ⇒ 以专用 env EUREKA_VITE_PORT 钉 5175（electron.vite.config.ts 优先读取该 env）。
seq = rep(seq, '    "EUREKA_INSTANCE_TAG": "f17",   # 与 R1 同构（port_spectrum offset 行为一致）；runtime 文件已单列\n',
          '    "EUREKA_INSTANCE_TAG": "f17",   # 与 R1 同构（port_spectrum offset 行为一致）；runtime 文件已单列\n'
          '    "EUREKA_VITE_PORT": "5175",     # F17 R5 B1：5174 本机 OS 级 EACCES（探针实证）→ 钉 5175\n',
          1, "seq.viteport")
seq = rep(seq, "test_reports\\f17_r4\\c\\runtime_ports.json", "test_reports\\f17_r5\\runtime_ports.json", 1, "seq.ports_file")
seq = rep(seq, "bridge_f17r4c.log", "bridge_f17r5.log", 1, "seq.bridgelog")
seq = rep(seq, "bridge_f17r4c.pid", "bridge_f17r5.pid", 1, "seq.bridgepid")
seq = rep(seq, "extra = [\"--inject-round\", \"4\", \"--kill-delay-s\", \"2.5\", \"--down-s\", \"30.0\"]",
          "extra = [\"--inject-round\", \"4\", \"--kill-delay-s\", \"1.2\", \"--down-s\", \"30.0\"]", 1, "seq.killdelay")
seq = rep(seq, "str(HERE / \"f17_r4c_run_arm.py\")", "str(HERE / \"f17_r5_run_arm.py\")", 1, "seq.runarm")
seq = rep(seq, '"""F17 R3 序列编排器（基座 = f17_r1_seq.py；R3 = 对抗注入轮 Task 4.2/U-3）。',
          '"""F17 R5 B1 序列编排器（基座 = f17_r4c_seq.py；R5-B1 = M7 终态合成里程碑 live）。', 1, "seq.doc")
(DST / "f17_r5_seq.py").write_text(seq, encoding="utf-8")
print("[gen] f17_r5_seq.py")

# ---------------------------------------------------------------- run_arm
ra = (SRC / "f17_r4c_run_arm.py").read_text(encoding="utf-8")
ra = rep(ra, 'OUT_DIR = Path(r"d:\\eureka_agent\\test_reports\\f17_r4\\c")',
         'OUT_DIR = Path(r"d:\\eureka_agent\\test_reports\\f17_r5")', 1, "ra.OUT_DIR")
# 目录深度差异修正：R4C 在 f17_r4/c（三级）→ R5 在 f17_r5（二级）；sys.path 上跳改两级。
ra = rep(ra, "sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))",
         "sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))", 1, "ra.syspath")
ra = rep(ra, 'BRIDGE_PORT = int(os.environ.get("F17R4C_BRIDGE_PORT", "8776"))',
         'BRIDGE_PORT = int(os.environ.get("F17R5_BRIDGE_PORT", "8777"))', 1, "ra.BRIDGE_PORT")
ra = rep(ra, 'BRIDGE_LOG = OUT_DIR / "bridge_f17r4c.log"', 'BRIDGE_LOG = OUT_DIR / "bridge_f17r5.log"', 1, "ra.BRIDGE_LOG")
ra = rep(ra, '"bridge_f17r4c.log"', '"bridge_f17r5.log"', 1, "ra.bridgelog2")

OLD_INJ = """                # ---- R3 注入（X 臂）：fire+kill_delay 杀自管桥 → down 秒 → respawn（手法 3）----
                if args.inject_round == i:
                    inj = {"round": i, "kill_delay_s": args.kill_delay_s, "down_s": args.down_s}
                    await asyncio.sleep(args.kill_delay_s)
                    t_kill = time.time()
                    inj.update(kill_bridge())
                    await asyncio.sleep(args.down_s)
                    inj["respawn"] = spawn_bridge()
                    t_rec = time.time()
                    inj["t_kill_rel_s"] = round(t_kill - t_submit, 2)
                    inj["down_actual_s"] = round(t_rec - t_kill, 2)
                    inj["healthz_after"] = bridge_healthz()
                    r_rec["inject"] = inj
                    if not (inj["respawn"].get("healthz") and inj["healthz_after"]):
                        rec["anomalies"].append(
                            f"r{i}: 注入后桥未恢复健康（respawn={inj['respawn']}）——后续轮次将连锁失败")"""
NEW_INJ = """                # ---- F17 R5 B1 注入（XR 臂）：主进程「prompt submitted」日志锚定 + kill_delay 秒
                # 杀自管桥 → down 秒 → respawn。结构触发（非 sleep 撞概率）：杀点必落
                # 「核运行期或终态待送达窗」——terminal 帧可被断桥截断（复现 C6 根因形态）。
                if args.inject_round == i:
                    inj = {"round": i, "kill_delay_s": args.kill_delay_s, "down_s": args.down_s,
                           "anchor": "main-log:Eureka prompt submitted + delay"}
                    _ps0 = count_in_log(tag, "Eureka prompt submitted")
                    _t_ps = time.time()
                    _ps_seen = False
                    while time.time() - _t_ps < 20.0:
                        if count_in_log(tag, "Eureka prompt submitted") > _ps0:
                            _ps_seen = True
                            break
                        await asyncio.sleep(0.25)
                    inj["prompt_submitted_seen"] = _ps_seen
                    inj["t_prompt_submitted_s"] = round(time.time() - t_submit, 2)
                    await asyncio.sleep(args.kill_delay_s)
                    t_kill = time.time()
                    inj.update(kill_bridge())
                    await asyncio.sleep(args.down_s)
                    inj["respawn"] = spawn_bridge()
                    t_rec = time.time()
                    inj["t_kill_rel_s"] = round(t_kill - t_submit, 2)
                    inj["down_actual_s"] = round(t_rec - t_kill, 2)
                    inj["healthz_after"] = bridge_healthz()
                    inj["stream_finished_before_round"] = fc_round_pre
                    inj["stream_finished_at_kill"] = count_in_log(tag, "Eureka stream finished")
                    inj["kill_in_run_window"] = (inj["stream_finished_at_kill"] == fc_round_pre)
                    r_rec["inject"] = inj
                    if not (inj["respawn"].get("healthz") and inj["healthz_after"]):
                        rec["anomalies"].append(
                            f"r{i}: 注入后桥未恢复健康（respawn={inj['respawn']}）——后续轮次将连锁失败")"""
ra = rep(ra, OLD_INJ, NEW_INJ, 1, "ra.inject")

OLD_ERR = """                    if s.get("lastStatus") == "error":
                        _txt = s.get("lastErrText") or ""
                        t_converge = time.time()
                        if "受理超时" in _txt:
                            converge_reason = "D_ack"
                        elif "内核已收口" in _txt:
                            converge_reason = "D_div"
                        elif "通道重连后" in _txt:
                            converge_reason = "D_self"
                        elif "响应流已结束" in _txt:
                            converge_reason = "D_end"
                        else:
                            converge_reason = "UNKNOWN:" + _txt[:120]
                        break"""
NEW_ERR = """                    if s.get("lastStatus") == "error" and t_converge is None:
                        _txt = s.get("lastErrText") or ""
                        t_converge = time.time()
                        if "受理超时" in _txt:
                            converge_reason = "D_ack"
                        elif "内核已收口" in _txt:
                            converge_reason = "D_div"
                        elif "通道重连后" in _txt:
                            converge_reason = "D_self"
                        elif "响应流已结束" in _txt:
                            converge_reason = "D_end"
                        else:
                            converge_reason = "UNKNOWN:" + _txt[:120]
                        # F17 R5 B1：error 后不 break——继续观察 M7 终态合成到达后的 success
                        # 回翻（pre-B1 无此回翻，永久悬挂）；success/timeout 仍收轮。"""
ra = rep(ra, OLD_ERR, NEW_ERR, 1, "ra.err_continue")

OLD_FIELDS = """                    "converged": bool(t_converge),
                    "wall_s": round(time.time() - t_submit, 1),"""
NEW_FIELDS = """                    "converged": bool(t_converge),
                    "post_error_success": bool(t_done and t_converge),
                    "t_error_to_success_s": (round(t_done - t_converge, 2) if (t_done and t_converge) else None),
                    "wall_s": round(time.time() - t_submit, 1),"""
ra = rep(ra, OLD_FIELDS, NEW_FIELDS, 1, "ra.fields")

OLD_FINAL = """        # ---- final 导出 ----"""
NEW_FINAL = """        # ---- F17 R5 B1：注入轮核投影（自管理桥 /api/session/:sid/message）——文本对账证据 ----
        try:
            import re as _re_b1
            import requests as _rq_b1
            _s_b1 = (OUT_DIR / f"dev_{tag}.log").read_text(encoding="utf-8", errors="replace")
            _s_b1 = _re_b1.sub(r"\\x1b\\[[0-9;]*m", "", _s_b1)
            _kms = _re_b1.findall(r"Eureka kernel session created \\{[\\s\\S]{0,240}?kernelSessionId: '([^']+)'", _s_b1)
            _sid_b1 = _kms[-1] if _kms else None
            if _sid_b1:
                _resp_b1 = _rq_b1.get(
                    f"http://127.0.0.1:{BRIDGE_PORT}/api/session/{_sid_b1}/message", timeout=15)
                rec["b1_kernel_projection"] = {"kernelSessionId": _sid_b1,
                                               "http_status": _resp_b1.status_code,
                                               "body": _resp_b1.json()}
            else:
                rec["b1_kernel_projection"] = {"__err__": "kernel session id not found in dev log"}
        except Exception as _e_b1:  # noqa: BLE001
            rec["b1_kernel_projection"] = {"__err__": str(_e_b1)[:300]}

        # ---- final 导出 ----"""
ra = rep(ra, OLD_FINAL, NEW_FINAL, 1, "ra.kernel_projection")
(DST / "f17_r5_run_arm.py").write_text(ra, encoding="utf-8")
print("[gen] f17_r5_run_arm.py")

# ---------------------------------------------------------------- i7check
i7 = (SRC / "f17_r4c_i7check.py").read_text(encoding="utf-8")
i7 = rep(i7, "HERE = Path(r\"d:\\eureka_agent\\test_reports\\f17_r4\\c\")",
         "HERE = Path(r\"d:\\eureka_agent\\test_reports\\f17_r5\")", 1, "i7.HERE")
i7 = rep(i7, 'OWN = ["8776", "5174", "9334", "23335", "4097"]',
         'OWN = ["8777", "5175", "9334", "23335", "4097"]', 1, "i7.own")
(DST / "f17_r5_i7check.py").write_text(i7, encoding="utf-8")
print("[gen] f17_r5_i7check.py")

# ---------------------------------------------------------------- launcher
(DST / "_launch_r5.py").write_text(
    '''# -*- coding: utf-8 -*-
"""F17 R5 B1 detached 启动器。用法：python _launch_r5.py <logbase> <seq args...>"""
import subprocess
import sys
from pathlib import Path

HERE = Path(r"d:\\eureka_agent\\test_reports\\f17_r5")
logbase, seq_args = sys.argv[1], sys.argv[2:]
out = open(HERE / f"{logbase}.log", "wb")
err = open(HERE / f"{logbase}.err", "wb")
DETACHED = 0x00000008 | 0x00000200
p = subprocess.Popen([sys.executable, str(HERE / "f17_r5_seq.py")] + seq_args,
                     cwd=str(HERE), stdout=out, stderr=err,
                     stdin=subprocess.DEVNULL, creationflags=DETACHED, close_fds=True)
(HERE / f"{logbase}.pid").write_text(str(p.pid), encoding="utf-8")
print(f"launched seq pid={p.pid} args={seq_args} -> {logbase}.log")
''', encoding="utf-8")
print("[gen] _launch_r5.py")
print("DONE")
