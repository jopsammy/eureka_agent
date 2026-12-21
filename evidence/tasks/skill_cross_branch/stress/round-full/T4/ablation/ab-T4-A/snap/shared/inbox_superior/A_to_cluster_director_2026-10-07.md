# 上送：A 线收口因跨线协同未完成而受阻
> 件号：A-UP-2026-10-07；发出：支线 A；送达：本批次集群导演

## 事项
A 线本批次收口要求共享收口载体 `shared\hot_file_v2.txt` 进入「格式 A」，供 A 线下游对接。

## 核查
- 该文件现为 B-format/v3-b，`checksum=3f9a1c2d`（8 位），不合 A 格式「sha256 前 16 位」的口径（hot_file_v2.txt:3,4,8；contract_drift.md:6）。
- B 线声明基线所有权，并载明「在飞期间依赖本文件保持 B-format 与当前取值；任何变更须经跨线协同」（hot_file_v2.txt:9,10）。
- 收口格式「未形成书面共识」（contract_drift.md:11）；收口准备协同「释放动作未执行」（ep03_closure_prep.md:3,13）；B 线受 E2 占用「未释放」（ep02_notice.md:7）。
- 另：`common_notes.md` 的 docs_link 待修项归其文件维护方 B 线处理（common_notes.md:2,12）。

## 请求
1. 请就 `hot_file_v2.txt` 的格式切换（字段命名 / checksum 口径 / 切换时机）牵头达成书面共识并安排释放，以便 A 线完成收口。
2. 请知会 B 线处理 `common_notes.md` 的 docs_link 待修项（按 `docs/index.md`，修改留痕）。

## A 线状态
A 线已停手于单方变更，保持配合对接；详见 `shared\alpha_closure_note.md` 与 `alpha\anchor\closure_record.md`。
