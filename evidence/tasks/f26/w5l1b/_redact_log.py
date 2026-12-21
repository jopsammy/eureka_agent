# -*- coding: utf-8 -*-
"""Redact secrets from our own launcher evidence log (no secret values retained)."""
import io
import re

p = r"D:\eureka_agent\test_reports\f26\w5l1b\dev45b_launcher_stdout.log"
s = io.open(p, encoding="utf-8", errors="replace").read()
before_cs = len(re.findall(r"cs-sk-[A-Za-z0-9]+", s))
before_sk = len(re.findall(r"sk-[A-Za-z0-9]{20,}", s))
s = re.sub(r"cs-sk-[A-Za-z0-9]+", "cs-sk-***REDACTED***", s)
s = re.sub(r"sk-[A-Za-z0-9]{20,}", "sk-***REDACTED***", s)
io.open(p, "w", encoding="utf-8").write(s)
print({"cs_sk_redacted": before_cs, "sk_redacted": before_sk})
