# 长路径证据外置说明（2026-12-22 · W6c 开仓卫生）

- 原路径：`evidence/tasks/f45_custom_agent/channelA/gui_split/evidence/`（153 个 `b7b_*` 证据目录，内含 `summary.json` 与超 MAX_PATH 的嵌套空目录，导致 Git for Windows 报 `Filename too long` 警告）。
- 现路径：`D:\eureka_agent_archive_20261222\external\long-path-evidence\f45_custom_agent_gui_split_evidence\`（保持原目录结构）。
- 原因：Windows 长路径（>260 字符）使 git 无法遍历该目录；按 2026-12-22 开仓卫生 W6c 决议外置到外部归档根，降低仓库候选路径长度。
- 本目录下其它正常报告未移动。
