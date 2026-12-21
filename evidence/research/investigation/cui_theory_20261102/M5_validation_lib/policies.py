"""
M5 剧本式验证库 · 四种策略（纯标准库）

策略只能读观测面 (band_feat, q)；不得读 p_true / y / oracle。
  * safe     : Wilson 上界（UCB）——保守，宁可多保护
  * cost     : 点估计（plug-in）——更省成本，更易漏保护
  * baseline : 强制安全点（always PROTECT）
  * no_spec  : 无规格（always SKIP + always abstain，空策略对照）

证据缺失（n_eff < ABSTAIN_MIN）时 safe/cost 默认 PROTECT（保守），并记 abstain。
censored 类用审计观测 obs 估计 q，再按 ID-1 校正 p=(q−π0)/(π1−π0)。
"""

from array import array

from oracle import wilson_upper

ABSTAIN_MIN = 10
MIN_BUCKET = 5
Q_BUCKETS = 4
GLOBAL_MIN = 10


def _clip01(x):
    return 0.0 if x < 0.0 else (1.0 if x > 1.0 else x)


def make_state(n_bands):
    return {
        "bn": [0] * n_bands,
        "bk": [0] * n_bands,
        "un": [[0] * Q_BUCKETS for _ in range(n_bands)],
        "uk": [[0] * Q_BUCKETS for _ in range(n_bands)],
        "gn": 0,
        "gk": 0,
    }


def run_policy(data, policy, cfg):
    """返回 (decisions bytearray, abstains bytearray, scores array('d'))。

    cfg: n_bands, p_star, c_s, dL_s, 可选 pi_scale1/pi_scale0/feature_missing/
         label_noise/rng。cfg 内绝不含真值。
    """
    n = data["n"]
    nb = cfg["n_bands"]
    p_star_v = cfg["p_star"]
    pi1 = data["pi1"] * cfg.get("pi_scale1", 1.0)
    pi0 = data["pi0"] * cfg.get("pi_scale0", 1.0)
    D = pi1 - pi0
    if D <= 1e-9:
        D = 1e-9
    fm = cfg.get("feature_missing", 0.0)
    ln = cfg.get("label_noise", 0.0)
    rng = cfg.get("rng")

    st = make_state(nb)
    decisions = bytearray(n)
    abstains = bytearray(n)
    scores = array("d", [0.0]) * n

    band_feat = data["band_feat"]
    qfeat = data["q"]
    obs = data["obs"]

    for i in range(n):
        b = band_feat[i]
        if b < 0:
            b = 0
        elif b >= nb:
            b = nb - 1
        q = qfeat[i]
        if fm > 0.0 and (i % 100) < int(fm * 100.0):
            q = 0.5                       # 确定性特征缺失（非随机，便于翻转率对照）

        qb = int(q * Q_BUCKETS)
        if qb >= Q_BUCKETS:
            qb = Q_BUCKETS - 1
        if qb < 0:
            qb = 0

        # 证据层级：bucket → band → global → prior
        if st["un"][b][qb] >= MIN_BUCKET:
            kk = st["uk"][b][qb]
            kn = st["un"][b][qb]
        elif st["bn"][b] >= MIN_BUCKET:
            kk = st["bk"][b]
            kn = st["bn"][b]
        elif st["gn"] >= GLOBAL_MIN:
            kk = st["gk"]
            kn = st["gn"]
        else:
            kk = 0
            kn = 0

        if kn > 0:
            q_pt = kk / kn
            q_up = wilson_upper(kk, kn)
        else:
            q_pt = 0.5
            q_up = 1.0

        p_pt = _clip01((q_pt - pi0) / D)
        p_up = _clip01((q_up - pi0) / D)
        abstain = kn < ABSTAIN_MIN

        if policy == "safe":
            protect = (p_up > p_star_v) or abstain
            score = p_pt
        elif policy == "cost":
            protect = (p_pt > p_star_v) or abstain
            score = p_pt
        elif policy == "baseline":
            protect = True
            abstain = False
            score = 1.0
        elif policy == "no_spec":
            protect = False
            abstain = True
            score = 0.0
        else:
            raise ValueError("unknown policy: %r" % (policy,))

        decisions[i] = 1 if protect else 0
        abstains[i] = 1 if abstain else 0
        scores[i] = score

        # 观测标签（决定之后才到达）→ 更新计数
        lab = obs[i]
        if ln > 0.0 and rng is not None and rng.random() < ln:
            lab = 1 - lab

        st["bn"][b] += 1
        st["bk"][b] += lab
        st["un"][b][qb] += 1
        st["uk"][b][qb] += lab
        st["gn"] += 1
        st["gk"] += lab

    return decisions, abstains, scores
