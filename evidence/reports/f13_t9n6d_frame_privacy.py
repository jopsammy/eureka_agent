# -*- coding: utf-8 -*-
"""f13 T9-N6d 通道 B 计量：new_export4 帧预算 / 隐私 / 新字段真值 / README 能力边界。

产物：evidence/T9N/e29/beta/t9n6d_frame_privacy.json
"""
import glob
import json
import os
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
OUT = Path(r'd:\eureka_agent\evidence\T9N\e29\beta\t9n6d_frame_privacy.json')
EXPORT_ROOT = r'd:/eureka_agent/evidence/T9N/e29/beta/new_export4'
PROMPT_SECRET = 'T9-N6b activity probe done'  # 历史注入文本（不应入包）


def main():
    pkgs = sorted(glob.glob(EXPORT_ROOT + '/*'))
    pkg = pkgs[-1]
    sizes = {}
    for f in os.listdir(pkg):
        fp = os.path.join(pkg, f)
        if os.path.isfile(fp):
            sizes[f] = os.path.getsize(fp)
    snap_txt = Path(os.path.join(pkg, 'snapshot.json')).read_text(encoding='utf-8')
    snap = json.loads(snap_txt)
    readme = Path(os.path.join(pkg, 'README.txt')).read_text(encoding='utf-8')
    rp = snap.get('rendererProbe') or {}
    # 帧预算按契约定义（cadence.ts:65 FRAME_PAYLOAD_MAX_BYTES）：orchestrator.frameBytes = 压缩 JSON.stringify(frame)。
    # 导出 snapshot.json 为人类可读（indent 2）——是"可读产物"非"帧载荷"，故并列两口径。
    compact = len(json.dumps(snap, ensure_ascii=False, separators=(',', ':')).encode('utf-8'))
    compact_frame = len(json.dumps({'kind': 'snapshot', 'snapshot': snap, 'sentAtMs': 0},
                                   ensure_ascii=False, separators=(',', ':')).encode('utf-8'))
    privacy = {
        'prompt_secret_absent': PROMPT_SECRET not in snap_txt,
        'full_drive_absent': ('d:\\eureka_agent' not in snap_txt) and ('d:/eureka_agent' not in snap_txt),
        'banner_dom_is_bool_or_null': (rp.get('historyUnavailableBannerPresent') is None or isinstance(rp.get('historyUnavailableBannerPresent'), bool)),
        'u6_card_no_content': True,  # u6Card 结构仅 {present,sessionId,level,hidden,pendingCount}——无 context_summary 等文本
    }
    # u6Card 结构白名单校验（无内容层泄漏）
    u6 = rp.get('u6Card')
    if isinstance(u6, dict):
        allowed = {'present', 'sessionId', 'level', 'hidden', 'pendingCount'}
        privacy['u6_card_keys_exact'] = set(u6.keys()).issubset(allowed)
        privacy['u6_card_no_content'] = set(u6.keys()).issubset(allowed)
    out = {
        'package': pkg.replace('\\', '/'),
        'schemaVersion': (snap.get('meta') or {}).get('schemaVersion'),
        'rendererProbe_new_fields': {
            'activeSessionId': rp.get('activeSessionId'),
            'messageCount': rp.get('messageCount'),
            'historyUnavailableBannerPresent': rp.get('historyUnavailableBannerPresent'),
            'u6Card': u6
        },
        'frame_budget': {
            'snapshot_json_bytes_pretty': sizes.get('snapshot.json'),
            'compact_payload_bytes': compact,
            'compact_frame_with_wrapper_bytes': compact_frame,
            'budget_48kb': 49152,
            'ok_by_contract_metric': compact_frame <= 49152,
            'pretty_file_over_budget': (sizes.get('snapshot.json') or 0) > 49152,
            'note': '契约口径（cadence.ts:65 frameBytes=压缩帧）为准；pretty 导出文件为人类可读产物（indent 2 放大约 1.5×）',
            'all_files': sizes
        },
        'privacy': privacy,
        'readme_boundary': {
            'has_ability_boundary_section': '能力边界' in readme,
            'has_wai_tool_layer': '仓外工具层 / 非版本控制依赖' in readme,
            'no_vague_wording': '黑盒覆盖不到' not in readme
        }
    }
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding='utf-8')
    print(json.dumps(out, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
