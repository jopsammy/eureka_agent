# f30 b5_copy 红先证两跑证据（phase=red）

- 生成时间：2026-10-17T17:10:16+08:00
- cherry 根：`D:\eureka_agent\cherry-studio-v1.9`
- 相位语义：红相（红先证）：证明判据能红——反事实期望（clean 对脏样本 / hits 对干净样本）按预期被违反，且 cherry 原样文本命中非零。
- 器械自检：通过
- 总判：**PASS**

## 步骤结果

| 步骤 | 期望 exit | 实际 exit | 判 | 关键指标 |
|---|---|---|---|---|
| RED-REAL(cherry 原样期望命中) | [0] | 0 | PASS | files_scanned=2237, total_hits=821, whitelisted_hits=111, unwhitelisted_hits=710, by_pattern_total={'name': 676, 'hq': 108, 'domain': 27, 'author': 10}, exit_code=0 |
| RED-CF(mixed_case + expect clean 期望违反) | [1] | 1 | PASS | result=hits, unwhitelisted_hits=2, exit_code=1 |
| RED-CF(clean_case + expect hits 期望违反) | [1] | 1 | PASS | result=clean, unwhitelisted_hits=0, exit_code=1 |
| GREEN-STRUCT(mixed_case 白名单过滤后结构精确断言) | [0] | 0 | PASS | total_hits=3, whitelisted_hits=1, unwhitelisted_hits=2, structure_match=True, actual=[['sample.txt', 2, 'name', False], ['sample.txt', 3, 'name', True], ['sample.txt', 4, 'domain', |
| GREEN-CLEAN(clean_case + expect clean 期望通过) | [0] | 0 | PASS | total_hits=1, whitelisted_hits=1, unwhitelisted_hits=0, exit_code=0 |

## 证据文件哈希

- `scan_brand.py`：sha256:bfccec8d63f3ddb67c44fef850c85f2aa735bc44314bd86a05fd2ff610640d99
- `brand_whitelist.json`：sha256:2e1b559bd226274f46209afa2e6ffc087ce5c9284434e79d7893cd6caa67591f
- `fixtures/mixed_case/sample.txt`：sha256:add1dc673c218bb6079900c333124fab8653ccfc0acfa4b91587eb14457fba83
- `fixtures/mixed_case/whitelist.json`：sha256:f22b5b0ed06fce612ac2d5dc43d65cc736dd89bd19fbf3d5185190ebcffbdaa8
- `fixtures/clean_case/sample.txt`：sha256:21e38cea06874f0d37e0345e38983b58685b6da865a8721b9199b6bc5e32d0db
- `fixtures/clean_case/whitelist.json`：sha256:5b94c397c9e1fafe7cb669e8ee4b029fc6544ef92690c381539f9d0206f3915c
- `run_red_green.py`：sha256:57aa083e376d38fdfe8cd597b87ea5e6070cb33cd6aaf114837b11f42d1feb4a

## 复算命令

```powershell
python run_red_green.py --phase red
```
