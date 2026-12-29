PYTHON ?= python3
export OPENBLAS_NUM_THREADS := 1
export VECLIB_MAXIMUM_THREADS := 1

.PHONY: test reproduce
test:
	$(PYTHON) -B -m pytest -q -p no:cacheprovider

reproduce:
	@test -n "$$CACHE" || { echo "Set CACHE to the original snapshot outside this repository."; exit 2; }
	$(MAKE) test
	$(PYTHON) -B run.py "$$CACHE" build
	$(PYTHON) -B paper.py build --no-pdf
	$(PYTHON) -B check_results.py build
