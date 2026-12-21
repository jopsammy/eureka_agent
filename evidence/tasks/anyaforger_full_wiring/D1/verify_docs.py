# -*- coding: utf-8 -*-
import os, re
d = r'D:\eureka_agent\.trae\documents'
docs = ['20261215_模块17_anyaforger全面接线.md', '20261215_模块17_anyaforger契约与写面.md',
        '20261215_模块17_anyaforger核心实现.md', '20261215_模块0_u0桥comm契约接线.md',
        '20261215_模块0_守护统一与f34退役.md', '20261215_模块0_Cherry主进程canonical状态对齐.md',
        '20261215_模块8_Cherry渲染canonical状态对齐.md', '20261215_模块12_canonical状态消费对齐.md',
        '20261215_模块10_黑盒canonical词汇对齐.md', '20261215_模块i_K1a内核状态读面四轴.md',
        '20261215_模块i_K1b读模型投影契约对齐.md', '20261215_模块i_K2执行器策略统一与父接口.md']
for f in docs:
    t = open(os.path.join(d, f), encoding='utf-8').read()
    st = re.search(r'status:\s*"([^"]+)"', t).group(1)
    print(f, '| status=', st, '| D1mark=', ('D1 收口补充（2026-12-15）' in t), '| ch5=', ('第五章' in t))
c = 0
for f in os.listdir(d):
    if f.endswith('.md'):
        t = open(os.path.join(d, f), encoding='utf-8', errors='replace').read()
        if '2026-12-15 更新指针（anyaforger-full-wiring）' in t:
            c += 1
print('old pointer docs:', c)
p0 = open(r'D:\eureka_agent\test_reports\anyaforger_full_wiring\P0\contract_proposal.md', encoding='utf-8').read()
print('P0 status line:', '已落盘（Geass 2026-12-15）' in p0)
# check tail of zongdang
t = open(os.path.join(d, '20261215_模块17_anyaforger全面接线.md'), encoding='utf-8').read()
print('zongdang placeholder gone:', '待实现与验证完成后填写' not in t)
print('zongdang len:', len(t))
ar = open(r'D:\eureka_agent\test_reports\anyaforger_full_wiring\audit_reconciliation.md', encoding='utf-8').read()
import re as _re
print('audit O/S/B-C/C-C/D rows:', len(_re.findall(r'^\| O\d+ \|', ar, _re.M)),
      len(_re.findall(r'^\| S\d+ \|', ar, _re.M)),
      len(_re.findall(r'^\| B-C\d+ \|', ar, _re.M)),
      len(_re.findall(r'^\| C-C\d+ \|', ar, _re.M)),
      len(_re.findall(r'^\| \d+ \|', ar, _re.M)))
