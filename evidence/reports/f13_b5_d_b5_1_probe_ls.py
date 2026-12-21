# -*- coding: utf-8 -*-
"""D-B5-1 归因探针2：localStorage key 普查 + persist root 内容定位。"""
import asyncio
import sys

sys.path.insert(0, r"d:\eureka_agent")

from test_reports.f13_b4_lib import cdp_eval  # noqa: E402

PROBE = r"""
(() => {
  const keys = [];
  for (let i = 0; i < localStorage.length; i++) keys.push(localStorage.key(i));
  return JSON.stringify(keys);
})()"""


async def main():
    print(await cdp_eval(PROBE))

asyncio.run(main())
