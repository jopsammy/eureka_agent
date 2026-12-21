# -*- coding: utf-8 -*-
"""useMermaid.ts 编译产物 import URL 提取。"""
import asyncio
import json
import os
import sys

sys.stdout.reconfigure(encoding="utf-8")
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(HERE)), "f16_live", "pw_probe"))
from pw_lib import ev, pw_connect  # noqa: E402

JS = r"""(async () => {
  const r = await fetch('/src/hooks/useMermaid.ts');
  const txt = await r.text();
  const imports = (txt.match(/import\([^)]{1,160}\)/g) || []).slice(0, 6);
  const mermaidRefs = (txt.match(/["'][^"']*mermaid[^"']*["']/g) || []).slice(0, 10);
  return {status: r.status, len: txt.length, imports, mermaidRefs,
          snippet: txt.slice(Math.max(0, txt.search(/mermaidLoadPromise = /) - 50),
                             txt.search(/mermaidLoadPromise = /) + 400)};
})()"""


async def main():
    async with pw_connect() as w:
        out = await ev(w.page, JS, timeout_ms=20000)
        print(json.dumps(out, ensure_ascii=False, indent=1))


asyncio.run(main())
