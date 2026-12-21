"""W14：TX-4 scope/cascade 静态分类 + TX-6 直接提交前置（模块 i 静态测试）。

覆盖（纯进程内 / 无 dev / 无真实核 / 无桥 / 无 live）：
- 纯函数：node / subtree / set 目标集解析；`scope_snapshot` 语义的 digest
  （树序无关 + `tree_version` 敏感）；cascade partial report；越界/漏停；
  `children_first` 父确认屏障。
- 路由层静态分类：`POST /session/{id}/terminate` 已接线 `scope.kind=node|subtree|set`
  （W15 起；受理面）：subtree/set 返回 202 `TX_ACCEPTED` + 解析后的 targets；
  非法 scope 仍显式 `TX_INVALID_SCOPE`（不静默窄化）。
- 控件（器械自检）：`node` 受理 202 `TX_ACCEPTED` + `transaction_id`，证明
  「观测动作确实发生」（非恒真）。

F40 唯一入口：
  python test_reports/_harness/test_entry_adapter.py \
    --script modules/模块i_EurekaProkaryon/session/test_tx4_scope_static.py \
    --script-arg --out --script-arg <case_dir> ...
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import sys
import tempfile
import threading
import time
import traceback
import uuid
from pathlib import Path
from types import SimpleNamespace

_HERE = os.path.dirname(os.path.abspath(__file__))
_MODULE_DIR = os.path.dirname(_HERE)
_MODULES_DIR = os.path.dirname(_MODULE_DIR)
for _path in (_HERE, os.path.join(_MODULE_DIR, "aep"), _MODULES_DIR):
    if _path not in sys.path:
        sys.path.insert(0, _path)

from 模块i_EurekaProkaryon.event.terminal_txn import (  # noqa: E402
    TxnError,
    assert_no_scope_violation,
    assert_parent_confirmable,
    build_cascade_report,
    check_scope_violations,
    children_first_blocked,
    resolve_scope,
    validate_cascade,
)
from router import RouterService, SessionMeta  # noqa: E402

SID = "ses_tx4_static_00000000000001"
CHILD = "ses_tx4_static_child_0000001"
REQ = "req_tx4_static_00000001"

NODE_CASCADE = {
    "policy": "none",
    "ordering": "independent",
    "on_missing": "fail_closed",
    "on_late_child": "report_only",
}
SUB_CASCADE = {
    "policy": "all_in_scope",
    "ordering": "children_first",
    "on_missing": "fail_closed",
    "on_late_child": "inherit_and_block_parent_confirm",
}

TREE = {
    "version": 7,
    "tree_id": "t1",
    "nodes": {
        "ses_root": {"parent": None},
        "ses_a": {"parent": "ses_root"},
        "ses_b": {"parent": "ses_root"},
        "ses_a1": {"parent": "ses_a"},
        "ses_x": {"parent": None, "tree_id": "t2"},
    },
}
PERMUTED_TREE = {
    "nodes": {
        "ses_a1": {"parent": "ses_a"},
        "ses_b": {"parent": "ses_root"},
        "ses_x": {"parent": None, "tree_id": "t2"},
        "ses_root": {"parent": None},
        "ses_a": {"parent": "ses_root"},
    },
    "tree_id": "t1",
    "version": 7,
}

# 代码级硬墙（低于 F40 case 120s）：到点即 os._exit，不依赖外层适配器。
HARD_DEADLINE_S = 110.0
_WATCHDOG_STATE: dict = {"armed": False, "daemon": None, "interval_s": None, "triggered": False}


def heartbeat(step: str, extra: dict | None = None) -> None:
    path = os.environ.get("TEST_WALL_PROGRESS_FILE")
    if not path:
        return
    payload = {"step": step}
    if extra:
        payload.update(extra)
    try:
        with open(path, "a", encoding="utf-8") as handle:
            handle.write("PROGRESS " + json.dumps(payload, ensure_ascii=False) + "\n")
    except OSError:
        pass


def _arm_watchdog(seconds: float = HARD_DEADLINE_S) -> threading.Timer:
    def _abort() -> None:
        _WATCHDOG_STATE["triggered"] = True
        heartbeat("watchdog_timeout", {"deadline_s": seconds})
        try:
            sys.stderr.write(f"WATCHDOG hard deadline {seconds}s exceeded; aborting\n")
            sys.stderr.flush()
        except Exception:  # noqa: BLE001
            pass
        os._exit(97)

    timer = threading.Timer(seconds, _abort)
    timer.daemon = True
    timer.start()
    _WATCHDOG_STATE.update(
        {"armed": timer.is_alive(), "daemon": timer.daemon, "interval_s": timer.interval, "triggered": False}
    )
    return timer


class StubPort:
    """只读事件面桩（terminal probe 用）；本批不需要任何已提交 terminal。"""

    def __init__(self) -> None:
        self.calls = 0

    def fetch_events(self, **kwargs):  # noqa: ANN003
        self.calls += 1
        return []


def _code(fn, *args, **kwargs) -> str | None:
    try:
        fn(*args, **kwargs)
    except TxnError as exc:
        return exc.code
    return None


def _route_router(root: str, session_id: str) -> RouterService:
    db_path = os.path.join(root, f"terminal_txn_{uuid.uuid4().hex[:8]}.db")
    router = RouterService(
        pool=None,
        port=StubPort(),
        config=SimpleNamespace(instance_id="w14", instance_offset=0, port=0),
        controller=None,
    )
    router._terminal_txn_path = db_path
    router._meta[session_id] = SessionMeta(
        session_id=session_id,
        agent="eureka",
        model={"provider": "p", "model_id": "m"},
        created_at_ms=0,
        shard_id="shard_1",
    )
    router._meta[CHILD] = SessionMeta(
        session_id=CHILD,
        agent="eureka",
        model={"provider": "p", "model_id": "m"},
        created_at_ms=0,
        shard_id="shard_1",
        parent_id=session_id,
    )
    return router


def _close_router(router: RouterService) -> None:
    store = getattr(router, "_terminal_txn", None)
    if store is not None:
        try:
            store.close()
        except Exception:  # noqa: BLE001
            pass


def _body(session_id: str, scope: dict, cascade: dict, request_id: str) -> dict:
    # W16-r2 SOFT-1：requester 为契约必填；测试用 user（全树）。
    return {
        "schema_version": "1.0.0",
        "request_id": request_id,
        "session_id": session_id,
        "scope": dict(scope),
        "cascade": dict(cascade),
        "reason": "user_cancel",
        "requester": {"kind": "user", "actor_id": "u1"},
    }


def _collect_facts() -> dict:
    root = tempfile.mkdtemp(prefix="f701_tx4_static_")
    try:
        node = resolve_scope(
            session_id="ses_root", scope={"kind": "node"}, tree=TREE, cascade=NODE_CASCADE
        )
        subtree = resolve_scope(
            session_id="ses_root",
            scope={"kind": "subtree", "root_id": "ses_root"},
            tree=TREE,
            cascade=SUB_CASCADE,
        )
        setres = resolve_scope(
            session_id="ses_root",
            scope={"kind": "set", "ids": ["ses_b", "ses_a", "ses_a"]},
            tree=TREE,
            cascade=dict(NODE_CASCADE),
        )
        permuted = resolve_scope(
            session_id="ses_root",
            scope={"kind": "subtree", "root_id": "ses_root"},
            tree=PERMUTED_TREE,
            cascade=SUB_CASCADE,
        )
        bumped = resolve_scope(
            session_id="ses_root",
            scope={"kind": "subtree", "root_id": "ses_root"},
            tree={**TREE, "version": 8},
            cascade=SUB_CASCADE,
        )

        illegal = {
            "node_all_in_scope": _code(validate_cascade, "node", {**NODE_CASCADE, "policy": "all_in_scope"}),
            "set_inherit": _code(
                validate_cascade, "set", {**NODE_CASCADE, "on_late_child": "inherit_and_block_parent_confirm"}
            ),
            "subtree_independent": _code(validate_cascade, "subtree", {**SUB_CASCADE, "ordering": "independent"}),
            "subtree_best_effort": _code(validate_cascade, "subtree", {**SUB_CASCADE, "on_missing": "best_effort"}),
            "subtree_report_only_all_in_scope": _code(
                validate_cascade, "subtree", {**SUB_CASCADE, "on_late_child": "report_only"}
            ),
        }

        over = check_scope_violations(["ses_a", "ses_b"], ["ses_a", "ses_b", "ses_c"], policy="all_in_scope")
        missed = check_scope_violations(["ses_a", "ses_b"], ["ses_a"], policy="all_in_scope")
        attributed = check_scope_violations(
            ["ses_a", "ses_b"],
            ["ses_a"],
            policy="all_in_scope",
            report={"confirmed": ["ses_a"], "failed": [], "missing": ["ses_b"]},
        )
        policy_none = check_scope_violations(["ses_a", "ses_b"], ["ses_a"], policy="none")
        overreach_code = _code(
            assert_no_scope_violation, ["ses_a", "ses_b"], ["ses_a", "ses_b", "ses_c"], policy="all_in_scope"
        )
        missed_code = _code(assert_no_scope_violation, ["ses_a", "ses_b"], ["ses_a"], policy="all_in_scope")

        outcomes = {"ses_a": "confirmed", "ses_a1": "confirmed", "ses_b": "failed"}
        report = build_cascade_report(subtree, outcomes, late_targets=["ses_late"])
        blocked_children = children_first_blocked(subtree, outcomes)
        parent_confirm_code = _code(assert_parent_confirmable, subtree, outcomes, ordering="children_first")
        all_confirmed = {"ses_root": "confirmed", "ses_a": "confirmed", "ses_a1": "confirmed", "ses_b": "confirmed"}
        all_confirmed_code = _code(assert_parent_confirmable, subtree, all_confirmed, ordering="children_first")

        # 路由层：subtree / set 已接线（受理面），解析 targets；node 回归。
        reject_router = _route_router(root, SID)
        try:
            sub_status, sub_payload = reject_router.terminate(
                SID, _body(SID, {"kind": "subtree", "root_id": SID}, SUB_CASCADE, REQ + "_sub")
            )
            set_status, set_payload = reject_router.terminate(
                SID, _body(SID, {"kind": "set", "ids": [SID, CHILD]}, NODE_CASCADE, REQ + "_set")
            )
            wired_store_created = reject_router._terminal_txn is not None
        finally:
            _close_router(reject_router)

        # 控件：node 受理 202（证明观测动作确实发生）。
        accept_router = _route_router(root, SID)
        try:
            node_status, node_payload = accept_router.terminate(
                SID, _body(SID, {"kind": "node"}, NODE_CASCADE, REQ + "_node")
            )
        finally:
            _close_router(accept_router)

        sub_message = str(sub_payload.get("message") or "")
        wiring_class = (
            "WIRED(acceptance_surface)"
            if (
                sub_status == 202
                and sub_payload.get("code") == "TX_ACCEPTED"
                and set_status == 202
                and set_payload.get("code") == "TX_ACCEPTED"
            )
            else "UNCLASSIFIED"
        )

        return {
            "node": {
                "resolved_targets": node["resolved_targets"],
                "targets_total": node["targets_total"],
                "tree_version": node["tree_version"],
                "digest_prefix": node["digest"][:7],
            },
            "subtree": {
                "resolved_targets": subtree["resolved_targets"],
                "targets_total": subtree["targets_total"],
                "root_id": subtree["root_id"],
            },
            "set": {
                "resolved_targets": setres["resolved_targets"],
                "targets_total": setres["targets_total"],
            },
            "digest": {
                "order_invariant": subtree["digest"] == permuted["digest"],
                "version_sensitive": subtree["digest"] != bumped["digest"],
                "recompute_stable": subtree["digest"]
                == resolve_scope(
                    session_id="ses_root",
                    scope={"kind": "subtree", "root_id": "ses_root"},
                    tree=TREE,
                    cascade=SUB_CASCADE,
                )["digest"],
            },
            "illegal": illegal,
            "violations": {
                "overreach": over["overreach"],
                "missed": missed["missed"],
                "attributed_missed": attributed["missed"],
                "policy_none_missed": policy_none["missed"],
                "overreach_code": overreach_code,
                "missed_code": missed_code,
            },
            "report": {
                "targets_total": report["targets_total"],
                "confirmed": report["confirmed"],
                "failed": report["failed"],
                "missing": report["missing"],
                "late_targets": report["late_targets"],
                "blocked_children": blocked_children,
                "parent_confirm_code": parent_confirm_code,
                "all_confirmed_code": all_confirmed_code,
            },
            "route": {
                "node_status": node_status,
                "node_code": node_payload.get("code"),
                "node_has_txn": bool(node_payload.get("transaction_id")),
                "node_state": node_payload.get("state"),
                "subtree_status": sub_status,
                "subtree_code": sub_payload.get("code"),
                "subtree_txn": sub_payload.get("transaction_id"),
                "subtree_targets": sub_payload.get("resolved_targets"),
                "subtree_message": sub_message,
                "set_status": set_status,
                "set_code": set_payload.get("code"),
                "set_txn": set_payload.get("transaction_id"),
                "set_targets": set_payload.get("resolved_targets"),
                "wired_store_created": wired_store_created,
                "classification": wiring_class,
            },
        }
    finally:
        shutil.rmtree(root, ignore_errors=True)


# --------------------------------------------------------------------------- RED


def _red_node_wrong_targets(f: dict) -> None:
    assert f["node"]["resolved_targets"] == ["ses_a"]


def _red_subtree_partial(f: dict) -> None:
    assert f["subtree"]["resolved_targets"] == ["ses_root"]


def _red_digest_version_insensitive(f: dict) -> None:
    assert f["digest"]["version_sensitive"] is False


def _red_overreach_passes(f: dict) -> None:
    assert f["violations"]["overreach"] == []


def _red_missed_passes(f: dict) -> None:
    assert f["violations"]["missed"] == []


def _red_illegal_combo_accepted(f: dict) -> None:
    assert f["illegal"]["subtree_independent"] is None


def _red_route_subtree_rejected(f: dict) -> None:
    assert f["route"]["subtree_status"] == 400


def _red_route_silently_narrowed(f: dict) -> None:
    assert f["route"]["subtree_targets"] == [SID]


def _red_report_hides_failed(f: dict) -> None:
    assert f["report"]["failed"] == []


def _red_parent_allows_blocked(f: dict) -> None:
    assert f["report"]["parent_confirm_code"] is None


RED = {
    "node_wrong_targets": _red_node_wrong_targets,
    "subtree_partial": _red_subtree_partial,
    "digest_version_insensitive": _red_digest_version_insensitive,
    "overreach_passes": _red_overreach_passes,
    "missed_passes": _red_missed_passes,
    "illegal_combo_accepted": _red_illegal_combo_accepted,
    "route_subtree_rejected": _red_route_subtree_rejected,
    "route_silently_narrowed": _red_route_silently_narrowed,
    "report_hides_failed": _red_report_hides_failed,
    "parent_allows_blocked": _red_parent_allows_blocked,
}


# --------------------------------------------------------------------------- GREEN


def _green_target_sets(f: dict) -> None:
    assert f["node"]["resolved_targets"] == ["ses_root"]
    assert f["node"]["targets_total"] == 1
    assert f["node"]["tree_version"] == 7
    assert f["node"]["digest_prefix"] == "sha256:"
    assert f["subtree"]["resolved_targets"] == ["ses_a", "ses_a1", "ses_b", "ses_root"]
    assert f["subtree"]["targets_total"] == 4
    assert f["subtree"]["root_id"] == "ses_root"
    assert f["set"]["resolved_targets"] == ["ses_a", "ses_b"]
    assert f["set"]["targets_total"] == 2


def _green_digest_snapshot(f: dict) -> None:
    assert f["digest"]["order_invariant"] is True
    assert f["digest"]["version_sensitive"] is True
    assert f["digest"]["recompute_stable"] is True


def _green_illegal_combinations(f: dict) -> None:
    for name, code in f["illegal"].items():
        assert code == "TX_INVALID_SCOPE", f"{name}: {code}"


def _green_violations(f: dict) -> None:
    assert f["violations"]["overreach"] == ["ses_c"]
    assert f["violations"]["overreach_code"] == "TX_INVALID_SCOPE"
    assert f["violations"]["missed"] == ["ses_b"]
    assert f["violations"]["missed_code"] == "TX_CASCADE_CHILD_FAILED"
    assert f["violations"]["attributed_missed"] == []
    assert f["violations"]["policy_none_missed"] == []


def _green_cascade_report(f: dict) -> None:
    r = f["report"]
    assert r["targets_total"] == 4
    assert r["confirmed"] == ["ses_a", "ses_a1"]
    assert r["failed"] == ["ses_b"]
    assert r["missing"] == ["ses_root"]
    assert r["late_targets"] == ["ses_late"]
    assert r["blocked_children"] == ["ses_b"]
    assert r["parent_confirm_code"] == "TX_CASCADE_CHILD_FAILED"
    assert r["all_confirmed_code"] is None


def _green_route_node_control(f: dict) -> None:
    r = f["route"]
    assert r["node_status"] == 202
    assert r["node_code"] == "TX_ACCEPTED"
    assert r["node_has_txn"] is True
    assert r["node_state"] == "accepted"


def _green_route_subtree_set_wired(f: dict) -> None:
    r = f["route"]
    assert r["subtree_status"] == 202
    assert r["subtree_code"] == "TX_ACCEPTED"
    assert r["subtree_txn"]
    assert r["subtree_targets"] == sorted([SID, CHILD])
    assert r["set_status"] == 202
    assert r["set_code"] == "TX_ACCEPTED"
    assert r["set_txn"]
    assert r["set_targets"] == sorted([SID, CHILD])
    assert r["wired_store_created"] is True
    assert r["classification"] == "WIRED(acceptance_surface)"


GREEN = {
    "target_sets": _green_target_sets,
    "digest_snapshot": _green_digest_snapshot,
    "illegal_combinations": _green_illegal_combinations,
    "violations": _green_violations,
    "cascade_report": _green_cascade_report,
    "route_node_control": _green_route_node_control,
    "route_subtree_set_wired": _green_route_subtree_set_wired,
}


# --------------------------------------------------------------------------- runner


def _evaluate(facts: dict) -> tuple[list[dict], int, int]:
    rows: list[dict] = []
    red_hits = 0
    for name, fn in RED.items():
        try:
            fn(facts)
        except AssertionError as exc:
            rows.append(
                {"id": f"R-{name}", "phase": "RED", "expected": "AssertionError",
                 "actual": "AssertionError", "passed": True, "note": str(exc)}
            )
            red_hits += 1
        except BaseException as exc:  # noqa: BLE001
            rows.append(
                {"id": f"R-{name}", "phase": "RED", "passed": False,
                 "note": f"{type(exc).__name__}: {exc}\n{traceback.format_exc()[-800:]}"}
            )
        else:
            rows.append(
                {"id": f"R-{name}", "phase": "RED", "passed": False, "note": "no exception (恒真判据)"}
            )

    green_pass = 0
    for name, fn in GREEN.items():
        try:
            fn(facts)
        except BaseException as exc:  # noqa: BLE001
            rows.append(
                {"id": f"G-{name}", "phase": "GREEN", "passed": False,
                 "note": f"{type(exc).__name__}: {exc}\n{traceback.format_exc()[-800:]}"}
            )
        else:
            rows.append({"id": f"G-{name}", "phase": "GREEN", "passed": True})
            green_pass += 1
    return rows, red_hits, green_pass


def _sha(path: Path) -> str:
    return "sha256:" + hashlib.sha256(path.read_bytes()).hexdigest()


def _write_evidence(out: Path, facts: dict, rows: list[dict], red_hits: int,
                    green_pass: int, wall_s: float) -> str:
    self_check = {
        "route_node_accept_observed": (
            facts["route"]["node_status"] == 202
            and facts["route"]["node_code"] == "TX_ACCEPTED"
            and facts["route"]["node_has_txn"] is True
        ),
        "route_wired_observed": (
            facts["route"]["subtree_status"] == 202
            and facts["route"]["set_status"] == 202
            and facts["route"]["subtree_code"] == "TX_ACCEPTED"
            and facts["route"]["set_code"] == "TX_ACCEPTED"
        ),
        "wired_created_txn": facts["route"]["wired_store_created"] is True,
        "pure_functions_evaluated": bool(facts["node"]["resolved_targets"])
        and bool(facts["subtree"]["resolved_targets"]),
    }
    instrument_ok = all(self_check.values())
    verdict = "PASS" if (red_hits == len(RED) and green_pass == len(GREEN) and instrument_ok) else "FAIL"
    assertions = {
        "schema_version": "1.0.0",
        "case": "W14 TX-4 scope/cascade static + route subtree/set UNCLOSED(static_wiring)",
        "instrument_self_check": {**self_check, "instrument_ok": instrument_ok},
        "code_wall": {
            "hard_deadline_s": HARD_DEADLINE_S,
            "backend": "threading.Timer + os._exit",
            "armed": _WATCHDOG_STATE["armed"],
            "daemon": _WATCHDOG_STATE["daemon"],
            "interval_s": _WATCHDOG_STATE["interval_s"],
            "triggered": _WATCHDOG_STATE["triggered"],
        },
        "facts": facts,
        "assertions": rows,
        "counts": {"red_hit": red_hits, "red_total": len(RED),
                   "green_pass": green_pass, "green_total": len(GREEN)},
        "wall_actual_s": round(wall_s, 3),
    }
    (out / "assertions.json").write_text(
        json.dumps(assertions, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    red_green = {
        "red": {"expected": "AssertionError on all", "hit": red_hits, "total": len(RED),
                "passed": red_hits == len(RED)},
        "green": {"expected": "pass on all", "passed_count": green_pass, "total": len(GREEN),
                  "passed": green_pass == len(GREEN)},
        "instrument_self_check": self_check,
        "non_tautological": red_hits == len(RED) and green_pass == len(GREEN),
        "verdict": verdict,
    }
    (out / "red_green.json").write_text(
        json.dumps(red_green, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    fixture = {
        "inputs": {
            "event/terminal_txn.py": _sha(Path(_MODULE_DIR) / "event" / "terminal_txn.py"),
            "session/router.py": _sha(Path(_MODULE_DIR) / "session" / "router.py"),
            "session/test_tx4_scope_static.py": _sha(Path(__file__)),
        },
        "env": {"python": sys.version.split()[0], "mode": "in-process static; temp control sqlite only for node control"},
        "tx4_classification": {
            "route_kind_supported": ["node", "subtree", "set"],
            "route_kind_rejected": [],
            "classification": facts["route"]["classification"],
            "note": "route node/subtree/set = 受理面接线（W15）；非法 scope 仍显式 TX_INVALID_SCOPE。",
        },
        "note": "不依赖 dev / 真实核 / 桥；纯函数 + 进程内 router；finally 清理 temp。",
    }
    (out / "fixture.json").write_text(
        json.dumps(fixture, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    (out / "tx4_static_result.json").write_text(
        json.dumps({"schema_version": "1.0.0", "verdict": verdict,
                    "red": f"{red_hits}/{len(RED)}", "green": f"{green_pass}/{len(GREEN)}",
                    "instrument_ok": instrument_ok, "wall_actual_s": round(wall_s, 3)},
                   ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    return verdict


def run(out: Path | None = None) -> int:
    if out is None:
        ap = argparse.ArgumentParser()
        ap.add_argument("--out", required=True)
        out = Path(ap.parse_args().out)
    out.mkdir(parents=True, exist_ok=True)

    start = time.monotonic()
    watchdog = _arm_watchdog()
    try:
        heartbeat("start")
        facts = _collect_facts()
        heartbeat("collected")
        rows, red_hits, green_pass = _evaluate(facts)
        heartbeat("evaluated", {"red": red_hits, "green": green_pass})
        wall = time.monotonic() - start
        verdict = _write_evidence(out, facts, rows, red_hits, green_pass, wall)
        heartbeat("done", {"verdict": verdict})
        print(json.dumps({"case": "TX4-STATIC", "verdict": verdict,
                          "red": f"{red_hits}/{len(RED)}", "green": f"{green_pass}/{len(GREEN)}",
                          "wall_s": round(wall, 3)}, ensure_ascii=False))
        return 0 if verdict == "PASS" else 1
    finally:
        watchdog.cancel()


# --------------------------------------------------------------------------- pytest


def test_tx4_scope_static_red_green():
    """模块 i 回归资产：纯函数 + 路由静态分类（红先证 + 正向）。"""
    watchdog = _arm_watchdog()
    try:
        facts = _collect_facts()
        rows, red_hits, green_pass = _evaluate(facts)
    finally:
        watchdog.cancel()
    failures = [row for row in rows if not row["passed"]]
    assert not failures, json.dumps(failures, ensure_ascii=False, indent=2)[:4000]
    assert red_hits == len(RED)
    assert green_pass == len(GREEN)


def test_tx4_route_subtree_set_wired_static():
    """路由层 subtree/set 已接线（受理面）：202 + 解析 targets；非法/过期边界仍显式。"""
    facts = _collect_facts()
    route = facts["route"]
    assert route["classification"] == "WIRED(acceptance_surface)"
    assert route["subtree_code"] == "TX_ACCEPTED"
    assert route["set_code"] == "TX_ACCEPTED"
    assert route["subtree_txn"] and route["set_txn"]
    assert route["subtree_targets"] == sorted([SID, CHILD])
    assert route["set_targets"] == sorted([SID, CHILD])
    assert route["wired_store_created"] is True
    assert route["node_code"] == "TX_ACCEPTED"  # 控件：node 路径确实被观测到


def main() -> int:
    return run()


if __name__ == "__main__":
    raise SystemExit(main())
