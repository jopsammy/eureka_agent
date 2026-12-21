# -*- coding: utf-8 -*-
import os

d = r"D:\eureka_agent\.trae\documents"
for name in os.listdir(d):
    if name.startswith("20261120"):
        p = os.path.join(d, name)
        import datetime
        mt = datetime.datetime.fromtimestamp(os.path.getmtime(p))
        print(repr(name), mt)
