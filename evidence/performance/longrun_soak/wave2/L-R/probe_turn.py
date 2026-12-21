# -*- coding: utf-8 -*-
import json
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import drive  # noqa: E402


def main():
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass
    print("before", json.dumps(drive.message_state(), ensure_ascii=False)[:300])
    print("set", drive.set_input("soak turn 1 please acknowledge"))
    time.sleep(0.3)
    print("send", drive.click_send())
    for i in range(12):
        time.sleep(1.0)
        st = drive.message_state()
        print(i, "nodes", st.get("nodes"), "msgLike", st.get("msgLike"),
              "ack", st.get("hasAck"), "bodyLen", st.get("bodyLen"))
        if st.get("hasAck"):
            break
    tail = (drive.message_state() or {}).get("tail", "")
    print("tail", tail[-300:])


if __name__ == "__main__":
    main()
