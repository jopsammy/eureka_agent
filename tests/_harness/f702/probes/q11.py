"""SKELETON NOT RUNNABLE — F702 队列条目 Q-11 的 MDLT 探针骨架（authoring）。

来源：evidence/f702/findings/queue.json 条目 Q-11（face D）。
潜在：canonical 终态在 UI 侧无生产消费者；ingestKernelEvent 生产接线点位置未定（未归因）。
形态：纯静态（renderer 源码检索 who-calls + 接线点清单）；不起实例、不触网、不跑 live。
本文件仅声明链路、逐环判据占位与证据写盘位；不实现真实驱动，不宣称可跑。
正式执行一律经 tests/_harness/test_entry_adapter.py（参数见 f702/README.md）。
本骨架不 import 产品码、不触网、不起子进程、不起实例。
"""

PROBE_ID = "Q-11"
EVIDENCE_ROOT = "evidence/f702/queue/q11"
CANONICAL_EVIDENCE = ["preflight.json", "selfcheck.json", "result.json",
                      "phases.jsonl", "time_wall.json", "red_first.json"]
RED_FIRST = "red_first.json"

# —— 端到端链（逐环；run 期各环写 checks 键） ——
CHAIN = [
    "P0 前置（只读）：renderer 源码可检索 + ingestKernelEvent 定义存在性",
    "环1：静态检索 ingestKernelEvent 的定义与调用点（file:line）",
    "环2：判定是否存在生产消费者（排除测试桩）",
    "环3：接线点清单输出（候选位置枚举）",
    "环4：接线点是否落 R15 未列文件（若是 → 闸门包，不越权改）",
]

# —— 逐环判据（占位；run 期由执行者钉消费方 schema，禁手写漂移签名） ——
def check_p0_preflight(ctx):    raise NotImplementedError("SKELETON")
def check_p1_drive(ctx):        raise NotImplementedError("SKELETON")
def check_p2_judge(ctx):        raise NotImplementedError("SKELETON")
def check_red_first(ctx):       raise NotImplementedError("SKELETON")  # RED 期望 AssertionError + GREEN

# —— 证据写盘位（run 期实现；文件名 == manifest.evidence） ——
def write_evidence_dir(stamp, pid):  # -> <EVIDENCE_ROOT>/<stamp>_<pid>__<PROBE_ID>/
    raise NotImplementedError("SKELETON")
def write_json(path, obj):           raise NotImplementedError("SKELETON")
def append_phase(phase, t0, t1, note): raise NotImplementedError("SKELETON")

def main(argv=None):
    """SKELETON：仅打印自身身份与接线提示，不执行任何驱动。"""
    print("SKELETON", PROBE_ID, "NOT_RUNNABLE")
    return 0  # 非产品结论；真实 verdict 由 run 期脚本产出

if __name__ == "__main__":
    raise SystemExit(main())
