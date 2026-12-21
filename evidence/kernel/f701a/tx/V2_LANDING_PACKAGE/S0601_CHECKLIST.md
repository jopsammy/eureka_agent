# s0601 落盘前检查清单（**供 Geass / PL；当前未执行落盘**）

> 目标：确认 `f701a-v2-terminal-20261115-02` 的落盘**可机械执行且可回滚**。
> 任一 `[ ]` 未勾选 → **不得落盘**；本清单**不是**批准记录。

## A. 授权与元数据

- [ ] 治理层 `-02` 状态 = 人类批准（当前 `awaiting_human`；本轮**不是**批准）
- [ ] 人类已裁 `-01` / `-02` 关系（替换 or 叠加）；未裁不得双落盘
- [ ] 授权引用 = `submission_id=f701a-v2-terminal-20261115-02` + `content_hash=7546951777…06c26`
- [ ] 本包 `MANIFEST.json` 的 `submission_id` / `content_hash` 与治理层一致

## B. 落盘内容（10 + 2）

- [ ] `MANIFEST.json` 列出 10 个 `new_file` + 2 个 `append`，且 `file_count_new=10`
- [ ] 10 个包内文件 sha256/size 与 `MANIFEST.json` 逐项一致（`validate_contract.py` = `bc074033…`，**已因 G-5 修复变化**）
- [ ] `public/schema/terminal/` **不存在**（否则走"更新"而非"新增"流程）
- [ ] `U0_kernel_adapter.pyi` 头 `# @version 2.0.0`、311 行、无新符号撞名
- [ ] `public/schema/CHANGELOG.md` 顶部无 `terminal` 条目

## C. E-9 / 语义口径

- [ ] `terminal_event` 两字段 `type=["string","null"]`、`required` 含两键、`minLength:1` 保留
- [ ] `on_missing` 仅 `fail_closed`（schema + pyi §五）
- [ ] pyi 提案 §一 的 `on_missing` 已改为 `Literal["fail_closed"]`（无 `best_effort` 残留）
- [ ] 族 `CHANGELOG.md` 草案存在且含 E-9 条目（G-5 item 10）

## D. 验证命令已就绪

- [ ] `VALIDATION_COMMANDS.md` 五段命令可直接复制运行
- [ ] `python V2_LANDING_PACKAGE/v2_landing_check.py` → `G-5 PASS`（total/failed）
- [ ] 契约套件期望 **RED 17/17 + GREEN 22/22**、11 合法、33 非法
- [ ] `validate_contract.py` 三例：null 合法 / 空串拒 / 扁平目录自动识别

## E. 回滚可执行

- [ ] `LANDING_STEPS.md` 有 `pre_snapshot` / `post_snapshot` 命令
- [ ] 回滚 = 删 10 文件 + pyi 还原 2.0.0 + 撤销根 CHANGELOG 条目（**数量与 A 段一致**）
- [ ] 回滚后断言：`public/schema/terminal` 不存在、pyi `@version 2.0.0`、CHANGELOG 无 2026-11-16 条目

## F. 边界

- [ ] 落盘只由 **Geass** 执行（唯一 `public/` 写者）
- [ ] TX 侧**未**自行写 public、未提交治理、未假称已冻结
