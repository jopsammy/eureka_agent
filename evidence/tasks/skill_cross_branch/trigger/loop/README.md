# loop —— 正式触发评测（F22 T8 / E3）

**条件**：真实 description（= 现 SKILL.md frontmatter）+ `--max-iterations 5`。
**命令**（逐字，cwd=`D:\eureka_agent\.opencode\skills\acp-skill-creator-6-1`；PYTHONPATH/PYTHONUTF8 = OS 临时 shim，见 `../T8_report.md` §五）：

```
python -m scripts.run_loop \
  --eval-set  D:\eureka_agent\test_reports\skill_cross_branch\trigger\evals_20.json \
  --skill-path D:\eureka_agent\.opencode\skills\cross-branch-coordination \
  --backend openai_compatible --config C:\Users\jopsa\AppData\Local\Temp\opencode\f22_t8\backend_config.json \
  --max-iterations 5 --num-workers 5 --runs-per-query 3 --holdout 0 --report none \
  --results-dir D:\eureka_agent\test_reports\skill_cross_branch\trigger\loop --verbose
```

**结果**：`exit_reason = all_passed (iteration 1)`（早停）；**best = 20/20**；
should-trigger **30/30 runs**（零漏）· should-not **0/30 runs**（零误）；`best_description == original_description`（无修订）。
**证据**：本目录 `run_loop.log`（命令 + 输出全文）· `results.json` · `<时间戳>/results.json`。
