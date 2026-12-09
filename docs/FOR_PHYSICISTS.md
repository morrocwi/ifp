# For physicists: four checks, answered for version 0.1.0

Version 0.1.0 is a units-safe exact calculator. It is not a dynamics code. This
page takes four checks a physicist is likely to make and says, for each, what the
release delivers and what it does not. Where something is not in 0.1.0, the
page says so and, at most, calls it planned. Planned means not built, not dated
and not promised.

## Check 1: does one command reproduce the reported numbers?

Delivered in 0.1.0. From a source checkout, with the development requirements
installed (`python -m pip install -r requirements-dev.txt`):

```sh
make reproduce
```

It runs the test suite (with Hypothesis statistics), the doctests, the docstring
check and the three examples, writes each output to `build/reproduced/`, then
compares every one of those files byte for byte with the committed file of the
same name in `outputs/`. The expected last line is:

```text
REPRODUCED 7/7
```

Any difference prints the file name (`DIFFERS`, `NOT GENERATED` or `NOT COMMITTED`)
and the last line becomes `NOT REPRODUCED k/7` with a non-zero exit code. The
checker is `scripts/check_reproduced.py`; its tests are in
`tests/test_check_reproduced.py`.

The seven compared files are `outputs/tests.txt`, `outputs/doctests.txt`,
`outputs/numpydoc.txt`, `outputs/property_stats.json`, `outputs/quickstart.txt`,
`outputs/recurrence.txt` and `outputs/si_interval.txt`. `outputs/coverage_map.txt`
comes from a different target (`make coverage-map`) and is not part of this check.

Not delivered:

- The default run takes about 10 to 11 minutes on the author's machine. A run
  with a lower `IFP_PROP_EXAMPLES` finishes sooner but cannot reproduce the
  committed `property_stats.json`; it reports that instead of passing.
- The committed outputs come from Python 3.11 with exactly the packages of
  `requirements-dev.txt`, which does not include NumPy. The committed test
  record records the number of passed and skipped tests, and the skipped ones are the
  rows of the number-protocol table that need NumPy or a newer Python, so
  another interpreter version or an installed NumPy changes that file and the
  check then ends with `NOT REPRODUCED`. That is a statement about the
  environment, not about the library.
- `make reproduce` does not run Coq. Run `make coq` for that (it needs `coqc`).
- No data replay and no dynamics run is part of it, because neither is in 0.1.0.

## Check 2: is the core evolution rule an explicit equation with no hidden tuning?

Not in 0.1.0. The release has no evolution rule: nothing in it advances a state
in time. Dynamics is planned for a later milestone. This page writes no
equation for it, because an equation stated before it is built, registered and
tested would be a claim without evidence.

What 0.1.0 does contain are exact finite computations with declared inputs, for
example the cone product (`ifp.cone`) and the recurrence decoder
(`ifp.signal`). They are not an evolution rule. Every declared choice in the
release is listed in `docs/CLAIMS.md` with status `declared choice`, for example
`ifp.signal.SHORT_SERIES`.

## Check 3: are light deflection and orbits defined quantitatively?

Not in 0.1.0. The release has no light-deflection quantity and no orbit
quantity, and it computes no angle or period. The README lists every physical
readout other than elapsed time as HOLD: the call returns a reason code and no
value. Both topics are planned; nothing about them is claimed here.

## Check 4: is the SI mapping transparent about error bounds, and does it explain the long-horizon failure?

Partly delivered. The SI mapping exists and its error bound is an exact
interval. A statement about long-horizon prediction is outside 0.1.0.

What exists:

- `ifp.si.fit` intersects the per-anchor scale intervals (SI unit per native
  unit) of the calibration anchors. It is not a fit to a theory. It refuses
  inconsistent anchors (`INCONSISTENT_ANCHORS`) and a result wider than the
  width you allow (`SCALE_NOT_RESOLVED`).
- `ifp.si.validate` takes a held-out row and returns the exact enclosure
  `[lower, upper]` of the absolute error in the target unit, and a verdict
  PASS, FAIL or HOLD against a tolerance you state. Overlap alone is not a
  PASS.
- The unit label `m/s^2` is in the declared unit table. A converted value
  always carries the role `CALIBRATION_INPUT`, so it cannot be passed off as a
  prediction.
- `coq/SI_bounds.v` and `coq/SI_feasible.v` hold 9 closed statements about
  rational intervals (no `Admitted`, no `Axiom`): for example that a point in
  two intervals lies in their intersection, and that two disjoint intervals
  admit no common scale. They do not prove the Python code, which is related to
  them by tests only. Run `make coq` to check them.

A minimal runnable example, on a small synthetic sample (the numbers are made
up in `examples/si_interval.py`; they are not measurements and no real data is
used):

```sh
python examples/si_interval.py
```

with `src` on the path (a source checkout without installing: `PYTHONPATH=src`).
Expected output, also committed as `outputs/si_interval.txt` and compared by
`make reproduce`:

```text
scale [m/s^2 per native unit]: 99/50 101/50
error enclosure [m/s^2]: 0 4/25 m/s^2
verdict at tolerance 3/10: PASS
3 native units -> 297/50 303/50 m/s^2 CALIBRATION_INPUT
```

Reading it: two calibration anchors bound the scale to the exact interval
[99/50, 101/50] m/s^2 per native unit. A held-out row then has an absolute error
between 0 and 4/25 m/s^2, which is inside the tolerance 3/10, so the verdict is
PASS. The bound comes from the declared intervals of the inputs, so it is only
as honest as those declared intervals. The unit `m/s^2` is a label that the
scale attaches; nothing checks the instrument behind the inputs.

Not delivered:

- Long-horizon prediction is outside 0.1.0. The release predicts no time
  series, so it has no long-horizon result to explain, and it makes no claim
  about one. The interval bound above covers one conversion of one value, not an
  error that grows over many steps.
- No real building-vibration data is shipped, and no instrument uncertainty
  model. The example is synthetic.
- No comparison against a baseline predictor is shipped.
