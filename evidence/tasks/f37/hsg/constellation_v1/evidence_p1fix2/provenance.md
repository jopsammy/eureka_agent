# evidence_p1fix2 · 焦点身份改为画布外徽标（第二轮 P1-2 修复）

- 探针：`test_reports/f37/hsg/constellation_v1/probe_v1.py`（P1-2 二次修复后版本）
- F40 唯一入口：`test_reports/_harness/test_entry_adapter.py`
- adapter 证据目录：`test_reports/f37/hsg/constellation_v1/evidence_p1fix2_final/`
- 探针结果副本：`evidence_p1fix2/result_p1fix2.json`（status=PASS，checks=195，failed=0，redfirst=10）

> `constellation_v1/screens/` 是共享目录，探针每次运行都会覆盖写；本目录为本次修复的固化副本。
> 760 下卷宗是 `position:fixed` 全屏覆盖（V1 既有 D9 行为），画布徽标在其后方；`760x900-closed-focus.png` 记录该真实观感，徽标由 DOM 断言验证。

| 截图 | 字节 | sha256 |
|---|---|---|
| `1440x900.png` | 87452 | `25c0bb067c128fde68dbc997e9e409b35cb6fa75978218dcde66f60ee84348eb` |
| `1024x768.png` | 72242 | `d453ef9a8983cc5c5e6c466eb448ef5875416cefd8bd2f018130bfc86407336d` |
| `760x900.png` | 52811 | `dc8b0ef9b220ec0373a56592c247108820465eca20e710371f0f2a01f916e589` |
| `1440x900-dossier.png` | 113145 | `57c03e55a75487dd1914832ed2632bea0b4f285f8c29c8a499bcdbba23ebf88a` |
| `1440x900-closed-focus.png` | 127469 | `65dc18df96694375f5cbbff1c48f445c9ec44b6aec01af59d18ff74f7f91a5b5` |
| `1024x768-closed-focus.png` | 102571 | `3c12795b15d10045704a9a8de8ca4f8126ef4791aaedbc4504372ab79c651d98` |
| `760x900-closed-focus.png` | 34340 | `63b2855398193d0e1ff380b487d5b24a478e3659ecfb72e68e8dfbd9a80ef730` |

