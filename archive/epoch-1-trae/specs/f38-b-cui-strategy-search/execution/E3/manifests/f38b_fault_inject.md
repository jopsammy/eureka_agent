---
recipe_id: f38b_fault_inject
version: 0.1.0
status: registered (W9-C; human-approved 2026-11-25; recipe_id underscore per ^[a-z][a-z0-9_]{2,63}$)
applies_to: f38-b private-instance real 6-class must-protect fault injection on holdout windows (crash/write_interrupt/storage_window/silent_corruption/event_loss/total_loss) with before/after snapshots + instrument evidence; total_loss single fail-closed
---

```yaml
recipe_id: f38b_fault_inject
version: 0.1.0
applies_to: "f38-b private-instance real 6-class must-protect fault injection on holdout windows; total_loss single fail-closed"
phases:
  P0:
    steps: ["launch private prokaryon kernel+bridge on free non-reserved ports", "preflight health/consent/resource", "before-snapshot private data dir + shared/others sentinels"]
    evidence: ["preflight.json"]
    pass_criteria: ["private ports free and non-reserved (not 23333/4096/8770)", "kernel+bridge healthy", "avail>=6144MB", "shared/Cherry sentinels captured"]
  P1:
    steps: ["apply each must-protect fault class to private instance data/PIDs within holdout window range"]
    evidence: ["injection_report.json"]
    pass_criteria: ["each class >=5 attempts or BLOCKED(reason)", "target paths under run dir", "only private PID/data touched"]
  P2:
    steps: ["collect instrument evidence per class (pid death / half-write sha differ / corrupted window hash / same-size tamper sha change / deleted rows+seq gaps / dir loss)"]
    evidence: ["injection_report.json"]
    pass_criteria: ["injection_hits>=1 per class or BLOCKED", "total_loss single fail-closed not in coverage numerator", "shared/others unchanged"]
  P3:
    steps: ["after-snapshot diff", "precise own-PID cleanup", "four-value closeout"]
    evidence: ["cleanup_report.json", "selfcheck.json"]
    pass_criteria: ["shared/Cherry unchanged", "ports freed", "four values not flattened"]
evidence:
  preflight.json: "P0 preflight json"
  injection_report.json: "per-class injection evidence + four values"
  cleanup_report.json: "own-PID cleanup + port free"
  selfcheck.json: "isolation snapshot diff"
```

# recipe manifest · f38b_fault_inject (v0.1.0 registered)

> 已注册（v0.1.0，W9-C，人类授权 2026-11-25）。证据类别 = 通道 B/MDLT 正式（经 `--mdlt-gate hard`）。真破坏仅私实例；前后快照；`total_loss` 单列 fail-closed。
