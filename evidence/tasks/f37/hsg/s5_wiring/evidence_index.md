# f37 C-HSG-16 S5 · 模块0 接线证据索引

> as-of 2026-11-04。无 live/dev 启动；无共享面重启；未写 cherry / `public/` / `.anchors`。

| 文件 | 内容 |
|---|---|
| `mechanism.json` | 12 项 pytest 全绿 + 红先证/器械自检汇总 + 生产调用方扫描 + 三值 |
| `junit_u0_hsg_signal.xml` | pytest JUnit 原始结果 |
| `redfirst_selfcheck.json` | 6 案 RED/GREEN 两跑（6/6 RED 真抛 + 6/6 GREEN）+ instrument_ok |
| `production_callers.json` | 非 module13 生产调用方：仅 `modules/模块0_核适配层/u0_hsg_signal.py`（count=1） |
| `trigger_definition.md` | 四边界近似触发点、去重、交付路径、回退 |
| `GATE_PACKAGE.md` | cherry / 模块0→模块13 依赖 / 实时注入 / 数据口径 闸门包（未写项 + 精确补丁 + 授权状态） |
| `../ui_audit/REPORT.md` | 星座 UI 只读查证（三值 = 部分；最小实现路径/写面） |
| `../ui_audit/POST_WIRING_NOTE.md` | 查证后模块0 新增只读端点的时效更正 |
| `redfirst_selfcheck.py` | 红先证可复跑脚本 |
| `scan_production_callers.py` | 生产调用方扫描可复跑脚本 |
| `build_mechanism.py` | 汇总证据可复跑脚本 |

## 复跑

```powershell
cd D:\eureka_agent\modules\模块0_核适配层
python -m pytest test_u0_hsg_signal.py -q --junitxml="D:\eureka_agent\test_reports\f37\hsg\s5_wiring\junit_u0_hsg_signal.xml"
python D:\eureka_agent\test_reports\f37\hsg\s5_wiring\redfirst_selfcheck.py
python D:\eureka_agent\test_reports\f37\hsg\s5_wiring\scan_production_callers.py
python D:\eureka_agent\test_reports\f37\hsg\s5_wiring\build_mechanism.py
```

## 关键判据

- 四边界各自可触发（单元 + 真实 `signal_api.push` 契约集成）。
- `session_start` 幂等；子会话/治理族/task 子代理不触发。
- `session_resume` 仅进程内首次 prompt。
- 非 OK 卡注入本轮 prompt；OK 卡不注入。
- 模块13 异常/导入失败 fail-closed，prompt 原文不变。
- 真实桥 + mock 核：`POST /api/session` 后 `GET /api/hsg/signal/log` 可见 `session_start`。

## 未覆盖 / 未闭合

- 真实 dev live 回合未跑（本批以单元 + 契约 + 桥集成覆盖；live 需 offset 登记与 MDLT v2 前置门，未在本叶授权窗口）。
- 共享桥 8770 未重启（人类约束）：当前生产进程仍跑旧码，新接线在下次受控重启后生效；本批证据来自私有桥 + mock 核。
- 产品当前活跃 `anchor/v1` claim = 0，非 OK 卡的 agent 可见效果需未来真实活跃集或人类窗口验证。
- cherry `HsgEntry` 的 live loader / 冻结样张 `new_standard_v2` 未接线（见 `ui_audit/REPORT.md`；E 组只读避让）。
