# DataRecon: reproducible example

This example uses the real installed package, not a browser simulation. It creates fictional inputs in a new temporary directory, checks expected outcomes, then cleans up. No download of research data is required.

Python 3.10+ is declared in package metadata; Python 3.13 is the maintainer-tested version. From the repository root, create and activate a virtual environment (on Windows PowerShell: `py -3.13 -m venv .venv` then `.\.venv\Scripts\Activate.ps1`; on Linux: `python3.13 -m venv .venv` then `source .venv/bin/activate`). If activation is restricted, invoke the virtual environment's Python executable directly.

```sh
python -m pip install ectolink-datarecon==0.1.0rc1
python -I examples/quickstart.py
```

Expected: `status` is `PASS`. The two fictional regions still sum to 180.00, but two offsetting discrepancies are detected. The demonstration includes deliberate negative outcomes that the script verifies; it is not a performance benchmark.

For contributors, install the checked-out source (`python -m pip install --no-deps .`) in a separate virtual environment, run `python -I -m unittest discover -s tests -v`, then run `python -I examples/quickstart.py --development`. The development flag explicitly permits the installed source version instead of the pinned public version. Review [SECURITY.md](../SECURITY.md) and [CONTRIBUTING.md](../CONTRIBUTING.md) before submitting reports. Use sanitized fictional examples only.
