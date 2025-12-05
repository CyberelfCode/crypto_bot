# Repository Guidelines

## Project Structure & Module Organization
BiBoBot is a single Python service, so most modules live in the repo root. `bot.py` glues together `config.py` (env-driven defaults), `data_fetcher.py`, `paper_trader.py`, `strategy.py`, `analytics.py`, `auto_optimizer.py`, and `logger_setup.py`; generated JSON reports and rotating log files stay inside `logs/`. Keep `.env` local, mirror new variables in `.env.example`, and document behavioral notes in `README.md`, `GUIDE.md`, or `DEVELOPMENT.md`.

## Build, Test, and Development Commands
- `python -m venv venv && source venv/bin/activate` – create/enter the virtual environment shared by contributors.
- `pip install -r requirements.txt` – install pandas, numpy, python-binance, python-dotenv, and the remaining runtime dependencies.
- `python bot.py` – run the full trading loop; tail `logs/bot_*.log` and `logs/trades_*.log` while iterating locally.
- `python -m pytest tests/` – execute the automated suite once you add tests; treat warnings as failures.

## Coding Style & Naming Conventions
Follow PEP 8 with four-space indentation, snake_case functions, PascalCase classes, and uppercase constants in `Config`. Prefer type hints and docstrings that explain intent, and reuse `TradingLogger` instead of ad-hoc prints. Keep business logic inside `TradingStrategy` or helper classes so behavior remains unit-testable and consistent with the log structure.

## Testing Guidelines
New functionality should land with pytest coverage housed in a `tests/` folder (create it if absent). Mock `DataFetcher` responses, feed deterministic candles to `TradingStrategy`, and assert how `PaperTrader` enforces stops, take-profit triggers, and optimizer adjustments. Aim for roughly 80% coverage on fresh modules, name files `test_<module>.py`, and avoid network calls or live keys so the suite stays hermetic.

## Commit & Pull Request Guidelines
Use imperative commit messages such as `Refine RSI thresholds` and keep subjects under ~72 characters; separate refactors from behavior changes when practical. Pull requests should link any tracking issue, summarize risk/strategy impact, show `pytest` output (or explain why it is absent), and attach relevant log snippets from `logs/bot_*.log` for reviewer context. Mention config changes explicitly and describe manual verification steps like “Ran `python bot.py` on Testnet for 5 min.”

## Security & Configuration Tips
Run against Binance Testnet keys by default, store secrets only in `.env`, and rotate them if they leak into logs. Ensure `.env`, `logs/`, `trade_analysis*.json`, checkpoints, and notebooks remain gitignored, and scrub artifacts before sharing logs in reviews. Whenever you add a configuration flag, update `.env.example` plus the README so others can reproduce the environment without exposing production credentials.
