"""Differential tests and repeatable end-to-end timings."""
import rattle_ngram as api
from random import Random
from collections import Counter
from itertools import product
from ngram import NGram

SIZES = (8, 12000)
native = api.compare_many


def inputs(n):
    rng = Random(705)
    pairs = []
    for _ in range(n):
        s = ''.join(rng.choices('aabb012서울강변역', k=40))
        pairs.append((s, s[1:15]+'X'+s[18:]))
    return (pairs,)


def reference(pairs):
    return [NGram.compare(a, b) for a, b in pairs]


def specialized(pairs):
    def count(s):
        text = '$$' + s + '$$'
        return Counter(text[j:j+3] for j in range(len(s)+2))
    scores = []
    for x, y in pairs:
        a = count(x)
        b = count(y)
        hits = sum(min(v, b[k]) for k, v in a.items() if k in b)
        scores.append(hits/(len(x)+len(y)+4-hits))
    return scores


def checks():
    items = [''.join(w) for k in range(4) for w in product('a$', repeat=k)]
    pairs = list(product(items, repeat=2)) + [('서울역','서울'),('a'*128,'a'*122),
        ('é', 'e\u0301'), ('a\x00b','a b'), ('🐍🐍', '🐍'), (' X', 'X')]
    assert native(pairs) == reference(pairs) == specialized(pairs)
    assert native([]) == []
    for data in [[('a', 1)], [('a'*129, 'a')], [('x',)], [('a', 'b')]*100001]:
        try:
            native(data)
        except ValueError:
            continue
        raise AssertionError('invalid pair accepted')


import hashlib
import json
from pathlib import Path
import platform
import re
from statistics import median
import subprocess
import sys
import tempfile
from time import perf_counter_ns


def rust_runner(directory):
    src = Path(__file__).with_name('main.rt').read_text()
    rs = Path(directory) / 'main.rs'
    exe = Path(directory) / 'worker'
    rs.write_text('\n'.join(line for line in src.splitlines()
                            if not re.match(r'\s*(#!\[dialect\(|#\[total\]|ensures \{)', line)) + '\n')
    subprocess.run(['rustc', '--edition=2021', '-C', 'opt-level=3',
                    '-C', 'target-feature=+avx2', str(rs), '-o', str(exe)], check=True)

    def invoke(payload):
        run = subprocess.run([str(exe)], input=payload, capture_output=True, timeout=60)
        if run.returncode == 2:
            raise ValueError('Invalid request')
        run.check_returncode()
        return run.stdout
    return invoke


def exercise(timed):
    if not __debug__:
        raise RuntimeError('Run without -O to keep assertions enabled')
    normal = api._execute
    report = {'python': platform.python_version(), 'platform': platform.system(),
              'machine': platform.machine(), 'rustc': subprocess.check_output(
                  ['rustc', '--version'], text=True).strip(), 'cases': []}
    with tempfile.TemporaryDirectory() as tmp:
        rust = rust_runner(tmp)
        try:
            for engine in (rust, normal):
                api._execute = engine
                checks()
                for b in (b'', b'\xff', b'\xff'*13):
                    try:
                        engine(b)
                    except ValueError:
                        continue
                    raise AssertionError('corrupt request accepted')
            for n in SIZES:
                data = inputs(n)
                want = reference(*data)
                calls = {'upstream': reference, 'python': specialized,
                         'rust': native, 'rattle': native}

                def run(key):
                    api._execute = rust if key == 'rust' else normal
                    fn = calls[key]
                    start = perf_counter_ns()
                    got = fn(*data)
                    elapsed = perf_counter_ns() - start
                    assert got == want, (n, key)
                    return elapsed

                for key in calls:
                    run(key)
                if not timed:
                    continue
                samples = {k: [] for k in calls}
                # Two rounds, two independent four-sample blocks per round.
                sequences = ('0132', '1203', '2310', '3021')
                for order in (sequences, sequences[::-1], sequences[::-1], sequences):
                    for sequence in order:
                        for i in sequence:
                            key = tuple(calls)[int(i)]
                            samples[key].append(run(key))
                med = {k: round(median(s)/1e6, 4) for k, s in samples.items()}
                baseline, worker = [], []
                for block in range(0, 16, 4):
                    t = {k: median(v[block:block+4]) for k, v in samples.items()}
                    baseline.append(min(t['python'], t['upstream']))
                    worker.append(t['rattle'])
                ratio = min(x/y for x, y in zip(baseline, worker))
                saved = min(x-y for x, y in zip(baseline, worker))
                report['cases'].append({
                    'size': n, 'ns': samples, 'medians_ms': med,
                    'output_sha256': hashlib.sha256(repr(want).encode()).hexdigest(),
                    'block_min_ratio': ratio, 'block_min_saved_ms': saved/1e6,
                    'pass': ratio >= 2 and saved >= 10_000_000})
        finally:
            api._execute = normal
    if timed:
        print(json.dumps(report))
    else:
        print('Both workers matched the reference and passed the edge cases.')


if __name__ == '__main__':
    exercise('--bench' in sys.argv)
