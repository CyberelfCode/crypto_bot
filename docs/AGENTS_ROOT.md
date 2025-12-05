# Repository Guidelines

## Project Structure & Module Organization
Core runtime files (`bot.py`, `bot_with_ui.py`, `config.py`, `strategy.py`, `data_fetcher.py`) stay in the root alongside monitoring helpers such as `analytics.py`, `auto_optimizer.py`, `goal_tracker.py`, and `safety_monitor.py`. Training-only scripts belong in `machine_learning/`, trained artifacts in `models/`, CSV sources in `data/`, and generated outputs in `logs/` or `reports/`. Keep documentation in `docs/`, static UI assets in `ui/`, and archived experiments confined to `backup/`.

## Build, Test, and Development Commands
Create a virtual environment and install dependencies with `python -m venv venv && source venv/bin/activate && pip install -r requirements.txt`. Run the autonomous bot through `python bot.py`, attach the browser UI via `python bot_with_ui.py`, or launch the REST server alone using `python api_server.py`. Refresh models using `python machine_learning/ml_orchestrator_v2.py`, copy the resulting weights into `models/`, then verify them with `python machine_learning/test_model.py` before switching `STRATEGY_TYPE` in `.env`.

## Coding Style & Naming Conventions
Follow the existing Python guidelines: 4-space indentation, snake_case modules and functions, CapWords classes, and docstrings for public methods. Update `config.py` whenever a new `.env` key is introduced so `Config` remains the single source of truth, and keep configuration constants uppercase. Prefer `TradingLogger` for instrumentation, and keep UI filenames in kebab-case to match the shipped client.

## Testing Guidelines
Existing smoke tests live under `machine_learning/`; run `python machine_learning/test_model.py` to confirm new weights and `python machine_learning/test_import.py` to catch missing dependencies. New diagnostics should run from the repo root, exit non-zero on failure, and write clear console output so logs can be pasted into reviews. When changing strategies or pipelines, capture metrics (accuracy, win rate, latency) and store them in `reports/` or reference them directly in the pull request.

## Commit & Pull Request Guidelines
Commits use imperative subject lines under 72 characters plus concise body bullets, mirroring `git log` (`Improve ML strategy scoring`, followed by the why/how). Include `Co-Authored-By` trailers when collaborating with agents or tooling. PRs should summarize intent, list test commands and outputs, call out `.env` or config changes, and attach screenshots or log snippets for UI or trading-loop behavior; link tracking issues whenever they exist.

## Security & Configuration Tips
Treat `.env` and Binance credentials as secrets—never commit them, and share sanitized templates only via `.env.backup`. Default to `USE_TESTNET=True` (or `paper_trader.py`) until `machine_learning/test_model.py` and dry-run logs prove the change is safe. Large artifacts in `data/` or `models/` should remain local unless explicitly needed for review, and rotate keys immediately if they appear in logs.
