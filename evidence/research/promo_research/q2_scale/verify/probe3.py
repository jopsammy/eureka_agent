#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import os
ROOT = r"D:\eureka_agent"
tr = os.path.join(ROOT, "test_reports")

total_files = 0
md_dirs_all = 0
md_dirs_filtered = 0
EXCL_SUBSTR = ("instances", "userdata", "frames", ".git", "__pycache__", ".pytest_cache")
for dp, dn, fn in os.walk(tr):
    total_files += len(fn)
    has_md = any(f.lower().endswith(".md") for f in fn)
    if has_md:
        md_dirs_all += 1
        low = dp.lower().replace("\\", "/")
        if not any(s in low for s in EXCL_SUBSTR):
            md_dirs_filtered += 1

print("test_reports total files:", total_files)
print("dirs with >=1 .md (all):", md_dirs_all)
print("dirs with >=1 .md (excl instances/userdata/frames/.git/__pycache__/.pytest_cache):", md_dirs_filtered)

# also top-level dirs count (all + excluding infra)
top = [d for d in os.listdir(tr) if os.path.isdir(os.path.join(tr, d))]
infra = {".pytest_cache", "__pycache__", "_harness", "lib", "logs", "instances", "runs"}
print("top dirs all:", len(top), "| run dirs(excl infra):", len([d for d in top if d not in infra]))
