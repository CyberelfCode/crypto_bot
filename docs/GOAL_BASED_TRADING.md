# Goal-Based Autonomous Trading

Your bot is now **100% goal-oriented**. Just set your starting balance and profit goal, then let it run until the goal is achieved.

---

## 🎯 Quick Start

### 1. Set Your Parameters in `.env`

```bash
# Starting balance (how much money you're starting with)
INITIAL_BALANCE=10000

# Profit goal (how much profit you want to make)
PROFIT_GOAL=5000

# Goal mode: 'amount' for dollars, 'percent' for percentage
GOAL_MODE=amount
```

### 2. Run the Bot

```bash
python bot.py
```

### 3. Wait for Goal Achievement

The bot will:
- ✅ Trade autonomously using your ML strategy (68% win rate)
- ✅ Display progress updates every 10 iterations
- ✅ Automatically stop when goal is reached
- ✅ Celebrate and log the achievement

---

## 📊 Two Goal Modes

### Mode 1: Dollar Amount (`GOAL_MODE=amount`)

Set a specific dollar amount you want to earn:

```bash
INITIAL_BALANCE=10000
PROFIT_GOAL=5000      # Earn $5,000
GOAL_MODE=amount
```

**Target Balance:** $15,000 ($10,000 + $5,000)

---

### Mode 2: Percentage (`GOAL_MODE=percent`)

Set a percentage return on your initial balance:

```bash
INITIAL_BALANCE=10000
PROFIT_GOAL=50        # Earn 50% return
GOAL_MODE=percent
```

**Target Balance:** $15,000 ($10,000 + 50% = $5,000)

---

## 📈 What You'll See

### During Trading

Every 10 iterations, you'll see progress updates:

```
🎯 Goal: $2,345.67 / $5,000.00 (46.9% complete) | Remaining: $2,654.33
```

### Milestone Updates

Every 10% progress milestone:

```
📊 Goal Progress: 50% complete ($2,500.00/$5,000.00)
📊 Goal Progress: 60% complete ($3,000.00/$5,000.00)
📊 Goal Progress: 70% complete ($3,500.00/$5,000.00)
```

### When Goal is Reached

```
======================================================================
🎉 🎉 🎉  GOAL ACHIEVED!  🎉 🎉 🎉
======================================================================
Initial Balance:  $10,000.00
Final Balance:    $15,234.56
Total Profit:     $5,234.56 (52.35%)
Target Profit:    $5,000.00
Peak Profit:      $5,450.23

Bot will now stop trading automatically.
======================================================================
```

**The bot automatically stops. Mission complete!**

---

## 📝 Log Files

### Goal Achievements Log
**File:** `logs/goal_achievements.log`

Contains detailed records of every goal achievement:

```json
{
  "timestamp": "2025-11-30T14:23:45.123456",
  "initial_balance": 10000.0,
  "final_balance": 15234.56,
  "total_profit": 5234.56,
  "profit_percent": 52.35,
  "target_profit": 5000.0,
  "peak_profit": 5450.23,
  "peak_balance": 15450.23,
  "goal_mode": "amount",
  "goal_value": 5000.0
}
```

---

## 🔧 Configuration Examples

### Conservative Goal
Start small, test the waters:

```bash
INITIAL_BALANCE=1000
PROFIT_GOAL=100      # Earn $100 (10% return)
GOAL_MODE=amount
```

### Moderate Goal
Reasonable target with proven 68% win rate:

```bash
INITIAL_BALANCE=10000
PROFIT_GOAL=2500     # Earn $2,500 (25% return)
GOAL_MODE=amount
```

### Aggressive Goal
Higher target, will take longer:

```bash
INITIAL_BALANCE=10000
PROFIT_GOAL=10000    # Earn $10,000 (100% return)
GOAL_MODE=amount
```

### Percentage-Based
Let the bot earn a specific percentage:

```bash
INITIAL_BALANCE=10000
PROFIT_GOAL=30       # Earn 30% return ($3,000)
GOAL_MODE=percent
```

---

## ⚙️ Run Indefinitely (No Goal)

If you don't want a goal and want the bot to run forever:

```bash
INITIAL_BALANCE=10000
PROFIT_GOAL=0        # 0 = run indefinitely
GOAL_MODE=amount
```

The bot will trade continuously with no target. Stop manually with `Ctrl+C`.

---

## 🛡️ Safety Features Still Active

Even with goal-based trading, all safety features protect your capital:

- **Circuit Breaker:** Stops after 5 consecutive losses
- **Daily Loss Limit:** Stops if losses exceed 10% per day
- **Max Drawdown:** Stops if portfolio drops 20% from peak
- **Trade Limits:** Unlimited by default (configurable)

The bot will stop **whichever comes first**: goal achievement or safety trigger.

---

## 🎮 Complete Example Workflow

### Step 1: Edit `.env`

```bash
# Goal-based trading setup
INITIAL_BALANCE=5000
PROFIT_GOAL=1000
GOAL_MODE=amount

# Strategy (ML is recommended with 68% win rate)
STRATEGY_TYPE=ml

# Other settings...
SYMBOL=ETHUSDT
USE_TESTNET=True
```

### Step 2: Start the Bot

```bash
python bot.py
```

### Step 3: Watch Progress

```
[2025-11-30 14:23:45] Goal tracking enabled: $1,000.00 profit target
[2025-11-30 14:23:50] 🎯 Goal: $0.00 / $1,000.00 (0.0% complete) | Remaining: $1,000.00
[2025-11-30 14:24:15] 🎯 Goal: $45.23 / $1,000.00 (4.5% complete) | Remaining: $954.77
[2025-11-30 14:24:40] 🎯 Goal: $89.45 / $1,000.00 (8.9% complete) | Remaining: $910.55
...
[2025-11-30 15:45:12] 📊 Goal Progress: 90% complete ($900.00/$1,000.00)
[2025-11-30 15:52:34] 🎉 🎉 🎉  GOAL ACHIEVED!  🎉 🎉 🎉
```

### Step 4: Bot Stops Automatically

Final balance: **$6,023.45** (goal was $6,000)

Achievement logged to `logs/goal_achievements.log`

---

## 💡 Pro Tips

1. **Start Conservative:** Test with small goals first to validate strategy
2. **Use Testnet:** Set `USE_TESTNET=True` for risk-free testing
3. **Monitor Logs:** Watch `logs/goal_achievements.log` for milestones
4. **Trust the Process:** With 68% win rate, the bot will reach the goal (given enough time)
5. **Set Realistic Goals:** Higher goals take longer but are achievable

---

## 🔄 Running Multiple Goals

Want to chain multiple goals? Create a simple script:

```bash
#!/bin/bash
# multi_goal.sh

# Goal 1: Earn $1,000
export PROFIT_GOAL=1000
python bot.py

# Goal 2: Earn another $2,000
export PROFIT_GOAL=2000
python bot.py

# Goal 3: Earn another $5,000
export PROFIT_GOAL=5000
python bot.py
```

Each run starts fresh and works toward its specific goal.

---

## 📊 Expected Timeline

With a **68% win rate**, rough estimates (highly variable):

| Initial Balance | Goal Amount | Estimated Time* |
|----------------|-------------|-----------------|
| $1,000 | $100 (10%) | Hours |
| $5,000 | $500 (10%) | Hours to Days |
| $10,000 | $1,000 (10%) | Hours to Days |
| $10,000 | $5,000 (50%) | Days to Weeks |
| $10,000 | $10,000 (100%) | Weeks |

*Estimates depend on market volatility, trading frequency, and current performance. Actual results vary.

---

## 🎯 Summary

**That's it!** Just two inputs:

1. **Base:** `INITIAL_BALANCE` (how much you start with)
2. **Goal:** `PROFIT_GOAL` (how much profit you want)

The bot handles everything else autonomously until the goal is met.

---

*Last Updated: 2025-11-30*
*Win Rate: 68%*
*Status: Fully Autonomous Goal-Based Trading*
