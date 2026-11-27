"""
scripts/run_enhancement_02_v7_kg_charter_ablation.py
====================================================
Enhancement 2: V7 Ablation (Inverse-Degree KG Hub Dampening + General Pre-1991
Superseded City-Charter Filter) on Tier 2 (N=6, 52 sections) and Tier 3 Standard 8
(N=8, 113 operative sections).

Variants compared:
  V5  : Hybrid Stage 1 + Stage 2 KG tau* + Dynamic Numeric Bounds (Baseline)
  V6  : V5 + Unfiltered 1-Hop KG Stage 1 Expansion
  V7a : V5 + General Pre-1991 Superseded City-Charter Filter
  V7b : V5 + Degree-Penalized 1-Hop KG Stage 1 Expansion (weight = 1 / log2(2 + deg))
  V7  : V5 + Degree-Penalized 1-Hop KG Expansion + Pre-1991 City-Charter Filter

Outputs:
  output/enhancement_02_v7_ablation.json
"""

import hashlib
import json
import math
import os
import re
import sys
import time
from collections import defaultdict
from pathlib import Path

os.environ.setdefault("TORCH_NUM_THREADS", "6")

import numpy as np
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

UNIFIED_PATH = REPO_ROOT / "data" / "unified_dual_statutory_provisions.jsonl"
TIER2_BENCHMARK_PATH = REPO_ROOT / "ground_truth" / "tier2_synthetic_drafts" / "tier2_draft_ordinances_benchmark.jsonl"
TIER2_PDF_DIR = REPO_ROOT / "ground_truth" / "tier2_synthetic_drafts" / "tier2_draft_ordinances_pdf"
TIER3_PDF_DIR = REPO_ROOT / "src" / "demo" / "sample_cases" / "pdf"
OUT_JSON = REPO_ROOT / "output" / "enhancement_02_v7_ablation.json"

CHARTER_TITLE_RE = re.compile(
    r"\b(?:(?:revised\s+)?charter\s+of\s+(?:the\s+city\s+of\b|[a-z]+\s+city\b)|creating\s+the\s+city\s+of\b)",
    re.IGNORECASE,
)
TIER3_STD8 = [c for c in rfsa.TIER3_CASES if c[0] not in ("DAVAO-TIER3-03", "DAVAO-TIER3-04")]
TIER3_CONTROL_IDS = {"DAVAO-TIER3-02", "DAVAO-TIER3-05", "DAVAO-TIER3-07", "DAVAO-TIER3-08"}
TIER3_INVALID_IDS = {"DAVAO-TIER3-01", "DAVAO-TIER3-06", "SC-PHIL-09", "SC-PHIL-10"}


def build_superseded_charter_mask(nat_limit: int) -> tuple:
    mask = np.zeros(nat_limit, dtype=bool)
    matched_eids = {}
    with open(UNIFIED_PATH, "r", encoding="utf-8") as f:
        for i, line in enumerate(f):
            if i >= nat_limit:
                break
            d = json.loads(line)
            yr = d.get("year") or 9999
            try:
                yr = int(yr)
            except Exception:
                yr = 9999
            title = d.get("enactment_title") or ""
            if yr < 1991 and CHARTER_TITLE_RE.search(title):
                mask[i] = True
                eid = d.get("enactment_id")
                if eid not in matched_eids:
                    matched_eids[eid] = (d.get("enactment_number"), yr, title[:80])
    return mask, matched_eids


def retrieve_top_k_filtered(query_text: str, k: int, charter_mask: np.ndarray, filter_charters: bool, corpus_kg: rfsa.UnifiedCorpusAndKG) -> list:
    nat_lim = corpus_kg.national_corpus_limit
    search_mat = demo_app.NEURAL_ENGINE.statutory_embeddings[:nat_lim]
    q_emb = demo_app.NEURAL_ENGINE.embedder.encode([query_text], normalize_embeddings=True)[0]
    dense_scores = np.dot(search_mat, q_emb)

    clean_q = re.sub(r"[^a-zA-Z0-9\s]", " ", query_text.lower())
    q_tokens = [w for w in clean_q.split() if len(w) > 2]
    bm_scope = demo_app.NEURAL_ENGINE.score_bm25(q_tokens, scope_limit=nat_lim) if q_tokens else None
    if bm_scope is not None:
        max_bm = float(np.max(bm_scope))
        norm_bm = (bm_scope / max_bm) if max_bm > 0 else bm_scope
        scores = (0.50 * norm_bm) + (0.50 * dense_scores)
    else:
        scores = dense_scores

    if filter_charters:
        scores = np.where(charter_mask, -1e9, scores)

    top_idx = np.argpartition(scores, -50)[-50:]
    sorted_top = top_idx[np.argsort(-scores[top_idx])]

    cands = []
    with open(UNIFIED_PATH, "rb") as f:
        for idx in sorted_top:
            if scores[idx] < -1e8:
                continue
            f.seek(demo_app.NEURAL_ENGINE.provision_offsets[idx])
            item = json.loads(f.readline().decode("utf-8"))
            eid = item.get("enactment_id") or ""
            en_num = item.get("enactment_number") or eid
            sec_num = item.get("section_number") or ""
            cit = f"{en_num} {sec_num}".strip()
            if cit.lower().startswith(("act no.", "act_", "commonwealth act", "commonwealth_act")) or "4354" in cit:
                continue
            cands.append({
                "rank": len(cands) + 1,
                "provision_id": item.get("provision_id"),
                "enactment_id": eid,
                "citation": cit,
                "title": (item.get("enactment_title") or "").strip(),
                "raw_text": item.get("raw_text", ""),
                "prepended_text": item.get("prepended_text") or item.get("raw_text", ""),
                "similarity": round(float(scores[idx]), 4),
            })
            if len(cands) >= k:
                break
    return cands


def evaluate_doc_variant(
    raw_text: str,
    pdf_name: str,
    corpus_kg: rfsa.UnifiedCorpusAndKG,
    charter_mask: np.ndarray,
    filter_charters: bool,
    use_kg_expansion: bool,
    use_degree_dampening: bool,
) -> tuple:
    t0 = time.perf_counter()
    doc_title, chunks = demo_app.chunk_ordinance_sections(raw_text, default_title=pdf_name)
    doc_cited_eids = demo_app.extract_cited_enactment_ids(raw_text)
    nat_limit = corpus_kg.national_corpus_limit
    nat_emb = demo_app.NEURAL_ENGINE.statutory_embeddings[:nat_limit]

    audited_sections = []
    with open(UNIFIED_PATH, "rb") as f_uni:
        for ch in chunks:
            if ch.get("is_boilerplate"):
                audited_sections.append({
                    "sec_num": ch["sec_num"],
                    "sec_title": ch.get("sec_title"),
                    "is_boilerplate": True,
                    "verdict": "NEUTRAL",
                    "candidate_shortlist": [],
                })
                continue

            s_marker = ch.get("sec_marker") or f"SECTION {ch['sec_num']}"
            hdr = f"{s_marker}: {ch['sec_title']}" if ch.get("sec_title") else s_marker
            q_str = f"[{doc_title} | {hdr}] {ch['text']}"
            hyp = f"[{hdr}] {ch['text']}"

            base_eval = retrieve_top_k_filtered(q_str, 8, charter_mask, filter_charters, corpus_kg)

            extra_cands = []
            if use_kg_expansion:
                already_pids = {c["provision_id"] for c in base_eval if c.get("provision_id")}
                already_cits = {c["citation"] for c in base_eval}
                seed_eids = set(doc_cited_eids)
                for bc in base_eval:
                    beid = bc.get("enactment_id")
                    if beid and not rfsa.is_obsolete_colonial(beid):
                        seed_eids.add(beid)
                e_kg = set(seed_eids)
                for seid in seed_eids:
                    for nb in corpus_kg.kg_adj.get(seid, ()):
                        e_kg.add(nb)

                kg_rows = []
                for eid in e_kg:
                    for r_idx in corpus_kg.eid_to_op_rows.get(eid, ()):
                        if filter_charters and charter_mask[r_idx]:
                            continue
                        if corpus_kg.row_to_pid.get(r_idx) not in already_pids:
                            kg_rows.append(r_idx)

                if kg_rows:
                    q_emb = demo_app.NEURAL_ENGINE.embedder.encode([q_str], normalize_embeddings=True)[0]
                    kg_arr = np.array(kg_rows, dtype=np.int64)
                    dense_kg = np.dot(nat_emb[kg_arr], q_emb)
                    clean_q = re.sub(r"[^a-zA-Z0-9\s]", " ", q_str.lower())
                    q_toks = [w for w in clean_q.split() if len(w) > 2]
                    bm_scope = demo_app.NEURAL_ENGINE.score_bm25(q_toks, scope_limit=nat_limit) if q_toks else None
                    if bm_scope is not None:
                        max_bm = float(np.max(bm_scope))
                        norm_bm_kg = (bm_scope[kg_arr] / max_bm) if max_bm > 0 else bm_scope[kg_arr]
                        hybrid_kg = (0.50 * norm_bm_kg) + (0.50 * dense_kg)
                    else:
                        hybrid_kg = dense_kg

                    if use_degree_dampening:
                        damp = np.array(
                            [1.0 / math.log2(2.0 + len(corpus_kg.kg_adj.get(corpus_kg.row_to_eid.get(int(r), ""), ()))) for r in kg_rows],
                            dtype=np.float64,
                        )
                        rerank_kg = hybrid_kg * damp
                    else:
                        rerank_kg = hybrid_kg

                    top_local = np.argpartition(rerank_kg, -min(16, len(rerank_kg)))[-min(16, len(rerank_kg)):]
                    top_local = top_local[np.argsort(-rerank_kg[top_local])]
                    for o_i in top_local:
                        if len(extra_cands) >= 8:
                            break
                        r_idx = int(kg_rows[o_i])
                        f_uni.seek(demo_app.NEURAL_ENGINE.provision_offsets[r_idx])
                        item = json.loads(f_uni.readline().decode("utf-8"))
                        cit = f"{item.get('enactment_number') or item.get('enactment_id')} {item.get('section_number') or ''}".strip()
                        if cit in already_cits:
                            continue
                        already_cits.add(cit)
                        extra_cands.append({
                            "rank": 8 + len(extra_cands) + 1,
                            "provision_id": item.get("provision_id"),
                            "enactment_id": item.get("enactment_id"),
                            "citation": cit,
                            "title": (item.get("enactment_title") or "").strip(),
                            "raw_text": item.get("raw_text", ""),
                            "prepended_text": item.get("prepended_text") or item.get("raw_text", ""),
                            "similarity": round(float(rerank_kg[o_i]), 4),
                            "kg_expanded": True,
                        })

            eval_cands = base_eval + extra_cands
            pairs = [
                (f"[{c['citation']}] {(c.get('raw_text') or c.get('prepended_text', '')).lstrip('- \r\n')}".strip(), hyp)
                for c in eval_cands
            ]
            nli_res = demo_app.NEURAL_ENGINE.evaluate_cross_encoder_batch(pairs) if pairs else []
            confs = []
            for cand, sc in zip(eval_cands, nli_res):
                c_raw = cand.get("raw_text") or cand.get("prepended_text", "")
                d_g, dom, rel_t = demo_app.compute_topological_distance(cand["citation"], ch["text"], c_raw, draft_cited_eids=doc_cited_eids)
                tau_dyn = demo_app.compute_dynamic_threshold(d_g, is_vertical=True, tau_base=0.45, delta_tau=0.15)
                num_chk = demo_app.verify_dynamic_numeric_bounds(c_raw, ch["text"])
                has_num = bool(num_chk.get("breached"))
                is_c = (sc["p_contradiction"] >= tau_dyn) or has_num
                cand.update({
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
                if is_c:
                    eff = max(sc["p_contradiction"], 0.95) if has_num else sc["p_contradiction"]
                    confs.append((eff, cand))

            if confs:
                confs.sort(key=lambda x: x[0], reverse=True)
                verdict = "CONTRADICTION"
                tgt = confs[0][1]["citation"]
            else:
                pri = eval_cands[0] if eval_cands else None
                verdict = "ENTAILMENT" if (pri and pri["p_entailment"] >= 0.45 and pri["p_entailment"] > pri["p_contradiction"]) else "NEUTRAL"
                tgt = pri["citation"] if pri else ""

            audited_sections.append({
                "sec_num": ch["sec_num"],
                "sec_title": ch.get("sec_title"),
                "text": ch["text"],
                "is_boilerplate": False,
                "verdict": verdict,
                "target_statute": tgt,
                "candidate_shortlist": eval_cands,
            })

    return audited_sections, round(time.perf_counter() - t0, 2)


def main():
    if not demo_app.NEURAL_ENGINE.is_loaded:
        raise RuntimeError("LocalNeuralEngine failed to load!")

    corpus_kg = rfsa.UnifiedCorpusAndKG()
    charter_mask, matched_charters = build_superseded_charter_mask(corpus_kg.national_corpus_limit)
    print(f"[CharterFilter] General pre-1991 city-charter rule matched {len(matched_charters)} enactments ({int(charter_mask.sum()):,} provisions).", flush=True)

    # Load Tier 2 & Tier 3 Standard 8 texts
    gold_docs = {json.loads(ln)["doc_id"]: json.loads(ln) for ln in open(TIER2_BENCHMARK_PATH, encoding="utf-8") if ln.strip()}
    t2_texts = {}
    for did in sorted(gold_docs.keys()):
        p = TIER2_PDF_DIR / f"{did}.pdf"
        t2_texts[did] = (p.name, "\n\n".join(pg.extract_text() or "" for pg in pypdf.PdfReader(str(p)).pages).strip())

    t3_texts = {}
    for cid, pname in TIER3_STD8:
        p = TIER3_PDF_DIR / pname
        rdr = pypdf.PdfReader(str(p))
        t3_texts[cid] = (pname, len(rdr.pages), hashlib.sha256(p.read_bytes()).hexdigest()[:16], "\n\n".join(pg.extract_text() or "" for pg in rdr.pages).strip())

    variants = [
        ("V5_baseline", False, False, False),
        ("V6_kg_exp_unfiltered", False, True, False),
        ("V7a_charter_filter_only", True, False, False),
        ("V7b_kg_hub_dampened_only", False, True, True),
        ("V7_kg_dampened_plus_charter", True, True, True),
    ]

    out_t2 = {}
    out_t3 = {}

    for vname, f_charter, use_kg, use_damp in variants:
        print(f"\n=== Running {vname} ===", flush=True)
        # Tier 2
        v_docs, v_provs, t2_lat = [], [], 0.0
        for did in sorted(gold_docs.keys()):
            pname, txt = t2_texts[did]
            secs, dt = evaluate_doc_variant(txt, pname, corpus_kg, charter_mask, f_charter, use_kg, use_damp)
            t2_lat += dt
            d_rec, s_ev = rfsa.evaluate_tier2_sections_against_gold(did, gold_docs[did], secs, dt)
            v_docs.append(d_rec)
            v_provs.extend(s_ev)
        t2_sum = rfsa.compute_tier2_metrics(v_provs, v_docs)
        t2_sum["total_audit_latency_s"] = round(t2_lat, 2)
        out_t2[vname] = t2_sum
        print(f"  [Tier 2 {vname}] TP={t2_sum['binary_confusion_matrix']['true_positives']} FP={t2_sum['binary_confusion_matrix']['false_positives']} Spec={t2_sum['binary_metrics']['section_level_specificity_pct']}% F1={t2_sum['binary_metrics']['contradiction_f1']} UI_Pairs={t2_sum['total_ui_conflict_pairs']} Exact={t2_sum['exact_answer_key_statute_matches']}/7 Time={t2_lat:.1f}s", flush=True)

        # Tier 3 Standard 8
        t3_cases = {}
        t3_lat = 0.0
        ctrl_op_total = 0
        ctrl_cleared = 0
        ctrl_pairs = 0
        std8_pairs = 0
        std8_flagged_secs = 0
        inv_caught = 0
        for cid, _ in TIER3_STD8:
            pname, pgs, sha, txt = t3_texts[cid]
            secs, dt = evaluate_doc_variant(txt, pname, corpus_kg, charter_mask, f_charter, use_kg, use_damp)
            t3_lat += dt
            c_rec = rfsa.summarize_tier3_case(cid, pname, pgs, sha, secs, dt)
            # Strip bulky text fields for compact JSON
            t3_cases[cid] = {
                "total_sections": c_rec["total_sections"],
                "substantive_sections": c_rec["substantive_sections"],
                "total_conflicts_found": c_rec["total_conflicts_found"],
                "problematic_sections": c_rec["problematic_sections"],
                "audit_latency_s": c_rec["audit_latency_s"],
            }
            std8_pairs += c_rec["total_conflicts_found"]
            std8_flagged_secs += len(c_rec["problematic_sections"])
            if cid in TIER3_INVALID_IDS and c_rec["total_conflicts_found"] > 0:
                inv_caught += 1
            if cid in TIER3_CONTROL_IDS:
                ctrl_op_total += c_rec["substantive_sections"]
                ctrl_cleared += c_rec["substantive_sections"] - len(c_rec["problematic_sections"])
                ctrl_pairs += c_rec["total_conflicts_found"]

        t3_sum = {
            "invalidated_std8_recall": f"{inv_caught}/4",
            "control_sections_cleared": ctrl_cleared,
            "control_sections_total": ctrl_op_total,
            "control_clearance_pct": round(ctrl_cleared / max(1, ctrl_op_total) * 100.0, 1),
            "control_ui_pairs": ctrl_pairs,
            "std8_total_ui_pairs": std8_pairs,
            "std8_total_flagged_sections": std8_flagged_secs,
            "std8_total_latency_s": round(t3_lat, 2),
            "per_case": t3_cases,
        }
        out_t3[vname] = t3_sum
        print(f"  [Tier 3 {vname}] Inv={inv_caught}/4 CtrlClear={t3_sum['control_clearance_pct']}% ({ctrl_cleared}/{ctrl_op_total}) CtrlPairs={ctrl_pairs} Std8Pairs={std8_pairs} Time={t3_lat:.1f}s", flush=True)

    payload = {
        "charter_filter_stats": {
            "matched_enactments_count": len(matched_charters),
            "matched_provisions_count": int(charter_mask.sum()),
            "sample_matched_enactments": {k: v for k, v in list(matched_charters.items())[:15]},
        },
        "tier2_variants": out_t2,
        "tier3_std8_variants": out_t3,
    }
    OUT_JSON.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"\n[OK] Saved Enhancement 2 -> {OUT_JSON}")


if __name__ == "__main__":
    main()
