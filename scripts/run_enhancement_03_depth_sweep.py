"""
scripts/run_enhancement_03_depth_sweep.py
=========================================
Enhancement 3: Per-Section Candidate Depth Sweep (k in {8, 15, 25, 50}) across
Tier 2 (N=6, 52 sections) and Tier 3 Standard 8 (N=8, 113 operative sections).

Runs Stage 1 Hybrid retrieval once per operative section (k=50), then evaluates
Stage 2 DeBERTa-v3 incrementally over slices [0:8], [8:15], [15:25], [25:50]
with genuine CPU wall-clock timing per slice, so cumulative recall, specificity,
F1/F2, raw UI pairs, and CPU latency at k=8, 15, 25, 50 are exact without
redundant Stage 2 forward passes.

Outputs:
  output/enhancement_03_depth_sweep.json
"""

import hashlib
import json
import os
import sys
import time
from pathlib import Path

os.environ.setdefault("TORCH_NUM_THREADS", "6")

import pypdf

if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "src" / "demo"))
sys.path.insert(0, str(REPO_ROOT / "scripts"))
import app as demo_app  # noqa: E402
import run_full_system_ablations as rfsa  # noqa: E402

TIER2_BENCHMARK_PATH = REPO_ROOT / "ground_truth" / "tier2_synthetic_drafts" / "tier2_draft_ordinances_benchmark.jsonl"
TIER2_PDF_DIR = REPO_ROOT / "ground_truth" / "tier2_synthetic_drafts" / "tier2_draft_ordinances_pdf"
TIER3_PDF_DIR = REPO_ROOT / "src" / "demo" / "sample_cases" / "pdf"
OUT_JSON = REPO_ROOT / "output" / "enhancement_03_depth_sweep.json"

K_LEVELS = [8, 15, 25, 50]
SLICES = [(0, 8), (8, 15), (15, 25), (25, 50)]
TIER3_STD8 = [c for c in rfsa.TIER3_CASES if c[0] not in ("DAVAO-TIER3-03", "DAVAO-TIER3-04")]
TIER3_CONTROL_IDS = {"DAVAO-TIER3-02", "DAVAO-TIER3-05", "DAVAO-TIER3-07", "DAVAO-TIER3-08"}
TIER3_INVALID_IDS = {"DAVAO-TIER3-01", "DAVAO-TIER3-06", "SC-PHIL-09", "SC-PHIL-10"}


def eval_doc_incremental(raw_text: str, pdf_name: str) -> tuple:
    """
    Returns (chunks_with_evaluated_50_cands, stage1_s, cumulative_stage2_s_by_k).
    """
    doc_title, chunks = demo_app.chunk_ordinance_sections(raw_text, default_title=pdf_name)
    doc_cited_eids = demo_app.extract_cited_enactment_ids(raw_text)

    t_s1 = 0.0
    slice_s2 = {k: 0.0 for k in K_LEVELS}

    for ch in chunks:
        if ch.get("is_boilerplate"):
            ch["eval50"] = []
            continue

        s_marker = ch.get("sec_marker") or f"SECTION {ch['sec_num']}"
        hdr = f"{s_marker}: {ch['sec_title']}" if ch.get("sec_title") else s_marker
        q_str = f"[{doc_title} | {hdr}] {ch['text']}"
        hyp = f"[{hdr}] {ch['text']}"

        t0 = time.perf_counter()
        raw_cands = demo_app.NEURAL_ENGINE.retrieve_top_k(q_str, k=58, scope="national", retrieval_mode="hybrid")
        valid_cands = [
            c for c in raw_cands
            if not c["citation"].lower().startswith(("act no.", "act_", "commonwealth act", "commonwealth_act"))
            and "4354" not in c["citation"]
        ][:50]
        t_s1 += time.perf_counter() - t0

        evaluated = []
        for (lo, hi), k_lvl in zip(SLICES, K_LEVELS):
            sub_cands = valid_cands[lo:hi]
            t1 = time.perf_counter()
            if sub_cands:
                pairs = [
                    (f"[{c['citation']}] {(c.get('raw_text') or c.get('prepended_text', '')).lstrip('- \r\n')}".strip(), hyp)
                    for c in sub_cands
                ]
                # Batch in groups of 8 to keep padding compact on CPU
                nli_res = []
                for bi in range(0, len(pairs), 8):
                    nli_res.extend(demo_app.NEURAL_ENGINE.evaluate_cross_encoder_batch(pairs[bi : bi + 8]))

                for cand, sc in zip(sub_cands, nli_res):
                    c_raw = cand.get("raw_text") or cand.get("prepended_text", "")
                    d_g, dom, rel_t = demo_app.compute_topological_distance(cand["citation"], ch["text"], c_raw, draft_cited_eids=doc_cited_eids)
                    tau_dyn = demo_app.compute_dynamic_threshold(d_g, is_vertical=True, tau_base=0.45, delta_tau=0.15)
                    num_chk = demo_app.verify_dynamic_numeric_bounds(c_raw, ch["text"])
                    has_num = bool(num_chk.get("breached"))
                    is_c = (sc["p_contradiction"] >= tau_dyn) or has_num
                    cand_copy = dict(cand)
                    cand_copy.update({
                        "stage2_evaluated": True,
                        "p_contradiction": sc["p_contradiction"],
                        "p_entailment": sc["p_entailment"],
                        "p_neutral": sc["p_neutral"],
                        "stage2_confidence": max(round(sc["p_contradiction"] * 100.0, 1), 95.0 if has_num else 0.0),
                        "graph_distance_d_g": d_g,
                        "dynamic_threshold": tau_dyn,
                        "dynamic_threshold_pct": round(tau_dyn * 100.0, 1),
                        "numeric_bound_breach": num_chk if has_num else None,
                        "is_conflict": is_c,
                    })
                    evaluated.append(cand_copy)
            slice_s2[k_lvl] += time.perf_counter() - t1

        ch["eval50"] = evaluated

    cum_s2 = {}
    running = 0.0
    for k_lvl in K_LEVELS:
        running += slice_s2[k_lvl]
        cum_s2[k_lvl] = round(t_s1 + running, 2)

    return chunks, round(t_s1, 2), cum_s2


def project_at_k(chunks: list, k_lvl: int) -> list:
    projected = []
    for ch in chunks:
        if ch.get("is_boilerplate"):
            projected.append({
                "sec_num": ch["sec_num"],
                "sec_title": ch.get("sec_title"),
                "is_boilerplate": True,
                "verdict": "NEUTRAL",
                "candidate_shortlist": [],
            })
            continue
        sub = [dict(c) for c in ch["eval50"][:k_lvl]]
        confs = [
            (max(c["p_contradiction"], 0.95) if (c.get("numeric_bound_breach") or {}).get("breached") else c["p_contradiction"], c)
            for c in sub if c.get("is_conflict")
        ]
        if confs:
            confs.sort(key=lambda x: x[0], reverse=True)
            verdict = "CONTRADICTION"
            tgt = confs[0][1]["citation"]
        else:
            pri = sub[0] if sub else None
            verdict = "ENTAILMENT" if (pri and pri["p_entailment"] >= 0.45 and pri["p_entailment"] > pri["p_contradiction"]) else "NEUTRAL"
            tgt = pri["citation"] if pri else ""
        projected.append({
            "sec_num": ch["sec_num"],
            "sec_title": ch.get("sec_title"),
            "text": ch["text"],
            "is_boilerplate": False,
            "verdict": verdict,
            "target_statute": tgt,
            "candidate_shortlist": sub,
        })
    return projected


def main():
    if not demo_app.NEURAL_ENGINE.is_loaded:
        raise RuntimeError("LocalNeuralEngine failed to load!")

    # Disable Stage 2 pair cache hits across identical k runs? No, within one run each section's 50 cands are distinct!
    # Wait: clear cache before Tier 2 and Tier 3 so CPU latency reflects genuine fresh inference!
    demo_app.NEURAL_ENGINE._stage2_cache.clear()

    # --- Tier 2 Depth Sweep ---
    print("=== Running Depth Sweep (k in {8, 15, 25, 50}) on Tier 2 (N=6) ===", flush=True)
    gold_docs = {json.loads(ln)["doc_id"]: json.loads(ln) for ln in open(TIER2_BENCHMARK_PATH, encoding="utf-8") if ln.strip()}
    t2_chunks = {}
    t2_lat_by_k = {k: 0.0 for k in K_LEVELS}
    for did in sorted(gold_docs.keys()):
        p = TIER2_PDF_DIR / f"{did}.pdf"
        txt = "\n\n".join(pg.extract_text() or "" for pg in pypdf.PdfReader(str(p)).pages).strip()
        chs, s1_s, cum_s2 = eval_doc_incremental(txt, p.name)
        t2_chunks[did] = chs
        for k_lvl in K_LEVELS:
            t2_lat_by_k[k_lvl] += cum_s2[k_lvl]
        print(f"  [T2] {did}: S1={s1_s}s | Total@8={cum_s2[8]}s | @15={cum_s2[15]}s | @25={cum_s2[25]}s | @50={cum_s2[50]}s", flush=True)

    t2_summary = {}
    for k_lvl in K_LEVELS:
        v_docs, v_provs = [], []
        for did in sorted(gold_docs.keys()):
            proj = project_at_k(t2_chunks[did], k_lvl)
            d_rec, s_ev = rfsa.evaluate_tier2_sections_against_gold(did, gold_docs[did], proj, 0.0)
            v_docs.append(d_rec)
            v_provs.extend(s_ev)
        s = rfsa.compute_tier2_metrics(v_provs, v_docs)
        s["total_latency_s"] = round(t2_lat_by_k[k_lvl], 2)
        t2_summary[f"k={k_lvl}"] = s
        print(f"  [T2 Summary k={k_lvl}] TP={s['binary_confusion_matrix']['true_positives']} FP={s['binary_confusion_matrix']['false_positives']} Spec={s['binary_metrics']['section_level_specificity_pct']}% F1={s['binary_metrics']['contradiction_f1']} UI_Pairs={s['total_ui_conflict_pairs']} Exact={s['exact_answer_key_statute_matches']}/7 Time={s['total_latency_s']}s", flush=True)

    # --- Tier 3 Standard 8 Depth Sweep ---
    print("\n=== Running Depth Sweep (k in {8, 15, 25, 50}) on Tier 3 Standard 8 (N=8) ===", flush=True)
    demo_app.NEURAL_ENGINE._stage2_cache.clear()
    t3_chunks = {}
    t3_meta = {}
    t3_lat_by_k = {k: 0.0 for k in K_LEVELS}
    for cid, pname in TIER3_STD8:
        p = TIER3_PDF_DIR / pname
        rdr = pypdf.PdfReader(str(p))
        txt = "\n\n".join(pg.extract_text() or "" for pg in rdr.pages).strip()
        chs, s1_s, cum_s2 = eval_doc_incremental(txt, pname)
        t3_chunks[cid] = chs
        t3_meta[cid] = (pname, len(rdr.pages), hashlib.sha256(p.read_bytes()).hexdigest()[:16])
        for k_lvl in K_LEVELS:
            t3_lat_by_k[k_lvl] += cum_s2[k_lvl]
        print(f"  [T3] {cid}: S1={s1_s}s | Total@8={cum_s2[8]}s | @15={cum_s2[15]}s | @25={cum_s2[25]}s | @50={cum_s2[50]}s", flush=True)

    t3_summary = {}
    for k_lvl in K_LEVELS:
        inv_caught = 0
        ctrl_op_total = 0
        ctrl_cleared = 0
        ctrl_pairs = 0
        std8_pairs = 0
        per_case = {}
        for cid, pname in TIER3_STD8:
            proj = project_at_k(t3_chunks[cid], k_lvl)
            _, pgs, sha = t3_meta[cid]
            c_rec = rfsa.summarize_tier3_case(cid, pname, pgs, sha, proj, 0.0)
            per_case[cid] = {
                "substantive_sections": c_rec["substantive_sections"],
                "total_conflicts_found": c_rec["total_conflicts_found"],
                "problematic_sections": c_rec["problematic_sections"],
            }
            std8_pairs += c_rec["total_conflicts_found"]
            if cid in TIER3_INVALID_IDS and c_rec["total_conflicts_found"] > 0:
                inv_caught += 1
            if cid in TIER3_CONTROL_IDS:
                ctrl_op_total += c_rec["substantive_sections"]
                ctrl_cleared += c_rec["substantive_sections"] - len(c_rec["problematic_sections"])
                ctrl_pairs += c_rec["total_conflicts_found"]
        t3_summary[f"k={k_lvl}"] = {
            "invalidated_std8_recall": f"{inv_caught}/4",
            "control_sections_cleared": ctrl_cleared,
            "control_sections_total": ctrl_op_total,
            "control_clearance_pct": round(ctrl_cleared / max(1, ctrl_op_total) * 100.0, 1),
            "control_ui_pairs": ctrl_pairs,
            "std8_total_ui_pairs": std8_pairs,
            "total_latency_s": round(t3_lat_by_k[k_lvl], 2),
            "per_case": per_case,
        }
        print(f"  [T3 Summary k={k_lvl}] Inv={inv_caught}/4 CtrlClear={t3_summary[f'k={k_lvl}']['control_clearance_pct']}% ({ctrl_cleared}/{ctrl_op_total}) Std8Pairs={std8_pairs} Time={t3_summary[f'k={k_lvl}']['total_latency_s']}s", flush=True)

    OUT_JSON.write_text(json.dumps({"tier2": t2_summary, "tier3_std8": t3_summary}, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"\n[OK] Saved Enhancement 3 -> {OUT_JSON}")


if __name__ == "__main__":
    main()

