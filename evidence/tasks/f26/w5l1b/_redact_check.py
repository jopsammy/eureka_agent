# -*- coding: utf-8 -*-
import io
import re

p = r"D:\eureka_agent\test_reports\f26\w5l1b\dev45b_launcher_stdout.log"
lines = io.open(p, encoding="utf-8", errors="replace").read().splitlines()
for i in range(168, min(len(lines), 186)):
    s = lines[i]
    s = re.sub(r"sk-[A-Za-z0-9_-]+", "sk-***REDACTED***", s)
    s = re.sub(r'("apiKey"\s*:\s*")[^"]+', r"\1***REDACTED***", s)
    print(i + 1, s[:400])
