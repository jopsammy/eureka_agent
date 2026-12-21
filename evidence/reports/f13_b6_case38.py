# -*- coding: utf-8 -*-
"""f13 B6 案38 · ④-1 资源拉入对话（D-B6-2，CS-18/E3）。
链路：IDE 面板树「+」引用 → 输入框 chip（结构）→ UI 发送（chip 拼接 Attached refs）
→ agent 读到正确内容（等值）→ 引用快照与磁盘一致（md5 等值）。
用法：python f13_b6_case38.py r1|r2
证据 → evidence/B6/case38_ref_pull/run{N}.json
"""
import hashlib
import json
import sys
import time

sys.path.insert(0, r"d:\eureka_agent")
from test_reports.f13_b3_lib import is_done, locate_target_session, messages, new_msgs, now_ms, wait_done  # noqa: E402
from test_reports.f13_b5c_lib import u6store  # noqa: E402
from test_reports.f13_b6_lib import panel_snap, save, tree_ref_click, ui_send, uri_path  # noqa: E402

TARGET = r"d:\eureka_agent\STARTUP.md"
PROMPT = "读取上述引用文件的第 1 行，并原样回复该行的全部内容，不要加任何解释、引号或标点修改"


def md5_file(p):
    h = hashlib.md5()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 16), b""):
            h.update(chunk)
    return h.hexdigest()


def first_line(p):
    with open(p, encoding="utf-8") as f:
        for line in f:
            return line.rstrip("\r\n")
    return ""


def main(run):
    rec = {"run": run, "ts": time.strftime("%H:%M:%S"), "target": uri_path(TARGET)}
    rec["disk_md5"] = md5_file(TARGET)
    rec["disk_first_line"] = first_line(TARGET)
    rec["store_before"] = u6store().get("activeSession")

    # ① 树「+」引用点击 → chip
    rec["ref_click"] = tree_ref_click(uri_path(TARGET))
    time.sleep(2)
    snap1 = panel_snap()
    rec["snap_after_ref"] = {k: snap1.get(k) for k in
                             ("chipsBar", "chipCount", "chipLabels", "pendingChips")}
    j1 = {
        "c1_chip_in_input": bool(snap1.get("chipsBar")) and snap1.get("chipCount", 0) >= 1,
        "c1_chip_label_has_filename": any("STARTUP.md" in (l or "") for l in snap1.get("chipLabels") or []),
    }

    # ② UI 发送（chip 链必须走 textarea；OB-8 空闲态）
    t0 = now_ms()
    rec["ui_send"] = ui_send(PROMPT)
    time.sleep(4)
    # Enter 是否被吞：textarea 值应清空 + 核侧出现新 user 消息
    sid = locate_target_session(t0, timeout=60)
    rec["session_id"] = sid
    j_send_ok = bool(sid)
    if not j_send_ok:
        # 重试一次（OB-8 缓解）
        t0 = now_ms()
        rec["ui_send_retry"] = ui_send(PROMPT)
        time.sleep(4)
        sid = locate_target_session(t0, timeout=60)
        rec["session_id"] = sid
        j_send_ok = bool(sid)

    j2 = {"c2_send_reached_core": j_send_ok}
    blob_ref_block = ""
    read_target_hit = False
    reply_hit = False
    if sid:
        msgs, done, _ = wait_done(sid, t0, timeout=300)
        rec["done"] = done
        m0 = new_msgs(messages(sid), t0) if done else new_msgs(msgs, t0)
        user_texts, asst_texts = [], []
        from test_reports.f13_b4_lib import db_parts
        for m in m0:
            role = m["info"].get("role")
            for p in m.get("parts", []):
                if p.get("type") == "text":
                    (user_texts if role == "user" else asst_texts).append(p.get("text") or "")
        blob = "\n".join(user_texts)
        blob_ref_block = blob
        import re
        # mtime 为浮点毫秒（1789892667997.3833）——(\d+) 会假红（r1 归因 2026-09-24）
        m = re.search(r"\[ref:file\]\s+(\S+)\s+\(mtime=([\d.]+),\s*size=(\d+),\s*md5=([0-9a-f]{32})\)", blob)
        rec["ref_block_match"] = m.group(0) if m else None
        j2["c2_ref_block_in_message"] = bool(m)
        if m:
            j2["c2_ref_path_eq"] = m.group(1).replace("\\", "/") == uri_path(TARGET)
            j2["c2_ref_md5_eq_disk"] = m.group(4) == rec["disk_md5"]
        asst_blob = "\n".join(asst_texts)
        rec["assistant_reply_excerpt"] = asst_blob[:300]
        norm = rec["disk_first_line"].strip()
        reply_hit = norm and norm in asst_blob
        # read 工具目标等值（备选判据）
        parts = db_parts(sid, like="STARTUP")
        read_target_hit = any(
            (p.get("tool") in ("read", None)) and "STARTUP.md" in json.dumps(p, ensure_ascii=False)
            for p in parts if p.get("type") == "tool")
        rec["read_tool_target_hit"] = read_target_hit
        j2["c2_reply_has_firstline"] = reply_hit
        j2["c2_read_tool_target_eq"] = read_target_hit

    rec["judgement"] = {
        "c1_chip_structure": all(j1.values()),
        "c1_detail": j1,
        "c2_agent_read_correct": j_send_ok and (reply_hit or read_target_hit),
        "c2_detail": j2,
        "c3_ref_matches_disk": j2.get("c2_ref_md5_eq_disk", False),
    }
    passed = (rec["judgement"]["c1_chip_structure"]
              and rec["judgement"]["c2_agent_read_correct"]
              and rec["judgement"]["c3_ref_matches_disk"])
    rec["verdict"] = "通过" if passed else ("失败" if j_send_ok or not j1["c1_chip_in_input"] else "当前不可判定")
    path = save(f"case38_ref_pull/{run}.json", rec)
    print(json.dumps({"run": run, "verdict": rec["verdict"],
                      "j": rec["judgement"], "session": sid,
                      "ref_block": rec.get("ref_block_match"),
                      "reply_excerpt": rec.get("assistant_reply_excerpt", "")[:160]}, ensure_ascii=False, indent=1))
    print("saved:", path)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "r1")
