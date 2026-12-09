# IFP 0.1.0 (alpha)

IFP is a small Python library for exact rational arithmetic that checks units
on every operation. Every value carries a native unit, a reader (clock)
identity and a role. In the tests, mixing units or readers is refused with a
typed `Hold` (a subclass of `ValueError`), and a bare number where a unit is
required is refused with a `TypeError`. This is a tested finite diagnostic, not
a guarantee: the tests cover all 729 ordered pairs of native dimensions with
exponents in {-1, 0, 1}, and 42 Hypothesis properties that generate 245,545 cases
per run. That number is measured, not typed: `make reproduce` regenerates it
and compares it with `outputs/property_stats.json`. Two of the properties are exhaustive (they
enumerate their whole input space, at 729 and 16 cases); the others sample it.
A unit label that the caller attaches (for example `laplacian(unit=...)`) is
not checked against the values. The public API may change before 1.0.

Terms used below. RD: retained difference, one distinct retained record.
Tick: one update step of a reader's clock, not a second. Hop: one step along
the spatial axis. SI: the International System of Units. CAL: calibration
input. RDU: the table of declared native units (not shipped). NG2: a research
paper and code of the same author (not public yet). RMA: Retained Matrix
Algebra, a published research component. SR/GR: special and general
relativity. "Registered": entered in the author's registry of defined objects;
Tick and RD are registered, the other native units are PROPOSAL. Q_v: the cone
product. kappa and beta: the rescaling factor and the speed ratio v/c of the
relativistic comparator form. Both are listed under the Lorentz section.

## Install

Python 3.11 or later, no runtime dependencies. After the `v0.1.0` tag is
published:

```sh
python -m pip install "git+https://github.com/morrocwi/ifp@v0.1.0"
```

From a source checkout instead: `python -m pip install .`

## Quick start

```python
from ifp import Quantity, HOP, TICK
from ifp.cone import in_cone
x, t = Quantity(3, HOP, 'A', 'PREDICTION', 'demo'), Quantity(2, TICK, 'A', 'PREDICTION', 'demo')
print(in_cone(x, t, Quantity(4, HOP * HOP / (TICK * TICK), 'A', 'PREDICTION', 'demo')))
```

Output: `1 1 [PREDICTION, EXACT]`. Value `1` means inside the cone
(9 <= 16). A Hop value added to a Tick value raises `Hold DIMENSION_MISMATCH`.
A float input would give `~1 1 [PREDICTION, FLOAT_APPROX]`: the label is
passed through, never upgraded to EXACT.

### Reproduce the reported numbers

```sh
make reproduce
```

It regenerates every output in `build/reproduced/` and compares each one byte for
byte with the committed file in `outputs/`. The last line is `REPRODUCED 7/7`; any
difference prints the file name, ends with `NOT REPRODUCED` and exits non-zero.

What the release delivers for four checks a physicist is likely to make, and what
it does not, is in [docs/FOR_PHYSICISTS.md](docs/FOR_PHYSICISTS.md).

## What you can compute today

| Quantity | Unit | Method | Exactness | Code |
|---|---|---|---|---|
| RD count | RD | count of distinct retained records | exact | `ifp.units.rd_count` |
| Tick count (duration) | Tick | count of update steps | exact | `ifp.quantity` |
| Cone membership | 1 | x^2 <= v^2 t^2 | as the inputs | `ifp.cone.in_cone` |
| Cone product Q_v | Hop^2 | v^2 t^2 - x^2 | as the inputs | `ifp.cone.cone_product` |
| Square root of q | half the unit of q | integer certificate | certified bound | `ifp.sqrt_bounds` |
| Native to SI, one declared Scale (role CALIBRATION_INPUT) | s | multiplicative scale (a product, no offset), per reader | certified bound | `ifp.si.Scale.convert`, `ifp.dimensions.Mapping.convert` |
| Signal recurrence | 1 (per step) | Berlekamp-Massey over Q | exact or HOLD | `ifp.signal.recurrence` |

`ifp.signal.SHORT_SERIES` (10 records) is a declared choice, not a derived
value: it only decides whether a failed uniqueness test is reported as
`INSUFFICIENT_RECORDS` or `NO_EXACT_RECURRENCE`, never whether a recurrence is
accepted.

These return HOLD, with a reason code and no value: tick in seconds without a
declared Scale, observer transforms, dilation and contraction, pi and e, and
every physical readout except elapsed time.

## How units are checked

- A unit string must be in the declared table; otherwise `Hold UNIT_NOT_DECLARED`
  names it. Prefixed units (cm, km) and offset units (degC) are refused.
- Dimension equality uses exponents plus a semantic tag, so rad, sr and 1 are
  different, and Hz and Bq are different, although their base exponents match.
- A Tick position (`Tick[point]`) differs from a Tick duration: point minus
  point is a duration, point plus duration is a point, point plus point is
  refused, and a point has no product or power.
- Equality (`==`) across a different dimension, reader or role raises, like `+`.
- Products and quotients require the same reader, also for dimensionless
  values, so a ratio of one clock cannot launder a value into another clock.
- Equality of intervals is decided only when the enclosures are disjoint (not
  equal) or both are the same single point; any overlap raises
  `Hold OVERLAPPING_BOUNDS`, as `<` does. Hashing uses one constant, so every
  set or dict lookup reaches `==` and a mismatch of dimension, reader or role
  raises instead of missing silently.
- A Scale needs a reader, a context, positive bounds and at least one anchor.
  Both SI doors (`Scale.convert`, `Mapping.convert`) check the declared native
  dimension and the reader. The anchor rows must have role CALIBRATION_INPUT
  (checked by `fit`), and every converted value has that role.
- `Series(time_unit=...)` and `laplacian(unit=...)` only label values; they do
  not convert anything.
- Known limit: the table compares dimensions, not names, so N*m equals J. The
  SI Brochure (9th edition) treats torque and energy as different quantities
  with the same unit expression; IFP does not.

## Numbers and rounding

- Exact rationals (`Fraction`) are the default and are never rounded.
- Square roots come back as certified rational `Bounds` from `sqrt_bounds`,
  with the check lo^2 <= x < hi^2. An exact square stays a point.
- Display rounding is outward (`round_outward`): lo goes down and hi goes up,
  so the true value always stays inside.
- Floats appear only through the labelled adapter `from_float` / `to_float`;
  the result is marked `FLOAT_APPROX`. Floats, NaN and inf are refused
  everywhere else.
- No pi, e or other irrational constant is used anywhere in the library.
  Algebraic numbers (a minimal polynomial plus an isolating interval) and
  certified pi/e bounds are not available; they are OPEN.
- RMA: Retained Matrix Algebra, version 1.0.1, MIT licence, Zenodo DOI
  [10.5281/zenodo.24980677](https://doi.org/10.5281/zenodo.24980677) (a version
  of the concept DOI 10.5281/zenodo.24980675).
- NG2 is not public yet and has no DOI. It is cited as a pointer only; the Hankel decode in
  `ifp.signal` is an independent implementation of the moment decode that the
  NG2 paper describes.
- IFP does not implement or verify the claims of either component. IFP cannot
  compute the imaginary unit i; there is no route from RMA to it in this library.

## Lorentz invariance in IFP

IFP does not assume Lorentz invariance. Nothing in the library takes it as an
input. What it does with the topic falls in four groups.

**Computed natively, exactly in Q**

- Cone membership x^2 <= v^2 t^2. Here v^2 is rational, so no square root is
  needed. The cone uses the PROPOSAL Hop axis (Hop is not a registered unit).
  With c = 1 Hop/Tick, v^2 = 1; the example above uses v^2 = 4 (Hop^2/Tick^2)
  only to show a non-trivial cone, which is a different speed scale and not
  light.
- The cone product Q_v = v^2 t^2 - x^2 (finite diagnostic).

**PROPOSAL, not shipped**

- The kappa rescaling, Gamma_R = (kappa + 1/kappa) / 2, and observer
  transforms. They depend on an observer-transform gate that is
  not derived from the root.

**Comparator only**

- The SR/GR Lorentz form, Gamma = 1/sqrt(1 - beta^2). It may be printed beside
  our numbers. It never decides pass or fail.

**OPEN**

- The observer-transform gate, derived from the root.
- Time dilation and length contraction.
- Any physical (SI) light-speed claim.

## Native units

| Unit | Meaning | Status |
|---|---|---|
| RD | distinct retained record | registered |
| Tick | one update step, not a second | registered |
| Tick[point] | a position on the Tick axis | PROPOSAL |
| Hop | one step on the spatial axis | PROPOSAL |
| Blink | one count of a clock window | PROPOSAL |

The RDU table is not shipped. Units are checked exactly over the declared
tables only; an unknown unit string raises `Hold UNIT_NOT_DECLARED` and is
never guessed.

## Roles

MEASURED, CALIBRATION_INPUT (alias CAL), PREDICTION, COMPARATOR. A value that
carries a calibration input anywhere in its provenance is refused wherever a
prediction is required (`Quantity.as_prediction`, `residual`). A converted SI
value always has role CALIBRATION_INPUT.

## Honest limits

- No clean demo that predicts a physical quantity ships in this MVP.
- Mass and the other physical readouts are HOLD.
- SI values are converted from native values by two checked doors only,
  `Scale.convert` and `Mapping.convert`, each with one declared calibration
  anchor set and a per-reader scale; a converted value is a calibration result,
  not a prediction. A `Result` that carries an SI unit with a time exponent
  (s, Hz, m/s, N, ...) must name the reader of its clock, but the unit label
  itself is only a label when the caller supplies it (see `laplacian`).
- A `Quantity` looked up in a set or dict of bare numbers (or the reverse)
  answers `False`; the key of such a dictionary should be `(value, unit)`.
- Rates are per reader: a Tick of one clock is never a Tick of another.
- Coq: 2 files (`coq/SI_bounds.v`, `coq/SI_feasible.v`), 9 theorems and
  lemmas, all closed (no `Admitted`, no `Axiom`), arithmetic facts about
  rational intervals only. The Python code is related to them by tests, not by
  proof.

## Borrowed constructs

Each construct is placed in one of four classes: comparator (printed beside
our numbers, never decides pass or fail), translate (re-read in our own terms,
exact and finite), discuss (a known limit, stated openly) or reject (not used
as a criterion).

| Construct | Class | How it is used |
|---|---|---|
| SI unit labels (s, Hz, rad, ...) | translate | native values reach a label only through a Scale |
| SI Brochure quantity kinds (torque and energy share J) | discuss | the unit table compares dimensions, so N*m equals J; see the known limit above |
| IEEE-754 float adapter | comparator | result marked FLOAT_APPROX |
| Interval arithmetic | translate | rational endpoints, outward rounding |
| Berlekamp-Massey over Q | translate | exact algorithm on finite records |
| Hankel/Krylov moment decode | translate | exact algorithm on finite records |
| Graph Laplacian (`ifp.landscape.laplacian`) | translate | finite weighted sum of differences over a declared graph, exact, no distance calibration |
| Continuum Laplacian (derivative and limit form) | reject | not used as a criterion; the graph form above stands alone |
| SR/GR Lorentz form | comparator | never decides pass or fail |

## Tests

```sh
python -m pip install -r requirements-dev.txt
python -m pytest tests -q
make coq        # Coq 8.20.1; prints the coqc version first
```

The default `make reproduce` runs every property at its full example count and
takes about 10 to 11 minutes on the author's machine (the time depends on the machine). `IFP_PROP_EXAMPLES=100 make reproduce` is a quick
check only; it lowers the sampled properties, so its `property_stats.json` is
smaller than the committed one and `make reproduce` ends with `NOT REPRODUCED`.

The claims of this file and of `CITATION.cff` are listed one by one, with their
evidence and tier, in `docs/CLAIMS.md`.

The source archive differs between builds only in file modification times.

## Known limitations and next work

Known limitations in v0.1.0:

- `bytes(q)` and `statistics.mean` are handled by Python rather than by a library refusal. The protocol table marks them interpreter-owned, but its sentence "the library cannot change it" (and rows 120 and 122) is too strong: the library has not tried to change them. Both raise Python's own message without the unit; the library could refuse them with the unit (measured), and this is planned.
- `np.multiply` and `np.divide` accept an int subclass and use its `int()` value. If that value differs from the number itself (a subclass that overrides `__int__`), the result is wrong but still labelled EXACT. With `q` = 3 Tick and a subclass `Sub` whose `__int__` returns 100, `np.multiply(Sub(2), q)` gives 300 Tick (correct: 6 Tick) and `np.divide(q, Sub(3))` gives 3/100 Tick (correct: 1 Tick). The operator forms `Sub(2) * q` and `q / Sub(3)` are refused. Plain `int` and NumPy integers give correct values. An `IntEnum` member is also accepted by `np.multiply`, with the correct value, although `E.TWO * q` is refused.
- `q*np.int64(n)` is refused while `np.int64(n)*q` works; this is documented.
- No tests run on Python 3.13.

Next work (planned, not built, not dated and not promised):

- A dynamics module with an explicit evolution rule and declared parameters.
- A tick/graph-step to s, m, kg scale map with declared anchors.
- A parameter sensitivity sweep.
- An operational readout: what an instrument reports, with an error bound.
- Deflection and orbit readouts.
- Building-vibration long-horizon prediction.

## Cite and licence

Author: Yaoharee Lahtee ([ORCID](https://orcid.org/0009-0005-3861-0626),
[GitHub](https://github.com/morrocwi)). Cite using `CITATION.cff`. BSD-3-Clause;
see `LICENSE`. Report vulnerabilities as described in `SECURITY.md`.
