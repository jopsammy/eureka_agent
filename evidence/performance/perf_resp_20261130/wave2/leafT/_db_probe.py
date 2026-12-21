#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""只读检查 truth_eureka.db 事件表结构与最近事件类型（不改任何东西）。"""
import sqlite3, json

DB = r"D:\eureka_agent\modules\模块i_EurekaProkaryon\data\truth_eureka.db"
c = sqlite3.connect("file:" + DB + "?mode=ro", uri=True)
print("TABLES:")
for r in c.execute("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name"):
    print(" ", r[0])
print("\nEVENT COLS:")
for r in c.execute("PRAGMA table_info(event)"):
    print(" ", r[1], r[2])
print("\nRECENT TYPES (last 4000):")
for r in c.execute("SELECT type, count(*) FROM (SELECT type FROM event ORDER BY seq DESC LIMIT 4000) GROUP BY type ORDER BY 2 DESC"):
    print(" ", r[0], r[1])
print("\nSAMPLE session.created row:")
for r in c.execute("SELECT * FROM event WHERE type='session.created' ORDER BY seq DESC LIMIT 1"):
    print(" ", r)
