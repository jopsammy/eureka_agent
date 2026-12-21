# K6 通道 B（MDLT）汇总

- pos_pass: 3/3；pos_full_load: 3/3
- neg_pass: 3/3；neg_no_load: 3/3；neg_baseline_observed: 3/3
- 三值: **已闭合**

| case | idx | full_load | no_load | terminal | SP/PR | spec_baseline | skill_calls | submission | gn004_session | elapsed_s |
|---|---|---|---|---|---|---|---|---|---|---|
| pos | 1 | True | False | True | True | 5 | [] | execution_succeeded | ses_e5d256197ffe79FpPsqJU4oUWk | 93.91 |
| pos | 2 | True | False | True | True | 5 | [] | execution_succeeded | ses_e5d2bac0affeS4U2wkywV72YWM | 140.79 |
| pos | 3 | True | False | True | True | 5 | ['gn004-eurekaspec-review'] | execution_succeeded | ses_e5d276f41ffe2qyNiXQ77KFPyi | 112.02 |
| neg | 1 | False | True | True | False | 4 | [] | execution_succeeded | ses_e5d23c85affe1hy98XmeBu8xpX | 54.85 |
| neg | 2 | False | True | True | False | 4 | [] | execution_succeeded | ses_e5d22e6bbffeDPID6H4wij7XYK | 57.51 |
| neg | 3 | False | True | True | False | 4 | [] | execution_succeeded | ses_e5d21fa64ffeAKCmKtkwoNk3x5 | 72.92 |
