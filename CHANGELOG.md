# Changelog

The format follows [Keep a Changelog 1.1.0](https://keepachangelog.com/en/1.1.0/).
Versions follow [SemVer 2.0.0](https://semver.org/). Before 1.0 the public API may change.

## [0.1.0] - 2026-12-09

### Added

- `Quantity` with native dimension over RD, Tick, Hop, a reader identity and a role.
- Roles MEASURED, CALIBRATION_INPUT (alias CAL), PREDICTION, COMPARATOR.
- `Result`, outward display rounding and a labelled float adapter.
- `ifp.cone`: `in_cone` (x^2 <= v^2 t^2, exact, no square root) and `cone_product` (Q_v = v^2 t^2 - x^2). Observer transforms and the kappa rescaling are not included (PROPOSAL).
- `Bounds` subtraction and negation.
- Property tests with Hypothesis.
- SI units are reached only through `Scale.convert` and `Mapping.convert`, which both check the native dimension and the reader. A Scale needs a reader, positive bounds and an anchor.
- Equality of overlapping intervals raises; hashing is consistent with it.
- A `Result` in a Tick unit, or in an SI unit with a time exponent, carries the reader of its clock; `ticks_per_blink`, `parse_lexeme` and `recurrence` return values with a unit.
- A negative squared speed is refused.
- Physical readouts other than elapsed time are HOLD with no source.
- Every unit or dimension error message names the operation and the units involved.
- `%`, `//`, `divmod`, `round`, `int`, `float`, `complex`, `math.*`, unary `+` and `~`, a format spec and `bool` are refused on a `Quantity`, each with a message that names the unit.
- `@`, `&`, `|`, `^`, `<<`, `>>` (both sides and in place), three-argument `pow`, and every NumPy ufunc and array function are refused on a `Quantity`, each with a message that names the operation and the unit. `docs/NUMBER_PROTOCOLS.md` lists every operator, builtin, `math` function and NumPy entry point with its decision (supported, refused, or raised by the interpreter), and it is generated from the same table that the tests run.
- `make reproduce` compares every generated output byte for byte with the committed file and ends with `REPRODUCED 7/7`; `examples/si_interval.py` shows a native-to-SI scale with an interval error bound on synthetic numbers; `docs/FOR_PHYSICISTS.md` says what the release delivers, and does not, for four checks a physicist is likely to make.

### Removed

- Driven-step, trace-correspondence, moving-geometry, tape, wave and benchmark
  modules, and their Coq files, from the first public release.
