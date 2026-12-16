"""Fictional local example; creates and cleans its own temporary directory."""
import argparse
import hashlib
import json
import sqlite3
import subprocess
import sys
import tempfile
from contextlib import closing
from importlib.metadata import version
from pathlib import Path

def require(ok, message):
    if not ok:
        raise RuntimeError(message)

def cli(root, tool, *args, expected=0):
    module = tool if tool == 'dataguard' else 'ectolink_' + tool
    cmd = [sys.executable, '-I', '-m', module, *map(str, args)]
    result = subprocess.run(cmd, cwd=root, capture_output=True, text=True, encoding='utf-8', timeout=90)
    require(result.returncode == expected, f'{tool}: expected exit {expected}, got {result.returncode}: {result.stdout} {result.stderr}')
    return json.loads(result.stdout) if result.stdout.strip() else None

def put(root, name, text):
    p = root / name
    p.write_bytes(text.encode('utf-8'))
    return p

def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

def datarecon(root):
    put(root, 'source.csv', 'region,amount\nNorth,100.00\nSouth,80.00\n')
    put(root, 'target.csv', 'region,amount\nNorth,110.00\nSouth,70.00\n')
    r = cli(root,'datarecon','source.csv','target.csv','--key','region','--metric','amount','--scale','2',expected=1)
    require(r['status']=='FAIL' and r['difference_count']==2, 'Expected two offsetting differences')
    return {'same_grand_total':'180.00', 'difference_count':r['difference_count'], 'differences':r['differences']}

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--development', action='store_true', help='Run against an installed development build rather than the pinned public release')
    a = p.parse_args()
    installed = version('ectolink-datarecon')
    if not a.development:
        require(installed == '0.1.0rc1', 'Install the exact release described in QUICKSTART.md')
    with tempfile.TemporaryDirectory(prefix='ectolink_example_') as temp:
        print(json.dumps({'version': installed, 'status': 'PASS', 'evidence': datarecon(Path(temp))}, indent=2))

if __name__ == '__main__':
    main()
