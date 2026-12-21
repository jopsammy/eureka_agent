# evidence_p1fix · P1 修复证据来源

- 探针：`test_reports/f37/hsg/constellation_v1/probe_v1.py`（P1 修复后版本）
- F40 唯一入口：`test_reports/_harness/test_entry_adapter.py`
- adapter 证据目录：`test_reports/f37/hsg/constellation_v1/evidence_p1fix_final/`
- 探针结果副本：`evidence_p1fix/result_p1fix.json`（status=PASS，checks=171，failed=0，redfirst=8）

> `constellation_v1/screens/` 是共享目录，探针每次运行都会覆盖写；本目录为本次修复的固化副本。

| 截图 | 字节 | sha256 |
|---|---|---|
| `1440x900.png` | 87465 | `a81296521f24cf4001362f26cbc18299402e7d254ddd97e72d03c926fc9556e5` |
| `1024x768.png` | 72257 | `e2d77cb9e533799c7d81f0180484c5257483e73bfeee8dd3f1de020f6d3793e9` |
| `760x900.png` | 52828 | `dd462998611344e18debe23cc276a7e6712c22171395ba4e05d5cade205c92ce` |
| `1440x900-dossier.png` | 111916 | `b8af6a22bd514d5d3c3ce21c81f86b2eee68bc91dac94abd185cd57d7c8a847d` |
| `1440x900-closed-focus.png` | 126988 | `90ae20911a7bb1688f1125abafa3d54410cb6d0192051c11b1cee81a29717d6c` |
| `760x900-dossier.png` | 37000 | `fe7f58848c9a08654aa03361db19250b353dca58b9adbb90ab9d2deafea9ca39` |

