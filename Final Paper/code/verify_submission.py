"""Verify submitted file hashes and the restored corpus against recorded counts."""
import argparse
import csv
import hashlib
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
CJK = re.compile(r'[\u3400-\u4dbf\u4e00-\u9fff\U00020000-\U0002fa1f]')

def digest(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--corpus-only', action='store_true')
    mode.add_argument('--files-only', action='store_true')
    args = parser.parse_args()
    submitted = {'files': []}
    if not args.corpus_only:
        submitted = json.loads((ROOT/'SUBMISSION_MANIFEST.json').read_text(encoding='utf-8'))
        for row in submitted['files']:
            path = ROOT/row['path']
            assert path.stat().st_size == row['bytes'] and digest(path) == row['sha256'], row['path']
        if args.files_only:
            print(json.dumps({'submitted_files_sha256_verified': len(submitted['files'])}, indent=2))
            return
    dataset = json.loads((ROOT/'data/dataset_manifest.json').read_text(encoding='utf-8'))
    bundled = {row['path']: row for volume in dataset['archives'] for row in volume['files']}
    with (ROOT/'data/raw_download_manifest.csv').open(encoding='utf-8', newline='') as stream:
        raw_rows = list(csv.DictReader(stream))
    for row in raw_rows:
        archived = bundled[row['raw_path']]
        assert archived['sha256'] == row['sha256'] and archived['bytes'] == int(row['bytes'])
        assert digest(ROOT/row['raw_path']) == row['sha256'], row['raw_path']
    with (ROOT/'data/corpus_manifest.csv').open(encoding='utf-8', newline='') as stream:
        metadata = {row['doc_id']: row for row in csv.DictReader(stream)}
    doc_count = cjk_count = historical_count = historical_cjk = modern_count = modern_cjk = 0
    seen = set()
    for shard in sorted((ROOT/'data/processed').glob('docs_*.jsonl')):
        with shard.open(encoding='utf-8') as stream:
            for line in stream:
                doc = json.loads(line)
                count = len(CJK.findall(doc['text']))
                assert count == doc['char_count_cjk'] == int(metadata[doc['doc_id']]['char_count_cjk'])
                assert doc['doc_id'] not in seen
                seen.add(doc['doc_id'])
                doc_count += 1; cjk_count += count
                if doc['composition_period'] == 'P6_Modern_Comparison':
                    modern_count += 1; modern_cjk += count
                else:
                    historical_count += 1; historical_cjk += count
    assert seen == set(metadata)
    assert (doc_count,cjk_count,historical_count,historical_cjk,modern_count,modern_cjk) == (13833,60298912,9927,37144775,3906,23154137)
    pair_count = 0
    for shard in sorted((ROOT/'data/processed').glob('parallel_*.jsonl')):
        with shard.open(encoding='utf-8') as stream:
            for line in stream:
                pair = json.loads(line)
                assert pair['doc_id'] in metadata
                pair_count += 1
    assert pair_count == 809138
    token_documents = set()
    for shard in sorted((ROOT/'data/processed').glob('tokens_*.jsonl')):
        with shard.open(encoding='utf-8') as stream:
            for line in stream:
                row = json.loads(line)
                assert row['doc_id'] not in token_documents and row['doc_id'] in metadata
                token_documents.add(row['doc_id'])
    assert token_documents == seen
    print(json.dumps({'submitted_files_sha256_verified': len(submitted['files']),
                      'raw_files_sha256_verified': len(raw_rows), 'documents': doc_count,
                      'cleaned_cjk_recounted': cjk_count, 'historical_cjk': historical_cjk,
                      'modern_translation_cjk': modern_cjk, 'aligned_pairs': pair_count,
                      'token_document_coverage': len(token_documents)}, indent=2))

if __name__ == '__main__':
    main()
