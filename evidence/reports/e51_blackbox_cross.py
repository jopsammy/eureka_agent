# -*- coding: utf-8 -*-
"""E51-b 被动分析：全部在盘 blackbox 导出包 rendererProbe longTask 横向对比（只读）。

产出：SB7+/e51/e51b_blackbox_longtask_cross.json
I7 发生性证明：逐包记录 snapshot.json 行数 + rendererProbe 键在场性 + 提取字段全集。
"""
import io
import json
from datetime import datetime
from pathlib import Path

ROOT = Path(r'd:\eureka_agent')
PACKS = [
    ROOT / 'blackbox_20260929_133645',
    ROOT / 'blackbox_20260930_124505',
    ROOT / r'evidence\T9N\e25\export\blackbox_20260929_191048',
    ROOT / r'evidence\T9N\e28\blackbox_export\blackbox_20260929_195013',
    ROOT / r'evidence\T9N\e28\blackbox_export\blackbox_20260929_195044',
] + sorted((ROOT / r'evidence\T9N\e31\export_final').glob('blackbox_*')) \
  + sorted((ROOT / r'evidence\T9N\e31\export_no_submit').glob('blackbox_*')) \
  + sorted((ROOT / r'evidence\T9N\e31\channel_b\export_final_fail').glob('blackbox_*'))

OUT = ROOT / r'.trae\documents\f14-session-abstraction\evidence\SB7+\e51\e51b_blackbox_longtask_cross.json'
FIELDS = ['asOfMs', 'visibility', 'longTaskCount', 'longTaskMaxMs', 'elDelayP50Ms',
          'elDelayP99Ms', 'messageCount', 'activeSessionId', 'blankSuspected']

rows = []
skipped = []
for pack in PACKS:
    snap = pack / 'snapshot.json'
    if not snap.exists():
        skipped.append({'pack': str(pack), 'why': 'no snapshot.json'})
        continue
    try:
        d = json.loads(snap.read_text(encoding='utf-8'))
    except Exception as e:  # noqa: BLE001
        skipped.append({'pack': str(pack), 'why': f'parse error: {e}'})
        continue
    rp = d.get('rendererProbe') or {}
    meta = d.get('meta') or {}
    lines = len(snap.read_text(encoding='utf-8').splitlines())
    rows.append({
        'pack': pack.name,
        'snapshot_lines': lines,               # I7: 发生性证明（文件行数）
        'rendererProbe_keys': sorted(rp.keys()),
        'meta_uptimeMs': meta.get('uptimeMs'),
        'meta_schemaVersion': meta.get('schemaVersion'),
        'capturedAt_local': datetime.fromtimestamp(meta.get('capturedAtMs', 0) / 1000).strftime('%m-%d %H:%M:%S'),
        **{k: rp.get(k, '__absent__') for k in FIELDS},
    })

# 汇总表（控制台可读形态）
print(f"{'pack':<34}{'cap_local':<15}{'uptime_s':>9}{'ltCnt':>7}{'maxMs':>7}{'p50':>6}{'p99':>6}{'msgCnt':>7}  vis")
for r in rows:
    up = r['meta_uptimeMs']
    up_s = round(up / 1000) if isinstance(up, (int, float)) else '-'
    print(f"{r['pack']:<34}{r['capturedAt_local']:<15}{str(up_s):>9}{str(r['longTaskCount']):>7}"
          f"{str(r['longTaskMaxMs']):>7}{str(r['elDelayP50Ms']):>6}{str(r['elDelayP99Ms']):>6}"
          f"{str(r['messageCount']):>7}  {r['visibility']}")

OUT.parent.mkdir(parents=True, exist_ok=True)
OUT.write_text(json.dumps({'rows': rows, 'skipped': skipped, 'fields': FIELDS,
                           'pack_count': len(PACKS), 'extracted': len(rows)},
                          ensure_ascii=False, indent=2), encoding='utf-8')
print(f'\nwritten: {OUT}  (extracted {len(rows)}/{len(PACKS)} packs, skipped {len(skipped)})')
