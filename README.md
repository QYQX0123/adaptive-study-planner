# Adaptive Study Planner

A small, explainable study-planning prototype built with Python and Streamlit. It turns topic confidence and available daily time into a downloadable schedule.

## Problem and hypothesis

Students may struggle to allocate revision time across topics. This prototype explores whether a simple confidence-based schedule can make planning easier. The hypothesis has not yet been validated with users.

## Features

- Edit topics, confidence and estimated base study time.
- Allocate more time to lower-confidence topics.
- Split sessions into blocks of up to 25 minutes within a daily time budget.
- View the schedule and export it as CSV.

## How the recommendation works

Topics are sorted by ascending confidence. Estimated time is the base time multiplied by 1 + (5 - confidence) / 5, rounded up. Blocks are then placed into consecutive days. This is a transparent heuristic, not a trained AI model or a scientifically validated learning prescription.

## Run locally

Use Python 3.10 or newer.

```bash
python -m venv .venv
# Activate the virtual environment for your operating system
pip install -r requirements.txt
streamlit run app.py
```

## Tests

```bash
python -m unittest -v
```

The tests cover prioritisation, daily time limits, invalid inputs and empty input.

## Limitations and next steps

The planner relies on self-reported confidence and assumes consecutive study days. It does not account for deadlines, breaks or measured learning outcomes. A useful next step is to interview students, observe a planning task and compare the prototype with their current approach. No user study results are claimed here.

## Project files

- `app.py` — interactive interface
- `planner.py` — scheduling logic
- `test_planner.py` — unit tests
