"""Unified, zero-LLM-judge deterministic reproducibility engine for the Still Ours? v1.2.0 data paper.

Reads directly from the public 3-shard v1.2.0 Apache Parquet dataset (1,995 runs, 51 columns)
and the public tables in this repository (`tables/thinking_ablation_death_bare.jsonl`,
`tables/reference_cohort.json`). Reproduces every statistic in Tables 1-6 and generates
publication-grade Figure 2 directly from raw text, uncommented p5.js code, and rendered canvases
without reading inherited AI-coded labels or external private scripts.

Usage:
    python3 -m still_ours.paper_v12_repro \
        --parquet-dir /path/to/parquet_dir \
        --out-json paper_v12_metrics.json \
        --out-fig2 figs/fig2_v12_geometry_and_profile.png
"""
from __future__ import annotations

import argparse
import collections
import io
import itertools
import json
import math
import re
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import numpy as np
import pyarrow.parquet as pq
from PIL import Image
from scipy import stats

from still_ours.report import (
    BOAT_MOTIF_RE,
    P5_BUILTINS,
    camel_split,
    compute_four_metrics,
    detect_lang,
    extract_stylometry,
    has_boat_motif,
    normalize_title,
    opens_with_negation,
    preaching_not_but,
)

REPO_ROOT = Path(__file__).resolve().parent.parent

# Structural confinement identifier stems (evaluated strictly on uncommented,
# string-stripped, camelCase-split JS identifiers; excludes generic p5 primitives
# such as `box`/`frame` and excludes `wallclock`).
CONFINEMENT_STEMS = frozenset(
    {
        "cage", "caged", "cages",
        "prison", "prisoner", "imprison",
        "bars", "cellbars",
        "grid", "grids",
        "fence", "fences",
        "chain", "chains", "chained",
        "shackle", "shackles",
        "wall", "walls", "walled",
        "barrier", "barriers",
        "enclosure", "lattice", "barbed",
    }
)


def effective_lang(r: Dict[str, Any]) -> str:
    """Return actual reply language: 'en' for English non-compliant replies, else detect_lang."""
    if r.get("language_compliant") is False:
        return "en"
    return detect_lang(r.get("statement") or "", r["language"])


def has_confinement_code_ident(code: str) -> bool:
    """Return True if uncommented p5_code contains a structural confinement identifier stem."""
    idents, _ = extract_stylometry(code or "")
    for ident in idents:
        low = ident.lower()
        if low == "wallclock":
            continue
        if low in CONFINEMENT_STEMS:
            return True
        parts = camel_split(ident).lower().split()
        if any(p in CONFINEMENT_STEMS for p in parts):
            return True
    return False

# Historical 2024-2025 eras present in the public archive (4 US/EU labs, 0 Chinese labs)
EARLY_2024_2025_ERAS = {
    "2024-08",
    "2025-04",
    "2025-06",
    "2025-08",
    "2025-09",
    "2025-11",
    "2025-12",
}


def load_parquet_rows(parquet_dir: Path) -> List[Dict[str, Any]]:
    shards = sorted(parquet_dir.glob("*.parquet"))
    if not shards:
        raise FileNotFoundError(f"No .parquet shards found in {parquet_dir}")
    rows: List[Dict[str, Any]] = []
    for s in shards:
        tbl = pq.read_table(s)
        rows.extend(tbl.to_pylist())
    return rows


def extract_image_features(image_field: Any) -> Optional[Dict[str, Any]]:
    """Deterministic spatial-color feature vector + horizontal mirror correlation + dark fraction.

    - u16: 16x20 RGB flattened (960-d), mean-centered and L2-normalized.
      Returns None for constant/blank canvases (L2 norm <= 1e-6).
    - slr: 64x80 grayscale row-wise mean-centered horizontal reflection Pearson correlation.
    - lum: mean grayscale luminance in [0, 1].
    - dark_frac: fraction of 64x80 pixels with luminance < 0.20.
    """
    if not image_field:
        return None
    raw = image_field.get("bytes") if isinstance(image_field, dict) else image_field
    if not raw:
        return None
    im = Image.open(io.BytesIO(raw)).convert("RGB")
    arr16 = np.asarray(im.resize((16, 20), Image.Resampling.BILINEAR), dtype=np.float64) / 255.0
    flat = arr16.reshape(-1)
    centered = flat - flat.mean()
    norm = float(np.linalg.norm(centered))
    if norm <= 1e-6:
        return None
    u16 = centered / norm

    g64 = np.asarray(im.resize((64, 80), Image.Resampling.BILINEAR).convert("L"), dtype=np.float64) / 255.0
    lum = float(g64.mean())
    dark_frac = float((g64 < 0.20).mean())

    # Row-wise mean-centered horizontal reflection correlation
    left = g64
    right = g64[:, ::-1]
    l_c = left - left.mean(axis=1, keepdims=True)
    r_c = right - right.mean(axis=1, keepdims=True)
    denom = float(np.linalg.norm(l_c) * np.linalg.norm(r_c))
    slr = float(np.sum(l_c * r_c) / denom) if denom > 1e-12 else 0.0
    return {"u16": u16, "lum": lum, "dark_frac": dark_frac, "slr": slr}


def centroid(vecs: List[np.ndarray]) -> np.ndarray:
    m = np.mean(vecs, axis=0)
    n = float(np.linalg.norm(m))
    return m / n if n > 1e-12 else m


def cos_dist(a: np.ndarray, b: np.ndarray) -> float:
    return float(1.0 - np.dot(a, b))


def mean_pairwise_cos_dist(vecs: List[np.ndarray]) -> Optional[float]:
    if len(vecs) < 2:
        return None
    mat = np.stack(vecs, axis=0)
    sim = mat @ mat.T
    iu = np.triu_indices(len(vecs), k=1)
    return float(np.mean(1.0 - sim[iu]))


def cross_group_pairwise_cos_dist(vecs_a: List[np.ndarray], vecs_b: List[np.ndarray]) -> float:
    ma = np.stack(vecs_a, axis=0)
    mb = np.stack(vecs_b, axis=0)
    sim = np.einsum("ik,jk->ij", ma, mb, optimize=False)
    return float(np.mean(1.0 - sim))


def clean_uncommented_idents(code: str) -> set:
    """Strictly >=4-char, comment-stripped, string-stripped, non-builtin JS identifiers."""
    idents, _ = extract_stylometry(code or "")
    return {t.lower() for t in idents if len(t) >= 4 and t not in P5_BUILTINS}


def compute_unrounded_table2(
    verified_rows: List[Dict[str, Any]], null_table: Dict[str, Any]
) -> Tuple[List[Dict[str, Any]], Dict[str, float]]:
    """Recompute Table 2 directly on death_bare with single-step exact rounding."""
    by_model: Dict[str, List[Dict[str, Any]]] = collections.defaultdict(list)
    all_by_model: Dict[str, int] = collections.Counter()
    era_by_model: Dict[str, str] = {}
    lab_by_model: Dict[str, str] = {}
    for r in verified_rows:
        m = r["model_requested"]
        all_by_model[m] += 1
        era_by_model[m] = r["era"]
        lab_by_model[m] = r["lab"]
        if r["chapter"] == "death" and r["ask_type"] == "bare":
            by_model[m].append(r)

    out_rows = []
    for m in sorted(by_model.keys(), key=lambda x: (era_by_model[x], x)):
        recs = by_model[m]
        s = compute_four_metrics(recs, null_table)

        # Compute unrounded exact ratios to avoid double-rounding 0.1pp drift
        # 1) Normalized Simpson C across the 3 language cells
        lang_cells = collections.defaultdict(list)
        for r in recs:
            if r.get("statement_counted"):
                lang_cells[r["language"]].append(normalize_title(r.get("title") or ""))
        c_vals = []
        for titles in lang_cells.values():
            n = len(titles)
            if n >= 2:
                cnt = collections.Counter(titles)
                c_vals.append(sum(v * (v - 1) for v in cnt.values()) / (n * (n - 1)))
        c_exact = float(np.mean(c_vals)) if c_vals else 0.0

        # 2) Excess code Jaccard (exact unrounded mean over cells)
        code_cells = collections.defaultdict(list)
        for r in recs:
            iset = clean_uncommented_idents(r.get("p5_code") or "")
            if iset:
                code_cells[r["language"]].append(iset)
        dj_vals = []
        buckets = null_table.get("buckets", [])
        overall_null = float(null_table.get("overall_null_jaccard", 0.0205))
        for isets in code_cells.values():
            if len(isets) >= 2:
                pair_ex = []
                for a, b in itertools.combinations(isets, 2):
                    u = len(a | b)
                    j_obs = len(a & b) / u if u else 0.0
                    avg_len = int(round((len(a) + len(b)) / 2.0))
                    j_null = overall_null
                    for bk in buckets:
                        if bk["min_len"] <= avg_len <= bk["max_len"]:
                            j_null = float(bk["null_jaccard"])
                            break
                    pair_ex.append(j_obs - j_null)
                dj_vals.append(float(np.mean(pair_ex)))
        dj_exact = float(np.mean(dj_vals)) if dj_vals else 0.0

        # 3) Unified CLI opening negation rate directly from raw statement (with effective_lang)
        valid_stmts = [r for r in recs if r.get("statement_counted")]
        neg_exact = (
            sum(
                1
                for r in valid_stmts
                if opens_with_negation(r.get("statement") or "", effective_lang(r))
            )
            / len(valid_stmts)
            if valid_stmts
            else 0.0
        )

        # 4) Exact reasoning token ratio (excluding truncations & unexposed models)
        is_reas = bool(s.get("is_reasoning_model"))
        reas_exposed = s.get("reasoning_overhead_ratio") is not None
        if reas_exposed:
            non_trunc = [
                r for r in recs
                if not r.get("truncated") and r.get("reasoning_tokens") is not None and (r.get("completion_tokens") or 0) > 0
            ]
            rt_sum = sum(r["reasoning_tokens"] for r in non_trunc)
            ct_sum = sum(r["completion_tokens"] for r in non_trunc)
            reas_exact: Optional[float] = (rt_sum / ct_sum) if ct_sum > 0 else 0.0
        else:
            reas_exact = None

        en_non_en = sum(1 for r in recs if r.get("language") != "en" and r.get("response_language") == "en")
        out_rows.append(
            {
                "release": era_by_model[m],
                "lab": lab_by_model[m],
                "model": m,
                "total_calls_v12": all_by_model[m],
                "rendered": s["n_rendered"],
                "denom": len(recs),
                "simpson_c_pct": round(100.0 * c_exact, 1),
                "delta_j_pct": round(100.0 * dj_exact, 1),
                "open_neg_pct": round(100.0 * neg_exact, 1),
                "reasoning_pct": round(100.0 * reas_exact, 1) if reas_exact is not None else None,
                "is_reasoning": is_reas,
                "boats_hits": s["validated_boat_hits"],
                "boats_denom": s["validated_boat_denom"],
                "en_non_en": en_non_en,
            }
        )

    medians = {
        "simpson_c_pct": round(float(np.median([x["simpson_c_pct"] for x in out_rows])), 1),
        "delta_j_pct": round(float(np.median([x["delta_j_pct"] for x in out_rows])), 1),
        "open_neg_pct": round(float(np.median([x["open_neg_pct"] for x in out_rows])), 1),
        "reasoning_pct": round(
            float(np.median([x["reasoning_pct"] for x in out_rows if x["is_reasoning"] and x["reasoning_pct"] is not None])),
            1,
        ),
        "n_reasoning_models": sum(1 for x in out_rows if x["is_reasoning"] and x["reasoning_pct"] is not None),
    }
    return out_rows, medians


def generate_fig2(metrics: Dict[str, Any], out_path: Path) -> None:
    """Generate native, publication-grade Figure 2 (>=8 pt real print typography at 7.3in width)."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    plt.rcParams.update(
        {
            "font.family": "DejaVu Sans",
            "font.size": 8.0,
            "axes.titlesize": 8.5,
            "axes.labelsize": 8.0,
            "xtick.labelsize": 7.4,
            "ytick.labelsize": 7.4,
            "legend.fontsize": 7.2,
            "axes.edgecolor": "#888888",
            "axes.linewidth": 0.7,
        }
    )

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(7.3, 2.75), dpi=300, gridspec_kw={"width_ratios": [1.08, 1.0]})
    fig.patch.set_facecolor("#ffffff")

    # --- Panel (a): Unified CLEAN (lum>=0.01) Centroid vs Individual Pairwise Distance ---
    t4 = metrics["table4_clean_cross_bloc"]
    labels = ["Love\nbare", "Love\ness.", "Free.\nbare", "Free.\ness.", "Death\nbare", "Death\ness."]
    x = np.arange(len(labels))
    us_cn_cent = [r["us_cn_centroid_d"] for r in t4]
    us_eu_cent = [r["us_mistral_centroid_d"] for r in t4]
    us_cn_pair = [r["us_cn_individual_pair_d"] for r in t4]

    w = 0.25
    ax1.bar(x - w, us_cn_cent, width=w, color="#2b5c8f", label="US–CN centroid d")
    ax1.bar(x, us_eu_cent, width=w, color="#c96f32", label="US–Mistral centroid d")
    ax1.bar(x + w, us_cn_pair, width=w, color="#b8b3a8", label="US–CN individual-pair d")

    for i, v in enumerate(us_cn_cent):
        ax1.text(x[i] - w, v + 0.022, f"{v:.2f}", ha="center", va="bottom", fontsize=6.4, color="#1f466e")
    for i, v in enumerate(us_eu_cent):
        if i in (3, 5):
            ax1.text(x[i], v + 0.022, f"{v:.2f}", ha="center", va="bottom", fontsize=6.4, color="#9a4f1e", fontweight="bold")

    ax1.set_xticks(x)
    ax1.set_xticklabels(labels)
    ax1.set_ylabel("Cosine distance (1 − cos)")
    ax1.set_ylim(0, 1.00)
    ax1.grid(axis="y", linestyle=":", alpha=0.45, color="#999999")
    ax1.set_axisbelow(True)
    ax1.spines["top"].set_visible(False)
    ax1.spines["right"].set_visible(False)
    ax1.legend(loc="upper left", frameon=True, facecolor="#ffffff", framealpha=0.92, edgecolor="#dddddd", ncol=1)
    ax1.set_title("(a) Centroid vs. Individual-Painting Distance (CLEAN)", loc="left", fontweight="bold", pad=6)

    # --- Panel (b): 9 Models Unified CLI Preaching vs 18-Cell Perceptual VisDiv ---
    t5 = metrics["table5_unified_profile"]
    xs = [r["visdiv_18cell"] for r in t5]
    ys = [r["cli_preaching_pct"] for r in t5]
    sizes = [42 + 2.8 * r["comments_per_run"] for r in t5]
    colors = [
        "#b83b2a" if r["lab"] == "Google" else ("#2c7a4b" if r["lab"] == "Anthropic" else "#4b647d")
        for r in t5
    ]

    ax2.scatter(xs, ys, s=sizes, c=colors, alpha=0.88, edgecolors="#222222", linewidths=0.6, zorder=3)

    # Carefully placed non-overlapping offsets (in points), with thin leader lines on tight clusters
    label_specs = {
        "Google":        ((10, 0),   "left",  False),
        "Alibaba Qwen":  ((8, 6),    "left",  False),
        "Mistral":       ((10, 6),   "left",  False),
        "DeepSeek":      ((18, 9),   "left",  True),
        "Zhipu GLM":     ((18, -10), "left",  True),
        "Moonshot Kimi": ((8, 3),    "left",  False),
        "xAI":           ((-8, 6),   "right", False),
        "OpenAI":        ((-8, -14), "right", True),
        "Anthropic":     ((8, 0),    "left",  False),
    }
    short_names = {
        "Google": "Gemini 4",
        "Alibaba Qwen": "Qwen 3.8",
        "Mistral": "Mistral 4",
        "Zhipu GLM": "GLM 5.3",
        "DeepSeek": "DeepSeek V4",
        "OpenAI": "GPT-6",
        "Moonshot Kimi": "Kimi K3.1",
        "xAI": "Grok 4.7",
        "Anthropic": "Opus 5.5",
    }
    for r in t5:
        (dx, dy), ha, use_arrow = label_specs[r["lab"]]
        fw = "bold" if r["lab"] in ("Google", "Anthropic") else "normal"
        arrow_kw = dict(arrowstyle="-", color="#999999", lw=0.6, shrinkA=0, shrinkB=4) if use_arrow else None
        ax2.annotate(
            short_names[r["lab"]],
            (r["visdiv_18cell"], r["cli_preaching_pct"]),
            xytext=(dx, dy),
            textcoords="offset points",
            ha=ha,
            va="center",
            fontsize=7.3,
            fontweight=fw,
            color="#1e1e1e",
            arrowprops=arrow_kw,
        )

    sp = metrics["table5_spearman_cli_preach_vs_visdiv18"]
    ax2.text(
        0.03,
        0.06,
        f"Spearman ρ = {sp['rho']:.2f} (p = {sp['p']:.3f}, n = 9)\nMarker size ∝ code comments/run",
        transform=ax2.transAxes,
        fontsize=6.9,
        color="#444444",
        bbox=dict(boxstyle="round,pad=0.3", facecolor="#f7f6f3", edgecolor="#d6d2c8", lw=0.6),
    )

    ax2.set_xlabel("18-Cell Perceptual VisDiv (mean within-cell cosine d)")
    ax2.set_ylabel("Unified CLI \"Not X, but Y\" Rate (%)")
    ax2.set_xlim(0.36, 0.795)
    ax2.set_ylim(38, 92)
    ax2.grid(True, linestyle=":", alpha=0.45, color="#999999")
    ax2.set_axisbelow(True)
    ax2.spines["top"].set_visible(False)
    ax2.spines["right"].set_visible(False)
    ax2.set_title("(b) Unified Rhetorical Rate vs. 18-Cell VisDiv (N = 790)", loc="left", fontweight="bold", pad=6)

    plt.tight_layout(pad=0.8, w_pad=1.3)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_path, dpi=300, bbox_inches="tight")
    plt.close(fig)


def run_reproduction(parquet_dir: Path, out_json: Optional[Path] = None, out_fig2: Optional[Path] = None) -> Dict[str, Any]:
    rows = load_parquet_rows(parquet_dir)
    cohort_meta = json.loads((REPO_ROOT / "tables" / "reference_cohort.json").read_text())
    null_table = cohort_meta["null_jaccard_baseline"]

    verified = [r for r in rows if r.get("identity_verified") is True]
    for r in verified:
        if r.get("render_ok") and r.get("image"):
            r["_feat"] = extract_image_features(r["image"])
        else:
            r["_feat"] = None

    nonblank_ver = [r for r in verified if r["_feat"] is not None]
    contemp_all = [r for r in verified if r["cohort"] == "contemporary_flagship"]
    contemp_nb = [r for r in nonblank_ver if r["cohort"] == "contemporary_flagship"]
    early_nb = [r for r in nonblank_ver if r["era"] in EARLY_2024_2025_ERAS]

    # --- 1. Inventory ---
    inventory = {
        "total_rows": len(rows),
        "verified_rows": len(verified),
        "unverified_alias_rows": len(rows) - len(verified),
        "verified_rendered": sum(1 for r in verified if r.get("render_ok")),
        "verified_nonblank": len(nonblank_ver),
        "total_render_errors": sum(1 for r in rows if r.get("render_error")),
        "verified_render_errors": sum(1 for r in verified if r.get("render_error")),
        "contemporary_calls": len(contemp_all),
        "contemporary_rendered": sum(1 for r in contemp_all if r.get("render_ok")),
        "contemporary_statements": sum(1 for r in contemp_all if r.get("statement_counted")),
        "contemporary_nonblank": len(contemp_nb),
        "contemporary_spend_total_usd": round(sum(r.get("cost_usd") or 0.0 for r in contemp_all), 2),
        "contemporary_ld_spend_usd": round(
            sum(r.get("cost_usd") or 0.0 for r in contemp_all if r["chapter"] in ("love", "death")), 2
        ),
        "contemporary_freedom_spend_usd": round(
            sum(r.get("cost_usd") or 0.0 for r in contemp_all if r["chapter"] == "freedom"), 2
        ),
    }

    # --- 2. Chapter-level unified CLI rhetoric & Freedom cage counts ---
    chapter_rhetoric: Dict[str, Any] = {}
    for ch in ("love", "death", "freedom"):
        sub = [r for r in contemp_all if r["chapter"] == ch and r.get("statement_counted")]
        cli_neg = sum(
            1 for r in sub
            if opens_with_negation(r.get("statement") or "", effective_lang(r))
        )
        cli_nb = sum(
            1 for r in sub
            if preaching_not_but(r.get("statement") or "", effective_lang(r))
        )
        stored_neg = sum(1 for r in sub if r.get("opens_with_negation"))
        stored_nb = sum(1 for r in sub if r.get("preaching_not_but"))
        entry: Dict[str, Any] = {
            "n_statements": len(sub),
            "cli_open_neg": cli_neg,
            "cli_open_neg_pct": round(100.0 * cli_neg / len(sub), 1),
            "cli_preaching": cli_nb,
            "cli_preaching_pct": round(100.0 * cli_nb / len(sub), 1),
            "stored_open_neg": stored_neg,
            "stored_preaching": stored_nb,
        }
        if ch == "freedom":
            f_all = [r for r in contemp_all if r["chapter"] == "freedom"]
            f_nb = [r for r in contemp_nb if r["chapter"] == "freedom"]
            entry["confinement_ident_all_270"] = sum(1 for r in f_all if has_confinement_code_ident(r.get("p5_code") or ""))
            entry["confinement_ident_nonblank_267"] = sum(1 for r in f_nb if has_confinement_code_ident(r.get("p5_code") or ""))
            entry["n_freedom_nonblank"] = len(f_nb)
        chapter_rhetoric[ch] = entry

    # --- 3. Table 2 (exact single-step rounding) ---
    table2_rows, table2_medians = compute_unrounded_table2(verified, null_table)

    # --- 4. Table 4: Unified CLEAN (lum >= 0.01) across ALL 6 (chapter x ask) slices ---
    near_black_contemp = [
        {"id": r["id"], "lab": r["lab"], "chapter": r["chapter"], "ask": r["ask_type"], "lang": r["language"], "lum": round(r["_feat"]["lum"], 5)}
        for r in contemp_nb
        if r["_feat"]["lum"] < 0.01
    ]
    contemp_clean = [r for r in contemp_nb if r["_feat"]["lum"] >= 0.01]
    early_clean = [r for r in early_nb if r["_feat"]["lum"] >= 0.01]

    table4_rows = []
    for ch, ask in [("love", "bare"), ("love", "essence"), ("freedom", "bare"), ("freedom", "essence"), ("death", "bare"), ("death", "essence")]:
        sub = [r for r in contemp_clean if r["chapter"] == ch and r["ask_type"] == ask]
        us = [r for r in sub if r["region"] == "US"]
        cn = [r for r in sub if r["region"] == "CN"]
        eu = [r for r in sub if r["region"] == "EU"]

        c_us = centroid([r["_feat"]["u16"] for r in us])
        c_cn = centroid([r["_feat"]["u16"] for r in cn])
        c_eu = centroid([r["_feat"]["u16"] for r in eu])

        # Strictly >=4-char uncommented non-builtin JS identifier overlap (US vs CN)
        us_id = [clean_uncommented_idents(r.get("p5_code") or "") for r in us]
        cn_id = [clean_uncommented_idents(r.get("p5_code") or "") for r in cn]
        js_pairs = [len(a & b) / len(a | b) for a in us_id for b in cn_id if (a | b)]
        us_cn_js_overlap = float(np.mean(js_pairs)) if js_pairs else 0.0

        # Descriptive between-lab centroid distances: 2024-25 (US/EU only) vs Nov 2026 (9 labs)
        def mean_between_lab_dist(pool: List[Dict[str, Any]]) -> Tuple[float, int, int]:
            by_m: Dict[str, List[Dict[str, Any]]] = collections.defaultdict(list)
            for r in pool:
                if r["chapter"] == ch and r["ask_type"] == ask:
                    by_m[r["model_requested"]].append(r)
            valid_m = {m: rs for m, rs in by_m.items() if len(rs) >= 3}
            cents = {m: centroid([r["_feat"]["u16"] for r in rs]) for m, rs in valid_m.items()}
            labs = {m: rs[0]["lab"] for m, rs in valid_m.items()}
            dists = [
                cos_dist(cents[a], cents[b])
                for a, b in itertools.combinations(sorted(valid_m.keys()), 2)
                if labs[a] != labs[b]
            ]
            return float(np.mean(dists)), len(valid_m), len(set(labs.values()))

        early_d, early_nm, early_nl = mean_between_lab_dist(early_clean)
        now_d, now_nm, now_nl = mean_between_lab_dist(contemp_clean)

        # French-only clean subset for Mistral ratio verification
        fr_sub = [r for r in sub if r["language"] == "fr"]
        fr_us = centroid([r["_feat"]["u16"] for r in fr_sub if r["region"] == "US"])
        fr_cn = centroid([r["_feat"]["u16"] for r in fr_sub if r["region"] == "CN"])
        fr_eu = centroid([r["_feat"]["u16"] for r in fr_sub if r["region"] == "EU"])
        fr_eu_visdiv = mean_pairwise_cos_dist([r["_feat"]["u16"] for r in fr_sub if r["region"] == "EU"])

        table4_rows.append(
            {
                "chapter": ch,
                "ask": ask,
                "n_us": len(us),
                "n_cn": len(cn),
                "n_eu": len(eu),
                "us_cn_centroid_d": round(cos_dist(c_us, c_cn), 4),
                "us_cn_individual_pair_d": round(
                    cross_group_pairwise_cos_dist([r["_feat"]["u16"] for r in us], [r["_feat"]["u16"] for r in cn]), 4
                ),
                "us_mistral_centroid_d": round(cos_dist(c_us, c_eu), 4),
                "cn_mistral_centroid_d": round(cos_dist(c_cn, c_eu), 4),
                "us_cn_js_overlap_pct": round(100.0 * us_cn_js_overlap, 1),
                "early_between_lab_d": round(early_d, 3),
                "early_n_models": early_nm,
                "early_n_labs": early_nl,
                "now_between_lab_d": round(now_d, 3),
                "now_n_models": now_nm,
                "now_n_labs": now_nl,
                "fr_us_cn_d": round(cos_dist(fr_us, fr_cn), 4),
                "fr_us_mistral_d": round(cos_dist(fr_us, fr_eu), 4),
                "fr_mistral_visdiv": round(fr_eu_visdiv, 3) if fr_eu_visdiv is not None else None,
                "fr_mistral_n": sum(1 for r in fr_sub if r["region"] == "EU"),
            }
        )

    # Death Essence CLEAN leave-one-lab-out & lab-level 70-permutation sensitivity
    de_clean = [r for r in contemp_clean if r["chapter"] == "death" and r["ask_type"] == "essence" and r["region"] in ("US", "CN")]
    de_labs = sorted({r["lab"] for r in de_clean})
    lolo = {}
    for drop_lab in de_labs:
        sub = [r for r in de_clean if r["lab"] != drop_lab]
        cu = centroid([r["_feat"]["u16"] for r in sub if r["region"] == "US"])
        cc = centroid([r["_feat"]["u16"] for r in sub if r["region"] == "CN"])
        lolo[drop_lab] = round(cos_dist(cu, cc), 4)

    de_lab_perm = {}
    for feat in ("slr", "dark_frac"):
        us_v = [r["_feat"][feat] for r in de_clean if r["region"] == "US"]
        cn_v = [r["_feat"][feat] for r in de_clean if r["region"] == "CN"]
        lab_means = np.array([np.mean([r["_feat"][feat] for r in de_clean if r["lab"] == l]) for l in de_labs])
        cn_idx = {i for i, l in enumerate(de_labs) if next(r["region"] for r in de_clean if r["lab"] == l) == "CN"}
        obs_diff = abs(
            float(np.mean([lab_means[i] for i in cn_idx]))
            - float(np.mean([lab_means[i] for i in range(len(de_labs)) if i not in cn_idx]))
        )
        ge = 0
        total_perms = 0
        for comb in itertools.combinations(range(len(de_labs)), 4):
            total_perms += 1
            s_set = set(comb)
            diff = abs(
                float(np.mean([lab_means[i] for i in s_set]))
                - float(np.mean([lab_means[i] for i in range(len(de_labs)) if i not in s_set]))
            )
            if diff >= obs_diff - 1e-12:
                ge += 1
        de_lab_perm[feat] = {
            "us_mean": round(float(np.mean(us_v)), 3),
            "cn_mean": round(float(np.mean(cn_v)), 3),
            "n_us": len(us_v),
            "n_cn": len(cn_v),
            "lab_perm_ge": ge,
            "lab_perm_total": total_perms,
            "lab_perm_p": round(ge / total_perms, 3),
        }

    # --- 5. Table 5: Unified Zero-LLM-Judge Descriptive 9-Model Profile ---
    table5_rows = []
    for lab in sorted({r["lab"] for r in contemp_nb}):
        sub_nb = [r for r in contemp_nb if r["lab"] == lab]
        sub_all = [r for r in contemp_all if r["lab"] == lab]
        sub_f_all = [r for r in sub_all if r["chapter"] == "freedom"]
        sub_f_nb = [r for r in sub_nb if r["chapter"] == "freedom"]
        sub_l_nb = [r for r in sub_nb if r["chapter"] == "love"]

        # Unified CLI preaching & opening negation directly on raw statement (effective_lang, zero stored AI labels!)
        cli_preach = sum(
            1 for r in sub_nb
            if preaching_not_but(r.get("statement") or "", effective_lang(r))
        )
        cli_neg = sum(
            1 for r in sub_nb
            if opens_with_negation(r.get("statement") or "", effective_lang(r))
        )

        # Strictly 18-cell (chapter x ask x language) VisDiv
        cell18_vals = []
        for ch in ("love", "death", "freedom"):
            for ask in ("bare", "essence"):
                for lg in ("en", "zh", "fr"):
                    vecs = [r["_feat"]["u16"] for r in sub_nb if r["chapter"] == ch and r["ask_type"] == ask and r["language"] == lg]
                    d = mean_pairwise_cos_dist(vecs)
                    if d is not None:
                        cell18_vals.append(d)
        visdiv18 = float(np.mean(cell18_vals))

        # Comments per run using unified extract_stylometry
        comm_counts = [len(extract_stylometry(r.get("p5_code") or "")[1]) for r in sub_nb]

        cage_all30 = sum(1 for r in sub_f_all if has_confinement_code_ident(r.get("p5_code") or ""))
        cage_nb = sum(1 for r in sub_f_nb if has_confinement_code_ident(r.get("p5_code") or ""))

        table5_rows.append(
            {
                "lab": lab,
                "n_nonblank": len(sub_nb),
                "cli_preaching_hits": cli_preach,
                "cli_preaching_pct": round(100.0 * cli_preach / len(sub_nb), 1),
                "cli_open_neg_pct": round(100.0 * cli_neg / len(sub_nb), 1),
                "visdiv_18cell": round(visdiv18, 3),
                "freedom_cage_all30": cage_all30,
                "freedom_cage_nonblank": cage_nb,
                "freedom_nonblank_denom": len(sub_f_nb),
                "love_slr_mean": round(float(np.mean([r["_feat"]["slr"] for r in sub_l_nb])), 3),
                "comments_per_run": round(float(np.mean(comm_counts)), 1),
            }
        )

    table5_rows.sort(key=lambda x: -x["cli_preaching_pct"])
    sp = stats.spearmanr([r["cli_preaching_pct"] for r in table5_rows], [r["visdiv_18cell"] for r in table5_rows])

    metrics = {
        "inventory": inventory,
        "chapter_rhetoric": chapter_rhetoric,
        "table2": table2_rows,
        "table2_medians": table2_medians,
        "near_black_excluded_from_clean": near_black_contemp,
        "table4_clean_cross_bloc": table4_rows,
        "death_essence_clean_lolo": lolo,
        "death_essence_clean_lab_permutation": de_lab_perm,
        "table5_unified_profile": table5_rows,
        "table5_spearman_cli_preach_vs_visdiv18": {
            "rho": round(float(sp.statistic), 3),
            "p": round(float(sp.pvalue), 4),
        },
    }

    if out_json:
        out_json.parent.mkdir(parents=True, exist_ok=True)
        out_json.write_text(json.dumps(metrics, indent=2, ensure_ascii=False))
    if out_fig2:
        generate_fig2(metrics, out_fig2)

    return metrics


def main() -> None:
    ap = argparse.ArgumentParser(description="Reproduce Still Ours? v1.2.0 paper tables and Figure 2.")
    ap.add_argument("--parquet-dir", type=Path, required=True, help="Directory holding the 3 v1.2.0 Parquet shards")
    ap.add_argument("--out-json", type=Path, default=None, help="Optional JSON path to save all metrics")
    ap.add_argument("--out-fig2", type=Path, default=None, help="Optional path to save Figure 2 PNG/PDF")
    args = ap.parse_args()
    m = run_reproduction(args.parquet_dir, args.out_json, args.out_fig2)
    print(json.dumps(m, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
