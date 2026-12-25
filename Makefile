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

# Render the annotations separately to keep the archived photos intact.
.PHONY: overlay
overlay:
	@set -eu; tmp=$$(mktemp -d); trap 'rm -rf "$$tmp"' EXIT; \
	for view in before after; do \
		$(PYTHON) plot_detections.py "$$view" > "$$tmp/layer.svg"; \
		inkscape "$$tmp/layer.svg" --export-filename="$$tmp/layer.png"; \
		output=examples/key-fit.jpg; \
		if [ "$$view" = after ]; then output=examples/key-fit-shifted.jpg; fi; \
		magick "examples/keyboard_$$view.png" "$$tmp/layer.png" -composite \
			-crop 640x390+0+0 +repage -strip -sampling-factor 4:4:4 -quality 94 "$$output"; \
	done
