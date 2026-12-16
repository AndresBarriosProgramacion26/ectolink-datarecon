# DataRecon: reproducible example

This example uses the real installed package, not a browser simulation. It creates fictional inputs in a new temporary directory, checks expected outcomes, then cleans up. No download of research data is required.

Python 3.10+ is declared in package metadata; Python 3.13 is the maintainer-tested version. From the repository root, create and activate a virtual environment (on Windows PowerShell: `py -3.13 -m venv .venv` then `.\.venv\Scripts\Activate.ps1`; on Linux: `python3.13 -m venv .venv` then `source .venv/bin/activate`). If activation is restricted, invoke the virtual environment's Python executable directly.

```sh
python -m pip install ectolink-datarecon==0.1.0rc1
python -I examples/quickstart.py
```

Expected: `status` is `PASS`. The two fictional regions still sum to 180.00, but two offsetting discrepancies are detected. The demonstration includes deliberate negative outcomes that the script verifies; it is not a performance benchmark.

### Compare at the right level of detail

The quickstart also compares fictional sensor counts. North has two
observations in each input and a total of 20 in each, so comparing by
`--key region` passes. This checks grouped row counts and sums, not row-by-row
equality. Adding `--key period` keeps the two periods separate and reveals
that the discrepancies canceled out when grouped by region alone:

| Region | Period | Source count | Target count |
| --- | --- | ---: | ---: |
| North | `001` | 12 | 10 |
| North | `1` | 8 | 10 |

Period identifiers are literal strings, so `001` and `1` are different keys.
The inputs list `1` first, but the report sorts composite keys and shows
`001` first. South matches and does not appear in the differences.
The script checks that the two CLI runs return exit codes 0 and 1, respectively.

For contributors, install the checked-out source (`python -m pip install --no-deps .`) in a separate virtual environment, run `python -I -m unittest discover -s tests -v`, then run `python -I examples/quickstart.py --development`. The development flag explicitly permits the installed source version instead of the pinned public version. Review [SECURITY.md](../SECURITY.md) and [CONTRIBUTING.md](../CONTRIBUTING.md) before submitting reports. Use sanitized fictional examples only.
