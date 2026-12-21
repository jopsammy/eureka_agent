import json
import subprocess
import sys
import time
from datetime import datetime

MAX_ATTEMPTS = 60
INTERVAL_S = 120
LOG = "gate_wait_log.jsonl"


def main():
    opened = False
    with open(LOG, "a", encoding="utf-8") as log:
        for i in range(1, MAX_ATTEMPTS + 1):
            ts = datetime.now().isoformat(timespec="seconds")
            p = subprocess.run(
                [sys.executable, "-X", "utf8", "p4_smoke.py", "--check-only"],
                capture_output=True,
                text=True,
            )
            try:
                data = json.loads(p.stdout)
            except Exception:
                data = {}
            rec = {
                "ts": ts,
                "attempt": i,
                "rc": p.returncode,
                "reasons": data.get("reasons"),
                "free_mem_mb": data.get("free_mem_mb"),
                "busy_ports": data.get("busy_ports"),
            }
            log.write(json.dumps(rec, ensure_ascii=False) + "\n")
            log.flush()
            print(json.dumps(rec, ensure_ascii=False), flush=True)
            if p.returncode == 0:
                print("GATE_OPEN", flush=True)
                opened = True
                break
            if i < MAX_ATTEMPTS:
                time.sleep(INTERVAL_S)
    if not opened:
        print("GATE_WAIT_EXHAUSTED", flush=True)
        sys.exit(3)
    sys.exit(0)


if __name__ == "__main__":
    main()
