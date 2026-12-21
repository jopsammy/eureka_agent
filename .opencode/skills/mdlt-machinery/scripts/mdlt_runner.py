# -*- coding: utf-8 -*-
"""F41 MDLT 标准运行器（**唯一正本**；2026-11-20 自 evidence/f41/adoption/mdlt_runner.py 迁移）：把 `--mdlt-gate hard` + `--manifest` 成对设为
**执行者默认**，而不改适配器内置默认（见 hard_default.md §二/§三）。

用法（默认 hard）：
  python .opencode/skills/mdlt-machinery/scripts/mdlt_runner.py --recipe eureka_toggle_live \
      --script <probe.py> [--script-arg ...] --case-id <ID> \
      --evidence-dir <run-scoped-dir> --case-timeout-s 120 --whole-timeout-s 120

规则：
- 未显式给 `--mdlt-gate` 时强制 `hard`；显式 `off`/`warn` 必须同时给
  `--allow-gate-override <reason>`（登记在账本 notes，不允许静默降档）。
- `--manifest` 未给时按 `--recipe` 解析到
  `.opencode/skills/mdlt-machinery/references/manifests/<recipe>.md`；
  解析不到 → 直接以适配器语义 BLOCKED（不伪造 manifest）。
- `--dry-run` 只打印将要执行的 argv（用于验收「默认 hard 成对」），不执行。
- 本脚本不判语义（适配器不是 oracle）；四值仍由 case 脚本 + 判据文件负责。
- `--ensure-binding`（配 `--offset N`）开跑前做 provider/model 绑定自检；失败即 `BLOCKED`，不 spawn。
- `--runbook-version` **默认不传**（不写死版本）：由适配器按 `runbook.md` 首行解析；仅在明确要覆盖时才显式给出。
- 旧路径 `evidence/f41/adoption/mdlt_runner.py` 仅为**转发壳**（保留既有证据可复跑）。
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys

_THIS_DIR = os.path.dirname(os.path.abspath(__file__))


def _find_repo_root(start):
    """向上找含 `tests/_harness/test_entry_adapter.py` 的目录（迁移后不再依赖固定层级）。"""
    cur = start
    for _ in range(8):
        if os.path.isfile(os.path.join(cur, "tests", "_harness", "test_entry_adapter.py")):
            return cur
        parent = os.path.dirname(cur)
        if parent == cur:
            break
        cur = parent
    return os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(start))))


ROOT = _find_repo_root(_THIS_DIR)
sys.path.insert(0, _THIS_DIR)  # 同目录 mdlt_lib（provider 绑定自检）
ADAPTER = os.path.join(ROOT, "tests", "_harness", "test_entry_adapter.py")
MANIFEST_DIR = os.path.join(ROOT, ".opencode", "skills", "mdlt-machinery", "references", "manifests")
CONFIG = os.path.join(_THIS_DIR, "gate_default.json")          # 唯一正本：与本脚本同目录
LEGACY_CONFIG = os.path.join(ROOT, "evidence", "f41", "adoption", "gate_default.json")  # 历史冻结件（只读）


def build_argv(ns):
    argv = [sys.executable, ADAPTER]
    argv += ["--mdlt-gate", ns.mdlt_gate]
    if ns.manifest:
        argv += ["--manifest", ns.manifest]
    if ns.script:
        for s in ns.script:
            argv += ["--script", s]
    for a in ns.script_arg:
        argv += ["--script-arg", a]
    for c in ns.case_id:
        argv += ["--case-id", c]
    if ns.evidence_dir:
        argv += ["--evidence-dir", ns.evidence_dir]
    if ns.json_out:
        argv += ["--json-out", ns.json_out]
    argv += ["--case-timeout-s", str(ns.case_timeout_s), "--whole-timeout-s", str(ns.whole_timeout_s)]
    if ns.runbook_version:
        argv += ["--runbook-version", ns.runbook_version]
    return argv


def main(argv=None):
    p = argparse.ArgumentParser(add_help=True)
    p.add_argument("--recipe", default="eureka_toggle_live")
    p.add_argument("--manifest", default=None)
    p.add_argument("--mdlt-gate", default=None, choices=["off", "warn", "hard"])
    p.add_argument("--allow-gate-override", default=None, metavar="REASON")
    p.add_argument("--script", action="append", default=[])
    p.add_argument("--script-arg", action="append", default=[])
    p.add_argument("--case-id", action="append", default=[])
    p.add_argument("--evidence-dir", default=None)
    p.add_argument("--json-out", default=None)
    p.add_argument("--case-timeout-s", type=float, default=120.0)
    p.add_argument("--whole-timeout-s", type=float, default=120.0)
    p.add_argument("--runbook-version", default=None,
                   help="缺省不传：由适配器按 runbook 首行解析（source=runbook_head）；仅在需要覆盖时显式给出")
    p.add_argument("--ensure-binding", action="store_true",
                   help="开跑前做 provider/model 绑定自检（需 --offset 或 --user-data）；失败即 BLOCKED，不 spawn")
    p.add_argument("--offset", type=int, default=None, help="实例 offset（--ensure-binding 用）")
    p.add_argument("--user-data", default=None, help="实例 userData 目录（覆盖 --offset 推导）")
    p.add_argument("--binding-probe", default=None, metavar="PATH",
                   help="测试/离线注入：JSON 文件 {\"ok\":true,\"agents\":[{\"type\":\"eureka\",\"model\":\"...\"}]}（替代只读 HTTP）")
    p.add_argument("--dry-run", action="store_true")
    ns, forwarded = p.parse_known_args(argv)

    # ---- --ensure-binding：独立模式（无需 --script/--recipe）；退出码 0/2/3 ----
    if ns.ensure_binding:
        if ns.offset is None and not ns.user_data:
            sys.stderr.write("ARG_ERROR: --ensure-binding 需要 --offset 或 --user-data\n")
            return 3
        if ns.offset is not None and (not isinstance(ns.offset, int) or ns.offset < 0):
            sys.stderr.write("ARG_ERROR: --offset 必须是非负整数\n")
            return 3
        probe = None
        if ns.binding_probe:
            try:
                with open(ns.binding_probe, "r", encoding="utf-8-sig") as fh:
                    probe = json.load(fh)
            except Exception as exc:  # noqa: BLE001
                sys.stderr.write("ARG_ERROR: --binding-probe 读取失败（%s）\n" % type(exc).__name__)
                return 3
        try:
            import mdlt_lib
        except Exception as exc:  # noqa: BLE001
            sys.stderr.write("BLOCKED(binding_check_unavailable): %s\n" % type(exc).__name__)
            return 2
        instance = {"offset": ns.offset, "user_data_dir": ns.user_data, "binding_probe": probe}
        binding = mdlt_lib.ensure_provider_binding(instance)
        if not ns.script:
            print(json.dumps(binding, ensure_ascii=False, sort_keys=True))
            return 0 if binding.get("ok") else 2
        if not binding.get("ok"):
            sys.stderr.write("BLOCKED(%s): %s\n" % (binding.get("blocked_code"), binding.get("remediation")))
            return 2
        print("binding ok: action=%s model=%s" % (
            binding.get("action"), (binding.get("binding") or {}).get("model_id")))

    if ns.mdlt_gate is None:
        ns.mdlt_gate = "hard"
    elif ns.mdlt_gate != "hard" and not ns.allow_gate_override:
        sys.stderr.write(
            "REFUSED: 标准运行器默认 hard；显式降档需 --allow-gate-override <reason>（须记入账本 notes）。\n")
        return 2
    if ns.manifest is None:
        ns.manifest = os.path.join(MANIFEST_DIR, ns.recipe + ".md")
    if forwarded:
        sys.stderr.write("WARN: 未识别的参数已原样转发：%r\n" % (forwarded,))
        extra = forwarded
    else:
        extra = []

    argv_final = build_argv(ns) + extra
    if ns.dry_run:
        print(" ".join(argv_final))
        return 0
    if not os.path.exists(ADAPTER):
        sys.stderr.write("BLOCKED(adapter_not_found): %s\n" % ADAPTER)
        return 2
    rc = subprocess.call(argv_final)
    return rc


if __name__ == "__main__":
    sys.exit(main())
