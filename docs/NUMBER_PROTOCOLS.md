# Number protocols

Every Python operator, builtin, `math` function and NumPy entry point that can reach a `Quantity` is
one row below. This file is generated from `tests/protocol_table.py` (run that file as a program to
rewrite it), and `tests/test_number_protocols_table.py` runs every expression in it, so the table and
the tests cannot drift.

* **supported**: the unit is kept; the check column is the exact test.
* **refused**: raises `TypeError` (or a `Hold` for two different units); the message names the
  operation and the unit or units.
* **interpreter**: Python, the standard library or NumPy raises before any `Quantity` code runs; the
  message is theirs and the library cannot change it. Only the raise is tested.

Rows: 136 (22 supported, 107 refused, 7 interpreter). Python and NumPy versions are not part of the
table; rows that need a newer `math` function or NumPy are skipped where it is missing.

| # | Family | Entry | Special methods | Decision | Named in the message or checked | Note |
|---|---|---|---|---|---|---|
| 1 | operator | x % y, one unit: `operator.mod(q, 2)`<br>`operator.mod(2, q)`<br>`operator.mod(q, t)`<br>`operator.mod(1.5, q)`<br>`operator.imod(q, 2)`<br>`operator.imod(2, q)` | `__mod__` `__rmod__` `__imod__` | refused | op `%`; unit Tick | in-place forms fall back to the binary dunder; no __imod__ is defined |
| 2 | operator | x % y, two units: `operator.mod(q, h)`<br>`operator.mod(h, q)`<br>`operator.imod(q, h)` | `__mod__` `__rmod__` `__imod__` | refused | op `%`; unit Tick, Hop | - |
| 3 | operator | x // y, one unit: `operator.floordiv(q, 2)`<br>`operator.floordiv(2, q)`<br>`operator.floordiv(q, t)`<br>`operator.floordiv(1.5, q)`<br>`operator.ifloordiv(q, 2)`<br>`operator.ifloordiv(2, q)` | `__floordiv__` `__rfloordiv__` `__ifloordiv__` | refused | op `//`; unit Tick | in-place forms fall back to the binary dunder; no __ifloordiv__ is defined |
| 4 | operator | x // y, two units: `operator.floordiv(q, h)`<br>`operator.floordiv(h, q)`<br>`operator.ifloordiv(q, h)` | `__floordiv__` `__rfloordiv__` `__ifloordiv__` | refused | op `//`; unit Tick, Hop | - |
| 5 | operator | x @ y, one unit: `operator.matmul(q, 2)`<br>`operator.matmul(2, q)`<br>`operator.matmul(q, t)`<br>`operator.matmul(1.5, q)`<br>`operator.imatmul(q, 2)`<br>`operator.imatmul(2, q)` | `__matmul__` `__rmatmul__` `__imatmul__` | refused | op `@`; unit Tick | in-place forms fall back to the binary dunder; no __imatmul__ is defined |
| 6 | operator | x @ y, two units: `operator.matmul(q, h)`<br>`operator.matmul(h, q)`<br>`operator.imatmul(q, h)` | `__matmul__` `__rmatmul__` `__imatmul__` | refused | op `@`; unit Tick, Hop | - |
| 7 | operator | x & y, one unit: `operator.and_(q, 2)`<br>`operator.and_(2, q)`<br>`operator.and_(q, t)`<br>`operator.and_(1.5, q)`<br>`operator.iand(q, 2)`<br>`operator.iand(2, q)` | `__and__` `__rand__` `__iand__` | refused | op `&`; unit Tick | in-place forms fall back to the binary dunder; no __iand__ is defined |
| 8 | operator | x & y, two units: `operator.and_(q, h)`<br>`operator.and_(h, q)`<br>`operator.iand(q, h)` | `__and__` `__rand__` `__iand__` | refused | op `&`; unit Tick, Hop | - |
| 9 | operator | x \| y, one unit: `operator.or_(q, 2)`<br>`operator.or_(2, q)`<br>`operator.or_(q, t)`<br>`operator.or_(1.5, q)`<br>`operator.ior(q, 2)`<br>`operator.ior(2, q)` | `__or__` `__ror__` `__ior__` | refused | op `\|`; unit Tick | in-place forms fall back to the binary dunder; no __ior__ is defined |
| 10 | operator | x \| y, two units: `operator.or_(q, h)`<br>`operator.or_(h, q)`<br>`operator.ior(q, h)` | `__or__` `__ror__` `__ior__` | refused | op `\|`; unit Tick, Hop | - |
| 11 | operator | x ^ y, one unit: `operator.xor(q, 2)`<br>`operator.xor(2, q)`<br>`operator.xor(q, t)`<br>`operator.xor(1.5, q)`<br>`operator.ixor(q, 2)`<br>`operator.ixor(2, q)` | `__xor__` `__rxor__` `__ixor__` | refused | op `^`; unit Tick | in-place forms fall back to the binary dunder; no __ixor__ is defined |
| 12 | operator | x ^ y, two units: `operator.xor(q, h)`<br>`operator.xor(h, q)`<br>`operator.ixor(q, h)` | `__xor__` `__rxor__` `__ixor__` | refused | op `^`; unit Tick, Hop | - |
| 13 | operator | x << y, one unit: `operator.lshift(q, 2)`<br>`operator.lshift(2, q)`<br>`operator.lshift(q, t)`<br>`operator.lshift(1.5, q)`<br>`operator.ilshift(q, 2)`<br>`operator.ilshift(2, q)` | `__lshift__` `__rlshift__` `__ilshift__` | refused | op `<<`; unit Tick | in-place forms fall back to the binary dunder; no __ilshift__ is defined |
| 14 | operator | x << y, two units: `operator.lshift(q, h)`<br>`operator.lshift(h, q)`<br>`operator.ilshift(q, h)` | `__lshift__` `__rlshift__` `__ilshift__` | refused | op `<<`; unit Tick, Hop | - |
| 15 | operator | x >> y, one unit: `operator.rshift(q, 2)`<br>`operator.rshift(2, q)`<br>`operator.rshift(q, t)`<br>`operator.rshift(1.5, q)`<br>`operator.irshift(q, 2)`<br>`operator.irshift(2, q)` | `__rshift__` `__rrshift__` `__irshift__` | refused | op `>>`; unit Tick | in-place forms fall back to the binary dunder; no __irshift__ is defined |
| 16 | operator | x >> y, two units: `operator.rshift(q, h)`<br>`operator.rshift(h, q)`<br>`operator.irshift(q, h)` | `__rshift__` `__rrshift__` `__irshift__` | refused | op `>>`; unit Tick, Hop | - |
| 17 | builtin | divmod(x, y): `divmod(q, 2)`<br>`divmod(2, q)`<br>`divmod(q, t)`<br>`divmod(1.5, q)` | `__divmod__` `__rdivmod__` | refused | op `divmod`; unit Tick | - |
| 18 | builtin | divmod(x, y), two units: `divmod(q, h)`<br>`divmod(h, q)` | `__divmod__` `__rdivmod__` | refused | op `divmod`; unit Tick, Hop | - |
| 19 | operator | x + y, same unit: `operator.add(q, t)`<br>`q + t`<br>`operator.iadd(q, t)` | `__add__` `__iadd__` | supported | `r.unit == 'Tick' and r.value == 5` | - |
| 20 | operator | x - y, same unit: `operator.sub(q, t)`<br>`q - t`<br>`operator.isub(q, t)` | `__sub__` `__isub__` | supported | `r.unit == 'Tick' and r.value == 1` | - |
| 21 | operator | x * exact scalar: `operator.mul(q, 2)`<br>`operator.mul(2, q)`<br>`operator.imul(q, 2)` | `__mul__` `__rmul__` `__imul__` | supported | `r.unit == 'Tick' and r.value == 6` | - |
| 22 | operator | x * y, same unit: `operator.mul(q, t)` | `__mul__` | supported | `r.unit == 'Tick^2' and r.value == 6` | the dimension exponents add |
| 23 | operator | x * y, two units: `operator.mul(q, h)` | `__mul__` | supported | `r.unit == 'Tick*Hop'` | the dimension exponents add |
| 24 | operator | x / exact scalar: `operator.truediv(q, 2)`<br>`operator.itruediv(q, 2)` | `__truediv__` `__itruediv__` | supported | `r.unit == 'Tick' and r.value == Fraction(3, 2)` | - |
| 25 | operator | x / y, same unit: `operator.truediv(q, t)` | `__truediv__` | supported | `r.unit == '1' and r.value == Fraction(3, 2)` | the dimension exponents subtract |
| 26 | operator | x / y, two units: `operator.truediv(q, h)` | `__truediv__` | supported | `r.unit == 'Tick*Hop^-1'` | the dimension exponents subtract |
| 27 | operator | x ** int: `operator.pow(q, 2)`<br>`operator.ipow(q, 2)`<br>`pow(q, 2)`<br>`q ** 2` | `__pow__` `__ipow__` | supported | `r.unit == 'Tick^2' and r.value == 9` | - |
| 28 | operator | -x: `operator.neg(q)`<br>`-q` | `__neg__` | supported | `r.unit == 'Tick' and r.value == -3` | - |
| 29 | operator | x == y, x != y, same unit: `operator.eq(q, t)`<br>`operator.ne(q, t)`<br>`q == q` | `__eq__` `__ne__` | supported | `isinstance(r, bool)` | - |
| 30 | operator | x < y, x <= y, x > y, x >= y, same unit: `operator.lt(q, t)`<br>`operator.le(q, t)`<br>`operator.gt(q, t)`<br>`operator.ge(q, t)` | `__lt__` `__le__` `__gt__` `__ge__` | supported | `isinstance(r, bool)` | - |
| 31 | builtin | hash(x): `hash(q)` | `__hash__` | supported | `r == hash(t)` | one constant, so that it agrees with ==; a poor dictionary key |
| 32 | builtin | min, max, sorted: `min(q, t)`<br>`max(q, t)`<br>`sorted([q, t])[0]` | - | supported | `r.unit == 'Tick'` | - |
| 33 | builtin | sum(items, start=Quantity): `sum([q, t], z)` | - | supported | `r.unit == 'Tick' and r.value == 5` | - |
| 34 | math | math.prod: `math.prod([q])`<br>`math.prod([q, t])` | - | supported | `r.unit in ('Tick', 'Tick^2')` | - |
| 35 | format | str, f-string with an empty spec: `str(q)`<br>`f'{q}'`<br>`format(q, '')`<br>`'%s' % q`<br>`'{}'.format(q)` | `__str__` `__format__` | supported | `r == '3 Tick [MEASURED, r]'` | - |
| 36 | format | repr: `repr(q)`<br>`'%r' % q` | `__repr__` | supported | `r.startswith('Quantity(') and 'powers=(0, 1, 0)' in r` | - |
| 37 | builtin | statistics.median of two: `statistics.median([q, t])` | - | supported | `r.unit == 'Tick' and r.value == Fraction(5, 2)` | it adds and divides by 2, both supported |
| 38 | operator | x + y or x - y with a bare number: `operator.add(q, 2)`<br>`operator.add(2, q)`<br>`operator.sub(q, 2)`<br>`operator.sub(2, q)`<br>`operator.iadd(2, q)`<br>`operator.isub(2, q)` | `__add__` `__radd__` `__sub__` `__rsub__` | refused | op `bare number refused`; unit Tick | - |
| 39 | operator | x * y or x / y with a bare float: `operator.mul(q, 1.5)`<br>`operator.truediv(q, 1.5)` | `__mul__` `__truediv__` | refused | op `bare number refused`; unit Tick | - |
| 40 | operator | bare / x: `operator.truediv(2, q)` | `__rtruediv__` | refused | op `/`; unit Tick | - |
| 41 | operator | x ** non-int: `operator.pow(q, 1.5)`<br>`operator.pow(q, q)` | `__pow__` | refused | op `**`; unit Tick | - |
| 42 | operator | base ** x: `operator.pow(2, q)`<br>`pow(2, q)` | `__rpow__` | refused | op `**`; unit Tick | - |
| 43 | builtin | pow(x, y, modulus): `pow(q, 2, 5)` | `__pow__` | refused | op `pow`; unit Tick | a three-argument pow is refused with the unit |
| 44 | builtin | pow(base, x, modulus), bare base: `pow(2, q, 5)` | `__rpow__` | interpreter | raises only | CPython never calls __rpow__ for three arguments; its own message names the types only |
| 45 | operator | x + y, two units: `operator.add(q, h)`<br>`operator.add(h, q)`<br>`operator.iadd(q, h)` | `__add__` | refused | op `+`; unit Tick, Hop | a Hold (a ValueError) naming both units |
| 46 | operator | x - y, two units: `operator.sub(q, h)`<br>`operator.sub(h, q)`<br>`operator.isub(q, h)` | `__sub__` | refused | op `-`; unit Tick, Hop | a Hold naming both units |
| 47 | operator | x == y, two units: `operator.eq(q, h)`<br>`operator.ne(q, h)` | `__eq__` `__ne__` | refused | op `==`; unit Tick, Hop | a Hold naming both units, never False |
| 48 | operator | x < y, two units: `operator.lt(q, h)` | `__lt__` | refused | op `<`; unit Tick, Hop | a Hold naming both units |
| 49 | operator | x <= y, two units: `operator.le(q, h)` | `__le__` | refused | op `<=`; unit Tick, Hop | a Hold naming both units |
| 50 | operator | x > y, two units: `operator.gt(q, h)` | `__gt__` | refused | op `>`; unit Tick, Hop | a Hold naming both units |
| 51 | operator | x >= y, two units: `operator.ge(q, h)` | `__ge__` | refused | op `>=`; unit Tick, Hop | a Hold naming both units |
| 52 | operator | abs(x): `operator.abs(q)`<br>`abs(q)` | `__abs__` | refused | op `abs`; unit Tick | - |
| 53 | operator | +x: `operator.pos(q)`<br>`+q` | `__pos__` | refused | op `unary +`; unit Tick | - |
| 54 | operator | ~x: `operator.inv(q)`<br>`operator.invert(q)`<br>`~q` | `__invert__` | refused | op `~`; unit Tick | - |
| 55 | operator | index(x): `operator.index(q)`<br>`[1, 2][q]`<br>`[1, 2][q:]`<br>`range(q)`<br>`bin(q)`<br>`hex(q)`<br>`oct(q)`<br>`chr(q)` | `__index__` | refused | op `index`; unit Tick | - |
| 56 | operator | truth(x), not x, x and y, x or y, conditional, any, all, filter: `operator.truth(q)`<br>`operator.not_(q)`<br>`(not q)`<br>`(q and 1)`<br>`(q or 1)`<br>`(1 if q else 2)`<br>`any([q])`<br>`all([q])`<br>`list(filter(None, [q]))`<br>`bool(q)`<br>`bool(z)` | `__bool__` | refused | op `bool`; unit Tick | - |
| 57 | builtin | round(x), round(x, n): `round(q)`<br>`round(q, 2)`<br>`round(q, None)` | `__round__` | refused | op `round`; unit Tick | - |
| 58 | builtin | int(x): `int(q)` | `__int__` | refused | op `int`; unit Tick | - |
| 59 | builtin | float(x): `float(q)`<br>`'%f' % q`<br>`statistics.fmean([q])` | `__float__` | refused | op `float`; unit Tick | - |
| 60 | builtin | complex(x): `complex(q)` | `__complex__` | refused | op `complex`; unit Tick | - |
| 61 | builtin | format(x, spec): `format(q, '.2f')`<br>`format(q, '>20')`<br>`f'{q:d}'`<br>`'{:x}'.format(q)`<br>`format(q, 'e')` | `__format__` | refused | op `format spec`; unit Tick | - |
| 62 | math | math.trunc: `math.trunc(q)` | `__trunc__` | refused | op `math.trunc`; unit Tick | - |
| 63 | math | math.floor: `math.floor(q)` | `__floor__` | refused | op `math.floor`; unit Tick | - |
| 64 | math | math.ceil: `math.ceil(q)` | `__ceil__` | refused | op `math.ceil`; unit Tick | - |
| 65 | math | math.acos: `math.acos(q)` | `__float__` | refused | op `float`; unit Tick | - |
| 66 | math | math.acosh: `math.acosh(q)` | `__float__` | refused | op `float`; unit Tick | - |
| 67 | math | math.asin: `math.asin(q)` | `__float__` | refused | op `float`; unit Tick | - |
| 68 | math | math.asinh: `math.asinh(q)` | `__float__` | refused | op `float`; unit Tick | - |
| 69 | math | math.atan: `math.atan(q)` | `__float__` | refused | op `float`; unit Tick | - |
| 70 | math | math.atanh: `math.atanh(q)` | `__float__` | refused | op `float`; unit Tick | - |
| 71 | math | math.cbrt: `math.cbrt(q)` | `__float__` | refused | op `float`; unit Tick | - |
| 72 | math | math.cos: `math.cos(q)` | `__float__` | refused | op `float`; unit Tick | - |
| 73 | math | math.cosh: `math.cosh(q)` | `__float__` | refused | op `float`; unit Tick | - |
| 74 | math | math.degrees: `math.degrees(q)` | `__float__` | refused | op `float`; unit Tick | - |
| 75 | math | math.erf: `math.erf(q)` | `__float__` | refused | op `float`; unit Tick | - |
| 76 | math | math.erfc: `math.erfc(q)` | `__float__` | refused | op `float`; unit Tick | - |
| 77 | math | math.exp: `math.exp(q)` | `__float__` | refused | op `float`; unit Tick | - |
| 78 | math | math.exp2: `math.exp2(q)` | `__float__` | refused | op `float`; unit Tick | - |
| 79 | math | math.expm1: `math.expm1(q)` | `__float__` | refused | op `float`; unit Tick | - |
| 80 | math | math.fabs: `math.fabs(q)` | `__float__` | refused | op `float`; unit Tick | - |
| 81 | math | math.frexp: `math.frexp(q)` | `__float__` | refused | op `float`; unit Tick | - |
| 82 | math | math.gamma: `math.gamma(q)` | `__float__` | refused | op `float`; unit Tick | - |
| 83 | math | math.isfinite: `math.isfinite(q)` | `__float__` | refused | op `float`; unit Tick | - |
| 84 | math | math.isinf: `math.isinf(q)` | `__float__` | refused | op `float`; unit Tick | - |
| 85 | math | math.isnan: `math.isnan(q)` | `__float__` | refused | op `float`; unit Tick | - |
| 86 | math | math.lgamma: `math.lgamma(q)` | `__float__` | refused | op `float`; unit Tick | - |
| 87 | math | math.log: `math.log(q)` | `__float__` | refused | op `float`; unit Tick | - |
| 88 | math | math.log10: `math.log10(q)` | `__float__` | refused | op `float`; unit Tick | - |
| 89 | math | math.log1p: `math.log1p(q)` | `__float__` | refused | op `float`; unit Tick | - |
| 90 | math | math.log2: `math.log2(q)` | `__float__` | refused | op `float`; unit Tick | - |
| 91 | math | math.modf: `math.modf(q)` | `__float__` | refused | op `float`; unit Tick | - |
| 92 | math | math.radians: `math.radians(q)` | `__float__` | refused | op `float`; unit Tick | - |
| 93 | math | math.sin: `math.sin(q)` | `__float__` | refused | op `float`; unit Tick | - |
| 94 | math | math.sinh: `math.sinh(q)` | `__float__` | refused | op `float`; unit Tick | - |
| 95 | math | math.sqrt: `math.sqrt(q)` | `__float__` | refused | op `float`; unit Tick | - |
| 96 | math | math.tan: `math.tan(q)` | `__float__` | refused | op `float`; unit Tick | - |
| 97 | math | math.tanh: `math.tanh(q)` | `__float__` | refused | op `float`; unit Tick | - |
| 98 | math | math.ulp: `math.ulp(q)` | `__float__` | refused | op `float`; unit Tick | - |
| 99 | math | math.atan2: `math.atan2(q, 1)`<br>`math.atan2(1, q)`<br>`math.atan2(q, t)` | `__float__` | refused | op `float`; unit Tick | - |
| 100 | math | math.copysign: `math.copysign(q, 1)`<br>`math.copysign(1, q)`<br>`math.copysign(q, t)` | `__float__` | refused | op `float`; unit Tick | - |
| 101 | math | math.fmod: `math.fmod(q, 1)`<br>`math.fmod(1, q)`<br>`math.fmod(q, t)` | `__float__` | refused | op `float`; unit Tick | - |
| 102 | math | math.hypot: `math.hypot(q, 1)`<br>`math.hypot(1, q)`<br>`math.hypot(q, t)` | `__float__` | refused | op `float`; unit Tick | - |
| 103 | math | math.isclose: `math.isclose(q, 1)`<br>`math.isclose(1, q)`<br>`math.isclose(q, t)` | `__float__` | refused | op `float`; unit Tick | - |
| 104 | math | math.nextafter: `math.nextafter(q, 1)`<br>`math.nextafter(1, q)`<br>`math.nextafter(q, t)` | `__float__` | refused | op `float`; unit Tick | - |
| 105 | math | math.pow: `math.pow(q, 1)`<br>`math.pow(1, q)`<br>`math.pow(q, t)` | `__float__` | refused | op `float`; unit Tick | - |
| 106 | math | math.remainder: `math.remainder(q, 1)`<br>`math.remainder(1, q)`<br>`math.remainder(q, t)` | `__float__` | refused | op `float`; unit Tick | - |
| 107 | math | math.factorial: `math.factorial(q)` | `__index__` | refused | op `index`; unit Tick | - |
| 108 | math | math.isqrt: `math.isqrt(q)` | `__index__` | refused | op `index`; unit Tick | - |
| 109 | math | math.comb: `math.comb(q, 1)`<br>`math.comb(1, q)`<br>`math.comb(q, t)` | `__index__` | refused | op `index`; unit Tick | - |
| 110 | math | math.perm: `math.perm(q, 1)`<br>`math.perm(1, q)`<br>`math.perm(q, t)` | `__index__` | refused | op `index`; unit Tick | - |
| 111 | math | math.gcd: `math.gcd(q, 1)`<br>`math.gcd(1, q)`<br>`math.gcd(q, t)` | `__index__` | refused | op `index`; unit Tick | - |
| 112 | math | math.lcm: `math.lcm(q, 1)`<br>`math.lcm(1, q)`<br>`math.lcm(q, t)` | `__index__` | refused | op `index`; unit Tick | - |
| 113 | math | math.ldexp(x, i): `math.ldexp(q, 1)`<br>`math.ldexp(q, t)` | `__float__` | refused | op `float`; unit Tick | - |
| 114 | math | math.ldexp(f, x), Quantity exponent: `math.ldexp(1, q)` | - | interpreter | raises only | the C code checks for an int before it reaches __index__ |
| 115 | math | math.log(x, base): `math.log(q, 2)`<br>`math.log(2, q)` | `__float__` | refused | op `float`; unit Tick | - |
| 116 | math | math.dist, math.fsum: `math.dist([q], [q])`<br>`math.fsum([q])` | `__float__` | refused | op `float`; unit Tick | - |
| 117 | math | math.sumprod (3.12+): `math.sumprod([q], [q])` | `__add__` | refused | op `+`; unit Tick^2 | starts from an int 0, which is a bare number Needs `math.sumprod`. |
| 118 | math | math.fma (3.13+): `math.fma(q, q, q)` | `__float__` | refused | op `float`; unit Tick | Needs `math.fma`. |
| 119 | stdlib | '%d' % x, '%i' % x, '%x' % x: `'%d' % q`<br>`'%i' % q`<br>`'%x' % q` | - | interpreter | raises only | the %-format machinery raises its own TypeError |
| 120 | stdlib | bytes(x), bytearray(x): `bytes(q)`<br>`bytearray(q)` | - | interpreter | raises only | the buffer protocol is tried before __index__ |
| 121 | stdlib | Fraction(x), Decimal(x): `Fraction(q)`<br>`Decimal(q)` | - | interpreter | raises only | the constructors test for their own number types |
| 122 | stdlib | statistics.mean: `statistics.mean([q])` | - | interpreter | raises only | statistics converts to a ratio itself |
| 123 | numpy | __array_ufunc__, any ufunc (stand-in object): `q.__array_ufunc__(UF('sqrt'), '__call__', q)`<br>`q.__array_ufunc__(UF('add'), '__call__', q, t)`<br>`q.__array_ufunc__(UF('floor'), '__call__', q)`<br>`q.__array_ufunc__(UF('multiply'), '__call__', q, q)` | `__array_ufunc__` | refused | op `numpy`; unit Tick | a ufunc on a Quantity names the ufunc and the units |
| 124 | numpy | __array_ufunc__, reduce, accumulate (stand-in object): `q.__array_ufunc__(UF('add'), 'reduce', q)`<br>`q.__array_ufunc__(UF('add'), 'accumulate', q)` | `__array_ufunc__` | refused | op `numpy add.`; unit Tick | - |
| 125 | numpy | __array_ufunc__, multiply by a non-integer (stand-in object): `q.__array_ufunc__(UF('multiply'), '__call__', q, 1.5)`<br>`q.__array_ufunc__(UF('divide'), '__call__', 2, q)` | `__array_ufunc__` | refused | op `numpy`; unit Tick | - |
| 126 | numpy | __array_ufunc__, multiply and divide by an exact integer (stand-in object): `q.__array_ufunc__(UF('multiply'), '__call__', q, 2)`<br>`q.__array_ufunc__(UF('multiply'), '__call__', 2, q)`<br>`q.__array_ufunc__(UF('divide'), '__call__', q, 2)`<br>`q.__array_ufunc__(UF('true_divide'), '__call__', q, 2)` | `__array_ufunc__` | supported | `r.unit == 'Tick'` | - |
| 127 | numpy | __array_function__, any array function (stand-in object): `q.__array_function__(UF('sum'), (), (q,), {})`<br>`q.__array_function__(UF('dot'), (), (q, t), {})` | `__array_function__` | refused | op `numpy`; unit Tick | - |
| 128 | numpy | np.sqrt, np.floor, np.negative, np.add, np.multiply(q, q), np.isnan, np.maximum, np.equal: `np.sqrt(q)`<br>`np.floor(q)`<br>`np.negative(q)`<br>`np.add(q, t)`<br>`np.multiply(q, t)`<br>`np.isnan(q)`<br>`np.maximum(q, t)`<br>`np.equal(q, t)`<br>`np.less(q, t)`<br>`np.add.reduce(q)` | `__array_ufunc__` | refused | op `numpy`; unit Tick | Needs `numpy`. |
| 129 | numpy | np.round, np.sum, np.dot, np.mean, np.any, np.nonzero, np.linalg.norm: `np.round(q)`<br>`np.sum(q)`<br>`np.dot(q, t)`<br>`np.mean(q)`<br>`np.any(q)`<br>`np.nonzero(q)`<br>`np.linalg.norm(q)` | `__array_function__` | refused | op `numpy`; unit Tick | Needs `numpy`. |
| 130 | numpy | np.float64(2) * q, np.bool_(True) * q, np.array([1, 2]) * q, np.int64(2) / q, np.int64(1) + q: `np.float64(2) * q`<br>`np.bool_(True) * q`<br>`np.array([1, 2]) * q`<br>`np.int64(2) / q`<br>`np.int64(1) + q`<br>`np.int64(1) % q`<br>`np.int64(1) & q`<br>`np.int64(1) ** q` | `__array_ufunc__` | refused | op `numpy`; unit Tick | Needs `numpy`. |
| 131 | numpy | np.int64(2) * q, np.multiply(2, q), np.divide(q, np.int64(2)): `np.int64(2) * q`<br>`np.multiply(2, q)`<br>`np.multiply(q, np.int64(2))`<br>`np.divide(q, np.int64(2))` | `__array_ufunc__` | supported | `r.unit == 'Tick'` | an exact integer scalar keeps the unit Needs `numpy`. |
| 132 | numpy | q * np.int64(2), q / np.int64(2), q * np.array: `q * np.int64(2)`<br>`q / np.int64(2)`<br>`q * np.array([1, 2])` | `__mul__` `__truediv__` | refused | op `bare number refused`; unit Tick | a NumPy scalar is a bare number to the Python operator Needs `numpy`. |
| 133 | numpy | np.asarray(q, float), astype(int), np.array(q, dtype=float): `np.asarray(q, float)`<br>`np.array([q]).astype(int)`<br>`np.array(q, dtype=float)` | `__float__` `__int__` | refused | op `(Hold text)`; unit Tick | the conversion reaches __float__ or __int__ Needs `numpy`. |
| 134 | numpy | np.asarray(q), np.array([q]), np.sum([q]): `np.asarray(q).item()`<br>`np.array([q])[0]`<br>`np.sum([q])` | `__array__` | supported | `r.unit == 'Tick'` | no __array__ is defined: NumPy wraps the Quantity in an object array and the unit is kept Needs `numpy`. |
| 135 | numpy | np.mean([q, q]): `np.mean([q, q])` | - | refused | op `bare number refused`; unit Tick | the object loop divides by a NumPy integer Needs `numpy`. |
| 136 | numpy | np.sqrt([q]), np.sin(np.array([q])): `np.sqrt([q])`<br>`np.sin(np.array([q]))` | - | interpreter | raises only | an object array holds the Quantity inside; NumPy then asks the element for a method named sqrt Needs `numpy`. |

Special methods of the data model that are deliberately not defined: `__iadd__`, `__isub__`, `__imul__`, `__imatmul__`, `__itruediv__`, `__ifloordiv__`, `__imod__`, `__ipow__`, `__ilshift__`, `__irshift__`, `__iand__`, `__ixor__`, `__ior__`, `__array__`, `__ne__`.
Each in-place form falls back to its binary method, so the binary row covers it.

The `operator` module names not in a row above, with the reason:

* `operator.attrgetter`: attribute access; it does not read the value.
* `operator.call`: function call; it does not read the value.
* `operator.concat`: sequence concatenation; a Quantity is not a sequence.
* `operator.contains`: membership; it uses ==, covered by the == row.
* `operator.countOf`: counts with ==, covered by the == row.
* `operator.delitem`: container mutation; it does not read the value.
* `operator.getitem`: container access; an index is covered by the index row.
* `operator.iconcat`: sequence concatenation; a Quantity is not a sequence.
* `operator.indexOf`: searches with ==, covered by the == row.
* `operator.is_`: identity; it does not read the value.
* `operator.is_not`: identity; it does not read the value.
* `operator.itemgetter`: item access; it does not read the value.
* `operator.length_hint`: a Quantity has no length.
* `operator.methodcaller`: method call; it does not read the value.
* `operator.setitem`: container mutation; it does not read the value.
