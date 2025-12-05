# BiBoBot Trading Bot – Technical Dossier

This document describes the full functionality of BiBoBot for professional review. It covers system architecture, execution workflow, technical strategy, configuration knobs, operational concerns, and risk‑control logic.

---

## 1. System Overview

| Capability | Detail |
|------------|--------|
| Mode | Autonomous paper trading against Binance Testnet (can be pointed at production) |
| Assets | Any Binance symbol. Defaults to `ETHUSDT` with a FAST scalping profile |
| Core Loop | Fetch price/order book + indicators every 3–5 seconds, score signals, manage open positions, log outcomes |
| Components | `bot.py` orchestrates `config.py`, `data_fetcher.py`, `strategy.py`, `paper_trader.py`, `analytics.py`, `auto_optimizer.py`, `logger_setup.py`, optional `api_server.py` |
| Persistence | Structured logs in `logs/`, rolling JSON analytics (`trade_analysis.json`, `final_trade_analysis.json`) |

---

## 2. Architecture and Data Flow

1. **Configuration (`Config`)**  
   Loads env-driven parameters (symbol, sizing, indicator bounds, volatility profile, etc.) with FAST/Standard defaults. Injected everywhere for consistency.

2. **Data Fetcher**  
   - `get_current_price(symbol)` – live ticker feed.  
   - `get_historical_klines(symbol, interval='1m', limit=100)` – builds pandas frame for indicators.  
   - `get_orderbook_depth(symbol, limit=5)` – depth snapshot used for imbalance, spread, and price sanity.  
   - `get_account_balance(asset)` – optional telemetry for startup logs.

3. **Strategy Layer (`TradingStrategy`)**  
   - Calculates RSI (7 fast periods in FAST profile), MACD, 5/9 EMAs, fast Stochastic oscillator (5/3/3), and EMA-based ATR%.  
   - Scores BUY and SELL signals from indicators + order-book imbalance.  
   - Applies volatility gating, trend filters, and optional RSI overrides.  
   - Builds risk metadata: ATR-derived stop/take targets, trailing parameters.

4. **Paper Execution (`PaperTrader`)**  
   - Tracks balances and a list of discrete positions (multiple concurrent legs).  
   - Each BUY creates a position record with metadata (e.g., ATR stops, manual tags).  
   - SELL can target a single leg or multiple; profits tracked per close.  
   - Provides stats snapshots and aggregated “current_position” for backward compatibility.

5. **Bot Orchestrator (`TradingBot`)**  
   Loop per iteration:
   - pull price/orderbook/klines  
   - check open positions for stop-loss/take-profit triggers using price sanity guard  
   - generate signal + reasoning context  
   - execute trades if BUY/SELL, subject to risk caps  
   - log decisions/trades/portfolio, schedule analytics work asynchronously  
   - apply adaptive backoff on repeated failures

6. **Analytics & Optimizer**  
   - `TradeAnalytics` aggregates trades, win rate, profit factor, risk metrics, and writes periodic reports.  
   - `AutoOptimizer` optionally tweaks config when enough samples exist (guarded by thresholds) and rebuilds the strategy object.

7. **Logging (`TradingLogger`)**  
   - Main log: debug+info for system events, reasoning dumps, trailing-stop moves.  
   - Trades log: colorized BUY/SELL statements with reason & PnL.  
   - Decisions log: JSON-formatted context (indicators, buy/sell scores, risk info).  
   - Errors log: stack traces separate from main noise.

8. **Optional UI/API (`api_server.py` + `ui/`)**  
   Exposes REST endpoints for status, positions (per leg), indicators, manual trades, analytics snapshots, and tailing logs. Designed for lightweight dashboards.

---

## 3. Trading Strategy Details

### 3.1 Indicator Suite

- **RSI (7 FAST / 14 Standard)** – oversold (<25) boosts BUY score, overbought (>75) boosts SELL. Near-threshold (+/-5) provides smaller weights.
- **MACD (12/26/9)** – bullish/bearish crossovers add 1.5 weight, signal-line dominance ±0.5, diff tracked for context.
- **EMA Short/Long (5/9 FAST or 9/21 Standard)** – golden/death cross bonuses (±1.5) plus constant ±0.5 for current alignment.
- **Fast Stochastic Oscillator (5/3/3)** – %K <20 or >80 adds ±1.5, %K/%D relationship adds ±0.5.
- **ATR (EMA-based, 7 FAST / 14 Standard)** – used to compute ATR% (volatility gating) plus ATR-based stop/take targets.
- **Order Book Imbalance** – limit-5 sums of bids/asks produce an imbalance ratio. If beyond threshold (default ±0.2) add configurable weight (0.3) to buy/sell. Spread > `ORDERBOOK_SPREAD_WARN` (0.15%) adds caution text to reasoning.

### 3.2 Signal Scoring and Selection

Context object accumulates `buy_score` and `sell_score` based on the contributions above. After scoring:

1. **Volatility Filter** – `atr_percent` must be between `MIN_ATR_PERCENT` (default 0.05%) and `MAX_ATR_PERCENT`, unless `ALLOW_HIGH_VOLATILITY=True` (default for FAST). Low volatility always rejects trades; high volatility is optional.
2. **Trend Filter** – calculates EMA gap %. BUY requires ≥ `EMA_TREND_THRESHOLD` (0.05%) and SELL ≤ negative threshold unless RSI override triggers (deep oversold/overbought). Adds explanatory text if rejected.
3. **Minimum Scores** – require `MIN_BUY_SCORE`/`MIN_SELL_SCORE` (FAST default 1.0, Standard 2.0). Highest qualifying side becomes the signal; otherwise HOLD.
4. **Risk Metadata** – for BUY signals, the ATR stop/take values, ATR percent, and trailing multiplier are provided to the execution layer for dynamic management.

### 3.3 Position Management

- Each BUY respects:
  - `TRADE_AMOUNT_PERCENT` (7.5% FAST / 10% Standard) and `MAX_POSITION_SIZE_PERCENT` (50%)  
  - `MAX_POSITION_RISK_PERCENT` (2%) combined with ATR stop distance to cap actual BTC size  
  - `MAX_CONCURRENT_POSITIONS` (3 FAST / 2 Standard)
- Paper positions store:
  - entry price/time, amount, free-form metadata  
  - dynamic `stop_loss`, `take_profit`, `trail_multiplier`, and trailing stats when enabled  
  - manual tagging for UI actions
- `check_position_management` runs before scoring. It:
  - Validates ticker price against order-book mid and last close; if deviation exceeds `PRICE_SANITY_MAX_DEVIATION_PERCENT` (0.5% FAST / 0.8% Standard) the system uses the reference price instead of the spike to avoid false triggers.  
  - For each position:
    - advances trailing stop if `highest_price` exceeded  
    - executes SELL if price crosses dynamic stop or take levels  
    - executes SELL if static stop-loss/take-profit thresholds (from `Config`) are met  
  - SELL calls propagate context back into analytics/logs with per-leg profit data.
  - Includes a percent-based trailing stop that activates after `TRAILING_ACTIVATION_PERCENT` gain (0.05% FAST default) and rides price with `TRAILING_DISTANCE_PERCENT` (0.1% FAST default); ATR-based trailing remains a fallback when percent inputs are absent.

---

## 4. Configuration Reference

All parameters live in `.env` (with defaults shown in `config.py` and `.env.example`). Key groups:

### 4.1 Exchange & Symbol

- `BINANCE_API_KEY`, `BINANCE_API_SECRET`, `USE_TESTNET`
- `SYMBOL` (default `ETHUSDT`)
- `VOLATILITY_PROFILE` = `FAST` or `STANDARD` (auto FAST if symbol starts with ETH)

### 4.2 Timing & Amounts

- `INITIAL_BALANCE`
- `TRADE_AMOUNT_PERCENT`
- `CHECK_INTERVAL`
- `MAX_POSITION_SIZE_PERCENT`
- `MAX_POSITION_RISK_PERCENT`
- `MAX_CONCURRENT_POSITIONS`

### 4.3 Signal Thresholds

- `MIN_BUY_SCORE`, `MIN_SELL_SCORE` (FAST defaults 1.0 to encourage frequent signals)
- `RSI_PERIOD`, `RSI_OVERSOLD`, `RSI_OVERBOUGHT`
- `MACD_FAST`, `MACD_SLOW`, `MACD_SIGNAL`
- `EMA_SHORT`, `EMA_LONG`
- `STOCH_K_PERIOD`, `STOCH_D_PERIOD`, `STOCH_SMOOTHING`, `STOCH_OVERSOLD`, `STOCH_OVERBOUGHT`
- `EMA_TREND_THRESHOLD` (set to `0.0` in FAST mode to effectively disable the trend gate)
- `RSI_FORCE_TREND_OVERSOLD`, `RSI_FORCE_TREND_OVERBOUGHT`

### 4.4 Risk & Volatility

- `STOP_LOSS_PERCENT`, `TAKE_PROFIT_PERCENT`
- `ATR_PERIOD`, `ATR_MULTIPLIER_SL`, `ATR_MULTIPLIER_TP`
- `MIN_ATR_PERCENT`, `MAX_ATR_PERCENT`, `ALLOW_HIGH_VOLATILITY`
- `ENABLE_VOLATILITY_FILTER`
- `ENABLE_TRAILING_STOP`
- `TRAILING_ACTIVATION_PERCENT`, `TRAILING_DISTANCE_PERCENT`
- `PRICE_SANITY_MAX_DEVIATION_PERCENT`

### 4.5 Order Book Awareness

- `ORDERBOOK_SPREAD_WARN`
- `ORDERBOOK_IMBALANCE_WEIGHT`
- `ORDERBOOK_IMBALANCE_THRESHOLD`

Environment variables are read at import time; update `.env` and restart to change behavior. `.env.example` provides a comprehensive template for FAST scalping, and README describes how to override to Standard/BTC style.

---

## 5. Logging & Analytics

| Log | Content | Key Fields |
|-----|---------|------------|
| `bot_*.log` | Main operations, reasoning dumps, stop/move notices, system events | Timestamp, level, file/line, message |
| `trades_*.log` | BUY/SELL entries with amounts, balances, reasons, profits | Type, price, amount, reason, PnL |
| `decisions_*.log` | JSON indicators + context per iteration | RSI/MACD/EMA/ATR, orderbook snapshot, buy/sell score, risk |
| `errors_*.log` | Exceptions with stack traces | Auto-managed by logger |

**Analytics:**
- `trade_analysis.json` – running summary (win rate, profit factor, best/worst patterns, recommendations).  
- `final_trade_analysis.json` – exported on shutdown.  
- `TradeAnalytics.print_analysis_report()` prints to console periodically and on exit.  
- `AutoOptimizer` optionally updates config (currently re-instantiates strategy when thresholds met).

---

## 6. API & UI Integration (Optional)

Running `api_server.py` launches a Flask server exposing:

- `/api/status` – balances, PnL, iteration count, open position count.  
- `/api/position` – aggregated and per-leg position data with current/unrealized PnL.  
- `/api/indicators` – latest indicator snapshots plus signal context (great for dashboards).  
- `/api/trades`, `/api/analytics`, `/api/logs` – introspection endpoints.  
- `/api/manual-trade` – buy/sell buttons from the UI (respects concurrency limits and balance).  

Static frontend in `ui/` consumes these endpoints for real-time monitoring.

---

## 7. Operational Guide

1. **Bootstrap**
   - `python -m venv venv && source venv/bin/activate`
   - `pip install -r requirements.txt`
   - `cp .env.example .env` and edit secrets + desired profile.
2. **Run Bot**
   - `python bot.py` (console shows startup config + log file paths).  
   - Optionally run `python api_server.py` in another terminal for UI.
3. **Monitor**
   - Tail `logs/bot_*.log` or `logs/trades_*.log`.  
   - Use UI status endpoint for aggregated info.  
   - During runtime, expect periodic `ANALYSIS` events with recommendations.
4. **Stop**
   - `Ctrl+C` triggers graceful shutdown: stats printout, final analysis, worker cleanup.
5. **Review**
   - Inspect `trade_analysis.json` / final logs for performance.  
   - Adjust `.env` parameters per recommendations, restart.

---

## 8. Testing & Validation

- **Static**: `python3 -m py_compile` on core modules ensures syntax integrity.  
- **Runtime**: recommended to run on Binance Testnet with logging tail; use manual-trade endpoint to sanity-check order handling.  
- **Unit Tests**: `pytest tests/` placeholder (not currently populated); design guidance in `AGENTS.md` suggests mocking `DataFetcher`, feeding deterministic candles to `TradingStrategy`, and verifying `PaperTrader` stop/take behavior.

---

## 9. Key Safety Considerations

- **No real trades by default** – `USE_TESTNET=True`.  
- **Secrets** – `.env` ignored by Git; rotate keys if exposed.  
- **Price Sanity Guard** – prevents acting on isolated ticker spikes by cross-checking order-book mid and candle close; logs warning when fallback used.  
- **Volatility Control** – `ALLOW_HIGH_VOLATILITY` toggles whether ATR spikes block trades.  
- **Position Caps** – concurrency + risk-based sizing prevent over-allocation.  
- **Trailing Stops** – automatically move stop-loss upward when price makes new highs (per position).  
- **Detailed Logs** – ensure post-mortem traceability for every iteration and trade.

---

## 10. Extensibility Notes

- **Indicators** – Add to `TradingStrategy.calculate_indicators` and incorporate into scoring for new signals.  
- **Alternate Exchanges** – Replace `DataFetcher` with exchange-specific client implementing the same interface.  
- **Live Trading** – Switch `USE_TESTNET=False`, supply production keys, and consider tightening price sanity thresholds.  
- **Auto-Optimization** – Implement domain-specific logic in `auto_optimizer.py` to update env/config values persistently.

---

This dossier should give reviewers a precise understanding of BiBoBot’s behavior, tunable levers, and safeguards before deployment or further development. For additional questions, refer to `README.md`, `GUIDE.md`, or in-code docstrings.
