"""
M5 剧本式验证库 · Oracle 与判定指标（纯标准库，无 numpy）

Oracle 用真值 p（生成器内部给出）与 ΔL,c 计算:
  * 最优决策  PROTECT iff p > p* = c/ΔL
  * 最优期望损失 L* = min(c, p·ΔL)
  * 策略期望损失 L(a) = c (PROTECT) 或 p·ΔL (SKIP)
  * oracle regret = L(a) − L*  (>=0)
真值只在评估侧使用，绝不传给策略。
"""

import math
from array import array

AUROC_CALLS = 0   # 器械自检计数器：证明 AUROC 计算确实执行过

FORBIDDEN_OBS_KEYS = {"p_true", "p", "y", "label", "oracle", "oracle_loss", "p_true_i"}


# ---- 决策 / 损失 ----------------------------------------------------------
def p_star(c_s, dL_s):
    return c_s / dL_s


def oracle_protect(p, c_s, dL_s):
    return (p * dL_s) > c_s


def oracle_loss(p, c_s, dL_s):
    l1 = c_s
    l0 = p * dL_s
    return l1 if l1 < l0 else l0


def action_loss(protect, p, c_s, dL_s):
    return c_s if protect else p * dL_s


def regret(protect, p, c_s, dL_s):
    return action_loss(protect, p, c_s, dL_s) - oracle_loss(p, c_s, dL_s)


# ---- 泄漏闸门 -------------------------------------------------------------
def obs_is_clean(obs):
    return not (set(obs.keys()) & FORBIDDEN_OBS_KEYS)


def assert_no_leak(obs):
    bad = set(obs.keys()) & FORBIDDEN_OBS_KEYS
    assert not bad, "truth leakage detected: %s" % sorted(bad)


# ---- Wilson 区间 ----------------------------------------------------------
def wilson(k, n, z=1.96):
    """二项比例 Wilson 95% 区间。返回 (lo, hi)。"""
    if n <= 0:
        return (0.0, 1.0)
    ph = k / n
    denom = 1.0 + z * z / n
    centre = (ph + z * z / (2.0 * n)) / denom
    half = z * math.sqrt(max(0.0, ph * (1.0 - ph) / n + z * z / (4.0 * n * n))) / denom
    return (max(0.0, centre - half), min(1.0, centre + half))


def wilson_upper(k, n, z=1.96):
    return wilson(k, n, z)[1]


# ---- AUROC（秩/Mann-Whitney，精确处理并列）--------------------------------
def auroc(scores, labels):
    global AUROC_CALLS
    AUROC_CALLS += 1
    n = len(scores)
    if n == 0:
        return None
    order = sorted(range(n), key=lambda i: scores[i])
    ranks = [0.0] * n
    i = 0
    while i < n:
        j = i
        s = scores[order[i]]
        while j + 1 < n and scores[order[j + 1]] == s:
            j += 1
        avg = (i + j) / 2.0 + 1.0
        for t in range(i, j + 1):
            ranks[order[t]] = avg
        i = j + 1
    P = 0
    N = 0
    sr = 0.0
    for idx in range(n):
        if labels[idx] == 1:
            P += 1
            sr += ranks[idx]
        else:
            N += 1
    if P == 0 or N == 0:
        return None
    return (sr - P * (P + 1) / 2.0) / (P * N)


# ---- ROC（阈值扫描 + 梯形面积）-------------------------------------------
def roc_curve_auc(scores, labels, max_points=200):
    n = len(scores)
    if n == 0:
        return None, []
    P = sum(1 for l in labels if l == 1)
    N = n - P
    if P == 0 or N == 0:
        return None, []
    order = sorted(range(n), key=lambda i: scores[i], reverse=True)
    auc = 0.0
    prev_fpr = 0.0
    prev_tpr = 0.0
    pts = [(0.0, 0.0)]
    tp = 0
    fp = 0
    stride = max(1, n // max_points)
    for rank, idx in enumerate(order):
        if labels[idx] == 1:
            tp += 1
        else:
            fp += 1
        s = scores[idx]
        last = (rank == n - 1)
        if last or scores[order[rank + 1]] != s:   # 只在分数变化处落点（并列成组）
            fpr = fp / N
            tpr = tp / P
            auc += (fpr - prev_fpr) * (prev_tpr + tpr) / 2.0
            prev_fpr, prev_tpr = fpr, tpr
            if len(pts) < max_points or last:
                pts.append((round(fpr, 4), round(tpr, 4)))
    return auc, pts


# ---- AUPRC（平均精度 AP，并列成组）----------------------------------------
def auprc(scores, labels):
    n = len(scores)
    P = sum(1 for l in labels if l == 1)
    if n == 0 or P == 0:
        return None
    order = sorted(range(n), key=lambda i: scores[i], reverse=True)
    tp = 0
    fp = 0
    ap = 0.0
    prev_recall = 0.0
    i = 0
    while i < n:
        j = i
        s = scores[order[i]]
        gtp = 0
        gfp = 0
        while j < n and scores[order[j]] == s:
            if labels[order[j]] == 1:
                gtp += 1
            else:
                gfp += 1
            j += 1
        tp += gtp
        fp += gfp
        recall = tp / P
        precision = tp / (tp + fp)
        ap += (recall - prev_recall) * precision
        prev_recall = recall
        i = j
    return ap


# ---- 混淆矩阵 -------------------------------------------------------------
def confusion(decisions, labels):
    TP = FP = FN = TN = 0
    for d, y in zip(decisions, labels):
        if d:
            if y:
                TP += 1
            else:
                FP += 1
        else:
            if y:
                FN += 1
            else:
                TN += 1
    return TP, FP, FN, TN


def rate_ci(a, b):
    if b == 0:
        return {"value": None, "wilson95": [None, None]}
    lo, hi = wilson(a, b)
    return {"value": a / b, "wilson95": [lo, hi]}


# ---- 校准（ECE / Brier）---------------------------------------------------
class CalibAcc:
    def __init__(self, n_bins=10):
        self.n_bins = n_bins
        self.bc = [0] * n_bins
        self.bp = [0.0] * n_bins
        self.by = [0] * n_bins
        self.se = 0.0
        self.n = 0

    def add(self, p, y):
        p = 0.0 if p < 0.0 else (1.0 if p > 1.0 else p)
        b = int(p * self.n_bins)
        if b >= self.n_bins:
            b = self.n_bins - 1
        self.bc[b] += 1
        self.bp[b] += p
        self.by[b] += y
        self.se += (p - y) ** 2
        self.n += 1

    def final(self, min_bin=30):
        N = self.n
        ece = 0.0
        used = 0
        for b in range(self.n_bins):
            if self.bc[b] >= min_bin and N > 0:
                mp = self.bp[b] / self.bc[b]
                my = self.by[b] / self.bc[b]
                ece += (self.bc[b] / N) * abs(mp - my)
                used += 1
        return {
            "ece": (ece if N else None),
            "brier": (self.se / N if N else None),
            "bins_reported": used,
            "n": N,
        }
