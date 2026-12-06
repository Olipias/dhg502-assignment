"""Verify and restore the exact submitted raw/processed corpus (standard library only)."""
import argparse
import hashlib
import json
from pathlib import Path, PurePosixPath
import zipfile

ROOT = Path(__file__).resolve().parents[1]

def file_hash(path):
    digest = hashlib.sha256()
    with path.open('rb') as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b''):
            digest.update(block)
    return digest.hexdigest()

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check-only', action='store_true', help='verify archives and decompressed bytes without writing data')
    parser.add_argument('--verify-restored', action='store_true', help='also require every restored file to match')
    parser.add_argument('--overwrite', action='store_true', help='replace a differing restored corpus file')
    args = parser.parse_args()
    manifest = json.loads((ROOT / 'data/dataset_manifest.json').read_text(encoding='utf-8'))
    checked = restored = skipped = 0
    seen = set()
    for volume in manifest['archives']:
        archive_path = ROOT / volume['archive']
        assert archive_path.stat().st_size == volume['bytes'], archive_path
        assert file_hash(archive_path) == volume['sha256'], archive_path
        with zipfile.ZipFile(archive_path) as archive:
            expected = {entry['path']: entry for entry in volume['files']}
            names = archive.namelist()
            assert len(names) == len(expected) and set(names) == set(expected), archive_path
            for name in names:
                relative = PurePosixPath(name)
                assert not relative.is_absolute() and '..' not in relative.parts and '\\' not in name, name
                assert relative.parts[:2] in [('data', 'raw'), ('data', 'processed')], name
                assert name not in seen, name
                seen.add(name)
                entry = expected[name]
                destination = (ROOT / name).resolve()
                assert ROOT.resolve() in destination.parents, destination
                if args.check_only:
                    data = archive.read(name)
                    assert len(data) == entry['bytes'] and hashlib.sha256(data).hexdigest() == entry['sha256'], name
                elif destination.exists() and destination.stat().st_size == entry['bytes'] and file_hash(destination) == entry['sha256']:
                    skipped += 1
                else:
                    if args.verify_restored:
                        raise AssertionError('Restored file missing or changed: ' + name)
                    if destination.exists() and not args.overwrite:
                        raise FileExistsError('Refusing to overwrite changed file; use --overwrite: ' + name)
                    data = archive.read(name)
                    assert len(data) == entry['bytes'] and hashlib.sha256(data).hexdigest() == entry['sha256'], name
                    destination.parent.mkdir(parents=True, exist_ok=True)
                    temporary = destination.with_name(destination.name + '.restoring')
                    temporary.write_bytes(data)
                    temporary.replace(destination)
                    restored += 1
                if args.verify_restored:
                    assert destination.stat().st_size == entry['bytes'] and file_hash(destination) == entry['sha256'], name
                checked += 1
        print('Verified ' + archive_path.name, flush=True)
    assert checked == manifest['file_count']
    (ROOT / 'data/raw_ocr_originals').mkdir(exist_ok=True)
    print(json.dumps({'verified_archives': len(manifest['archives']), 'verified_files': checked,
                      'restored_files': restored, 'already_matching_files': skipped}, indent=2))

if __name__ == '__main__':
    main()
