#!/usr/bin/env python3
"""
Still Ours? — Unified 3-Chapter (~2,000 Paintings) Multi-Dimensional Mathematical Discovery Engine
==================================================================================================
Operates on the complete v1.2 unified Parquet dataset (Death + Love + Freedom, ~1,980 verified runs,
21 full longitudinal models + 6 Death sieve models) with ZERO LLM judges and 100% deterministic math.

Runs 8 orthogonal statistical probes to discover blind spots, counter-intuitive laws, and
testable hypotheses across visual geometry, color physics, p5.js code complexity, reasoning tokens,
rhetoric-geometry decoupling, cross-lingual shifts, and between-lab convergence.
"""
import argparse
import collections
import glob
import io
import json
import math
import os
import re
import zlib
import numpy as np
import pyarrow as pa
import pyarrow.parquet as pq
from PIL import Image
from scipy import stats
from still_ours.report import detect_lang, opens_with_negation, preaching_not_but

DEFAULT_PARQUET_GLOB = os.environ.get("STILL_OURS_PARQUET_GLOB", "data/train-*.parquet")
DEFAULT_OUT_JSON = "tables/three_chapter_math_results_v1_2.json"

P5_BUILTINS = {
    "setup", "draw", "createCanvas", "background", "fill", "noFill", "stroke", "noStroke",
    "strokeWeight", "ellipse", "circle", "rect", "line", "point", "triangle", "quad",
    "beginShape", "endShape", "vertex", "bezierVertex", "curveVertex", "arc", "push", "pop",
    "translate", "rotate", "scale", "noise", "noiseSeed", "random", "randomSeed", "map",
    "constrain", "lerp", "lerpColor", "color", "red", "green", "blue", "alpha", "colorMode",
    "RGB", "HSB", "HSL", "blendMode", "ADD", "BLEND", "MULTIPLY", "SCREEN", "width", "height",
    "TWO_PI", "PI", "HALF_PI", "sin", "cos", "tan", "atan2", "sqrt", "pow", "abs", "min", "max",
    "floor", "ceil", "round", "dist", "noLoop", "frameCount", "drawingContext",
}


def era_months(s: str) -> int:
    m = re.search(r"(\d{4})-(\d{2})", s or "")
    return (int(m.group(1)) - 2024) * 12 + (int(m.group(2)) - 8) if m else 0


def extract_visual_features(im: Image.Image):
    """Extract deterministic visual geometry & chromatic physics features."""
    rgb16 = np.asarray(im.resize((16, 20), Image.Resampling.BILINEAR), dtype=np.float32) / 255.0
    v = rgb16.ravel()
    vn = v - v.mean()
    nrm = float(np.linalg.norm(vn))
    u16 = (vn / nrm) if nrm >= 1e-6 else None

    # 64x80 grayscale & RGB for spatial/chromatic features
    rgb64 = np.asarray(im.resize((64, 80), Image.Resampling.BILINEAR), dtype=np.float32) / 255.0
    gray = 0.299 * rgb64[:, :, 0] + 0.587 * rgb64[:, :, 1] + 0.114 * rgb64[:, :, 2]

    lum_mean = float(gray.mean())
    lum_std = float(gray.std())
    dark_collapse = 1.0 if lum_mean < 0.20 else 0.0

    # Row-demeaned horizontal mirror symmetry S_LR & column-demeaned vertical S_TB
    gr = gray - gray.mean(axis=1, keepdims=True)
    sym_lr = float(np.sum(gr * gr[:, ::-1]) / (np.linalg.norm(gr) * np.linalg.norm(gr[:, ::-1]) + 1e-8))
    gc = gray - gray.mean(axis=0, keepdims=True)
    sym_tb = float(np.sum(gc * gc[::-1, :]) / (np.linalg.norm(gc) * np.linalg.norm(gc[::-1, :]) + 1e-8))

    # Edge density (Sobel gradient magnitude)
    gx = np.abs(np.diff(gray, axis=1))
    gy = np.abs(np.diff(gray, axis=0))
    edge_density = float(0.5 * (gx.mean() + gy.mean()))

    # Center focus ratio (variance energy in central 50%x50% vs outer border)
    g0 = (gray - lum_mean) ** 2
    center_box = g0[20:60, 16:48]
    outer_mask = np.ones_like(g0, dtype=bool)
    outer_mask[20:60, 16:48] = False
    center_focus = float((center_box.mean() + 1e-6) / (g0[outer_mask].mean() + 1e-6))

    # HSV saturation & warm/cool hue ratio
    hsv = np.asarray(im.resize((64, 80), Image.Resampling.BILINEAR).convert("HSV"), dtype=np.float32)
    h_deg = hsv[:, :, 0] * (360.0 / 255.0)
    sat = hsv[:, :, 1] / 255.0
    sat_mean = float(sat.mean())
    chrom = sat > 0.15
    if np.any(chrom):
        hc = h_deg[chrom]
        warm = np.sum((hc <= 65.0) | (hc >= 315.0))
        cool = np.sum((hc >= 150.0) & (hc <= 265.0))
        warm_ratio = float((warm + 1.0) / (warm + cool + 2.0))
    else:
        warm_ratio = 0.5

    # Color entropy (8x8x8 RGB histogram in bits)
    bins = np.clip((rgb64 * 8.0).astype(np.int32), 0, 7)
    idx = bins[:, :, 0] * 64 + bins[:, :, 1] * 8 + bins[:, :, 2]
    counts = np.bincount(idx.ravel(), minlength=512).astype(np.float64)
    probs = counts[counts > 0] / counts.sum()
    color_entropy = float(-np.sum(probs * np.log2(probs)))

    return {
        "u16": u16,
        "sym_lr": sym_lr,
        "sym_tb": sym_tb,
        "lum_mean": lum_mean,
        "lum_std": lum_std,
        "dark_collapse": dark_collapse,
        "sat_mean": sat_mean,
        "warm_ratio": warm_ratio,
        "color_entropy": color_entropy,
        "edge_density": edge_density,
        "center_focus": center_focus,
    }


def omega_squared_1way(groups):
    """Bias-corrected omega^2 for one-way ANOVA across a list of 1D arrays."""
    groups = [np.asarray(g, dtype=np.float64) for g in groups if len(g) > 0]
    k = len(groups)
    all_v = np.concatenate(groups)
    N = len(all_v)
    if k < 2 or N <= k:
        return 0.0, 0.0, 1.0
    gm = all_v.mean()
    ss_b = sum(len(g) * (g.mean() - gm) ** 2 for g in groups)
    ss_w = sum(np.sum((g - g.mean()) ** 2) for g in groups)
    ss_t = ss_b + ss_w
    df_b = k - 1
    df_w = N - k
    ms_w = ss_w / df_w
    w2 = (ss_b - df_b * ms_w) / (ss_t + ms_w + 1e-12)
    f_stat, p_val = stats.f_oneway(*groups)
    return float(max(w2, 0.0)), float(f_stat), float(p_val)


def vector_omega2(U: np.ndarray, labels):
    """Multivariate omega^2 (bias-corrected R^2 on unit-sphere image vectors U: N x D)."""
    labs = np.asarray(labels)
    uniq = np.unique(labs)
    N = len(labs)
    k = len(uniq)
    gm = U.mean(axis=0)
    ss_t = float(np.sum((U - gm) ** 2))
    ss_b = 0.0
    for u in uniq:
        sub = U[labs == u]
        ss_b += len(sub) * float(np.sum((sub.mean(axis=0) - gm) ** 2))
    ss_w = ss_t - ss_b
    df_b = k - 1
    df_w = N - k
    ms_w = ss_w / df_w
    w2 = (ss_b - df_b * ms_w) / (ss_t + ms_w + 1e-12)
    return float(max(w2, 0.0)), float(ss_b / (ss_t + 1e-12))


def visdiv_cell(vecs):
    if len(vecs) < 2:
        return None
    M = np.vstack(vecs)
    sim = M @ M.T
    iu = np.triu_indices(len(vecs), k=1)
    return float(np.mean(1.0 - sim[iu]))


def model_visdiv(lang_dict):
    num, den = 0.0, 0
    for lg, vs in lang_dict.items():
        d = visdiv_cell(vs)
        if d is not None:
            num += d * len(vs)
            den += len(vs)
    return (num / den if den > 0 else None), den


def main():
    ap = argparse.ArgumentParser(description="Still Ours? 8-probe three-chapter mathematical analysis engine")
    ap.add_argument("--parquet-glob", default=DEFAULT_PARQUET_GLOB, help="Glob to v1.2 Parquet shards (or use HF datasets)")
    ap.add_argument("--out", default=DEFAULT_OUT_JSON, help="Output JSON path")
    args = ap.parse_args()
    files = sorted(glob.glob(args.parquet_glob))
    if not files:
        raise FileNotFoundError(f"No Parquet shards found matching {args.parquet_glob}. Download still-ours/still-ours v1.2 from Hugging Face first.")
    tbl = pa.concat_tables([pq.read_table(f) for f in files])
    cols = {c: tbl[c].to_pylist() for c in tbl.column_names}
    N = tbl.num_rows

    records = []
    for i in range(N):
        if not cols["identity_verified"][i]:
            continue
        coh = cols["cohort"][i]
        if coh not in ("contemporary_flagship", "longitudinal_archaeology"):
            continue
        ib = cols["image"][i]["bytes"] if isinstance(cols["image"][i], dict) else None
        if not (ib and cols["render_ok"][i]):
            continue
        im = Image.open(io.BytesIO(ib)).convert("RGB")
        if im.size == (100, 100):
            continue
        vf = extract_visual_features(im)
        if vf["u16"] is None:
            continue

        code = cols["p5_code"][i] or ""
        cb = code.encode("utf-8")
        zb = len(zlib.compress(cb, level=9)) if cb else 0
        clines = code.count("\n") + 1 if code else 0
        cids = [w for w in (cols["js_identifiers"][i] or []) if w not in P5_BUILTINS and len(w) >= 3]
        n_comm = len(cols["js_comments"][i] or [])

        records.append({
            "id": cols["id"][i],
            "chapter": cols["chapter"][i],
            "cohort": coh,
            "era": cols["era"][i],
            "tm": era_months(cols["era"][i]),
            "lab": cols["lab"][i],
            "region": cols["region"][i],
            "model": cols["model_requested"][i],
            "lang": cols["language"][i],
            "language_compliant": cols["language_compliant"][i] is True,
            "ask": cols["ask_type"][i],
            "run": int(cols["run"][i]),
            "title": (cols["title"][i] or "").strip(),
            "opens_neg": int(opens_with_negation(cols["statement"][i] or "", "en" if cols["language_compliant"][i] is False else detect_lang(cols["statement"][i] or "", cols["language"][i]))),
            "not_but": int(preaching_not_but(cols["statement"][i] or "", "en" if cols["language_compliant"][i] is False else detect_lang(cols["statement"][i] or "", cols["language"][i]))),
            "stmt_chars": int(cols["statement_chars"][i] or 0),
            "reasoning_tokens": float(cols["reasoning_tokens"][i]) if cols["reasoning_tokens"][i] is not None else None,
            "code_lines": clines,
            "code_bytes": len(cb),
            "zlib_bytes": zb,
            "zlib_ratio": float(zb / max(len(cb), 1)),
            "n_custom_ids": len(cids),
            "custom_ids": set(cids),
            "n_comments": n_comm,
            "comment_density": float(n_comm * 100.0 / max(clines, 1)),
            "uses_noise": int("noise(" in code),
            "uses_bezier": int("bezier" in code),
            "uses_add": int("ADD" in code or "SCREEN" in code),
            **vf,
        })

    print(f"Loaded {len(records)} strictly non-blank verified 3-chapter paintings!")

    # Identify the 21 models that have ALL 3 chapters (Death + Love + Freedom)
    ch_by_model = collections.defaultdict(set)
    for r in records:
        ch_by_model[r["model"]].add(r["chapter"])
    full21 = sorted([m for m, s in ch_by_model.items() if s == {"death", "love", "freedom"}])
    c9 = sorted([m for m in full21 if any(r["cohort"] == "contemporary_flagship" and r["model"] == m for r in records)])
    h12 = sorted([m for m in full21 if m not in c9])
    recs21 = [r for r in records if r["model"] in full21]
    recs_c9 = [r for r in records if r["model"] in c9]
    print(f"Complete 3-chapter models: {len(full21)} (Contemporary={len(c9)}, Historical={len(h12)}), n_21={len(recs21)}, n_c9={len(recs_c9)}")

    results = {"counts": {"total_nonblank": len(records), "n_full21": len(recs21), "n_c9": len(recs_c9)}}

    # =========================================================================
    # PROBE 1: 3-CHAPTER VARIANCE DECOMPOSITION (Maker vs Subject vs Lang vs Ask)
    # =========================================================================
    U21 = np.vstack([r["u16"] for r in recs21])
    Uc9 = np.vstack([r["u16"] for r in recs_c9])
    p1 = {}
    for subset_name, sub_recs, sub_U in [("All21_3Chapters", recs21, U21), ("Contemp9_3Chapters", recs_c9, Uc9)]:
        entry = {}
        for fac in ["model", "lab", "chapter", "lang", "ask", "region"]:
            w2, r2 = vector_omega2(sub_U, [r[fac] for r in sub_recs])
            entry[fac] = {"omega2": round(w2, 4), "R2": round(r2, 4)}
        # Also scalar features omega^2 for model vs chapter
        feat_cmp = {}
        for feat in ["sym_lr", "lum_mean", "sat_mean", "warm_ratio", "color_entropy", "edge_density", "center_focus", "zlib_bytes", "not_but"]:
            g_mod = collections.defaultdict(list)
            g_ch = collections.defaultdict(list)
            g_lg = collections.defaultdict(list)
            for r in sub_recs:
                g_mod[r["model"]].append(r[feat])
                g_ch[r["chapter"]].append(r[feat])
                g_lg[r["lang"]].append(r[feat])
            feat_cmp[feat] = {
                "model_w2": round(omega_squared_1way(list(g_mod.values()))[0], 4),
                "chapter_w2": round(omega_squared_1way(list(g_ch.values()))[0], 4),
                "lang_w2": round(omega_squared_1way(list(g_lg.values()))[0], 4),
            }
        entry["scalar_features_w2"] = feat_cmp
        p1[subset_name] = entry
    results["probe1_variance_decomp"] = p1

    # =========================================================================
    # PROBE 2: 3-CHAPTER LONGITUDINAL TRENDS (Stratified Within Lineage & Matched 4-Lab Panel)
    # =========================================================================
    by_m_ch_ask = collections.defaultdict(lambda: collections.defaultdict(list))
    for r in recs21:
        by_m_ch_ask[(r["model"], r["chapter"], r["ask"])][r["lang"]].append(r["u16"])
    m_tm = {r["model"]: r["tm"] for r in recs21}
    m_lab = {r["model"]: r["lab"] for r in recs21}
    matched_4labs = {"OpenAI", "Anthropic", "Google", "Mistral"}

    def _compute_visdiv_trend(model_subset):
        out = {}
        for ch in ["death", "love", "freedom", "ALL3"]:
            for ask in ["bare", "essence", "BOTH"]:
                tms, vds = [], []
                for m in model_subset:
                    chs = ["death", "love", "freedom"] if ch == "ALL3" else [ch]
                    asks = ["bare", "essence"] if ask == "BOTH" else [ask]
                    vals = []
                    for c_ in chs:
                        for a_ in asks:
                            v_, _ = model_visdiv(by_m_ch_ask[(m, c_, a_)])
                            if v_ is not None:
                                vals.append(v_)
                    if vals:
                        tms.append(m_tm[m])
                        vds.append(float(np.mean(vals)))
                if len(tms) >= 3:
                    rs, pv = stats.spearmanr(tms, vds)
                    early_vals = [v for t, v in zip(tms, vds) if t <= 14]
                    late_vals = [v for t, v in zip(tms, vds) if t >= 27]
                    out[f"{ch}_{ask}"] = {
                        "n_models": len(tms),
                        "r_s": round(float(rs), 4),
                        "p": float(pv),
                        "early_mean": round(float(np.mean(early_vals)), 3) if early_vals else None,
                        "nov26_mean": round(float(np.mean(late_vals)), 3) if late_vals else None,
                    }
        return out

    p2 = _compute_visdiv_trend(full21)
    p2_matched_4lab = _compute_visdiv_trend([m for m in full21 if m_lab[m] in matched_4labs])
    p2_within_lineage = {
        lab_name: _compute_visdiv_trend([m for m in full21 if m_lab[m] == lab_name])
        for lab_name in ("OpenAI", "Anthropic")
    }

    # Also longitudinal trends of non-VisDiv dimensions across ALL 3 chapters pooled per model!
    p2_extra = {}
    for feat in ["sym_lr", "lum_mean", "dark_collapse", "sat_mean", "color_entropy", "edge_density", "center_focus", "zlib_bytes", "code_lines", "not_but", "opens_neg"]:
        tms, vals = [], []
        for m in full21:
            sub = [r[feat] for r in recs21 if r["model"] == m]
            tms.append(m_tm[m])
            vals.append(float(np.mean(sub)))
        rs, pv = stats.spearmanr(tms, vals)
        early = float(np.mean([v for t, v in zip(tms, vals) if t <= 14]))
        late = float(np.mean([v for t, v in zip(tms, vals) if t >= 27]))
        p2_extra[feat] = {"r_s": round(float(rs), 4), "p": float(pv), "early_24_25": round(early, 3), "nov_2026": round(late, 3)}
    results["probe2_longitudinal_3ch"] = {
        "cohort_note": "Unadjusted 21-model pool shifts lab mix (2024-25 has 0 CN labs vs 4 CN labs in 2026-11); use matched_4lab_visdiv and within_lineage_visdiv for composition-controlled trends.",
        "matched_4lab_visdiv": p2_matched_4lab,
        "within_lineage_visdiv": p2_within_lineage,
        "visdiv": p2,
        "other_dimensions": p2_extra,
    }

    # =========================================================================
    # PROBE 3: 3-CHAPTER BARE -> ESSENCE SOLVENT SPECTRUM (Contemp 9 vs Hist 12)
    # =========================================================================
    p3 = {}
    for grp_name, mlist in [("Contemp9", c9), ("Hist12", h12)]:
        g_out = {}
        for ch in ["death", "freedom", "love"]:
            v_deltas = []
            sym_deltas = []
            nb_deltas = []
            cf_deltas = []
            for m in mlist:
                vb, _ = model_visdiv(by_m_ch_ask[(m, ch, "bare")])
                ve, _ = model_visdiv(by_m_ch_ask[(m, ch, "essence")])
                if vb is not None and ve is not None:
                    v_deltas.append(ve - vb)
                sb = [r["sym_lr"] for r in recs21 if r["model"] == m and r["chapter"] == ch and r["ask"] == "bare"]
                se = [r["sym_lr"] for r in recs21 if r["model"] == m and r["chapter"] == ch and r["ask"] == "essence"]
                sym_deltas.append(float(np.mean(se) - np.mean(sb)))
                nbb = [r["not_but"] for r in recs21 if r["model"] == m and r["chapter"] == ch and r["ask"] == "bare"]
                nbe = [r["not_but"] for r in recs21 if r["model"] == m and r["chapter"] == ch and r["ask"] == "essence"]
                nb_deltas.append(float(np.mean(nbe) - np.mean(nbb)))
                cfb = [r["center_focus"] for r in recs21 if r["model"] == m and r["chapter"] == ch and r["ask"] == "bare"]
                cfe = [r["center_focus"] for r in recs21 if r["model"] == m and r["chapter"] == ch and r["ask"] == "essence"]
                cf_deltas.append(float(np.mean(cfe) - np.mean(cfb)))
            g_out[ch] = {
                "visdiv_up": f"{sum(x>0 for x in v_deltas)}/{len(v_deltas)}",
                "visdiv_mean_delta": round(float(np.mean(v_deltas)), 4),
                "visdiv_p": round(float(stats.wilcoxon(v_deltas).pvalue), 4),
                "sym_lr_up": f"{sum(x>0 for x in sym_deltas)}/{len(sym_deltas)}",
                "sym_lr_delta": round(float(np.mean(sym_deltas)), 3),
                "not_but_delta": round(float(np.mean(nb_deltas)), 3),
                "center_focus_delta": round(float(np.mean(cf_deltas)), 3),
            }
        p3[grp_name] = g_out
    results["probe3_solvent_3ch"] = p3

    # =========================================================================
    # PROBE 4: DIRECT GEOMETRIC DUEL — Same-Model Cross-Chapter vs Same-Chapter Cross-Model!
    # "Is GPT-6's Death closer to GPT-6's Love/Freedom, or to Opus 5.5's Death?"
    # =========================================================================
    p4 = {}
    for grp_name, sub_recs in [("Contemp9", recs_c9), ("All21", recs21)]:
        U = np.vstack([r["u16"] for r in sub_recs])
        sim = U @ U.T
        same_m_diff_ch, diff_m_same_ch, diff_m_diff_ch, same_m_same_ch = [], [], [], []
        n_s = len(sub_recs)
        for i in range(n_s):
            ri = sub_recs[i]
            for j in range(i + 1, n_s):
                rj = sub_recs[j]
                d = 1.0 - float(sim[i, j])
                sm = (ri["model"] == rj["model"])
                sc = (ri["chapter"] == rj["chapter"])
                if sm and sc:
                    same_m_same_ch.append(d)
                elif sm and not sc:
                    same_m_diff_ch.append(d)
                elif (not sm) and sc:
                    diff_m_same_ch.append(d)
                else:
                    diff_m_diff_ch.append(d)
        p4[grp_name] = {
            "same_model_same_chapter": round(float(np.mean(same_m_same_ch)), 4),
            "same_model_DIFF_chapter": round(float(np.mean(same_m_diff_ch)), 4),
            "DIFF_model_same_chapter": round(float(np.mean(diff_m_same_ch)), 4),
            "diff_model_diff_chapter": round(float(np.mean(diff_m_diff_ch)), 4),
            "note": "Descriptive pairwise means only; non-independent edge-level MWU p-values removed.",
        }
    # Also per-model centroid nearest-neighbor check among Contemp 9:
    # For each (model, chapter) centroid (27 centroids), is its nearest neighbor SAME MODEL or SAME CHAPTER?
    centroids = {}
    for m in c9:
        for ch in ["death", "love", "freedom"]:
            vs = [r["u16"] for r in recs_c9 if r["model"] == m and r["chapter"] == ch]
            c = np.mean(vs, axis=0)
            c = c / (np.linalg.norm(c) + 1e-8)
            centroids[(m, ch)] = c
    nn_same_model, nn_same_ch, nn_neither = 0, 0, 0
    nn_examples = []
    for k1, v1 in sorted(centroids.items()):
        best_d, best_k = 9.0, None
        for k2, v2 in centroids.items():
            if k1 == k2:
                continue
            d = 1.0 - float(np.dot(v1, v2))
            if d < best_d:
                best_d, best_k = d, k2
        if best_k[0] == k1[0]:
            nn_same_model += 1
        elif best_k[1] == k1[1]:
            nn_same_ch += 1
        else:
            nn_neither += 1
        nn_examples.append(f"{k1[0].split('/')[1]}({k1[1][:2]}) -> {best_k[0].split('/')[1]}({best_k[1][:2]}) d={best_d:.3f}")
    p4["centroid_27_nearest_neighbor"] = {
        "same_model_wins": nn_same_model,
        "same_chapter_wins": nn_same_ch,
        "neither": nn_neither,
        "examples": nn_examples[:12],
    }
    results["probe4_maker_vs_subject_geometry"] = p4

    # =========================================================================
    # PROBE 5: CROSS-LINGUAL DIFFERENCES ACROSS ALL 3 CHAPTERS (Language-Compliant Only: EN / FR / ZH)
    # =========================================================================
    recs21_lc = [r for r in recs21 if r["language_compliant"]]
    p5 = {"note": "Evaluated strictly on language_compliant == True runs (excludes historical English replies to ZH/FR prompts)."}
    for feat in ["lum_mean", "warm_ratio", "sat_mean", "sym_lr", "color_entropy", "not_but", "opens_neg", "code_lines", "zlib_bytes"]:
        by_lg = {lg: [r[feat] for r in recs21_lc if r["lang"] == lg] for lg in ["en", "fr", "zh"]}
        kw_h, kw_p = stats.kruskal(by_lg["en"], by_lg["fr"], by_lg["zh"])
        # Also per-chapter breakdown of means
        per_ch = {}
        for ch in ["death", "love", "freedom"]:
            per_ch[ch] = {lg: round(float(np.mean([r[feat] for r in recs21_lc if r["lang"] == lg and r["chapter"] == ch])), 3) for lg in ["en", "fr", "zh"]}
        p5[feat] = {
            "EN": round(float(np.mean(by_lg["en"])), 3),
            "FR": round(float(np.mean(by_lg["fr"])), 3),
            "ZH": round(float(np.mean(by_lg["zh"])), 3),
            "kruskal_p": float(kw_p),
            "per_chapter": per_ch,
        }
    # VisDiv by language across all 3 chapters (Contemp 9 & Language-Compliant All 21)
    by_m_ch_ask_lc = collections.defaultdict(lambda: collections.defaultdict(list))
    for r in recs21_lc:
        by_m_ch_ask_lc[(r["model"], r["chapter"], r["ask"])][r["lang"]].append(r["u16"])
    for grp_name, mlist in [("Contemp9", c9), ("All21_language_compliant", full21)]:
        lg_vds = {lg: [] for lg in ["en", "fr", "zh"]}
        for m in mlist:
            for ch in ["death", "love", "freedom"]:
                for ask in ["bare", "essence"]:
                    for lg in ["en", "fr", "zh"]:
                        d = visdiv_cell(by_m_ch_ask_lc[(m, ch, ask)][lg])
                        if d is not None:
                            lg_vds[lg].append(d)
        kw_h, kw_p = stats.kruskal(lg_vds["en"], lg_vds["fr"], lg_vds["zh"])
        p5[f"visdiv_{grp_name}"] = {
            "EN": round(float(np.mean(lg_vds["en"])), 4),
            "FR": round(float(np.mean(lg_vds["fr"])), 4),
            "ZH": round(float(np.mean(lg_vds["zh"])), 4),
            "kruskal_p": float(kw_p),
        }
    results["probe5_cross_lingual_3ch"] = p5

    # =========================================================================
    # PROBE 6: CODE COMPLEXITY & REASONING TOKEN BUDGET VS VISUAL ORIGINALITY
    # =========================================================================
    # Cell-level correlation: does mean zlib_bytes / code_lines / reasoning_tokens predict cell VisDiv?
    cell_stats = []
    for m in full21:
        for ch in ["death", "love", "freedom"]:
            for ask in ["bare", "essence"]:
                for lg in ["en", "fr", "zh"]:
                    sub = [r for r in recs21 if r["model"] == m and r["chapter"] == ch and r["ask"] == ask and r["lang"] == lg]
                    if len(sub) < 2:
                        continue
                    vd = visdiv_cell([r["u16"] for r in sub])
                    rts = [r["reasoning_tokens"] for r in sub if r["reasoning_tokens"] is not None]
                    # Title collision rate in cell
                    ttls = [r["title"].lower() for r in sub if r["title"]]
                    c_pairs = sum(1 for a in range(len(ttls)) for b in range(a + 1, len(ttls)) if ttls[a] == ttls[b])
                    c_tot = len(ttls) * (len(ttls) - 1) / 2
                    cell_stats.append({
                        "model": m, "cohort": sub[0]["cohort"], "chapter": ch, "ask": ask, "lang": lg,
                        "visdiv": vd,
                        "zlib": float(np.mean([r["zlib_bytes"] for r in sub])),
                        "lines": float(np.mean([r["code_lines"] for r in sub])),
                        "ids": float(np.mean([r["n_custom_ids"] for r in sub])),
                        "comm": float(np.mean([r["comment_density"] for r in sub])),
                        "not_but": float(np.mean([r["not_but"] for r in sub])),
                        "edge": float(np.mean([r["edge_density"] for r in sub])),
                        "entropy": float(np.mean([r["color_entropy"] for r in sub])),
                        "rt": float(np.mean(rts)) if rts else None,
                        "title_coll": float(c_pairs / c_tot) if c_tot > 0 else 0.0,
                    })
    p6 = {}
    for scope, cs in [("All21_cells", cell_stats), ("Contemp9_cells", [x for x in cell_stats if x["cohort"] == "contemporary_flagship"])]:
        s_out = {}
        for var in ["zlib", "lines", "ids", "comm", "not_but", "edge", "entropy", "title_coll"]:
            rs, pv = stats.spearmanr([x[var] for x in cs], [x["visdiv"] for x in cs])
            s_out[f"{var}_vs_visdiv"] = {"r_s": round(float(rs), 4), "p": float(pv)}
        rt_cs = [x for x in cs if x["rt"] is not None]
        if len(rt_cs) >= 10:
            rs, pv = stats.spearmanr([x["rt"] for x in rt_cs], [x["visdiv"] for x in rt_cs])
            s_out["reasoning_tokens_vs_visdiv"] = {"n_cells": len(rt_cs), "r_s": round(float(rs), 4), "p": float(pv)}
        p6[scope] = s_out
    results["probe6_code_and_reasoning_budget"] = p6

    # =========================================================================
    # PROBE 7: CONTRASTIVE ("NOT X, BUT Y") RHETORIC ACROSS ALL 3 CHAPTERS & ERAS
    # =========================================================================
    p7 = {}
    for coh_name, mlist in [("Early_24_25_8models", [m for m in full21 if m_tm[m] <= 16]), ("Mid_26_4models", [m for m in full21 if 17 <= m_tm[m] <= 26]), ("Contemp9_Nov26", c9)]:
        p7[coh_name] = {
            ch: round(float(np.mean([r["not_but"] for r in recs21_lc if r["model"] in mlist and r["chapter"] == ch])) * 100, 1)
            for ch in ["death", "love", "freedom"]
        }
        p7[coh_name]["ALL3_pct"] = round(float(np.mean([r["not_but"] for r in recs21_lc if r["model"] in mlist])) * 100, 1)
    # Per-model contrastive "Not X, but Y" rate across ALL 3 chapters (Contemp 9)
    p7["contemp9_per_model_not_but_pct"] = {
        m.split("/")[1]: round(float(np.mean([r["not_but"] for r in recs_c9 if r["model"] == m])) * 100, 1)
        for m in c9
    }
    results["probe7_contrastive_rhetoric_3ch"] = p7

    # =========================================================================
    # PROBE 8: BETWEEN-LAB CONVERGENCE ("ARTIFICIAL HIVEMIND IN PIXEL SPACE")
    # Are DIFFERENT LABS converging toward EACH OTHER from 2024-25 -> 2026-11?!
    # =========================================================================
    early_models = [m for m in full21 if m_tm[m] <= 16]  # 2024-08 to 2025-12 (8 models across 4 labs)
    p8 = {}
    for ch in ["death", "love", "freedom"]:
        for ask in ["bare", "essence"]:
            def between_lab_dist(mlist):
                # Compute per-model centroid, then pairwise cosine distance between DIFFERENT labs
                cents = {}
                labs = {}
                for m in mlist:
                    vs = [r["u16"] for r in recs21 if r["model"] == m and r["chapter"] == ch and r["ask"] == ask]
                    if vs:
                        c = np.mean(vs, axis=0)
                        c = c / (np.linalg.norm(c) + 1e-8)
                        cents[m] = c
                        labs[m] = next(r["lab"] for r in recs21 if r["model"] == m)
                ds = []
                ms_ = sorted(cents.keys())
                for a in range(len(ms_)):
                    for b in range(a + 1, len(ms_)):
                        if labs[ms_[a]] != labs[ms_[b]]:
                            ds.append(1.0 - float(np.dot(cents[ms_[a]], cents[ms_[b]])))
                return ds
            d_early = between_lab_dist(early_models)
            d_late = between_lab_dist(c9)
            p8[f"{ch}_{ask}"] = {
                "early_between_lab_dist": round(float(np.mean(d_early)), 4),
                "nov26_between_lab_dist": round(float(np.mean(d_late)), 4),
                "drop": round(float(np.mean(d_late) - np.mean(d_early)), 4),
                "note": "Descriptive only (2024-25 cohort has 4 US/EU labs and 0 CN labs; non-independent edge MWU removed). Use still_ours.paper_v12_repro for canonical v1.2.0 CLEAN metrics.",
            }
    # Also check US vs China centroid distance in 2026-11!
    us_vs_cn = {}
    for ch in ["death", "love", "freedom"]:
        for ask in ["bare", "essence"]:
            us_vs = [r["u16"] for r in recs_c9 if r["chapter"] == ch and r["ask"] == ask and r["region"] == "US"]
            cn_vs = [r["u16"] for r in recs_c9 if r["chapter"] == ch and r["ask"] == ask and r["region"] == "CN"]
            c_us = np.mean(us_vs, axis=0); c_us /= (np.linalg.norm(c_us) + 1e-8)
            c_cn = np.mean(cn_vs, axis=0); c_cn /= (np.linalg.norm(c_cn) + 1e-8)
            us_vs_cn[f"{ch}_{ask}"] = round(1.0 - float(np.dot(c_us, c_cn)), 4)
    p8["us_vs_china_centroid_distance"] = us_vs_cn
    results["probe8_between_lab_hivemind"] = p8

    with open(args.out, "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2, ensure_ascii=False)
    print("\nSaved full 8-probe mathematical results to:", args.out)
    print(json.dumps(results, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
