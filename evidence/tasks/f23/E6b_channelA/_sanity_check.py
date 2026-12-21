# -*- coding: utf-8 -*-
import io, sys, os, re
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
ROOT = r'D:\eureka_agent\.eureka\skills'
files = {
 'S0-skill': os.path.join(ROOT,'S0-requirement-closure-structuring','SKILL.md'),
 'S0-ref': os.path.join(ROOT,'S0-requirement-closure-structuring','references','集群升级层.md'),
 'G-skill': os.path.join(ROOT,'S1-generating-multiple-schemes','SKILL.md'),
 'G-ref': os.path.join(ROOT,'S1-generating-multiple-schemes','references','集群升级层.md'),
 'M-skill': os.path.join(ROOT,'S1-merging-schemes','SKILL.md'),
 'M-ref': os.path.join(ROOT,'S1-merging-schemes','references','集群升级层.md'),
 'M4-skill': os.path.join(ROOT,'M4-tenstoneheartslaws','SKILL.md'),
}
for k, p in files.items():
    t = io.open(p, encoding='utf-8').read()
    m = re.match(r'^---\n(.*?)\n---\n', t, re.S)
    fm = m.group(1) if m else ''
    d = re.search(r'^description:\s*"(.*)"\s*$', fm, re.M)
    dlen = len(d.group(1)) if d else None
    print(f'{k}: desc_len={dlen} total={len(t)}')
print()
checks = [
 ('S0-ref 结构对齐检查+三分类', os.path.join(ROOT,'S0-requirement-closure-structuring','references','集群升级层.md'), ['结构对齐检查','缺口','漂移','冲突','M4-tenstoneheartslaws']),
 ('G-ref 分层', os.path.join(ROOT,'S1-generating-multiple-schemes','references','集群升级层.md'), ['顶层','中层语义级','工程落地级','语义对齐委派','自主决策分叉维度']),
 ('M-ref TSL', os.path.join(ROOT,'S1-merging-schemes','references','集群升级层.md'), ['TSL','M4-tenstoneheartslaws','显式逐条共识','未确认不算收束','分层回抛','顶层维度取舍']),
 ('M4 描述补', os.path.join(ROOT,'M4-tenstoneheartslaws','SKILL.md'), ['TSL，即「协同纪律」的缩写','AC 范式 v7 语境下 TSL 即指协同纪律']),
]
for name, p, keys in checks:
    t = io.open(p, encoding='utf-8').read()
    miss = [x for x in keys if x not in t]
    print(name, '->', 'OK' if not miss else ('MISS: '+str(miss)))
g = io.open(os.path.join(ROOT,'S1-generating-multiple-schemes','references','集群升级层.md'), encoding='utf-8').read()
print('old blanket clause absent:', '分叉维度未获人类认可不得拉起子代理' not in g)
rm = io.open(r'D:\eureka_agent\.eureka\README.md', encoding='utf-8').read()
print('README TSL:', '缩写 TSL，即「协同纪律」的缩写' in rm)
FORB = ['s0101','s0102','s0103','AskUserQuestion','TodoWrite','SearchCodebase','parallel-sub-agent','general_purpose_task','已解锁','三件套阶段','本批','（新增）','NotifyUser']
hits = []
for k, p in files.items():
    t = io.open(p, encoding='utf-8').read()
    for tok in FORB:
        if tok in t:
            hits.append(f'{k}:{tok}')
print('forbidden hits:', hits if hits else 'none')
