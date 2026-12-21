"""Generate f43/U1 evidence artifacts under ``runtime/f43/show``.

Outputs (all MOCK-labelled; none is a real startup timeline):

* ``u1_redgreen_report.json`` / ``u1_redgreen_report.md`` — two-run RED/GREEN
  proof per verifier criterion J1-J7;
* ``u1_map.md`` — phase -> seq -> narration binding (display == event);
* ``u1_state_matrix.md`` — UI state / close decision for every scenario;
* ``_runs/obs_<scenario>.json`` — headless observation snapshots.
"""

from __future__ import annotations

import json
import pathlib
import sys

_HERE = pathlib.Path(__file__).resolve()
_PKG_PARENT = _HERE.parent.parent.parent
if str(_PKG_PARENT) not in sys.path:
    sys.path.insert(0, str(_PKG_PARENT))

from startup_ui import mock_events, phases, verify  # noqa: E402
from startup_ui.engine import evaluate  # noqa: E402
from startup_ui.events import EventStream  # noqa: E402
from startup_ui.observe import ObservationRecorder  # noqa: E402

DEAD_PORT = 65534
# criterion -> (RED scenario, GREEN scenario)
REDGREEN = {
    "J1": ("gap", "ok"),
    "J2": ("fake_phase", "ok"),
    "J3": ("dead_port", "ok"),
    "J4": ("no_renderer", "ok"),
    "J5": ("silent_fail", "ok"),
    "J6": ("degraded_disguised", "degraded"),
    "J7": ("fake_phase", "ok"),
}


def _run(scenario: str):
    events = mock_events.build(scenario)
    stream = EventStream()
    for ev in events:
        stream.feed_obj(ev)
    snap = evaluate(stream.events, stream.anomalies, stream.phase_order)
    report = verify.judge(events, scenario=scenario, dead_ports={DEAD_PORT})
    return events, snap, report


def main(argv: list[str] | None = None) -> int:
    out = pathlib.Path(argv[0]) if argv else pathlib.Path("runtime/f43/show")
    runs = out / "_runs"
    out.mkdir(parents=True, exist_ok=True)
    runs.mkdir(parents=True, exist_ok=True)

    results: dict[str, dict] = {}
    snapshots: dict[str, object] = {}
    for scenario in mock_events.SCENARIOS:
        events, snap, report = _run(scenario)
        results[scenario] = report.as_dict()
        snapshots[scenario] = snap
        recorder = ObservationRecorder(runs / f"obs_{scenario}.json", mock=True, render_epoch=1)
        recorder.record(
            snap,
            extra={"scenario": scenario, "headless": True, "mock": True},
        )

    # ---- two-run RED/GREEN per criterion -------------------------------
    matrix = []
    all_ok = True
    for cid, (red_scn, green_scn) in REDGREEN.items():
        red_status = results[red_scn]["criteria"]
        green_status = results[green_scn]["criteria"]
        red = next(c["status"] for c in red_status if c["id"] == cid)
        green = next(c["status"] for c in green_status if c["id"] == cid)
        ok = red == "FAIL" and green == "PASS"
        all_ok = all_ok and ok
        matrix.append(
            {
                "criterion": cid,
                "red_scenario": red_scn,
                "red_status": red,
                "green_scenario": green_scn,
                "green_status": green,
                "criterion_proven": ok,
            }
        )

    report = {
        "schema": "eureka-f43-u1-redgreen/v0.1",
        "mock": True,
        "note": "MOCK fixtures only; not a real startup timeline.",
        "dead_ports": [DEAD_PORT],
        "green_scenarios": {
            s: results[s]["overall"] for s in ("ok", "fail", "degraded")
        },
        "red_scenarios": {
            s: {
                "overall": results[s]["overall"],
                "failing": [c["id"] for c in results[s]["criteria"] if c["status"] == "FAIL"],
            }
            for s in ("gap", "fake_phase", "dead_port", "no_renderer", "silent_fail", "degraded_disguised")
        },
        "criteria_matrix": matrix,
        "all_criteria_proven": all_ok,
        "full_reports": results,
    }
    (out / "u1_redgreen_report.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8"
    )

    # markdown summary
    md = ["# f43 · U1 红先证两跑记录（MOCK fixtures）", ""]
    md.append("> 全部为 MOCK 事件流，仅用于验证判据能红/能绿，不是真实启动时间线。")
    md.append("")
    md.append("## 判据 RED/GREEN 两跑")
    md.append("")
    md.append("| 判据 | RED 场景 | RED 结果 | GREEN 场景 | GREEN 结果 | 判据已证 |")
    md.append("|---|---|---|---|---|---|")
    for row in matrix:
        md.append(
            f"| {row['criterion']} | {row['red_scenario']} | {row['red_status']} | "
            f"{row['green_scenario']} | {row['green_status']} | "
            f"{'YES' if row['criterion_proven'] else 'NO'} |"
        )
    md.append("")
    md.append("## 场景总览")
    md.append("")
    md.append("| 场景 | 总体 | 失败判据 | 终态 | 进度 |")
    md.append("|---|---|---|---|---|")
    for scenario in mock_events.SCENARIOS:
        snap = snapshots[scenario]
        failing = [c["id"] for c in results[scenario]["criteria"] if c["status"] == "FAIL"]
        md.append(
            f"| {scenario} | {results[scenario]['overall']} | {', '.join(failing) or '—'} | "
            f"{snap.state} | {snap.progress_done}/{snap.progress_total} |"
        )
    md.append("")
    md.append(f"**all_criteria_proven = {all_ok}**")
    (out / "u1_redgreen_report.md").write_text("\n".join(md) + "\n", encoding="utf-8")

    # ---- display <=> event map ----------------------------------------
    ok_snap = snapshots["ok"]
    map_md = ["# f43 · U1 播报/阶段 ↔ 事件 seq 映射（MOCK ok 场景）", ""]
    map_md.append("> 阶段行的顺序与 seq 直接来自真实事件（引擎快照），UI 不自编阶段。")
    map_md.append("")
    map_md.append("| # | phase_id | 标签 | started seq | terminal seq | 状态 | 当前播报（真实 detail 投影）|")
    map_md.append("|---|---|---|---|---|---|---|")
    for idx, view in enumerate(ok_snap.phases, start=1):
        map_md.append(
            f"| {idx} | {view.phase_id} | {phases.phase_label(view.phase_id)} | "
            f"{view.started_seq} | {view.terminal_seq} | {view.status} | {view.say} |"
        )
    map_md.append("")
    map_md.append(
        f"progress = {ok_snap.progress_done}/{ok_snap.progress_total} = "
        f"{ok_snap.progress_percent}%; last_seq = {ok_snap.last_seq}"
    )
    (out / "u1_map.md").write_text("\n".join(map_md) + "\n", encoding="utf-8")

    # ---- raw two-run text log -----------------------------------------
    verify_lines = ["# f43 U1 verify runs (MOCK; RED/GREEN)", ""]
    for scenario in mock_events.SCENARIOS:
        snap = snapshots[scenario]
        crit = ", ".join(f"{c['id']}={c['status']}" for c in results[scenario]["criteria"])
        verify_lines.append(
            f"{scenario}: overall={results[scenario]['overall']} state={snap.state} "
            f"progress={snap.progress_done}/{snap.progress_total} | {crit}"
        )
    verify_lines.append("")
    verify_lines.append("## criterion two-run proof")
    for row in matrix:
        verify_lines.append(
            f"{row['criterion']}: RED={row['red_scenario']}->{row['red_status']} "
            f"GREEN={row['green_scenario']}->{row['green_status']} "
            f"proven={row['criterion_proven']}"
        )
    (out / "u1_verify_runs.txt").write_text("\n".join(verify_lines) + "\n", encoding="utf-8")

    # ---- state matrix --------------------------------------------------
    sm = ["# f43 · U1 状态机决策矩阵（MOCK）", ""]
    sm.append("| 场景 | UI 状态 | close_permitted | 自动关闭 | progress | renderer_ok_seq | run_terminal | 说明 |")
    sm.append("|---|---|---|---|---|---|---|---|")
    for scenario in mock_events.SCENARIOS:
        snap = snapshots[scenario]
        auto = "YES" if snap.state == "READY_CLOSING" or snap.state == "DEGRADED_HOLD" else "NO"
        sm.append(
            f"| {scenario} | {snap.state} | {snap.close_permitted} | {auto} | "
            f"{snap.progress_done}/{snap.progress_total} | {snap.renderer_ok_seq} | "
            f"{snap.run_terminal_status or '—'} | {snap.close_block_reason or '—'} |"
        )
    sm.append("")
    sm.append("关键规则：`ports_ready` 从不是关闭信号；`fail` 常驻；`degraded` 黄色停留；")
    sm.append("`run terminal ok` 必须晚于 `renderer_interactive ok`；异常/缺口一律 `UNDECIDABLE`、不补绿。")
    (out / "u1_state_matrix.md").write_text("\n".join(sm) + "\n", encoding="utf-8")

    print(json.dumps({"all_criteria_proven": all_ok, "out": str(out)}, ensure_ascii=False))
    return 0 if all_ok else 1


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
