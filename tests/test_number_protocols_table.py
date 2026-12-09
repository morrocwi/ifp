"""Every row of the number-protocol table is run, and the document is the same table.

``tests/protocol_table.py`` is the single source. Each refused expression must
raise with a message that names the operation and the unit or units; each
supported expression must keep the unit; each interpreter row must raise. The
rows come from the same list that writes ``docs/NUMBER_PROTOCOLS.md``.
"""
import math
import operator
from pathlib import Path

import pytest

from ifp import Quantity
import protocol_table as table

CASES = [(i, expr) for i, row in enumerate(table.ROWS) for expr in row.exprs]
IDS = ['%d:%s' % (i, expr) for i, expr in CASES]


def _skip_if_missing(row, ns):
    if row.needs == 'numpy' and ns['np'] is None:
        pytest.skip('NumPy is not installed')
    if row.needs.startswith('math.') and not hasattr(math, row.needs[5:]):
        pytest.skip('%s needs a newer Python' % row.needs)


@pytest.mark.parametrize('index,expr', CASES, ids=IDS)
def test_every_row_of_the_table_holds(index, expr):
    row = table.ROWS[index]
    ns = table.namespace()
    _skip_if_missing(row, ns)
    if row.kind == 'supported':
        ns['r'] = eval(expr, ns)
        assert eval(row.check, ns), '%s gave %r' % (expr, ns['r'])
        return
    with pytest.raises(table.EXC if row.kind == 'refused' else Exception) as raised:
        eval(expr, ns)
    message = str(raised.value)
    if row.kind == 'refused':
        assert row.token in message, '%s: %r does not name %r' % (expr, message, row.token)
        for unit in row.units:
            assert unit in message, '%s: %r does not name the unit %r' % (expr, message, unit)


def test_the_document_is_the_rendered_table():
    path = Path(table.DOC)
    if not path.exists():  # a mutation or package copy without the documents
        pytest.skip('docs/NUMBER_PROTOCOLS.md is not in this tree')
    assert path.read_text(encoding='utf-8') == table.render()


def test_every_row_has_a_decision_and_a_reason_to_trust_it():
    seen = set()
    for row in table.ROWS:
        assert row.kind in ('supported', 'refused', 'interpreter')
        assert row.exprs, row.name
        assert (row.name, row.exprs) not in seen
        seen.add((row.name, row.exprs))
        if row.kind == 'supported':
            assert row.check and not row.units, row.name
        if row.kind == 'refused':
            assert row.units and not row.check, row.name


def test_every_numeric_special_method_is_a_row_and_is_defined_or_falls_back():
    in_rows = {d for row in table.ROWS for d in row.dunders}
    assert set(table.NUMERIC_DUNDERS) <= in_rows
    for name in table.NUMERIC_DUNDERS:
        assert (name in Quantity.__dict__) is (name not in table.NOT_DEFINED), name


def test_every_math_function_is_a_row():
    exprs = [e for row in table.ROWS if row.family == 'math' for e in row.exprs]
    for name in dir(math):
        if name.startswith('_') or not callable(getattr(math, name)):
            continue
        assert any(('math.%s(' % name) in e for e in exprs), name


def test_every_operator_function_is_a_row_or_has_a_reason():
    exprs = ' '.join(e for row in table.ROWS for e in row.exprs)
    for name in operator.__all__:
        if name in table.OPERATOR_EXEMPT:
            assert name not in table.OPERATOR_COVERED
        else:
            assert name in table.OPERATOR_COVERED and ('operator.%s(' % name) in exprs, name
    assert set(table.OPERATOR_EXEMPT) <= set(operator.__all__)


def test_the_hook_that_refuses_a_ufunc_agrees_with_real_numpy_when_it_is_installed():
    np = pytest.importorskip('numpy')
    q = table.namespace()['q']
    assert (np.int64(2) * q).value == 6
    with pytest.raises(TypeError, match='numpy sqrt to Tick'):
        np.sqrt(q)
    with pytest.raises(TypeError, match='numpy sum to Tick'):
        np.sum(q)
