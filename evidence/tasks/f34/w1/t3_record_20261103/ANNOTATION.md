# 证据包注记（ANNOTATION）

> 日期：2026-11-03。原因：GN-004 复审 P2-1（`MANIFEST.sha256.json` 与 `README.md` 哈希不一致）。

- `MANIFEST.sha256.json` 生成时 `README.md` = `998f56a27e563568648159f14cb2ba4d0a9a076170f0fefc8c0ddc8bc097d56c`（9707 B）。
- 2026-11-03 为登记 P2（`terminalAttribution_records.json` 的 `devOffset=24` 笔误）在 `README.md §9` 追加第 6 条 → 当前 `README.md` = `6fbabf33ffb3771c456d31f06372291faa41028ec4545f930f8e98512267f852`（大小见本文件生成时）。
- **其余 32 个文件与 MANIFEST 逐文件 SHA256 匹配**（GN-004 复审已核）。
- 结论：仅 `README.md` 因注记变更；**判据类 artifact（`T3R/result.json` / `terminalAttribution_records.json` / `live_record_strict.json` / `red_first_record.json` 等）未被改写**（mtime 10:48–10:50 未变）。
- 本注记文件本身不在 MANIFEST 覆盖范围（MANIFEST 为注记前快照）。
