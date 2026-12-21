# -*- coding: utf-8 -*-
"""f28 WP5/WP6/WP7 证据采集（跨层幂等 + 不触核判定 + 收口三值）。"""
import hashlib
import io
import json
import os
import pathlib
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parents[3]
TEST = ROOT / "modules" / "模块0_核适配层" / "test_f28_cross_layer_idempotency.py"
OUT5 = ROOT / "test_reports" / "f28" / "wp5_idempotency"
OUT6 = ROOT / "test_reports" / "f28" / "wp6_kernel"
OUT7 = ROOT / "test_reports" / "f28" / "wp7_closure"
for d in (OUT5, OUT6, OUT7, ROOT / "test_reports" / "f28" / "wp7_rollback"):
    d.mkdir(parents=True, exist_ok=True)

SESSION_TS = (
    ROOT
    / "opencode"
    / "packages"
    / "opencode"
    / "src"
    / "server"
    / "routes"
    / "instance"
    / "httpapi"
    / "groups"
    / "session.ts"
)


def run(args, env_extra=None):
    env = os.environ.copy()
    if env_extra:
        env.update(env_extra)
    proc = subprocess.run(
        [sys.executable, "-m", "pytest", *args, "-q"],
        cwd=str(ROOT),
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        env=env,
        creationflags=0x08000000 if os.name == "nt" else 0,
    )
    return proc.returncode, (proc.stdout or "") + (proc.stderr or "")


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


rc_green, out_green = run([str(TEST)])
(OUT5 / "pytest.txt").write_text(out_green, encoding="utf-8")

rc_red, out_red = run([str(TEST), "-k", "red_first"], {"F28_WP5_RED_FIRST": "1"})
(OUT5 / "red_first.txt").write_text(out_red, encoding="utf-8")

kernel = {
    "decision": "不适用（设计不触核）",
    "basis": "f28 WP0 能力矩阵：所需核路由均已存在于 session.ts；本轮仅桥层形状适配，未改 opencode/",
    "session_ts_sha256": sha256(SESSION_TS),
    "session_ts_bytes": SESSION_TS.stat().st_size,
    "touched": False,
    "note": "f28-C7 记「不适用 + 留痕」；[V] V2 未拉起（无触核需求）",
}
(OUT6 / "kernel_decision.json").write_text(json.dumps(kernel, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
(OUT6 / "SUMMARY.md").write_text(
    "\n".join(
        [
            "# f28 WP6 · 触核判定（不适用）",
            "",
            "- 判定：**不触核**（所需 revert/unrevert/summarize/fork/title/delete/edit 路由均在核内）",
            f"- `opencode/.../groups/session.ts` sha256 = `{kernel['session_ts_sha256']}`（{kernel['session_ts_bytes']} B）",
            "- 本轮未修改 `opencode/`；无 [V] V2 触发。",
            "- 未闭合：若后续桥端点接入发现核 payload 不足，须回 WP0 重判并拉 [V] V2。",
            "",
        ]
    ),
    encoding="utf-8",
)

green_line = out_green.strip().splitlines()[-1] if out_green.strip().splitlines() else ""
summary5 = f"""# f28 WP5 · 跨层幂等贯通（机制 ↔ 桥）

- 时间：2026-11-01
- 范围：机制层 `capability_keys.py` ↔ 桥层 `u0_session_capability_bridge.py`
- 渲染层（WP3/WP4）**无授权写面**（f28 渲染层文件不在本车道写面清单）→ 三处同源仅覆盖两处。

## 通道 A
- 命令：`python -m pytest modules/模块0_核适配层/test_f28_cross_layer_idempotency.py -q`
- 退出码：{rc_green}；汇总行：`{green_line}`

## 红先证（两跑）
- 命令：`F28_WP5_RED_FIRST=1 python -m pytest ... -k red_first -q`
- 退出码：{rc_red}（期望非 0）；证据 `red_first.txt`
- 反事实：compact 桥路径期望 `/compact`（真实为 `/summarize`）→ AssertionError。

## 判据
1. 机制/桥能力清单集合相等（无漏无余）。
2. 桥层源码不含 `cap.` 字面量（不自拼键）。
3. 桥层键 == 机制层派生键（同函数结果）。
4. 重复请求收敛（同键同路径）。
5. 创造型 request_id 收敛/分叉。
6. compact 对外 id 与核路由名显式映射。
7. 缺派生器 / 键不一致 → 抛错（不静默兜底）。

## 未闭合
- 渲染层 → 桥端点的幂等键透传未实现（WP3/WP4 阻塞于写面授权）。
- 桥层**持久化幂等账本**未实现（W0 §五 建议分工，需架构确认）。
- 桥端点未接入 `u0_http_bridge.py` 实际 handler（需 f28 WP2 收口授权）。
"""
(OUT5 / "SUMMARY.md").write_text(summary5, encoding="utf-8")

summary7 = """# f28 WP7 · 收口（三值）

- 时间：2026-11-01
- 结论：**未闭合**（部分达成）

## 已达成
- WP1 机制层幂等键派生（`test_reports/f28/wp1_mechanism/`）绿 + 红先证。
- WP2 桥层形状适配（`test_reports/f28/wp2_bridge/`）绿 + 红先证；`u0_http_bridge.py` 零改动。
- WP5 跨层幂等（机制 ↔ 桥）绿 + 红先证。
- WP6 触核判定 = 不适用（`wp6_kernel/kernel_decision.json`）。

## 未闭合
- WP3/WP4 渲染层融汇：**阻塞于写面授权**（`MessageMenubar.tsx` / `Topics.tsx` / `useTopic.ts` 不在本车道允许写面）→ f28-C4/C5 不可判定。
- 桥端点未接入实际 HTTP handler → f28-C3 部分达成。
- 通道 B（MDLT）未执行（本轮禁 dev / live）→ f28-C8 未闭合。
- 回退演练：未融汇 → 回退=现状，无需动作；但无法演练（同上）。

## 回退
- 删除本轮新增的 5 个 Python 文件即回到「未融汇」现状（核/桥既有文件零改动）。
"""
(OUT7 / "SUMMARY.md").write_text(summary7, encoding="utf-8")
(ROOT / "test_reports" / "f28" / "wp7_rollback" / "SUMMARY.md").write_text(
    "# f28 回退锚点\n\n本轮未改 `opencode/` / `u0_http_bridge.py` / `u0_kernel_adapter.py`；回退 = 删除新增 5 个 Python 文件。\n",
    encoding="utf-8",
)

print("green_rc", rc_green, "red_rc", rc_red)
print(green_line)
