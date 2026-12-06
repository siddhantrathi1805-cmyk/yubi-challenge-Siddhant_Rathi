IMAGE := yubi-mm

.PHONY: run local test bench clean

## One command: build container, run tests + benchmark (< 1 min)
run:
	docker build -t $(IMAGE) . && docker run --rm $(IMAGE)

## Same thing without Docker (Python >= 3.11)
local:
	python3 -m pip install -r requirements.txt
	PYTHONPATH=src python3 -m pytest
	PYTHONPATH=src python3 -m mm

test:
	PYTHONPATH=src python3 -m pytest

bench:
	PYTHONPATH=src python3 -m mm

clean:
	rm -rf .pytest_cache src/mm/__pycache__ tests/__pycache__
