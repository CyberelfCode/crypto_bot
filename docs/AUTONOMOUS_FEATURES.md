# BiBoBot - Autonomous Features Documentation

This document describes all autonomous features that run without manual intervention. With a 68% win rate, your ML bot is performing excellently, and these features ensure it continues to learn, adapt, and protect capital automatically.

---

## 🤖 Overview

BiBoBot now includes **5 autonomous systems** that work together to create a fully self-managing trading bot:

1. **Performance Pattern Analysis** - Automatically identifies what's working and what's not
2. **ML Model Monitoring** - Tracks live model accuracy and alerts on degradation
3. **Feature Importance Tracking** - Identifies which indicators matter most
4. **Auto-Optimizer** - Dynamically adjusts parameters based on performance
5. **Production Safety Monitor** - Protects capital with circuit breakers and loss limits

---

## 1. 📊 Performance Pattern Analysis

**File:** `analytics.py`
**Log File:** `logs/trading_insights.log`
**Frequency:** Every 50 iterations (configurable)

### What It Does
Automatically analyzes trade history and logs actionable insights to `logs/trading_insights.log`.

### Output Example
```
======================================================================
AUTONOMOUS INSIGHTS - 2025-11-30 14:23:45
======================================================================

PERFORMANCE SUMMARY:
  Win Rate: 68.00% (34/50 trades)
  Profit Factor: 2.15
  Total P&L: $1,245.67
  Avg Winner: $52.30 | Avg Loser: $-28.45

PATTERN INSIGHTS:
  ✓ Winners: 34 trades @ avg 2.3% profit
    Avg entry price: $3,456.78
  ✗ Losers: 16 trades @ avg -1.2% loss
    Avg entry price: $3,512.45
  Risk/Reward Ratio: 1.84

ACTIONABLE RECOMMENDATIONS:
  1. HIGH WIN RATE: Good signal quality. Could consider increasing position sizes.
  2. STRONG PROFIT FACTOR: Strategy performing well. Consider scaling up.
  3. EXCELLENT RISK/REWARD (1.84): Maintaining strong ratio of wins to losses.
```

### Integration
- Runs automatically during `analytics.save_analysis()`
- Called every 50 iterations in the main bot loop
- No manual action required

---

## 2. 🔍 ML Model Performance Monitoring

**File:** `ml_monitor.py`
**Log File:** `logs/ml_alerts.log`
**Frequency:** Every 100 iterations

### What It Does
Tracks every prediction made by the ML model and compares it against actual trade outcomes. Alerts if accuracy drops below threshold.

### Integration Points
- **Prediction Recording:** `bot.py:274-276` - Records each prediction with unique ID
- **Outcome Recording:** `bot.py:188-193` - Records actual trade results
- **Performance Check:** `bot.py:339-340` - Checks accuracy every 100 iterations

### Alert Example
```
ML Model Performance Alert: Live accuracy (0.5234) has dropped below the threshold (0.6000).
Baseline accuracy was 0.75.
```

### Current Baseline
Your model's baseline accuracy is set to **0.97** (97%) based on training results.

### Alert Threshold
Alerts trigger when live accuracy drops below **80% of baseline** (77.6% for your model).

---

## 3. 🎯 Feature Importance Tracking

**File:** `ml_orchestrator.py`
**Function:** `log_feature_importance()`
**Log File:** `logs/feature_importance.log`
**Frequency:** Every time a new model is trained

### What It Does
After each model training session, automatically calculates and logs which technical indicators are most important to the model's decisions.

### Output Example
```
======================================================================
FEATURE IMPORTANCE ANALYSIS - 20251130_142345
======================================================================

Top 15 Most Important Features:

   1. rsi                                      0.1234
   2. macd                                     0.0987
   3. ema_short                                0.0856
   4. stoch_k                                  0.0745
   5. atr_percent                              0.0698
   6. orderbook_imbalance                      0.0587
   7. ema_long                                 0.0543
   8. macd_signal                              0.0498
   9. stoch_d                                  0.0445
  10. bid_ask_spread                           0.0412
  ...

Summary:
  Total features: 25
  Top 5 features capture: 45.2% of importance
  Top 10 features capture: 67.8% of importance
```

### Integration
- Runs automatically in `ml_orchestrator.py` after model training
- Executes when you run `python ml_orchestrator.py`
- Helps understand which indicators drive ML decisions

---

## 4. ⚙️ Auto-Optimizer

**File:** `auto_optimizer.py`
**Integration:** `bot.py:581-586`
**Frequency:** Every 50 iterations (when enough trades exist)

### What It Does
Automatically adjusts trading parameters based on performance metrics. **Already integrated and working!**

### Parameters It Adjusts
1. **RSI Thresholds** - Tightened if win rate < 40%, relaxed if > 65%
2. **ATR Multipliers** - Adjusted based on profit factor and risk/reward ratio
3. **Position Size** - Reduced if losing money, increased if performing well
4. **Stop Loss** - Tightened if average losses are too large

### Example Auto-Optimization
```
🔄 AUTO-OPTIMIZATION: Making 3 parameter adjustments
  RSI_OVERSOLD: 30 → 32
    Reason: High win rate (68.0%) - can trade more
  ATR_MULTIPLIER_TP: 2.5 → 2.45
    Reason: Strong performance (PF:2.15, R/R:1.84) - subtle TP refinement
  TRADE_AMOUNT_PERCENT: 7.5 → 9.5
    Reason: Strong performance (PF:2.15, WR:68.0%) - scaling up
```

### Minimum Trades
Requires **20 trades** before making any adjustments to ensure statistical significance.

---

## 5. 🛡️ Production Safety Monitor

**File:** `safety_monitor.py`
**Log File:** `logs/safety_alerts.log`
**Integration:** `bot.py:99-100, 127-130, 176, 190, 349`

### What It Does
Protects your capital with multiple safety mechanisms. **Completely autonomous.**

### Safety Features

#### A. Circuit Breaker
- **Triggers:** After 5 consecutive losing trades (configurable)
- **Action:** Stops all trading until manual review
- **Config:** `MAX_CONSECUTIVE_LOSSES=5`

#### B. Daily Loss Limit
- **Triggers:** If daily losses exceed 10% of initial balance (configurable)
- **Action:** Stops trading for the rest of the day
- **Config:** `DAILY_LOSS_LIMIT_PERCENT=10.0`
- **Auto-Reset:** Automatically re-enables trading at midnight

#### C. Maximum Drawdown Protection
- **Triggers:** If portfolio drops 20% from peak balance (configurable)
- **Action:** Stops all trading until manual review
- **Config:** `MAX_DRAWDOWN_PERCENT=20.0`

#### D. Trade Frequency Limit
- **Default:** Effectively unlimited (999999 trades/day)
- **Configurable:** Can set a limit via `MAX_TRADES_PER_DAY` in `.env` if desired
- **Note:** By default, no daily trade limit is enforced

### Alert Example
```
======================================================================
SAFETY ALERT - 2025-11-30 14:23:45
======================================================================
REASON: CIRCUIT_BREAKER
MESSAGE: Circuit breaker triggered: 5 consecutive losses
DETAILS:
  Consecutive losses: 5
  Daily loss: $125.45
  Trades today: 23

Trading has been automatically disabled.
======================================================================
```

### Configuration
Add these to your `.env` file to customize safety limits:

```bash
# Production Safety Settings
MAX_CONSECUTIVE_LOSSES=5          # Circuit breaker threshold
DAILY_LOSS_LIMIT_PERCENT=10.0     # Max daily loss (% of initial balance)
MAX_DRAWDOWN_PERCENT=20.0         # Max drawdown from peak
MAX_TRADES_PER_DAY=999999          # Effectively unlimited (set lower if needed)
```

---

## 📝 Log Files Summary

All autonomous features write to dedicated log files:

| Feature | Log File | Purpose |
|---------|----------|---------|
| Pattern Analysis | `logs/trading_insights.log` | Performance patterns and recommendations |
| ML Monitoring | `logs/ml_alerts.log` | Model performance alerts |
| Feature Importance | `logs/feature_importance.log` | Most important technical indicators |
| Safety Alerts | `logs/safety_alerts.log` | Circuit breaker and limit triggers |
| Auto-Optimizer | Console + system logs | Parameter adjustments |

---

## 🔄 How They Work Together

```
┌─────────────────────────────────────────────────────────────┐
│                     Trading Loop                            │
│  ┌──────────┐   ┌──────────┐   ┌──────────┐                │
│  │  Fetch   │──▶│ Generate │──▶│ Execute  │                │
│  │  Data    │   │  Signal  │   │  Trade   │                │
│  └──────────┘   └──────────┘   └──────────┘                │
│                                      │                       │
│                                      ▼                       │
│  ┌─────────────────────────────────────────────────┐        │
│  │         Autonomous Systems                      │        │
│  │                                                  │        │
│  │  1. Safety Monitor                              │        │
│  │     ├─ Checks trade allowance                   │        │
│  │     ├─ Records trade outcomes                   │        │
│  │     ├─ Monitors consecutive losses              │        │
│  │     └─ Checks daily limits & drawdown           │        │
│  │                                                  │        │
│  │  2. ML Monitor (if ML strategy)                 │        │
│  │     ├─ Records predictions                      │        │
│  │     ├─ Records outcomes                         │        │
│  │     └─ Checks accuracy every 100 iterations     │        │
│  │                                                  │        │
│  │  3. Analytics & Pattern Analysis                │        │
│  │     ├─ Analyzes trades every 50 iterations      │        │
│  │     └─ Logs insights automatically              │        │
│  │                                                  │        │
│  │  4. Auto-Optimizer                              │        │
│  │     ├─ Reviews performance every 50 iterations  │        │
│  │     └─ Adjusts parameters if needed             │        │
│  │                                                  │        │
│  └─────────────────────────────────────────────────┘        │
└─────────────────────────────────────────────────────────────┘

              ▼ (When ml_orchestrator.py runs)

  ┌────────────────────────────────────────┐
  │   ML Retraining Pipeline               │
  │                                        │
  │  5. Feature Importance Tracking        │
  │     ├─ Trains new model                │
  │     ├─ Calculates feature importance   │
  │     └─ Logs to feature_importance.log  │
  └────────────────────────────────────────┘
```

---

## ✅ Verification Checklist

All autonomous features are now integrated:

- [x] **Analytics Pattern Logging** - Logs insights to `logs/trading_insights.log`
- [x] **ML Model Monitoring** - Tracks predictions and outcomes, alerts on degradation
- [x] **Feature Importance** - Logs after each training run
- [x] **Auto-Optimizer** - Adjusts parameters based on performance
- [x] **Safety Monitor** - Circuit breakers, daily limits, drawdown protection

---

## 🚀 Running the Bot

The bot now runs completely autonomously. Simply start it:

```bash
# For ML strategy (your current 68% win rate setup)
python bot.py

# For retraining (includes automatic feature importance logging)
python ml_orchestrator.py
```

**All 5 autonomous systems will activate automatically. No manual intervention required.**

---

## 📊 Monitoring Your Bot

Watch these log files to see autonomous systems in action:

```bash
# Real-time trading insights
tail -f logs/trading_insights.log

# Safety alerts (circuit breakers, limits)
tail -f logs/safety_alerts.log

# ML performance monitoring
tail -f logs/ml_alerts.log

# Feature importance (after training)
tail -f logs/feature_importance.log
```

---

## 🎯 Your 68% Win Rate

With these autonomous features, your bot will:

1. ✅ **Learn** which indicators matter most (Feature Importance)
2. ✅ **Monitor** its own performance and alert on degradation (ML Monitor)
3. ✅ **Adapt** parameters to improve results (Auto-Optimizer)
4. ✅ **Analyze** patterns to understand wins vs losses (Pattern Analysis)
5. ✅ **Protect** capital with automatic safety limits (Safety Monitor)

**The bot is now fully autonomous and self-managing!**

---

## 📚 Related Files

- `CLAUDE.md` - Project overview and architecture
- `RETRAINING.md` - ML retraining workflow
- `.env` - Configuration (add safety settings here)

---

*Generated: 2025-11-30*
*Bot Status: Fully Autonomous*
*Win Rate: 68%*
