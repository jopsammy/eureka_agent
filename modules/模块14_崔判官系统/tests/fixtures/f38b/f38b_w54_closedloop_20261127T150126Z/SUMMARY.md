# W54 leaf2 — closed-loop convergence (q0 crude -> posterior lambda_hat)
- status: **completed** | wall_ok: **True** | elapsed: 0.32s | rss_max: 41.5 MB
- claim: **model-conditional** (v3 coupled crash model, rho=0.50) — NOT a real-world/product/causal claim; **no closure claim**.
- N_STEPS=48 CANVAS_SEED=20261127 ROUNDS=8 R_round=500 R_eval=500 q0=0.5
- evidence dir: `D:\eureka_agent\test_reports\f38\f38b_w54_closedloop_20261127T150126Z`
- command: `D:\miniconda3\python.exe D:\eureka_agent\modules\模块14_崔判官系统\bench\f38b\v2\w54\run_leaf2.py --base D:\eureka_agent\test_reports\f38 --out D:\eureka_agent\test_reports\f38\f38b_w54_closedloop_20261127T150126Z`
- red-first: RED1 raised=True · RED2 raised=True · GREEN ok=True

## Per (tier,d) convergence curve

### tier=medium d=1  (oracle-X prot=0.6994, density=0.333, ckpts=16)
| round | density | ckpts | prot(heldout) | prot(observed) | MAE | Pearson |
|---|---|---|---|---|---|---|
| 1 | 0.3333 | 16 | 0.6728 | 0.6745 | 0.2023 | n/a |
| 2 | 0.3333 | 16 | 0.7026 | 0.7100 | 0.0169 | 0.951 |
| 3 | 0.3333 | 16 | 0.6802 | 0.6798 | 0.0118 | 0.974 |
| 4 | 0.3333 | 16 | 0.6802 | 0.6767 | 0.0109 | 0.976 |
| 5 | 0.3333 | 16 | 0.6802 | 0.6790 | 0.0079 | 0.986 |
| 6 | 0.3333 | 16 | 0.6802 | 0.6779 | 0.0076 | 0.988 |
| 7 | 0.3333 | 16 | 0.6802 | 0.6777 | 0.0070 | 0.990 |
| 8 | 0.3333 | 16 | 0.6802 | 0.6802 | 0.0059 | 0.992 |

- first round >= 90%/95%/99% oracle: 1 / 1 / 2
- counterexample ① q-insensitive (round1 >=90% oracle): **True** (ratio 0.962)
- counterexample ② MAE not converging: **False** (first 0.2023 -> last 0.0059, reduction 97.1%)
- ckpt recount ok: True | density==realized/n: True

### tier=medium d=3  (oracle-X prot=0.5578, density=0.125, ckpts=6)
| round | density | ckpts | prot(heldout) | prot(observed) | MAE | Pearson |
|---|---|---|---|---|---|---|
| 1 | 0.1250 | 6 | 0.5526 | 0.5538 | 0.2023 | n/a |
| 2 | 0.1250 | 6 | 0.5502 | 0.5550 | 0.0190 | 0.927 |
| 3 | 0.1250 | 6 | 0.5578 | 0.5630 | 0.0110 | 0.975 |
| 4 | 0.1250 | 6 | 0.5578 | 0.5654 | 0.0093 | 0.983 |
| 5 | 0.1250 | 6 | 0.5612 | 0.5654 | 0.0070 | 0.989 |
| 6 | 0.1250 | 6 | 0.5612 | 0.5692 | 0.0062 | 0.992 |
| 7 | 0.1250 | 6 | 0.5612 | 0.5605 | 0.0052 | 0.994 |
| 8 | 0.1250 | 6 | 0.5612 | 0.5633 | 0.0050 | 0.995 |

- first round >= 90%/95%/99% oracle: 1 / 1 / 1
- counterexample ① q-insensitive (round1 >=90% oracle): **True** (ratio 0.991)
- counterexample ② MAE not converging: **False** (first 0.2023 -> last 0.0050, reduction 97.5%)
- ckpt recount ok: True | density==realized/n: True

### tier=medium d=5  (oracle-X prot=0.5480, density=0.083, ckpts=4)
| round | density | ckpts | prot(heldout) | prot(observed) | MAE | Pearson |
|---|---|---|---|---|---|---|
| 1 | 0.0833 | 4 | 0.5028 | 0.5080 | 0.2023 | n/a |
| 2 | 0.0833 | 4 | 0.5725 | 0.5729 | 0.0154 | 0.952 |
| 3 | 0.0833 | 4 | 0.5363 | 0.5351 | 0.0122 | 0.965 |
| 4 | 0.0833 | 4 | 0.5480 | 0.5464 | 0.0103 | 0.976 |
| 5 | 0.0833 | 4 | 0.5725 | 0.5674 | 0.0084 | 0.984 |
| 6 | 0.0833 | 4 | 0.5725 | 0.5775 | 0.0076 | 0.988 |
| 7 | 0.0833 | 4 | 0.5725 | 0.5738 | 0.0071 | 0.990 |
| 8 | 0.0833 | 4 | 0.5725 | 0.5740 | 0.0066 | 0.992 |

- first round >= 90%/95%/99% oracle: 1 / 2 / 2
- counterexample ① q-insensitive (round1 >=90% oracle): **True** (ratio 0.918)
- counterexample ② MAE not converging: **False** (first 0.2023 -> last 0.0066, reduction 96.7%)
- ckpt recount ok: True | density==realized/n: True

### tier=low d=1  (oracle-X prot=0.6681, density=0.312, ckpts=15)
| round | density | ckpts | prot(heldout) | prot(observed) | MAE | Pearson |
|---|---|---|---|---|---|---|
| 1 | 0.3333 | 16 | 0.6865 | 0.6715 | 0.2204 | n/a |
| 2 | 0.3125 | 15 | 0.6681 | 0.6583 | 0.0134 | 0.893 |
| 3 | 0.3125 | 15 | 0.6681 | 0.6533 | 0.0119 | 0.937 |
| 4 | 0.3125 | 15 | 0.6416 | 0.6459 | 0.0085 | 0.964 |
| 5 | 0.3125 | 15 | 0.6407 | 0.6443 | 0.0076 | 0.967 |
| 6 | 0.3125 | 15 | 0.6681 | 0.6509 | 0.0069 | 0.975 |
| 7 | 0.3125 | 15 | 0.6681 | 0.6600 | 0.0062 | 0.978 |
| 8 | 0.3125 | 15 | 0.6681 | 0.6612 | 0.0068 | 0.978 |

- first round >= 90%/95%/99% oracle: 1 / 1 / 1
- counterexample ① q-insensitive (round1 >=90% oracle): **True** (ratio 1.027)
- counterexample ② MAE not converging: **False** (first 0.2204 -> last 0.0068, reduction 96.9%)
- ckpt recount ok: True | density==realized/n: True

### tier=low d=3  (oracle-X prot=0.5583, density=0.125, ckpts=6)
| round | density | ckpts | prot(heldout) | prot(observed) | MAE | Pearson |
|---|---|---|---|---|---|---|
| 1 | 0.1250 | 6 | 0.5434 | 0.5609 | 0.2204 | n/a |
| 2 | 0.1250 | 6 | 0.5583 | 0.5679 | 0.0171 | 0.896 |
| 3 | 0.1250 | 6 | 0.5583 | 0.5573 | 0.0117 | 0.925 |
| 4 | 0.1250 | 6 | 0.5583 | 0.5667 | 0.0082 | 0.961 |
| 5 | 0.1250 | 6 | 0.5583 | 0.5650 | 0.0071 | 0.974 |
| 6 | 0.1250 | 6 | 0.5583 | 0.5645 | 0.0064 | 0.978 |
| 7 | 0.1250 | 6 | 0.5588 | 0.5689 | 0.0072 | 0.975 |
| 8 | 0.1250 | 6 | 0.5588 | 0.5628 | 0.0061 | 0.981 |

- first round >= 90%/95%/99% oracle: 1 / 1 / 2
- counterexample ① q-insensitive (round1 >=90% oracle): **True** (ratio 0.973)
- counterexample ② MAE not converging: **False** (first 0.2204 -> last 0.0061, reduction 97.2%)
- ckpt recount ok: True | density==realized/n: True

### tier=low d=5  (oracle-X prot=0.5415, density=0.083, ckpts=4)
| round | density | ckpts | prot(heldout) | prot(observed) | MAE | Pearson |
|---|---|---|---|---|---|---|
| 1 | 0.0833 | 4 | 0.5079 | 0.5015 | 0.2204 | n/a |
| 2 | 0.0833 | 4 | 0.5621 | 0.5595 | 0.0168 | 0.870 |
| 3 | 0.0833 | 4 | 0.5466 | 0.5558 | 0.0115 | 0.936 |
| 4 | 0.0833 | 4 | 0.5466 | 0.5436 | 0.0088 | 0.963 |
| 5 | 0.0833 | 4 | 0.5466 | 0.5533 | 0.0085 | 0.967 |
| 6 | 0.0833 | 4 | 0.5466 | 0.5505 | 0.0072 | 0.974 |
| 7 | 0.0833 | 4 | 0.5466 | 0.5536 | 0.0061 | 0.980 |
| 8 | 0.0833 | 4 | 0.5466 | 0.5511 | 0.0057 | 0.981 |

- first round >= 90%/95%/99% oracle: 1 / 2 / 2
- counterexample ① q-insensitive (round1 >=90% oracle): **True** (ratio 0.938)
- counterexample ② MAE not converging: **False** (first 0.2204 -> last 0.0057, reduction 97.4%)
- ckpt recount ok: True | density==realized/n: True

### tier=high d=1  (oracle-X prot=0.6820, density=0.312, ckpts=15)
| round | density | ckpts | prot(heldout) | prot(observed) | MAE | Pearson |
|---|---|---|---|---|---|---|
| 1 | 0.3333 | 16 | 0.6717 | 0.6854 | 0.2464 | n/a |
| 2 | 0.3125 | 15 | 0.6835 | 0.6858 | 0.0171 | 0.958 |
| 3 | 0.3333 | 16 | 0.7071 | 0.6968 | 0.0117 | 0.979 |
| 4 | 0.3333 | 16 | 0.7071 | 0.6939 | 0.0098 | 0.985 |
| 5 | 0.3125 | 15 | 0.6820 | 0.6818 | 0.0095 | 0.988 |
| 6 | 0.3125 | 15 | 0.6820 | 0.6756 | 0.0084 | 0.990 |
| 7 | 0.3125 | 15 | 0.6820 | 0.6815 | 0.0070 | 0.993 |
| 8 | 0.3125 | 15 | 0.6820 | 0.6918 | 0.0063 | 0.994 |

- first round >= 90%/95%/99% oracle: 1 / 1 / 2
- counterexample ① q-insensitive (round1 >=90% oracle): **True** (ratio 0.985)
- counterexample ② MAE not converging: **False** (first 0.2464 -> last 0.0063, reduction 97.5%)
- ckpt recount ok: True | density==realized/n: True

### tier=high d=3  (oracle-X prot=0.5699, density=0.125, ckpts=6)
| round | density | ckpts | prot(heldout) | prot(observed) | MAE | Pearson |
|---|---|---|---|---|---|---|
| 1 | 0.1250 | 6 | 0.5535 | 0.5527 | 0.2464 | n/a |
| 2 | 0.1250 | 6 | 0.5646 | 0.5729 | 0.0134 | 0.969 |
| 3 | 0.1250 | 6 | 0.5646 | 0.5602 | 0.0100 | 0.985 |
| 4 | 0.1250 | 6 | 0.5886 | 0.5897 | 0.0089 | 0.989 |
| 5 | 0.1250 | 6 | 0.5886 | 0.5859 | 0.0090 | 0.990 |
| 6 | 0.1250 | 6 | 0.5886 | 0.5911 | 0.0075 | 0.993 |
| 7 | 0.1250 | 6 | 0.5699 | 0.5670 | 0.0065 | 0.994 |
| 8 | 0.1250 | 6 | 0.5699 | 0.5581 | 0.0052 | 0.996 |

- first round >= 90%/95%/99% oracle: 1 / 1 / 2
- counterexample ① q-insensitive (round1 >=90% oracle): **True** (ratio 0.971)
- counterexample ② MAE not converging: **False** (first 0.2464 -> last 0.0052, reduction 97.9%)
- ckpt recount ok: True | density==realized/n: True

### tier=high d=5  (oracle-X prot=0.5656, density=0.083, ckpts=4)
| round | density | ckpts | prot(heldout) | prot(observed) | MAE | Pearson |
|---|---|---|---|---|---|---|
| 1 | 0.0833 | 4 | 0.5031 | 0.4994 | 0.2464 | n/a |
| 2 | 0.0833 | 4 | 0.5656 | 0.5656 | 0.0143 | 0.967 |
| 3 | 0.0833 | 4 | 0.5656 | 0.5697 | 0.0109 | 0.984 |
| 4 | 0.0833 | 4 | 0.5656 | 0.5618 | 0.0088 | 0.988 |
| 5 | 0.0833 | 4 | 0.5656 | 0.5694 | 0.0072 | 0.991 |
| 6 | 0.0833 | 4 | 0.5333 | 0.5264 | 0.0068 | 0.992 |
| 7 | 0.0833 | 4 | 0.5656 | 0.5668 | 0.0068 | 0.993 |
| 8 | 0.0833 | 4 | 0.5656 | 0.5630 | 0.0056 | 0.995 |

- first round >= 90%/95%/99% oracle: 2 / 2 / 2
- counterexample ① q-insensitive (round1 >=90% oracle): **False** (ratio 0.890)
- counterexample ② MAE not converging: **False** (first 0.2464 -> last 0.0056, reduction 97.7%)
- ckpt recount ok: True | density==realized/n: True
