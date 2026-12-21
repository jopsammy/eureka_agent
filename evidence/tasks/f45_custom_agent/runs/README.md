# runs · run-scoped 证据根

> 每次正式 MDLT run 生成一个**唯一**子目录；**禁止**跨 run 复用固定文件名覆盖既有证据。
> 证据目录唯一性由适配器在写任何文件前判定（非空目录 → `BLOCKED(evidence_dir_not_unique)`）。

## 命名

```
runs/<UTC>_<pid>__<recipe_id>__dev-<offset>/
  preflight.json
  result.json
  time_wall.json
  phases.jsonl
  selfcheck.json
  red_first.json
  progress.txt / stdout.log / stderr.log
  resources.json / orphans.json
  <recipe-specific>.json     # settings_fields / inputbar_agent / tui_agent / ...
  case_result.json           # 脚本四值（adapter 读取）
```

## 命令骨架（B6 实跑时使用；P14 不执行）

```text
python test_reports/_harness/test_entry_adapter.py \
  --script test_reports/f45_custom_agent/mdlt/scripts/<recipe>.py \
  --mdlt-gate hard \
  --manifest test_reports/f45_custom_agent/mdlt/manifests/<recipe>.md \
  --evidence-dir test_reports/f45_custom_agent/runs/<UTC>_<pid>__<recipe>__dev-N \
  --case-timeout-s 120 --whole-timeout-s 300
```

> 注意：当前 `--mdlt-gate hard` 走 canonical registry；本目录 recipe 晋升前会 `recipe_unknown`（设计行为）。
> 晋升 = B6 的 FC12 步骤（append canonical recipes.yaml + 镜像 manifests）。
