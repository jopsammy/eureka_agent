# -*- coding: utf-8 -*-
"""案45 v2 搜索预热：rg 冷启动（重启后首轮 >8s）一次性预热，后续探针 8s 窗可用。"""
import json
import sys
import time

sys.path.insert(0, r"d:\eureka_agent")
from test_reports.f13_b5_lib import cdp_eval_sync

WARM = r"""
(async (needle) => {
  const input = document.querySelector('[data-testid="ide-panel-search-input"]');
  if (!input) return JSON.stringify({ok: false, why: 'no_search_input'});
  const setter = Object.getOwnPropertyDescriptor(window.HTMLInputElement.prototype, 'value').set;
  setter.call(input, needle);
  input.dispatchEvent(new Event('input', { bubbles: true }));
  for (let i = 0; i < 50; i++) {  // ≤25s 窗（器械教训⑤：重启后首轮 rg ≥25s）
    await new Promise(r => setTimeout(r, 500));
    const hits = document.querySelectorAll('[data-testid="ide-panel-search-hit"]');
    if (hits.length > 0) return JSON.stringify({ok: true, hits_n: hits.length, waited_ms: i * 500});
  }
  return JSON.stringify({ok: false, why: 'no_hit_25s'});
})"""


def main():
    r = json.loads(cdp_eval_sync(f"({WARM})('B6C45 gate target baseline')"))
    print(json.dumps(r, ensure_ascii=False))


if __name__ == "__main__":
    main()
