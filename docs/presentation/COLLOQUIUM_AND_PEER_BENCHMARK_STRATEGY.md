# Peer Defense Audit, Manuscript Improvement Roadmap & 2027 Research Colloquium Strategy

**Date:** 2026-11-27  
**Authors:** Ralph Paolo Dulce ("Ralph") & Yahyah Odin ("Yah")  
**Audited Corpora:**
1. **2027 CS & DS Defense Cohort:** 29 thesis PDFs (`23 CS`, `6 DS`) in [cs-ds_defense_papers](file:///c:/Users/SHRIMP/Documents/thesis-repo/docs/local_only/cs-ds_defense_papers)
2. **2026 CS Cluster Research Colloquium Archive:** 40 files (`38` fourth-year entries: `18` oral decks + `20` digital posters, plus `Winners.xlsx` and official program) from `CS Cluster Research Colloquium 2026` (Feb 11, 2026, pre-event of IT Week Mar 2–6, 2026)

**Purpose:** Translate empirical patterns from both cohorts into (a) concrete manuscript refinements before the January 2027 final submission and (b) a data-backed presentation and demo blueprint to compete for **Best Research Project** and **Best Oral** at the 2027 CS Cluster Research Colloquium.

---

## 1. 2027 CS & DS Defense Cohort Audit (All 29 Papers)

### 1.1 Reconstructed Schedule & Composition
- **Cohort Mix:** `29` LaTeX-typeset manuscripts (`28` direct `pdfTeX`/`xdvipdfmx` compiles; `1` LaTeX PDF merged via iLovePDF: `Basong_Solano_Soriano_DS.pdf`), split into `23 CS` and `6 DS`.
- **Order Reconstruction:** Sorted by download `LastWriteTime`, incorporating two schedule adjustments: `Cabrera_Engalla_Yamota_CS.pdf` placed between `Adan_Bacudo_Ledesma_CS.pdf` (#15) and `Cortez_Delibo_Diaz_CS.pdf` (#17) at **#16**; `Andao_Obeso_Ravina_CS .pdf` placed immediately before `Angcos_Erojo_Obregon_CS.pdf` (#21) at **#20**.
- **Two Schedule Waves:**
  - **Wave 1 — Advance Presenters (`#01` to `#09`, `n = 9`):** `Dulce & Odin` (#01) through `Buenviaje et al.` (#09).
  - **Wave 2 — Finals Defense Week (`#10` to `#29`, `n = 20`):** `Ang et al.` (#10) through `Lumanog` (#29).

### 1.2 Correlation With Ma'am Grace's Defense Schedule Order

*(Rank `1` = earliest presenter, `29` = latest presenter; negative `rho` / `tau` means higher scores or larger volumes correspond to an **earlier** defense date.)*

| Metric / Dimension | Spearman `rho` (`p`) | Kendall `tau` (`p`) | Wave 1 (`n=9`) | Wave 2 (`n=20`) | MWU `p` (W1 vs W2) |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **Total Holistic Rubric Score (/100)** | **`-0.395` (`0.0340`)** | **`-0.278` (`0.0368`)** | Mean `85.2`, Med `89.0` (IQR `82.0-93.0`) | Mean `76.2`, Med `80.5` (IQR `72.8-82.0`) | **`0.0140`** (`U=142.5`) |
| 1. Data & Local Impact (/20) | **`-0.602` (`0.0005`)** | — | Mean `17.3` | Mean `14.8` | **`0.0015`** |
| 5. Polish & Completeness (/20) | **`-0.399` (`0.0322`)** | — | Mean `16.9` | Mean `14.2` | **`0.0053`** |
| 2. Technical & Modeling Depth (/20) | `-0.334` (`0.0769`) | — | Mean `16.7` | Mean `15.4` | `0.1709` |
| 3. Evaluation & Stat Rigor (/20) | `-0.190` (`0.3229`) | — | Mean `16.7` | Mean `15.6` | `0.2159` |
| 4. Epistemic Honesty (/20) | `-0.096` (`0.6186`) | — | Mean `17.7` | Mean `16.2` | `0.1593` |
| **Total Pages** | **`-0.424` (`0.0218`)** | **`-0.294` (`0.0255`)** | Med `122.0` | Med `78.5` | **`0.0067`** |
| **Body Pages (Ch. 1–5)** | **`-0.400` (`0.0315`)** | **`-0.284` (`0.0309`)** | Med `107.0` | Med `64.5` | **`0.0102`** |
| **Body Words (Ch. 1–5)** | `-0.348` (`0.0641`) | `-0.232` (`0.0810`) | Med `41,014` | Med `24,268` | **`0.0222`** |
| **Has Appendices (0/1)** | **`-0.416` (`0.0247`)** | **`-0.346` (`0.0276`)** | `5 / 9` (`55.6%`) | `4 / 20` (`20.0%`) | **`0.0176`** |
| **Body Tables** | `-0.192` (`0.3175`) | `-0.124` (`0.3476`) | Med `36.0` | Med `17.5` | **`0.0299`** |

**Key Structural Takeaways:**
- Sensitivity checks excluding `#01` (`n=28`: `rho = -0.333, p = 0.0833`) and excluding `#01` + `#29` (`n=27`: `rho = -0.256, p = 0.1977`) show that Ma'am Grace's schedule separation is strongest at the **Wave 1 vs. Wave 2 boundary** and driven primarily by **grounded datasets/deployments (`rho = -0.602`)** and **manuscript completeness (`rho = -0.399`)**, while several late-finishing Wave 2 groups (`Hisu-an et al.`, `Cortez et al.`, `Cortes & Senajon`, `Micabalo et al.`) still achieved high empirical rigor.
- **CS vs. DS:** CS (`n = 23`, mean `79.6`, med `82.0`) vs. DS (`n = 6`, mean `76.7`, med `80.0`), MWU `p = 0.6272` (no systematic program gap).

### 1.3 Confirmed Ground-Truth Outcomes (Ma'am Grace & Panel Verdicts)
- **Ma'am Grace's "Publishable" Classification (Mock Defense Assessment):**
  1. **`Dulce & Odin` (#01, CS):** Authentic 27,357-enactment statutory corpus + real Supreme Court landmark PDFs.
  2. **`Basong, Solano, Soriano` (#07, DS):** 8.5 years of official PSA records + DFTC within-month ground truth + airtight 90-week walk-forward & Diebold-Mariano econometrics.
  3. **`Andao, Obeso, Ravina` (#20, CS):** Clean, humble, zero-dataset-vulnerability NS-3 factorial simulation (`450` runs, Shapiro-Wilk + 3-way ANOVA + Tukey `p < 0.001`).
  - **Near-Miss Mentioned by Ma'am Grace:** **`Buenviaje, Ibanez, Ramirez` (#09, CS)** — real 1-month 5-node IoT deployment exposing 8-in-1 soil NPK fabrication, just shy due to sample scale (5 nodes, 1 site, no lab soil ground truth).
  - **Core Bottleneck Ma'am Grace Cited for Everyone Else — `"Because of the Dataset"`:** Small clinical/speaker Ns (`Aventura` 14 patients, `Bernados` 6 speakers), 100% LLM-generated/synthetic narratives (`Hisu-an` 9,798 synthetic complaints, `Adan` 500 synthetic households, `Angcos` 150 synthetic cases), public audio proxies (`Cortez` public val/test vs. field mic), or AI-labeled + synthetic Bisaya (`Cortes & Senajon`).
- **Known Defense Results:**
  - **Wave 1 (`#01–#09`):** ~100% pass rate — mostly **Minor Revisions**, with one group receiving **Major Revisions** specifically because their manuscript was "unreadable" (consistent with formatting/density anomalies like `#06 Cañada` or dense `#08 Bernados`).
  - **Wave 2 (`#10–#29`):** Confirmed **Major Revisions** for **`Ang et al.` (#10)** (weak 10-query benchmark) and **`Gabucan et al.` (#11)** (despite a strong `82/100` paper, panelists in that block insisted on adding out-of-scope features).

### 1.4 Complete 29-Paper Quality Ranking & Peer Lessons

| Q# | Def# | Wave\|Prog | Authors | Score | Tier | Key Takeaway / Lesson for Us |
| :---: | :---: | :---: | :--- | :---: | :---: | :--- |
| **1** | #07 | W1\|DS | Basong, Solano, Soriano | **94** | S | Tight, single-focus problem + official data + frozen walk-forward + fearless negative finding (GA/gate didn't beat SARIMAX) + Git release tag `v1.3-thesis-results`. |
| **2.5** | #01 | W1\|CS | Dulce & Odin | **93** | S | Unmatched engineering & statistical depth (207 body pp, 246 refs, 8 stat families); main watchout is sheer length/readability and `2/7` vs. `7/7` Stage 1 bottleneck framing. |
| **2.5** | #09 | W1\|CS | Buenviaje, Ibanez, Ramirez | **93** | S | Genuine 1-mo Davao 5-node CPS + empirically debunked commercial 8-in-1 probe claims + 184 refs. |
| **4** | #08 | W1\|CS | Bernados, Esfandiary, Judaya | **90** | S | 20/20 self-critique (even caught own Phase-2 catch-trial flaw); cautionary tale on wall-of-text density (53k words, only 7 figs / 1 embedded image). |
| **5** | #05 | W1\|CS | Ancog, Argoncillo, Braulio | **89** | S | 1,500 inspector-labeled local images + live Raspberry Pi 5 (`0.24s/scan`) + 36/38 unseen on-site validation + honest 2730px bottleneck diagnosis. |
| **6.5** | #04 | W1\|CS | Aventura, Baculio, Tesoro | **87** | A+ | Real hospital FDAR notes + quantized mobile CRNN-CTC/DistilBioBERT (`81.3 MB`) + candid HTR->CNER cascade error analysis. |
| **6.5** | #28 | W2\|CS | Hisu-an, Perez, Serra | **87** | A+ | Biggest Wave 2 sleeper (`+21.5` gap): 5-seed CPT, Holm OOD tests, gold-standard provenance disclosure (87–90% act overlap, 108 noisy labels), limited by synthetic complaints. |
| **8** | #17 | W2\|CS | Cortez, Delibo, Diaz | **85** | A+ | Deep ESP32-S3 TESPAR + 8 KB Q-CNN + FedAvg with brutal honesty (missed 0.90 target, lost to FFT); hurt by **missing Abstract**. |
| **9** | #13 | W2\|CS | Civiles, Portillo, Rabanes | **84** | A | Davao Citizens' Charter Bislish RAG + simplex grid + double-blind LGU expert audit (`+27.6 pp` top-1); light 23 refs. |
| **10** | #22 | W2\|CS | Cortes & Senajon | **83** | A | 9 stat families + grouped 5-fold CV proving tuned TF-IDF+LR matched XLM-R (`p = 0.727`) `800x` faster. |
| **12.5** | #02 | W1\|DS | Faberes, Mamac, Sulit | **82** | A | 19,586 Google Maps reviews across 400 Davao shops + active learning (`kappa 0.743`) + strict `29.97%` synthetic cap. |
| **12.5** | #11 | W2\|CS | Gabucan, Macoto, Romualdez | **82** | A | *Project Salba* 3D Dijkstra + CVRP flood dispatch on 9,241-node Davao graph; 4 broken `Table ??` refs + Major Revision from scope-creep panel. |
| **12.5** | #12 | W2\|CS | Gerona, Labor, Misa | **82** | A | 2-stage MILP (43 eqs) across all 182 Davao barangays + 7 calamity scenarios + equity trade-off analysis. |
| **12.5** | #24 | W2\|CS | Micabalo, Odi, Yuson | **82** | A | CodeBERT + behavioral EPKT on 63 OOP students + nested CV + 10 ablations (LR beat EPKT on Brier); **missing Abstract**. |
| **16** | #14 | W2\|CS | Cuba, Embuscado, Futalan | **81** | A- | Multi-task XLM-R (`0.9347` Macro-F1) + K-Means++ consensus (`63%` latency cut), 76 refs; Abstract omits metrics. |
| **16** | #25 | W2\|DS | Barsomo, Dayot, Mariano | **81** | A- | Clean Region XI longitudinal SoVI (2020–2024), 85 refs, 34p Ch. 4; small provincial `N = 30`. |
| **16** | #27 | W2\|CS | Amparo, Cudal, Liu | **81** | A- | 9,087 tasks from 165 real AdDU OJT reports + 200-task confirmatory test; oddly thin **16 refs**. |
| **18** | #15 | W2\|CS | Adan, Bacudo, Ledesma | **80** | A- | *LigtasLink* offline QR + Merkle + Ed25519 + Solidity `O(1)` anchoring (`1,000/1,000` tamper detection); crisp 1-to-1 `L1–L10` limitations-to-recommendations structure; emulator-only. |
| **19** | #23 | W2\|DS | Alcantara, Dampal, Duetes | **79** | B+/A- | AdDU DS guardrailed RAG (frozen SmolLM2+Nomic) with blinded consensus + instructor check; honest false-refusal critique. |
| **20.5** | #18 | W2\|CS | Flores, Regalado, Tan | **76** | B+ | 120 real ROEST coffee roasts + PSO DSS with Wilcoxon null result (`LSTM-MLP` vs `GRU-MLP`); small 12-roast test. |
| **20.5** | #21 | W2\|CS | Angcos, Erojo, Obregon | **76** | B+ | Controlled prompt-LLM vs. 92-rule engine on multilingual ESI triage (null accuracy gain); 150 synthetic cases, 7p Ch. 4. |
| **22** | #03 | W1\|DS | Corpuz, Lamsin, Nuril | **75** | B+ | 2,118 Davao ordinances + Legal-BERT BERTopic + *Davao Ordinance Observatory* + legal-expert review; 0 formal stat tests, 23 refs. |
| **23** | #10 | W2\|CS | Ang, Maligad, Sabado | **73** | B | DC Bus RAPTOR vs. CSA in MoTrIS; only 10 queries & no commuter validation -> Major Revisions. |
| **24** | #19 | W2\|CS | Adona, Dagondon, Pastores | **72** | B | *LokalHealth* SQLCipher AES-256 on 16,020 Davao dengue records; lightweight modeling (Naive Persistence) + `1` `XXXXX` marker. |
| **25** | #26 | W2\|CS | Bulatao, Calong, Ibay | **70** | B- | Multimodal Davao flood fusion (XLM-R + Claude Opus 5.5 + Qdrant); tiny `N` (100 posts / 30 queries), 0 stat tests. |
| **26.5** | #06 | W1\|CS | Cañada, Roque, Siega | **64** | C+ | *SariSmart* receipt parser; short 31p body, untitled Abstract, `34.15%` max F1. |
| **26.5** | #20 | W2\|CS | Andao, Obeso, Ravina | **64** | C+ | NS-3 MANET simulation (450 runs, 3-way ANOVA + Tukey); clean design earned Ma'am Grace's "Publishable" nod despite missing Abstract & 2p Ch. 5. |
| **28** | #16 | W2\|CS | Cabrera, Engalla, Yamota | **57** | C | Handicraft Flutter + Edge CV; shortest body (29p / 8.3k words), proposal-tense Abstract, 3 figs. |
| **29** | #29 | W2\|DS | Lumanog | **49** | D | YOLOv8n+CBAM; 0 figs, 0 stat tests, `3` `[INSERT ... VALUE]` Abstract placeholders, raw ChatGPT `WritingBlock` pasted instead of Ch. 5. |

---

## 2. 2026 CS Cluster Research Colloquium Forensic Audit (All 38 Entries / 40 Files)

### 2.1 Event Format & Judging Structure
- **Schedule (`Feb 11, 2026`, Pre-Event of IT Week `Mar 2–6, 2026`):**
  - `3:00 – 3:50 PM`: Parallel Oral Sessions across 5 breakout rooms (**50 minutes total for 3–4 groups** = ~10–12 minutes per team including Q&A).
  - `3:50 – 4:20 PM`: Digital Poster Viewing (`20` posters on TV Boards A–D; 30-minute snack/networking break).
  - `4:20 – 6:00 PM`: Plenary Session in Finster Auditorium with **DOST**, **DICT**, **Brgy. Tibungco**, **Talikala Inc.**, **Davao PNP (DCPO, PROXI-R7)**, **DepEd Regional Planning Office**, and **SLP/SAS/SEA**, plus Student Awards and Project Partner Awards.
- **Award Structure:**
  - `Best Oral`: 1 winner per breakout room (`5` rooms = `5` winners).
  - `Best Research Project` (`Best Thesis/Capstone Project`): 1 overall cluster-wide winner (in 2026, Room `F709` produced *both* `Best Research Project` (`Pimentel et al.`) and `Best Oral F709` (`Tabudlong & Gallego`)).
  - `Best Poster`: 1 winner across all 20 TV-board posters (`Pastrano & Puga`).
  - **Plenary SLP Spotlights:** `Aguelo et al.` (Brgy. Tibungco) and `Juarbal et al.` (Talikala Inc.) received dedicated Plenary AVPs because their external community partners attended.

### 2.2 Room-by-Room Oral Deck Audit (6 Winners vs. 12 Non-Winners)

| Room (Moderator) | Outcome | Authors | Slides | Total Words | Words / Slide | Key Differentiator |
| :--- | :--- | :--- | :---: | :---: | :---: | :--- |
| **F707** (Novie Joy Pelobello, MS) | **Best Oral** | **Cameguing, Eclarinal, Saligan** | 15 | 559 | `37.3` | 6,000 Davao fish market imgs, RGB+HSV MobileNetV3 (`90.66%` 5-fold), 7 visual/output slides, live BFAR Region XI prices. |
| F707 | Runner-up | Co, Regencia, Saldaña | 11 | 378 | `34.4` | Honest poor goat-weight regression (`R^2 = 0.2445`, `5.57 kg` MAE) — non-competitive for showcase award. |
| F707 | Runner-up | Orate, Bolivar | 12 | 601 | `50.1` | Davao cacao marketplace; higher slide density (`50.1 w/sl`) without Cameguing's clear accuracy/app punch. |
| **F708** (Genesis Gonzales, PhD) | **Best Oral** | **Canacan, Dumandan, Kogachi** | 12 | 382 | `31.8` | Sharp national hook (`1.23` phones/Filipino + EPR Act 2022), 3-role app walkthrough, SUS + Economic Benefits Scale. |
| F708 | Runner-up | Aguado, Du, Haw | 26 | 1,401 | `53.9` | **Classic "Model-Dump" Trap:** raw AdamW/LLRD/R-Drop hyperparameters, `n=1` chatbot SUS tester, leftover `"Thesis Writing 2"` on S26. |
| F708 | Runner-up | Juarbal, Millondaga, Modin | 12 | 372 | `31.0` | AWS serverless sprint optimization for Talikala Inc. (got Plenary AVP2 partner spotlight). |
| **F709** (Jerry Canale, MS) | **Best Research** | **Pimentel, Quianzon, Veneracion** | 14 | 658 | `47.0` | **Top Cluster Award:** AES-256-GCM + RSA-2048 + SHA-256 + IPFS + Hive Blockchain, **NIST test vector validation**, `RA 10173` hook, clean mobile + doctor dashboard UI. |
| **F709** | **Best Oral** | **Tabudlong, Gallego** | 16 | 492 | `30.8` | Davao PNP crime logs + DBSCAN (`eps=260m`) + NeuralProphet/XGBoost + `<15%` Chicago cross-city non-inferiority test. |
| F709 | Runner-up | Buma-at, Oribias, Robinos | 16 | 478 | `29.9` | Standard barangay complaint portal (`192 MB` bloated slide deck). |
| F709 | Runner-up | Gempesaw, Misuarez | 9 | 565 | `62.8` | Disaster XLM-R+RAG chatbot (`62.8 w/sl` text-heavy slides). |
| **F711** (Adrian Ablazo, MS) | **Best Oral** | **Agreda, Alburo, Filipinas** | 17 | 430 | `25.3` | **Two-speed deck:** only `9` main slides (`S09` = `Thank You.`) + `8` Q&A slides after; `DeBERTa-v3` (`82.7%`) beat Qwen/Llama (`~57–58%`) inside AVW-Space (`M ~ 4.54`). |
| F711 | Runner-up | Advincula, Jimenez, Prado | 22 | 730 | `33.2` | Filipino driver LLaMA+RAG chatbot; 22 slides too long for 10-min slot. |
| F711 | Runner-up | Aliño, Vales, Megriño | 16 | 0 (raster) | — | Llama 3.1 + XGBoost resume screening; rasterized image slides. |
| F711 | Runner-up | Gil, Ofamin, Ursal | 10 | 355 | `35.5` | Standard RBAC barangay web system (crowded domain). |
| **F712** (Grace Tacadao, MS) | **Best Oral** | **Jala, Labor, Nellas** | 12 | **202** | **`16.8`** | *Cracktimus* EfficientViT on AdDU buildings + mobile PDF masking + **tested vs. licensed structural engineers (`4/13` exact, `4/13` close)**. |
| F712 | Runner-up | Dable, Delfin, Matila | 41 | 3,051 | `74.4` | **Worst Overload + Negative Ablation:** 41 slides, 2 full reference slides (`S40–S41`), CNN-only beat CNN-LSTM+Attention, aux features hurt `R^2`. |
| F712 | Runner-up | Digamon, Fabul, Manon-og | 15 | 1,078 | `71.9` | Davao SUMO traffic DRL (`+14%` throughput); dense `71.9 w/sl` text blocks. |
| F712 | Runner-up | Lo, Mejorada, Sarillo | 12 | 541 | `45.1` | *PowerCast* Davao public school electricity forecasting; struggled vs. UNICON benchmark. |

**Aggregate Oral Metric:**
- **6 Oral Winners:** Median **`14.5` slides** (`12–17`), **`461` words** (`202–658`), **`31.3` words/slide** (`16.8–47.0`).
- **11 Text-Extractable Non-Winners:** Median `13.5` slides (`9–41`), `565` words (`355–3,051`), **`45.1` words/slide** (`29.9–74.4`) — Mann-Whitney `p = 0.0616` on words/slide. **Zero decks above 17 slides, 660 words, or 47 words/slide won.**

### 2.3 Digital Poster Audit (`20` Posters on TV Boards A–D)
- **Format Reality:** `18 of 20` digital posters were `16:9` widescreen TV slides (`1920x1080` / `1440x810` / `2880x1620`), viewed during a 30-minute snack break.
- **Why `Pastrano & Puga` (*BISY*, TV D) Won Best Poster:** Visual inspection of `Poster_TVBoard_Pastrano&Puga_BISY.png` confirms it won **purely on 10-foot scannability** — 3 warm color-blocked columns, short bullets, clean icon operational diagram, and an unmistakable Barangay Certificate output mockup — beating metric-heavy posters (`Bataga` ScanTeneo, `Dicipulo` 401 words, `Cruz` 398 words, `Idpan` 392 words, `Ampon` legal RAG) despite having two title typos (`"Baranggay"`, `"Web Suport"`), zero metrics, and `"Dummy Dummy"` screenshots.

### 2.4 2027 Colloquium Contender Tiers (From Our 29-Paper Cohort)
- **Tier 1 Direct Rivals (`Best Research Project` / `Best Oral`):**
  1. **`Ancog, Argoncillo, Braulio` (#05, CS):** `#1` rival — 1,500 inspector-labeled local Cardava images, live Raspberry Pi 5 (`0.24s/scan`), `36/38` unseen on-site grading, Vue 3 dashboard, packing-house usability (mirrors `Cameguing` + `Jala`).
  2. **`Aventura, Baculio, Tesoro` (#04, CS):** *AndaTrace* offline mobile hospital FDAR app — mirrors `Pimentel` (healthcare + privacy/offline mobile engineering + real hospital partner).
  3. **`Buenviaje, Ibanez, Ramirez` (#09, CS):** Davao 5-node IoT soil CPS — real 1-month deployment + punchy hook exposing 8-in-1 NPK probe fabrication + Ma'am Grace as adviser.
  4. **`Civiles, Portillo, Rabanes` (#13, CS):** Davao Citizens' Charter Bislish RAG — direct LGU/eBOSS partner + double-blind LGU expert audit (must overcome Trap 3 "just another RAG chatbot").
- **Strong Dark Horses (`Best Oral` / `Best Poster`):** `Bernados et al.` (#08, *VocalTwin* live audio demo), `Corpuz et al.` (#03, *Davao Ordinance Observatory* + legal experts), `Faberes et al.` (#02, 19.6k Davao reviews), `Gerona et al.` (#12, 182-barangay MILP), `Cuba et al.` (#14, flood multi-task NLP), `Adan et al.` (#15, *LigtasLink* crypto/QR stack, weakened by emulator-only eval).
- **Academically Strong Papers Less Threatening at Showcase (2026 Trap 2 — Null/Negative Results or No Live Product):** `Basong et al.` (#07), `Hisu-an et al.` (#28), `Cortez et al.` (#17), `Cortes & Senajon` (#22), `Micabalo et al.` (#24).

---

## 3. Strategy for Improving Our Own Paper (Lessons From Peer Papers & Audits)

1. **Explicit Stage 1 Open-Corpus Failure-Mode Breakdown (Lessons from `Basong #07`, `Hisu-an #28`, `Ancog #05`):**
   - Add a crisp, itemized breakdown in Ch. 4 (§4.2 / §4.5.2) explaining *exactly which* 5 of the 7 Tier 2 planted conflicts slipped past RRF top-50 open-corpus retrieval (`65.14%` Recall@50; `2/7` open-corpus vs. `7/7` oracle) — separating vocabulary mismatch, `>512`-token omnibus truncation, and `RA 7160` hub crowding — and tie directly to 1-hop KG candidate expansion / proposed `V7` hub-degree dampening.
2. **Bulletproof Authentic-vs-Synthetic Provenance Table (Ma'am Grace's `"Because of the Dataset"` Filter + `Hisu-an #28`):**
   - Always pair `350` multi-panel pairs with **`198` unique instances across `22` premises from `17` Republic Acts** so no reviewer misreads `350` as inflated.
   - Add a compact 1-glance provenance table across Tiers 1, 2, and 3 making unmistakably clear that **Tier 3 is 100% authentic unedited Supreme Court & Davao ordinance PDFs**, **Stage 1 covers 27,248 real statutes**, and only Tier 2's 6 planted draft sections are controlled stress-tests.
3. **Close the Practitioner & Usability Loop (Lessons from `Ancog #05`, `Civiles #13`, `Corpuz #03`, and 2026 Winners `Jala`/`Canacan`/`Agreda`):**
   - Execute either the pending Sangguniang Panlungsod 15-researcher returns or the `Option C` external legal-practitioner validation pivot (`docs/annotation/external_validation_pivot_proposal.md`), capturing Fleiss' `kappa` + a compact SUS/TAM sample (`n = 5–15`) so Ch. 4 §4.5.5 transitions from a post-deployment roadmap to empirical practitioner evidence.
4. **Verify Model-Version Strings, 1-to-1 Limitations Mapping, & Final Git Tag (`Basong #07`, `Adan #15`):**
   - Audit all four occurrences of **`"Gemini Flash 3.8"`** (`ai_disclosure.tex` L11 & L29, `conclusions.tex` L50, `results_and_discussion.tex` L855 & L945) against actual API/experiment logs before final printing so no panelist flags an unverified model version string.
   - Verify clean 1-to-1 correspondence between Ch. 5 Limitations and Technical Extensions (mirroring `Adan`'s `L1–L10` discipline) and pin a reproducible Git tag upon final submission (mirroring `Basong`'s `v1.3-thesis-results`).
5. **Executive Readability for Skimming Panelists & Dean (`Bernados #08` Wall-of-Text Caution + Week 1 "Unreadable Paper" Lesson):**
   - Add or verify a crisp 1-page **RQ-to-Empirical-Evidence Summary Table** at the start of Ch. 4 or Ch. 5 so a skimming reader or Cluster Dean can verify every objective, dataset size, primary metric, statistical test, and hardware footprint in under 2 minutes without hunting through 420+ pages.
6. **Post-January Publication Slicing Plan (`Basong #07` & `Obeso #20` Lesson):**
   - When preparing a journal/conference paper after January final submission, **do not cram all 400 pages into one manuscript**. Slice *one* razor-sharp, dataset-defensible paper (e.g., Hybrid + KG Statutory Retrieval & DeBERTa-v3 Preemption NLI evaluated on authentic Philippine/Davao ordinances + Tier 3 Supreme Court landmarks) for IEEE Access / LegalNLP / JURIX.

---

## 4. Strategy to Win at CS Cluster Research Colloquium 2027 (IT Week)

### 4.1 Hard Deck Budget (Enforced by 2026 Winner Data)
- **Main Deck:** `12–14` slides max before `Thank You`, `350–500` total words (`~25–35 words/slide`), **`8–9` minutes** delivery leaving `2–3` minutes for Q&A.
- **Zero "Aguado / Dable" Failure Modes:** No raw optimizer hyperparameter tables (`AdamW`, `LR`), no bibliography slides, no `Thesis Writing 2` leftover labels, and no trying to present VLM OCR + SVD + KG + 28-encoder sweeps in the main 10-minute talk.

### 4.2 Exact Two-Speed Oral Deck Blueprint (Stealing `Agreda` + `Pimentel` + `Jala`)

| Slide(s) | Section | Content & Visual Discipline |
| :---: | :--- | :--- |
| **S01** | Title | Title, Ralph & Yah, Sir Ogs Ablazo, *"Built for Sangguniang Panlungsod ng Davao"* |
| **S02** | Context Hook | Real Davao preemption collisions (*Mosqueda v. PBGEA*, *Evasco*, Revenue Code) + manual SP review bottleneck under `RA 7160`. **Zero model names!** |
| **S03** | Problem & Objectives | 3 crisp bullets + **< PHP 50,000 COA LGU offline workstation constraint** (`8 GB RAM`, CPU-only, `RA 10173` sovereignty). |
| **S04–S05** | Conceptual & Operational Framework | Visual-only 2-stage diagram (`27,248` laws -> `BM25+Dense RRF` -> `DeBERTa-v3 + KG` -> token-level XAI highlights). `< 25` words/slide. |
| **S06–S09** | **Live / Walkthrough Demo (`src/demo/`)** | 4 clean full-bleed UI screens (following `Pimentel` & `Jala`): (1) PDF Upload/Section Parser, (2) Audit Summary Card, (3) Side-by-Side Draft vs. Statute with Token Cross-Attention XAI Highlights, (4) Top-50 Shortlist & Calibration. |
| **S10** | Core Benchmark Slide | **Only 3 headline numbers:** `86.44%` premise-grouped CV acc (`0.8945` F1) beating zero-shot/LLMs (`Agreda` proof!), `12.69s` CPU latency, `1,416 MB` RAM. |
| **S11** | Domain & Stakeholder Validation | Tier 3 real Supreme Court ordinance detection + **SP / `Option C` legal practitioner agreement & SUS score** (neutralizes `Ancog`/`Civiles`). |
| **S12** | Adoption & Conclusions | Ready-to-pilot LGU / DICT / DILG legislative screening pathway + offline zero-hallucination edge advantage. |
| **S13** | **Thank You** | Clean closing + QR code to live demo/paper summary (`Calasense`/`ScanTeneo` touch). |
| **S14–S20** | **Hidden Backup Q&A Deck** *(after Thank You)* | `Qwen2.5-VL` OCR CER/WER, 28-encoder zero-shot affirmative bias, KG topology, McNemar/Friedman tests, Stage 1 `2/7` vs. `7/7` breakdown, `198` unique / `22` premises provenance. Pull up *only* if judges ask! |

### 4.3 Supporting Moves for Maximum Award Odds
- **Demo UI Polish First:** Complete Ralph's [src/demo/](file:///c:/Users/SHRIMP/Documents/thesis-repo/src/demo/) UI/UX cleanup so Slides 6–9 look as sleek and role-clear as `Pimentel` and `Canacan`.
- **Digital TV Poster Spec (if assigned or exhibited on TV Boards):** `16:9` (`1920x1080`), `< 220` total words, 3 high-contrast color-blocked columns, giant central 2-stage pipeline + side-by-side XAI conflict card visual, 3 bold metric callouts, QR code, and zero typos.
- **Institutional Partner Engagement:** Coordinate with Sir Ogs / SP contact ahead of IT Week so documented SP feedback (or even an SP guest/representative) positions your thesis directly in the Plenary's LGU/DICT institutional-adoption spotlight.
