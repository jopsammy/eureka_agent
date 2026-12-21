# R15 round5 · 真实参数表（只读 --help 落盘）

## probe_r15_e14.py 关键参数（真实，非臆造）
--tier {single,chain,parent,deep,reload,tool-in-flight,multi-session,long-tail}
--samples N
--case-deadline-s S
--out-subdir DIR
--tag TAG
--instrument {on,off}          # 应用/探针 instrument（A0=on, A1=off）
--facts-flush-sync/--p1b-flush-sync/--terminal-channel/--facts-store/--skip-terminal-probe/--stable-nodes/--mirror-wake {on,off}
--entry-narrow/--render-narrow {on,off,unset}
--arm NAME=on|off             # repeatable
--frame-log PATH
--force-fallback
--frame-mode {all,terminal-only}
--quiescent {off,after-commit}
# 无 --cdp/--api/--offset；CDP 端口经 env R9_CDP_PORT / helper L 决定

## run_case 的 probe_args（run_e14.py:631）：R11_DEFAULTS 键 + (--tier single,--samples 1,--out-subdir <case>,--tag r15e14,--frame-log DEV_LOG,--case-deadline-s 100,--arm __eureka_r13_nplus=off)
## run_f40（:592）：python test_entry_adapter.py --script probe --script-arg k v ... --case-timeout-s 120 --whole-timeout-s 120 --step 30 --stall 30 --avail-floor 6144 --evidence-dir <EVIDENCE_ROOT>/<case>
## rc=2 真因：适配器 preflight BLOCKED(evidence_dir_not_unique)（EVIDENCE_ROOT/cXX 已存在非空 → 不 spawn）
