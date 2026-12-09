"""Turn Hypothesis statistics logs into outputs/property_stats.json.

Usage::

    python scripts/property_stats.py LOG [LOG ...] > outputs/property_stats.json

Each LOG is the output of ``pytest --hypothesis-show-statistics``. The number of
generated cases of a property is its count of passing plus failing test cases.
Invalid cases (rejected by ``assume`` or a filter) are not counted and are not
written: Hypothesis draws a new random seed on every run, so that count differs
between runs, while the passing count does not. A property that stopped with
"nothing left to do" enumerated its whole input space and is marked exhaustive.
Nothing here is typed by hand: the totals are sums over what the logs say, and
the file is written without timings and without any seed-dependent number, so
two runs with the same example counts give a byte-identical file.
"""
import json
import re
import sys

HEAD = re.compile(r'^(tests/\S+?\.py)::(\S+):\s*$')
COUNTS = re.compile(r'^\s+- (\d+) passing, (\d+) failing, and (\d+) invalid test cases')
STOP = re.compile(r'^\s+- Stopped because (.+?)\s*$')
EXHAUSTIVE = 'nothing left to do'


def parse(lines):
    props = {}
    cur = None
    for line in lines:
        m = HEAD.match(line)
        if m:
            cur = props.setdefault(m.group(1) + '::' + m.group(2),
                                   {'passing': 0, 'failing': 0, 'invalid': 0, 'stopped': None})
            continue
        if cur is None:
            continue
        m = COUNTS.match(line)
        if m:
            cur['passing'] += int(m.group(1))
            cur['failing'] += int(m.group(2))
            cur['invalid'] += int(m.group(3))
            continue
        m = STOP.match(line)
        if m:
            cur['stopped'] = m.group(1)
    return props


def build(props):
    rows = []
    for key in sorted(props):
        p = props[key]
        path, name = key.split('::')
        rows.append({'file': path, 'test': name, 'cases': p['passing'] + p['failing'],
                     'failing': p['failing'],
                     'stopped_because': p['stopped'],
                     'exhaustive': p['stopped'] == EXHAUSTIVE})
    total = sum(r['cases'] for r in rows)
    return {
        'source': 'pytest --hypothesis-show-statistics',
        'properties': len(rows),
        'cases_per_run': total,
        'exhaustive_properties': sorted(r['test'] for r in rows if r['exhaustive']),
        'failing_cases': sum(r['failing'] for r in rows),
        'by_property': rows,
    }


SUMMARY = re.compile(r'^\d+ (passed|failed|error|skipped)|^=+ .*(passed|failed).* =+$')


def strip(lines):
    """Drop the statistics section, keep the rest of the pytest output."""
    out = []
    skipping = False
    for line in lines:
        if line.startswith('=') and 'Hypothesis Statistics' in line:
            skipping = True
        elif skipping and SUMMARY.match(line):
            skipping = False
        if not skipping:
            out.append(line)
    return out


def main(argv):
    if argv and argv[0] == '--strip':
        with open(argv[1], encoding='utf-8') as f:
            sys.stdout.write('\n'.join(strip(f.read().splitlines())) + '\n')
        return
    lines = []
    for path in argv:
        with open(path, encoding='utf-8') as f:
            lines.extend(f.read().splitlines())
    props = parse(lines)
    json.dump(build(props), sys.stdout, indent=1, sort_keys=True)
    sys.stdout.write('\n')


if __name__ == '__main__':
    main(sys.argv[1:])
