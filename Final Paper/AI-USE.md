# AI Use and Methodological Transparency Log (`AI-USE.md`)

**Author:** Eric Li  
**Course:** DHG502: Digital Approaches in Historical Research, Lingnan University (Final Project)  
**Scope:** Full repository code, data audits, statistical tests, figures, and verification workflows

---

## 1. Compliance Statement and Principles of Use

In accordance with the DHG502 Final Project Guidelines ("You are expected to use AI agents to write and debug your code... AI-generated prose may not appear in the report"), AI agents in this repository were used strictly to write, debug, and verify Python scripts, statistical computations, and figures, as well as to run repository build and verification diagnostics. **No AI-generated prose appears in the final report.**

Throughout the project, human authorship by Eric Li governed all research questions, historical periodization, corpus inclusion decisions, contextual disambiguation of primary-source occurrences, historical interpretation, and the writing and proofreading of every sentence in the report. Every statistical figure, confidence interval, *p*-value, collocation score, translation percentage, and Classical Chinese passage cited in the project maps directly to programmatic outputs in `results/` verified against untouched UTF-8 raw texts in `data/raw/`.

---

## 2. Exact AI Tools, Models, and Technical Scope

| Stage / Role | System & Model Identifier | Code, Computation & Verification Tasks Performed | Strict Restrictions |
|---|---|---|---|
| **Data Pipeline, Auditing, Statistics & Figures** | `gpt-6.1-sol` (Codex) | Wrote and debugged Python scripts `code/01_build_corpus.py`, `code/02_frequency_and_kwic.py`, `code/03_collocation_analysis.py`, `code/05_generate_figures.py`, `code/06_male_female_prefix_contrast.py`, `code/07_generate_contrast_figures.py`, and archived `exploratory_word2vec/04_word2vec_diachronic.py`. Implemented SHA-256 / Git-blob verification across 11,774–11,775 raw source files, OpenCC `t2s` conversion with `姊` placeholder protection, longest-match protected kinship tokenization, Garwood 95% Poisson and Clopper–Pearson CIs, exact Fisher / binomial tests in `scipy` v1.18.1, `qhchina` v0.2.7 collocation calculations with upper-tail Fisher correction, sentence-level parallel translation scripts across 809,138 pairs, offset verification, and Matplotlib PNG/PDF plotting (`fig1`–`fig3` and `contrast_fig1`–`contrast_fig3`). | Restricted exclusively to code, data pipelines, statistical tables, and visualization scripts. **Zero report prose.** |
| **Workflow Coordination, Diagnostics & Build Verification** | Gemini agent tools (`gemini-pro-orchestrator`, `gemini-4-neon`, `gemini-4-carbon` via T3 Code) | Coordinated multi-step pipeline execution, assisted with environment and dependency debugging (`scipy`, `qhchina`, CJK Matplotlib font registration), checked edge cases in preprocessing outputs (bracketed Yan Shigu annotations, Pei Songzhi commentary isolation, *Qingshigao* period metadata, and `qhchina` `p = 0.0` survival-tail rounding), verified primary-source quotes and numeric consistency against `results/` files, and ran automated LaTeX/Markdown/PDF build and formatting checks (`report/audit_report.py`). | Restricted to technical coordination, debugging, script verification, and build checks. **Zero report prose generation.** |
| **Aborted Session (Quota Limit)** | `claude-opus-5-5` | Stopped at a third-party provider quota limit prior to creating or modifying any files in the workspace. | Zero code, data, or files retained or produced. |

---

## 3. Human Authorship and Scholarly Direction

Eric Li directed the scholarly conception, corpus governance, and analytical interpretation across four checkpoints:

1. **Research Framing (Base & Prefix-Contrast Inquiries):** Formulated the core historical questions examining why Classical Chinese combined `女兄`, `女弟`, and gender-inclusive `兄弟`, and subsequently expanded the inquiry to test whether male-prefixed `男兄` and `男弟` functioned symmetrically with `女兄` and `女弟` across 60.30 million CJK characters.
2. **Corpus Design & Chronological Controls:** Approved the 56-work *Daizhige v2.0* historical subcorpus (`37,144,775` cleaned CJK characters across `P1`–`P5`) and 33-book *NiuTrans/Classical-Modern* parallel subcorpus (`23,154,137` CJK characters; `809,138` aligned sentence pairs), dual dating (`composition_period` vs. `subject_period`), five-genre stratification, placement of *Qingshigao* (1928) in `P5` official historiography, and masking of `姊` before OpenCC conversion.
3. **Method Scoping (Archiving Exploratory Word2Vec):** Reviewed exploratory Word2Vec runs (`exploratory_word2vec/`) and excluded neural embeddings from the active analytical pipeline because rare prefixed forms (`女兄`, `男弟`) occur too sparsely across subcorpora, relying instead on exact Garwood/Clopper–Pearson intervals, Fisher/binomial tests, `qhchina` collocations, aligned translation counts, and primary close reading.
4. **Exhaustive Disambiguation & Historical Interpretation:** Inspected and validated the philological boundary classifications across all 468 raw prefixed occurrences (`男兄` 0 true / 1 Xueyantuo name collision `夷男+兄子`; `男弟` 5 main-text + 1 Pei commentary across 3 female-ego archetypes vs. `孙男+弟女` and `路惠男+弟弟`; `女兄` 31 standalone + 5 `女兄弟` + 1 *Liaozhai* boundary; `女弟` 242 verified + 11 `女弟子` + 7 cross-boundary exceptions + 5 Yan Shigu commentary hits), identified pre-Ming `姐` Qiang ethnonyms, and wrote and proofread the full report text.

---

## 4. Reproducible Verification Protocol

Every computational result reported in the repository passed programmatic verification:

1. **Cryptographic & Slice Offset Checks:** All untouched raw source files in `data/raw/` match their recorded SHA-256 checksums and GitHub Git-blob SHA-1 digests (`data/raw_download_manifest.csv`), and every primary-source quotation and parallel pair matches verified Unicode slice offsets.
2. **Boundary & Statistical Integrity:** `results/tokenization_exact_audit.csv` confirms `0` regex-vs-token mismatches across 27,666 historical `(document, term)` checks; `results/prefix_contrast/exhaustive_male_and_compound_audit.json`, `nv_xiong_exhaustive_audit.json`, and `nv_di_boundary_audit.json` store every classified context; and `results/prefix_contrast/figure_validation.json` confirms zero missing glosses, zero nonfinite numbers, and exact `scipy` Fisher/Benjamini–Hochberg validation alongside raw `qhchina` v0.2.7 outputs.
3. **Report Formatting & Rubric Checks:** Automated scripts verify word counts (Abstract $\le 150$ words; Sections 1–6 body strictly within `2,000–3,000` words excluding abstract, references, captions, and footnotes), selectable tables, continuous citations, and verified 300-DPI PNG/PDF figures.


## 5. Final submission packaging (2026-12-06)

Codex performed technical packaging and verification: it preserved the final English paper PDF, copied the analysis code and outputs, losslessly archived all raw and processed corpus files, added SHA-256 manifests and restoration/verification scripts, completed the pipeline entry point with stages 06 and 07, changed font lookup to a bundled OFL font, and wrote repository reproduction documentation. No paper prose was generated or rewritten during this packaging task. The earlier sections above are the existing project disclosure; references there to exploratory files and earlier report-audit paths describe historical work and do not mean those old reports are included in this submission. See `results/submission_verification.json` for the checks performed on this bundle.
