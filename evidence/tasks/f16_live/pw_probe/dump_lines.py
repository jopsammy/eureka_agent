# -*- coding: utf-8 -*-
import sys
p = sys.argv[1]
needles = ['"id":4,', '"id":15,', '"id":11,', '"id":2,']
for line in open(p, encoding="utf-16"):
    if "pw:protocol" in line and "SEND" in line:
        for n in needles:
            if n in line:
                print(f"--- {n} ---")
                print(repr(line[:420]))
                break
