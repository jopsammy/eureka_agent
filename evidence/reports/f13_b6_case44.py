# -*- coding: utf-8 -*-
"""f13 B6 案44 · ③-3 视觉区隔（D-B6-3，CS-18/T15）。
判据：治理块与工作区内容的 DOM/样式 token 区隔（结构）：
①负向：workspace zone 元素不携带 gov-block 类/data-gov-block 属性（不混用）
②gov 块 data-gov-block 取值 ⊆ GOV_BLOCK_TYPES（governance.ts 枚举）
③色系抽检：治理面 computed style 含琥珀金 GOV_VISUAL.bg rgba(212,160,23,.08)，
  工作区容器非琥珀；④非 chatbot 代偿：面板五区锚点在场（结构存在）。
呈现可读性（区隔观感）人类保留项只登记。
证据 → evidence/B6/case44_visual_sep/
"""
import json
import sys
import time

sys.path.insert(0, r"d:\eureka_agent")
from test_reports.f13_b5_lib import cdp_eval_sync  # noqa: E402
from test_reports.f13_b6_lib import save  # noqa: E402

GOV_TYPES = {"question-card", "adjudication-center", "adjudication-queue", "awaiting-banner",
             "awaiting-human", "governance-status", "delegated-block", "delegated-running",
             "governance-push", "ide-status-bar"}

SNAP = r"""
(() => {
  const ws = [...document.querySelectorAll('[data-workspace-zone]')];
  const wsWithGovClass = ws.filter(e => e.classList.contains('gov-block') || e.hasAttribute('data-gov-block')).length;
  const govBlocks = [...document.querySelectorAll('[data-gov-block]')];
  const govTypes = [...new Set(govBlocks.map(e => e.getAttribute('data-gov-block')))];
  const govClassBlocks = [...document.querySelectorAll('.gov-block')].length;
  // 色系抽检：状态条（治理面）vs 树容器（工作区）
  const bar = document.querySelector('[data-testid="ide-panel-status-bar"]');
  const treeZone = document.querySelector('[data-workspace-zone="tree"]');
  const bg = (el) => el ? getComputedStyle(el).backgroundColor : null;
  const bd = (el) => el ? getComputedStyle(el).borderLeftColor : null;
  // 五区锚点（非 chatbot 代偿：面板结构存在）
  const q = (s) => !!document.querySelector(s);
  return JSON.stringify({
    ws_zones: ws.length, ws_with_gov_token: wsWithGovClass,
    gov_attr_blocks: govBlocks.length, gov_class_blocks: govClassBlocks,
    gov_types_present: govTypes,
    gov_types_all_legal: govTypes.every(t => %[legal]s.includes(t)),
    style_probe: {
      statusbar_bg: bg(bar), statusbar_borderleft: bd(bar),
      treezone_bg: bg(treeZone),
      statusbar_is_amber: /212,\\s*160,\\s*23/.test(bg(bar) || '') || /212,\\s*160,\\s*23/.test(bd(bar) || ''),
      treezone_is_amber: /212,\\s*160,\\s*23/.test(bg(treeZone) || '')
    },
    panel_five_zones: {
      status_bar: q('[data-testid="ide-panel-status-bar"]'),
      tree: q('[data-testid="ide-panel-tree"]'),
      editor: q('[data-testid="ide-panel-editor"]'),
      diff_zone_label: !!document.querySelector('[data-workspace-zone="editor-diff-terminal"]'),
      terminal: q('[data-testid="ide-panel-terminal"]'),
      timeline: q('[data-testid="ide-panel-timeline"]')
    }
  });
})()"""


def main(run="run1"):
    rec = {"ts": time.strftime("%H:%M:%S"), "run": run, "basis": "模块8 governance.ts GOV_BLOCK_CLASS='gov-block' / GOV_BLOCK_ATTR='data-gov-block' / WORKSPACE_ZONE_ATTR='data-workspace-zone' / GOV_VISUAL 琥珀金系（T15 治理视觉语言）"}
    expr = SNAP.replace("%[legal]s", json.dumps(sorted(GOV_TYPES)))
    try:
        d = json.loads(cdp_eval_sync(expr))
        rec.update(d)
    except Exception as e:
        rec["err"] = str(e)[:200]
        d = {}
    rec["judgement"] = {
        "c1_no_token_mixing": d.get("ws_with_gov_token") == 0,
        "c2_gov_types_legal": d.get("gov_types_all_legal", False),
        "c3_visual_token_separated": (d.get("style_probe", {}).get("statusbar_is_amber")
                                      and not d.get("style_probe", {}).get("treezone_is_amber")),
        "c4_panel_structure_present": all(d.get("panel_five_zones", {}).values()),
    }
    rec["human_reserved"] = "「区隔观感/呈现可读性」为人类保留项——只登记不判"
    rec["verdict"] = "通过" if all(rec["judgement"].values()) else "失败"
    path = save(f"case44_visual_sep/{run}.json", rec)
    print(json.dumps({"j": rec["judgement"], "gov_types": d.get("gov_types_present"),
                      "style": d.get("style_probe"), "five_zones": d.get("panel_five_zones"),
                      "verdict": rec["verdict"]}, ensure_ascii=False, indent=1))
    print("saved:", path)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "run1")
