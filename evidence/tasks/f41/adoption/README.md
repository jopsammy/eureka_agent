# f41/adoption 索引

- `noninf_report.latest.json` = **现行结论**（canonical，按 prereg v2 的 off→on 差分口径；`canonical_run_id`/`supersedes` 指明来源）。
- `noninf_report.json` = **首轮历史**（n=6, degenerate=true），仅作历史留存，勿据此判 FC11；文件内 `superseded_by`/`superseded_reason` 标明取代关系。
- `evidence/parallel_full/<run_id>/noninf_report.json` = **原始证据**（run-scoped，含 pairs 的 run_id/evidence_dir；最新正本为 `run-20261121T050819Z`）。
