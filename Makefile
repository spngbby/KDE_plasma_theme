PYTHON ?= python3
export PYTHONPATH := src

.PHONY: test build install run clean

test:
	$(PYTHON) -m unittest discover -s tests -v

build:
	$(PYTHON) -m kdethemegen build noi_goat.png --name NoiGoat --out dist \
		--resolution 1920x1080 --resolution 2560x1440

install:
	$(PYTHON) -m kdethemegen install dist/NoiGoat

run:
	$(PYTHON) -m kdethemegen app

clean:
	rm -rf .cache
