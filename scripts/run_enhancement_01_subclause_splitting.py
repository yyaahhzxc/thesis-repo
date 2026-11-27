"""
scripts/run_enhancement_01_subclause_splitting.py
=================================================
Enhancement 1: Sub-Section Clause Splitting Ablation for >512-Token Omnibus Statutes.

Splits national provisions exceeding 512 estimated tokens (7,453 / 164,640) one clause
level down with prepended parent headers, encodes the sub-clauses with MiniLM-L6-v2,
rebuilds a fast sparse BM25 index over the augmented national corpus, and benchmarks
Unsplit vs. Sub-Clause Indexing on:
  1) Stage 1 Retrieval (Top-8 & Top-50 parent-level hits, Best Rank, MRR) across
     Tier 2 defects (N=7) and Tier 3 landmark cases (N=10).
  2) Stage 2 DeBERTa-v3 P(Contradiction) on >512-token target statutes (unsplit
     head-truncated premise vs. best-matching sub-clause premise).

Outputs:
  output/enhancement_01_subclause_splitting.json
"""

import json
import math
import os
import re
import sys
import time
from collections import Counter, defaultdict
from pathlib import Path

os.environ.setdefault("TORCH_NUM_THREADS", "6")

import numpy as np
import pypdf
import scipy.sparse as sp

if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "src" / "demo"))
import app as demo_app  # noqa: E402

UNIFIED_PATH = REPO_ROOT / "data" / "unified_dual_statutory_provisions.jsonl"
TIER2_PDF_DIR = REPO_ROOT / "ground_truth" / "tier2_synthetic_drafts" / "tier2_draft_ordinances_pdf"
TIER3_CASES_PATH = REPO_ROOT / "ground_truth" / "tier3_sc_cases" / "tier3_jurisprudential_cases.jsonl"
TIER3_PDF_DIR = REPO_ROOT / "src" / "demo" / "sample_cases" / "pdf"
OUT_JSON = REPO_ROOT / "output" / "enhancement_01_subclause_splitting.json"

TIER2_TARGETS = [
    ("DRAFT-ORD-2026-01", 9, ["nat_ra_8485_1998_sec_6", "nat_ra_9482_2007_sec_7"]),
    ("DRAFT-ORD-2026-01", 13, ["nat_ra_7160_1991_sec_458"]),
    ("DRAFT-ORD-2026-02", 8, ["nat_ra_10173_2012_sec_13", "nat_ra_10173_2012_sec_16"]),
    ("DRAFT-ORD-2026-03", 4, ["nat_ra_10121_2010_sec_21", "nat_ra_7160_1991_sec_324"]),
    ("DRAFT-ORD-2026-04", 8, ["nat_ra_7160_1991_sec_133", "nat_ra_7160_1991_sec_192"]),
    ("DRAFT-ORD-2026-05", 4, ["nat_ra_7160_1991_sec_133", "nat_ra_7160_1991_sec_21"]),
    ("DRAFT-ORD-2026-06", 4, ["nat_ra_7160_1991_sec_20", "nat_ra_6657_1988_sec_65", "nat_eo_124_1993_sec_1"]),
]

TIER3_PDF_MAP = {
    "DAVAO-TIER3-01": "01_mosqueda_aerial_spraying_ban.pdf",
    "DAVAO-TIER3-02": "02_evasco_billboard_regulation.pdf",
    "DAVAO-TIER3-03": "03_arc_investors_holding_tax.pdf",
    "DAVAO-TIER3-04": "04_first_meridian_payment_under_protest.pdf",
    "DAVAO-TIER3-05": "05_davao_gsis_property_tax.pdf",
    "DAVAO-TIER3-06": "06_mining_ban_watershed.pdf",
    "DAVAO-TIER3-07": "07_davao_anti_smoking_stricter_standard.pdf",
    "DAVAO-TIER3-08": "08_davao_speed_limits_traffic_code.pdf",
    "SC-PHIL-09": "09_magtajas_casino_preemption.pdf",
    "SC-PHIL-10": "10_city_of_manila_laguio_due_process.pdf",
}

TOKEN_RE = re.compile(r"[a-z0-9]+")


def tokenize_bm25(text: str) -> list:
    return [w for w in TOKEN_RE.findall((text or "").lower()) if len(w) > 2]


def split_omnibus_clauses(raw_txt: str, max_words: int = 320, overlap: int = 40) -> list:
    parts = re.split(
        r"(?=(?:\n\s*\([a-z0-9]{1,3}\)\s+|\n\s*[a-z0-9]{1,3}\.\s+|;\s+(?:and\s+|or\s+)?\([a-z0-9]{1,3}\)\s+))",
        raw_txt or "",
    )
    merged = []
    buf = ""
    for p in parts:
        p = p.strip()
        if not p:
            continue
        if not buf:
            buf = p
        elif len(buf.split()) < 45:
            buf = buf + " " + p
        else:
            merged.append(buf)
            buf = p
    if buf:
        if merged and len(buf.split()) < 35:
            merged[-1] = merged[-1] + " " + buf
        else:
            merged.append(buf)

    final = []
    for m in merged:
        ws = m.split()
        if len(ws) <= max_words:
            final.append(m)
        else:
            i = 0
            while i < len(ws):
                final.append(" ".join(ws[i : i + max_words]))
                if i + max_words >= len(ws):
                    break
                i += max_words - overlap
    return final or [raw_txt.strip()]


def build_csr_bm25(docs_tokens: list, k1: float = 1.5, b: float = 0.75):
    N = len(docs_tokens)
    df = Counter()
    doc_lens = np.empty(N, dtype=np.float32)
    for i, toks in enumerate(docs_tokens):
        doc_lens[i] = len(toks)
        for t in set(toks):
            df[t] += 1
    avgdl = float(np.mean(doc_lens)) if N > 0 else 1.0
    vocab = {t: idx for idx, t in enumerate(df.keys())}
    idf = {t: math.log((N - c + 0.5) / (c + 0.5) + 1.0) for t, c in df.items()}

    rows, cols, vals = [], [], []
    for doc_id, toks in enumerate(docs_tokens):
        dl_norm = k1 * (1.0 - b + b * (float(doc_lens[doc_id]) / avgdl))
        tf_map = Counter(toks)
        for t, tf in tf_map.items():
            tid = vocab[t]
            w = idf[t] * (tf * (k1 + 1.0)) / (tf + dl_norm)
            rows.append(tid)
            cols.append(doc_id)
            vals.append(w)

    csr = sp.csr_matrix(
        (np.array(vals, dtype=np.float32), (np.array(rows, dtype=np.int32), np.array(cols, dtype=np.int32))),
        shape=(len(vocab), N),
        dtype=np.float32,
    )
    return csr, vocab


def score_csr_bm25(csr, vocab: dict, q_tokens: list) -> np.ndarray:
    n_docs = csr.shape[1]
    if not q_tokens:
        return np.zeros(n_docs, dtype=np.float64)
    q_idx, q_val = [], []
    for t, c in Counter(q_tokens).items():
        tid = vocab.get(t)
        if tid is not None:
            q_idx.append(tid)
            q_val.append(float(c))
    if not q_idx:
        return np.zeros(n_docs, dtype=np.float64)
    q_mat = sp.csr_matrix(
        (np.array(q_val, dtype=np.float32), (np.zeros(len(q_idx), dtype=np.int32), np.array(q_idx, dtype=np.int32))),
        shape=(1, csr.shape[0]),
        dtype=np.float32,
    )
    return (q_mat @ csr).toarray().ravel().astype(np.float64)


def main():
    if not demo_app.NEURAL_ENGINE.is_loaded:
        raise RuntimeError("LocalNeuralEngine failed to load!")

    t0_all = time.perf_counter()
    nat_lim = demo_app.NEURAL_ENGINE.national_corpus_limit
    base_emb = demo_app.NEURAL_ENGINE.statutory_embeddings[:nat_lim]

    # 1. Load national provisions and build unsplit vs. sub-clause split corpus
    t0 = time.perf_counter()
    unsplit_pids = []
    unsplit_cits = []
    unsplit_over512 = set()
    records_by_pid = {}

    kept_row_indices = []
    aug_parent_pids = []
    aug_citations = []
    aug_texts = []
    aug_is_subclause = []
    aug_bm25_tokens = []

    sub_texts_to_encode = []
    sub_aug_positions = []
    subclauses_by_pid = defaultdict(list)

    split_count = 0
    sub_count = 0

    with open(UNIFIED_PATH, "r", encoding="utf-8") as f:
        for idx, line in enumerate(f):
            if idx >= nat_lim:
                break
            d = json.loads(line)
            pid = d.get("provision_id")
            cit = f"{d.get('enactment_number') or d.get('enactment_id')} {d.get('section_number') or ''}".strip()
            raw = (d.get("raw_text") or "").strip()
            prep = (d.get("prepended_text") or raw).strip()
            over = (not d.get("fits_512", True)) or ((d.get("est_tokens") or 0) > 512)

            unsplit_pids.append(pid)
            unsplit_cits.append(cit)
            if over:
                unsplit_over512.add(pid)
            if pid:
                records_by_pid[pid] = d

            if not over:
                kept_row_indices.append(idx)
                aug_parent_pids.append(pid)
                aug_citations.append(cit)
                aug_texts.append(raw)
                aug_is_subclause.append(False)
                aug_bm25_tokens.append(tokenize_bm25(prep))
            else:
                split_count += 1
                hdr = f"[{d.get('enactment_number') or d.get('enactment_id')} | {d.get('section_number') or ''} {d.get('section_title') or ''}]".strip()
                clauses = split_omnibus_clauses(raw)
                for cl in clauses:
                    sub_count += 1
                    full_cl = f"{hdr} {cl}".strip()
                    pos = len(aug_parent_pids)
                    aug_parent_pids.append(pid)
                    aug_citations.append(cit)
                    aug_texts.append(cl)
                    aug_is_subclause.append(True)
                    aug_bm25_tokens.append(tokenize_bm25(full_cl))
                    sub_texts_to_encode.append(full_cl)
                    sub_aug_positions.append(pos)
                    subclauses_by_pid[pid].append(cl)

    print(f"[SubClause] Scanned {nat_lim:,} national rows in {time.perf_counter()-t0:.1f}s | >512={split_count:,} -> {sub_count:,} sub-clauses (total aug={len(aug_parent_pids):,}).", flush=True)

    # 2. Encode sub-clauses and assemble augmented embedding matrix
    t_enc = time.perf_counter()
    aug_emb = np.zeros((len(aug_parent_pids), base_emb.shape[1]), dtype=np.float32)
    kept_mask = np.array([not flag for flag in aug_is_subclause], dtype=bool)
    aug_emb[kept_mask] = np.asarray(base_emb[np.array(kept_row_indices, dtype=np.int64)], dtype=np.float32)

    if sub_texts_to_encode:
        sub_vecs = demo_app.NEURAL_ENGINE.embedder.encode(
            sub_texts_to_encode, batch_size=128, normalize_embeddings=True, show_progress_bar=False
        )
        aug_emb[np.array(sub_aug_positions, dtype=np.int64)] = np.asarray(sub_vecs, dtype=np.float32)
    enc_s = round(time.perf_counter() - t_enc, 2)
    print(f"[SubClause] Encoded {len(sub_texts_to_encode):,} sub-clauses in {enc_s}s.", flush=True)

    # 3. Build CSR BM25 over augmented index
    t_bm = time.perf_counter()
    aug_csr, aug_vocab = build_csr_bm25(aug_bm25_tokens)
    bm_s = round(time.perf_counter() - t_bm, 2)
    print(f"[SubClause] Built augmented BM25 CSR ({aug_csr.shape}) in {bm_s}s.", flush=True)

    # Helper to load PDF sections
    pdf_chunk_cache = {}

    def get_section_query(pdf_path: Path, sec_num: int):
        key = str(pdf_path)
        if key not in pdf_chunk_cache:
            raw_pdf = "\n\n".join(pg.extract_text() or "" for pg in pypdf.PdfReader(key).pages).strip()
            doc_t, chs = demo_app.chunk_ordinance_sections(raw_pdf, default_title=pdf_path.name)
            pdf_chunk_cache[key] = (doc_t, {ch["sec_num"]: ch for ch in chs})
        doc_t, cmap = pdf_chunk_cache[key]
        ch = cmap[sec_num]
        s_marker = ch.get("sec_marker") or f"SECTION {sec_num}"
        hdr = f"{s_marker}: {ch['sec_title']}" if ch.get("sec_title") else s_marker
        return f"[{doc_t} | {hdr}] {ch['text']}", f"[{hdr}] {ch['text']}", ch["text"]

    def eval_query_both(query_str: str, target_pids: list):
        tgt_set = set(target_pids)
        # Unsplit Hybrid via NEURAL_ENGINE
        q_emb = demo_app.NEURAL_ENGINE.embedder.encode([query_str], normalize_embeddings=True)[0]
        dense_u = np.dot(base_emb, q_emb)
        clean_q = re.sub(r"[^a-zA-Z0-9\s]", " ", query_str.lower())
        q_toks = [w for w in clean_q.split() if len(w) > 2]
        bm_u = demo_app.NEURAL_ENGINE.score_bm25(q_toks, scope_limit=nat_lim)
        max_bmu = float(np.max(bm_u)) if bm_u is not None else 0.0
        norm_bmu = (bm_u / max_bmu) if max_bmu > 0 else np.zeros(nat_lim, dtype=np.float64)
        sc_u = (0.50 * norm_bmu) + (0.50 * dense_u)
        order_u = np.argsort(-sc_u)

        # Deduplicate unsplit by filtering obsolete colonial like app.py
        u_ranks = {}
        u_top8_cits = []
        rank_u = 0
        for row_i in order_u:
            cit = unsplit_cits[row_i]
            if cit.lower().startswith(("act no.", "act_", "commonwealth act", "commonwealth_act")) or "4354" in cit:
                continue
            rank_u += 1
            if rank_u <= 8:
                u_top8_cits.append(cit)
            pid = unsplit_pids[row_i]
            if pid in tgt_set and pid not in u_ranks:
                u_ranks[pid] = rank_u
            if len(u_ranks) == len(tgt_set) and rank_u >= 50:
                break

        # Sub-Clause Augmented Hybrid (parent-level deduplicated rank!)
        dense_a = np.dot(aug_emb, q_emb)
        bm_a = score_csr_bm25(aug_csr, aug_vocab, tokenize_bm25(query_str))
        max_bma = float(np.max(bm_a))
        norm_bma = (bm_a / max_bma) if max_bma > 0 else bm_a
        sc_a = (0.50 * norm_bma) + (0.50 * dense_a)
        order_a = np.argsort(-sc_a)

        a_ranks = {}
        a_best_sub_idx = {}
        seen_parents = set()
        a_top8_cits = []
        rank_a = 0
        for row_i in order_a:
            cit = aug_citations[row_i]
            if cit.lower().startswith(("act no.", "act_", "commonwealth act", "commonwealth_act")) or "4354" in cit:
                continue
            pid = aug_parent_pids[row_i]
            if pid in seen_parents:
                continue
            seen_parents.add(pid)
            rank_a += 1
            if rank_a <= 8:
                a_top8_cits.append(cit)
            if pid in tgt_set and pid not in a_ranks:
                a_ranks[pid] = rank_a
                a_best_sub_idx[pid] = int(row_i)
            if len(a_ranks) == len(tgt_set) and rank_a >= 50:
                break

        u_best = min(u_ranks.values()) if u_ranks else None
        a_best = min(a_ranks.values()) if a_ranks else None
        return {
            "unsplit_ranks": u_ranks,
            "subclause_ranks": a_ranks,
            "unsplit_best_rank": u_best,
            "subclause_best_rank": a_best,
            "unsplit_hit8": (u_best is not None and u_best <= 8),
            "subclause_hit8": (a_best is not None and a_best <= 8),
            "unsplit_hit50": (u_best is not None and u_best <= 50),
            "subclause_hit50": (a_best is not None and a_best <= 50),
            "subclause_best_aug_idx": a_best_sub_idx,
        }

    # 4. Evaluate Tier 2 & Tier 3 Stage 1 Retrieval + Stage 2 on >512-token target PIDs
    stage1_rows = []
    stage2_over512_rows = []

    for doc_id, sec_num, pids in TIER2_TARGETS:
        q_str, hyp, raw_sec = get_section_query(TIER2_PDF_DIR / f"{doc_id}.pdf", sec_num)
        res = eval_query_both(q_str, pids)
        has_over512 = any(p in unsplit_over512 for p in pids)
        stage1_rows.append({
            "suite": "Tier2",
            "case_id": f"{doc_id} Sec.{sec_num}",
            "target_pids": pids,
            "has_over512_target": has_over512,
            "unsplit_best_rank": res["unsplit_best_rank"],
            "subclause_best_rank": res["subclause_best_rank"],
            "unsplit_hit8": res["unsplit_hit8"],
            "subclause_hit8": res["subclause_hit8"],
            "unsplit_hit50": res["unsplit_hit50"],
            "subclause_hit50": res["subclause_hit50"],
        })
        for pid in pids:
            if pid in unsplit_over512:
                rec = records_by_pid[pid]
                cit = f"{rec.get('enactment_number')} {rec.get('section_number') or ''}".strip()
                raw_parent = (rec.get("raw_text") or "").lstrip("- \r\n").strip()
                p_unsplit = demo_app.NEURAL_ENGINE.evaluate_cross_encoder_batch([(f"[{cit}] {raw_parent}", hyp)])[0]["p_contradiction"]
                clauses = subclauses_by_pid[pid]
                cl_res = demo_app.NEURAL_ENGINE.evaluate_cross_encoder_batch([(f"[{cit}] {cl}", hyp) for cl in clauses])
                best_cl_p = max(r["p_contradiction"] for r in cl_res)
                top1_idx = res["subclause_best_aug_idx"].get(pid)
                top1_p = demo_app.NEURAL_ENGINE.evaluate_cross_encoder_batch([(f"[{cit}] {aug_texts[top1_idx]}", hyp)])[0]["p_contradiction"] if top1_idx is not None else None
                stage2_over512_rows.append({
                    "case_id": f"{doc_id} Sec.{sec_num}",
                    "pid": pid,
                    "citation": cit,
                    "est_tokens": rec.get("est_tokens"),
                    "num_subclauses": len(clauses),
                    "unsplit_rank": res["unsplit_ranks"].get(pid),
                    "subclause_rank": res["subclause_ranks"].get(pid),
                    "p_contra_unsplit": round(p_unsplit * 100, 2),
                    "p_contra_top1_subclause": round(top1_p * 100, 2) if top1_p is not None else None,
                    "p_contra_oracle_best_subclause": round(best_cl_p * 100, 2),
                })

    t3_cases = [json.loads(ln) for ln in open(TIER3_CASES_PATH, encoding="utf-8") if ln.strip()]
    for c in t3_cases:
        cid = c["case_id"]
        pids = c.get("target_provision_ids", [])
        if not pids:
            continue
        q_str, hyp, raw_sec = get_section_query(TIER3_PDF_DIR / TIER3_PDF_MAP[cid], int(c["challenged_sec_num"]))
        res = eval_query_both(q_str, pids)
        has_over512 = any(p in unsplit_over512 for p in pids)
        stage1_rows.append({
            "suite": "Tier3",
            "case_id": f"{cid} Sec.{c['challenged_sec_num']}",
            "gold_label": c.get("gold_nli_label"),
            "target_pids": pids,
            "has_over512_target": has_over512,
            "unsplit_best_rank": res["unsplit_best_rank"],
            "subclause_best_rank": res["subclause_best_rank"],
            "unsplit_hit8": res["unsplit_hit8"],
            "subclause_hit8": res["subclause_hit8"],
            "unsplit_hit50": res["unsplit_hit50"],
            "subclause_hit50": res["subclause_hit50"],
        })
        for pid in pids:
            if pid in unsplit_over512:
                rec = records_by_pid[pid]
                cit = f"{rec.get('enactment_number')} {rec.get('section_number') or ''}".strip()
                raw_parent = (rec.get("raw_text") or "").lstrip("- \r\n").strip()
                p_unsplit = demo_app.NEURAL_ENGINE.evaluate_cross_encoder_batch([(f"[{cit}] {raw_parent}", hyp)])[0]["p_contradiction"]
                clauses = subclauses_by_pid[pid]
                cl_res = demo_app.NEURAL_ENGINE.evaluate_cross_encoder_batch([(f"[{cit}] {cl}", hyp) for cl in clauses])
                best_cl_p = max(r["p_contradiction"] for r in cl_res)
                top1_idx = res["subclause_best_aug_idx"].get(pid)
                top1_p = demo_app.NEURAL_ENGINE.evaluate_cross_encoder_batch([(f"[{cit}] {aug_texts[top1_idx]}", hyp)])[0]["p_contradiction"] if top1_idx is not None else None
                stage2_over512_rows.append({
                    "case_id": f"{cid} ({c.get('gold_nli_label')})",
                    "pid": pid,
                    "citation": cit,
                    "est_tokens": rec.get("est_tokens"),
                    "num_subclauses": len(clauses),
                    "unsplit_rank": res["unsplit_ranks"].get(pid),
                    "subclause_rank": res["subclause_ranks"].get(pid),
                    "p_contra_unsplit": round(p_unsplit * 100, 2),
                    "p_contra_top1_subclause": round(top1_p * 100, 2) if top1_p is not None else None,
                    "p_contra_oracle_best_subclause": round(best_cl_p * 100, 2),
                })

    def summarize_s1(rows):
        n = len(rows)
        u8 = sum(1 for r in rows if r["unsplit_hit8"])
        a8 = sum(1 for r in rows if r["subclause_hit8"])
        u50 = sum(1 for r in rows if r["unsplit_hit50"])
        a50 = sum(1 for r in rows if r["subclause_hit50"])
        mrr_u = sum((1.0 / r["unsplit_best_rank"]) if r["unsplit_best_rank"] else 0.0 for r in rows) / max(1, n)
        mrr_a = sum((1.0 / r["subclause_best_rank"]) if r["subclause_best_rank"] else 0.0 for r in rows) / max(1, n)
        return {
            "queries": n,
            "unsplit_hit8": u8, "subclause_hit8": a8,
            "unsplit_hit50": u50, "subclause_hit50": a50,
            "unsplit_mrr": round(mrr_u, 4), "subclause_mrr": round(mrr_a, 4),
        }

    summary = {
        "national_provisions_total": nat_lim,
        "over_512_token_provisions": split_count,
        "over_512_pct": round(split_count / nat_lim * 100, 2),
        "generated_subclauses": sub_count,
        "augmented_national_index_size": len(aug_parent_pids),
        "subclause_encode_s": enc_s,
        "bm25_rebuild_s": bm_s,
        "all_17_queries": summarize_s1(stage1_rows),
        "tier2_7_queries": summarize_s1([r for r in stage1_rows if r["suite"] == "Tier2"]),
        "tier3_10_queries": summarize_s1([r for r in stage1_rows if r["suite"] == "Tier3"]),
        "over_512_queries_only": summarize_s1([r for r in stage1_rows if r["has_over512_target"]]),
        "total_elapsed_s": round(time.perf_counter() - t0_all, 2),
    }

    OUT_JSON.write_text(
        json.dumps({"summary": summary, "stage1_comparison": stage1_rows, "stage2_over512_comparison": stage2_over512_rows}, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )
    print(f"\n[OK] Saved Enhancement 1 -> {OUT_JSON}")
    print("SUMMARY:", json.dumps(summary, indent=2))
    print("\n>512 Stage 2 comparison:")
    for row in stage2_over512_rows:
        print(" ", row)


if __name__ == "__main__":
    main()
