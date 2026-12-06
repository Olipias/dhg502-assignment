# DHG502 Final Project - Eric Li

Final report: **Comparing 男兄/男弟 and 女兄/女弟 in Classical Chinese: A Corpus Study of Gender Prefixes in Sibling Terms**.

The submitted paper is [Final_Paper_Eric_Li.pdf](Final_Paper_Eric_Li.pdf). This folder also contains the code, complete corpus snapshot, statistical outputs, figures, provenance records, and AI-use disclosure required to reproduce the project. Earlier papers and bilingual drafts are excluded.

## Submission contents

| Path | Contents |
| --- | --- |
| `Final_Paper_Eric_Li.pdf` | Final English paper, 13 pages |
| `code/` | Corpus construction, frequency/KWIC, collocations, prefix disambiguation, figures, restoration and verification |
| `data/archives/` | 40 independent ZIP volumes containing **all 11,775 raw files and all 200 processed JSONL shards** |
| `data/dataset_manifest.json` | ZIP and member byte counts and SHA-256 hashes; exact restoration paths |
| `data/corpus_manifest.csv` | Metadata and provenance for 13,833 document units |
| `data/raw_download_manifest.csv` | Original source URLs, SHA-256 and Git-blob SHA-1 identities |
| `data/source_tree_*.json` | Original upstream tree snapshots used during corpus selection |
| `data/kwic_samples/` | Concordance/context outputs |
| `results/` | Frequency, collocation, parallel-translation, provenance and retention audits |
| `results/prefix_contrast/` | Final male/female prefix audit, boundary classifications, statistical tables and validation |
| `figures/contrast_*` | The three figures used by the final paper, in PNG and PDF |
| `figures/fig1_*`, `fig2_*`, `fig3_*` | Supporting frequency, genre and collocation figures produced by the shared pipeline |
| `assets/fonts/` | Bundled Noto Serif CJK SC font and SIL Open Font License |
| `AI-USE.md` | Existing project disclosure plus the submission-packaging record |
| `requirements.txt` | Package versions used for the original analysis |
| `SUBMISSION_MANIFEST.json` | Byte hashes for submitted deliverables |

The database contains **60,298,912 cleaned CJK characters**: 37,144,775 historical characters in 9,927 units from 56 works, and 23,154,137 modern-translation characters in 3,906 units across 33 parallel books. There are **809,138 aligned sentence pairs**. Modern translations are a separate comparison stratum, not an additional historical period. These figures describe the study corpus, not a claim of representativeness of all historical Chinese.

## Restore the actual database

Clone or download this repository, then enter this folder:

```bash
cd "Final Paper"
python3 code/restore_dataset.py
```

On Windows, `python` can replace `python3`. Restoration uses only the Python standard library. It checks each ZIP and each extracted member against its SHA-256 checksum and restores the original paths under `data/raw/` and `data/processed/`. The ZIP volumes are independent: the script opens every volume; no manual concatenation or Git LFS is required. A matching existing file is skipped; a differing file is preserved unless `--overwrite` is explicitly supplied.

The expanded corpus is **1,863,661,631 bytes** (about 1.86 GB). ZIP volumes total **439,869,084 bytes** (about 440 MB). Keep enough free space for the repository plus the expanded corpus. Expanded copies are ignored by Git because their complete contents are already submitted in `data/archives/`.

To check the archives without extracting, or check already restored files:

```bash
python3 code/restore_dataset.py --check-only
python3 code/restore_dataset.py --verify-restored
python3 code/verify_submission.py
```

Do not run the verification scripts with Python's `-O` flag: the analytical scripts use assertions for integrity checks.

## Reproduce the analysis

The reference environment is WSL Ubuntu, Python **3.14.4**. Use a virtual environment with the versions in `requirements.txt`:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python code/run_pipeline.py
```

The entry point restores the supplied dataset and runs the following stages in order. Statistical outputs are regenerated under `results/`, so run on a working copy if you want to keep the submitted output hashes intact.

1. `02_frequency_and_kwic.py`: document/stratum counts, concordances, primary passages and aligned translations.
2. `03_collocation_analysis.py`: qhchina collocations, horizon sensitivity and subcorpus comparisons.
3. `05_generate_figures.py`: supporting figures and raw-hash/token/passage/alignment checks.
4. `06_male_female_prefix_contrast.py`: exhaustive prefix and boundary audit, statistical contrasts and verified-target collocations.
5. `07_generate_contrast_figures.py`: final figures and audit/finite-value/BH-adjustment checks.

The default starts from the submitted cleaned corpus; stage 02 regenerates the supplied token shards. To rebuild those shards from the supplied raw texts before running all analytical stages:

```bash
python code/run_pipeline.py --rebuild-corpus
```

`01_build_corpus.py` reads the supplied source-tree snapshots, verifies raw-file identities and rebuilds cleaning/tokenization outputs. With all archives restored, the source texts are local. If raw files are removed, the builder attempts upstream URLs and rejects hash mismatches; upstream branch URLs may change, so the bundled snapshot is the reference for this submission. Runtime logs go to `results/run*.log`; nonzero stage exit codes stop the pipeline.

## Sources and interpretation limits

The historical selection comes from `garychowcmu/daizhigev20`; the parallel corpus comes from `NiuTrans/Classical-Modern`. Tree identities are recorded in `results/corpus_stats.json` and `data/source_tree_*.json`. These are Git **tree** identities, not commit hashes. See [data/README.md](data/README.md) for schemas and source attribution.

All source files are born-digital UTF-8 text; no OCR was used, so there are no scanned originals. Original raw bytes are included. NiuTrans's MIT notice is retained in `data/source_licenses/` and inside the raw snapshot. No blanket license is asserted for upstream materials; the Daizhige snapshot does not supply a corpus-wide license in the recorded tree. The bundled font is under SIL OFL 1.1; its own embedded copyright notices are preserved.

Raw substring matches include personal-name collisions, compounds and commentary. Use the classified records in `results/prefix_contrast/`, not a plain text search count, to reproduce the final paper's verified counts. In particular, raw occurrences, cleaned occurrences, standalone kinship forms and commentary examples have different denominators.

The paper PDF is preserved unchanged. Packaging changes affect technical documentation, the restoration/verification scripts, the pipeline entry point and portable font loading only; the core corpus, statistical and disambiguation scripts retain their source bytes. Existing analytical receipts record their original run; `results/submission_verification.json` records the separate packaging checks. Rerunning analyses or rendering figures can change output hashes and generated metadata while retaining the same data and statistical values.
