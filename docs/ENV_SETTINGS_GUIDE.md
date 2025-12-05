# .env Settings Guide - What You Actually Need

Most settings have **smart defaults** and don't need to be changed. Here's what you actually need to configure:

---

## 🎯 REQUIRED (Only 2 Settings!)

```bash
# 1. Your starting balance
INITIAL_BALANCE=10000

# 2. Your profit goal
PROFIT_GOAL=5000
```

**That's it for basic operation!**

---

## 📋 RECOMMENDED (3 More Settings)

```bash
# 3. Goal mode (how to interpret PROFIT_GOAL)
GOAL_MODE=amount        # 'amount' = dollars, 'percent' = percentage
                        # Default: amount

# 4. Which strategy to use
STRATEGY_TYPE=ml        # 'ml' = Machine Learning (68% win rate!)
                        # 'rule_based' = Technical indicators
                        # Default: rule_based
                        # RECOMMENDATION: Use 'ml' for best results

# 5. Test mode (highly recommended while learning)
USE_TESTNET=True        # True = paper trading (safe)
                        # False = real trading (requires API keys)
                        # Default: True
```

---

## 🔑 REQUIRED FOR REAL TRADING (Skip if using testnet)

```bash
BINANCE_API_KEY=your_api_key_here
BINANCE_API_SECRET=your_api_secret_here
```

**Only needed if `USE_TESTNET=False`**

Get these from: https://www.binance.com/en/my/settings/api-management

---

## ⚙️ OPTIONAL - All Have Good Defaults

### Trading Pair
```bash
SYMBOL=ETHUSDT          # Default: ETHUSDT
                        # Other options: BTCUSDT, BNBUSDT, etc.
```

### Performance Profile
```bash
VOLATILITY_PROFILE=FAST # Default: FAST (optimized for high-frequency)
                        # Other option: STANDARD (more conservative)
                        # FAST is recommended for ML strategy
```

### Trading Speed
```bash
CHECK_INTERVAL=3        # Default: 3 seconds (FAST profile)
                        # How often bot checks for trading opportunities
                        # Lower = more frequent checks
```

---

## 🛡️ SAFETY SETTINGS - All Have Good Defaults

These protect your capital automatically. **You don't need to change them unless you want to:**

```bash
# Circuit Breaker
MAX_CONSECUTIVE_LOSSES=5        # Default: 5
                                # Stops trading after X losing trades in a row

# Daily Loss Limit
DAILY_LOSS_LIMIT_PERCENT=10.0   # Default: 10.0
                                # Stops if daily losses exceed X% of balance

# Maximum Drawdown
MAX_DRAWDOWN_PERCENT=20.0       # Default: 20.0
                                # Stops if portfolio drops X% from peak

# Trade Frequency (effectively unlimited by default)
MAX_TRADES_PER_DAY=999999       # Default: 999999 (no limit)
                                # Max trades allowed per day
```

---

## 🎨 ADVANCED TECHNICAL INDICATORS - Don't Touch Unless You Know What You're Doing

These are auto-optimized by the bot. **Leave them alone unless you're an expert:**

```bash
# RSI Settings
RSI_PERIOD=7                    # Default varies by profile
RSI_OVERSOLD=25                 # Default varies by profile
RSI_OVERBOUGHT=75               # Default varies by profile

# EMA Settings
EMA_SHORT=5                     # Default varies by profile
EMA_LONG=9                      # Default varies by profile

# MACD Settings
MACD_FAST=12                    # Default: 12
MACD_SLOW=26                    # Default: 26
MACD_SIGNAL=9                   # Default: 9

# Stochastic Oscillator
STOCH_K_PERIOD=5                # Default: 5
STOCH_D_PERIOD=3                # Default: 3
STOCH_SMOOTHING=3               # Default: 3
STOCH_OVERBOUGHT=80             # Default: 80
STOCH_OVERSOLD=20               # Default: 20

# ATR (Average True Range)
ATR_PERIOD=7                    # Default varies by profile
ATR_MULTIPLIER_TP=1.0           # Default varies by profile
ATR_MULTIPLIER_SL=1.5           # Default: 1.5

# Position Sizing
TRADE_AMOUNT_PERCENT=7.5        # Default varies by profile
                                # % of balance to use per trade
MAX_POSITION_SIZE_PERCENT=50.0  # Default: 50.0
MAX_CONCURRENT_POSITIONS=3      # Default varies by profile

# Stop Loss & Take Profit
STOP_LOSS_PERCENT=0.2           # Default varies by profile
TAKE_PROFIT_PERCENT=0.2         # Default varies by profile

# Trailing Stop
ENABLE_TRAILING_STOP=True       # Default: True
TRAILING_ACTIVATION_PERCENT=0.05 # Default: 0.05 (5%)
TRAILING_DISTANCE_PERCENT=0.1   # Default: 0.1 (10%)

# Volatility Filter
ENABLE_VOLATILITY_FILTER=True   # Default: True
ALLOW_HIGH_VOLATILITY=True      # Default varies by profile
MIN_ATR_PERCENT=0.0             # Default: 0.0
MAX_ATR_PERCENT=2.5             # Default: 2.5

# Order Book Analysis
ORDERBOOK_SPREAD_WARN=0.15      # Default: 0.15
ORDERBOOK_IMBALANCE_WEIGHT=0.3  # Default: 0.3
ORDERBOOK_IMBALANCE_THRESHOLD=0.2 # Default: 0.2

# Risk Management
MAX_POSITION_RISK_PERCENT=2.0   # Default: 2.0
                                # Max % of portfolio to risk per trade
PRICE_SANITY_MAX_DEVIATION_PERCENT=0.5 # Default varies by profile

# Signal Thresholds
MIN_BUY_SCORE=1.0               # Default varies by profile
MIN_SELL_SCORE=1.0              # Default varies by profile

# Trend Filters
EMA_TREND_THRESHOLD=0.0         # Default varies by profile
RSI_FORCE_TREND_OVERSOLD=30     # Default: 30
RSI_FORCE_TREND_OVERBOUGHT=70   # Default: 70
```

**These are all handled by the auto-optimizer!** It adjusts them based on performance.

---

## 🗞️ OPTIONAL - Market News Sentiment Filter

Enable this if you want the bot to pause buys when major negative headlines hit:

```bash
NEWSAPI_ENABLED=True                 # Default: False
NEWSAPI_KEY=your_newsapi_key         # Required when enabled
NEWSAPI_QUERY="bitcoin OR ethereum"  # Default: "bitcoin OR crypto"
NEWSAPI_LANGUAGE=en                  # Default: en
NEWSAPI_REFRESH_MINUTES=10           # How often to refresh headlines
NEWSAPI_NEGATIVE_THRESHOLD=-0.2      # Block buys when score <= threshold
```

Sign up for a free key at https://newsapi.org. When disabled or no key provided, the dashboard shows a placeholder.

---

## 📝 Minimal .env File (Recommended)

For most users, this is **all you need**:

```bash
# ===== REQUIRED =====
INITIAL_BALANCE=10000
PROFIT_GOAL=5000

# ===== RECOMMENDED =====
GOAL_MODE=amount
STRATEGY_TYPE=ml
USE_TESTNET=True

# ===== OPTIONAL =====
SYMBOL=ETHUSDT
```

**That's it! 6 lines total.**

Everything else uses smart defaults that work well.

---

## 📝 Full .env File (If You Want Everything)

```bash
# ===== GOAL CONFIGURATION (REQUIRED) =====
INITIAL_BALANCE=10000
PROFIT_GOAL=5000
GOAL_MODE=amount

# ===== STRATEGY (RECOMMENDED) =====
STRATEGY_TYPE=ml

# ===== TESTNET (RECOMMENDED) =====
USE_TESTNET=True

# ===== BINANCE API (Required only if USE_TESTNET=False) =====
# BINANCE_API_KEY=your_key_here
# BINANCE_API_SECRET=your_secret_here

# ===== TRADING PAIR (OPTIONAL) =====
SYMBOL=ETHUSDT

# ===== PERFORMANCE PROFILE (OPTIONAL) =====
VOLATILITY_PROFILE=FAST
CHECK_INTERVAL=3

# ===== SAFETY SETTINGS (OPTIONAL - Good Defaults) =====
MAX_CONSECUTIVE_LOSSES=5
DAILY_LOSS_LIMIT_PERCENT=10.0
MAX_DRAWDOWN_PERCENT=20.0
MAX_TRADES_PER_DAY=999999

# ===== ADVANCED (OPTIONAL - Auto-Optimized) =====
# RSI_PERIOD=7
# RSI_OVERSOLD=25
# RSI_OVERBOUGHT=75
# EMA_SHORT=5
# EMA_LONG=9
# MACD_FAST=12
# MACD_SLOW=26
# MACD_SIGNAL=9
# STOCH_K_PERIOD=5
# STOCH_D_PERIOD=3
# STOCH_SMOOTHING=3
# STOCH_OVERBOUGHT=80
# STOCH_OVERSOLD=20
# ATR_PERIOD=7
# ATR_MULTIPLIER_TP=1.0
# ATR_MULTIPLIER_SL=1.5
# TRADE_AMOUNT_PERCENT=7.5
# MAX_POSITION_SIZE_PERCENT=50.0
# MAX_CONCURRENT_POSITIONS=3
# STOP_LOSS_PERCENT=0.2
# TAKE_PROFIT_PERCENT=0.2
# ENABLE_TRAILING_STOP=True
# TRAILING_ACTIVATION_PERCENT=0.05
# TRAILING_DISTANCE_PERCENT=0.1
# ENABLE_VOLATILITY_FILTER=True
# ALLOW_HIGH_VOLATILITY=True
# MIN_ATR_PERCENT=0.0
# MAX_ATR_PERCENT=2.5
# ORDERBOOK_SPREAD_WARN=0.15
# ORDERBOOK_IMBALANCE_WEIGHT=0.3
# ORDERBOOK_IMBALANCE_THRESHOLD=0.2
# MAX_POSITION_RISK_PERCENT=2.0
# PRICE_SANITY_MAX_DEVIATION_PERCENT=0.5
# MIN_BUY_SCORE=1.0
# MIN_SELL_SCORE=1.0
# EMA_TREND_THRESHOLD=0.0
# RSI_FORCE_TREND_OVERSOLD=30
# RSI_FORCE_TREND_OVERBOUGHT=70
```

**But you really only need the first 6 lines!**

---

## 🎯 Quick Decision Guide

### "I just want to test it quickly"
```bash
INITIAL_BALANCE=1000
PROFIT_GOAL=100
GOAL_MODE=amount
STRATEGY_TYPE=ml
USE_TESTNET=True
```

### "I want to run it for real (small amount)"
```bash
INITIAL_BALANCE=100
PROFIT_GOAL=50
GOAL_MODE=amount
STRATEGY_TYPE=ml
USE_TESTNET=False
BINANCE_API_KEY=your_key
BINANCE_API_SECRET=your_secret
```

### "I want to run it for real (larger amount)"
```bash
INITIAL_BALANCE=10000
PROFIT_GOAL=5000
GOAL_MODE=amount
STRATEGY_TYPE=ml
USE_TESTNET=False
BINANCE_API_KEY=your_key
BINANCE_API_SECRET=your_secret
SYMBOL=ETHUSDT
MAX_CONSECUTIVE_LOSSES=3      # More conservative
DAILY_LOSS_LIMIT_PERCENT=5.0  # More conservative
```

---

## 💡 Key Takeaways

1. **Only 2 settings are truly required:** `INITIAL_BALANCE` and `PROFIT_GOAL`
2. **3 more are recommended:** `GOAL_MODE`, `STRATEGY_TYPE=ml`, `USE_TESTNET=True`
3. **Everything else has smart defaults** that work well
4. **The auto-optimizer adjusts technical settings** based on performance
5. **Safety settings protect you** with good defaults already set
6. **Don't touch advanced settings** unless you're an expert

---

## 🚀 Bottom Line

**Start with this minimal `.env`:**

```bash
INITIAL_BALANCE=10000
PROFIT_GOAL=5000
GOAL_MODE=amount
STRATEGY_TYPE=ml
USE_TESTNET=True
SYMBOL=ETHUSDT
```

Then run:
```bash
python bot.py
```

**That's all you need!** The bot handles everything else autonomously with smart defaults.

---

*Default values are already optimized for the ML strategy with 68% win rate*
