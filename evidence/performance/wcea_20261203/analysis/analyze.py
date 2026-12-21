#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
WCEA 统计分析脚本（叶 C 交付）

输入（默认相对本脚本所在目录）：
  ../runs/main/raw.jsonl          # 主跑结果（SCHEMA.md §2）
  ../runs/main/blind_map.json     # {run_id: {arm, instance_id, arm_order}}
  ../runs/blocked.jsonl           # 可选，BLOCKED 记录

盲法纪律（SCHEMA §0 / 设计稿 §4.5）：
  先按 run_id 计算 outcome（不使用 arm 字段），再 join blind_map 取臂标签。
  本脚本忽略 raw.jsonl 内的 arm 字段，臂标签一律来自 blind_map；两者不一致会计数并报告。

用法：
  python analyze.py --raw ... --blind-map ... --out-dir analysis [--blocked ...]
  python analyze.py --selftest
  python analyze.py                       # 使用默认路径；缺数据时报错退出（不静默）

统计分析（设计稿 §8 / SCHEMA §4）：
  主终点 call_hard_fail：call-level 率；A/B 绝对率、绝对差 B-A、相对风险降低；
      按 instance_id 聚类、按 family 分层的 bootstrap 10000 次百分位 95% CI；
      混合效应 logistic（随机截距 instance，Laplace 近似）报告 OR/p/边际概率差；
      置换检验（instance 内交换臂标签，10000 次）。
  次终点 task_any_fail / task_success / omission_task：配对 McNemar 精确检验
      （discordant b/c、风险差 + 95% CI、p）。
  retry_count：Wilcoxon 符号秩 + ">=1 次重试" 任务比例 McNemar。
  分类别 H1-H4/S1-S2/O1-O2/R1-R2 构成表；按 family 分层森林图 + BH-FDR。
  报告绝对基线率、绝对差、RRR、95% CI、p、观测 MDES（80% power, alpha=.05 双侧）、后验功效。
  若混合效应拟合/收敛失败：该子项如实报 UNDECIDABLE，不伪造数值。

输出：
  results.json / report_tables.md / figures/*.png
  --selftest -> redfirst/selftest_result.json + _selftest_fixture/
"""

from __future__ import annotations

import argparse
import json
import math
import os
import sys
from collections import Counter, defaultdict

# 固定 BLAS/OpenMP 单线程，降低数值抖动，保证结果可复现（bootstrap/置换了固定 seed）
for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS",
           "NUMEXPR_NUM_THREADS", "VECLIB_MAXIMUM_THREADS"):
    os.environ.setdefault(_v, "1")

import numpy as np

try:
    from scipy import stats as sps
    from scipy.optimize import minimize
except Exception as exc:  # pragma: no cover
    print("FATAL: scipy is required (%s)" % exc, file=sys.stderr)
    sys.exit(2)

try:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    HAVE_MPL = True
except Exception:  # pragma: no cover
    HAVE_MPL = False


# --------------------------------------------------------------------------- #
# 常量（与 SCHEMA.md 冻结口径一致）
# --------------------------------------------------------------------------- #
EXPERIMENT_ID = "wcea_20261203"
ARM_A = "A_native"
ARM_B = "B_hint"
ARMS = (ARM_A, ARM_B)
ARM_X = {ARM_A: 0.0, ARM_B: 1.0}

HARD_CODES = {"H1", "H2", "H3", "H4"}
SOFT_CODES = {"S1", "S2"}
OMISSION_CODES = {"O1", "O2"}
RETRY_CODES = {"R1", "R2"}
ALL_CODES = ["H1", "H2", "H3", "H4", "S1", "S2", "O1", "O2", "R1", "R2"]

DEFAULT_SEED = 20261203
Z_ALPHA = 1.959963984540054   # two-sided 0.05
Z_POWER = 0.8416212335729143  # 80% power

FAMILY_NAMES = [
    "list_count", "read_line", "search_files", "create_file", "md5",
    "env_userprofile", "json_field", "count_keyword", "copy_rename",
    "run_python", "largest_log", "read_write_version", "encoding_roundtrip",
    "path_spaces", "csv_sum", "rename_extension",
]


class DataError(Exception):
    pass


# --------------------------------------------------------------------------- #
# 基础工具
# --------------------------------------------------------------------------- #
def _finite(x):
    """float 化；NaN/Inf -> None。"""
    if x is None:
        return None
    try:
        v = float(x)
    except (TypeError, ValueError):
        return None
    if math.isnan(v) or math.isinf(v):
        return None
    return v


def safediv(a, b):
    return (a / b) if b else float("nan")


def _sigfig(x, n=4):
    """四舍五入到 n 位有效数字；用于稳定变分贝叶斯拟合的 ~1e-7 跨进程抖动，保证可复现。"""
    if x is None:
        return None
    x = float(x)
    if x == 0 or not math.isfinite(x):
        return x
    d = n - 1 - int(math.floor(math.log10(abs(x))))
    return round(x, d)


def load_json(path):
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def load_jsonl(path):
    out = []
    with open(path, "r", encoding="utf-8") as f:
        for ln, line in enumerate(f, 1):
            line = line.strip()
            if not line:
                continue
            try:
                out.append(json.loads(line))
            except json.JSONDecodeError as exc:
                raise DataError("invalid JSON at %s:%d (%s)" % (path, ln, exc))
    return out


def write_json(path, obj, indent=2):
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(to_py(obj), f, ensure_ascii=False, indent=indent)
        f.write("\n")


def write_text(path, text):
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)


def write_jsonl(path, records):
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        for rec in records:
            f.write(json.dumps(to_py(rec), ensure_ascii=False))
            f.write("\n")


def to_py(obj):
    """递归把 numpy 类型转成原生类型，便于 json 序列化。"""
    if isinstance(obj, dict):
        return {str(k): to_py(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [to_py(v) for v in obj]
    if isinstance(obj, (np.integer,)):
        return int(obj)
    if isinstance(obj, (np.floating,)):
        v = float(obj)
        return None if (math.isnan(v) or math.isinf(v)) else v
    if isinstance(obj, np.bool_):
        return bool(obj)
    if isinstance(obj, np.ndarray):
        return [to_py(v) for v in obj.tolist()]
    if isinstance(obj, float):
        return None if (math.isnan(obj) or math.isinf(obj)) else obj
    return obj


# --------------------------------------------------------------------------- #
# 数据装载 / outcome 计算（先算 outcome，再看 arm）
# --------------------------------------------------------------------------- #
def compute_run_outcome(rec):
    """仅使用 run 内结果字段计算 outcome，不读取 arm。"""
    call_records = rec.get("call_records")
    if call_records is None:
        call_records = []
    per_call_codes = []
    hard = []
    soft = []
    call_code_counter = Counter()
    for c in call_records:
        codes = c.get("codes")
        if codes is None:
            codes = []
        codes = set(codes)
        h = bool(c.get("hard_fail"))
        s = bool(c.get("soft_fail"))
        if codes:
            h = h or bool(codes & HARD_CODES)
            s = s or bool(codes & SOFT_CODES)
        hard.append(h)
        soft.append(s)
        per_call_codes.append(codes)
        call_code_counter.update(codes)

    run_codes = set(rec.get("outcome_codes") or [])
    run_codes |= set(call_code_counter.keys())

    task_any_fail = bool(any(hard) or any(soft))

    oracle_ok = rec.get("oracle_ok")
    if oracle_ok is True:
        task_success = True
    elif oracle_ok is False:
        task_success = False
    else:
        task_success = None  # BLOCKED / 不可判

    omission_task = rec.get("omission_task")
    if omission_task is None:
        omission_task = "O2" in run_codes
    omission_task = bool(omission_task)

    retry_count = rec.get("retry_count")
    if retry_count is None:
        first = -1
        for i in range(len(hard)):
            if hard[i] or soft[i]:
                first = i
                break
        retry_count = 0 if first < 0 else len(hard) - (first + 1)
    retry_count = int(retry_count)

    return {
        "n_calls": len(call_records),
        "n_hard": int(sum(hard)),
        "n_soft": int(sum(soft)),
        "hard_flags": hard,
        "soft_flags": soft,
        "per_call_codes": per_call_codes,
        "run_codes": run_codes,
        "call_code_counter": call_code_counter,
        "task_any_fail": task_any_fail,
        "task_success": task_success,
        "omission_task": omission_task,
        "retry_count": retry_count,
    }


def _family_code_from_instance(instance_id):
    if isinstance(instance_id, str) and "_" in instance_id:
        return instance_id.split("_", 1)[0]
    return None


def build_dataset(raw_path, blind_map_path, blocked_path=None):
    if not os.path.isfile(raw_path):
        raise DataError(
            "raw.jsonl not found: %s\n"
            "  真实数据尚未产出（P3 主跑未完成）。先用 `python analyze.py --selftest` "
            "验证分析链路；数据就绪后用 --raw/--blind-map 指向真实文件。" % raw_path
        )
    if not os.path.isfile(blind_map_path):
        raise DataError("blind_map.json not found: %s" % blind_map_path)

    raw = load_jsonl(raw_path)
    blind = load_json(blind_map_path)
    if not isinstance(blind, dict):
        raise DataError("blind_map.json must be a JSON object {run_id: {...}}")

    if not raw:
        raise DataError(
            "raw.jsonl is empty: %s\n"
            "  真实数据尚未产出（P3 主跑未完成）。用 --selftest 验证链路后再跑真实数据。" % raw_path
        )

    # run_id 去重（checkpoint/resume 可能重复写）
    seen = {}
    dup_count = 0
    for rec in raw:
        rid = rec.get("run_id")
        if not rid:
            raise DataError("raw record without run_id")
        if rid in seen:
            dup_count += 1
        seen[rid] = rec

    # 先算 outcome（完全不看 arm）
    outcomes = {rid: compute_run_outcome(rec) for rid, rec in seen.items()}

    # join blind_map 取臂标签
    missing_blind = [rid for rid in outcomes if rid not in blind]
    if missing_blind:
        raise DataError(
            "blind_map missing %d run_id(s), e.g. %s"
            % (len(missing_blind), missing_blind[:5])
        )

    runs = {}
    instances = defaultdict(lambda: {"family": None, "family_code": None, "arms": {}})
    arm_mismatch = 0
    blocked_from_raw = []

    for rid, rec in seen.items():
        blocked_reason = rec.get("blocked_reason")
        bm = blind.get(rid, {})
        arm = bm.get("arm") or rec.get("arm")
        inst = bm.get("instance_id") or rec.get("instance_id")
        if arm not in ARMS:
            raise DataError("run %s has invalid/missing arm: %r" % (rid, arm))
        if not inst:
            raise DataError("run %s has missing instance_id" % rid)

        rec_arm = rec.get("arm")
        if rec_arm is not None and rec_arm != arm:
            arm_mismatch += 1

        if blocked_reason:
            blocked_from_raw.append({"run_id": rid, "arm": arm, "instance_id": inst,
                                     "blocked_reason": blocked_reason})
            continue

        o = outcomes[rid]
        family = rec.get("family")
        family_code = rec.get("family_code") or _family_code_from_instance(inst)
        if not family:
            idx = None
            if isinstance(family_code, str) and family_code.startswith("F"):
                try:
                    idx = int(family_code[1:]) - 1
                except ValueError:
                    idx = None
            family = FAMILY_NAMES[idx] if (idx is not None and 0 <= idx < len(FAMILY_NAMES)) else family_code

        runs[rid] = {
            "run_id": rid,
            "arm": arm,
            "instance_id": inst,
            "family": family,
            "family_code": family_code,
            "outcome": o,
            "arm_order": bm.get("arm_order", rec.get("arm_order")),
        }
        d = instances[inst]
        d["family"] = family
        d["family_code"] = family_code
        d["arms"][arm] = {
            "n_calls": o["n_calls"],
            "n_hard": o["n_hard"],
            "n_soft": o["n_soft"],
            "task_any_fail": o["task_any_fail"],
            "task_success": o["task_success"],
            "omission_task": o["omission_task"],
            "retry_count": o["retry_count"],
            "run_codes": o["run_codes"],
            "per_call_codes": o["per_call_codes"],
        }

    # 读取外部 blocked.jsonl（若有）
    blocked_records = list(blocked_from_raw)
    if blocked_path and os.path.isfile(blocked_path):
        for rec in load_jsonl(blocked_path):
            rid = rec.get("run_id")
            bm = blind.get(rid, {}) if rid else {}
            arm = bm.get("arm") or rec.get("arm")
            blocked_records.append({
                "run_id": rid,
                "arm": arm,
                "instance_id": bm.get("instance_id") or rec.get("instance_id"),
                "blocked_reason": rec.get("blocked_reason", "unknown"),
            })

    _bseen = {}
    for b in blocked_records:
        _bseen[b.get("run_id") or ("__noid_%d" % len(_bseen))] = b
    blocked_records = list(_bseen.values())

    return {
        "runs": runs,
        "instances": dict(instances),
        "blocked": blocked_records,
        "integrity": {
            "raw_lines": len(raw),
            "unique_run_ids": len(seen),
            "duplicate_run_ids": dup_count,
            "arm_field_mismatch": arm_mismatch,
            "n_runs_used": len(runs),
            "n_instances": len(instances),
            "n_blocked": len(blocked_records),
        },
    }


def build_instance_rows(data, paired_only=False):
    rows = []
    for inst, d in data["instances"].items():
        a = d["arms"].get(ARM_A)
        b = d["arms"].get(ARM_B)
        if paired_only and (a is None or b is None):
            continue
        rows.append({
            "instance": inst,
            "family": d["family"],
            "nA": a["n_calls"] if a else 0,
            "hA": a["n_hard"] if a else 0,
            "nB": b["n_calls"] if b else 0,
            "hB": b["n_hard"] if b else 0,
        })
    return rows


# --------------------------------------------------------------------------- #
# 聚类 bootstrap / 置换检验
# --------------------------------------------------------------------------- #
def stratified_bootstrap_diff(rows, n_boot, seed):
    """按 family 分层、按 instance 聚类的 bootstrap：重采样 instance，汇总裁荷。"""
    if not rows:
        return np.array([np.nan])
    nA = np.asarray([r["nA"] for r in rows], float)
    hA = np.asarray([r["hA"] for r in rows], float)
    nB = np.asarray([r["nB"] for r in rows], float)
    hB = np.asarray([r["hB"] for r in rows], float)
    fams = np.asarray([r["family"] for r in rows], dtype=object)
    rng = np.random.default_rng(seed)
    boot_idx = np.empty((len(rows), n_boot), dtype=np.int64)
    for fam in sorted(set(fams.tolist())):
        idxs = np.where(fams == fam)[0]
        m = len(idxs)
        samp = rng.integers(0, m, size=(m, n_boot))
        boot_idx[idxs, :] = idxs[samp]
    with np.errstate(invalid="ignore", divide="ignore"):
        nA_b = nA[boot_idx].sum(axis=0)
        hA_b = hA[boot_idx].sum(axis=0)
        nB_b = nB[boot_idx].sum(axis=0)
        hB_b = hB[boot_idx].sum(axis=0)
        diff = hB_b / nB_b - hA_b / nA_b
    diff = diff[np.isfinite(diff)]
    if diff.size == 0:
        return np.array([np.nan])
    return diff


def permutation_diff(rows, n_perm, seed):
    """instance 内交换臂标签的配对置换检验（双侧）。"""
    paired = [r for r in rows if r["nA"] > 0 and r["nB"] > 0]
    if not paired:
        return {"p": None, "obs_diff_paired": None, "n_paired": 0}
    nA = np.asarray([r["nA"] for r in paired], float)
    hA = np.asarray([r["hA"] for r in paired], float)
    nB = np.asarray([r["nB"] for r in paired], float)
    hB = np.asarray([r["hB"] for r in paired], float)
    obs = hB.sum() / nB.sum() - hA.sum() / nA.sum()
    rng = np.random.default_rng(seed)
    m = len(paired)
    mask = rng.random((m, n_perm)) < 0.5
    sw_hA = np.where(mask, hB[:, None], hA[:, None])
    sw_hB = np.where(mask, hA[:, None], hB[:, None])
    sw_nA = np.where(mask, nB[:, None], nA[:, None])
    sw_nB = np.where(mask, nA[:, None], nB[:, None])
    with np.errstate(invalid="ignore", divide="ignore"):
        d = sw_hB.sum(axis=0) / sw_nB.sum(axis=0) - sw_hA.sum(axis=0) / sw_nA.sum(axis=0)
    d = d[np.isfinite(d)]
    if d.size == 0:
        return {"p": None, "obs_diff_paired": float(obs), "n_paired": m}
    p = (1.0 + float(np.sum(np.abs(d) >= abs(obs)))) / (d.size + 1.0)
    return {
        "p": p,
        "obs_diff_paired": float(obs),
        "n_paired": m,
        "n_perm_effective": int(d.size),
        "perm_diff_sd": float(np.std(d, ddof=1)) if d.size > 1 else None,
    }


# --------------------------------------------------------------------------- #
# 混合效应 logistic（随机截距 instance，Laplace 近似）
# --------------------------------------------------------------------------- #
def fit_mixed_logit(y, x, groups):
    """混合效应 logistic（随机截距 instance）：statsmodels BinomialBayesMixedGLM（变分贝叶斯）。
    OR/p 来自固定效应后验；p 为后验 z 近似（双侧）。边际概率差用 Gauss-Hermite 对随机截距积分。"""
    y = np.asarray(y, float)
    x = np.asarray(x, float)
    g = np.asarray(groups)
    uniq = np.unique(g)
    if len(uniq) < 2:
        return {"status": "UNDECIDABLE", "reason": "fewer than 2 clusters"}
    if y.min() == y.max():
        return {"status": "UNDECIDABLE", "reason": "no variation in outcome (all %g)" % y.min()}
    try:
        import pandas as pd
        from statsmodels.genmod.bayes_mixed_glm import BinomialBayesMixedGLM
    except Exception as exc:
        return {"status": "UNDECIDABLE", "reason": "statsmodels/pandas unavailable: %s" % exc}
    df = pd.DataFrame({"y": y, "arm": x, "g": [str(int(v)) for v in g]})
    try:
        md = BinomialBayesMixedGLM.from_formula("y ~ arm", {"g": "0 + C(g)"}, df)
        res = md.fit_vb()
        fe_mean = np.asarray(res.fe_mean, float)
        fe_sd = np.asarray(res.fe_sd, float)
        vcp_mean = np.asarray(res.vcp_mean, float)
    except Exception as exc:
        return {"status": "UNDECIDABLE", "reason": "BinomialBayesMixedGLM fit failed: %s" % exc}
    if (len(fe_mean) < 2 or not np.all(np.isfinite(fe_mean))
            or not np.all(np.isfinite(fe_sd)) or len(vcp_mean) < 1):
        return {"status": "UNDECIDABLE", "reason": "non-finite fixed-effect posterior",
                "fe_mean": [float(v) for v in fe_mean] if len(fe_mean) else []}
    b0 = float(fe_mean[0])
    b1 = float(fe_mean[1])
    sd1 = float(fe_sd[1])
    if sd1 <= 0 or not np.isfinite(sd1) or abs(b1) > 50:
        return {"status": "UNDECIDABLE", "reason": "invalid posterior sd/coefficient for arm",
                "beta0": b0, "beta_arm": b1, "se_beta_arm": sd1}
    z = b1 / sd1
    p = 2.0 * (1.0 - float(sps.norm.cdf(abs(z))))
    OR = math.exp(b1)
    or_ci = [math.exp(b1 - Z_ALPHA * sd1), math.exp(b1 + Z_ALPHA * sd1)]
    sigma = float(math.exp(vcp_mean[0]))

    nodes, weights = np.polynomial.hermite.hermgauss(40)
    wgt = weights / np.sqrt(np.pi)

    def marg_prob(xv):
        etas = b0 + b1 * xv + math.sqrt(2.0) * sigma * nodes
        ps = 1.0 / (1.0 + np.exp(-etas))
        return float(np.sum(wgt * ps))

    mpA = marg_prob(0.0)
    mpB = marg_prob(1.0)

    gee = _fit_gee_logit(y, x, g)
    return {
        "status": "OK",
        "method": "statsmodels.BinomialBayesMixedGLM (variational Bayes), random intercept = instance",
        "beta0": _sigfig(b0),
        "beta_arm": _sigfig(b1),
        "sigma_u": _sigfig(sigma),
        "se_beta_arm": _sigfig(sd1),
        "OR": _sigfig(OR),
        "OR_ci95": [_sigfig(or_ci[0]), _sigfig(or_ci[1])],
        "z": _sigfig(z),
        "p": _sigfig(p),
        "p_note": "two-sided normal approx from posterior mean/sd (variational Bayes); rounded to 4 significant figures for reproducibility",
        "marginal_prob_A": _sigfig(mpA),
        "marginal_prob_B": _sigfig(mpB),
        "marginal_prob_diff": _sigfig(mpB - mpA),
        "n_calls": int(len(y)),
        "n_clusters": int(len(uniq)),
        "gee_crosscheck": gee,
    }


def _fit_gee_logit(y, x, groups):
    """Population-averaged logistic GEE（exchangeable），作为混合效应子项的稳健交叉核对。"""
    try:
        import pandas as pd
        from statsmodels.genmod.generalized_estimating_equations import GEE
        from statsmodels.genmod.families import Binomial
        from statsmodels.genmod.cov_struct import Exchangeable
    except Exception as exc:
        return {"status": "UNAVAILABLE", "reason": str(exc)}
    try:
        df = pd.DataFrame({"y": np.asarray(y, float), "arm": np.asarray(x, float),
                           "g": np.asarray(groups)})
        model = GEE.from_formula("y ~ arm", groups="g", data=df, family=Binomial(),
                                 cov_struct=Exchangeable())
        r = model.fit()
        b1 = float(r.params["arm"])
        se = float(r.bse["arm"])
        z = b1 / se
        return {"status": "OK", "OR": math.exp(b1),
                "OR_ci95": [math.exp(b1 - Z_ALPHA * se), math.exp(b1 + Z_ALPHA * se)],
                "z": z, "p": 2.0 * (1.0 - float(sps.norm.cdf(abs(z))))}
    except Exception as exc:
        return {"status": "UNDECIDABLE", "reason": "GEE failed: %s" % exc}


# --------------------------------------------------------------------------- #
# 次终点：McNemar / Wilcoxon
# --------------------------------------------------------------------------- #
def mcnemar_paired(a_vals, b_vals):
    a = np.asarray(a_vals, dtype=bool)
    b = np.asarray(b_vals, dtype=bool)
    n = int(len(a))
    if n == 0:
        return {"n_pairs": 0, "status": "UNDECIDABLE", "reason": "no paired instances"}
    n00 = int(np.sum(~a & ~b))
    n01 = int(np.sum(~a & b))   # A=0,B=1
    n10 = int(np.sum(a & ~b))   # A=1,B=0
    n11 = int(np.sum(a & b))
    b_disc, c_disc = n01, n10
    if b_disc + c_disc == 0:
        p = 1.0
    else:
        p = float(sps.binomtest(min(b_disc, c_disc), b_disc + c_disc, 0.5,
                                alternative="two-sided").pvalue)
    rateA = (n10 + n11) / n
    rateB = (n01 + n11) / n
    diff = rateB - rateA  # = (n01 - n10)/n
    var = ((n01 + n10) - ((n01 - n10) ** 2) / n) / (n ** 2)
    se = math.sqrt(var) if var > 0 else 0.0
    ci = [diff - Z_ALPHA * se, diff + Z_ALPHA * se]
    return {
        "status": "OK",
        "n_pairs": n,
        "table": {"n00": n00, "n01_A0B1": n01, "n10_A1B0": n10, "n11": n11},
        "discordant": {"b": b_disc, "c": c_disc},
        "rate_A": rateA,
        "rate_B": rateB,
        "abs_diff_B_minus_A": diff,
        "se": se,
        "ci95_wald": [_finite(ci[0]), _finite(ci[1])],
        "p_mcnemar_exact": p,
    }


def wilcoxon_paired(a_vals, b_vals):
    a = np.asarray(a_vals, float)
    b = np.asarray(b_vals, float)
    n = int(len(a))
    if n == 0:
        return {"status": "UNDECIDABLE", "reason": "no paired instances"}
    d = b - a
    if np.all(d == 0):
        return {"status": "OK", "note": "all zero differences", "n_pairs": n,
                "statistic": None, "p": 1.0, "mean_A": float(a.mean()), "mean_B": float(b.mean()),
                "mean_diff": 0.0}
    try:
        res = sps.wilcoxon(b, a, zero_method="wilcox", correction=False, alternative="two-sided")
        stat = float(res.statistic)
        p = float(res.pvalue)
    except Exception as exc:
        return {"status": "UNDECIDABLE", "reason": "wilcoxon failed: %s" % exc, "n_pairs": n,
                "mean_A": float(a.mean()), "mean_B": float(b.mean()), "mean_diff": float(d.mean())}
    return {
        "status": "OK",
        "n_pairs": n,
        "statistic": stat,
        "p": p,
        "mean_A": float(a.mean()),
        "mean_B": float(b.mean()),
        "mean_diff": float(d.mean()),
        "median_diff": float(np.median(d)),
    }


# --------------------------------------------------------------------------- #
# 主终点
# --------------------------------------------------------------------------- #
def analyze_call_level(data, n_boot=10000, n_perm=10000, seed=DEFAULT_SEED, paired_only=False):
    rows = build_instance_rows(data, paired_only=paired_only)
    tot_nA = sum(r["nA"] for r in rows)
    tot_hA = sum(r["hA"] for r in rows)
    tot_nB = sum(r["nB"] for r in rows)
    tot_hB = sum(r["hB"] for r in rows)
    rateA = safediv(tot_hA, tot_nA)
    rateB = safediv(tot_hB, tot_nB)
    diff = rateB - rateA
    rrr = ((rateA - rateB) / rateA) if (rateA and rateA > 0) else None

    boot = stratified_bootstrap_diff(rows, n_boot, seed)
    if boot.size > 1:
        ci = [float(np.nanpercentile(boot, 2.5)), float(np.nanpercentile(boot, 97.5))]
        se_boot = float(np.nanstd(boot, ddof=1))
    else:
        ci = [None, None]
        se_boot = None

    perm = permutation_diff(rows, n_perm, seed + 17)

    y, x, g = [], [], []
    gmap = {}
    for r in rows:
        gi = gmap.setdefault(r["instance"], len(gmap))
        for _ in range(r["hA"]):
            y.append(1); x.append(0); g.append(gi)
        for _ in range(r["nA"] - r["hA"]):
            y.append(0); x.append(0); g.append(gi)
        for _ in range(r["hB"]):
            y.append(1); x.append(1); g.append(gi)
        for _ in range(r["nB"] - r["hB"]):
            y.append(0); x.append(1); g.append(gi)
    glmm = fit_mixed_logit(y, x, g) if y else {"status": "UNDECIDABLE", "reason": "no calls"}

    return {
        "n_instances": len(rows),
        "n_calls_A": int(tot_nA),
        "n_calls_B": int(tot_nB),
        "n_hard_A": int(tot_hA),
        "n_hard_B": int(tot_hB),
        "rate_A": _finite(rateA),
        "rate_B": _finite(rateB),
        "abs_diff_B_minus_A": _finite(diff),
        "relative_risk_reduction": _finite(rrr),
        "bootstrap": {
            "n_boot": int(n_boot),
            "ci95_percentile": [_finite(ci[0]), _finite(ci[1])],
            "sd": _finite(se_boot),
            "seed": seed,
        },
        "permutation": perm,
        "mixed_effects_logistic": glmm,
        "paired_only": paired_only,
    }


def analyze_task_endpoint(data, field):
    a_vals, b_vals = [], []
    for inst, d in data["instances"].items():
        a = d["arms"].get(ARM_A)
        b = d["arms"].get(ARM_B)
        if a is None or b is None:
            continue
        av = a.get(field)
        bv = b.get(field)
        if av is None or bv is None:
            continue
        a_vals.append(1 if av else 0)
        b_vals.append(1 if bv else 0)
    result = mcnemar_paired(a_vals, b_vals)
    result["field"] = field
    return result


def analyze_retry(data):
    a_retry, b_retry = [], []
    a_any, b_any = [], []
    for inst, d in data["instances"].items():
        a = d["arms"].get(ARM_A)
        b = d["arms"].get(ARM_B)
        if a is None or b is None:
            continue
        a_retry.append(a["retry_count"])
        b_retry.append(b["retry_count"])
        a_any.append(1 if a["retry_count"] >= 1 else 0)
        b_any.append(1 if b["retry_count"] >= 1 else 0)
    wil = wilcoxon_paired(a_retry, b_retry)
    mc_any = mcnemar_paired(a_any, b_any)
    return {
        "wilcoxon_retry_count": wil,
        "any_retry_mcnemar": mc_any,
        "n_pairs": len(a_retry),
    }


def analyze_composition(data):
    out = {}
    for arm in ARMS:
        runs = [r for r in data["runs"].values() if r["arm"] == arm]
        n_runs = len(runs)
        call_total = sum(r["outcome"]["n_calls"] for r in runs)
        run_code_counts = Counter()
        call_code_counts = Counter()
        for r in runs:
            o = r["outcome"]
            run_code_counts.update(o["run_codes"])
            for codes in o["per_call_codes"]:
                call_code_counts.update(codes)
        out[arm] = {
            "n_runs": n_runs,
            "call_total": int(call_total),
            "run_counts": {c: int(run_code_counts.get(c, 0)) for c in ALL_CODES},
            "run_rates": {c: _finite(safediv(run_code_counts.get(c, 0), n_runs)) for c in ALL_CODES},
            "call_counts": {c: int(call_code_counts.get(c, 0)) for c in ALL_CODES},
            "call_rates": {c: _finite(safediv(call_code_counts.get(c, 0), call_total)) for c in ALL_CODES},
        }
    return out


def bh_fdr(pvals):
    """Benjamini-Hochberg FDR，返回与输入对齐的 adjusted p（None 保持 None）。"""
    pvals = list(pvals)
    m = len(pvals)
    adj = [None] * m
    if m == 0:
        return adj
    valid = [i for i in range(m) if pvals[i] is not None]
    valid_sorted = sorted(valid, key=lambda i: pvals[i])
    nv = len(valid_sorted)
    prev = 1.0
    for rank in range(nv - 1, -1, -1):
        i = valid_sorted[rank]
        val = pvals[i] * nv / (rank + 1)
        val = min(val, prev)
        adj[i] = min(1.0, float(val))
        prev = adj[i]
    return adj


def analyze_family(data, n_boot=2000, n_perm=2000, seed=DEFAULT_SEED):
    all_rows = build_instance_rows(data, paired_only=False)
    fams = sorted(set(r["family"] for r in all_rows if r["family"] is not None))
    results = []
    for i, fam in enumerate(fams):
        rows = [r for r in all_rows if r["family"] == fam]
        tot_nA = sum(r["nA"] for r in rows)
        tot_hA = sum(r["hA"] for r in rows)
        tot_nB = sum(r["nB"] for r in rows)
        tot_hB = sum(r["hB"] for r in rows)
        rateA = safediv(tot_hA, tot_nA)
        rateB = safediv(tot_hB, tot_nB)
        diff = rateB - rateA
        boot = stratified_bootstrap_diff(rows, n_boot, seed + 7919 * (i + 1))
        if boot.size > 1 and np.all(np.isfinite(boot)):
            ci = [float(np.nanpercentile(boot, 2.5)), float(np.nanpercentile(boot, 97.5))]
        else:
            ci = [None, None]
        perm = permutation_diff(rows, n_perm, seed + 104729 * (i + 1))
        results.append({
            "family": fam,
            "n_instances": len(rows),
            "n_calls_A": int(tot_nA),
            "n_calls_B": int(tot_nB),
            "n_hard_A": int(tot_hA),
            "n_hard_B": int(tot_hB),
            "rate_A": _finite(rateA),
            "rate_B": _finite(rateB),
            "abs_diff_B_minus_A": _finite(diff),
            "ci95_percentile": [_finite(ci[0]), _finite(ci[1])],
            "p_perm": perm.get("p"),
            "n_pairs": perm.get("n_paired"),
        })
    adj = bh_fdr([r["p_perm"] for r in results])
    for r, a in zip(results, adj):
        r["p_bh_fdr"] = a
    return results


def conditional_power(diff, se):
    if diff is None or se is None or se <= 0:
        return None
    z = abs(diff) / se
    return float(sps.norm.cdf(z - Z_ALPHA) + sps.norm.cdf(-z - Z_ALPHA))


def compute_mdes(main_result, task_any):
    out = {}
    se = main_result["bootstrap"].get("sd")
    diff = main_result.get("abs_diff_B_minus_A")
    if se and se > 0:
        out["call_level"] = {
            "se_diff": se,
            "mdes_pp_80pct_power": (Z_ALPHA + Z_POWER) * se,
            "posterior_power_at_observed": conditional_power(diff, se),
            "observed_abs_diff": diff,
        }
    else:
        out["call_level"] = {"se_diff": None,
                             "mdes_pp_80pct_power": None,
                             "posterior_power_at_observed": None,
                             "observed_abs_diff": diff}
    if task_any and task_any.get("status") == "OK":
        se_t = task_any.get("se")
        diff_t = task_any.get("abs_diff_B_minus_A")
        out["task_any_fail"] = {
            "se_diff": se_t,
            "mdes_pp_80pct_power": (Z_ALPHA + Z_POWER) * se_t if se_t else None,
            "posterior_power_at_observed": conditional_power(diff_t, se_t),
            "observed_abs_diff": diff_t,
            "n_pairs": task_any.get("n_pairs"),
        }
    else:
        out["task_any_fail"] = {"status": "UNDECIDABLE"}
    return out


def analyze_blocked(data):
    counts = {ARM_A: 0, ARM_B: 0}
    reasons = Counter()
    for b in data["blocked"]:
        arm = b.get("arm")
        if arm in counts:
            counts[arm] += 1
        reasons[str(b.get("blocked_reason"))] += 1
    completed = {arm: 0 for arm in ARMS}
    for r in data["runs"].values():
        if r["arm"] in completed:
            completed[r["arm"]] += 1
    total = {arm: counts[arm] + completed[arm] for arm in ARMS}
    rate = {arm: _finite(safediv(counts[arm], total[arm])) for arm in ARMS}
    flag = any((rate[arm] is not None and rate[arm] > 0.10) for arm in ARMS)
    result = {
        "blocked_counts": counts,
        "completed_counts": completed,
        "attempted_total": total,
        "blocked_rate": rate,
        "reasons": dict(reasons),
        "exceeds_10pct": bool(flag),
        "note": "",
    }
    if flag:
        result["note"] = ("某臂 BLOCKED > 10%：追加完成者分析 + 敏感性分析，"
                          "主分析结论需标注为完成者口径。")
        # 完成者分析：只用两臂都完成的 instance
        completer = analyze_call_level(data, n_boot=10000, n_perm=10000, paired_only=True)
        result["completer_analysis"] = completer
        # 敏感性：BLOCKED 视为任务失败（最坏情形）
        sens = {}
        for arm in ARMS:
            runs = [r for r in data["runs"].values() if r["arm"] == arm]
            any_fail = sum(1 for r in runs if r["outcome"]["task_any_fail"])
            success = sum(1 for r in runs if r["outcome"]["task_success"] is True)
            attempted = completed[arm] + counts[arm]
            sens[arm] = {
                "task_any_fail_worstcase_rate": _finite(safediv(any_fail + counts[arm], attempted)),
                "task_success_worstcase_rate": _finite(safediv(success, attempted)),
                "attempted": attempted,
            }
        result["sensitivity_worstcase"] = sens
    return result


# --------------------------------------------------------------------------- #
# 结果汇总 / 报告表 / 图
# --------------------------------------------------------------------------- #
def run_analysis(raw_path, blind_map_path, blocked_path, out_dir,
                 n_boot=10000, n_perm=10000, seed=DEFAULT_SEED, emit_report_md=False):
    data = build_dataset(raw_path, blind_map_path, blocked_path)

    main = analyze_call_level(data, n_boot=n_boot, n_perm=n_perm, seed=seed)
    secondary = {
        "task_any_fail": analyze_task_endpoint(data, "task_any_fail"),
        "task_success": analyze_task_endpoint(data, "task_success"),
        "omission_task": analyze_task_endpoint(data, "omission_task"),
    }
    retry = analyze_retry(data)
    composition = analyze_composition(data)
    family = analyze_family(data, seed=seed)
    mdes = compute_mdes(main, secondary["task_any_fail"])
    blocked = analyze_blocked(data)

    warnings = []
    glmm = main.get("mixed_effects_logistic", {})
    if glmm.get("status") != "OK":
        warnings.append("主终点混合效应 logistic 子项 UNDECIDABLE：%s" % glmm.get("reason"))
    if data["integrity"]["arm_field_mismatch"]:
        warnings.append("raw 的 arm 字段与 blind_map 有 %d 处不一致（本脚本以 blind_map 为准）"
                        % data["integrity"]["arm_field_mismatch"])
    if data["integrity"]["duplicate_run_ids"]:
        warnings.append("raw 有 %d 个重复 run_id（已按最后一条保留）"
                        % data["integrity"]["duplicate_run_ids"])
    if blocked.get("exceeds_10pct"):
        warnings.append("BLOCKED > 10%，已追加完成者分析 + 敏感性分析。")

    results = {
        "meta": {
            "experiment_id": EXPERIMENT_ID,
            "generated_by": "analysis/analyze.py",
            "seed": seed,
            "n_boot": n_boot,
            "n_perm": n_perm,
            "arms": list(ARMS),
            "raw_path": os.path.abspath(raw_path),
            "blind_map_path": os.path.abspath(blind_map_path),
            "blocked_path": os.path.abspath(blocked_path) if blocked_path else None,
            "scipy_version": getattr(sps, "__version__", None),
        },
        "integrity": data["integrity"],
        "main_endpoint": main,
        "secondary_endpoints": secondary,
        "retry": retry,
        "composition": composition,
        "family": family,
        "mdes_power": mdes,
        "blocked": blocked,
        "warnings": warnings,
    }

    try:
        _maybe_plot_forest(results, os.path.join(out_dir, "figures"))
    except Exception as exc:  # 图失败不阻断；表格仍可用
        results["warnings"].append("forest plot failed: %s" % exc)

    os.makedirs(out_dir, exist_ok=True)
    write_json(os.path.join(out_dir, "results.json"), results)
    tables = render_tables(results)
    write_text(os.path.join(out_dir, "report_tables.md"), tables)
    if emit_report_md:
        write_text(os.path.join(out_dir, "report.md"), render_report_md(results))
    return results


def _pct(x):
    if x is None:
        return "NA"
    return "%.2f%%" % (100.0 * x)


def _f3(x):
    if x is None:
        return "NA"
    return "%.4f" % x


def _f3p(x):
    if x is None:
        return "NA"
    return "%.3f" % x


def _pp(x):
    if x is None:
        return "NA"
    return "%+.2f pp" % (100.0 * x)


def _ci(ci):
    if not ci or ci[0] is None or ci[1] is None:
        return "NA"
    return "[%+.2f, %+.2f] pp" % (100.0 * ci[0], 100.0 * ci[1])


def render_tables(res):
    lines = []
    lines.append("# WCEA 统计结果表（由 analyze.py 生成）\n")
    lines.append("> 口径：绝对差 = B_hint − A_native（负值 = 提示降低失败率）；"
                 "p>0.05 一律表述为“未检出”，不写“无差异”。\n")
    main = res["main_endpoint"]
    glmm = main.get("mixed_effects_logistic", {})
    perm = main.get("permutation", {})
    lines.append("## 1. 主终点：call-level `call_hard_fail`\n")
    lines.append("| 指标 | 数值 |")
    lines.append("|---|---|")
    lines.append("| n instances | %d |" % main["n_instances"])
    lines.append("| calls A / B | %d / %d |" % (main["n_calls_A"], main["n_calls_B"]))
    lines.append("| hard fails A / B | %d / %d |" % (main["n_hard_A"], main["n_hard_B"]))
    lines.append("| 绝对基线率 A | %s |" % _pct(main["rate_A"]))
    lines.append("| 绝对基线率 B | %s |" % _pct(main["rate_B"]))
    lines.append("| 绝对差 (B-A) | %s |" % _pp(main["abs_diff_B_minus_A"]))
    lines.append("| 相对风险降低 RRR | %s |" % _pct(main["relative_risk_reduction"]))
    lines.append("| 聚类 bootstrap 95%% CI | %s |" % _ci(main["bootstrap"]["ci95_percentile"]))
    lines.append("| bootstrap SD | %s |" % _f3(main["bootstrap"].get("sd")))
    lines.append("| 置换检验 p | %s |" % _f3p(perm.get("p")))
    if glmm.get("status") == "OK":
        lines.append("| 混合效应 OR (B vs A) | %s |" % _f3(glmm.get("OR")))
        lines.append("| OR 95%% CI | [%s, %s] |" % (_f3(glmm["OR_ci95"][0]), _f3(glmm["OR_ci95"][1])))
        lines.append("| 混合效应 p | %s |" % _f3p(glmm.get("p")))
        lines.append("| 边际概率差 (B-A) | %s |" % _pp(glmm.get("marginal_prob_diff")))
        lines.append("| sigma_u | %s |" % _f3(glmm.get("sigma_u")))
    else:
        lines.append("| 混合效应 logistic | UNDECIDABLE：%s |" % glmm.get("reason"))
    lines.append("")

    lines.append("## 2. 关键次终点（配对 McNemar 精确检验）\n")
    lines.append("| 终点 | rate A | rate B | 绝对差 (B-A) | 95% CI (Wald) | b/c | p | n_pairs |")
    lines.append("|---|---|---|---|---|---|---|---|")
    for name in ("task_any_fail", "task_success", "omission_task"):
        r = res["secondary_endpoints"][name]
        if r.get("status") != "OK":
            lines.append("| %s | - | - | - | - | - | UNDECIDABLE | 0 |" % name)
            continue
        lines.append("| %s | %s | %s | %s | %s | %d/%d | %s | %d |" % (
            name, _pct(r["rate_A"]), _pct(r["rate_B"]), _pp(r["abs_diff_B_minus_A"]),
            _ci(r["ci95_wald"]), r["discordant"]["b"], r["discordant"]["c"],
            _f3p(r["p_mcnemar_exact"]), r["n_pairs"]))
    lines.append("")

    lines.append("## 3. retry_count\n")
    wil = res["retry"]["wilcoxon_retry_count"]
    anyr = res["retry"]["any_retry_mcnemar"]
    lines.append("| 指标 | 数值 |")
    lines.append("|---|---|")
    lines.append("| n pairs | %d |" % res["retry"]["n_pairs"])
    lines.append("| mean retry A / B | %s / %s |" % (_f3(wil.get("mean_A")), _f3(wil.get("mean_B"))))
    lines.append("| Wilcoxon p | %s |" % _f3p(wil.get("p")))
    if anyr.get("status") == "OK":
        lines.append("| >=1 retry: rate A / B | %s / %s |" % (_pct(anyr["rate_A"]), _pct(anyr["rate_B"])))
        lines.append("| >=1 retry: McNemar p | %s |" % _f3p(anyr["p_mcnemar_exact"]))
    lines.append("")

    lines.append("## 4. 失败构成（run-level 次数 / 率）\n")
    comp = res["composition"]
    lines.append("| code | A run 次数 | A run 率 | B run 次数 | B run 率 |")
    lines.append("|---|---|---|---|---|")
    for code in ALL_CODES:
        a = comp[ARM_A]
        b = comp[ARM_B]
        lines.append("| %s | %d | %s | %d | %s |" % (
            code, a["run_counts"][code], _pct(a["run_rates"][code]),
            b["run_counts"][code], _pct(b["run_rates"][code])))
    lines.append("")
    lines.append("> call-level 构成见 results.json `composition.<arm>.call_counts` / `call_rates`。\n")

    lines.append("## 5. 按 family 分层（探索，BH-FDR）\n")
    lines.append("| family | n_inst | calls A/B | rate A | rate B | diff (B-A) | 95% CI | p_perm | p_BH |")
    lines.append("|---|---|---|---|---|---|---|---|---|")
    for r in res["family"]:
        lines.append("| %s | %d | %d/%d | %s | %s | %s | %s | %s | %s |" % (
            r["family"], r["n_instances"], r["n_calls_A"], r["n_calls_B"],
            _pct(r["rate_A"]), _pct(r["rate_B"]), _pp(r["abs_diff_B_minus_A"]),
            _ci(r["ci95_percentile"]), _f3p(r.get("p_perm")), _f3p(r.get("p_bh_fdr"))))
    lines.append("")

    lines.append("## 6. 观测 MDES 与后验功效\n")
    mp = res["mdes_power"]
    for key in ("call_level", "task_any_fail"):
        v = mp.get(key, {})
        if v.get("status") == "UNDECIDABLE":
            lines.append("- %s: UNDECIDABLE" % key)
            continue
        lines.append("- %s: SE=%s, MDES(80%% power)=%s, 后验功效@观测效应=%s" % (
            key, _f3(v.get("se_diff")),
            _pp(v.get("mdes_pp_80pct_power")),
            _f3p(v.get("posterior_power_at_observed"))))
    lines.append("")

    lines.append("## 7. BLOCKED 与完整性\n")
    bl = res["blocked"]
    lines.append("- BLOCKED 计数 A/B：%d / %d；完成 A/B：%d / %d" % (
        bl["blocked_counts"][ARM_A], bl["blocked_counts"][ARM_B],
        bl["completed_counts"][ARM_A], bl["completed_counts"][ARM_B]))
    lines.append("- BLOCKED 率 A/B：%s / %s；超过 10%%：%s" % (
        _pct(bl["blocked_rate"][ARM_A]), _pct(bl["blocked_rate"][ARM_B]),
        bl["exceeds_10pct"]))
    lines.append("- 完整性：raw_lines=%d, unique=%d, dup=%d, arm_mismatch=%d" % (
        res["integrity"]["raw_lines"], res["integrity"]["unique_run_ids"],
        res["integrity"]["duplicate_run_ids"], res["integrity"]["arm_field_mismatch"]))
    if bl.get("note"):
        lines.append("- 备注：%s" % bl["note"])
    lines.append("")
    return "\n".join(lines)


def _maybe_plot_forest(res, fig_dir):
    if not HAVE_MPL:
        return
    fam = [r for r in res["family"]
           if r.get("abs_diff_B_minus_A") is not None
           and r.get("ci95_percentile", [None, None])[0] is not None]
    if not fam:
        return
    os.makedirs(fig_dir, exist_ok=True)
    fig, ax = plt.subplots(figsize=(8, max(3, 0.4 * len(fam) + 1)))
    ys = np.arange(len(fam))
    diffs = np.array([r["abs_diff_B_minus_A"] for r in fam]) * 100.0
    lo = np.array([r["ci95_percentile"][0] for r in fam]) * 100.0
    hi = np.array([r["ci95_percentile"][1] for r in fam]) * 100.0
    xerr = np.vstack([diffs - lo, hi - diffs])
    ax.errorbar(diffs, ys, xerr=xerr, fmt="o", color="#1f77b4", ecolor="#444",
                capsize=3, lw=1)
    ax.axvline(0, color="red", linestyle="--", lw=1)
    ax.set_yticks(ys)
    ax.set_yticklabels([r["family"] for r in fam], fontsize=8)
    ax.set_xlabel("call_hard_fail risk difference B-A (pp)  [negative = hint reduces failures]")
    ax.set_title("WCEA per-family call_hard_fail effect (bootstrap 95% CI, exploratory)")
    ax.invert_yaxis()
    fig.tight_layout()
    fig.savefig(os.path.join(fig_dir, "forest_family.png"), dpi=140)
    plt.close(fig)


def render_report_md(res):
    main = res["main_endpoint"]
    lines = []
    lines.append("# WCEA 统计分析报告（自动生成草稿）\n")
    lines.append("> 由 `analysis/analyze.py` 生成；最终建议由中层收口，本文件不含最终决策建议。\n")
    lines.append("## 主结果\n")
    lines.append(render_tables(res))
    lines.append("")
    lines.append("## 外推限制\n")
    lines.append("- mini-harness ≠ eureka runtime：本实验只隔离模型层 + 工具层的环境提示效应，"
                 "不复现 prokaryon 30s lease、治理拒绝、cherry UI、桥接重试；不能外推到 f38-b 空窗。\n")
    lines.append("- 单模型（deepseek-flash）、主实验单一温度（0.7）；不外推到其他模型。\n")
    lines.append("- 任务套件为本组构造，绝对基线率未必代表真实工作负载；使用 12+ 族随机化降低但不消除偏差。\n")
    lines.append("- 编码双解码会掩盖部分工具层编码失败（见设计稿 §11）。\n")
    return "\n".join(lines)


# --------------------------------------------------------------------------- #
# 合成数据（红先证 selftest 用；字段严格按 SCHEMA §2 最小集）
# --------------------------------------------------------------------------- #
def generate_synthetic(p_fail_A, p_fail_B, seed, n_families=12, instances_per_family=6,
                       phase="main", tag="syn"):
    rng = np.random.default_rng(seed)
    records = []
    blind = {}
    seq = 0
    fam_codes = ["F%02d" % (i + 1) for i in range(n_families)]
    for fi, code in enumerate(fam_codes):
        family = FAMILY_NAMES[fi] if fi < len(FAMILY_NAMES) else "fam_%02d" % fi
        for v in range(1, instances_per_family + 1):
            inst = "%s_v%02d" % (code, v)
            arm_order = "A_first" if ((v + fi) % 2 == 0) else "B_first"
            for arm in ARMS:
                seq += 1
                p = p_fail_A if arm == ARM_A else p_fail_B
                n_calls = int(rng.integers(1, 4))
                call_records = []
                outcome_codes = set()
                any_h = False
                any_s = False
                for s in range(1, n_calls + 1):
                    h = bool(rng.random() < p)
                    soft = (not h) and bool(rng.random() < 0.04)
                    codes = []
                    if h:
                        codes.append("H1" if rng.random() < 0.8 else "H3")
                    if soft:
                        codes.append("S1")
                    call_records.append({
                        "seq": s, "round": 1, "name": "run_command",
                        "hard_fail": h, "soft_fail": soft, "codes": codes,
                        "rc": 1 if h else 0, "timed_out": False,
                        "path_not_allowed": False, "retry_after_fail": False,
                        "same_command_retry": False,
                    })
                    outcome_codes.update(codes)
                    any_h = any_h or h
                    any_s = any_s or soft
                task_any_fail = bool(any_h or any_s)
                success = 0 if any_h else 1
                if rng.random() < 0.10:
                    success = 1 - success
                oracle_ok = bool(success)
                omission_task = bool(rng.random() < 0.03)
                first = None
                for i, c in enumerate(call_records):
                    if c["hard_fail"] or c["soft_fail"]:
                        first = i
                        break
                retry_count = 0 if first is None else len(call_records) - (first + 1)
                if first is not None and rng.random() < 0.3:
                    retry_count += int(rng.integers(1, 3))
                rid = "%s_%s_%s_%04d" % (phase, inst, arm, seq)
                rec = {
                    "run_id": rid, "phase": phase, "instance_id": inst,
                    "family": family, "family_code": code, "arm": arm,
                    "arm_order": arm_order, "seq": seq,
                    "messages": [], "tool_calls": [], "tool_results": [],
                    "call_records": call_records, "final_answer": "synth",
                    "rounds": 1, "oracle_ok": oracle_ok,
                    "outcome_codes": sorted(outcome_codes),
                    "retry_count": retry_count, "api_retries": 0, "wall_ms": 100,
                    "blocked_reason": None, "finish_reasons": ["tool_calls"],
                    "decode_notes": {"any_uncertain": False, "used": ["utf-8"]},
                    "call_count": n_calls, "hard_call_count": int(any_h),
                    "task_any_fail": task_any_fail, "task_success": oracle_ok,
                    "omission_task": omission_task, "tool_model": "deepseek-flash",
                    "temperature": 0.7,
                }
                records.append(rec)
                blind[rid] = {"arm": arm, "instance_id": inst, "arm_order": arm_order}
    return records, blind


# --------------------------------------------------------------------------- #
# 红先证 selftest
# --------------------------------------------------------------------------- #
def run_selftest(base_dir, seed=DEFAULT_SEED, n_families=12, instances_per_family=6,
                 n_boot=10000, n_perm=10000):
    fixture_root = os.path.join(base_dir, "_selftest_fixture")
    cases = {
        "eff15": {"p_fail_A": 0.40, "p_fail_B": 0.25, "seed": seed},
        "null": {"p_fail_A": 0.35, "p_fail_B": 0.35, "seed": seed + 7},
    }
    out = {"generated_with_seed": seed, "cases": {}, "checks": {}, "all_passed": False}

    for name, params in cases.items():
        d = os.path.join(fixture_root, name)
        records, blind = generate_synthetic(
            params["p_fail_A"], params["p_fail_B"], seed=params["seed"],
            n_families=n_families, instances_per_family=instances_per_family,
            tag=name)
        os.makedirs(d, exist_ok=True)
        raw_path = os.path.join(d, "raw.jsonl")
        blind_path = os.path.join(d, "blind_map.json")
        write_jsonl(raw_path, records)
        write_json(blind_path, blind)

        res = run_analysis(raw_path, blind_path, None, d,
                           n_boot=n_boot, n_perm=n_perm, seed=seed)
        glmm = res["main_endpoint"].get("mixed_effects_logistic", {})
        perm = res["main_endpoint"].get("permutation", {})
        p_glmm = glmm.get("p") if glmm.get("status") == "OK" else None
        p_perm = perm.get("p")

        fams_ok = len(res["family"]) >= 6
        sec = res["secondary_endpoints"]["task_any_fail"]
        sec_ok = sec.get("status") == "OK" and sec.get("n_pairs", 0) > 0
        comp_ok = all(res["composition"][ARM_A]["run_counts"][c] >= 0 for c in ALL_CODES)
        retry_ok = res["retry"]["n_pairs"] > 0

        if name == "eff15":
            passed = (p_glmm is not None and p_glmm < 0.05
                      and p_perm is not None and p_perm < 0.05
                      and fams_ok and sec_ok and retry_ok)
        else:
            passed = (p_glmm is not None and p_glmm > 0.05
                      and p_perm is not None and p_perm > 0.05
                      and fams_ok and sec_ok and retry_ok)

        out["cases"][name] = {
            "generation": {
                "p_fail_A": params["p_fail_A"],
                "p_fail_B": params["p_fail_B"],
                "n_families": n_families,
                "instances_per_family": instances_per_family,
                "seed": params["seed"],
                "n_run_records": len(records),
            },
            "main_diff_B_minus_A": res["main_endpoint"].get("abs_diff_B_minus_A"),
            "rate_A": res["main_endpoint"].get("rate_A"),
            "rate_B": res["main_endpoint"].get("rate_B"),
            "p_glmm": p_glmm,
            "p_perm": p_perm,
            "glmm_status": glmm.get("status"),
            "glmm_OR": glmm.get("OR"),
            "bootstrap_ci95": res["main_endpoint"]["bootstrap"]["ci95_percentile"],
            "n_families_reported": len(res["family"]),
            "secondary_task_any_fail_status": sec.get("status"),
            "secondary_task_any_fail_p": sec.get("p_mcnemar_exact"),
            "retry_n_pairs": res["retry"]["n_pairs"],
            "fixture_raw": raw_path,
            "fixture_blind_map": blind_path,
            "fixture_results": os.path.join(d, "results.json"),
            "passed": bool(passed),
            "expected": ("p<0.05 (detect)" if name == "eff15" else "p>0.05 (not detect)"),
        }
        out["checks"][name] = {
            "glmm_ok": glmm.get("status") == "OK",
            "family_table": fams_ok,
            "secondary_mcnemar": sec_ok,
            "composition": comp_ok,
            "retry": retry_ok,
            "passed": bool(passed),
        }

    out["all_passed"] = all(c["passed"] for c in out["cases"].values())
    redfirst_dir = os.path.join(base_dir, "redfirst")
    write_json(os.path.join(redfirst_dir, "selftest_result.json"), out)
    return out


# --------------------------------------------------------------------------- #
# CLI
# --------------------------------------------------------------------------- #
def _default_paths():
    here = os.path.dirname(os.path.abspath(__file__))
    base = os.path.abspath(os.path.join(here, ".."))
    return (
        os.path.join(base, "runs", "main", "raw.jsonl"),
        os.path.join(base, "runs", "main", "blind_map.json"),
        os.path.join(base, "runs", "blocked.jsonl"),
    )


def main(argv=None):
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

    here = os.path.dirname(os.path.abspath(__file__))
    d_raw, d_blind, d_blocked = _default_paths()

    ap = argparse.ArgumentParser(description="WCEA statistical analysis (leaf C)")
    ap.add_argument("--raw", default=d_raw)
    ap.add_argument("--blind-map", default=d_blind)
    ap.add_argument("--blocked", default=d_blocked)
    ap.add_argument("--out-dir", default=here)
    ap.add_argument("--n-boot", type=int, default=10000)
    ap.add_argument("--n-perm", type=int, default=10000)
    ap.add_argument("--seed", type=int, default=DEFAULT_SEED)
    ap.add_argument("--selftest", action="store_true")
    ap.add_argument("--emit-report-md", action="store_true")
    args = ap.parse_args(argv)

    if args.selftest:
        res = run_selftest(here, seed=args.seed, n_boot=args.n_boot, n_perm=args.n_perm)
        for name, c in res["cases"].items():
            print("[selftest] %-6s expected=%s diff=%s p_glmm=%s p_perm=%s passed=%s" % (
                name, c["expected"], c["main_diff_B_minus_A"], c["p_glmm"], c["p_perm"],
                c["passed"]))
        print("[selftest] ALL_PASSED=%s -> redfirst/selftest_result.json" % res["all_passed"])
        return 0 if res["all_passed"] else 1

    try:
        res = run_analysis(args.raw, args.blind_map, args.blocked, args.out_dir,
                           n_boot=args.n_boot, n_perm=args.n_perm, seed=args.seed,
                           emit_report_md=args.emit_report_md)
    except DataError as exc:
        print("ERROR: %s" % exc, file=sys.stderr)
        return 2

    m = res["main_endpoint"]
    print("[wcea] main call_hard_fail: rate_A=%s rate_B=%s diff(B-A)=%s 95%%CI=%s" % (
        _pct(m["rate_A"]), _pct(m["rate_B"]), _pp(m["abs_diff_B_minus_A"]),
        _ci(m["bootstrap"]["ci95_percentile"])))
    g = m.get("mixed_effects_logistic", {})
    if g.get("status") == "OK":
        print("[wcea] GLMM OR=%.3f p=%.4f marginal_diff=%s" % (
            g["OR"], g["p"], _pp(g["marginal_prob_diff"])))
    else:
        print("[wcea] GLMM UNDECIDABLE: %s" % g.get("reason"))
    print("[wcea] outputs -> %s/results.json, report_tables.md, figures/" % args.out_dir)
    for w in res.get("warnings", []):
        print("[wcea][warn] %s" % w)
    return 0


if __name__ == "__main__":
    sys.exit(main())

