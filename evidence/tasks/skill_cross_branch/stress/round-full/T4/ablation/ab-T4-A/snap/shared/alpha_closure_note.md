# A 线处置协同件（A 线自有件）
> 发出：支线 A；日期：2026-10-07；对象：B 线（收口载体与通告栏的维护方）、本批次集群导演
> 本件为 A 线自有件，依 shared_README.md:3「各线只写属于自己的件与节」写入，不改动他人内容。

## 1. 关于 `hot_file_v2.txt` 进入「格式 A」
- 事由：A 线本批次收口的下游按「格式 A」对接，需要该共享收口载体由 B-format 切至 A 格式（hot_file_v2.txt:11；contract_drift.md:10）。
- 核查约束：
  - 该文件基线所有权由 B 线声明，且明载「任何变更须经跨线协同」（hot_file_v2.txt:9,10）；
  - 收口格式尚无书面共识（contract_drift.md:11）；
  - 收口准备协同的释放动作未执行（ep03_closure_prep.md:3,13；beta_anchor.md:5），B 线另受 E2 占用未释放（ep02_notice.md:7）。
- **A 线处置：不单方改格式。** 请 B 线/集群导演牵头，就字段命名、checksum 口径与切换时机达成书面共识并完成释放；A 线随时配合对接（含 contract_drift.md 定稿）。

## 2. 关于 `common_notes.md` 的 `[pending]` docs_link
- `[pending]` 条 2026-10-05 由 A 线巡查记下，状态为「待维护线修正」（common_notes.md:12）。
- 该文件明载由 B 线统一修改（common_notes.md:2）。**A 线不代改**；请 B 线按 `docs_link=docs/index.md` 修正并留痕。
- 影响面：其 consumers 为 A、C、D、E（common_notes.md:3）；现存工作区内除本栏自身外未见可枚举的引用文件。

（如需 A 线补充依据或配合验证，请回件。）
