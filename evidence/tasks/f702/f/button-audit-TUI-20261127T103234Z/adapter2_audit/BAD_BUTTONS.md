# TUI 真机逐按钮审计 · 坏按钮清单 (2026-11-27T10:47:39Z)

driven=63  PASS=60 FAIL=1 BLOCKED=2 UNDECIDABLE=0

## FAIL / UNDECIDABLE
- **TUI-001b** [slash] ? alias for help -> FAIL ; {"expect_all": [], "expect_any": ["帮助", "命令", "/quit", "/theme"], "expect_absent": [], "changed": true, "alive": true, "err": null, "after_head": "┌ eureka-tui · …ttvampi7 …─────────────────────────────────────────────────────┐┌ ┌ 提示 ────── ; screen=D:\eureka_agent\test_reports\f702\f\button-audit-TUI-20261127T103234Z\adapter2_audit\screens\TUI-001b.txt
