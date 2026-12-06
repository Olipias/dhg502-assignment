"""Reproduce the submitted analysis; restore bundled data unless rebuilding is requested."""
import argparse
import json
import platform
import subprocess
import sys
import time
from common import ROOT, RESULTS, dump, sha

SCRIPTS = ['02_frequency_and_kwic.py', '03_collocation_analysis.py', '05_generate_figures.py',
           '06_male_female_prefix_contrast.py', '07_generate_contrast_figures.py']

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--rebuild-corpus', action='store_true', help='rebuild from the bundled raw sources instead of restoring processed shards')
    args = parser.parse_args()
    RESULTS.mkdir(parents=True, exist_ok=True)
    subprocess.run([sys.executable, str(ROOT/'code/restore_dataset.py')], check=True)
    scripts = (['01_build_corpus.py'] if args.rebuild_corpus else []) + SCRIPTS
    stages = []
    for script in scripts:
        start = time.time()
        print('RUN ' + script, flush=True)
        with (RESULTS / ('run' + script[:2] + '.log')).open('w', encoding='utf-8') as stream:
            result = subprocess.run([sys.executable, str(ROOT/'code'/script)], stdout=stream, stderr=subprocess.STDOUT)
        stages.append({'script': script, 'sha256': sha((ROOT/'code'/script).read_bytes()),
                       'exit_code': result.returncode, 'elapsed_seconds': time.time()-start})
        dump(RESULTS/'pipeline_execution.json', {'interpreter': sys.executable, 'platform': platform.platform(), 'stages': stages})
        if result.returncode:
            raise SystemExit('Failed: ' + script + '; inspect results/run' + script[:2] + '.log')
    print('COMPLETE', flush=True)

if __name__ == '__main__':
    main()
