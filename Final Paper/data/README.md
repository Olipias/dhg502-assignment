# Corpus data and provenance

The actual texts are included in `archives/`, not just listed by URL. Run `../code/restore_dataset.py` from this folder, or `code/restore_dataset.py` from the project root, to restore them.

| Volume prefix | Restored paths | Files | Contents |
| --- | --- | ---: | --- |
| `raw-*` | `data/raw/**` | 11,775 | Untouched downloaded source/target text, source readmes and license |
| `docs-*` | `data/processed/docs_*.jsonl` | 29 | 13,833 cleaned document records |
| `parallel-*` | `data/processed/parallel_*.jsonl` | 129 | 809,138 aligned sentence pairs with literal offsets |
| `tokens-*` | `data/processed/tokens_*.jsonl` | 42 | Clause-level token sequences with protected kinship terms |

Every ZIP is independently readable. `dataset_manifest.json` gives each volume's byte size/hash and every member's relative path, byte size and SHA-256 hash. Reassembling restores the original bytes, including JSONL newline conventions. All volumes are below 30 MB.

## Record schemas

- `docs_*.jsonl`: one JSON object per document, including `doc_id`, `work_title`, `chapter_title`, `composition_period`, `subject_period`, `genre`, `text`, `char_count_cjk`, source repository/URL, `raw_path`, raw hashes and `raw_start`/`raw_end` offsets.
- `parallel_*.jsonl`: `pair_id`, `doc_id`, work/chapter, line number, normalized `source`/`target`, literal `source_verbatim`/`target_verbatim`, source/target raw paths and character offsets, plus original URLs.
- `tokens_*.jsonl`: `doc_id`, period/genre metadata and `sentences` as lists of tokens. They are analytical intermediates derived from the cleaned records.
- `corpus_manifest.csv`: metadata for the 13,833 cleaned document units. Raw hashes refer to their source files, not to the cleaned `text` value.
- `raw_download_manifest.csv`: one row per downloaded raw file, with provenance URL, byte size, SHA-256 and Git-blob SHA-1.

Text offsets use zero-based Unicode character positions, not byte offsets. Historical records span P1-P5; P6 contains modern translations only. Composition period and subject period are distinct fields. `Qingshigao` retains its 1928 publication metadata while being grouped with Qing-style official historiography in the analysis.

## Upstream sources

- Historical selection: https://github.com/garychowcmu/daizhigev20 - 56 selected works; recorded tree identity `4a6d6f2088825f132521d848c2ea86cf9c9a7620`.
- Parallel source and modern translations: https://github.com/NiuTrans/Classical-Modern - 33 books; recorded tree identity `4e746ea9fa99c3c0d7051c45397330bef7b0962d`.

The captured NiuTrans tree response has `truncated: true`; this limitation is preserved in `source_tree_parallel.json` and `results/corpus_stats.json`. The included download manifest and byte-verified archives define the actual files used. This is a selected research corpus, not a complete mirror of either upstream repository.

NiuTrans's MIT license is retained in `source_licenses/NiuTrans_LICENSE.txt`. No corpus-wide license file appears in the recorded Daizhige tree. Original attribution and source URLs are retained; this project does not assign a new blanket license to those sources. There are no OCR-derived files or image originals.
