"""链3：真值库现场独立核对（只读 mode=ro）。打印实际 SQL 与结果摘录。"""
from __future__ import annotations

import json
import os
import sqlite3
from datetime import datetime, timedelta, timezone

BASE = os.path.dirname(os.path.abspath(__file__))
DB = r"D:\eureka_agent\modules\模块i_EurekaProkaryon\data\truth_eureka.db"
SID_FAIL = "ses_5k3arfba3ujii2sir75nvzax"
SID_OK = "ses_fxrzxhimry5rx47kgtihbmc2"
OUT = os.path.join(BASE, "chain3_sql.txt")
lines = []


def out(s=""):
    lines.append(str(s))


def ts(ms):
    if ms is None:
        return "None"
    return datetime.fromtimestamp(int(ms) / 1000.0, tz=timezone(timedelta(hours=8))
                                  ).strftime("%Y-%m-%d %H:%M:%S.%f")[:-3]


def show(con, sql, params=()):
    out("SQL> " + " ".join(sql.split()))
    out("PARAMS> " + repr(tuple(params)))
    rows = [dict(r) for r in con.execute(sql, params)]
    out("ROWS(%d)>" % len(rows))
    for r in rows:
        out(json.dumps(r, ensure_ascii=False))
    out("")
    return rows


def main() -> int:
    con = sqlite3.connect("file:" + DB.replace("\\", "/") + "?mode=ro", uri=True)
    con.row_factory = sqlite3.Row
    try:
        out("DB> %s (mode=ro)" % DB)
        out("")
        out("### 1) rm_session")
        show(con, "SELECT * FROM rm_session WHERE session_id IN (?,?)", (SID_FAIL, SID_OK))

        out("### 2) 事故会话事件全序列（seq,type,appended_at_ms）")
        show(con, "SELECT seq, type, appended_at_ms, event_id FROM event "
                  "WHERE aggregate_id=? ORDER BY seq", (SID_FAIL,))

        out("### 3) 第二次调用窗口内是否存在任何 part/reasoning/delta（应为 0）")
        rows = show(con, "SELECT seq, type, appended_at_ms FROM event "
                         "WHERE aggregate_id=? AND seq>18 AND seq<19 ORDER BY seq",
                    (SID_FAIL,))
        show(con, "SELECT COUNT(*) AS part_events_after_last_tool "
                  "FROM event WHERE aggregate_id=? AND seq>18 AND (type LIKE 'part.%' "
                  "OR type='message.assistant')", (SID_FAIL,))
        rows = con.execute("SELECT seq,type,appended_at_ms FROM event WHERE aggregate_id=? "
                           "AND seq>18 AND (type LIKE 'part.%' OR type='message.assistant')",
                           (SID_FAIL,)).fetchall()
        last_tool_ts = con.execute(
            "SELECT appended_at_ms FROM event WHERE aggregate_id=? AND seq=18",
            (SID_FAIL,)).fetchone()[0]
        terminal = con.execute(
            "SELECT appended_at_ms, data FROM event WHERE aggregate_id=? AND type='session.terminal'",
            (SID_FAIL,)).fetchone()
        tdata = json.loads(terminal["data"])
        out("MEASURE> 最后一个 tool.result t=%s" % ts(last_tool_ts))
        out("MEASURE> session.terminal     t=%s" % ts(terminal["appended_at_ms"]))
        out("MEASURE> 两者差 = %d ms" % (int(terminal["appended_at_ms"]) - int(last_tool_ts)))
        out("MEASURE> terminal.cause=%r error_code=%r error_details=%s" % (
            tdata.get("cause"), tdata.get("error_code"),
            json.dumps(tdata.get("error_details"), ensure_ascii=False)))
        out("")

        out("### 4) 同窗口另一会话（first-prompt handshake）模型调用成功记录")
        show(con, "SELECT seq, type, appended_at_ms, data FROM event "
                  "WHERE aggregate_id=? AND type='message.assistant' ORDER BY seq", (SID_OK,))
        out("### 4b) 该会话在事故窗口 [25.550s, 46.624s] 内的 part/message 活动")
        show(con, "SELECT seq, type, appended_at_ms FROM event WHERE aggregate_id=? "
                  "AND appended_at_ms BETWEEN ? AND ? AND (type LIKE 'part.%' "
                  "OR type='message.assistant') ORDER BY seq",
             (SID_OK, last_tool_ts, terminal["appended_at_ms"]))
        out("### 4c) 该会话终态")
        show(con, "SELECT * FROM rm_terminal WHERE session_id=?", (SID_OK,))

        out("### 5) 失败会话 parts / messages（应只有第 1 次调用的 reasoning 与 tool_call/result）")
        show(con, "SELECT part_id, message_id, seq, type FROM rm_part "
                  "WHERE session_id=? ORDER BY seq", (SID_FAIL,))
        show(con, "SELECT message_id, role, seq, created_at_ms FROM rm_message "
                  "WHERE session_id=? ORDER BY seq", (SID_FAIL,))
    finally:
        con.close()

    with open(OUT, "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines))
    print("[ok] wrote", OUT, "lines", len(lines))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
