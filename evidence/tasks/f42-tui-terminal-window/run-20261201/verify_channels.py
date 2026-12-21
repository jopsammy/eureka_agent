"""f42 T1-V V2 red-before-green: assert the 7 IPC channel literals are identical
between the main-process EUREKA_TUI_CHANNELS and the preload eurekaTui surface.

Usage:
  python verify_channels.py green   # positive assertion (expect rc=0)
  python verify_channels.py red     # counterfactual (expect AssertionError / rc!=0)

Judged sets:
  - main file: all eureka-tui:* literals
  - preload file: all eureka-tui:* literals
  - preload getInfo.channels block: key set + literal set
All three must equal the contract 7-element set.
RED = expected set intentionally omits eureka-tui:exit (counterfactual).
"""
import re
import sys

ROOT = r"D:\eureka_agent\cherry-studio-v1.9"
MAIN = ROOT + r"\src\main\services\EurekaTuiLauncher.ts"
PRELOAD = ROOT + r"\src\preload\index.ts"

CONTRACT = {
    "preview": "eureka-tui:preview",
    "spawn": "eureka-tui:spawn",
    "kill": "eureka-tui:kill",
    "input": "eureka-tui:input",
    "resize": "eureka-tui:resize",
    "data": "eureka-tui:data",
    "exit": "eureka-tui:exit",
}
CONTRACT_KEYS = set(CONTRACT.keys())
CONTRACT_LITS = set(CONTRACT.values())


def read(p):
    with open(p, encoding="utf-8") as f:
        return f.read()


def lits(text):
    return set(re.findall(r"eureka-tui:[a-z]+", text))


def main():
    mode = (sys.argv[1] if len(sys.argv) > 1 else "green").strip().lower()

    main_set = lits(read(MAIN))
    pre_set = lits(read(PRELOAD))

    m = re.search(r"channels:\s*\{([^}]*eureka-tui:preview[^}]*)\}", read(PRELOAD))
    assert m is not None, "preload getInfo.channels block (with eureka-tui:preview) not found"
    block = m.group(1)
    chan_lits = lits(block)
    chan_keys = set(re.findall(r"(\w+):\s*'eureka-tui:", block))

    if mode == "red":
        expected_lits = CONTRACT_LITS - {"eureka-tui:exit"}
        expected_keys = CONTRACT_KEYS - {"exit"}
        print("RED mode: expected set intentionally omits eureka-tui:exit (counterfactual)")
    else:
        expected_lits = CONTRACT_LITS
        expected_keys = CONTRACT_KEYS
        print("GREEN mode: expected set = contract 7-element set")

    print("main_set      =", sorted(main_set))
    print("preload_set   =", sorted(pre_set))
    print("getInfo.lits  =", sorted(chan_lits))
    print("getInfo.keys  =", sorted(chan_keys))
    print("expected_lits =", sorted(expected_lits))

    assert main_set == expected_lits, "main_set != expected_lits"
    assert pre_set == expected_lits, "preload_set != expected_lits"
    assert chan_lits == expected_lits, "getInfo.channels literals != expected"
    assert chan_keys == expected_keys, "getInfo.channels key set != expected"
    assert len(chan_keys) == len(expected_keys), "getInfo.channels key count mismatch"

    print("PASS: main / preload / getInfo.channels match contract")
    return 0


if __name__ == "__main__":
    sys.exit(main())
