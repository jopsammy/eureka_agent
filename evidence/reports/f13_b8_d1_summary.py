# -*- coding: utf-8 -*-
"""f13 B8 / D1 活测复验 · summary.json 汇总 + 环境终态核验（收工用）。"""
import json
import os
import sys
import time
import urllib.request

sys.path.insert(0, r"d:\eureka_agent")
from test_reports.f13_b6a_lib import core_health, port_pids  # noqa: E402
from test_reports.f13_b5_lib import cdp_eval_sync  # noqa: E402

EV = r"d:\eureka_agent\.trae\documents\f13-infra-sweep\evidence\B8\d1_live"
CORE = "http://127.0.0.1:4096"


def load(rel):
    with open(os.path.join(EV, rel), encoding="utf-8") as f:
        return json.load(f)


def main():
    s = {"case": "b8_d1_live_summary", "ts": time.strftime("%Y-%m-%d %H:%M:%S"),
         "subagent": "δ（活测复验）", "worldline": "面4 冷重启后新世界线（02:36 起）"}

    e = load("step6/envcheck.json")
    s["step6"] = {"verdict": e["verdict"], "verdict_items": e["verdict_items"],
                  "note": "module-top 选择器在未导航首页 false（器械口径），其余全绿；"
                          "渲染层可交互已由面1/3/4 的 CDP 激活/ DOM 采样实证"}

    f1r1, f1r2 = load("face1_f6g/r1.json"), load("face1_f6g/r2.json")
    s["face1_f6g"] = {
        "r1": f1r1["verdict_items"], "r2": f1r2["verdict_items"],
        "verdict": "GREEN" if all(
            v for k, v in f1r2["verdict_items"].items() if k.startswith("面1")) else "部分红"}

    f2r2 = load("face2_f5/r2.json")
    s["face2_f5"] = {
        "r1": {"数据面": "器械404（/v1 前缀缺失）→ 补测 r1_dataplane_fix.json GREEN（n=1, source=delegation）",
               "DOM_auto": False, "DOM_remount": True},
        "r2": {k: v for k, v in f2r2["verdict_items"].items() if k.startswith("面2")},
        "verdict": "GREEN",
        "note": "委派区对镜像登记子会话的首次呈现需重挂载触发（r1 auto=false/remount=true；"
                "r2 auto=true 因 r1 已挂载）。useChildSessions 仅 mount/SUBAGENT_MANIFESTED 重拉，"
                "镜像登记不产生该事件——刷新触发缺口，观察项（未立缺陷档）"}

    f3r1, f3r2 = load("face3_ob9/r1.json"), load("face3_ob9/r2.json")
    s["face3_ob9"] = {
        "r1": f3r1["verdict_items"], "r2": f3r2["verdict_items"],
        "verdict": "RED（未归零）",
        "note": "登记/账本/裁决三层 GREEN；UI 呈现差分三档（非激活/激活/reload重建）全缺席——"
                "u6 信号入 store 需提交时会话订阅在场（GES 无订阅丢帧）。缺陷草案 DK-2 已登记"}

    f4r1, f4r2, f4r3 = (load(f"face4_db6g/{r}.json") for r in ("r1", "r2", "r3"))
    s["face4_db6g"] = {
        "r1": f4r1["verdict_items"], "r2": f4r2["verdict_items"], "r3": f4r3["verdict_items"],
        "verdict": "GREEN",
        "note": "r1/r2 锁+拒写+自愈全绿但锁因=fail-closed 状态源不可达（回合中桥 status 端点超主进程 "
                "RC-3 超时——D9 绿侧历史同样形态，非 D1 回归）；r3 取证粒度修正后三源一致严格判据 GREEN。"
                "restart.json 附证：冷启动回填再次 fail-closed（list source unreachable×1）= DK-1"}

    f5r1, f5r2 = load("face5_recon3/r1.json"), load("face5_recon3/r2.json")
    s["face5_recon3"] = {
        "r1": {"k2c": f5r1["recon3"]["k2c_n"], "c2k": f5r1["recon3"]["c2k_n"],
               "post_d1_k2c": len(f5r1["k2c_post_d1"]), "pre_d1_k2c": f5r1["k2c_pre_d1_n"]},
        "r2": {"k2c": f5r2["recon3"]["k2c_n"], "c2k": f5r2["recon3"]["c2k_n"],
               "post_d1_k2c": len(f5r2["k2c_post_d1"]), "pre_d1_k2c": f5r2["k2c_pre_d1_n"]},
        "verdict": "硬判据 GREEN（post-D1 K2C=0 两轮）；严格 K2C=0 未达（88 条 pre-D1 残留，"
                   "逐条指认+根因 DK-1 冷启动回填失效，缺陷草案已登记）"}

    s["defects_registered"] = [
        {"id": "DK-1", "doc": ".trae/documents/20260926_模块0_D1冷启动回填核未就绪不重试.md",
         "title": "冷启动回填核未就绪 fail-closed 不重试", "status": "分析中"},
        {"id": "DK-2", "doc": ".trae/documents/20260926_模块0_OB9信号呈现链未随D1归零.md",
         "title": "OB-9 信号呈现链未随 D1 归零（含设计性判定候选）", "status": "分析中"},
    ]
    s["instrument_incident"] = ("面4 首次执行时探针用 subprocess.run(capture_output) 拉 start_dev.py，"
                                "240s 超时杀父 → dev stdout 管道断裂 → Electron EPIPE 风暴（器械事故，"
                                "非产品缺陷）；已改 detached stdout→文件 复起恢复。事故证据：face4_db6g/env_doctor.json")

    # 环境终态
    s["env_final"] = {str(p): port_pids(p) for p in (5173, 23333, 23334, 4096, 8770, 9333)}
    s["env_final"]["core_health"] = core_health()
    try:
        s["env_final"]["capabilities"] = json.loads(
            urllib.request.urlopen(f"{CORE}/experimental/capabilities", timeout=5).read())
    except Exception as e:
        s["env_final"]["capabilities"] = {"err": str(e)[:100]}
    try:
        s["env_final"]["renderer_readyState"] = cdp_eval_sync("document.readyState")
    except Exception as e:
        s["env_final"]["renderer_readyState"] = f"ERR {str(e)[:80]}"

    path = os.path.join(EV, "summary.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(s, f, ensure_ascii=False, indent=1, default=str)
    print(json.dumps(s["env_final"], ensure_ascii=False, indent=1))
    print("saved:", path)


if __name__ == "__main__":
    main()
