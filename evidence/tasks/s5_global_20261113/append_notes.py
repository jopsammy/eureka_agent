import pathlib

MARK = "<!-- S5-GLOBAL-20261113 -->"

APPENDS = {
    r"D:\eureka_agent\.trae\specs\f38-cui-panguan-system\note.md": f"""

{MARK}
## W6 fixtures 静态扩张（append-only，2026-11-13）

- 组：S5-GLOBAL 中层 + 4 叶（task_id：`ses_e2eb642baffeuXKkN9cu1uVcuZ` / `ses_e2eb62784ffem8xUurwleycMlY` / `ses_e2eb60944ffe2gh91aAMg1Ay6Z` / `ses_e2eb5edf9ffeKNFiXsHPHwaGcm`）。
- 结果：registry 84 / fixture-ready **28（+0）** / 27P·1F·56U·0B；26 条残余（O-1 4 / O-2 18 / O-2b 4；O-3 30 live 排除）全部重评为**真实 probe**（更完整实测 + 逐条 missing_clauses）；新增 fixture **0**。
- **RT-H0-04 仍真实 FAIL，未改判**。
- 独立复跑：`test_reports/s5_global_20261113/f38_w6/merge_verify_20261113.json`（`verify_fixture_report.py` EXIT=0；84/28/probes=26）。
- 证据：`test_reports/s5_global_20261113/f38_w6/**`；组账 `S5_GLOBAL_LEDGER.md §三`。
- 三值：**执行级完成**；f38 / V1.1 / CP5 **未闭合**。未跑 live/550k/dev；未改产品码。
""",
    r"D:\eureka_agent\.trae\specs\f24-dual-channel-suite\note.md": f"""

{MARK}
## B-07b 静态 31 条执行（append-only，2026-11-13）

- 叶 task_id：`ses_e2ea3fe76ffej9f2MHvX76cB7d`
- 结果：**25 PASS / 2 FAIL / 4 BLOCKED**；UNDECIDABLE 0。
- FAIL（器械/判据缺陷，非产品红）：`case20`（D-T1 oracle 缺陷，product_red=false，判据级复算 5/5 过）；`CS-15`（D-T5 夹具陈旧，产品红未成立）。
- BLOCKED：`OB-31/32/33`（D-T5 源码行号漂移）；`CS-14`（RSS 1102.66MB > 1024，需人类审批 1536 复跑）。
- wall 45.6s；零 orphans；recalc 已重定向，`outside_writes=[]`。
- 未执行：live 72 / restricted 5（等 R13 窗口 / 人类）。
- 证据：`test_reports/s5_global_20261113/f24_b07b_exec/**`；组账 `§四`。
- 三值：B-07b / f24 **未闭合**；不宣称闭合。
""",
    r"D:\eureka_agent\.trae\specs\f31-architecture-audit\note.md": f"""

{MARK}
## CP6 53 条静态候选登记（append-only，2026-11-13）

- 叶 task_id：`ses_e2ea3e143ffeMRXfPSICbPAA4m`
- 结果：**53/53 `candidate_static`**（0 needs_human / 0 invalid）；范围外 5 human + 1 void 保持原状。
- 53 项全部位于 `opencode/**` 禁写面 → 处置 = **登记无动作/保留**；技术可关 ≠ CP6 已关。
- 计数三源一致（59=53+5+1）；3 处口径/路径差异已登记不改数。
- F40 GREEN 5/5（1.076s）/ RED 4/4（0.542s）；0 写操作。
- 证据：`test_reports/s5_global_20261113/f31_cp6_static_candidates/**`；组账 `§五`。
- 三值：CP6 / f31 **未闭合**；不接受人类签收（接受 ≠ 闭合）。
""",
    r"D:\eureka_agent\.trae\specs\f36-kernel-independence\note.md": f"""

{MARK}
## 人类门材料（append-only，2026-11-13）

- 材料：`test_reports/s5_global_20261113/human_gates/f36.md`（8 待裁 / 25 选项 / 20 证据）。
- 事实校正：W6 已于 2026-11-08 在 D-PL-4 授权下执行 R1–R8（R5a=UNDECIDABLE，其余 PASS）；仍未闭合（GN-004 T3 / 人类 final / 锚点回写）。
- **共享核停机窗口本批禁止开启**（须新授权 + 协同 ack + 资源门 + 先写 pre/window.md；共享面 PID 已变须重采）。
- 三值：材料完成；裁决未开始；f36 未闭合。
""",
    r"D:\eureka_agent\.trae\specs\f29-runtime-config\note.md": f"""

{MARK}
## 人类门材料（append-only，2026-11-13）

- 材料：`test_reports/s5_global_20261113/human_gates/f29.md`（12 待裁 / 32 选项 / 21 证据）。
- 关键：CP4 收口 H-CP4-1..4；F-WP8-1 零核 vs 改核；F-WP8-4 长度口径；WP9 接线点；cherry 写面补列。
- 未执行 WP8 live；未碰核/桥/dev。
- 三值：材料完成；裁决未开始；f29 未闭合。
""",
    r"D:\eureka_agent\.trae\specs\f39-unified-termination\note.md": f"""

{MARK}
## 人类门材料（append-only，2026-11-13）

- 材料：`test_reports/s5_global_20261113/human_gates/f39.md`（5 待裁 / 15 选项 / 16 证据）。
- 事实校正：V1/V2 已由 D-PL-2（2026-11-08）确认终态，不再待裁；剩 V3/V5/V4 + JOINT-F34 + f34 N6/N13。
- 三值：材料完成；裁决未开始；f39 未闭合。
""",
    r"D:\eureka_agent\.trae\specs\ursl-undo-semantics\note.md": f"""

{MARK}
## 人类门材料（append-only，2026-11-13）

- 材料：`test_reports/s5_global_20261113/human_gates/ursl.md`（4 待裁 / 12 选项 / 16 证据）。
- 事实校正：V-URSL-1（2026-11-04 批准）、V-URSL-3（C 混合）、H-1~H-6 已采用，不重开；剩 V-URSL-2、状态归一、P5.3、live。
- 三值：材料完成；裁决未开始；URSL 未闭合。
""",
}

for path, text in APPENDS.items():
    p = pathlib.Path(path)
    data = p.read_text(encoding="utf-8")
    if MARK in data:
        print("SKIP already appended:", path)
        continue
    with open(p, "a", encoding="utf-8", newline="\n") as f:
        f.write(text)
    print("APPENDED:", path, "bytes+", len(text.encode("utf-8")))
