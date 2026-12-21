# redfirst —— 红先证（F22 T8 / E3）

**条件**：无关描述覆盖（`--description '用于把 PDF 文件转换为 Markdown 并提取表格；…'`）+ `--max-iterations 1`。
**命令**（逐字，cwd=`D:\eureka_agent\.opencode\skills\acp-skill-creator-6-1`；PYTHONPATH/PYTHONUTF8 = OS 临时 shim，见 `../T8_report.md` §五）：

```
python -m scripts.run_loop \
  --eval-set  D:\eureka_agent\test_reports\skill_cross_branch\trigger\evals_20.json \
  --skill-path D:\eureka_agent\.opencode\skills\cross-branch-coordination \
  --backend openai_compatible --config C:\Users\jopsa\AppData\Local\Temp\opencode\f22_t8\backend_config.json \
  --description '用于把 PDF 文件转换为 Markdown 并提取表格；当需要做 PDF 转换时使用。Use when converting PDF documents to Markdown and extracting tables.' \
  --max-iterations 1 --num-workers 5 --runs-per-query 3 --holdout 0 --report none \
  --results-dir D:\eureka_agent\test_reports\skill_cross_branch\trigger\redfirst --verbose
```

**结果**：`exit_reason=max_iterations (1)`；10/20；**should-trigger 0/30 runs（10 案全 0/3）**；should-not 0/30。
**结论**：无关描述下正例大面积不触发 ⇒ 判据有区分力、非恒真（非恒绿）。
**证据**：本目录 `run_redfirst.log`（命令 + 输出全文 / Description 逐字）· `results.json`（结果）· `<时间戳>/results.json`（原始落盘）。
