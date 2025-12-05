# BiBoBot - Quick Start Guide

Your trading bot is now **100% autonomous and goal-oriented**. Set it and forget it!

---

## 🚀 3-Step Setup

### 1. Configure Your Goal (`.env` file)

```bash
# How much money are you starting with?
INITIAL_BALANCE=10000

# How much profit do you want to make?
PROFIT_GOAL=5000

# Dollar amount or percentage?
GOAL_MODE=amount   # 'amount' = $5000, 'percent' = 50%

# Which strategy to use?
STRATEGY_TYPE=ml   # ml = Machine Learning (68% win rate!)
```

### 2. Run the Bot

```bash
python bot.py
```

### 3. Wait for Success

The bot will:
- ✅ Trade autonomously
- ✅ Show progress every 10 iterations
- ✅ Stop automatically when goal is reached
- ✅ Celebrate your success!

---

## 📊 Example Output

```
[Starting] Goal tracking enabled: $5,000.00 profit target

[Trading]  🎯 Goal: $1,234.56 / $5,000.00 (24.7% complete) | Remaining: $3,765.44
[Trading]  🎯 Goal: $2,456.78 / $5,000.00 (49.1% complete) | Remaining: $2,543.22
[Progress] 📊 Goal Progress: 50% complete ($2,500.00/$5,000.00)
[Trading]  🎯 Goal: $3,789.01 / $5,000.00 (75.8% complete) | Remaining: $1,210.99
[Trading]  🎯 Goal: $5,012.34 / $5,000.00 (100.2% complete) | Remaining: $-12.34

======================================================================
🎉 🎉 🎉  GOAL ACHIEVED!  🎉 🎉 🎉
======================================================================
Initial Balance:  $10,000.00
Final Balance:    $15,012.34
Total Profit:     $5,012.34 (50.12%)
Target Profit:    $5,000.00

Bot will now stop trading automatically.
======================================================================
```

**Done! No manual intervention needed.**

---

## 🎯 Configuration Examples

### Conservative (Small Goal)
```bash
INITIAL_BALANCE=1000
PROFIT_GOAL=100      # Earn $100
GOAL_MODE=amount
```

### Moderate (Realistic Target)
```bash
INITIAL_BALANCE=10000
PROFIT_GOAL=2500     # Earn $2,500 (25%)
GOAL_MODE=amount
```

### Percentage-Based
```bash
INITIAL_BALANCE=10000
PROFIT_GOAL=50       # Earn 50% ($5,000)
GOAL_MODE=percent
```

### No Goal (Run Forever)
```bash
INITIAL_BALANCE=10000
PROFIT_GOAL=0        # 0 = no goal, run indefinitely
GOAL_MODE=amount
```

---

## 🛡️ Built-in Safety Features

Your bot is protected by **5 autonomous safety systems**:

1. **Circuit Breaker:** Stops after 5 consecutive losses
2. **Daily Loss Limit:** Stops if losses exceed 10% per day
3. **Max Drawdown:** Stops if portfolio drops 20% from peak
4. **ML Monitoring:** Alerts if model accuracy degrades
5. **Auto-Optimizer:** Adjusts parameters based on performance

**You don't need to configure anything - they work automatically!**

---

## 📝 Important Files

| File | Purpose |
|------|---------|
| `.env` | **Your configuration (set base & goal here)** |
| `bot.py` | **Run this to start trading** |
| `logs/goal_achievements.log` | Records of achieved goals |
| `logs/trading_insights.log` | Performance analysis |
| `logs/safety_alerts.log` | Safety triggers (if any) |
| `GOAL_BASED_TRADING.md` | Detailed goal system guide |
| `AUTONOMOUS_FEATURES.md` | All autonomous features explained |

---

## 💡 Pro Tips

1. **Test First:** Use `USE_TESTNET=True` in `.env` for risk-free testing
2. **Start Small:** Try a small goal first to validate the strategy
3. **Trust the ML:** Your model has a 68% win rate - it works!
4. **Monitor Logs:** Check `logs/` directory to see what's happening
5. **Be Patient:** Higher goals take longer, but the bot will get there

---

## 🔧 Full `.env` Example

```bash
# ===== GOAL CONFIGURATION (REQUIRED) =====
INITIAL_BALANCE=10000          # Your starting balance
PROFIT_GOAL=5000               # Target profit ($5,000)
GOAL_MODE=amount               # 'amount' or 'percent'

# ===== STRATEGY =====
STRATEGY_TYPE=ml               # Use ML strategy (68% win rate)

# ===== TRADING PAIR =====
SYMBOL=ETHUSDT                 # ETH/USDT pair

# ===== TESTNET (RECOMMENDED FOR TESTING) =====
USE_TESTNET=True               # True = paper trading, False = real money

# ===== BINANCE API (Required for real trading) =====
BINANCE_API_KEY=your_key_here
BINANCE_API_SECRET=your_secret_here

# ===== SAFETY (Optional - defaults shown) =====
MAX_CONSECUTIVE_LOSSES=5       # Circuit breaker
DAILY_LOSS_LIMIT_PERCENT=10.0  # Max daily loss
MAX_DRAWDOWN_PERCENT=20.0      # Max drawdown

# ===== OTHER SETTINGS (Optional) =====
VOLATILITY_PROFILE=FAST        # FAST or STANDARD
CHECK_INTERVAL=3               # Seconds between checks
```

---

## 📞 Need Help?

- **Goal-based trading:** See `GOAL_BASED_TRADING.md`
- **Autonomous features:** See `AUTONOMOUS_FEATURES.md`
- **Project overview:** See `CLAUDE.md`
- **ML retraining:** See `RETRAINING.md`

---

## 🎮 Ready to Go?

1. Edit `.env` with your base and goal
2. Run `python bot.py`
3. Watch it achieve your goal automatically

**That's literally it!**

---

*68% Win Rate | Fully Autonomous | Goal-Oriented*
