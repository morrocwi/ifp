"""The one source of the number-protocol table.

``docs/NUMBER_PROTOCOLS.md`` is generated from :data:`ROWS` (run this file as a
program to write it) and ``test_number_protocols_table.py`` iterates the same
rows, so the document and the tests cannot drift.

Every row is one Python operator, builtin, ``math`` function, format protocol or
NumPy entry point applied to a Quantity. Its decision is one of:

* ``supported``: it keeps the unit; ``check`` is a Python expression over the
  result ``r`` that must hold (usually an exact unit name).
* ``refused``: it raises, and the message names the operation (``token``) and
  the unit or units (``units``).
* ``interpreter``: the Python interpreter, the standard library or NumPy raises
  before any Quantity code runs, with its own message that the library cannot
  change; the row only asserts that it raises.

Expressions are evaluated with the names in :func:`namespace`: ``q`` (3 Tick),
``t`` (2 Tick, same reader), ``h`` (2 Hop), ``z`` (0 Tick) and the modules.
"""
import math
import operator
import statistics
import sys
import types
from collections import namedtuple
from decimal import Decimal
from fractions import Fraction
from pathlib import Path

from ifp import HOP, TICK, Hold, Quantity

Row = namedtuple('Row', 'family name exprs kind token units check dunders note needs')

EXC = (TypeError, Hold)
DOC = Path(__file__).resolve().parents[1] / 'docs' / 'NUMBER_PROTOCOLS.md'


def namespace():
    ns = {'q': Quantity(3, TICK, 'r', 'MEASURED', 's'),
          't': Quantity(2, TICK, 'r', 'MEASURED', 's'),
          'h': Quantity(2, HOP, 'r', 'MEASURED', 's'),
          'z': Quantity(0, TICK, 'r', 'MEASURED', 's'),
          'math': math, 'operator': operator, 'statistics': statistics,
          'Fraction': Fraction, 'Decimal': Decimal,
          'UF': lambda name: types.SimpleNamespace(__name__=name)}
    try:
        import numpy
    except ImportError:
        numpy = None
    ns['np'] = numpy
    return ns


def S(family, name, exprs, check, dunders=(), note='', needs=''):
    return Row(family, name, tuple(exprs), 'supported', '', (), check, tuple(dunders), note, needs)


def R(family, name, exprs, token, units=('Tick',), dunders=(), note='', needs=''):
    return Row(family, name, tuple(exprs), 'refused', token, tuple(units), '', tuple(dunders), note, needs)


def I(family, name, exprs, dunders=(), note='', needs=''):  # noqa: E743
    return Row(family, name, tuple(exprs), 'interpreter', '', (), '', tuple(dunders), note, needs)


ROWS = []

# --- binary operators that drop or invent a unit: refused ---------------------------------
_REFUSED_BINARY = [
    ('%', 'mod', 'imod', 'mod'), ('//', 'floordiv', 'ifloordiv', 'floordiv'),
    ('@', 'matmul', 'imatmul', 'matmul'), ('&', 'and_', 'iand', 'and'),
    ('|', 'or_', 'ior', 'or'), ('^', 'xor', 'ixor', 'xor'),
    ('<<', 'lshift', 'ilshift', 'lshift'), ('>>', 'rshift', 'irshift', 'rshift')]
for _sym, _f, _i, _d in _REFUSED_BINARY:
    _dun = ('__%s__' % _d, '__r%s__' % _d, '__i%s__' % _d)
    ROWS.append(R('operator', 'x %s y, one unit' % _sym,
                  ['operator.%s(q, 2)' % _f, 'operator.%s(2, q)' % _f, 'operator.%s(q, t)' % _f,
                   'operator.%s(1.5, q)' % _f, 'operator.%s(q, 2)' % _i, 'operator.%s(2, q)' % _i],
                  _sym, ('Tick',), _dun,
                  'in-place forms fall back to the binary dunder; no __i%s__ is defined' % _d))
    ROWS.append(R('operator', 'x %s y, two units' % _sym,
                  ['operator.%s(q, h)' % _f, 'operator.%s(h, q)' % _f, 'operator.%s(q, h)' % _i],
                  _sym, ('Tick', 'Hop'), _dun))
ROWS.append(R('builtin', 'divmod(x, y)', ['divmod(q, 2)', 'divmod(2, q)', 'divmod(q, t)', 'divmod(1.5, q)'],
              'divmod', ('Tick',), ('__divmod__', '__rdivmod__')))
ROWS.append(R('builtin', 'divmod(x, y), two units', ['divmod(q, h)', 'divmod(h, q)'],
              'divmod', ('Tick', 'Hop'), ('__divmod__', '__rdivmod__')))

# --- arithmetic that keeps the unit ------------------------------------------------------
ROWS += [
    S('operator', 'x + y, same unit', ['operator.add(q, t)', 'q + t', 'operator.iadd(q, t)'],
      "r.unit == 'Tick' and r.value == 5", ('__add__', '__iadd__')),
    S('operator', 'x - y, same unit', ['operator.sub(q, t)', 'q - t', 'operator.isub(q, t)'],
      "r.unit == 'Tick' and r.value == 1", ('__sub__', '__isub__')),
    S('operator', 'x * exact scalar', ['operator.mul(q, 2)', 'operator.mul(2, q)', 'operator.imul(q, 2)'],
      "r.unit == 'Tick' and r.value == 6", ('__mul__', '__rmul__', '__imul__')),
    S('operator', 'x * y, same unit', ['operator.mul(q, t)'], "r.unit == 'Tick^2' and r.value == 6",
      ('__mul__',), 'the dimension exponents add'),
    S('operator', 'x * y, two units', ['operator.mul(q, h)'], "r.unit == 'Tick*Hop'", ('__mul__',),
      'the dimension exponents add'),
    S('operator', 'x / exact scalar', ['operator.truediv(q, 2)', 'operator.itruediv(q, 2)'],
      "r.unit == 'Tick' and r.value == Fraction(3, 2)", ('__truediv__', '__itruediv__')),
    S('operator', 'x / y, same unit', ['operator.truediv(q, t)'], "r.unit == '1' and r.value == Fraction(3, 2)",
      ('__truediv__',), 'the dimension exponents subtract'),
    S('operator', 'x / y, two units', ['operator.truediv(q, h)'], "r.unit == 'Tick*Hop^-1'", ('__truediv__',),
      'the dimension exponents subtract'),
    S('operator', 'x ** int', ['operator.pow(q, 2)', 'operator.ipow(q, 2)', 'pow(q, 2)', 'q ** 2'],
      "r.unit == 'Tick^2' and r.value == 9", ('__pow__', '__ipow__')),
    S('operator', '-x', ['operator.neg(q)', '-q'], "r.unit == 'Tick' and r.value == -3", ('__neg__',)),
    S('operator', 'x == y, x != y, same unit', ['operator.eq(q, t)', 'operator.ne(q, t)', 'q == q'],
      'isinstance(r, bool)', ('__eq__', '__ne__')),
    S('operator', 'x < y, x <= y, x > y, x >= y, same unit',
      ['operator.lt(q, t)', 'operator.le(q, t)', 'operator.gt(q, t)', 'operator.ge(q, t)'],
      'isinstance(r, bool)', ('__lt__', '__le__', '__gt__', '__ge__')),
    S('builtin', 'hash(x)', ['hash(q)'], 'r == hash(t)',
      ('__hash__',), 'one constant, so that it agrees with ==; a poor dictionary key'),
    S('builtin', 'min, max, sorted', ['min(q, t)', 'max(q, t)', 'sorted([q, t])[0]'], "r.unit == 'Tick'"),
    S('builtin', 'sum(items, start=Quantity)', ['sum([q, t], z)'], "r.unit == 'Tick' and r.value == 5"),
    S('math', 'math.prod', ['math.prod([q])', 'math.prod([q, t])'], "r.unit in ('Tick', 'Tick^2')"),
    S('format', 'str, f-string with an empty spec',
      ['str(q)', "f'{q}'", "format(q, '')", "'%s' % q", "'{}'.format(q)"],
      "r == '3 Tick [MEASURED, r]'", ('__str__', '__format__')),
    S('format', 'repr', ['repr(q)', "'%r' % q"], "r.startswith('Quantity(') and 'powers=(0, 1, 0)' in r",
      ('__repr__',)),
    S('builtin', 'statistics.median of two', ['statistics.median([q, t])'],
      "r.unit == 'Tick' and r.value == Fraction(5, 2)", (), 'it adds and divides by 2, both supported'),
]

# --- arithmetic with a bare number or a dimension mismatch: refused -----------------------
ROWS += [
    R('operator', 'x + y or x - y with a bare number',
      ['operator.add(q, 2)', 'operator.add(2, q)', 'operator.sub(q, 2)', 'operator.sub(2, q)',
       'operator.iadd(2, q)', 'operator.isub(2, q)'],
      'bare number refused', ('Tick',), ('__add__', '__radd__', '__sub__', '__rsub__')),
    R('operator', 'x * y or x / y with a bare float', ['operator.mul(q, 1.5)', 'operator.truediv(q, 1.5)'],
      'bare number refused', ('Tick',), ('__mul__', '__truediv__')),
    R('operator', 'bare / x', ['operator.truediv(2, q)'], '/', ('Tick',), ('__rtruediv__',)),
    R('operator', 'x ** non-int', ['operator.pow(q, 1.5)', 'operator.pow(q, q)'], '**', ('Tick',), ('__pow__',)),
    R('operator', 'base ** x', ['operator.pow(2, q)', 'pow(2, q)'], '**', ('Tick',), ('__rpow__',)),
    R('builtin', 'pow(x, y, modulus)', ['pow(q, 2, 5)'], 'pow', ('Tick',), ('__pow__',),
      'a three-argument pow is refused with the unit'),
    I('builtin', 'pow(base, x, modulus), bare base', ['pow(2, q, 5)'], ('__rpow__',),
      'CPython never calls __rpow__ for three arguments; its own message names the types only'),
    R('operator', 'x + y, two units', ['operator.add(q, h)', 'operator.add(h, q)', 'operator.iadd(q, h)'], '+',
      ('Tick', 'Hop'), ('__add__',), 'a Hold (a ValueError) naming both units'),
    R('operator', 'x - y, two units', ['operator.sub(q, h)', 'operator.sub(h, q)', 'operator.isub(q, h)'], '-',
      ('Tick', 'Hop'), ('__sub__',), 'a Hold naming both units'),
    R('operator', 'x == y, two units', ['operator.eq(q, h)', 'operator.ne(q, h)'], '==',
      ('Tick', 'Hop'), ('__eq__', '__ne__'), 'a Hold naming both units, never False'),
    R('operator', 'x < y, two units', ['operator.lt(q, h)'], '<', ('Tick', 'Hop'), ('__lt__',),
      'a Hold naming both units'),
    R('operator', 'x <= y, two units', ['operator.le(q, h)'], '<=', ('Tick', 'Hop'), ('__le__',),
      'a Hold naming both units'),
    R('operator', 'x > y, two units', ['operator.gt(q, h)'], '>', ('Tick', 'Hop'), ('__gt__',),
      'a Hold naming both units'),
    R('operator', 'x >= y, two units', ['operator.ge(q, h)'], '>=', ('Tick', 'Hop'), ('__ge__',),
      'a Hold naming both units'),
    R('operator', 'abs(x)', ['operator.abs(q)', 'abs(q)'], 'abs', ('Tick',), ('__abs__',)),
    R('operator', '+x', ['operator.pos(q)', '+q'], 'unary +', ('Tick',), ('__pos__',)),
    R('operator', '~x', ['operator.inv(q)', 'operator.invert(q)', '~q'], '~', ('Tick',), ('__invert__',)),
    R('operator', 'index(x)', ['operator.index(q)', '[1, 2][q]', '[1, 2][q:]', 'range(q)', 'bin(q)', 'hex(q)',
                                'oct(q)', 'chr(q)'],
      'index', ('Tick',), ('__index__',)),
    R('operator', 'truth(x), not x, x and y, x or y, conditional, any, all, filter',
      ['operator.truth(q)', 'operator.not_(q)', '(not q)', '(q and 1)', '(q or 1)', '(1 if q else 2)',
       'any([q])', 'all([q])', 'list(filter(None, [q]))', 'bool(q)', 'bool(z)'],
      'bool', ('Tick',), ('__bool__',)),
]

# --- rounding and conversion: refused ----------------------------------------------------
ROWS += [
    R('builtin', 'round(x), round(x, n)', ['round(q)', 'round(q, 2)', 'round(q, None)'], 'round', ('Tick',),
      ('__round__',)),
    R('builtin', 'int(x)', ['int(q)'], 'int', ('Tick',), ('__int__',)),
    R('builtin', 'float(x)', ['float(q)', "'%f' % q", 'statistics.fmean([q])'], 'float', ('Tick',), ('__float__',)),
    R('builtin', 'complex(x)', ['complex(q)'], 'complex', ('Tick',), ('__complex__',)),
    R('builtin', 'format(x, spec)', ["format(q, '.2f')", "format(q, '>20')", "f'{q:d}'", "'{:x}'.format(q)",
                                     "format(q, 'e')"],
      'format spec', ('Tick',), ('__format__',)),
    R('math', 'math.trunc', ['math.trunc(q)'], 'math.trunc', ('Tick',), ('__trunc__',)),
    R('math', 'math.floor', ['math.floor(q)'], 'math.floor', ('Tick',), ('__floor__',)),
    R('math', 'math.ceil', ['math.ceil(q)'], 'math.ceil', ('Tick',), ('__ceil__',)),
]

# --- the math module: every function ------------------------------------------------------
_MATH_FLOAT_ONE = ['acos', 'acosh', 'asin', 'asinh', 'atan', 'atanh', 'cbrt', 'cos', 'cosh', 'degrees', 'erf',
                   'erfc', 'exp', 'exp2', 'expm1', 'fabs', 'frexp', 'gamma', 'isfinite', 'isinf', 'isnan',
                   'lgamma', 'log', 'log10', 'log1p', 'log2', 'modf', 'radians', 'sin', 'sinh', 'sqrt', 'tan',
                   'tanh', 'ulp']
_MATH_FLOAT_TWO = ['atan2', 'copysign', 'fmod', 'hypot', 'isclose', 'nextafter', 'pow', 'remainder']
_MATH_INDEX_ONE = ['factorial', 'isqrt']
_MATH_INDEX_TWO = ['comb', 'perm', 'gcd', 'lcm']
for _n in _MATH_FLOAT_ONE:
    ROWS.append(R('math', 'math.' + _n, ['math.%s(q)' % _n], 'float', ('Tick',), ('__float__',)))
for _n in _MATH_FLOAT_TWO:
    ROWS.append(R('math', 'math.' + _n, ['math.%s(q, 1)' % _n, 'math.%s(1, q)' % _n, 'math.%s(q, t)' % _n],
                  'float', ('Tick',), ('__float__',)))
for _n in _MATH_INDEX_ONE:
    ROWS.append(R('math', 'math.' + _n, ['math.%s(q)' % _n], 'index', ('Tick',), ('__index__',)))
for _n in _MATH_INDEX_TWO:
    ROWS.append(R('math', 'math.' + _n, ['math.%s(q, 1)' % _n, 'math.%s(1, q)' % _n, 'math.%s(q, t)' % _n],
                  'index', ('Tick',), ('__index__',)))
ROWS += [
    R('math', 'math.ldexp(x, i)', ['math.ldexp(q, 1)', 'math.ldexp(q, t)'], 'float', ('Tick',), ('__float__',)),
    I('math', 'math.ldexp(f, x), Quantity exponent', ['math.ldexp(1, q)'], (),
      'the C code checks for an int before it reaches __index__'),
    R('math', 'math.log(x, base)', ['math.log(q, 2)', 'math.log(2, q)'], 'float', ('Tick',), ('__float__',)),
    R('math', 'math.dist, math.fsum', ['math.dist([q], [q])', 'math.fsum([q])'], 'float', ('Tick',),
      ('__float__',)),
    R('math', 'math.sumprod (3.12+)', ['math.sumprod([q], [q])'], '+', ('Tick^2',), ('__add__',),
      'starts from an int 0, which is a bare number', 'math.sumprod'),
    R('math', 'math.fma (3.13+)', ['math.fma(q, q, q)'], 'float', ('Tick',), ('__float__',), '', 'math.fma'),
]

# --- standard library and interpreter conversions the library cannot reach -----------------
ROWS += [
    I('stdlib', "'%d' % x, '%i' % x, '%x' % x", ["'%d' % q", "'%i' % q", "'%x' % q"], (),
      'the %-format machinery raises its own TypeError'),
    I('stdlib', 'bytes(x), bytearray(x)', ['bytes(q)', 'bytearray(q)'], (),
      'the buffer protocol is tried before __index__'),
    I('stdlib', 'Fraction(x), Decimal(x)', ['Fraction(q)', 'Decimal(q)'], (),
      'the constructors test for their own number types'),
    I('stdlib', 'statistics.mean', ['statistics.mean([q])'],
      (), 'statistics converts to a ratio itself'),
]

# --- NumPy: a Quantity operand only; arrays that hold Quantities are NumPy's own ----------
_NP = 'numpy'
ROWS += [
    R('numpy', '__array_ufunc__, any ufunc (stand-in object)',
      ["q.__array_ufunc__(UF('sqrt'), '__call__', q)", "q.__array_ufunc__(UF('add'), '__call__', q, t)",
       "q.__array_ufunc__(UF('floor'), '__call__', q)", "q.__array_ufunc__(UF('multiply'), '__call__', q, q)"],
      'numpy ', ('Tick',), ('__array_ufunc__',),
      'a ufunc on a Quantity names the ufunc and the units'),
    R('numpy', '__array_ufunc__, reduce, accumulate (stand-in object)',
      ["q.__array_ufunc__(UF('add'), 'reduce', q)", "q.__array_ufunc__(UF('add'), 'accumulate', q)"],
      'numpy add.', ('Tick',), ('__array_ufunc__',)),
    R('numpy', '__array_ufunc__, multiply by a non-integer (stand-in object)',
      ["q.__array_ufunc__(UF('multiply'), '__call__', q, 1.5)", "q.__array_ufunc__(UF('divide'), '__call__', 2, q)"],
      'numpy ', ('Tick',), ('__array_ufunc__',)),
    S('numpy', '__array_ufunc__, multiply and divide by an exact integer (stand-in object)',
      ["q.__array_ufunc__(UF('multiply'), '__call__', q, 2)", "q.__array_ufunc__(UF('multiply'), '__call__', 2, q)",
       "q.__array_ufunc__(UF('divide'), '__call__', q, 2)", "q.__array_ufunc__(UF('true_divide'), '__call__', q, 2)"],
      "r.unit == 'Tick'", ('__array_ufunc__',)),
    R('numpy', '__array_function__, any array function (stand-in object)',
      ["q.__array_function__(UF('sum'), (), (q,), {})", "q.__array_function__(UF('dot'), (), (q, t), {})"],
      'numpy ', ('Tick',), ('__array_function__',)),
    R('numpy', 'np.sqrt, np.floor, np.negative, np.add, np.multiply(q, q), np.isnan, np.maximum, np.equal',
      ['np.sqrt(q)', 'np.floor(q)', 'np.negative(q)', 'np.add(q, t)', 'np.multiply(q, t)', 'np.isnan(q)',
       'np.maximum(q, t)', 'np.equal(q, t)', 'np.less(q, t)', 'np.add.reduce(q)'],
      'numpy ', ('Tick',), ('__array_ufunc__',), '', _NP),
    R('numpy', 'np.round, np.sum, np.dot, np.mean, np.any, np.nonzero, np.linalg.norm',
      ['np.round(q)', 'np.sum(q)', 'np.dot(q, t)', 'np.mean(q)', 'np.any(q)', 'np.nonzero(q)',
       'np.linalg.norm(q)'],
      'numpy ', ('Tick',), ('__array_function__',), '', _NP),
    R('numpy', 'np.float64(2) * q, np.bool_(True) * q, np.array([1, 2]) * q, np.int64(2) / q, np.int64(1) + q',
      ['np.float64(2) * q', 'np.bool_(True) * q', 'np.array([1, 2]) * q', 'np.int64(2) / q', 'np.int64(1) + q',
       'np.int64(1) % q', 'np.int64(1) & q', 'np.int64(1) ** q'],
      'numpy ', ('Tick',), ('__array_ufunc__',), '', _NP),
    S('numpy', 'np.int64(2) * q, np.multiply(2, q), np.divide(q, np.int64(2))',
      ['np.int64(2) * q', 'np.multiply(2, q)', 'np.multiply(q, np.int64(2))', 'np.divide(q, np.int64(2))'],
      "r.unit == 'Tick'", ('__array_ufunc__',), 'an exact integer scalar keeps the unit', _NP),
    R('numpy', 'q * np.int64(2), q / np.int64(2), q * np.array',
      ['q * np.int64(2)', 'q / np.int64(2)', 'q * np.array([1, 2])'], 'bare number refused', ('Tick',),
      ('__mul__', '__truediv__'), 'a NumPy scalar is a bare number to the Python operator', _NP),
    R('numpy', 'np.asarray(q, float), astype(int), np.array(q, dtype=float)',
      ['np.asarray(q, float)', 'np.array([q]).astype(int)', 'np.array(q, dtype=float)'], '', ('Tick',),
      ('__float__', '__int__'), 'the conversion reaches __float__ or __int__', _NP),
    S('numpy', 'np.asarray(q), np.array([q]), np.sum([q])',
      ['np.asarray(q).item()', 'np.array([q])[0]', 'np.sum([q])'], "r.unit == 'Tick'", ('__array__',),
      'no __array__ is defined: NumPy wraps the Quantity in an object array and the unit is kept', _NP),
    R('numpy', 'np.mean([q, q])', ['np.mean([q, q])'], 'bare number refused', ('Tick',), (),
      'the object loop divides by a NumPy integer', _NP),
    I('numpy', 'np.sqrt([q]), np.sin(np.array([q]))', ['np.sqrt([q])', 'np.sin(np.array([q]))'], (),
      'an object array holds the Quantity inside; NumPy then asks the element for a method named sqrt', _NP),
]

# every numeric special method of the data model (3.11 to 3.13), plus the NumPy hooks
_BINARY_DUNDERS = ['add', 'sub', 'mul', 'matmul', 'truediv', 'floordiv', 'mod', 'divmod', 'pow', 'lshift',
                   'rshift', 'and', 'xor', 'or']
NUMERIC_DUNDERS = (
    ['__%s__' % n for n in _BINARY_DUNDERS] + ['__r%s__' % n for n in _BINARY_DUNDERS]
    + ['__i%s__' % n for n in _BINARY_DUNDERS if n != 'divmod']
    + ['__neg__', '__pos__', '__abs__', '__invert__', '__complex__', '__int__', '__float__', '__index__',
       '__round__', '__trunc__', '__floor__', '__ceil__', '__bool__', '__format__', '__hash__', '__eq__',
       '__ne__', '__lt__', '__le__', '__gt__', '__ge__', '__str__', '__repr__', '__array_ufunc__',
       '__array_function__', '__array__'])
# dunders that are deliberately not defined; the in-place ones fall back to the binary form
NOT_DEFINED = ['__i%s__' % n for n in _BINARY_DUNDERS if n != 'divmod'] + ['__array__', '__ne__']

# the operator module: every name is either a row above or an exemption with its reason
OPERATOR_COVERED = {
    'abs', 'add', 'and_', 'eq', 'floordiv', 'ge', 'gt', 'iadd', 'iand', 'ifloordiv', 'ilshift', 'imatmul',
    'imod', 'imul', 'index', 'inv', 'invert', 'ior', 'ipow', 'irshift', 'isub', 'itruediv', 'ixor', 'le',
    'lshift', 'lt', 'matmul', 'mod', 'mul', 'ne', 'neg', 'not_', 'or_', 'pos', 'pow', 'rshift', 'sub',
    'truediv', 'truth', 'xor'}
OPERATOR_EXEMPT = {
    'attrgetter': 'attribute access; it does not read the value',
    'itemgetter': 'item access; it does not read the value',
    'methodcaller': 'method call; it does not read the value',
    'call': 'function call; it does not read the value',
    'concat': 'sequence concatenation; a Quantity is not a sequence',
    'iconcat': 'sequence concatenation; a Quantity is not a sequence',
    'contains': 'membership; it uses ==, covered by the == row',
    'countOf': 'counts with ==, covered by the == row',
    'indexOf': 'searches with ==, covered by the == row',
    'delitem': 'container mutation; it does not read the value',
    'getitem': 'container access; an index is covered by the index row',
    'setitem': 'container mutation; it does not read the value',
    'length_hint': 'a Quantity has no length',
    'is_': 'identity; it does not read the value',
    'is_not': 'identity; it does not read the value'}


def evaluate(expr):
    return eval(expr, namespace())  # noqa: S307 - the expressions are the literals in this file


def render():
    """The Markdown document, built only from :data:`ROWS`."""
    count = {k: sum(1 for r in ROWS if r.kind == k) for k in ('supported', 'refused', 'interpreter')}
    out = [
        '# Number protocols',
        '',
        'Every Python operator, builtin, `math` function and NumPy entry point that can reach a `Quantity` is',
        'one row below. This file is generated from `tests/protocol_table.py` (run that file as a program to',
        'rewrite it), and `tests/test_number_protocols_table.py` runs every expression in it, so the table and',
        'the tests cannot drift.',
        '',
        '* **supported**: the unit is kept; the check column is the exact test.',
        '* **refused**: raises `TypeError` (or a `Hold` for two different units); the message names the',
        '  operation and the unit or units.',
        '* **interpreter**: Python, the standard library or NumPy raises before any `Quantity` code runs; the',
        '  message is theirs and the library cannot change it. Only the raise is tested.',
        '',
        'Rows: %d (%d supported, %d refused, %d interpreter). Python and NumPy versions are not part of the'
        % (len(ROWS), count['supported'], count['refused'], count['interpreter']),
        'table; rows that need a newer `math` function or NumPy are skipped where it is missing.',
        '',
        '| # | Family | Entry | Special methods | Decision | Named in the message or checked | Note |',
        '|---|---|---|---|---|---|---|']
    for i, r in enumerate(ROWS, 1):
        if r.kind == 'supported':
            shown = '`%s`' % r.check
        elif r.kind == 'refused':
            shown = 'op `%s`; unit %s' % (r.token.strip() or '(Hold text)', ', '.join(r.units))
        else:
            shown = 'raises only'
        forms = '<br>'.join('`%s`' % e.replace('|', '\\|') for e in r.exprs)
        need = (' Needs `%s`.' % r.needs) if r.needs else ''
        out.append('| %d | %s | %s: %s | %s | %s | %s | %s |' % (
            i, r.family, r.name.replace('|', '\\|'), forms,
            ' '.join('`%s`' % d for d in r.dunders) or '-', r.kind,
            shown.replace('|', '\\|'), (r.note + need).strip() or '-'))
    out += ['', 'Special methods of the data model that are deliberately not defined: %s.'
            % ', '.join('`%s`' % d for d in NOT_DEFINED),
            'Each in-place form falls back to its binary method, so the binary row covers it.',
            '',
            'The `operator` module names not in a row above, with the reason:',
            '']
    for name in sorted(OPERATOR_EXEMPT):
        out.append('* `operator.%s`: %s.' % (name, OPERATOR_EXEMPT[name]))
    return '\n'.join(out) + '\n'


if __name__ == '__main__':
    DOC.write_text(render(), encoding='utf-8')
    sys.stdout.write('wrote %s: %d rows\n' % (DOC.name, len(ROWS)))
