# Adaptive Study Planner

A bilingual Streamlit prototype for planning exam revision, tracking study time and reviewing learning patterns. It uses an explainable scheduling heuristic and offers optional AI-generated quizzes.

## Features

- **Study Planner** — Enter topics, confidence, estimated minutes and exam dates. Set a daily time budget and optionally include spaced reviews.
- **Progress Tracker** — Log study minutes and self-rated confidence. Remaining work is rescheduled automatically. Adjust the daily budget to replan.
- **Analytics Dashboard** — View completion, logged time by topic and day, confidence trends and quiz scores.
- **AI Quiz** — Choose OpenAI, DeepSeek, Gemini or a local Ollama model to generate three multiple-choice questions. Review explanations and optionally add a 15-minute follow-up to a matching planned topic.
- **English / 中文** — Switch the interface language in the sidebar. CSV schedule headings follow the selection. User-entered text remains unchanged.

## Run locally

Use Python 3.10 or newer. From the project folder in PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m streamlit run app.py
```

Open the local URL shown in the terminal. Stop the server with Ctrl+C.

## Using the planner

1. Enter an exam date for each topic, choose a start date and daily budget, and create a plan.
2. Log completed time in Progress Tracker. The upcoming schedule uses the remaining work and available daily time.
3. Review the dashboard and adjust the budget if needed. The planner warns when work cannot fit before the exam.
4. To use AI Quiz, select a provider, enter a topic matching your plan and add notes. Cloud providers require their own API key and an available model. Consent before generating. API usage may incur charges. Review generated answers for accuracy.

API keys are held in the running session and are not written to the local study data file. Notes are sent to the selected cloud provider only when generation is requested. Ollama uses the local server at `localhost:11434` and requires no key. Quiz results are saved when a plan exists. No AI service is required for the other features.

### Local Ollama setup

Install Ollama from https://ollama.com/ and start it. In a terminal, download a local model:

```powershell
ollama pull qwen2.5:3b
```

Select **Ollama** in AI Quiz and enter `qwen2.5:3b` as the model. Generation speed depends on your computer. The app does not download models automatically.

The local model is kept loaded for up to 10 minutes after a request to reduce repeat loading. This uses memory while the model is loaded. The page shows a waiting message during generation.

## Scheduling assumptions

Initial study time is the base estimate multiplied by 1 + (5 - confidence) / 5, rounded up. Optional reviews target gaps of 1, 2 and 4 days after the preceding stage finishes. The scheduler prioritises earlier deadlines, then lower confidence, and splits work into blocks of at most 25 minutes. Exam day is excluded. Logged time consumes that day's budget. If there is insufficient time or a review gap cannot fit, the remaining work is shown as unscheduled.

This is a heuristic prototype. Its estimates and review intervals have not been validated in a learning study. It does not guarantee an optimal schedule.

## Local data

The app saves a single local plan, logs and quiz scores to `.local_data/planner.json` in the working directory. This folder is ignored by Git. Set `STUDY_PLANNER_DATA` to use another file. Creating a replacement plan clears the previous plan and its logs after confirmation. This prototype is intended for a single local user.

## Tests

```powershell
.\.venv\Scripts\python.exe -m unittest -v
```

Tests cover scheduling, capacity conflicts, progress logging, local persistence, bilingual UI, provider selection and the quiz follow-up workflow. Provider responses are mocked in tests. Live cloud requests require your own key and network access, while Ollama requires a running local model.

## Files

- `app.py` — bilingual Streamlit interface
- `workflow.py` — scheduling, progress and local storage
- `quiz.py` — optional AI quiz generation and validation
- `test_workflow.py`, `test_ui.py` — automated tests
