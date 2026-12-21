# -*- coding: utf-8 -*-
"""f13 B6 案39 · ④-2 行选中拉入（D-B6-2，CS-18/E4）——证据固化。
实机结论：交互不可达（依赖缺陷 B：IdeEditorPane 编辑器面不挂载）。
- Monaco 零渲染 → 无选区事件 → QuoteButton（selection 非空才渲染，IdeEditorPane:211）缺席
  → 「引用选中行」交互面不存在。
- L1 资产（模块8 refChip.test.ts：buildLineRef/fnv1a32/行范围原子提取）已钉数据层——
  K5 活测只补实机面，实机面 = 失败（依赖缺陷）。
证据 → evidence/B6/case39_line_ref/verdict_evidence.json
"""
import json
import sys

sys.path.insert(0, r"d:\eureka_agent")
from test_reports.f13_b5_lib import cdp_eval_sync  # noqa: E402
from test_reports.f13_b6_lib import save  # noqa: E402


def main():
    rec = {"ts": __import__("time").strftime("%H:%M:%S")}
    try:
        rec["dom"] = json.loads(cdp_eval_sync(r"""
(() => {
  const body = document.querySelector('[data-testid="ide-panel-editor-body"]');
  const toolbar = document.querySelector('[data-testid="ide-panel-editor-toolbar"]');
  return JSON.stringify({
    editorBodyHtmlLen: body ? body.innerHTML.length : -1,
    monacoChildren: body ? body.querySelectorAll('.monaco-editor').length : 0,
    toolbarPath: toolbar ? toolbar.getAttribute('data-path') : null,
    quoteBtn: !!document.querySelector('[data-testid="ide-panel-quote-selection"]'),
    monacoEnv: typeof self.MonacoEnvironment,
    editorEmpty: !!document.querySelector('[data-testid="ide-panel-editor-empty"]')
  });
})()"""))
    except Exception as e:
        rec["dom"] = {"err": str(e)[:150]}
    rec["root_cause_source"] = {
        "file": "modules/模块8_IDE协同面/src/IdeEditorPane.tsx",
        "lines": "225-231（EditorBody 条件渲染 file && !oversize，file=null 首挂渲染 EditorEmpty）"
                 "+ 64-67（effect deps=[] 内 containerRef.current null 早退，不重跑）",
        "known_pattern_warning": "IdeTerminal.tsx:106-108 注释警示同款「分支替换断裂」——Terminal 恒定容器已防范，EditorPane 未防范",
        "monacoEnv_evidence": "MonacoEnvironment=object（loadMonaco 已成功执行）而编辑器 DOM 恒空 = create 因 containerRef null 早退",
    }
    rec["l1_asset_pointer"] = "模块8 src/__tests__/refChip.test.ts（E3/E4 fnv1a32 快照键/行范围原子提取/批量上限）"
    rec["verdict"] = "失败（依赖缺陷 B：编辑器面不挂载，选区交互不可达；数据层 L1 已绿不在本案范围）"
    path = save("case39_line_ref/verdict_evidence.json", rec)
    print(json.dumps(rec, ensure_ascii=False, indent=1))
    print("saved:", path)


if __name__ == "__main__":
    main()
