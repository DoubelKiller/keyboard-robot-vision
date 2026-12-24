PYTHON ?= python3
export OMP_THREAD_LIMIT = 1
export PYTHONDONTWRITEBYTECODE = 1

.PHONY: check demo
check:
	$(PYTHON) -m unittest -v test_replay

demo:
	$(PYTHON) replay.py

.PHONY: plot
plot:
	$(PYTHON) plot_targets.py
