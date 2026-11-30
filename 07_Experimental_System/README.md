# Experimental system

English release of v0.3.0. Python 3.10+; Chrome or Edge. The server uses Python's standard library.

## Run

```sh
python run.py
```

Participant interface: `http://127.0.0.1:8765/`

Researcher console: `http://127.0.0.1:8765/research`

The application starts in offline demo mode. For a live run, set `DASHSCOPE_API_KEY` in a local `api.env` copied from `api.env.example`, and select Live mode in the connection settings. The configured historical model is `qwen3.8-max-2026-09-02`, temperature 0.2, thinking disabled. The English release uses English task text and model instructions.

## Components

| File | Function |
|---|---|
| `app/server.py` | Local HTTP server, allocation, prompt construction, model calls and session state |
| `app/index.html` | Participant interface |
| `app/review.py` | Dialogue-based draft generation and source validation |
| `app/researcher.py`, `app/research.html` | Generic outcome rating and researcher console |
| `app/materials.json`, `app/task_A.txt`, `app/task_B.txt` | Task specifications |
| `research_materials/issue_reference.md` | Task issue reference |
| `tools/` | Task generation, sequence allocation, local export and score calculation |
| `tests/` | Automated tests with synthetic fixtures |

## Task cards and tests

```sh
python tools/build_materials.py
python -m unittest discover -s tests -v
```

Printable cards: `printable_materials/task_cards.html`.

The local test suite exercises the offline workflow with synthetic fixtures. Rapid sequential requests may intermittently encounter the session action lock (HTTP 400); the distributed experimental implementation is retained unchanged.

New sessions and exports are stored locally under `study_data/` and `export_*/`. The source package contains no historical sessions, recordings, rating records or credentials.
