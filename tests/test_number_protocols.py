"""Python number protocols that would drop the unit are refused, each naming the unit.

Decisions: ``%``, ``//``, ``divmod``, ``round``, ``math.*``, ``int``, ``float``,
``complex``, ``operator.index``, unary ``+`` and ``~``, a format spec and the
truth value are refused. ``q * 2``, ``q / 2``, ``q ** 2`` and unary minus keep
the unit and are supported. Every message text is asserted in full.
"""
import math
import operator

import pytest

from ifp import HOP, TICK, Quantity


def Qt(value=1, dim=TICK):
    return Quantity(value, dim, 'r', 'MEASURED', 's')


MOD = ('cannot apply %s to %s and %s: remainder and floor division are not '
       'defined for a Quantity (divide with / by a Quantity or an exact scalar)')
NUM = ('a Quantity is not a bare number; read .value (an exact Fraction) '
       'and name the unit yourself if you need the number')
INT = 'a bare int (no unit)'


def _text(fn, *args):
    with pytest.raises(TypeError) as e:
        fn(*args)
    return str(e.value)


@pytest.mark.parametrize('op,fn', [('%', operator.mod), ('//', operator.floordiv), ('divmod', divmod)])
def test_remainder_family_names_the_operation_and_both_sides(op, fn):
    q = Qt()
    assert _text(fn, q, 2) == MOD % (op, 'Tick', INT)
    assert _text(fn, 2, q) == MOD % (op, INT, 'Tick')
    assert _text(fn, q, Qt(2, HOP)) == MOD % (op, 'Tick', 'Hop')
    assert _text(fn, q, q) == MOD % (op, 'Tick', 'Tick')
    assert _text(fn, 1.5, q) == MOD % (op, 'a bare float (no unit)', 'Tick')


@pytest.mark.parametrize('name,fn', [
    ('int', int), ('float', float), ('complex', complex), ('index', operator.index),
    ('math.trunc', math.trunc), ('math.floor', math.floor), ('math.ceil', math.ceil)])
def test_conversions_name_the_operation_and_the_unit(name, fn):
    assert _text(fn, Qt()) == 'cannot apply %s to Tick: %s' % (name, NUM)
    assert _text(fn, Qt(1, HOP)) == 'cannot apply %s to Hop: %s' % (name, NUM)


@pytest.mark.parametrize('fn', [math.sqrt, math.exp, math.fsum])
def test_math_functions_reach_float_and_are_refused_with_the_unit(fn):
    arg = [Qt()] if fn is math.fsum else Qt()
    assert _text(fn, arg) == 'cannot apply float to Tick: %s' % NUM


def test_round_is_refused_with_and_without_digits():
    hint = 'rounding is not defined for a Quantity; use ifp.display.round_outward for an outward-rounded value'
    assert _text(round, Qt()) == 'cannot apply round to Tick: ' + hint
    assert _text(round, Qt(), 2) == 'cannot apply round to Tick: ' + hint


def test_unary_plus_and_invert_are_refused():
    assert _text(operator.pos, Qt()) == 'cannot apply unary + to Tick: not supported for a Quantity (it would change nothing)'
    assert _text(operator.invert, Qt()) == 'cannot apply ~ to Tick: bitwise invert is not defined for a Quantity'


def test_the_truth_value_is_refused_even_for_zero():
    expected = ('cannot apply bool to Tick: a Quantity has no truth value; compare it with a Quantity '
                'of the same unit, for example q == Quantity(0, ...)')
    for q in (Qt(0), Qt(1)):
        assert _text(bool, q) == expected
    with pytest.raises(TypeError):
        if Qt(0):
            pass
    with pytest.raises(TypeError):
        not Qt(0)


def test_a_format_spec_is_refused_and_the_empty_spec_is_str():
    q = Qt(3)
    assert _text(format, q, '.2f') == ("cannot apply format spec '.2f' to Tick: "
                                       "a Quantity is formatted with an empty spec only; use str(q)")
    assert format(q, '') == str(q) == '3 Tick [MEASURED, r]'
    assert '%s' % q == '{}'.format(q) == f'{q}' == '3 Tick [MEASURED, r]'


class _Called(BaseException):
    """Raised by a spy so that no ``except TypeError`` can swallow a bad call."""


def test_library_code_never_calls_the_refused_protocols_on_a_quantity(monkeypatch):
    """No internal path may call bool, format, float, int, index or complex on a Quantity.

    The refusals raise TypeError; if the library itself reached one while building
    a message or comparing, the error would be wrong or would loop. Each protocol is
    replaced by a spy that raises a BaseException, then a battery of ordinary
    operations and error paths runs. The recursion limit is lowered so that a
    loop would fail at once instead of stalling the run.
    """
    import sys
    from ifp import Hold, qsum

    def spy(name):
        def hook(self, *args):
            raise _Called(name)
        return hook

    for name in ('__bool__', '__format__', '__float__', '__int__', '__index__', '__complex__'):
        monkeypatch.setattr(Quantity, name, spy(name))
    old = sys.getrecursionlimit()
    sys.setrecursionlimit(300)
    try:
        a, b, z = Qt(3), Qt(5), Qt(0)
        h = Qt(2, HOP)
        assert (a + b).value == 8 and (a - b).value == -2 and (a * b).unit == 'Tick^2'
        assert (a / b).value == a.value / b.value and (a ** 2).value == 9 and (-a).value == -3
        assert (a == b) is False and (a == Qt(3)) is True and (a < b) is True
        assert sorted([b, a])[0] is a and min(a, b) is a and max(a, b) is b
        assert a in [a, b] and {a: 1}[a] == 1 and hash(a) == hash(Qt(3))
        assert qsum([a, b]).value == 8
        assert str(a) == '3 Tick [MEASURED, r]' and repr(a).startswith('Quantity(')
        for fn in (lambda: a + h, lambda: a / z, lambda: a + 1, lambda: 1 + a, lambda: a < 1,
                   lambda: a == h, lambda: qsum([a, h]), lambda: a ** 1.5, lambda: abs(a)):
            with pytest.raises((TypeError, Hold)):
                fn()
    finally:
        sys.setrecursionlimit(old)


def test_every_refusal_is_a_plain_type_error_not_a_recursion():
    """Each refusal returns its message at a shallow recursion depth."""
    import sys
    old = sys.getrecursionlimit()
    sys.setrecursionlimit(200)
    try:
        q = Qt(0)
        calls = [bool, int, float, complex, operator.index, round, math.trunc, math.floor,
                 math.ceil, operator.pos, operator.invert, abs, math.sqrt,
                 lambda x: format(x, '>10'), lambda x: x % 2, lambda x: 2 // x, lambda x: divmod(x, x)]
        for fn in calls:
            with pytest.raises(TypeError) as e:
                fn(q)
            assert 'Tick' in str(e.value)
    finally:
        sys.setrecursionlimit(old)


def test_supported_operations_keep_the_unit():
    q = Qt(3)
    assert ((q * 2).value, (q * 2).unit) == (6, 'Tick')
    assert ((2 * q).value, (2 * q).unit) == (6, 'Tick')
    assert ((q / 2).value, (q / 2).unit) == (q.value / 2, 'Tick')
    assert ((q ** 2).value, (q ** 2).unit) == (9, 'Tick^2')
    assert ((-q).value, (-q).unit) == (-3, 'Tick')
    assert (q == Qt(3)) is True
    assert (Qt(0) == Qt(0)) is True


MATRIX = 'matrix multiplication is not defined for a Quantity'
BITWISE = 'bitwise and shift operators are not defined for a Quantity'
MODULO = 'a modulus is not defined for a Quantity (use q ** n with an int n and no modulus)'


@pytest.mark.parametrize('sym,name,why', [
    ('@', 'matmul', MATRIX), ('&', 'and_', BITWISE), ('|', 'or_', BITWISE), ('^', 'xor', BITWISE),
    ('<<', 'lshift', BITWISE), ('>>', 'rshift', BITWISE)])
def test_matrix_bitwise_and_shift_operators_name_the_operation_and_both_sides(sym, name, why):
    fn = getattr(operator, name)
    inplace = getattr(operator, 'i' + name.rstrip('_'))
    text = 'cannot apply %s to %s and %s: ' + why
    q = Qt()
    for f in (fn, inplace):
        assert _text(f, q, 2) == text % (sym, 'Tick', INT)
        assert _text(f, 2, q) == text % (sym, INT, 'Tick')
        assert _text(f, q, Qt(2, HOP)) == text % (sym, 'Tick', 'Hop')
        assert _text(f, Qt(2, HOP), q) == text % (sym, 'Hop', 'Tick')
        assert _text(f, 1.5, q) == text % (sym, 'a bare float (no unit)', 'Tick')


def test_three_argument_pow_is_refused_with_the_unit():
    q = Qt()
    assert _text(pow, q, 2, 5) == 'cannot apply pow to Tick and %s: %s' % (INT, MODULO)
    assert _text(pow, q, 2, 0) == 'cannot apply pow to Tick and %s: %s' % (INT, MODULO)
    assert _text(q.__rpow__, 2, 5) == 'cannot apply pow to %s and Tick: %s' % (INT, MODULO)
    assert _text(q.__rpow__, 2) == ('bare number refused for **: cannot apply ** to %s and Tick; '
                                    'an exponent must be an int, not a Quantity' % INT)
    assert _text(pow, 2, q) == _text(q.__rpow__, 2)
    assert _text(pow, q, 1.5) == 'cannot apply ** to Tick: an integer exponent is required, got 1.5'
    assert q.__pow__(2, None).value == 1 and pow(q, 2).unit == 'Tick^2'


NP = ('cannot apply %s to %s: a Quantity is not a bare number; only multiplication '
      'or division by an exact integer scalar is defined')


class _Uf:
    def __init__(self, name):
        self.__name__ = name


class _BigInt(int):
    """An integer type that is not exactly int, like a NumPy integer."""


def test_numpy_hooks_name_the_ufunc_or_function_and_the_units():
    q, h = Qt(), Qt(2, HOP)
    assert _text(q.__array_ufunc__, _Uf('sqrt'), '__call__', q) == NP % ('numpy sqrt', 'Tick')
    assert _text(q.__array_ufunc__, _Uf('add'), '__call__', q, h) == NP % ('numpy add', 'Tick and Hop')
    assert _text(q.__array_ufunc__, _Uf('add'), 'reduce', q) == NP % ('numpy add.reduce', 'Tick')
    assert _text(q.__array_ufunc__, 'odd', '__call__', q) == NP % ('numpy odd', 'Tick')
    assert _text(q.__array_function__, _Uf('sum'), (), (q,), {}) == NP % ('numpy sum', 'Tick')
    assert _text(q.__array_function__, _Uf('dot'), (), (q, h), {}) == NP % ('numpy dot', 'Tick and Hop')
    assert _text(q.__array_function__, 'odd', (), [q, 3, 'x'], {}) == NP % ('numpy odd', 'Tick')
    assert _text(q.__array_function__, _Uf('sum'), (), q, {}) == NP % ('numpy sum', 'Tick')
    assert _text(q.__array_function__, _Uf('sum'), (), 5, {}) == NP % ('numpy sum', '')


def test_numpy_scalar_multiplication_and_division_keep_the_unit_and_everything_else_is_refused():
    q = Qt(3)
    uf = _Uf
    for name in ('multiply',):
        for a, b in ((q, 2), (2, q), (q, _BigInt(2)), (_BigInt(2), q)):
            r = q.__array_ufunc__(uf(name), '__call__', a, b)
            assert (r.value, r.unit) == (6, 'Tick')
    for name in ('divide', 'true_divide'):
        r = q.__array_ufunc__(uf(name), '__call__', q, _BigInt(2))
        assert (r.value, r.unit) == (q.value / 2, 'Tick')
    refused = [('multiply', '__call__', (q, 1.5), {}), ('multiply', '__call__', (q, True), {}),
               ('multiply', '__call__', (q, q), {}), ('multiply', '__call__', (Qt(), 2), {}),
               ('multiply', '__call__', (2, Qt()), {}), ('multiply', '__call__', (q, 2, 3), {}),
               ('multiply', '__call__', (q,), {}), ('multiply', 'reduce', (q, 2), {}),
               ('multiply', '__call__', (q, 2), {'out': None}),
               ('divide', '__call__', (2, q), {}), ('divide', '__call__', (q, 1.5), {}),
               ('divide', '__call__', (Qt(), 2), {}), ('divide', '__call__', (q, 2), {'where': True}),
               ('divide', 'reduce', (q, 2), {}), ('add', '__call__', (q, 2), {})]
    for name, method, inputs, kwargs in refused:
        with pytest.raises(TypeError, match='cannot apply numpy'):
            q.__array_ufunc__(uf(name), method, *inputs, **kwargs)
