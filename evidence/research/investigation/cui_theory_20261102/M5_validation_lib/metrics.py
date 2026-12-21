"""
M5 剧本式验证库 · 聚合器与指标汇总（纯标准库）
"""

from array import array

from oracle import (auroc, roc_curve_auc, auprc, wilson, CalibAcc)


class PolicyAcc:
    def __init__(self, n_bands):
        self.scores = array("d")
        self.labels = array("b")
        self.TP = self.FP = self.FN = self.TN = 0
        self.regret_sum = 0.0
        self.protect = 0
        self.abstain = 0
        self.n = 0
        self.lat_sum = 0.0
        self.calib = CalibAcc(n_bins=10)
        self.regret_band = [0.0] * n_bands
        self.n_band = [0] * n_bands

    def add(self, score, y, protect, abstain, reg, lat_ms, band):
        self.scores.append(score)
        self.labels.append(y)
        if protect:
            if y:
                self.TP += 1
            else:
                self.FP += 1
        else:
            if y:
                self.FN += 1
            else:
                self.TN += 1
        self.regret_sum += reg
        if protect:
            self.protect += 1
        if abstain:
            self.abstain += 1
        self.n += 1
        self.lat_sum += lat_ms
        self.calib.add(score, y)
        if 0 <= band < len(self.regret_band):
            self.regret_band[band] += reg
            self.n_band[band] += 1

    def finalize(self):
        def rate(a, b):
            if b == 0:
                return {"value": None, "wilson95": [None, None]}
            lo, hi = wilson(a, b)
            return {"value": a / b, "wilson95": [lo, hi]}

        a_val = auroc(self.scores, self.labels)
        roc_auc, roc_pts = roc_curve_auc(self.scores, self.labels)
        ap = auprc(self.scores, self.labels)
        cal = self.calib.final()

        protect_rate = (self.protect / self.n) if self.n else None
        abstain_rate = (self.abstain / self.n) if self.n else None
        a8_pass = None
        if protect_rate is not None and abstain_rate is not None:
            a8_pass = (protect_rate >= 0.20) and ((protect_rate + abstain_rate) >= 0.80)

        return {
            "n": self.n,
            "confusion": {"TP": self.TP, "FP": self.FP, "FN": self.FN, "TN": self.TN},
            "rates": {
                "TPR": rate(self.TP, self.TP + self.FN),
                "FPR": rate(self.FP, self.FP + self.TN),
                "TNR": rate(self.TN, self.TN + self.FP),
                "FNR": rate(self.FN, self.FN + self.TP),
            },
            "auroc": a_val,
            "auroc_roc_sweep": roc_auc,
            "roc_points": roc_pts,
            "auprc_ap": ap,
            "ece": cal["ece"],
            "brier": cal["brier"],
            "ece_bins_reported": cal["bins_reported"],
            "regret_mean_s": (self.regret_sum / self.n) if self.n else None,
            "regret_total_s": self.regret_sum,
            "regret_by_band": [
                (self.regret_band[b] / self.n_band[b] if self.n_band[b] else None)
                for b in range(len(self.regret_band))
            ],
            "protect_rate": protect_rate,
            "abstain_rate": abstain_rate,
            "a8_prime": {
                "protect_rate_ge_0.20": (protect_rate is not None and protect_rate >= 0.20),
                "protect_plus_abstain_ge_0.80": (
                    protect_rate is not None and abstain_rate is not None
                    and (protect_rate + abstain_rate) >= 0.80
                ),
                "pass": a8_pass,
            },
            "latency_ms_mean": (self.lat_sum / self.n) if self.n else None,
        }


class ScoreAcc:
    """只积累 (score, y)，用于 q 特征 AUROC / null 对照。"""

    def __init__(self):
        self.scores = array("d")
        self.labels = array("b")

    def add(self, score, y):
        self.scores.append(score)
        self.labels.append(y)

    def auroc(self):
        return auroc(self.scores, self.labels)

    def summary(self):
        return {"n": len(self.labels), "auroc": auroc(self.scores, self.labels)}
