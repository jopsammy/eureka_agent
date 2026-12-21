# -*- coding: utf-8 -*-
import io

p = r"D:\eureka_agent\test_reports\guardian_land\live2\w4_acceptance.py"
s = io.open(p, encoding="utf-8").read()
expect_mod = "\u6a21\u57570_\u6838\u9002\u914d\u5c42"
expect_pro = "\u6a21\u5757i_EurekaProkaryon"
print("contains module pkg:", expect_mod in s)
print("contains prokaryon dir:", expect_pro in s)
import os
print("dir exists:", os.path.isdir(os.path.join(r"D:\eureka_agent\modules", expect_mod)))
print("pro dir exists:", os.path.isdir(os.path.join(r"D:\eureka_agent\modules", expect_pro)))
