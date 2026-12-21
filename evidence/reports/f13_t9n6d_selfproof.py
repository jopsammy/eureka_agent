# -*- coding: utf-8 -*-
"""T9-N6d：落盘自证（grep 锚点 + SHA256 指纹）。"""
import hashlib
import json
from pathlib import Path

R = Path(r'd:\eureka_agent')
FILES = {
    'public/schema/blackbox/snapshot.schema.json': ['historyUnavailableBannerPresent', '"u6Card"', '"const": "1.5.0"'],
    'public/schema/blackbox/CHANGELOG.md': ['### 1.5.0'],
    'modules/模块10_黑盒真相感知/src/collector/types.ts': ['historyUnavailableBannerPresent', 'U6CardReading', "schemaVersion: '1.5.0'"],
    'modules/模块10_黑盒真相感知/src/ui/rendererReporter.ts': ['readSessionContext', 'probeHistoryUnavailableBanner', 'readU6Card'],
    'modules/模块10_黑盒真相感知/src/collector/orchestrator.ts': ["schemaVersion: '1.5.0'"],
    'cherry-studio-v1.9/src/renderer/src/pages/agents/blackboxHost.ts': ['@renderer/store', 'readSessionContext', 'probeHistoryUnavailableBanner', 'readU6Card', 'history-unavailable-banner', 'u6-adjudication-center'],
    'cherry-studio-v1.9/src/main/services/blackbox/export.ts': ['仓外工具层 / 非版本控制依赖', '能力边界'],
}
out = {}
for rel, needles in FILES.items():
    p = R / rel
    txt = p.read_text(encoding='utf-8')
    out[rel] = {
        'sha256': hashlib.sha256(p.read_bytes()).hexdigest(),
        'anchors': {n: (n in txt) for n in needles},
        'all_anchors_present': all(n in txt for n in needles),
    }
print(json.dumps(out, ensure_ascii=False, indent=2))
Path(r'd:\eureka_agent\evidence\T9N\e29\beta\t9n6d_selfproof.json').write_text(
    json.dumps(out, ensure_ascii=False, indent=2), encoding='utf-8')
