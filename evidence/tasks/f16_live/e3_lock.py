"""F16 E3 CDP 文件锁（与并行 subagent 共享单点观测面协议）。

协议（任务书 §一）：
- 页面交互型 CDP run 前先创建 cdp_run.lock（标识+时间戳+预计时长）。
- 锁已存在且新鲜（<10min）→ 等 15s 重试，最长等 10 分钟。
- 锁陈旧（>10min）→ 可破锁并记录。
- run 结束即删锁。
"""
import json
import os
import sys
import time

LOCK_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "cdp_run.lock")
FRESH_S = 600.0
RETRY_S = 15.0
MAX_WAIT_S = 600.0


def acquire(owner, expected_s, log=print):
    t0 = time.monotonic()
    broke_stale = None
    while True:
        try:
            fd = os.open(LOCK_PATH, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
            with os.fdopen(fd, "w", encoding="utf-8") as f:
                json.dump({"owner": owner, "ts": time.strftime("%Y-%m-%d %H:%M:%S"),
                           "epoch": time.time(), "expected_s": expected_s}, f)
            if broke_stale:
                log(f"lock: broke stale lock {broke_stale} then acquired")
            return True
        except FileExistsError:
            try:
                with open(LOCK_PATH, encoding="utf-8") as f:
                    info = json.load(f)
                age = time.time() - float(info.get("epoch", 0))
            except Exception:
                info, age = {"owner": "?", "epoch": 0}, FRESH_S + 1
            if age > FRESH_S:
                broke_stale = info
                try:
                    os.remove(LOCK_PATH)
                except OSError:
                    pass
                continue
            waited = time.monotonic() - t0
            if waited >= MAX_WAIT_S:
                log(f"lock: TIMEOUT after {waited:.0f}s waiting; holder={info}")
                return False
            log(f"lock: held by {info.get('owner')} age={age:.0f}s; retry in {RETRY_S:.0f}s (waited {waited:.0f}/{MAX_WAIT_S:.0f}s)")
            time.sleep(RETRY_S)


def release(log=print):
    try:
        os.remove(LOCK_PATH)
        log("lock: released")
    except FileNotFoundError:
        print("lock: WARN lock vanished before release (external removal?)", flush=True)
    except OSError as e:
        print(f"lock: release warn: {e}", file=sys.stderr, flush=True)
