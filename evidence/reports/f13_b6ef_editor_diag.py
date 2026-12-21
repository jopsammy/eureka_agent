# -*- coding: utf-8 -*-
"""编辑器体挂载诊断：body 在场性 / monaco 环境 / fiber 线索。"""
import json
import sys

sys.path.insert(0, r"d:\eureka_agent")
from test_reports.f13_b5_lib import cdp_eval_sync

PROBE = r"""
(() => {
  const body = document.querySelector('[data-testid="ide-panel-editor-body"]');
  const empty = document.querySelector('[data-testid="ide-panel-editor-empty"]');
  const monacoEnv = typeof window.MonacoEnvironment;
  return JSON.stringify({
    bodyPresent: !!body,
    bodyChildren: body ? body.children.length : null,
    bodyHtmlLen: body ? (body.innerHTML || '').length : null,
    emptyPresent: !!empty,
    emptyText: empty ? (empty.textContent || '').slice(0, 40) : null,
    monacoEnvironment: monacoEnv,
    monacoEditorNodes: document.querySelectorAll('.monaco-editor').length
  });
})()"""


def main():
    print(cdp_eval_sync(PROBE))


if __name__ == "__main__":
    main()
