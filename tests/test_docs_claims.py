"""The documentation states the unit check as a tested property and classes borrowed constructs.

Each test here fails on the text before the fix it guards.
"""
import importlib.util
import json
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]


def _read(name):
    path = ROOT / name
    if not path.exists():  # a mutation or package copy without the documents
        pytest.skip('%s is not in this tree' % name)
    return path.read_text(encoding='utf-8')


def test_the_unit_claim_is_a_tested_finite_diagnostic_with_counts():
    intro = re.sub(r'\s+', ' ', _read('README.md').split('## Install')[0])
    assert 'In the tests, mixing units or readers is refused' in intro
    assert 'a tested finite diagnostic, not a guarantee' in intro
    assert '729 ordered pairs' in intro and '258,000' not in intro
    assert 'IFP is a small Python library for exact rational arithmetic that checks units' in intro
    abstract = re.sub(r'\s+', ' ', _read('CITATION.cff'))
    assert 'a tested finite diagnostic, not a guarantee' in abstract
    assert 'Mixing units or readers is refused;' not in abstract


def _stats():
    _read('README.md')  # skips in a tree without the documents
    path = ROOT / 'outputs' / 'property_stats.json'
    if not path.exists():
        pytest.skip('outputs/property_stats.json is not in this tree')
    return json.loads(path.read_text(encoding='utf-8'))


def test_the_readme_quotes_the_measured_case_count_from_the_stats_file():
    stats = _stats()
    intro = re.sub(r'\s+', ' ', _read('README.md').split('## Install')[0])
    assert '{:,} cases per run'.format(stats['cases_per_run']) in intro
    assert '%d Hypothesis properties' % stats['properties'] in intro
    assert 'outputs/property_stats.json' in intro
    assert stats['failing_cases'] == 0


def test_two_properties_are_exhaustive_at_729_and_16_cases():
    stats = _stats()
    rows = {r['test']: r for r in stats['by_property']}
    assert sorted(stats['exhaustive_properties']) == ['test_merge_roles_laws', 'test_unit_parse_format_roundtrip']
    assert rows['test_unit_parse_format_roundtrip']['cases'] == 729
    assert rows['test_merge_roles_laws']['cases'] == 16
    assert sum(1 for r in rows.values() if r['exhaustive']) == 2
    intro = re.sub(r'\s+', ' ', _read('README.md').split('## Install')[0])
    assert 'exhaustive' in intro and 'at 729 and 16 cases' in intro


def test_the_stats_file_lists_every_property_of_the_tests_and_sums_correctly():
    stats = _stats()
    given = sum(len(re.findall(r'^@given\(', p.read_text(encoding='utf-8'), re.M))
                for p in (ROOT / 'tests').glob('test_*.py'))
    assert stats['properties'] == given == len(stats['by_property'])
    assert stats['cases_per_run'] == sum(r['cases'] for r in stats['by_property'])
    assert all(r['cases'] > 0 for r in stats['by_property'])


def _stats_script():
    path = ROOT / 'scripts' / 'property_stats.py'
    if not path.exists():
        pytest.skip('scripts/property_stats.py is not in this tree')
    spec = importlib.util.spec_from_file_location('scripts.property_stats', path)
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


STATS_LOG = (
    '  - 3 passing, 0 failing, and 0 invalid test cases\n'  # before any header: ignored
    '  - Stopped because ignored\n'
    '...\n=== Hypothesis Statistics ===\n'
    'tests/test_a.py::test_x:\n\n  - during generate phase (1 seconds):\n'
    '    - Typical runtimes: ~ 1 ms\n'
    '    - 10 passing, 1 failing, and 2 invalid test cases\n\n  - Stopped because settings.max_examples=10\n\n'
    'tests/test_a.py::test_y[3]:\n\n  - during generate phase (1 seconds):\n'
    '    - 7 passing, 0 failing, and 0 invalid test cases\n\n  - Stopped because nothing left to do\n\n'
    'tests/test_b.py::test_z:\n\n  - during reuse phase (0.00 seconds):\n'
    '    - 2 passing, 0 failing, and 1 invalid test cases\n'
    '  - during generate phase (1 seconds):\n'
    '    - 5 passing, 0 failing, and 4 invalid test cases\n\n  - Stopped because settings.max_examples=5\n\n'
    '12 passed in 1s\n')


def _row(file, test, cases, failing, stopped, exhaustive):
    return {'file': file, 'test': test, 'cases': cases, 'failing': failing,
            'stopped_because': stopped, 'exhaustive': exhaustive}


def test_the_stats_script_counts_cases_and_marks_exhaustive_runs():
    mod = _stats_script()
    props = mod.parse(STATS_LOG.splitlines())
    assert props == {
        'tests/test_a.py::test_x': {'passing': 10, 'failing': 1, 'invalid': 2,
                                    'stopped': 'settings.max_examples=10'},
        'tests/test_a.py::test_y[3]': {'passing': 7, 'failing': 0, 'invalid': 0,
                                       'stopped': 'nothing left to do'},
        'tests/test_b.py::test_z': {'passing': 7, 'failing': 0, 'invalid': 5,
                                    'stopped': 'settings.max_examples=5'},
    }
    assert mod.build(props) == {
        'source': 'pytest --hypothesis-show-statistics',
        'properties': 3,
        'cases_per_run': 25,
        'exhaustive_properties': ['test_y[3]'],
        'failing_cases': 1,
        'by_property': [
            _row('tests/test_a.py', 'test_x', 11, 1, 'settings.max_examples=10', False),
            _row('tests/test_a.py', 'test_y[3]', 7, 0, 'nothing left to do', True),
            _row('tests/test_b.py', 'test_z', 7, 0, 'settings.max_examples=5', False),
        ],
    }
    assert mod.EXHAUSTIVE == 'nothing left to do'


def test_the_stats_file_is_the_same_whatever_the_invalid_counts_or_the_seed(tmp_path):
    """Two runs differ in their invalid-case counts (a new random seed); the file must not."""
    import re as _re
    import subprocess
    import sys
    one, two = tmp_path / 'one.log', tmp_path / 'two.log'
    one.write_text(STATS_LOG, encoding='utf-8')
    two.write_text(_re.sub(r'(\d+) invalid', lambda m: '%d invalid' % (int(m.group(1)) + 37), STATS_LOG),
                   encoding='utf-8')
    assert one.read_text() != two.read_text()
    script = str(ROOT / 'scripts' / 'property_stats.py')
    outs = [subprocess.run([sys.executable, '-I', script, str(p)], capture_output=True, check=True).stdout
            for p in (one, two)]
    assert outs[0] == outs[1]
    assert b'invalid' not in outs[0]


def test_the_committed_stats_file_has_no_seed_dependent_field():
    stats = _stats()
    for row in stats['by_property']:
        assert set(row) == {'file', 'test', 'cases', 'failing', 'stopped_because', 'exhaustive'}


@pytest.mark.parametrize('summary', ['12 passed in 1s', '1 failed, 2 passed in 1s', '2 error in 1s',
                                     '3 skipped in 1s', '=== 1 failed, 2 passed in 1s ==='])
def test_the_stats_script_strips_only_the_statistics_section(summary):
    mod = _stats_script()
    log = ['...', '=== Hypothesis Statistics ===', 'tests/a.py::t:', '', '  - 1 passing', '', summary, 'tail']
    assert mod.strip(log) == ['...', summary, 'tail']
    plain = ['...', '=== other header ===', 'Hypothesis Statistics', summary]
    assert mod.strip(plain) == plain
    assert mod.strip([]) == []


def test_the_stats_script_main_writes_json_and_the_stripped_log(tmp_path, capsys):
    mod = _stats_script()
    first, second = tmp_path / 'one.log', tmp_path / 'two.log'
    first.write_text(STATS_LOG.split('tests/test_b.py')[0], encoding='utf-8')
    second.write_text('=== Hypothesis Statistics ===\n' + 'tests/test_b.py' + STATS_LOG.split('tests/test_b.py')[1],
                      encoding='utf-8')
    mod.main([str(first), str(second)])
    out = capsys.readouterr().out
    assert out.endswith('}\n') and '\n "cases_per_run": 25,\n' in out
    assert json.loads(out) == mod.build(mod.parse(STATS_LOG.splitlines()))
    assert out.index('"by_property"') < out.index('"cases_per_run"') < out.index('"source"')  # sorted keys
    mod.main(['--strip', str(first)])
    assert capsys.readouterr().out == ('  - 3 passing, 0 failing, and 0 invalid test cases\n'
                                       '  - Stopped because ignored\n...\n')


def test_the_stats_script_runs_as_a_program(tmp_path):
    import subprocess
    import sys
    log = tmp_path / 'x.log'
    log.write_text(STATS_LOG, encoding='utf-8')
    run = subprocess.run([sys.executable, '-I', str(ROOT / 'scripts' / 'property_stats.py'), str(log)],
                         capture_output=True, text=True, check=True)
    assert json.loads(run.stdout)['cases_per_run'] == 25
    run = subprocess.run([sys.executable, '-I', str(ROOT / 'scripts' / 'property_stats.py'), '--strip', str(log)],
                         capture_output=True, text=True, check=True)
    assert run.stdout.splitlines()[-1] == '12 passed in 1s'
    assert 'Hypothesis Statistics' not in run.stdout


def test_known_limit_torque_and_energy_share_one_dimension():
    from ifp.dimensions import dimension
    assert dimension('N') * dimension('m') == dimension('J')


def test_a_quantity_in_a_set_of_bare_numbers_answers_false():
    from ifp import TICK, Quantity
    q = Quantity(1, TICK, 'r', 'MEASURED', 's')
    assert (q in {1}) is False and (1 in {q}) is False
    assert (q in {(1, 'Tick')}) is False


def test_no_irrational_constant_or_complex_number_in_the_sources():
    for path in sorted((ROOT / 'src' / 'ifp').glob('*.py')):
        text = path.read_text(encoding='utf-8')
        assert not re.search(r'\bmath\.(pi|e|tau|sqrt|exp|log\w*)\b|\bcmath\b|\bcomplex\(|\bimport numpy', text), path.name
        for name in re.findall(r'^from math import (.+)$', text, re.M):
            assert {n.strip() for n in name.split(',')} <= {'ceil', 'floor', 'isqrt', 'isfinite'}, path.name


def test_the_coq_files_hold_nine_closed_statements():
    texts = [_read('coq/SI_bounds.v'), _read('coq/SI_feasible.v')]
    assert sum(len(re.findall(r'^(?:Theorem|Lemma)\s', t, re.M)) for t in texts) == 9
    for t in texts:
        assert not re.search(r'\b(Admitted|Axiom|Parameter|Hypothesis)\b', re.sub(r'\(\*.*?\*\)', '', t, flags=re.S))


def test_borrowed_constructs_use_the_four_declared_classes():
    text = _read('README.md').split('## Borrowed constructs')[1].split('## Tests')[0]
    rows = [r.split('|')[1:4] for r in text.splitlines() if r.startswith('| ') and '---' not in r]
    header, body = rows[0], rows[1:]
    assert [h.strip() for h in header] == ['Construct', 'Class', 'How it is used']
    classes = {r[1].strip() for r in body}
    assert classes == {'comparator', 'translate', 'discuss', 'reject'}
    names = ' '.join(r[0] for r in body)
    for needed in ('SI unit labels', 'IEEE-754', 'Interval arithmetic', 'Berlekamp-Massey',
                   'Hankel', 'Graph Laplacian', 'Lorentz'):
        assert needed in names, needed
    assert 'ifp.landscape.laplacian' in names
    assert 'tool' not in classes and 'translation label' not in classes
