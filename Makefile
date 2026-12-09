COQC ?= coqc
PYTHON ?= python3
# Run from the source tree without installing; an installed copy gives the same results.
export PYTHONPATH := $(CURDIR)/src
PYTEST ?= $(PYTHON) -m pytest -p no:cacheprovider
STRIP_TIME = sed -E 's/ in [0-9.]+s( \([0-9:]+\))?//'
STATS_LOG ?= .property_stats.log

.PHONY: coq verify test doctest docs examples reproduce coverage-map manifest check-manifest mutate

coq:
	$(COQC) --version
	$(COQC) coq/SI_bounds.v
	$(COQC) coq/SI_feasible.v

verify: coq test

test:
	$(PYTEST) tests -q

doctest:
	$(PYTEST) --doctest-modules src/ifp -q

docs:
	$(PYTHON) scripts/check_numpydoc.py

examples:
	$(PYTHON) examples/quickstart.py
	$(PYTHON) examples/recurrence.py
	$(PYTHON) examples/si_interval.py

# One target that runs the tests, the doctests, the docstring check and the
# examples, writes their outputs to $(OUT), and then compares every one of them
# byte for byte with the committed file of the same name in outputs/. The last
# line is "REPRODUCED n/n"; any difference prints the file name and exits
# non-zero. It needs no network.
#
# The test run also records the Hypothesis statistics. The raw log (with timings)
# stays in $(STATS_LOG), which is not kept; property_stats.json holds the
# measured number of generated cases and is the source of the number in README.md.
# The outputs depend on the example count, so a run with IFP_PROP_EXAMPLES set
# does not reproduce the committed files; that is reported, not hidden.
OUT ?= build/reproduced

reproduce:
	mkdir -p $(OUT)
	$(PYTEST) tests -q --hypothesis-show-statistics > $(STATS_LOG) 2>&1 || true
	$(PYTHON) scripts/property_stats.py --strip $(STATS_LOG) | $(STRIP_TIME) > $(OUT)/tests.txt
	$(PYTHON) scripts/property_stats.py $(STATS_LOG) > $(OUT)/property_stats.json
	$(PYTEST) --doctest-modules src/ifp -q 2>&1 | $(STRIP_TIME) > $(OUT)/doctests.txt
	$(PYTHON) scripts/check_numpydoc.py > $(OUT)/numpydoc.txt
	$(PYTHON) examples/quickstart.py > $(OUT)/quickstart.txt
	$(PYTHON) examples/recurrence.py > $(OUT)/recurrence.txt
	$(PYTHON) examples/si_interval.py > $(OUT)/si_interval.txt
	@grep -Eq "failed|error" $(OUT)/tests.txt $(OUT)/doctests.txt && { echo "FAILURES in outputs"; exit 1; } || true
	$(PYTHON) scripts/check_reproduced.py $(OUT) outputs --ignore coverage_map.txt

# One coverage context per test, mapped against the public callables (G2.11).
# The map does not depend on the example count, so a short run is enough:
#   make coverage-map IFP_PROP_EXAMPLES=100
coverage-map:
	$(PYTHON) -m coverage erase
	$(PYTEST) tests -q --cov=ifp --cov-context=test --cov-report= --cov-branch
	$(PYTHON) scripts/coverage_map.py > outputs/coverage_map.txt
	@tail -1 outputs/coverage_map.txt

# Regenerate the manifest last, after reproduce.
manifest:
	LC_ALL=C find README.md CHANGELOG.md CITATION.cff LICENSE MANIFEST.in Makefile REUSE.toml SECURITY.md CONTRIBUTING.md pyproject.toml \
	  LICENSES src tests coq examples scripts outputs docs -type f ! -name '*.pyc' ! -path '*/__pycache__/*' ! -path '*.egg-info/*' ! -path '*/.hypothesis/*' ! -name '*.vo*' ! -name '*.glob' ! -name '.*.aux' \
	  | LC_ALL=C sort | xargs sha256sum > MANIFEST.sha256

check-manifest:
	sha256sum -c MANIFEST.sha256

# Mutation testing of the unit core (quantity, units, si, dimensions).
mutate:
	IFP_PROP_EXAMPLES=40 $(PYTHON) -m mutmut run
