# -*- coding: utf-8 -*-
"""monaco chunk 加载诊断：网络资源条目 + pending/failed 线索。"""
import sys

sys.path.insert(0, r"d:\eureka_agent")
from test_reports.f13_b5_lib import cdp_eval_sync

PROBE = r"""
(() => {
  const res = performance.getEntriesByType('resource')
    .filter(e => /monaco|editor\.api|editor\.api\.js/i.test(e.name))
    .map(e => ({url: e.name.slice(-90), dur: Math.round(e.duration), size: e.transferSize,
                status: e.responseStatus}));
  return JSON.stringify({monacoResources: res.slice(-6),
    allRecent: performance.getEntriesByType('resource').slice(-4).map(e => e.name.slice(-70))});
})()"""


def main():
    print(cdp_eval_sync(PROBE))


if __name__ == "__main__":
    main()
