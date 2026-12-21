# -*- coding: utf-8 -*-
"""T9-N6d：保留 v3（副本 + 更正注记）+ SHA presnap/postsnap 对照件。"""
import json
from pathlib import Path

B = Path(r'd:\eureka_agent\evidence\T9N\e29\beta')

# 1) 保留 v3（当前 replay_matrix.json 即 v3）→ replay_matrix_v3.json + 更正注记
v3 = json.loads((B / 'replay_matrix.json').read_text(encoding='utf-8'))
v3['_correction'] = {
    'superseded_by': 'replay_matrix.json（v4，T9-N6d）',
    'note': 'v3 = T9-N6b 态（可达项达 ≥4 部分未达标，实际 3）。v4 在 #1/#4 补面后重判。本副本保留原文不改。'
}
(B / 'replay_matrix_v3.json').write_text(json.dumps(v3, ensure_ascii=False, indent=2), encoding='utf-8')

# 2) SHA 对照
pre = json.loads((B / 't9n6d_public_presnap_sha256.json').read_text(encoding='utf-8'))['files']
post = json.loads((B / 't9n6d_public_postsnap_sha256.json').read_text(encoding='utf-8'))['files']
changed = sorted([k for k in pre if pre[k] != post.get(k)])
cmp = {
    'batch': 'T9-N6d',
    'presnap_file': 't9n6d_public_presnap_sha256.json',
    'postsnap_file': 't9n6d_public_postsnap_sha256.json',
    'changed_files': changed,
    'unchanged_files': sorted([k for k in pre if pre[k] == post.get(k)]),
    'detail': {k: {'pre': pre[k], 'post': post[k]} for k in changed}
}
(B / 't9n6d_public_sha_compare.json').write_text(json.dumps(cmp, ensure_ascii=False, indent=2), encoding='utf-8')
print(json.dumps(cmp, ensure_ascii=False, indent=2))
