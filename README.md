# EctoLink DataRecon

[Run a reproducible fictional example](examples/QUICKSTART.md) · [Report a bug](https://github.com/kristianalbertyn-svg/ectolink-datarecon/issues/new/choose)

A total can match while the underlying data is wrong. DataRecon compares grouped row counts and exact fixed-scale sums in two local UTF-8 CSV files. It detects missing groups and offsetting group differences, with literal composite keys and deterministic JSON output. No third-party runtime dependencies.

**Release candidate 0.1.0rc1.** Python 3.10+ intended; acceptance completed on Linux and Windows with Python 3.13. Other Python versions and operating systems are not yet qualified.

## Try the local candidate

In an isolated environment install the reviewed local wheel, then run:

```sh
ectolink-datarecon examples/source.csv examples/changed.csv --key region --metric amount --scale 2
```

This returns exit 1, showing two differing groups even though the overall sum is unchanged. Compare `source.csv` to itself for exit 0. Repeat `--key` for composite keys. Exit 2 means invalid input or operational failure; no partial pass. Group sums are integer strings representing multiples of 10^-scale, not floats. Scale 0–12; plain signed decimal text only, no rounding. Missing groups are distinct from zero totals. Blank keys, invalid numeric values, malformed records and header-only inputs are refused. The JSON result reports all differing-group counts, at most 1,000 example differences, and a truncation flag; a truncated result is still FAIL.

## Limits and trust model

Trusted, stationary local regular UTF-8/UTF-8-BOM files only. Maximum 32 GiB per input, 100 million data rows per input, 65,536 decoded characters per logical CSV record (including physical line endings), 256 columns, 128 characters per column name, eight selected key columns, 256 combined key characters, 80 characters per numeric value, and at most 100,000 groups per input (lower via `--max-groups`). The caps bound retained state, not a universal RAM guarantee. CSV field limits may also apply. Fixed-scale arithmetic is exact. No network, no input writes, no automatic repairs. File metadata checks can detect ordinary changes; not hostile path or concurrent writer protection. Use only trusted directories and prevent modification during the whole run. Reports include raw selected keys and aggregate sums; keep sensitive reports local.

PASS means only that the specified group counts and sums match. Different rows, wrong units, incompatible time periods, duplicate records, offsetting changes within a group and incorrect source values can still pass. Establish equivalent definitions, units, coverage and grain yourself. Use file integrity checks separately. No legal or analytical accuracy certification.

## Development

`PYTHONPATH=src python -m unittest discover -s tests -v` on POSIX; on Windows set PYTHONPATH to src before running the same unittest command. Build the source and wheel in an isolated Python environment using the pinned backend. The original runtime passed a maintainer-run demonstration using a pinned public GDP dataset and a separate altered copy. No dataset is distributed here. See the examples for a synthetic reproduction.

## License

Apache-2.0 for original project code; see LICENSE and NOTICE. Third-party packages retain their own licenses.
