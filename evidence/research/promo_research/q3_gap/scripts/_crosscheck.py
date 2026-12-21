# -*- coding: utf-8 -*-
"""Two quick cross-checks:
 1) question calls by session directory (main root vs test subdirs)
 2) regex-probe rate on the 200-message sample vs manual coding
"""
import sqlite3, os, json, collections, re, csv

def ro(name):
    db = os.path.expanduser('~\\.local\\share\\opencode\\' + name)
    con = sqlite3.connect('file:%s?mode=ro' % db.replace('\\', '/'), uri=True, timeout=120)
    con.execute('PRAGMA query_only=1')
    return con

print('--- question calls by directory ---')
dirs = collections.Counter()
for name in ['opencode-dev.db', 'opencode.db']:
    con = ro(name); cur = con.cursor()
    q = ("SELECT s.directory FROM part p JOIN session s ON p.session_id=s.id "
         "WHERE s.directory LIKE 'D:/eureka_agent%' AND p.data LIKE '%\"tool\":\"question\"%'")
    for (d,) in cur.execute(q):
        dirs[d] += 1
    con.close()
for d, c in dirs.most_common(15):
    print('%5d  %s' % (c, d))

print('\n--- regex probe rate on 200 sample ---')
PROBE = re.compile(r'(nonce=|F02[A-Z]|f13[_-]|F13|请只回复|逐字输出|ping -n|数到|负载轮|收口探测轮|治理回传|并发压力测试|分布式系统的一致性模型|渲染管线的各个阶段|内存分配器|任务调度器|时序数据库|网络拥塞控制|编译器优化|日志系统的结构性|请严格按以下步骤|请严格按顺序执行|请严格按下面|F20B63|F21|W5X|W5G|F4F|T9-E31|tool list|原样列出你当前可用)')
rows = []
with open(r'D:\eureka_agent\test_reports\promo_research\q3_gap\out\sample_user_msgs.tsv', encoding='utf-8') as f:
    next(f, None)
    for line in f:
        p = line.rstrip('\n').split('\t', 3)
        if len(p) >= 4:
            rows.append(p[3])
hits = sum(1 for t in rows if PROBE.search(t))
print('n', len(rows), 'regex-probe', hits, 'regex-real', len(rows) - hits,
      '=> regex real rate %.1f%%' % (100 * (len(rows) - hits) / len(rows)))
print('manual real rate = 25.0% (50/200)')
