from pathlib import Path

p = Path(r"D:\eureka_agent\test_reports\f27\redesign\audit\merged_plan.md")
s = p.read_text(encoding="utf-8")
needle = "> 口径：**P0 = 语义/正确性错误，必须先修**；**P1 = 可信度/可读性缺陷**；**样张缺口单列**，不混入生产缺陷。"
add = "\n>\n> **补记（2026-10-22 同日）**：本文件写成时 V4 尚未落盘；现已完成 `v4-merged/index.html`（双主题、精修、覆盖五场景），对照入口 `../compare.html`。§0/§7.0 的“V4 未建”为当时事实，现以补记为准。"
if needle not in s:
    raise SystemExit("needle not found")
p.write_text(s.replace(needle, needle + add, 1), encoding="utf-8")
print("ok")
