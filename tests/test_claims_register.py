"""The claims register lists every claim with its place, its evidence, a tier and a status.

Every place, quotation and evidence entry it lists must exist, so the register
cannot drift from the README, the citation abstract, the tests or the outputs.
"""
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
TIERS = {'exact', 'finite_diagnostic', 'comparator', 'PROPOSAL'}
STATUSES = {'tested', 'open', 'not shipped', 'known limit', 'declared choice', 'cited, not checked here'}


def _register():
    path = ROOT / 'docs' / 'CLAIMS.md'
    if not path.exists():  # a mutation or package copy without the documents
        pytest.skip('docs/CLAIMS.md is not in this tree')
    rows = []
    for line in path.read_text(encoding='utf-8').splitlines():
        if not line.startswith('| ') or set(line) <= set('|- '):
            continue
        cells = [c.strip() for c in line.strip().strip('|').split(' | ')]
        if cells[0] == 'Claim':
            assert cells == ['Claim', 'Where it appears', 'Evidence', 'Tier', 'Status']
            continue
        assert len(cells) == 5, line
        rows.append(cells)
    return rows


def _lines(name):
    return (ROOT / name).read_text(encoding='utf-8').splitlines()


def _norm(text):
    return re.sub(r'\s+', ' ', text)


def _places(cell):
    out = []
    for m in re.finditer(r'`([^`:]+):(\d+)(?:-(\d+))?`', cell):
        out.append((m.group(1), int(m.group(2)), int(m.group(3) or m.group(2))))
    return out


def test_the_register_has_rows_and_the_exact_columns():
    assert len(_register()) >= 40


def test_every_row_has_a_known_tier_and_status():
    for claim, where, evidence, tier, status in _register():
        assert tier in TIERS, (claim, tier)
        assert status in STATUSES, (claim, status)
        assert where and evidence and claim


def test_every_place_exists_and_contains_the_quoted_claim():
    for claim, where, evidence, tier, status in _register():
        places = _places(where)
        assert places, (claim, where)
        quote = re.search(r'"([^"]+)"', claim)
        assert quote, 'a claim must quote its words: %s' % claim
        found = False
        for name, first, last in places:
            lines = _lines(name)
            assert 1 <= first <= last <= len(lines), (name, first, last)
            if _norm(quote.group(1)) in _norm(' '.join(lines[first - 1:last])):
                found = True
        assert found, 'quotation not found at its place: %s' % claim


def test_every_evidence_file_and_test_exists():
    count = 0
    for claim, where, evidence, tier, status in _register():
        items = re.findall(r'`([^`]+)`', evidence)
        assert items, (claim, evidence)
        for item in items:
            count += 1
            path, _, test = item.partition('::')
            f = ROOT / path
            assert f.is_file(), 'missing evidence file %s for: %s' % (path, claim)
            if test:
                assert path.startswith('tests/') and path.endswith('.py'), item
                text = f.read_text(encoding='utf-8')
                assert re.search(r'^\s*(async )?def %s\(' % re.escape(test), text, re.M), \
                    'missing test %s in %s' % (test, path)
    assert count >= 80


def test_every_section_of_the_documents_is_covered_by_a_row():
    cited = {}
    for claim, where, evidence, tier, status in _register():
        for name, first, last in _places(where):
            cited.setdefault(name, set()).update(range(first, last + 1))
    readme = _lines('README.md')
    heads = [i + 1 for i, line in enumerate(readme) if line.startswith('## ')]
    ends = heads[1:] + [len(readme) + 1]
    for start, end in zip(heads, ends):
        title = readme[start - 1]
        if title in ('## Install', '## Cite and licence'):
            continue
        assert cited['README.md'] & set(range(start, end)), 'no register row for ' + title
    intro_end = heads[0]
    assert cited['README.md'] & set(range(1, intro_end)), 'no register row for the introduction'
    abstract_first = next(i + 1 for i, line in enumerate(_lines('CITATION.cff')) if line.startswith('abstract'))
    assert cited['CITATION.cff'] & set(range(abstract_first, abstract_first + 6)), 'no row for the abstract'


def _cited():
    cited = {}
    for claim, where, evidence, tier, status in _register():
        for name, first, last in _places(where):
            cited.setdefault(name, set()).update(range(first, last + 1))
    return cited


def test_every_changelog_bullet_has_a_row():
    cited = _cited().get('CHANGELOG.md', set())
    bullets = [i + 1 for i, line in enumerate(_lines('CHANGELOG.md')) if line.startswith('- ')]
    assert len(bullets) >= 13
    for n in bullets:
        assert n in cited, 'no register row for CHANGELOG.md line %d' % n


MODULES = ['__init__', '_cite', 'cone', 'dimensions', 'display', 'floatio', 'idm_core', 'io',
           'landscape', 'physical_readouts', 'quantity', 'result', 'si', 'signal', 'units', 'verify']


def test_the_package_holds_exactly_the_documented_modules():
    names = sorted(p.stem for p in (ROOT / 'src' / 'ifp').glob('*.py'))
    assert names == sorted(MODULES)


def _docstring_lines(module):
    import ast
    tree = ast.parse((ROOT / 'src' / 'ifp' / (module + '.py')).read_text(encoding='utf-8'))
    node = tree.body[0]
    assert isinstance(node, ast.Expr) and isinstance(node.value, ast.Constant), module
    return set(range(node.lineno, node.end_lineno + 1))


def test_every_module_docstring_has_a_row_and_each_row_cites_the_docstring():
    _register()  # skips in a tree without the documents
    cited = _cited()
    for module in MODULES:
        name = 'src/ifp/%s.py' % module
        doc = _docstring_lines(module)
        assert cited.get(name, set()) & doc, 'no register row for the docstring of ' + name
        assert cited[name] <= doc, 'a row of %s cites a place outside the module docstring' % name


COQ_NAMES = ['SI_bounds.intersection_membership', 'SI_bounds.disjoint_bounds_no_scale',
             'SI_feasible.si_row_iff', 'SI_feasible.si_max_le', 'SI_feasible.si_le_min',
             'SI_feasible.si_merge_iff', 'SI_feasible.si_overlap_point', 'SI_feasible.si_fold_iff',
             'SI_feasible.si_batch_iff']


def test_the_coq_row_names_every_theorem_and_each_is_closed():
    claims = ' '.join(r[0] for r in _register())
    listed = re.findall(r'SI_\w+\.\w+', claims)
    assert sorted(listed) == sorted(COQ_NAMES)
    total = 0
    for name in listed:
        module, _, stmt = name.partition('.')
        text = (ROOT / 'coq' / (module + '.v')).read_text(encoding='utf-8')
        m = re.search(r'^(Theorem|Lemma) %s\b(.*?)^Qed\.' % re.escape(stmt), text, re.M | re.S)
        assert m, 'no closed statement %s' % name
        assert 'Admitted' not in m.group(2)
        total += 1
    all_statements = sum(len(re.findall(r'^(?:Theorem|Lemma) ', (ROOT / 'coq' / (f + '.v')).read_text(encoding='utf-8'), re.M))
                         for f in ('SI_bounds', 'SI_feasible'))
    assert total == all_statements == 9


def test_the_register_cites_the_measured_case_count_file():
    rows = ' '.join(' '.join(r) for r in _register())
    assert 'outputs/property_stats.json' in rows
