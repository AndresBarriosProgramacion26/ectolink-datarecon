"""Reconcile CSV partition counts and exact fixed-scale sums."""
import argparse
import csv
import json
import os
import stat
import re
import sys
from pathlib import Path

VERSION = '0.1.0rc1'
MAX_RECORD_CHARS = 65536
MAX_FILE_BYTES = 32 * 1024**3
MAX_ROWS = 100_000_000
MAX_DIFFERENCES = 1000


def units(value, scale):
    # Fixed-scale arithmetic: no float, rounding, scientific notation or locale guessing.
    if len(value) > 80 or not re.fullmatch(r'[+-]?[0-9]+(?:\.[0-9]+)?', value):
        raise ValueError('Invalid fixed-scale numeric value')
    whole, _, fraction = value.lstrip('+-').partition('.')
    if len(fraction) > scale:
        raise ValueError('Numeric precision exceeds configured scale')
    return (-1 if value.startswith('-') else 1) * int(whole + fraction.ljust(scale, '0'))


def stamp(info):
    return (info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns, info.st_ctime_ns)


def input_stamp(path):
    info = Path(path).lstat()
    if not stat.S_ISREG(info.st_mode):
        raise ValueError('Input must be a regular local file, not a symbolic link')
    if info.st_size > MAX_FILE_BYTES:
        raise ValueError('Input file exceeds 32 GiB')
    return stamp(info)


class BoundedLines:
    """Limit physical lines and combined quoted records before CSV allocation."""
    def __init__(self, stream):
        self.stream = stream
        self.remaining = MAX_RECORD_CHARS

    def __iter__(self):
        return self

    def __next__(self):
        line = self.stream.readline(self.remaining + 1)
        if not line:
            raise StopIteration
        self.remaining -= len(line)
        if self.remaining < 0:
            raise ValueError('CSV record exceeds 65536 characters')
        return line

    def records(self):
        reader = csv.reader(self, strict=True)
        while True:
            self.remaining = MAX_RECORD_CHARS
            try:
                row = next(reader)
            except StopIteration:
                return
            yield reader.line_num, row


def aggregate(path, keys, metric, scale, max_groups, expected_stamp):
    groups = {}
    rows = 0
    with Path(path).open('r', encoding='utf-8-sig', newline='') as f:
        before = stamp(os.fstat(f.fileno()))
        if before[2] != expected_stamp[2] or input_stamp(path) != expected_stamp:
            raise ValueError('Input changed before reading')
        reader = BoundedLines(f).records()
        _, header = next(reader, (0, []))
        if not header or any(not x.strip() for x in header) or len(set(header)) != len(header):
            raise ValueError('Missing, blank or duplicate CSV header')
        if len(header) > 256 or any(len(x) > 128 for x in header):
            raise ValueError('CSV header exceeds column limits')
        if not all(x in header for x in [*keys, metric]):
            raise ValueError('Required column absent')
        indices = [header.index(k) for k in keys]
        m = header.index(metric)
        for line_num, row in reader:
            if rows >= MAX_ROWS:
                raise ValueError('Row limit exceeded; no partial pass')
            if len(row) != len(header):
                raise ValueError(f'Wrong field count at line {line_num}')
            key = tuple(row[i] for i in indices)
            if any(not k.strip() for k in key):
                raise ValueError(f'Empty group key at line {line_num}')
            if sum(map(len, key)) > 256:
                raise ValueError(f'Group key exceeds 256 characters at line {line_num}')
            if key not in groups and len(groups) >= max_groups:
                raise ValueError('Group limit exceeded; no partial pass')
            try:
                value = units(row[m], scale)
            except ValueError as exc:
                raise ValueError(f'{exc} at line {line_num}') from None
            count, total = groups.get(key, (0, 0))
            groups[key] = (count + 1, total + value)
            rows += 1
        if stamp(os.fstat(f.fileno())) != before or input_stamp(path) != expected_stamp:
            raise ValueError('Input changed while reading')
    if not rows:
        raise ValueError('Header-only input cannot be reconciled')
    return rows, groups


def reconcile(source, target, *, keys, metric, scale=0, max_groups=100000):
    if not keys or any(not isinstance(k, str) or not k.strip() for k in keys) or len(keys) != len(set(keys)) or not metric or metric in keys:
        raise ValueError('Supply distinct nonempty key columns and a separate metric')
    if type(scale) is not int or not 0 <= scale <= 12:
        raise ValueError('Scale must be an integer from 0 to 12')
    if type(max_groups) is not int or not 1 <= max_groups <= 100000:
        raise ValueError('Group limit must be 1–100000 per input')
    if len(keys) > 8 or any(len(k) > 128 for k in [*keys, metric]):
        raise ValueError('Use at most eight key columns and names of at most 128 characters')
    source_stamp, target_stamp = input_stamp(source), input_stamp(target)
    source_rows, a = aggregate(source, keys, metric, scale, max_groups, source_stamp)
    target_rows, b = aggregate(target, keys, metric, scale, max_groups, target_stamp)
    if input_stamp(source) != source_stamp or input_stamp(target) != target_stamp:
        raise ValueError('Input changed during reconciliation')
    differences = []
    difference_count = 0
    for key in sorted(a.keys() | b.keys()):
        x, y = a.get(key), b.get(key)
        if x != y:
            difference_count += 1
            if len(differences) >= MAX_DIFFERENCES:
                continue
            def report(v):
                return None if v is None else {'rows': v[0], 'sum_scaled_integer': str(v[1])}
            differences.append({'key': list(key), 'source': report(x), 'target': report(y)})
    return {'schema': 'datarecon-0.1', 'status': 'FAIL' if differences else 'PASS',
            'keys': list(keys), 'metric': metric, 'scale': scale,
            'source_rows': source_rows, 'target_rows': target_rows,
            'source_groups': len(a), 'target_groups': len(b), 'differences': differences,
            'difference_count': difference_count, 'differences_truncated': difference_count > len(differences),
            'scope': 'group_counts_and_fixed_scale_sums_only'}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--version', action='version', version=VERSION)
    p.add_argument('source'); p.add_argument('target')
    p.add_argument('--key', action='append', required=True)
    p.add_argument('--metric', required=True)
    p.add_argument('--scale', type=int, default=0)
    p.add_argument('--max-groups', type=int, default=100000)
    args = p.parse_args()
    try:
        result = reconcile(args.source, args.target, keys=args.key, metric=args.metric,
                           scale=args.scale, max_groups=args.max_groups)
    except (ValueError, OSError, csv.Error) as exc:
        print(json.dumps({'status': 'ERROR', 'reason': str(exc)}, ensure_ascii=True))
        return 2
    print(json.dumps(result, ensure_ascii=True, indent=2))
    return 0 if result['status'] == 'PASS' else 1


if __name__ == '__main__':
    sys.exit(main())
