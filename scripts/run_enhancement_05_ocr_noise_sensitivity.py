"""
scripts/run_enhancement_05_ocr_noise_sensitivity.py
====================================================
Enhancement 5: End-to-End OCR-Noise Sensitivity Check passing raw
Qwen2.5-VL-3B-Instruct transcripts vs. clean human-verified ground truth
for 3 historical Davao City ordinances (1956, 1968, 1981) through the full
Stage 1 + Stage 2 pipeline (demo_app.execute_full_ordinance_audit).

Outputs:
  output/enhancement_05_ocr_noise_sensitivity.json
"""

import json
import os
import re
import sys
import time
from pathlib import Path

os.environ.setdefault("TORCH_NUM_THREADS", "6")

if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "src" / "demo"))
import app as demo_app  # noqa: E402

OCR_DIR = REPO_ROOT / "data" / "ocr_benchmark_samples"
OUT_JSON = REPO_ROOT / "output" / "enhancement_05_ocr_noise_sensitivity.json"

PAIRS = [
    {
        "ordinance_id": "Ordinance No. 000044-56 (1956)",
        "raw_file": "Ordinance No. 000044-56_localllm_raw.txt",
        "gt_file": "Ordinance_No_000044-56_ground_truth.txt",
    },
    {
        "ordinance_id": "Ordinance No. 000332-68 (1968)",
        "raw_file": "ordinance_000332_1968_raw_localllm.txt",
        "gt_file": "ordinance_000332_1968_ground_truth.txt",
    },
    {
        "ordinance_id": "Ordinance No. 0166-81 (1981)",
        "raw_file": "Ordinance No. 0166-81_localllm_raw.txt",
        "gt_file": "Ordinance_No_0166-81_ground_truth.txt",
    },
]


def levenshtein(seq1, seq2) -> int:
    n, m = len(seq1), len(seq2)
    if n < m:
        seq1, seq2 = seq2, seq1
        n, m = m, n
    prev = list(range(m + 1))
    for i, c1 in enumerate(seq1, 1):
        curr = [i]
        for j, c2 in enumerate(seq2, 1):
            cost = 0 if c1 == c2 else 1
            curr.append(min(prev[j] + 1, curr[j - 1] + 1, prev[j - 1] + cost))
        prev = curr
    return prev[m]


def strip_page_markers(text: str) -> str:
    lines = []
    for ln in text.splitlines():
        if re.match(r"^\s*===\s*ORDINANCE:.*===\s*$", ln):
            continue
        if re.match(r"^\s*---\s*\[Page\s+\d+\]\s*---\s*$", ln):
            continue
        lines.append(ln)
    return "\n".join(lines).strip()


def compute_wer_cer(hyp_txt: str, ref_txt: str) -> tuple:
    ref_words = ref_txt.split()
    hyp_words = hyp_txt.split()
    wer = levenshtein(hyp_words, ref_words) / max(1, len(ref_words)) * 100.0
    ref_chars = list(ref_txt)
    hyp_chars = list(hyp_txt)
    cer = levenshtein(hyp_chars, ref_chars) / max(1, len(ref_chars)) * 100.0
    return round(wer, 2), round(cer, 2)


def jaccard(a: set, b: set) -> float:
    if not a and not b:
        return 1.0
    if not a or not b:
        return 0.0
    return len(a & b) / len(a | b)


def count_flags(audit_data: dict) -> tuple:
    flags = 0
    flagged_secs = []
    for sec in audit_data.get("sections", []):
        if sec.get("is_boilerplate"):
            continue
        cands = sec.get("candidate_shortlist") or []
        sec_flags = sum(1 for c in cands if c.get("stage2_evaluated") and c.get("is_conflict"))
        if sec_flags > 0:
            flags += sec_flags
            flagged_secs.append(sec.get("sec_num"))
        elif sec.get("verdict") == "CONTRADICTION":
            flags += 1
            flagged_secs.append(sec.get("sec_num"))
    return flags, flagged_secs


def main():
    if not demo_app.NEURAL_ENGINE.is_loaded:
        raise RuntimeError("LocalNeuralEngine failed to load!")

    t0_all = time.perf_counter()
    results = []
    all_j8, all_j50, all_dp = [], [], []
    total_matched_secs = 0
    total_verdict_flips = 0
    total_gt_flags = 0
    total_raw_flags = 0

    for spec in PAIRS:
        raw_txt = strip_page_markers((OCR_DIR / spec["raw_file"]).read_text(encoding="utf-8", errors="replace"))
        gt_txt = strip_page_markers((OCR_DIR / spec["gt_file"]).read_text(encoding="utf-8", errors="replace"))
        wer, cer = compute_wer_cer(raw_txt, gt_txt)

        t0 = time.perf_counter()
        gt_audit = demo_app.execute_full_ordinance_audit(
            gt_txt, spec["gt_file"], retrieval_mode="hybrid", use_kg_threshold=True, use_numeric_bounds=True
        )
        gt_lat = round(time.perf_counter() - t0, 2)

        t1 = time.perf_counter()
        raw_audit = demo_app.execute_full_ordinance_audit(
            raw_txt, spec["raw_file"], retrieval_mode="hybrid", use_kg_threshold=True, use_numeric_bounds=True
        )
        raw_lat = round(time.perf_counter() - t1, 2)

        gt_secs = {s["sec_num"]: s for s in gt_audit.get("sections", []) if not s.get("is_boilerplate")}
        raw_secs = {s["sec_num"]: s for s in raw_audit.get("sections", []) if not s.get("is_boilerplate")}

        gt_flags, gt_fsecs = count_flags(gt_audit)
        raw_flags, raw_fsecs = count_flags(raw_audit)
        total_gt_flags += gt_flags
        total_raw_flags += raw_flags

        sec_comparisons = []
        matched_nums = sorted(set(gt_secs.keys()) & set(raw_secs.keys()))
        for sn in matched_nums:
            gs = gt_secs[sn]
            rs = raw_secs[sn]
            g_c50 = gs.get("candidate_shortlist") or []
            r_c50 = rs.get("candidate_shortlist") or []
            g_top50 = {c.get("provision_id") for c in g_c50 if c.get("provision_id")}
            r_top50 = {c.get("provision_id") for c in r_c50 if c.get("provision_id")}
            g_eval = {c.get("provision_id"): c for c in g_c50 if c.get("stage2_evaluated") and c.get("provision_id")}
            r_eval = {c.get("provision_id"): c for c in r_c50 if c.get("stage2_evaluated") and c.get("provision_id")}

            j8 = jaccard(set(g_eval.keys()), set(r_eval.keys()))
            j50 = jaccard(g_top50, r_top50)
            shared_pids = sorted(set(g_eval.keys()) & set(r_eval.keys()))
            deltas = [abs(float(g_eval[p]["p_contradiction"]) - float(r_eval[p]["p_contradiction"])) for p in shared_pids]

            g_v = gs.get("verdict")
            r_v = rs.get("verdict")
            flipped = (g_v != r_v)
            total_matched_secs += 1
            if flipped:
                total_verdict_flips += 1
            all_j8.append(j8)
            all_j50.append(j50)
            all_dp.extend(deltas)

            sec_comparisons.append({
                "sec_num": sn,
                "gt_verdict": g_v,
                "raw_verdict": r_v,
                "verdict_flipped": flipped,
                "top8_jaccard": round(j8, 4),
                "top50_jaccard": round(j50, 4),
                "shared_top8_count": len(shared_pids),
                "mean_abs_delta_p": round(sum(deltas) / len(deltas), 4) if deltas else None,
                "max_abs_delta_p": round(max(deltas), 4) if deltas else None,
            })

        rec = {
            "ordinance_id": spec["ordinance_id"],
            "wer_pct": wer,
            "cer_pct": cer,
            "gt_total_sections": gt_audit.get("total_sections"),
            "raw_total_sections": raw_audit.get("total_sections"),
            "gt_operative_sections": len(gt_secs),
            "raw_operative_sections": len(raw_secs),
            "matched_operative_sections": len(matched_nums),
            "gt_flags": gt_flags,
            "raw_flags": raw_flags,
            "gt_flagged_sections": gt_fsecs,
            "raw_flagged_sections": raw_fsecs,
            "gt_latency_s": gt_lat,
            "raw_latency_s": raw_lat,
            "mean_top8_jaccard": round(sum(s["top8_jaccard"] for s in sec_comparisons) / max(1, len(sec_comparisons)), 4),
            "mean_top50_jaccard": round(sum(s["top50_jaccard"] for s in sec_comparisons) / max(1, len(sec_comparisons)), 4),
            "verdict_flips": sum(1 for s in sec_comparisons if s["verdict_flipped"]),
            "section_comparisons": sec_comparisons,
        }
        results.append(rec)
        print(
            f"  [{spec['ordinance_id']}] WER={wer}% CER={cer}% | OpSecs GT={len(gt_secs)} vs Raw={len(raw_secs)} | "
            f"Flags GT={gt_flags} vs Raw={raw_flags} | J@8={rec['mean_top8_jaccard']} J@50={rec['mean_top50_jaccard']} | "
            f"Flips={rec['verdict_flips']}/{len(matched_nums)}",
            flush=True,
        )

    summary = {
        "ordinances_tested": len(results),
        "matched_operative_sections": total_matched_secs,
        "mean_top8_jaccard": round(sum(all_j8) / max(1, len(all_j8)), 4),
        "mean_top50_jaccard": round(sum(all_j50) / max(1, len(all_j50)), 4),
        "shared_top8_pairs_compared": len(all_dp),
        "mean_abs_delta_p_contradiction": round(sum(all_dp) / max(1, len(all_dp)), 4),
        "max_abs_delta_p_contradiction": round(max(all_dp), 4) if all_dp else 0.0,
        "total_gt_flags": total_gt_flags,
        "total_raw_flags": total_raw_flags,
        "verdict_flips": total_verdict_flips,
        "verdict_consistency_pct": round((total_matched_secs - total_verdict_flips) / max(1, total_matched_secs) * 100.0, 2),
        "total_elapsed_s": round(time.perf_counter() - t0_all, 2),
    }
    OUT_JSON.write_text(json.dumps({"summary": summary, "ordinances": results}, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"\n[OK] Saved Enhancement 5 -> {OUT_JSON}")
    print("SUMMARY:", json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
