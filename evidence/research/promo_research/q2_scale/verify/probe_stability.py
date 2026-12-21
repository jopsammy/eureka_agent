#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import os, time
ROOT = r"D:\eureka_agent"
EXCL = {"node_modules","dist","out","build","target",".next",".git","__pycache__",".pytest_cache"}
SRC = {".py",".ts",".tsx",".js",".mjs",".cjs",".rs"}

def countpass():
    f = 0
    for dp, dn, fn in os.walk(os.path.join(ROOT, "modules")):
        dn[:] = [d for d in dn if d not in EXCL]
        for x in fn:
            if os.path.splitext(x)[1].lower() in SRC:
                f += 1
    return f

print("pass1", countpass())
print("pass2", countpass())

now = time.time()
recent = []
for dp, dn, fn in os.walk(os.path.join(ROOT, "modules")):
    dn[:] = [d for d in dn if d not in EXCL]
    for x in fn:
        if os.path.splitext(x)[1].lower() in SRC:
            p = os.path.join(dp, x)
            try:
                m = os.path.getmtime(p)
            except Exception:
                continue
            if now - m < 1800:
                recent.append((round((now - m) / 60, 1), os.path.splitext(x)[1].lower(), os.path.relpath(p, ROOT)))
print("modified <30min:", len(recent))
for r in sorted(recent)[:30]:
    print("   %.1fmin %s %s" % r)
