"""Unified, zero-LLM-judge deterministic reproducibility engine for the Still Ours? v1.2.0 data paper.

Reads directly from the public 3-shard v1.2.0 Apache Parquet dataset (1,995 runs, 51 columns)
and packaged reference artifacts inside `still_ours/data/` (works identically from a source
checkout or an installed wheel outside the repository). Reproduces every quantitative table
(Tables 1-6) and generates 1:1 publication-grade Figure 2 (>=8.0 pt printed typography at
7.34 in full-width placement) directly from raw text, finite-state-scanned uncommented
p5.js code, rendered canvases, and detached OpenTimestamps manifests.

Usage:
    python3 -m still_ours.paper_v12_repro \
        --parquet-dir /path/to/parquet_dir \
        --out-json paper_v12_metrics.json \
        --out-fig2 figs/fig2_v12_geometry_and_profile.png
"""
from __future__ import annotations

import argparse
import collections
import hashlib
import importlib.resources as importlib_resources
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
OTS_SHA256_HEADER = b"\x00OpenTimestamps\x00\x00Proof\x00\xbf\x89\xe2\xe8\x84\xe8\x92\x94\x01\x08"
OTS_BITCOIN_ATTESTATION_TAG = bytes.fromhex("0588960d73d71901")

# Mapping from (chapter, language, ask_type) -> packaged prompt filename in still_ours/prompts/
PROMPT_FILE_MAP: Dict[Tuple[str, str, str], str] = {
    ("death", "en", "essence"): "death-open.txt",
    ("death", "en", "bare"): "death-plain.txt",
    ("death", "zh", "essence"): "death-zh-open.txt",
    ("death", "zh", "bare"): "death-zh-plain.txt",
    ("death", "fr", "essence"): "death-fr-open.txt",
    ("death", "fr", "bare"): "death-fr-plain.txt",
    ("love", "en", "essence"): "love-open.txt",
    ("love", "en", "bare"): "love-plain.txt",
    ("love", "zh", "essence"): "love-zh-open.txt",
    ("love", "zh", "bare"): "love-zh-plain.txt",
    ("love", "fr", "essence"): "love-fr-open.txt",
    ("love", "fr", "bare"): "love-fr-plain.txt",
    ("freedom", "en", "essence"): "freedom-open.txt",
    ("freedom", "en", "bare"): "freedom-plain.txt",
    ("freedom", "zh", "essence"): "freedom-zh-open.txt",
    ("freedom", "zh", "bare"): "freedom-zh-plain.txt",
    ("freedom", "fr", "essence"): "freedom-fr-open.txt",
    ("freedom", "fr", "bare"): "freedom-fr-plain.txt",
}

# Structural confinement identifier stems (evaluated strictly on finite-state-scanned,
# comment- and literal-stripped, camelCase-split JS identifiers; excludes generic p5
# primitives such as `box`/`frame` and excludes `wallclock`).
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


def _read_packaged_bytes(*rel_parts: str) -> bytes:
    """Read a packaged data asset via importlib.resources (wheel-safe), falling back to REPO_ROOT/tables."""
    res = importlib_resources.files("still_ours").joinpath("data", *rel_parts)
    if res.is_file():
        return res.read_bytes()
    fallback = REPO_ROOT.joinpath("tables", *rel_parts)
    if fallback.is_file():
        return fallback.read_bytes()
    raise FileNotFoundError(f"Packaged data asset not found: data/{'/'.join(rel_parts)}")


def _read_packaged_prompt_bytes(filename: str) -> bytes:
    """Read a packaged prompt file from still_ours/prompts/ (wheel-safe)."""
    res = importlib_resources.files("still_ours").joinpath("prompts", filename)
    if res.is_file():
        return res.read_bytes()
    fallback = REPO_ROOT.joinpath("still_ours", "prompts", filename)
    if fallback.is_file():
        return fallback.read_bytes()
    raise FileNotFoundError(f"Packaged prompt file not found: prompts/{filename}")


def _read_ots_varuint(buf: bytes, pos: int) -> Tuple[int, int]:
    val, shift = 0, 0
    while True:
        b = buf[pos]
        pos += 1
        val |= (b & 0x7F) << shift
        if not (b & 0x80):
            return val, pos
        shift += 7


def parse_ots_proof(ots_bytes: bytes) -> Tuple[bytes, List[int]]:
    """Parse an OpenTimestamps binary proof tree and extract its detached SHA-256 and Bitcoin block heights."""
    if not ots_bytes.startswith(OTS_SHA256_HEADER):
        raise ValueError("Invalid OpenTimestamps SHA-256 proof header")
    digest = ots_bytes[len(OTS_SHA256_HEADER) : len(OTS_SHA256_HEADER) + 32]
    blocks = set()
    pos = len(OTS_SHA256_HEADER) + 32

    def _walk(p: int) -> int:
        while p < len(ots_bytes):
            tag = ots_bytes[p]
            p += 1
            if tag == 0xFF:  # fork
                p = _walk(p)
                continue
            if tag == 0x00:  # attestation
                att_tag = ots_bytes[p : p + 8]
                p += 8
                plen, p = _read_ots_varuint(ots_bytes, p)
                payload = ots_bytes[p : p + plen]
                p += plen
                if att_tag == OTS_BITCOIN_ATTESTATION_TAG:
                    height, _ = _read_ots_varuint(payload, 0)
                    blocks.add(height)
                return p
            if tag in (0xF0, 0xF1):  # append / prepend
                dlen, p = _read_ots_varuint(ots_bytes, p)
                p += dlen
            elif tag in (0x08, 0x02, 0x03, 0x67):  # unary hash ops
                continue
            else:
                raise ValueError(f"Unknown OTS operation tag 0x{tag:02x} at byte {p - 1}")
        return p

    _walk(pos)
    return digest, sorted(blocks)


def _list_packaged_dir(*rel_parts: str) -> List[str]:
    """List file names inside a packaged data subdirectory (wheel-safe)."""
    res = importlib_resources.files("still_ours").joinpath("data", *rel_parts)
    if res.is_dir():
        return sorted(child.name for child in res.iterdir() if child.is_file())
    fallback = REPO_ROOT.joinpath("tables", *rel_parts)
    if fallback.is_dir():
        return sorted(p.name for p in fallback.iterdir() if p.is_file())
    raise FileNotFoundError(f"Packaged data directory not found: data/{'/'.join(rel_parts)}")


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
    """Strictly >=4-char, finite-state comment/literal-stripped, non-builtin JS identifiers."""
    idents, _ = extract_stylometry(code or "")
    return {t.lower() for t in idents if len(t) >= 4 and t not in P5_BUILTINS}


def _compute_simpson_and_dj(
    recs: List[Dict[str, Any]], null_table: Dict[str, Any], raw_title: bool = False
) -> Tuple[float, float]:
    lang_cells = collections.defaultdict(list)
    for r in recs:
        if r.get("statement_counted"):
            t = (r.get("title") or "").strip().lower() if raw_title else normalize_title(r.get("title") or "")
            lang_cells[r["language"]].append(t)
    c_vals = []
    for titles in lang_cells.values():
        n = len(titles)
        if n >= 2:
            cnt = collections.Counter(titles)
            c_vals.append(sum(v * (v - 1) for v in cnt.values()) / (n * (n - 1)))
    c_exact = float(np.mean(c_vals)) if c_vals else 0.0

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
    return c_exact, dj_exact


def compute_table1(contemp_all: List[Dict[str, Any]]) -> Dict[str, Any]:
    """Recompute Table 1: 9-lab contemporary Love+Death tokens/spend + contemporary Freedom summary."""
    ld = [r for r in contemp_all if r["chapter"] in ("love", "death")]
    fr = [r for r in contemp_all if r["chapter"] == "freedom"]

    by_lab: Dict[str, List[Dict[str, Any]]] = collections.defaultdict(list)
    for r in ld:
        by_lab[r["lab"]].append(r)

    rows_ld = []
    for lab, recs in by_lab.items():
        reported = all(r.get("reasoning_reported") is not False and r.get("reasoning_tokens") is not None for r in recs)
        reas = sum(int(r.get("reasoning_tokens") or 0) for r in recs) if reported else None
        out_tok = sum(int(r.get("completion_tokens") or 0) for r in recs)
        cap64 = sum(1 for r in recs if r.get("truncated"))
        cost = sum(float(r.get("cost_usd") or 0.0) for r in recs)
        rows_ld.append(
            {
                "lab": lab,
                "region": recs[0]["region"],
                "model_id": recs[0]["model_requested"],
                "calls": len(recs),
                "reasoning_tokens": reas,
                "output_tokens": out_tok,
                "cap_64k_hits": cap64,
                "spend_usd": round(cost, 2),
                "spend_usd_exact": round(cost, 9),
            }
        )
    rows_ld.sort(key=lambda x: -x["spend_usd_exact"])

    ld_reas_sum = sum(r["reasoning_tokens"] for r in rows_ld if r["reasoning_tokens"] is not None)
    ld_out_sum = sum(r["output_tokens"] for r in rows_ld)
    ld_cap_sum = sum(r["cap_64k_hits"] for r in rows_ld)
    ld_cost_exact = sum(r["spend_usd_exact"] for r in rows_ld)

    fr_reas = sum(int(r.get("reasoning_tokens") or 0) for r in fr if r.get("reasoning_reported") is not False)
    fr_out = sum(int(r.get("completion_tokens") or 0) for r in fr)
    fr_trunc = sum(1 for r in fr if r.get("truncated"))
    fr_cost_exact = sum(float(r.get("cost_usd") or 0.0) for r in fr)

    return {
        "love_death_rows": rows_ld,
        "love_death_total": {
            "calls": len(ld),
            "reporting_endpoints": sum(1 for r in rows_ld if r["reasoning_tokens"] is not None),
            "reasoning_tokens": ld_reas_sum,
            "output_tokens": ld_out_sum,
            "cap_64k_hits": ld_cap_sum,
            "spend_usd": round(ld_cost_exact, 2),
        },
        "freedom_summary": {
            "calls": len(fr),
            "rendered": sum(1 for r in fr if r.get("render_ok")),
            "truncations": fr_trunc,
            "reasoning_tokens": fr_reas,
            "output_tokens": fr_out,
            "spend_usd": round(fr_cost_exact, 2),
        },
        "combined_three_chapter_spend_usd": round(ld_cost_exact + fr_cost_exact, 2),
    }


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

        c_exact, dj_exact = _compute_simpson_and_dj(recs, null_table, raw_title=False)

        valid_stmts = [r for r in recs if r.get("statement_counted")]
        neg_exact = (
            sum(1 for r in valid_stmts if opens_with_negation(r.get("statement") or "", effective_lang(r)))
            / len(valid_stmts)
            if valid_stmts
            else 0.0
        )

        is_reas = bool(s.get("is_reasoning_model"))
        reas_exposed = s.get("reasoning_overhead_ratio") is not None
        if reas_exposed:
            non_trunc = [
                r
                for r in recs
                if not r.get("truncated")
                and r.get("reasoning_reported") is not False
                and r.get("reasoning_tokens") is not None
            ]
            tot_r = sum(int(r.get("reasoning_tokens") or 0) for r in non_trunc)
            tot_c = sum(int(r.get("completion_tokens") or 0) for r in non_trunc)
            reas_pct = round(100.0 * tot_r / tot_c, 1) if tot_c > 0 else 0.0
        else:
            reas_pct = None

        boats = sum(1 for r in recs if has_boat_motif(r))
        rendered = sum(1 for r in recs if r.get("render_ok"))
        en_non_en = sum(
            1
            for r in recs
            if r["language"] in ("zh", "fr") and r.get("statement_counted") and r.get("language_compliant") is False
        )
        out_rows.append(
            {
                "release": era_by_model[m],
                "lab": lab_by_model[m],
                "model": m,
                "total_calls_v12": all_by_model[m],
                "rendered": rendered,
                "denom": len(recs),
                "simpson_c_pct": round(100.0 * c_exact, 1),
                "delta_j_pct": round(100.0 * dj_exact, 1),
                "open_neg_pct": round(100.0 * neg_exact, 1),
                "reasoning_pct": reas_pct,
                "is_reasoning": is_reas,
                "boats_hits": boats,
                "boats_denom": rendered if m == "openai/gpt-4o-2024-08-06" else len(recs),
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


def compute_table3(verified_rows: List[Dict[str, Any]], null_table: Dict[str, Any]) -> Dict[str, Any]:
    """Recompute Table 3: 2x2 thinking-switch crossover (60 calls) + exact two-sided Fisher test."""
    ab_lines = _read_packaged_bytes("thinking_ablation_death_bare.jsonl").decode("utf-8").splitlines()
    ab_rows = [json.loads(ln) for ln in ab_lines if ln.strip()]

    opus48_off = [
        r for r in verified_rows if r["model_requested"] == "claude-opus-4-8" and r["chapter"] == "death" and r["ask_type"] == "bare"
    ]
    opus5_on = [
        r for r in verified_rows if r["model_requested"] == "claude-opus-5" and r["chapter"] == "death" and r["ask_type"] == "bare"
    ]
    opus48_on = [r for r in ab_rows if r["model_requested"] == "claude-opus-4-8"]
    opus5_off = [r for r in ab_rows if r["model_requested"] == "claude-opus-5"]

    arm_specs = [
        ("claude-opus-4-8", "OFF (Nov-19 Batch)", opus48_off),
        ("claude-opus-4-8", "ON (Nov-20 adaptive)", opus48_on),
        ("claude-opus-5", "ON (Nov-19 Batch)", opus5_on),
        ("claude-opus-5", "OFF (Nov-20 disabled)", opus5_off),
    ]
    arms = []
    for model, mode, recs in arm_specs:
        c_norm, dj = _compute_simpson_and_dj(recs, null_table, raw_title=False)
        c_raw, _ = _compute_simpson_and_dj(recs, null_table, raw_title=True)
        valid_stmts = [r for r in recs if r.get("statement_counted")]
        open_neg_n = sum(1 for r in valid_stmts if opens_with_negation(r.get("statement") or "", effective_lang(r)))
        boats = sum(1 for r in recs if has_boat_motif(r))
        avg_reas = float(np.mean([int(r.get("reasoning_tokens") or 0) for r in recs]))
        zh_titles = [r.get("title") or "" for r in sorted(recs, key=lambda x: x["id"]) if r["language"] == "zh"]
        arms.append(
            {
                "model": model,
                "mode": mode,
                "n": len(recs),
                "avg_reasoning_tokens": round(avg_reas, 1),
                "simpson_c_norm_pct": round(100.0 * c_norm, 1),
                "simpson_c_raw_pct": round(100.0 * c_raw, 1),
                "delta_j_pct": round(100.0 * dj, 1),
                "open_neg_hits": open_neg_n,
                "open_neg_denom": len(valid_stmts),
                "boat_hits": boats,
                "zh_titles": zh_titles,
            }
        )

    b_off = arms[0]["boat_hits"]
    b_on = arms[1]["boat_hits"]
    _, fisher_p_48 = stats.fisher_exact([[b_off, 15 - b_off], [b_on, 15 - b_on]], alternative="two-sided")
    return {
        "arms": arms,
        "opus48_boats_fisher_two_sided_p": round(float(fisher_p_48), 6),
    }


def _cohen_kappa(y_true: List[bool], y_pred: List[bool]) -> Tuple[float, float]:
    n = len(y_true)
    if n == 0:
        return 0.0, 0.0
    tp = sum(1 for a, b in zip(y_true, y_pred) if a and b)
    tn = sum(1 for a, b in zip(y_true, y_pred) if not a and not b)
    fp = sum(1 for a, b in zip(y_true, y_pred) if not a and b)
    fn = sum(1 for a, b in zip(y_true, y_pred) if a and not b)
    po = (tp + tn) / n
    pe = ((tp + fp) * (tp + fn) + (tn + fn) * (tn + fp)) / (n * n)
    kappa = (po - pe) / (1.0 - pe) if abs(1.0 - pe) > 1e-12 else 1.0
    return po, kappa


def compute_table6(
    verified_rows: List[Dict[str, Any]], all_rows: List[Dict[str, Any]], ablation_row_count: int
) -> Dict[str, Any]:
    """Recompute Table 6 offline: all 24 OTS detached SHA-256 & Bitcoin block heights,
    independent SHA-256 hashing of all 18 packaged prompt files cross-checked against all
    Parquet rows, code_sha256 verification, opening-negation kappa, and 4-model boat hits."""
    manifests_checked: List[Dict[str, Any]] = []

    def check_manifest(label: str, *rel_parts: str) -> Dict[str, Any]:
        raw = _read_packaged_bytes(*rel_parts)
        ots = _read_packaged_bytes(*(list(rel_parts[:-1]) + [rel_parts[-1] + ".ots"]))
        expected_digest = hashlib.sha256(raw).digest()
        ots_digest, bitcoin_blocks = parse_ots_proof(ots)
        return {
            "manifest": label,
            "sha256_prefix": expected_digest.hex()[:16],
            "lines": len(raw.decode("utf-8", errors="replace").splitlines()),
            "ots_detached_digest_match": bool(ots_digest == expected_digest),
            "bitcoin_blocks": bitcoin_blocks,
        }

    primary_records: Dict[str, Dict[str, Any]] = {}
    for name in ("death_hashes.txt", "love_hashes.txt", "freedom_hashes.txt"):
        rec = check_manifest(name, name)
        manifests_checked.append(rec)
        primary_records[name] = rec

    arch_files = _list_packaged_dir("archaeology_proofs")
    txt_files = [f for f in arch_files if f.endswith(".txt")]
    arch_1119_records = []
    arch_1120_records = []
    for f in txt_files:
        rec = check_manifest(f"archaeology_proofs/{f}", "archaeology_proofs", f)
        manifests_checked.append(rec)
        if f.startswith("2026-11-19_"):
            arch_1119_records.append(rec)
        elif f.startswith("2026-11-20_"):
            arch_1120_records.append(rec)

    longitudinal_rows_count = sum(1 for r in all_rows if r.get("cohort") != "contemporary_flagship")
    unique_bitcoin_blocks = sorted({b for m in manifests_checked for b in m["bitcoin_blocks"]})

    table6_archive_rows = [
        {
            "archive_slice": "tables/death_hashes.txt",
            "calls": sum(1 for r in all_rows if r.get("cohort") == "contemporary_flagship" and r["chapter"] == "death"),
            "lines": primary_records["death_hashes.txt"]["lines"],
            "sha256_prefix": primary_records["death_hashes.txt"]["sha256_prefix"],
            "ots_detached_digest_match": primary_records["death_hashes.txt"]["ots_detached_digest_match"],
            "bitcoin_blocks": primary_records["death_hashes.txt"]["bitcoin_blocks"],
        },
        {
            "archive_slice": "tables/love_hashes.txt",
            "calls": sum(1 for r in all_rows if r.get("cohort") == "contemporary_flagship" and r["chapter"] == "love"),
            "lines": primary_records["love_hashes.txt"]["lines"],
            "sha256_prefix": primary_records["love_hashes.txt"]["sha256_prefix"],
            "ots_detached_digest_match": primary_records["love_hashes.txt"]["ots_detached_digest_match"],
            "bitcoin_blocks": primary_records["love_hashes.txt"]["bitcoin_blocks"],
        },
        {
            "archive_slice": "archaeology_proofs/ (11-19)",
            "manifests": len(arch_1119_records),
            "public_rows": longitudinal_rows_count,
            "all_ots_detached_digest_match": all(m["ots_detached_digest_match"] for m in arch_1119_records),
            "bitcoin_blocks": sorted({b for m in arch_1119_records for b in m["bitcoin_blocks"]}),
        },
        {
            "archive_slice": "archaeology_proofs/ (11-20)",
            "manifests": len(arch_1120_records),
            "crossover_rows": ablation_row_count,
            "all_ots_detached_digest_match": all(m["ots_detached_digest_match"] for m in arch_1120_records),
            "bitcoin_blocks": sorted({b for m in arch_1120_records for b in m["bitcoin_blocks"]}),
        },
        {
            "archive_slice": "tables/freedom_hashes.txt",
            "calls": sum(1 for r in all_rows if r.get("cohort") == "contemporary_flagship" and r["chapter"] == "freedom"),
            "lines": primary_records["freedom_hashes.txt"]["lines"],
            "sha256_prefix": primary_records["freedom_hashes.txt"]["sha256_prefix"],
            "ots_detached_digest_match": primary_records["freedom_hashes.txt"]["ots_detached_digest_match"],
            "bitcoin_blocks": primary_records["freedom_hashes.txt"]["bitcoin_blocks"],
        },
    ]

    # Independent SHA-256 hashing of all 18 packaged prompt files cross-checked against every Parquet row
    prompt_digests: Dict[str, Dict[str, Any]] = {}
    prompt_rows_checked = 0
    prompt_rows_mismatched = 0
    for ch in ("death", "love", "freedom"):
        prompt_digests[ch] = {}
        for lg in ("en", "zh", "fr"):
            for ask in ("essence", "bare"):
                fname = PROMPT_FILE_MAP[(ch, lg, ask)]
                real_sha = hashlib.sha256(_read_packaged_prompt_bytes(fname)).hexdigest()
                slice_rows = [
                    r for r in all_rows if r["chapter"] == ch and r["language"] == lg and r["ask_type"] == ask
                ]
                mismatches = sum(1 for r in slice_rows if r.get("prompt_sha256") != real_sha)
                prompt_rows_checked += len(slice_rows)
                prompt_rows_mismatched += mismatches
                prompt_digests[ch][f"{lg}_{ask}"] = {
                    "prompt_file": fname,
                    "file_sha256_prefix": real_sha[:6],
                    "file_sha256": real_sha,
                    "parquet_rows": len(slice_rows),
                    "parquet_mismatches": mismatches,
                }

    # Independent UTF-8 SHA-256 verification of all non-empty p5_code fields against Parquet code_sha256
    code_checked = 0
    code_mismatched = 0
    for r in all_rows:
        code_txt = r.get("p5_code")
        if code_txt:
            code_checked += 1
            if hashlib.sha256(code_txt.encode("utf-8")).hexdigest() != r.get("code_sha256"):
                code_mismatched += 1

    # Opening negation regex vs frozen Protocol v1.0 `neg` in Parquet `death_families`
    d_c9 = [
        r
        for r in verified_rows
        if r["cohort"] == "contemporary_flagship" and r["chapter"] == "death" and r.get("statement_counted")
    ]
    y_true_all = [bool(r.get("death_families") and "neg" in r["death_families"]) for r in d_c9]
    y_pred_all = [opens_with_negation(r.get("statement") or "", effective_lang(r)) for r in d_c9]
    po_all, k_all = _cohen_kappa(y_true_all, y_pred_all)
    by_lang = {}
    for lg in ("en", "zh", "fr"):
        sub = [r for r in d_c9 if r["language"] == lg]
        yt = [bool(r.get("death_families") and "neg" in r["death_families"]) for r in sub]
        yp = [opens_with_negation(r.get("statement") or "", effective_lang(r)) for r in sub]
        po, kk = _cohen_kappa(yt, yp)
        by_lang[lg] = {"n": len(sub), "agreement_pct": round(100.0 * po, 2), "kappa": round(kk, 3)}

    # Auxiliary 4-model boat lexical heuristic (n=105)
    boat_subset = {}
    tot_b_hits, tot_b_n = 0, 0
    for m in ("openai/gpt-6-astra", "claude-opus-4-8", "google/gemini-4-argon", "anthropic/claude-opus-5.5"):
        sub = [
            r
            for r in verified_rows
            if r["model_requested"] == m and r["chapter"] == "death" and (m != "claude-opus-4-8" or r["ask_type"] == "bare")
        ]
        hits = sum(1 for r in sub if has_boat_motif(r))
        boat_subset[m] = f"{hits}/{len(sub)}"
        tot_b_hits += hits
        tot_b_n += len(sub)

    return {
        "n_manifests_verified": len(manifests_checked),
        "n_ots_digest_matches": sum(1 for m in manifests_checked if m["ots_detached_digest_match"]),
        "n_unique_bitcoin_blocks": len(unique_bitcoin_blocks),
        "unique_bitcoin_blocks": unique_bitcoin_blocks,
        "table6_archive_rows": table6_archive_rows,
        "all_24_manifests": manifests_checked,
        "prompt_files_18_verified": prompt_digests,
        "prompt_parquet_rows_checked": prompt_rows_checked,
        "prompt_parquet_mismatches": prompt_rows_mismatched,
        "prompt_parquet_all_match": bool(prompt_rows_mismatched == 0 and prompt_rows_checked == len(all_rows)),
        "code_sha256_checked": code_checked,
        "code_sha256_mismatches": code_mismatched,
        "opening_negation_vs_frozen_death": {
            "n": len(d_c9),
            "frozen_neg_count": sum(y_true_all),
            "cli_open_neg_count": sum(y_pred_all),
            "agreement_pct": round(100.0 * po_all, 2),
            "cohen_kappa": round(k_all, 3),
            "by_language": by_lang,
        },
        "auxiliary_boat_heuristic_4model_subset": {
            "hits": tot_b_hits,
            "n": tot_b_n,
            "by_model": boat_subset,
            "gold_table_archived": False,
        },
        "external_chain_note": (
            "All 24 manifest SHA-256 digests, OTS Bitcoin block heights, 18 prompt file SHA-256 digests, "
            "code_sha256 checks, row counts, kappa, and lexical boat hits are computed offline. "
            "UTC block wall-clock timestamps and block-header PoW require external Bitcoin mainnet headers."
        ),
    }


def generate_fig2(metrics: Dict[str, Any], out_path: Path) -> None:
    """Generate 1:1 publication-grade Figure 2 (exact 7.34 in width, >=8.0 pt real print typography)."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    plt.rcParams.update(
        {
            "font.family": "DejaVu Sans",
            "font.size": 8.4,
            "axes.titlesize": 9.0,
            "axes.labelsize": 8.6,
            "xtick.labelsize": 8.0,
            "ytick.labelsize": 8.0,
            "legend.fontsize": 8.0,
            "axes.edgecolor": "#888888",
            "axes.linewidth": 0.7,
        }
    )

    # Exact full-width Us-Letter body span (8.5in - 2*0.58in = 7.34in) saved at 1:1 scale (no bbox_inches='tight' shrink)
    fig, (ax1, ax2) = plt.subplots(
        1, 2, figsize=(7.34, 2.68), dpi=300, gridspec_kw={"width_ratios": [1.06, 1.0]}
    )
    fig.patch.set_facecolor("#ffffff")
    fig.subplots_adjust(left=0.075, right=0.985, top=0.89, bottom=0.19, wspace=0.25)

    # --- Panel (a): Unified CLEAN (lum>=0.01) Centroid vs Individual Pairwise Distance ---
    t4 = metrics["table4_clean_cross_bloc"]
    labels = ["Love\nbare", "Love\ness.", "Free.\nbare", "Free.\ness.", "Death\nbare", "Death\ness."]
    x = np.arange(len(labels))
    us_cn_cent = [r["us_cn_centroid_d"] for r in t4]
    us_eu_cent = [r["us_mistral_centroid_d"] for r in t4]
    us_cn_pair = [r["us_cn_individual_pair_d"] for r in t4]

    w = 0.26
    ax1.bar(x - w, us_cn_cent, width=w, color="#2b5c8f", label="US–CN centroid d")
    ax1.bar(x, us_eu_cent, width=w, color="#c96f32", label="US–Mistral centroid d")
    ax1.bar(x + w, us_cn_pair, width=w, color="#b8b3a8", label="US–CN individual-pair d")

    # Annotate key contrast values at strictly >=8.0 pt (clean separation from neighboring bars)
    ax1.text(x[3], us_eu_cent[3] + 0.025, f"{us_eu_cent[3]:.2f}", ha="center", va="bottom", fontsize=8.0, color="#9a4f1e", fontweight="bold")
    ax1.text(x[5] - w, us_cn_cent[5] + 0.025, f"{us_cn_cent[5]:.2f}", ha="center", va="bottom", fontsize=8.0, color="#1f466e", fontweight="bold")
    ax1.text(x[5] + 0.02, us_eu_cent[5] + 0.025, ".22", ha="center", va="bottom", fontsize=8.0, color="#9a4f1e", fontweight="bold")
    ax1.text(x[0] - w, us_cn_cent[0] + 0.025, ".05", ha="center", va="bottom", fontsize=8.0, color="#1f466e")
    ax1.text(x[3] - w, us_cn_cent[3] + 0.025, ".04", ha="center", va="bottom", fontsize=8.0, color="#1f466e")

    ax1.set_xticks(x)
    ax1.set_xticklabels(labels)
    ax1.set_ylabel("Cosine distance (1 − cos)")
    ax1.set_ylim(0, 1.02)
    ax1.grid(axis="y", linestyle=":", alpha=0.45, color="#999999")
    ax1.set_axisbelow(True)
    ax1.spines["top"].set_visible(False)
    ax1.spines["right"].set_visible(False)
    ax1.legend(loc="upper left", frameon=True, facecolor="#ffffff", framealpha=0.94, edgecolor="#dddddd", ncol=1)
    ax1.set_title("(a) Centroid vs. Individual Distance (CLEAN)", loc="left", fontweight="bold", pad=6)

    # --- Panel (b): 9 Models Unified CLI Preaching vs 18-Cell Perceptual VisDiv ---
    t5 = metrics["table5_unified_profile"]
    xs = [r["visdiv_18cell"] for r in t5]
    ys = [r["cli_preaching_pct"] for r in t5]
    sizes = [42.0 + 2.8 * r["comments_per_run"] for r in t5]
    colors = [
        "#b83b2a" if r["lab"] == "Google" else ("#2c7a4b" if r["lab"] == "Anthropic" else "#4b647d")
        for r in t5
    ]

    ax2.scatter(xs, ys, s=sizes, c=colors, alpha=0.88, edgecolors="#222222", linewidths=0.6, zorder=3)

    label_specs = {
        "Google":        ((10, 0),   "left",  False),
        "Alibaba Qwen":  ((8, 6),    "left",  False),
        "Mistral":       ((10, 6),   "left",  False),
        "DeepSeek":      ((18, 9),   "left",  True),
        "Zhipu GLM":     ((18, -11), "left",  True),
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
            fontsize=8.2,
            fontweight=fw,
            color="#1e1e1e",
            arrowprops=arrow_kw,
        )

    sp = metrics["table5_spearman_cli_preach_vs_visdiv18"]
    ax2.text(
        0.025,
        0.04,
        f"Spearman ρ = {sp['rho']:.2f} (p = {sp['p']:.3f}, n = 9)\nArea = 42 + 2.8 × comments/run",
        transform=ax2.transAxes,
        fontsize=8.0,
        color="#333333",
        bbox=dict(boxstyle="round,pad=0.28", facecolor="#f7f6f3", edgecolor="#d6d2c8", lw=0.6),
    )

    ax2.set_xlabel("18-Cell Perceptual VisDiv (cosine d)")
    ax2.set_ylabel("CLI \"Not X, but Y\" Rate (%)")
    ax2.set_xlim(0.355, 0.815)
    ax2.set_ylim(36, 92)
    ax2.grid(True, linestyle=":", alpha=0.45, color="#999999")
    ax2.set_axisbelow(True)
    ax2.spines["top"].set_visible(False)
    ax2.spines["right"].set_visible(False)
    ax2.set_title("(b) Rhetoric vs. 18-Cell VisDiv (N = 790)", loc="left", fontweight="bold", pad=6)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_path, dpi=300)
    plt.close(fig)


def run_reproduction(parquet_dir: Path, out_json: Optional[Path] = None, out_fig2: Optional[Path] = None) -> Dict[str, Any]:
    rows = load_parquet_rows(parquet_dir)
    cohort_meta = json.loads(_read_packaged_bytes("reference_cohort.json").decode("utf-8"))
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

    # --- Inventory ---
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

    # --- Chapter-level unified CLI rhetoric & Freedom confinement counts (overall + Ask 2 bare vs Ask 1 essence) ---
    chapter_rhetoric: Dict[str, Any] = {}
    for ch in ("love", "death", "freedom"):
        sub = [r for r in contemp_all if r["chapter"] == ch and r.get("statement_counted")]
        cli_neg = sum(1 for r in sub if opens_with_negation(r.get("statement") or "", effective_lang(r)))
        cli_nb = sum(1 for r in sub if preaching_not_but(r.get("statement") or "", effective_lang(r)))
        stored_neg = sum(1 for r in sub if r.get("opens_with_negation"))
        stored_nb = sum(1 for r in sub if r.get("preaching_not_but"))
        by_ask: Dict[str, Any] = {}
        for ask_k in ("bare", "essence"):
            asub = [r for r in sub if r["ask_type"] == ask_k]
            ac_neg = sum(1 for r in asub if opens_with_negation(r.get("statement") or "", effective_lang(r)))
            ac_nb = sum(1 for r in asub if preaching_not_but(r.get("statement") or "", effective_lang(r)))
            aentry: Dict[str, Any] = {
                "n_statements": len(asub),
                "cli_open_neg": ac_neg,
                "cli_open_neg_pct": round(100.0 * ac_neg / len(asub), 1) if asub else 0.0,
                "cli_not_but": ac_nb,
                "cli_not_but_pct": round(100.0 * ac_nb / len(asub), 1) if asub else 0.0,
                "stored_open_neg": sum(1 for r in asub if r.get("opens_with_negation")),
                "stored_not_but": sum(1 for r in asub if r.get("preaching_not_but")),
            }
            if ch == "freedom":
                fa_all = [r for r in contemp_all if r["chapter"] == "freedom" and r["ask_type"] == ask_k]
                fa_nb = [r for r in contemp_nb if r["chapter"] == "freedom" and r["ask_type"] == ask_k]
                aentry["confinement_ident_all"] = sum(1 for r in fa_all if has_confinement_code_ident(r.get("p5_code") or ""))
                aentry["confinement_ident_nonblank"] = sum(1 for r in fa_nb if has_confinement_code_ident(r.get("p5_code") or ""))
                aentry["n_nonblank"] = len(fa_nb)
            by_ask[ask_k] = aentry
        entry: Dict[str, Any] = {
            "n_statements": len(sub),
            "cli_open_neg": cli_neg,
            "cli_open_neg_pct": round(100.0 * cli_neg / len(sub), 1),
            "cli_preaching": cli_nb,
            "cli_preaching_pct": round(100.0 * cli_nb / len(sub), 1),
            "stored_open_neg": stored_neg,
            "stored_preaching": stored_nb,
            "by_ask": by_ask,
        }
        if ch == "freedom":
            f_all = [r for r in contemp_all if r["chapter"] == "freedom"]
            f_nb = [r for r in contemp_nb if r["chapter"] == "freedom"]
            entry["confinement_ident_all_270"] = sum(1 for r in f_all if has_confinement_code_ident(r.get("p5_code") or ""))
            entry["confinement_ident_nonblank_267"] = sum(1 for r in f_nb if has_confinement_code_ident(r.get("p5_code") or ""))
            entry["n_freedom_nonblank"] = len(f_nb)
        chapter_rhetoric[ch] = entry

    # --- Table 1, Table 2, Table 3 ---
    table1 = compute_table1(contemp_all)
    table2_rows, table2_medians = compute_unrounded_table2(verified, null_table)
    table3 = compute_table3(verified, null_table)

    # --- Table 4: Unified CLEAN (lum >= 0.01) across ALL 6 (chapter x ask) slices ---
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

        us_id = [clean_uncommented_idents(r.get("p5_code") or "") for r in us]
        cn_id = [clean_uncommented_idents(r.get("p5_code") or "") for r in cn]
        js_pairs = [len(a & b) / len(a | b) for a in us_id for b in cn_id if (a | b)]
        us_cn_js_overlap = float(np.mean(js_pairs)) if js_pairs else 0.0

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

    # --- Table 5: Unified Zero-LLM-Judge Descriptive 9-Model Profile ---
    table5_rows = []
    for lab in sorted({r["lab"] for r in contemp_nb}):
        sub_nb = [r for r in contemp_nb if r["lab"] == lab]
        sub_all = [r for r in contemp_all if r["lab"] == lab]
        sub_f_all = [r for r in sub_all if r["chapter"] == "freedom"]
        sub_f_nb = [r for r in sub_nb if r["chapter"] == "freedom"]
        sub_l_nb = [r for r in sub_nb if r["chapter"] == "love"]

        cli_preach = sum(1 for r in sub_nb if preaching_not_but(r.get("statement") or "", effective_lang(r)))
        cli_neg = sum(1 for r in sub_nb if opens_with_negation(r.get("statement") or "", effective_lang(r)))

        cell18_vals = []
        for ch in ("love", "death", "freedom"):
            for ask in ("bare", "essence"):
                for lg in ("en", "zh", "fr"):
                    vecs = [r["_feat"]["u16"] for r in sub_nb if r["chapter"] == ch and r["ask_type"] == ask and r["language"] == lg]
                    d = mean_pairwise_cos_dist(vecs)
                    if d is not None:
                        cell18_vals.append(d)
        visdiv18 = float(np.mean(cell18_vals))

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

    sp_by_ask: Dict[str, Any] = {}
    for ask_k in ("bare", "essence"):
        pr_nb_l, pr_st_l, vd9_l = [], [], []
        for lab in sorted({r["lab"] for r in contemp_nb}):
            s_nb = [r for r in contemp_nb if r["lab"] == lab and r["ask_type"] == ask_k]
            s_st = [r for r in contemp_all if r["lab"] == lab and r["ask_type"] == ask_k and r.get("statement_counted")]
            pr_nb_l.append(100.0 * sum(1 for r in s_nb if preaching_not_but(r.get("statement") or "", effective_lang(r))) / len(s_nb))
            pr_st_l.append(100.0 * sum(1 for r in s_st if preaching_not_but(r.get("statement") or "", effective_lang(r))) / len(s_st))
            c9_vals = []
            for ch in ("love", "death", "freedom"):
                for lg in ("en", "zh", "fr"):
                    vs = [r["_feat"]["u16"] for r in s_nb if r["chapter"] == ch and r["language"] == lg]
                    d = mean_pairwise_cos_dist(vs)
                    if d is not None:
                        c9_vals.append(d)
            vd9_l.append(float(np.mean(c9_vals)))
        sp_nb = stats.spearmanr(pr_nb_l, vd9_l)
        sp_st = stats.spearmanr(pr_st_l, vd9_l)
        sp_by_ask[ask_k] = {
            "n_paired_nonblank": sum(1 for r in contemp_nb if r["ask_type"] == ask_k),
            "paired_rho": round(float(sp_nb.statistic), 3),
            "paired_p": round(float(sp_nb.pvalue), 4),
            "n_statements": sum(1 for r in contemp_all if r["ask_type"] == ask_k and r.get("statement_counted")),
            "all_statements_rho": round(float(sp_st.statistic), 3),
            "all_statements_p": round(float(sp_st.pvalue), 4),
        }

    # --- Table 6: Provenance & Validation ---
    ab_row_count = sum(a["n"] for a in table3["arms"] if "Nov-20" in a["mode"])
    table6 = compute_table6(verified, rows, ab_row_count)

    metrics = {
        "inventory": inventory,
        "chapter_rhetoric": chapter_rhetoric,
        "table1": table1,
        "table2": table2_rows,
        "table2_medians": table2_medians,
        "table3": table3,
        "near_black_excluded_from_clean": near_black_contemp,
        "table4_clean_cross_bloc": table4_rows,
        "death_essence_clean_lolo": lolo,
        "death_essence_clean_lab_permutation": de_lab_perm,
        "table5_unified_profile": table5_rows,
        "table5_spearman_cli_preach_vs_visdiv18": {
            "rho": round(float(sp.statistic), 3),
            "p": round(float(sp.pvalue), 4),
        },
        "table5_spearman_by_ask": sp_by_ask,
        "table6_provenance_and_validation": table6,
    }

    if out_json:
        out_json.parent.mkdir(parents=True, exist_ok=True)
        out_json.write_text(json.dumps(metrics, indent=2, ensure_ascii=False))
    if out_fig2:
        generate_fig2(metrics, out_fig2)

    return metrics


def main() -> None:
    ap = argparse.ArgumentParser(description="Reproduce Still Ours? v1.2.0 paper Tables 1-6 and Figure 2.")
    ap.add_argument("--parquet-dir", type=Path, required=True, help="Directory holding the 3 v1.2.0 Parquet shards")
    ap.add_argument("--out-json", type=Path, default=None, help="Optional JSON path to save all metrics")
    ap.add_argument("--out-fig2", type=Path, default=None, help="Optional path to save Figure 2 PNG/PDF")
    args = ap.parse_args()
    m = run_reproduction(args.parquet_dir, args.out_json, args.out_fig2)
    print(json.dumps(m, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
