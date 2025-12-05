# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

BiBoBot is an autonomous cryptocurrency trading bot with machine learning capabilities. The bot can operate in three modes:
1. **Rule-based strategy** (`STRATEGY_TYPE=rule_based`): Uses technical indicators (RSI, MACD, EMA, Stochastic Oscillator, ATR) with weighted scoring
2. **ML V1 strategy** (`STRATEGY_TYPE=ml`): Legacy ML that mimics rule-based decisions (echo chamber problem - not recommended)
3. **ML V2 strategy** (`STRATEGY_TYPE=ml_v2`): **RECOMMENDED** - Predicts market profitability using trained RandomForest models

The bot features a self-learning framework that automatically retrains models, evaluates performance on profitability metrics, and promotes better models to production without manual intervention.

## Core Architecture

### Main Components

- **`bot.py`**: Main bot orchestrator that runs the trading loop
  - Initializes all components (data fetcher, paper trader, strategy, analytics)
  - Runs continuous trading loop with configurable check intervals
  - Manages position tracking and trade execution
  - Integrates with ModelMonitor for ML strategy performance tracking

- **`config.py`**: Centralized configuration using environment variables from `.env`
  - All trading parameters, technical indicator settings, risk management rules
  - Supports volatility profiles (FAST mode optimized for high-frequency trading)
  - Strategy selection via `STRATEGY_TYPE` environment variable

- **`strategy.py`**: Rule-based trading strategy
  - Calculates technical indicators using the `ta` library
  - Generates BUY/SELL/HOLD signals with weighted scoring system
  - Includes volatility filtering and orderbook analysis
  - Returns signal plus detailed context for logging and ML training

- **`ml_strategy.py`**: ML-based trading strategy (extends `TradingStrategy`)
  - Loads production model from `models/production_model.pkl`
  - Uses preprocessor from `models/preprocessor.pkl`
  - Generates signals with confidence scores using `predict_proba()`
  - Applies same minimum score filtering as rule-based strategy

- **`paper_trader.py`**: Simulated trading environment
  - Manages virtual USDT and crypto balances
  - Tracks multiple concurrent positions with metadata
  - Executes simulated buy/sell orders
  - Calculates profit/loss for closed positions

- **`data_fetcher.py`**: Binance API integration
  - Fetches historical kline/candlestick data
  - Gets current prices and orderbook data
  - Supports both testnet and production Binance API

- **`analytics.py`**: Trade performance analysis
  - Tracks trade history and calculates performance metrics
  - Win rate, profit factor, average winner/loser
  - Pattern identification for winning vs losing trades

- **`auto_optimizer.py`**: Automated parameter optimization
  - Adjusts strategy parameters based on performance
  - Modifies RSI thresholds, stop loss, take profit based on win rate and profit factor

### ML Pipeline Components

- **`ml_orchestrator.py`**: Orchestrates the complete ML lifecycle
  1. Runs `prepare_training_data.py` to convert logs to CSV
  2. Preprocesses data using `ml_preprocessing.py`
  3. Trains new RandomForest model
  4. Evaluates against current production model
  5. Promotes new model if accuracy is better

- **`prepare_training_data.py`**: Parses structured log files
  - Converts `logs/decisions_*.log` to `data/decisions_dataset.csv`
  - Converts `logs/trades_*.log` to `data/trades_dataset.csv`
  - Extracts JSON context data from decision logs

- **`ml_preprocessing.py`**: Feature engineering and preprocessing
  - Aligns decision data with trade outcomes
  - Extracts features from context JSON (technical indicators, orderbook data)
  - Creates preprocessing pipeline (imputation, scaling, encoding)
  - Saves fitted preprocessor to `models/preprocessor.pkl`

- **`ml_monitor.py`**: Live model performance monitoring
  - Tracks predictions and their actual outcomes
  - Calculates live accuracy on recent trades
  - Logs alerts to `logs/ml_alerts.log` when performance degrades

### Supporting Components

- **`logger_setup.py`**: Enhanced logging infrastructure
  - Separate log files for decisions, trades, system events, errors
  - Structured logging with context data in JSON format
  - Color-coded console output

- **`generate_daily_report.py`**: Generates HTML reports from trade data

- **`api_server.py`**: Flask REST API for web UI
  - Exposes bot status, positions, trades, analytics
  - Serves static UI files from `ui/` directory
  - Runs in separate thread alongside bot

## Common Development Tasks

### Running the Bot

```bash
# Rule-based strategy (generates training data)
python bot.py

# ML-based strategy (requires trained models)
# Set STRATEGY_TYPE=ml in .env first
python bot.py
```

### Training ML Models

```bash
# 1. Generate training data by running bot in rule_based mode first
# 2. Run the ML orchestrator to create/update models
python ml_orchestrator.py

# This will:
# - Convert logs to structured datasets
# - Preprocess features
# - Train new model
# - Evaluate and promote if better than current production model
```

### Running with API Server

```bash
# Bot can optionally start Flask API server for web UI
# Set up in bot initialization or run api_server.py separately
```

### Environment Setup

```bash
# Install dependencies
pip install -r requirements.txt

# Configure .env file with:
# - BINANCE_API_KEY and BINANCE_API_SECRET
# - SYMBOL (default: ETHUSDT)
# - STRATEGY_TYPE (rule_based or ml)
# - USE_TESTNET (True/False)
# - Trading parameters (see config.py for full list)
```

## Key Design Patterns

### Strategy Pattern
Both `TradingStrategy` and `MLTradingStrategy` implement the same `generate_signal(df, orderbook)` interface, returning `(signal, context)`. This allows the bot to switch strategies via configuration.

### Context Logging for ML
The rule-based strategy logs all decision context (scores, indicators, orderbook data) in structured format. This context becomes training features for the ML model, creating a feedback loop where:
1. Rule-based decisions generate labeled training data
2. ML model learns patterns from this data
3. ML strategy can then run autonomously

### Model Promotion Workflow
The ML orchestrator implements an automated A/B testing approach:
- New models are evaluated on the same test set as production
- Only promoted if accuracy improves
- Old production models are archived with timestamps
- This ensures the bot continuously improves without regression

### Position Management
The bot supports multiple concurrent positions (configurable via `MAX_CONCURRENT_POSITIONS`). Each position tracks:
- Entry price, amount, entry time
- Metadata (strategy signals, context)
- Used for stop loss, take profit, and trailing stop calculations

## Data Flow

1. **Trading Loop** (`bot.py`):
   - Fetches market data → Calculates indicators → Generates signal
   - Executes trades → Logs decisions and trades → Updates analytics

2. **ML Training Pipeline**:
   - Structured logs → CSV datasets → Feature engineering
   - Train model → Evaluate → Promote if better
   - New production model used by bot on next run

3. **Monitoring**:
   - ML predictions recorded → Trade outcomes tracked
   - Performance calculated → Alerts if degradation detected

## Important Configuration Notes

- **FAST volatility profile**: Optimized for high-frequency trading with shorter intervals (3s check interval, 7-period RSI)
- **Volatility filtering**: Can be disabled via `ENABLE_VOLATILITY_FILTER=False` or allowed via `ALLOW_HIGH_VOLATILITY=True`
- **Dynamic risk management**: Stop loss and take profit can use ATR multipliers for volatility-adjusted position sizing
- **Trailing stops**: Optional trailing stop activation when profit reaches threshold

## File Locations

- **Logs**: `logs/` - Bot logs, decision logs, trade logs, ML alerts
- **Data**: `data/` - CSV datasets for ML training
- **Models**: `models/` - Trained models and preprocessor
  - `production_model.pkl` - Current production model
  - `preprocessor.pkl` - Fitted preprocessing pipeline
  - Timestamped model archives
- **Reports**: `reports/` - Generated HTML reports
- **UI**: `ui/` - Web interface static files

## Testing Approach

The bot uses paper trading by default (simulated execution). To test:
1. Set `USE_TESTNET=True` in `.env` to use Binance testnet
2. Monitor `logs/` directory for decision and trade logs
3. Check analytics output for performance metrics
4. Use `api_server.py` web UI to visualize trades in real-time

## Grid Bot (Separate Module)

The `gridbot/` directory contains a separate grid trading bot implementation with its own configuration, API server, and UI. This is independent of the main ML-enabled bot.
