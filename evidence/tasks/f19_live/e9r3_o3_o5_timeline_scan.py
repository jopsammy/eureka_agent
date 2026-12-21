# O5 investigation sweep: timeline + DB activity around 2026-10-07 00:05~00:30 (+08:00)
import datetime
import os
import time

TZ_OFFSET = 8  # UTC+8; we print local mtimes directly via time.localtime

WINDOWS = [
    ("2026-10-07 00:05:00", "2026-10-07 00:20:00"),
    ("2026-10-07 00:20:00", "2026-10-07 00:35:00"),
]


def local_str(ts):
    return time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(ts))


def scan_dir(root, label, since_str="2026-10-06 22:30:00"):
    since = time.mktime(time.strptime(since_str, "%Y-%m-%d %H:%M:%S"))
    rows = []
    for dirpath, dirs, files in os.walk(root):
        for f in files:
            p = os.path.join(dirpath, f)
            try:
                st = os.stat(p)
            except OSError:
                continue
            if st.st_mtime >= since:
                rows.append((st.st_mtime, p, st.st_size))
    rows.sort()
    print("== %s (%d files since %s) ==" % (label, len(rows), since_str))
    for m, p, sz in rows:
        print(local_str(m), sz, p)
    print()


print("NOW:", local_str(time.time()))
print()
scan_dir(r"d:\eureka_agent\.trae\documents", ".trae/documents", "2026-10-06 22:30:00")
scan_dir(r"d:\eureka_agent\test_reports", "test_reports", "2026-10-06 23:30:00")
scan_dir(os.path.expanduser(r"~\.local\share\opencode\log"), "opencode log", "2026-10-06 23:00:00")
scan_dir(r"d:\eureka_agent\.trae\specs", ".trae/specs", "2026-10-06 23:00:00")
