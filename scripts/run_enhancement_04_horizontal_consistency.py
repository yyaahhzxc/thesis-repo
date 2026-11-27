"""
scripts/run_enhancement_04_horizontal_consistency.py
====================================================
Enhancement 4: Mini Horizontal Consistency Case Study across 5 real 2022-2024
amendatory Davao City ordinances evaluated against the local Davao City ordinance
corpus (rows >= national_corpus_limit in unified_dual_statutory_provisions.jsonl).

Outputs:
  output/enhancement_04_horizontal_consistency.json
"""

import json
import os
import re
import sys
import time
from pathlib import Path

os.environ.setdefault("TORCH_NUM_THREADS", "6")

import numpy as np

if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "src" / "demo"))
import app as demo_app  # noqa: E402

UNIFIED_PATH = REPO_ROOT / "data" / "unified_dual_statutory_provisions.jsonl"
OUT_JSON = REPO_ROOT / "output" / "enhancement_04_horizontal_consistency.json"

CASE_SPECS = [
    {
        "case_id": "HORIZ-01",
        "enactment_id": "davao_ordinance_no_0699_24_amendment_uav",
        "self_norm": "0699-24",
        "target_norms": ["0419-20"],
        "domain_label": "UAV / Drone Regulation",
    },
    {
        "case_id": "HORIZ-02",
        "enactment_id": "davao_ordinance_no_0539_24_amending_maritime_coordinating_council",
        "self_norm": "0539-24",
        "target_norms": ["0362-17", "0116-19"],
        "domain_label": "Maritime Coordinating Council",
    },
    {
        "case_id": "HORIZ-03",
        "enactment_id": "davao_ordinance_no_0349_23_amendment_cpdo",
        "self_norm": "0349-23",
        "target_norms": ["0185-23"],
        "domain_label": "City Planning & Development Office",
    },
    {
        "case_id": "HORIZ-04",
        "enactment_id": "davao_ordinance_no_0239_23_amendment_rewards_system_for_athletes",
        "self_norm": "0239-23",
        "target_norms": ["0102-22"],
        "domain_label": "Athletes Rewards System",
    },
    {
        "case_id": "HORIZ-05",
        "enactment_id": "davao_ordinance_no_0897_22_(amend_organic_agri)",
        "self_norm": "0897-22",
        "target_norms": ["0384-10"],
        "domain_label": "Organic Agriculture Code",
    },
]


def norm_ord_num(s: str) -> str:
    m = re.search(r"(\d{2,4})[-–](\d{2,4})", s or "")
    if not m:
        return ""
    return f"{int(m.group(1)):04d}-{int(m.group(2)) % 100:02d}"


def main():
    if not demo_app.NEURAL_ENGINE.is_loaded:
        raise RuntimeError("LocalNeuralEngine failed to load!")

    t0_all = time.perf_counter()
    nat_lim = demo_app.NEURAL_ENGINE.national_corpus_limit
    base_emb = demo_app.NEURAL_ENGINE.statutory_embeddings
    n_emb = len(base_emb)

    local_rows = []
    local_indices = []
    missing_texts = []
    missing_pos = []

    with open(UNIFIED_PATH, "r", encoding="utf-8") as f:
        for idx, line in enumerate(f):
            if not line.strip():
                continue
            item = json.loads(line)
            if idx < nat_lim and item.get("jurisdiction") == "national":
                continue
            item["_global_idx"] = idx
            item["_norm_num"] = norm_ord_num(item.get("enactment_number") or item.get("enactment_id") or "")
            local_pos = len(local_rows)
            local_rows.append(item)
            local_indices.append(idx)
            if idx >= n_emb:
                missing_texts.append((item.get("prepended_text") or item.get("raw_text") or "").strip())
                missing_pos.append(local_pos)

    print(f"[Horiz] Loaded {len(local_rows):,} local/municipal rows (tail unembedded={len(missing_texts):,}).", flush=True)

    # Build local dense embedding matrix aligned with local_rows
    local_emb = np.zeros((len(local_rows), base_emb.shape[1]), dtype=np.float32)
    in_emb_mask = [i for i, g_idx in enumerate(local_indices) if g_idx < n_emb]
    if in_emb_mask:
        g_slice = np.array([local_indices[i] for i in in_emb_mask], dtype=np.int64)
        local_emb[in_emb_mask] = np.asarray(base_emb[g_slice], dtype=np.float32)
    if missing_texts:
        t_enc = time.perf_counter()
        tail_embs = demo_app.NEURAL_ENGINE.embedder.encode(missing_texts, batch_size=128, normalize_embeddings=True)
        for pos, vec in zip(missing_pos, tail_embs):
            local_emb[pos] = vec
        print(f"[Horiz] Encoded {len(missing_texts):,} tail local provisions in {time.perf_counter()-t_enc:.2f}s.", flush=True)

    unique_local_eids = {r.get("enactment_id") for r in local_rows if r.get("enactment_id")}
    local_idx_arr = np.array(local_indices, dtype=np.int64)

    case_results = []
    total_op_secs = 0
    total_hit_top8 = 0
    total_hit_top50 = 0
    total_secs_contradiction = 0
    total_secs_entailment = 0
    mrr_sum = 0.0

    for spec in CASE_SPECS:
        eid = spec["enactment_id"]
        self_norm = spec["self_norm"]
        target_norms = set(spec["target_norms"])

        query_secs = [
            r for r in local_rows
            if r.get("enactment_id") == eid and not r.get("is_boilerplate", False)
        ]
        # Fallback if is_boilerplate wasn't populated
        if not query_secs:
            query_secs = [r for r in local_rows if r.get("enactment_id") == eid]

        # Exclude all rows belonging to the query ordinance (including duplicate archival IDs)
        valid_mask = np.array([
            (r.get("enactment_id") != eid) and (r.get("_norm_num") != self_norm)
            for r in local_rows
        ], dtype=bool)

        sec_outputs = []
        doc_t0 = time.perf_counter()
        doc_best_rank = None
        doc_hit8_secs = 0
        doc_hit50_secs = 0
        doc_top8_contradictions = 0

        for q_sec in query_secs:
            sec_num = q_sec.get("section_number") or ""
            sec_title = q_sec.get("section_title") or ""
            raw_q = (q_sec.get("raw_text") or "").strip()
            ord_num = q_sec.get("enactment_number") or eid
            hdr = f"SECTION {sec_num}: {sec_title}" if sec_title else f"SECTION {sec_num}"
            query_str = f"[{ord_num} | {hdr}] {raw_q}"
            hypothesis = f"[{hdr}] {raw_q}"

            q_emb = demo_app.NEURAL_ENGINE.embedder.encode([query_str], normalize_embeddings=True)[0]
            dense_scores = np.dot(local_emb, q_emb)

            clean_q = re.sub(r"[^a-zA-Z0-9\s]", " ", query_str.lower())
            q_tokens = [w for w in clean_q.split() if len(w) > 2]
            bm_full = demo_app.NEURAL_ENGINE.score_bm25(q_tokens, scope_limit=None) if q_tokens else None
            if bm_full is not None and len(bm_full) > max(local_indices):
                bm_loc = bm_full[local_idx_arr]
                max_bm = float(np.max(bm_loc))
                norm_bm = (bm_loc / max_bm) if max_bm > 0 else bm_loc
                scores = (0.50 * norm_bm) + (0.50 * dense_scores)
            else:
                scores = dense_scores

            scores = np.where(valid_mask, scores, -1e9)
            top50_local = np.argpartition(scores, -50)[-50:]
            top50_local = top50_local[np.argsort(-scores[top50_local])]

            target_ranks = []
            for rank_i, l_pos in enumerate(top50_local, start=1):
                cand_row = local_rows[l_pos]
                if cand_row.get("_norm_num") in target_norms:
                    target_ranks.append((rank_i, l_pos, float(scores[l_pos])))

            hit8 = any(rk <= 8 for rk, _, _ in target_ranks)
            hit50 = len(target_ranks) > 0
            best_rk = target_ranks[0][0] if target_ranks else None
            if best_rk is not None:
                mrr_sum += 1.0 / best_rk
                if doc_best_rank is None or best_rk < doc_best_rank:
                    doc_best_rank = best_rk
            if hit8:
                doc_hit8_secs += 1
            if hit50:
                doc_hit50_secs += 1

            # Evaluate Top-8 via Stage 2 DeBERTa-v3 (tau = 0.45)
            eval_positions = list(top50_local[:8])
            if target_ranks and target_ranks[0][0] > 8:
                eval_positions.append(target_ranks[0][1])

            pairs = []
            cand_meta = []
            for l_pos in eval_positions:
                c_row = local_rows[l_pos]
                c_cit = f"{c_row.get('enactment_number') or c_row.get('enactment_id')} Sec. {c_row.get('section_number') or ''}".strip()
                c_raw = (c_row.get("raw_text") or "").lstrip("- \r\n").strip()
                pairs.append((f"[{c_cit}] {c_raw}", hypothesis))
                rk = int(np.where(top50_local == l_pos)[0][0]) + 1
                cand_meta.append((rk, c_row, c_cit))

            nli_res = demo_app.NEURAL_ENGINE.evaluate_cross_encoder_batch(pairs) if pairs else []
            top8_confs = []
            target_nli = None
            sec_has_contradiction = False
            sec_has_entailment = False

            for (rk, c_row, c_cit), sc in zip(cand_meta, nli_res):
                p_c = float(sc["p_contradiction"])
                p_e = float(sc["p_entailment"])
                p_n = float(sc["p_neutral"])
                is_tgt = c_row.get("_norm_num") in target_norms
                entry = {
                    "rank": rk,
                    "enactment_id": c_row.get("enactment_id"),
                    "citation": c_cit,
                    "is_target_prior": is_tgt,
                    "stage1_score": round(float(scores[local_rows.index(c_row)]) if False else 0.0, 4),
                    "p_contradiction": round(p_c, 4),
                    "p_entailment": round(p_e, 4),
                    "p_neutral": round(p_n, 4),
                }
                if rk <= 8:
                    top8_confs.append(entry)
                    if p_c >= 0.45:
                        sec_has_contradiction = True
                    elif p_e >= 0.45 and p_e > p_c:
                        sec_has_entailment = True
                if is_tgt and target_nli is None:
                    target_nli = entry

            if sec_has_contradiction:
                doc_top8_contradictions += 1
                total_secs_contradiction += 1
            elif sec_has_entailment:
                total_secs_entailment += 1

            sec_outputs.append({
                "section_number": sec_num,
                "section_title": sec_title,
                "hit_top8": hit8,
                "hit_top50": hit50,
                "best_target_rank": best_rk,
                "target_nli": target_nli,
                "top8_flagged_count": sum(1 for e in top8_confs if e["p_contradiction"] >= 0.45),
                "top1_citation": top8_confs[0]["citation"] if top8_confs else None,
                "top1_p_contradiction": top8_confs[0]["p_contradiction"] if top8_confs else None,
            })

        dt_doc = round(time.perf_counter() - doc_t0, 2)
        total_op_secs += len(query_secs)
        total_hit_top8 += doc_hit8_secs
        total_hit_top50 += doc_hit50_secs

        doc_rec = {
            "case_id": spec["case_id"],
            "amendatory_ordinance": query_secs[0].get("enactment_number") if query_secs else eid,
            "enactment_id": eid,
            "domain_label": spec["domain_label"],
            "target_prior_ordinances": sorted(target_norms),
            "operative_sections": len(query_secs),
            "sections_hit_top8": doc_hit8_secs,
            "sections_hit_top50": doc_hit50_secs,
            "doc_hit_top8": doc_hit8_secs > 0,
            "doc_hit_top50": doc_hit50_secs > 0,
            "best_target_rank": doc_best_rank,
            "sections_flagged_contradiction_top8": doc_top8_contradictions,
            "latency_s": dt_doc,
            "section_details": sec_outputs,
        }
        case_results.append(doc_rec)
        print(
            f"  [{spec['case_id']}] {doc_rec['amendatory_ordinance']} -> {spec['target_norms']} | "
            f"op={len(query_secs)} | Hit@8={doc_hit8_secs}/{len(query_secs)} | Hit@50={doc_hit50_secs}/{len(query_secs)} | "
            f"BestRank={doc_best_rank} | ContradictionSecs={doc_top8_contradictions} | {dt_doc}s",
            flush=True,
        )

    summary = {
        "ordinances_evaluated": len(case_results),
        "total_operative_sections": total_op_secs,
        "local_corpus_provisions_searched": len(local_rows),
        "unique_local_enactment_ids": len(unique_local_eids),
        "doc_level_recall_at_8": f"{sum(1 for c in case_results if c['doc_hit_top8'])}/{len(case_results)}",
        "doc_level_recall_at_50": f"{sum(1 for c in case_results if c['doc_hit_top50'])}/{len(case_results)}",
        "section_level_recall_at_8_pct": round(total_hit_top8 / max(1, total_op_secs) * 100, 2),
        "section_level_recall_at_50_pct": round(total_hit_top50 / max(1, total_op_secs) * 100, 2),
        "section_mrr_at_50": round(mrr_sum / max(1, total_op_secs), 4),
        "sections_flagged_contradiction_top8": total_secs_contradiction,
        "sections_flagged_entailment_top8": total_secs_entailment,
        "total_elapsed_s": round(time.perf_counter() - t0_all, 2),
    }

    OUT_JSON.write_text(json.dumps({"summary": summary, "cases": case_results}, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"\n[OK] Saved Enhancement 4 -> {OUT_JSON}")
    print("SUMMARY:", json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
