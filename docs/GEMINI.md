# Project Overview

This project is an **Autonomous Bitcoin Trading Bot** named BiBoBot. It's designed to trade cryptocurrencies automatically based on technical indicators, offering both paper trading capabilities and comprehensive analytics for self-learning and optimization. The bot uses the Binance API to fetch market data and execute trades.

**Key Features:**
*   **Autonomous Trading:** Fully automated trading based on technical indicators.
*   **Paper Trading:** Simulate trades without risking real capital, leveraging the Binance Testnet.
*   **Technical Indicators:** Employs a multi-indicator approach including RSI, MACD, EMA, and Stochastic Oscillator for signal generation.
*   **Self-Learning:** Analyzes past trades to identify patterns, generate performance reports, and suggest parameter adjustments.
*   **Comprehensive Logging:** Detailed logging for trades, decisions, errors, and system events, saved to timestamped files.
*   **Risk Management:** Includes built-in stop-loss, take-profit mechanisms, trailing stops, position sizing, and price sanity checks.
*   **Auto-Optimization:** Automatically adjusts strategy parameters (e.g., RSI thresholds, ATR multipliers) based on trade analysis to improve performance.
*   **Stacked Positions:** Supports opening multiple positions concurrently for laddered entries/exits.

**Core Technologies:**
*   **Python:** The primary programming language.
*   **Binance API:** For fetching market data and executing trades (via `python-binance` library).
*   **pandas:** For data manipulation, especially with historical klines.
*   **ta (Technical Analysis Library):** For calculating various technical indicators.
*   **python-dotenv:** For managing environment variables.

**Architecture:**
The bot's architecture is modular, with distinct components handling specific responsibilities:
*   `bot.py`: The main entry point, orchestrating the trading loop, component initialization, and graceful shutdown.
*   `config.py`: Centralized configuration management, loading parameters from `.env` and defining volatility profiles (`FAST`, `STANDARD`).
*   `data_fetcher.py`: Responsible for all interactions with the Binance API, fetching real-time and historical market data.
*   `strategy.py`: Implements the core trading logic, calculating technical indicators and generating buy/sell/hold signals based on weighted criteria, volatility checks, and trend confirmation.
*   `paper_trader.py`: Provides a simulated trading environment for testing strategies, managing balances, positions, and recording simulated trades.
*   `analytics.py`: Performs comprehensive analysis of trade history, calculates performance metrics, identifies patterns, and generates recommendations.
*   `auto_optimizer.py`: Leverages the analysis from `analytics.py` to automatically adjust `config.py` parameters to optimize the trading strategy.
*   `logger_setup.py`: Manages the detailed logging system, creating separate timestamped log files for different event types.

# Building and Running

## Installation

1.  **Install dependencies:**
    ```bash
    pip install -r requirements.txt
    ```

2.  **Configure Environment Variables:**
    Copy the environment template and configure your Binance API credentials and other trading parameters:
    ```bash
    cp .env.example .env
    ```
    Edit the `.env` file to add your `BINANCE_API_KEY`, `BINANCE_API_SECRET`, and other settings. For paper trading, `USE_TESTNET` should be set to `True`.

## Usage

To run the bot:
```bash
python bot.py
```

The bot will connect to Binance (testnet by default), monitor prices, analyze technical indicators, execute trades based on signals, and log all activities.

Stop the bot gracefully by pressing `Ctrl+C`.

## Configuration

All configurable parameters are managed in `config.py` and loaded from the `.env` file. Key parameters include:
*   `BINANCE_API_KEY`, `BINANCE_API_SECRET`, `USE_TESTNET`
*   `SYMBOL`: Trading pair (e.g., `ETHUSDT`)
*   `VOLATILITY_PROFILE`: `FAST` (default for ETH) or `STANDARD` (for BTC-style pacing), which adjusts several other parameters.
*   `INITIAL_BALANCE`, `TRADE_AMOUNT_PERCENT`, `CHECK_INTERVAL`
*   RSI, MACD, EMA, Stochastic Oscillator parameters
*   Risk management parameters: `STOP_LOSS_PERCENT`, `TAKE_PROFIT_PERCENT`, `ATR_MULTIPLIER_SL`, `ATR_MULTIPLIER_TP`, `MAX_CONCURRENT_POSITIONS`, `ENABLE_TRAILING_STOP`, `PRICE_SANITY_MAX_DEVIATION_PERCENT`, `ALLOW_HIGH_VOLATILITY`.

## Customization

*   **Quick Trade Profiles:** Adjust `VOLATILITY_PROFILE` in `.env` or individual parameters in `config.py` to tune for different market conditions (e.g., `FAST` for scalping, `STANDARD` for slower pacing).
*   **Adjusting Indicators:** Modify constants in `config.py` for RSI, MACD, EMA, Stochastic settings, as well as stop loss/take profit percentages and position sizing.
*   **Adding New Indicators:**
    1.  Add indicator calculation logic to `strategy.py`.
    2.  Update signal generation logic in `strategy.py`.
    3.  Add the new indicator to decision logging in `logger_setup.py`.
*   **Changing Strategy:** Modify `strategy.generate_signal()` in `strategy.py` to implement entirely new trading logic.

# Development Conventions



*   **Logging:** The project uses a comprehensive logging system (`logger_setup.py`) with multiple log files for different types of events. When adding new features or debugging, ensure appropriate logging messages are used.

*   **Configuration:** All dynamic parameters should be managed through `config.py` and sourced from `.env` to maintain configurability and avoid hardcoding.

*   **Modularity:** The project is structured with clear separation of concerns (e.g., data fetching, strategy, trading simulation, analytics). Maintain this modularity when extending functionality.

*   **Testing:** Paper trading (`paper_trader.py`) is designed for testing strategies. Thoroughly test any new strategy or parameter changes in the paper trading environment before considering live trading.

*   **Self-learning:** The `analytics.py` and `auto_optimizer.py` modules facilitate continuous improvement. New features should ideally integrate with or contribute to this self-learning mechanism if relevant.



# Self-Learning ML Framework



This project includes a self-learning framework that enables the bot to learn from its past performance and automatically improve its trading strategy. This is achieved through an automated ML pipeline that retrains, evaluates, and deploys new models.



Key components of this framework include:

*   **`ml_orchestrator.py`**: Manages the entire ML lifecycle, from data processing to model deployment.

*   **`ml_strategy.py`**: A trading strategy that uses the deployed ML model to generate signals.

*   **Dynamic Strategy Switching**: The bot can be configured to use either the `rule_based` strategy or the `ml` strategy via the `.env` file.

*   **Performance Monitoring**: A monitoring system (`ml_monitor.py`) tracks the live performance of the ML model and logs alerts if performance degrades.



For detailed documentation on the ML framework and how to use the self-learning system, please see the `ML.md` file.



# Disclaimer



This bot is for educational purposes. Trading cryptocurrencies involves substantial risk of loss. Past performance does not guarantee future results. Only trade with money you can afford to lose.
