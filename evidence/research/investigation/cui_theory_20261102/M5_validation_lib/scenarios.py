"""
M5 剧本式验证库 · 场景生成器（纯标准库，无 numpy 依赖）

证据等级: [实证-合成] —— 合成台，不是产品运行期；数字只在声明参数内可复现。
约定:
  * 每个场景 = (等价类 class, 风险档 band, seed)。生成器内部给出真值 p_true，
    但 p_true 绝不传入策略（见 policies.run_policy，仅阅读 band_feat 与 q）。
  * 观测面 = (band_feat, q)。y = 潜在灾难标签（评估用），obs = 策略可用来校准的
    观测标签（censored 类为审计观测 O，其余等于 y）。
  * 操作点 (MATH_APPENDIX §1.3): c = 18.6ms, ΔL = 60s ⇒ p* = 3.1e-4（条件值，非普适）。
"""

import math
import random

# ---- 矩阵定义 -------------------------------------------------------------
CLASSES = ["clean", "heavy_tail", "rare_event", "clustered",
           "censored", "drift", "adversarial", "null"]
INFORMATIVE_CLASSES = ["clean", "heavy_tail", "rare_event",
                       "clustered", "censored", "drift"]
CONTROL_CLASSES = ["adversarial", "null"]

# 8 个风险档 = 潜在 p 的量级（绝对，不是 p* 的相对倍数）
BANDS = [1e-6, 1e-5, 1e-4, 1e-3, 1e-2, 0.05, 0.2, 0.5]
SEEDS = list(range(10))
N_PER_SCENARIO = 1000
NULL_RATE = sum(BANDS) / len(BANDS)   # ≈ 0.09639，null 标签独立率（与 clean 边缘近同）

# 声明操作点
C_S = 0.0186          # 18.6 ms / checkpoint（[实证] c 的引用值）
DL_S = 60.0           # 保护成功避免的损失（秒）
P_STAR = C_S / DL_S   # 3.1e-4（条件值，非普适常数）
DECISION_US = 120.0   # 判定路径固定开销（µs）——M4 未就绪，声明参数
CHECKPOINT_MS = C_S * 1000.0  # 18.6 ms


def _clip(x, lo, hi):
    return lo if x < lo else hi if x > hi else x


def _rng(cls_idx, band_idx, seed, salt=0):
    # 稳定派生（不依赖 Python hash 随机化）——同 seed 可复现
    s = (seed + 1) * 1000003 + (band_idx + 1) * 9176 + (cls_idx + 1) * 7919 + salt * 104729
    return random.Random(s)


def _lognorm(rng, sigma):
    return math.exp(rng.gauss(0.0, sigma))


def _pareto(rng, alpha):
    # 支持域 [1, ∞)，均值 alpha/(alpha-1)
    u = rng.random()
    if u >= 1.0:
        u = 1.0 - 1e-12
    return (1.0 - u) ** (-1.0 / alpha)


def gen_scenario(cls, band_idx, seed, n=N_PER_SCENARIO):
    """生成一个场景。返回 dict；p_true 只供评估/oracle 使用。"""
    if cls not in CLASSES:
        raise ValueError("unknown class: %r" % (cls,))
    ci = CLASSES.index(cls)
    rng = _rng(ci, band_idx, seed)
    pc = BANDS[band_idx]
    n_bands = len(BANDS)

    p_true = [0.0] * n
    q_feat = [0.0] * n
    band_feat = [band_idx] * n

    state = 0.0
    drift_mult = 10.0 if (seed % 2 == 0) else 0.1

    for i in range(n):
        if cls == "clean":
            pi = pc * _lognorm(rng, 0.25)
        elif cls == "heavy_tail":
            base = pc * _lognorm(rng, 0.20)
            if rng.random() < 0.03:            # 3% 重尾 burst
                base *= _pareto(rng, 1.5)
            pi = base
        elif cls == "rare_event":
            pi = pc * _lognorm(rng, 0.10)
            if rng.random() < 0.002:           # 0.2% 稀有尖峰
                pi = pc * 100.0
        elif cls == "clustered":
            state = 0.7 * state                # Hawkes-ish 衰减
            if rng.random() < 0.01:            # 自激
                state += rng.uniform(1.0, 3.0)
            pi = pc * (0.4 + state) * _lognorm(rng, 0.10)
        elif cls == "censored":
            pi = pc * _lognorm(rng, 0.25)
        elif cls == "drift":
            frac = i / float(n)
            m = 1.0 if frac < 0.5 else drift_mult  # 中点变点（按 seed 方向交替）
            pi = pc * m * _lognorm(rng, 0.20)
        elif cls == "adversarial":
            # no-signal 对照：真值量级随机分配到各档（与观测特征无关）⇒
            # 任何只读 (band_feat,q) 的策略都学不到稳定结构。
            rnd_band = rng.randrange(len(BANDS))
            pi = BANDS[rnd_band] * _lognorm(rng, 0.25)
        elif cls == "null":
            pi = pc * _lognorm(rng, 0.25)      # 特征边缘与 clean 一致
        else:  # pragma: no cover
            raise ValueError(cls)

        pi = _clip(pi, 1e-9, 0.999)
        p_true[i] = pi

        if cls == "adversarial":
            # 特征摧毁：band 随机置换、q 纯噪声 ⇒ 观测面无可用信号
            q_feat[i] = rng.random()
            band_feat[i] = rng.randrange(n_bands)
        else:
            rel = math.log(pi / pc) if pi > 0 else 0.0
            q = 0.5 + 0.45 * math.tanh(rel / 0.5) + rng.gauss(0.0, 0.08)
            q_feat[i] = _clip(q, 0.0, 1.0)

    # ---- 标签与观测 ----
    y = bytearray(n)
    obs = bytearray(n)
    if cls == "null":
        pi1, pi0 = 1.0, 0.0
        for i in range(n):
            yi = 1 if rng.random() < NULL_RATE else 0   # 标签与特征独立
            y[i] = yi
            obs[i] = yi
    elif cls == "censored":
        pi1, pi0 = 0.70, 0.10        # 检测率 / 误报率（审计通道）
        for i in range(n):
            yi = 1 if rng.random() < p_true[i] else 0
            y[i] = yi
            p_obs = pi1 if yi == 1 else pi0
            obs[i] = 1 if rng.random() < p_obs else 0
    else:
        pi1, pi0 = 1.0, 0.0
        for i in range(n):
            yi = 1 if rng.random() < p_true[i] else 0
            y[i] = yi
            obs[i] = yi

    return {
        "class": cls,
        "is_control": cls in CONTROL_CLASSES,
        "band_idx": band_idx,
        "band_center": pc,
        "seed": seed,
        "n": n,
        "n_bands": n_bands,
        "p_true": p_true,
        "band_feat": band_feat,
        "q": q_feat,
        "y": y,
        "obs": obs,
        "pi1": pi1,
        "pi0": pi0,
    }


def matrix_shape(classes=CLASSES, bands=BANDS, seeds=SEEDS):
    return {
        "classes": list(classes),
        "n_classes": len(classes),
        "n_bands": len(bands),
        "n_seeds": len(seeds),
        "n_scenarios": len(classes) * len(bands) * len(seeds),
        "n_informative_classes": len(INFORMATIVE_CLASSES),
        "n_control_classes": len(CONTROL_CLASSES),
    }


if __name__ == "__main__":
    d = gen_scenario("clean", 3, 0, 200)
    print("scenario ok:", d["class"], d["band_idx"], d["seed"], d["n"],
          "pos=", sum(d["y"]), "p_mean=%.3e" % (sum(d["p_true"]) / d["n"]))
    print("matrix:", matrix_shape())
