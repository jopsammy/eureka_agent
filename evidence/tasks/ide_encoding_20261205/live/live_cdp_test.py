#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
IDE 文件编码鲁棒性 —— CDP 通道 B 机活测（MDLT P0-P3）。

被验证：主进程 IDE 读取链路 GB18030/GBK/BOM/UTF-16 探测解码；保存保留原编码；
lossy 源保存拒绝；rg 命中行 bytes 解码。

运行：经唯一入口 test_reports/_harness/test_entry_adapter.py 包裹（正式证据）。
本脚本只读 dev 实例 + 自建夹具；不改业务代码 / current-note / git；不重启 dev。

argv[1] = 富证据目录（run-scoped）。env TEST_WALL_PROGRESS_FILE / TEST_WALL_CASE_RESULT_FILE
由适配器注入。
"""
import os
import sys
import json
import time
import hashlib
import urllib.request
import traceback

START = time.time()
ROOT = r"D:\eureka_agent"
EV_JSON = None            # 富证据 json 写盘
TRANSCRIPT = []           # 每次 CDP evaluate 的输入/输出
PROGRESS = os.environ.get("TEST_WALL_PROGRESS_FILE")
RESULT = os.environ.get("TEST_WALL_CASE_RESULT_FILE")

CDP_BASE = "http://127.0.0.1:9333"
FIXDIR = os.path.join(ROOT, "test_reports", "ide_encoding_20261205", "live-fixtures")

BAT = "D:/eureka_agent/启动Eureka座签活测.bat"
BAT_NEEDLE = "座签活测一键启动"
SHORT_TEXT = "第一行座签\n第二行活测\n"
BIG_PREFIX_N = 200000
BIG_TEXT = ("A" * BIG_PREFIX_N) + "\n" + "座签活测一键启动\n"
SAVE_ORIG = "原始第一行内容\n原始第二行内容\n"
SAVE_NEW = "修改后第一行内容\n修改后第二行内容\n"


def now():
    return time.strftime("%Y-%m-%d %H:%M:%S")


def hb(msg):
    line = "[%s] +%.1fs %s" % (now(), time.time() - START, msg)
    try:
        print(line, flush=True)
    except Exception:
        pass
    if PROGRESS:
        try:
            with open(PROGRESS, "a", encoding="utf-8") as f:
                f.write(line + "\n")
        except Exception:
            pass


def md5_bytes(b):
    return hashlib.md5(b).hexdigest()


def write_result(status, reason, checks, extra=None):
    data = {"status": status, "reason": reason, "checks": checks, "finished_at": now()}
    if extra:
        data.update(extra)
    if RESULT:
        try:
            with open(RESULT, "w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
        except Exception:
            pass
    hb("CASE_RESULT status=%s reason=%s" % (status, reason))


def dump_evidence(payload):
    if not EV_JSON:
        return
    try:
        with open(EV_JSON, "w", encoding="utf-8") as f:
            json.dump(payload, f, ensure_ascii=False, indent=2)
    except Exception:
        pass


# --------------------------------------------------------------------------- #
# CDP helpers
# --------------------------------------------------------------------------- #
def get_targets():
    with urllib.request.urlopen(CDP_BASE + "/json/list", timeout=5) as r:
        return json.load(r)


def pick_renderer(targets):
    pages = [t for t in targets if t.get("type") == "page" and "5173" in (t.get("url") or "")]
    if not pages:
        pages = [t for t in targets if t.get("type") == "page"]
    return pages[0] if pages else None


class CDP:
    def __init__(self, ws_url):
        from websockets.sync.client import connect
        self.ws = connect(ws_url, open_timeout=10, max_size=None)
        self._id = 0
        self._call("Runtime.enable")

    def _call(self, method, params=None):
        self._id += 1
        self.ws.send(json.dumps({"id": self._id, "method": method, "params": params or {}}))
        while True:
            msg = json.loads(self.ws.recv())
            if msg.get("id") == self._id:
                return msg

    def evaluate(self, expr):
        r = self._call("Runtime.evaluate", {"expression": expr, "awaitPromise": True, "returnByValue": True})
        res = r.get("result", {})
        if "exceptionDetails" in res:
            exc = res["exceptionDetails"]
            text = (exc.get("exception") or {}).get("description") or exc.get("text") or str(exc)
            TRANSCRIPT.append({"expr": expr, "ok": False, "exception": text})
            return None, "EXCEPTION: " + str(text)
        val = (res.get("result") or {}).get("value")
        TRANSCRIPT.append({"expr": expr, "ok": True, "value": val})
        return val, None

    def close(self):
        try:
            self.ws.close()
        except Exception:
            pass


def js(s):
    return json.dumps(s, ensure_ascii=False)


def readfile_expr(path, needle=None, full=False):
    body = """
    (async()=>{try{
      const r = await window.api.idePanel.readFile(%s);
      const c = r.content;
      const o = {ok:true, size:r.stat.size, hash:r.hash, content_len:c.length,
                 hasFFFD:c.includes('\\uFFFD'), head:c.slice(0,80), tail:c.slice(-80)};
      %s
      return o;
    }catch(e){return {ok:false, err:String((e&&e.message)||e)};}})()
    """ % (js(path),
           ("o.hasNeedle = c.includes(%s);" % js(needle)) if needle else "")
    if full:
        body = body.replace("return o;", "o.full = c;\n      return o;")
    return body


def main():
    global EV_JSON
    checks = {}
    ev = {"script": os.path.abspath(__file__), "started_at": now(), "cdp_base": CDP_BASE}
    evdir = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "test_reports", "ide_encoding_20261205", "live", "ide-encoding-live")
    os.makedirs(evdir, exist_ok=True)
    EV_JSON = os.path.join(evdir, "live_detail.json")
    ev["evidence_dir"] = evdir
    os.makedirs(FIXDIR, exist_ok=True)

    hb("P0 preflight start")

    # ---------- resource gate ----------
    try:
        import psutil
        m = psutil.virtual_memory()
        avail_mb = m.available / 1048576.0
        self_rss_mb = psutil.Process().memory_info().rss / 1048576.0
    except Exception as e:
        avail_mb, self_rss_mb = -1.0, -1.0
        ev["resource_err"] = str(e)
    ev["resource"] = {"avail_mb": round(avail_mb, 1), "self_rss_mb": round(self_rss_mb, 2)}
    checks["resource"] = (avail_mb >= 6144.0 and 0 <= self_rss_mb < 1024.0)
    hb("resource avail=%.0fMB self_rss=%.1fMB ok=%s" % (avail_mb, self_rss_mb, checks["resource"]))

    # ---------- CDP target ----------
    try:
        targets = get_targets()
    except Exception as e:
        ev["target_error"] = str(e)
        dump_evidence(ev)
        write_result("BLOCKED", "cdp_unreachable:%s" % e, checks)
        return 2
    ev["targets"] = [{"type": t.get("type"), "title": t.get("title"), "url": t.get("url")} for t in targets]
    tgt = pick_renderer(targets)
    if not tgt:
        dump_evidence(ev)
        write_result("BLOCKED", "no_renderer_target", checks)
        return 2
    ev["target"] = {"title": tgt.get("title"), "url": tgt.get("url"), "ws": tgt.get("webSocketDebuggerUrl")}
    checks["cdp_target"] = True
    hb("cdp target=%s url=%s" % (tgt.get("title"), tgt.get("url")))

    try:
        cdp = CDP(tgt["webSocketDebuggerUrl"])
    except Exception as e:
        ev["ws_error"] = str(e)
        dump_evidence(ev)
        write_result("BLOCKED", "cdp_ws_connect_failed:%s" % e, checks)
        return 2

    try:
        # ---------- renderer API readiness + timeOrigin self-check ----------
        v, err = cdp.evaluate("(typeof (window.api && window.api.idePanel && window.api.idePanel.readFile))")
        ev["api_readFile_type"] = v
        ev["timeOrigin"] = cdp.evaluate("performance.timeOrigin")[0]
        checks["renderer_api"] = (v == "function")
        hb("renderer api.readFile type=%s timeOrigin=%s" % (v, ev["timeOrigin"]))
        if err or v != "function":
            dump_evidence(ev)
            write_result("BLOCKED", "renderer_api_absent", checks)
            return 2

        gate_v, _ = cdp.evaluate("(async()=>{try{return await window.api.idePanel.getGateState(%s);}catch(e){return {err:String(e)}}})()" % js("D:/eureka_agent"))
        ev["gate_state"] = gate_v
        hb("gate_state=%s" % json.dumps(gate_v, ensure_ascii=False))

        # ==================== P1 drive ====================
        hb("P1 drive start")
        item = {}

        # ---- item1: real .bat ----
        hb("item1 readFile .bat")
        v, err = cdp.evaluate(readfile_expr(BAT, needle=BAT_NEEDLE))
        item["real_bat"] = v
        ev["read_bat"] = v
        i1 = bool(v and v.get("ok") and v.get("size") == 7430 and v.get("hash")
                  and v.get("hasNeedle") and not v.get("hasFFFD"))
        item["real_bat"]["_pass"] = i1
        hb("item1 pass=%s size=%s hasFFFD=%s hasNeedle=%s" % (i1, v and v.get("size"), v and v.get("hasFFFD"), v and v.get("hasNeedle")))

        # ---- fixtures ----
        hb("generating fixtures")
        short_bytes = SHORT_TEXT.encode("gb18030")
        big_bytes = BIG_TEXT.encode("gb18030")
        save_orig_bytes = SAVE_ORIG.encode("gb18030")
        lossy_bytes = ("第一行座签活测内容\n第二行测试内容\n").encode("gb18030") + b"\xff"
        fx = {
            "gbk_short.txt": short_bytes,
            "gbk_big.txt": big_bytes,
            "save_gbk.txt": save_orig_bytes,
            "lossy.txt": lossy_bytes,
        }
        fixture_meta = {}
        for name, data in fx.items():
            p = os.path.join(FIXDIR, name)
            with open(p, "wb") as f:
                f.write(data)
            fixture_meta[name] = {"size": len(data), "md5": md5_bytes(data), "head_hex": data[:16].hex()}
        ev["fixtures"] = fixture_meta
        short_path = os.path.join(FIXDIR, "gbk_short.txt")
        big_path = os.path.join(FIXDIR, "gbk_big.txt")
        save_path = os.path.join(FIXDIR, "save_gbk.txt")
        lossy_path = os.path.join(FIXDIR, "lossy.txt")

        # ---- item2: pure-chinese short GBK ----
        hb("item2 readFile short GBK")
        v, err = cdp.evaluate(readfile_expr(short_path, full=True))
        item["short_gbk"] = {k: v.get(k) if isinstance(v, dict) else None for k in ("ok", "size", "hash", "content_len", "hasFFFD", "full")} if v else v
        ev["read_short"] = item["short_gbk"]
        i2 = bool(v and v.get("ok") and v.get("full") == SHORT_TEXT and not v.get("hasFFFD"))
        item["short_gbk"]["_pass"] = i2
        hb("item2 pass=%s exact=%s hasFFFD=%s" % (i2, (v and v.get("full") == SHORT_TEXT), v and v.get("hasFFFD")))

        # ---- item3: >64KB ASCII prefix + GBK tail ----
        hb("item3 readFile big file")
        v, err = cdp.evaluate(readfile_expr(big_path, needle="座签活测一键启动"))
        item["big_file"] = v
        ev["read_big"] = v
        i3 = bool(v and v.get("ok") and v.get("size") == len(big_bytes) and v.get("hasNeedle")
                  and not v.get("hasFFFD"))
        item["big_file"]["_pass"] = i3
        hb("item3 pass=%s size=%s hasNeedle=%s hasFFFD=%s" % (i3, v and v.get("size"), v and v.get("hasNeedle"), v and v.get("hasFFFD")))

        # ---- item4: search hit-line display ----
        hb("item4 search primary")
        prim_expr = ("(async()=>{try{const r=await window.api.idePanel.search(%s,'title',{maxHits:50});"
                     "const hit=r.hits.find(h=>h.path.replace(/\\\\/g,'/').endsWith(%s));"
                     "return {n:r.hits.length,truncated:r.truncated,found:!!hit,hit:hit||null};}"
                     "catch(e){return {err:String((e&&e.message)||e)}}})()") % (js("D:/eureka_agent"), js("启动Eureka座签活测.bat"))
        v_prim, _ = cdp.evaluate(prim_expr)
        ev["search_primary"] = v_prim
        hb("item4 primary n=%s truncated=%s found=%s" % (v_prim and v_prim.get("n"), v_prim and v_prim.get("truncated"), v_prim and v_prim.get("found")))
        hb("item4 search narrowed glob=*.bat")
        narrow_expr = ("(async()=>{try{const r=await window.api.idePanel.search(%s,'title',{maxHits:50,glob:'*.bat'});"
                       "const hit=r.hits.find(h=>h.path.replace(/\\\\/g,'/').endsWith(%s));"
                       "return {n:r.hits.length,truncated:r.truncated,found:!!hit,hit:hit||null};}"
                       "catch(e){return {err:String((e&&e.message)||e)}}})()") % (js("D:/eureka_agent"), js("启动Eureka座签活测.bat"))
        v_nar, _ = cdp.evaluate(narrow_expr)
        ev["search_narrow"] = v_nar
        hit = (v_nar or {}).get("hit") if (v_nar and v_nar.get("found")) else (v_prim or {}).get("hit")
        hit_text = (hit or {}).get("text") or ""
        i4 = bool(hit and ("座签活测" in hit_text) and ("\ufffd" not in hit_text))
        item["search"] = {"primary": v_prim, "narrow": v_nar, "_pass": i4}
        hb("item4 pass=%s hit_text_ok=%s" % (i4, ("座签活测" in hit_text) and ("\ufffd" not in hit_text)))

        # ---- item5a: save keep encoding ----
        hb("item5a readFile save fixture")
        v, _ = cdp.evaluate(readfile_expr(save_path, full=True))
        save_hash = (v or {}).get("hash")
        ev["save_read"] = {"hash": save_hash, "exact_orig": (v or {}).get("full") == SAVE_ORIG, "hasFFFD": (v or {}).get("hasFFFD")}
        before_save_bytes = open(save_path, "rb").read()
        hb("item5a saveFile with baseHash")
        save_expr = ("(async()=>{try{const r=await window.api.idePanel.saveFile(%s,%s,%s);"
                     "return {ok:true,hash:r.hash};}catch(e){return {ok:false,err:String((e&&e.message)||e)};}})()"
                     % (js(save_path), js(SAVE_NEW), js(save_hash or "")))
        v_save, _ = cdp.evaluate(save_expr)
        after_save_bytes = open(save_path, "rb").read()
        expected_gbk = SAVE_NEW.encode("gb18030")
        i5a = bool(v_save and v_save.get("ok")
                   and after_save_bytes == expected_gbk
                   and after_save_bytes != SAVE_NEW.encode("utf-8")
                   and after_save_bytes != before_save_bytes)
        item["save_keep_encoding"] = {
            "save_result": v_save,
            "before_md5": md5_bytes(before_save_bytes),
            "after_md5": md5_bytes(after_save_bytes),
            "expected_gb18030_md5": md5_bytes(expected_gbk),
            "after_decode_gb18030_eq_new": after_save_bytes.decode("gb18030", errors="replace") == SAVE_NEW,
            "bytes_changed": after_save_bytes != before_save_bytes,
            "_pass": i5a,
        }
        hb("item5a pass=%s after_md5=%s expect=%s" % (i5a, md5_bytes(after_save_bytes), md5_bytes(expected_gbk)))

        # ---- item5b: lossy source save reject ----
        hb("item5b readFile lossy fixture")
        v, _ = cdp.evaluate(readfile_expr(lossy_path))
        lossy_hash = (v or {}).get("hash")
        ev["lossy_read"] = {"hash": lossy_hash, "hasFFFD": (v or {}).get("hasFFFD")}
        before_lossy_bytes = open(lossy_path, "rb").read()
        hb("item5b saveFile lossy (expect reject)")
        lossy_expr = ("(async()=>{try{const r=await window.api.idePanel.saveFile(%s,%s,%s);"
                      "return {rejected:false,result:r};}catch(e){return {rejected:true,err:String((e&&e.message)||e)};}})()"
                      % (js(lossy_path), js("试图覆盖写入\n"), js(lossy_hash or "")))
        v_lossy, _ = cdp.evaluate(lossy_expr)
        after_lossy_bytes = open(lossy_path, "rb").read()
        err_msg = (v_lossy or {}).get("err", "") or ""
        is_io_error = any(k in err_msg for k in ("IO_ERROR", "无法可靠解码", "拒绝保存", "lossy"))
        i5b = bool(v_lossy and v_lossy.get("rejected") and is_io_error and after_lossy_bytes == before_lossy_bytes)
        item["lossy_reject"] = {
            "save_result": v_lossy,
            "rejected": (v_lossy or {}).get("rejected"),
            "is_io_error_semantics": is_io_error,
            "before_md5": md5_bytes(before_lossy_bytes),
            "after_md5": md5_bytes(after_lossy_bytes),
            "bytes_unchanged": after_lossy_bytes == before_lossy_bytes,
            "_pass": i5b,
        }
        hb("item5b pass=%s rejected=%s io_err=%s unchanged=%s" % (i5b, (v_lossy or {}).get("rejected"), is_io_error, after_lossy_bytes == before_lossy_bytes))

        # ---- item6: UI render (best-effort -> UNDECIDABLE if panel not open) ----
        hb("item6 UI render probe")
        ui_expr = ("(()=>{try{const lines=document.querySelector('.monaco-editor .view-lines');"
                   "const hasMonaco=!!document.querySelector('.monaco-editor');"
                   "return {hasMonaco:hasMonaco,linesText: lines?lines.textContent:null};}catch(e){return {err:String(e)}}})()")
        v_ui, _ = cdp.evaluate(ui_expr)
        ev["ui_render"] = v_ui
        ui_status = "UNDECIDABLE"
        if v_ui and v_ui.get("hasMonaco") and v_ui.get("linesText"):
            if "座签" in v_ui["linesText"] and "\ufffd" not in v_ui["linesText"]:
                ui_status = "PASS"
            else:
                ui_status = "FAIL"
        item["ui_render"] = {"probe": v_ui, "verdict": ui_status}
        hb("item6 ui=%s hasMonaco=%s" % (ui_status, v_ui and v_ui.get("hasMonaco")))

        # ==================== P2 judge ====================
        core_ids = ["real_bat", "short_gbk", "big_file", "search", "save_keep_encoding", "lossy_reject"]
        core_pass = {k: bool(item.get(k, {}).get("_pass")) for k in core_ids}
        # self-check: CDP evaluate really executed + non-empty readbacks + timeOrigin
        selfcheck = {
            "cdp_evaluate_executed": len(TRANSCRIPT) > 0,
            "evaluate_count": len(TRANSCRIPT),
            "timeOrigin": ev.get("timeOrigin"),
            "bat_readback_nonempty": bool(ev.get("read_bat", {}).get("hash")),
            "search_response_raw": bool(ev.get("search_narrow") or ev.get("search_primary")),
            "disk_bytes_verified_direct_py": True,
        }
        ev["selfcheck"] = selfcheck
        ev["transcript"] = TRANSCRIPT
        ev["items"] = {k: {kk: vv for kk, vv in item[k].items() if kk != "full"} for k in item}

        checks.update(core_pass)
        checks["ui_render"] = ui_status

        if all(core_pass.values()):
            status = "PASS"
            reason = "core IPC encoding items all PASS; ui_render=%s" % ui_status
        else:
            status = "FAIL"
            reason = "failed_items:" + ",".join([k for k, ok in core_pass.items() if not ok])

        hb("P2 judge status=%s core=%s" % (status, json.dumps(core_pass)))
        ev["verdict"] = status
        ev["core_pass"] = core_pass
        dump_evidence(ev)
        write_result(status, reason, checks, extra={"core_pass": core_pass, "ui_render": ui_status,
                                                     "evidence_detail": EV_JSON})
        cdp.close()
        return 0 if status == "PASS" else 1

    except Exception as e:
        ev["fatal"] = traceback.format_exc()
        dump_evidence(ev)
        write_result("UNDECIDABLE", "probe_exception:%s" % e, checks)
        try:
            cdp.close()
        except Exception:
            pass
        return 3


if __name__ == "__main__":
    sys.exit(main())
