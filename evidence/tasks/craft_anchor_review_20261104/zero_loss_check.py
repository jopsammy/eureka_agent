import hashlib
import os

pre = r'D:\eureka_agent\test_reports\craft_anchor_review_20261104\pre_snapshot\10_机器活测与对账手册.md'
post = r'D:\eureka_agent\.trae\documents\工艺锚点族\10_机器活测与对账手册.md'
a = open(pre, encoding='utf-8').read()
b = open(post, encoding='utf-8').read()

start = a.index('- **（2026-10-01 增补·本实例事实）** 9333 为')
end = a.index('\n', start)
orig = a[start:end]
print('ORIG_BULLET_LEN', len(orig))
print('ARCHIVED_EXACT_PRESENT', orig in b)

start = a.index('- **（已实证现象）React 19 受控输入不被驱动**')
end = a.index('\n', start)
orig_react = a[start:end]
body = orig_react[2:]
print('ORIG_REACT_BULLET_LEN', len(orig_react))
print('REACT_OLD_BODY_EXACT_PRESENT', body in b)

keys = [
    'submission_events.jsonl', 'kernelChannel', 'Fetch.requestPaused', 'newest-first',
    'step-finish:tool-calls', 'evidence_faces', 'rollback_drill2.py',
    '9333 为 `index.ts:117` **硬编码、无环境变量口**',
    'EUREKA_CDP_PORT', 'sseClientBusy', 'X-Eureka-Idempotency-Key',
]
for k in keys:
    print('KEY', repr(k), 'PRE', a.count(k), 'POST', b.count(k))

print('PRE_SHA', hashlib.sha256(open(pre, 'rb').read()).hexdigest().upper())
print('POST_SHA', hashlib.sha256(open(post, 'rb').read()).hexdigest().upper())
print('PRE_BYTES', os.path.getsize(pre))
print('POST_BYTES', os.path.getsize(post))
print('PRE_CHARS', len(a))
print('POST_CHARS', len(b))
