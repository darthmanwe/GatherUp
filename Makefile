# GatherUp Review Integrity - automation
# Usage:
#   make install   - install package + dev deps into the active env
#   make answers   - regenerate outputs/answers_kutlu.csv (Q1-Q3 deliverable)
#   make score     - regenerate outputs/suspicion_scores.csv (Q4 model output)
#   make test      - run pytest
#   make report    - execute all notebooks end-to-end and render outputs/report.html
#   make all       - answers + score + test + report
#   make clean     - remove generated outputs and notebook checkpoints

PY ?= python

.PHONY: install answers score test report all clean

install:
	$(PY) -m pip install -e ".[dev]"

answers:
	$(PY) -m review_integrity.cli answers --data data/google_review_screener_data.csv --template answers_template.csv --out outputs/answers_kutlu.csv

score:
	$(PY) -m review_integrity.cli score --data data/google_review_screener_data.csv --out outputs/suspicion_scores.csv

test:
	$(PY) -m pytest -q

report: answers score
	$(PY) -m review_integrity.cli report --scores outputs/suspicion_scores.csv --out outputs/report.html
	$(PY) -m jupyter nbconvert --to notebook --execute --inplace notebooks/01_exploration.ipynb
	$(PY) -m jupyter nbconvert --to notebook --execute --inplace notebooks/02_q1_to_q3.ipynb
	$(PY) -m jupyter nbconvert --to notebook --execute --inplace notebooks/03_q4_suspicion.ipynb
	$(PY) -m jupyter nbconvert --to notebook --execute --inplace notebooks/04_q5_observation.ipynb

all: install answers score test report

clean:
	rm -rf outputs/answers_kutlu.csv outputs/suspicion_scores.csv outputs/report.html
	find . -name "__pycache__" -type d -exec rm -rf {} +
	find . -name ".ipynb_checkpoints" -type d -exec rm -rf {} +
	find . -name ".pytest_cache" -type d -exec rm -rf {} +
