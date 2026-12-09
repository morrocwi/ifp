"""docs/FOR_PHYSICISTS.md answers four checks without claiming anything beyond version 0.1.0."""
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]


def _doc():
    path = ROOT / 'docs' / 'FOR_PHYSICISTS.md'
    if not path.exists():  # a mutation or package copy without the documents
        pytest.skip('docs/FOR_PHYSICISTS.md is not in this tree')
    return path.read_text(encoding='utf-8')


def _sections(text):
    parts = re.split(r'^## ', text, flags=re.M)[1:]
    return {p.splitlines()[0]: p for p in parts}


def test_there_is_one_section_per_check():
    heads = list(_sections(_doc()))
    assert len(heads) == 4
    for n, head in enumerate(heads, 1):
        assert head.startswith('Check %d:' % n), head


def test_each_section_says_what_is_not_delivered():
    for head, body in _sections(_doc()).items():
        assert re.search(r'not in 0\.1\.0|Not delivered|Not in 0\.1\.0', body, re.I), head


def test_the_evolution_check_states_no_rule_and_writes_no_equation():
    body = [b for h, b in _sections(_doc()).items() if h.startswith('Check 2:')][0]
    assert 'has no evolution rule' in body
    assert 'planned' in body
    assert '=' not in body
    assert not re.search(r'[0-9]\s*[-+*/^]\s*[0-9]|\\frac|\$', body)


def test_the_deflection_check_is_not_in_this_release():
    body = [b for h, b in _sections(_doc()).items() if h.startswith('Check 3:')][0]
    assert body.lstrip().split('\n', 1)[1].lstrip().startswith('Not in 0.1.0.')


def test_the_reproduce_command_and_last_line_are_the_ones_of_the_makefile_and_readme():
    doc = _doc()
    readme = (ROOT / 'README.md').read_text(encoding='utf-8')
    assert '```sh\nmake reproduce\n```' in doc and '```sh\nmake reproduce\n```' in readme
    assert 'REPRODUCED 7/7' in doc and 'REPRODUCED 7/7' in readme
    makefile = (ROOT / 'Makefile').read_text(encoding='utf-8')
    assert 'scripts/check_reproduced.py $(OUT) outputs' in makefile
    listed = re.findall(r'`outputs/([a-z_]+\.(?:txt|json))`', doc.split('## Check 2')[0])
    assert 'coverage_map.txt' in listed and len(listed) == 8
    compared = set(listed) - {'coverage_map.txt'}
    assert len(compared) == 7
    for name in compared:
        assert (ROOT / 'outputs' / name).is_file(), name


def test_the_readme_links_the_document():
    readme = (ROOT / 'README.md').read_text(encoding='utf-8')
    assert '[docs/FOR_PHYSICISTS.md](docs/FOR_PHYSICISTS.md)' in readme
    _doc()


def test_the_quoted_si_output_is_the_committed_output():
    doc = _doc()
    committed = ROOT / 'outputs' / 'si_interval.txt'
    if not committed.exists():
        pytest.skip('outputs/si_interval.txt is not in this tree')
    assert committed.read_text(encoding='utf-8') in doc
    assert 'long-horizon prediction is outside 0.1.0' in re.sub(r'\s+', ' ', doc).lower()

