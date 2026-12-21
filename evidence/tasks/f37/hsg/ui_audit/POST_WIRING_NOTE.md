# POST-WIRING NOTE · 星座 UI 查证后的模块0 接线变化

> 日期：2026-11-04（在 `REPORT.md` 只读查证之后）。本文件不修改查证叶原文，只补一条时效更正。

- `REPORT.md` #11/#12 的「模块0 无 HSG 推送通道/API」已**过时**：模块0 本批新增只读端点
  `GET /api/hsg/signal/latest?session_id=` 与 `GET /api/hsg/signal/log?limit=`，并在
  `POST /api/session` / `POST /api/session/:sid/prompt` / `POST /api/governance/submit` /
  核 `session.created` / `permission.*.asked` 处调用 `signal_api.push`（见
  `test_reports/f37/hsg/s5_wiring/`）。
- **星座 UI 结论不变（部分）**：产品 UI 仍使用 bundled `ui/snapshots/live_snapshot.json`
  （archive 86），未消费模块0 新端点；冻结 `new_standard_v2` 风格仍未产品化；cherry
  `HsgEntry.tsx` 仍为 E 组只读避让。
- 因此本批**不写 cherry**；UI live loader / 冻结风格落地仍需 `REPORT.md` §四/§五 所列授权缺口。
