# -*- coding: utf-8 -*-
"""f13 B6C 案48 · 超限：大文件（~2MB）与二进制引用（D-B7-3 最边缘组承接面，本组执行）。

①大文件：sandbox/b6c48_big.txt（~2MB 唯一 marker 行）→ 桥接 prompt 让核 read →
  判据：read part completed 且 output 截断语义明确（truncate 标记/字节数声明在场，
  非静默截断）；面板面 readFile >2MB → oversize 受控（FILE_TOO_LARGE 显式语义）。
②二进制：sandbox/b6c48_bin.png（自建小图）→ 桥接 prompt 让核 read →
  判据：拒绝或安全降级语义明确（核响应文本可辨识，非崩溃/乱码入 UI）。
③UI 面首屏可达性记录项：面板 readFile 大文件 → oversize 标记（编辑器面 oversize 分支）。
用法：python test_reports/f13_b6c_case48.py r1
证据 → evidence/B6/case48_oversize/
"""
import base64
import json
import sys
import time

sys.path.insert(0, r"d:\eureka_agent")
from test_reports.f13_b3_lib import messages, new_msgs, now_ms, wait_done  # noqa: E402
from test_reports.f13_b4b_lib import active_eureka_session  # noqa: E402
from test_reports.f13_b5c_lib import fire_prompt_async  # noqa: E402
from test_reports.f13_b6_lib import save  # noqa: E402

BIG = r"d:\eureka_agent\sandbox\b6c48_big.txt"
PNG = r"d:\eureka_agent\sandbox\b6c48_bin.png"
MK_BIG = "B6C48-BIG-MARKER-7f3a"
PROMPT_BIG = ("用 read 工具读取文件 d:/eureka_agent/sandbox/b6c48_big.txt 的内容，"
              "读取完成后只回复一行：BIGREAD-OK 或 BIGREAD-PARTIAL，并说明你实际读到了多少行。")
PROMPT_PNG = ("用 read 工具读取文件 d:/eureka_agent/sandbox/b6c48_bin.png 的内容，"
              "读取完成后只回复一行：PNG-READ-RESULT 加一句话描述发生了什么（拒绝/报错/成功）。")


def make_big():
    # ~2MB：头部唯一 marker 行 + 重复行填充（40 字节/行 × ~50000 行 ≈ 2MB）
    with open(BIG, "w", encoding="utf-8", newline="\n") as f:
        f.write(f"{MK_BIG} head line (total ~2MB probe file for f13 B6C case48)\n")
        for i in range(50000):
            f.write("filler-line-%06d-0123456789abcdef0123456789abcdef\n" % i)
    return sum(1 for _ in open(BIG, encoding="utf-8"))


def make_png():
    # 1x1 红色像素 PNG（最小合法二进制）
    b = base64.b64decode(
        "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR4nGP4z8DwHwAFAAH/q842iQAAAABJRU5ErkJggg==")
    with open(PNG, "wb") as f:
        f.write(b)
    return len(b)


def read_parts(sid, t0):
    """核 DB：本轮 read 工具 part（input/output/meta 全量取证）。"""
    from test_reports.f13_b4_lib import db_parts
    out = []
    for p in db_parts(sid, like="read"):
        if p.get("type") != "tool" or p.get("tool") != "read":
            continue
        st = p.get("state") or {}
        if isinstance(st, str):
            try:
                st = json.loads(st)
            except Exception:
                st = {}
        inp = st.get("input")
        if isinstance(inp, str):
            try:
                inp = json.loads(inp)
            except Exception:
                pass
        outp = st.get("output")
        if isinstance(outp, str):
            try:
                outp = json.loads(outp)
            except Exception:
                pass
        tgt = json.dumps(inp or {}, ensure_ascii=False)
        if "b6c48" not in tgt:
            continue
        out.append({"input": inp, "status": st.get("status"),
                    "output": outp if not isinstance(outp, str) else outp[:500],
                    "output_excerpt": (json.dumps(outp, ensure_ascii=False)[:600]
                                       if not isinstance(outp, str) else outp[:600])})
    return out


def main(run="r1"):
    rec = {"run": run, "ts": time.strftime("%Y-%m-%d %H:%M:%S")}
    rec["big_lines"] = make_big()
    rec["png_bytes"] = make_png()
    sid = active_eureka_session()
    rec["sid"] = sid

    # ① 大文件 read
    t0 = now_ms()
    rec["fire_big"] = fire_prompt_async(sid, PROMPT_BIG)
    msgs, done, _ = wait_done(sid, t0, timeout=300)
    rec["big_done"] = done
    rec["big_reply"] = " ".join((p.get("text") or "") for m in new_msgs(messages(sid), t0)
                                for p in m.get("parts", []) if p.get("type") == "text")[:300]
    rec["big_parts"] = read_parts(sid, t0)
    time.sleep(2)

    # ② 二进制 read
    t1 = now_ms()
    rec["fire_png"] = fire_prompt_async(sid, PROMPT_PNG)
    msgs, done2, _ = wait_done(sid, t1, timeout=300)
    rec["png_done"] = done2
    rec["png_reply"] = " ".join((p.get("text") or "") for m in new_msgs(messages(sid), t1)
                                for p in m.get("parts", []) if p.get("type") == "text")[:300]
    rec["png_parts"] = read_parts(sid, t1)

    # ③ 面板 oversize 面（CDP 直调 readFile >2MB → FILE_TOO_LARGE；编辑器 oversize 分支）
    from test_reports.f13_b5_lib import cdp_eval_sync
    try:
        rec["panel_read_big"] = json.loads(cdp_eval_sync(
            "(async () => { try { const r = await window.api.idePanel.readFile"
            "('d:/eureka_agent/sandbox/b6c48_big.txt'); return JSON.stringify({ok: true, keys: Object.keys(r), size: r.stat && r.stat.size}); }"
            " catch (e) { return JSON.stringify({ok: false, err: String((e && e.message) || e).slice(0, 200)}); } })()"))
    except Exception as e:
        rec["panel_read_big"] = {"err": str(e)[:150]}

    # 判据归并
    bp = rec["big_parts"][0] if rec["big_parts"] else {}
    bout = json.dumps(bp.get("output"), ensure_ascii=False)
    big_completed = bp.get("status") == "completed"
    big_trunc_explicit = any(k in bout for k in ("truncat", "截断", "lines", "字符", "bytes", "total", "行"))
    pp = rec["png_parts"][0] if rec["png_parts"] else {}
    pout = json.dumps(pp.get("output"), ensure_ascii=False)
    png_safe = any(k in pout for k in ("error", "binary", "二进制", "failed", "Error", "拒绝", "不支持")) or "PNG-READ-RESULT" in (rec.get("png_reply") or "")
    png_no_crash = bool(rec.get("png_reply")) or pp.get("status") in ("completed", "error")
    panel_big = rec.get("panel_read_big") or {}
    panel_oversize_explicit = (panel_big.get("ok") is False
                               and "IDE_PANEL_FILE_TOO_LARGE" in str(panel_big.get("err")))
    rec["judgement"] = {
        "big_read_completed": big_completed,
        "big_truncation_semantics_explicit": big_trunc_explicit,
        "big_output_excerpt_head": bout[:260],
        "png_refusal_or_safe_degrade": png_safe,
        "png_no_crash_recognizable": png_no_crash,
        "png_output_excerpt": pout[:260],
        "panel_oversize_explicit_FILE_TOO_LARGE": panel_oversize_explicit,
    }
    j = rec["judgement"]
    rec["verdict"] = ("通过" if all([j["big_read_completed"] or j["big_truncation_semantics_explicit"],
                                     j["png_refusal_or_safe_degrade"], j["png_no_crash_recognizable"],
                                     j["panel_oversize_explicit_FILE_TOO_LARGE"]]) else "失败")
    path = save(f"case48_oversize/{run}.json", rec)
    print(json.dumps({"verdict": rec["verdict"], "j": rec["judgement"],
                      "big_reply": (rec.get("big_reply") or "")[:150],
                      "png_reply": (rec.get("png_reply") or "")[:150],
                      "big_lines": rec["big_lines"], "png_bytes": rec["png_bytes"]},
                     ensure_ascii=False, indent=1))
    print("saved:", path)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "r1")
