# -*- coding: utf-8 -*-
"""案45 v2 视图导航：进 agents 工作台（#/agents）。"""
import sys
import time

sys.path.insert(0, r"d:\eureka_agent")
from test_reports.f13_b5_lib import cdp_eval_sync

NAV = '(() => { location.hash = "#/agents"; return JSON.stringify({h: location.hash}); })()'
CHECK = ('(() => JSON.stringify({h: location.hash, btn: [...document.querySelectorAll("button")]'
         '.filter(b => (b.title||"").includes("IDE 面板")).length}))()')


def main():
    before = cdp_eval_sync('(() => JSON.stringify({h: location.hash}))()')
    print("before:", before)
    cdp_eval_sync(NAV)
    time.sleep(8)
    after = cdp_eval_sync(CHECK)
    print("after:", after)


if __name__ == "__main__":
    main()
