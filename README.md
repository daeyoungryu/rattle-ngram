# rattle-ngram

Compare up to 100,000 string pairs using the defaults of NGram.compare. Each string is padded on both sides with two dollar signs. The score is multiset intersection divided by multiset union, including repeated trigrams. No normalization, case conversion, alternate padding, warping or reusable search index is provided.

Supply a list or tuple of pairs. Each string contains at most 128 Unicode scalar values. The length-prefixed UTF-8 request is capped at 8 MiB. The benchmark compares n pairs of related strings. The Python control uses independent trigram counters and avoids building an inverted index.

## Quick start

~~~python
from rattle_ngram import compare_many

assert compare_many([('spa', 'spam'), ('서울', '서울')]) == [0.375, 1.0]
~~~

## Install

Use Python 3.10+ on Linux x86-64 with AVX2. Source builds require the [pinned unofficial rattleup release](https://github.com/mikamika06/rattleup/releases/tag/rattle-3237c1496) on PATH. Verify SHA-256 of the Linux archive before extracting it:
`71fce15c5c67b74e81a5236d9e5d1a3018adb6ad7244cd82bafa6cd810b3d78f`.
Keep the bundled compiler, library and notices together. In a virtual environment, run:

~~~sh
python -m pip install .
~~~

The wheel packages its own worker and toolchain notices. Each nonempty call starts a process. Use trusted local inputs. Small jobs may be faster in Python.

## Scope of verification

The proof specifies the minimum multiplicity of a shared trigram. It does not cover UTF-8 handling, sorting or the final division. The build uses `rattle-run --proved --release`. The rest of the algorithm, I/O and Python adapter are tested, not formally proved. This is a mixed Rust-dialect and Rattle-dialect implementation.

## Reproduce

The reference is [ngram 4.0.3](https://pypi.org/project/ngram/4.0.3/). This is an independent implementation of the documented subset, not a replacement for the entire upstream package. No upstream implementation or dataset is bundled.

From a clean checkout with Python 3.12 and rustc 1.90.0 on PATH, run:

~~~sh
python -m pip install '.[test]'
python -I test_api.py
python -I test_api.py --bench
~~~

The benchmark generates deterministic inputs before timing. Every call is checked against the upstream result. Both compiled paths include conversion, process launch, I/O and output construction. The Rust control uses the same kernel with dialect declarations and proof annotations removed. The test command prints raw nanosecond samples. Shared host timings vary.

## Measurements

Wall time in milliseconds on one shared Linux x86_64 host. Python 3.12.16, rustc 1.90.0 (1159e78c4 2025-09-14), Rattle 3237c1496. Each time is the median of 16 calls. The last columns show the minimum speedup and time saved across four blocks, using the faster of the two Python medians in each block.

| n | Upstream | Specialized Python | Rust | Rattle | Min speedup | Min saved (ms) |
|---:|---:|---:|---:|---:|---:|---:|
| 8 | 0.3270 | 0.1881 | 3.9698 | 1.7623 | 0.0988x | -1.845 |
| 12000 | 2018.9834 | 1090.8802 | 256.7749 | 276.1139 | 3.0962x | 584.798 |

The large-input target is at least 2x speedup and 10 ms saved in every block. Startup dominates small inputs. Differences between the two compiled builds on this host do not establish a general speed advantage for either language.
