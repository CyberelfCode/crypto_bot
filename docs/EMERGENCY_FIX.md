# EMERGENCY FIX - STOP LOSING MONEY

## YOUR BOT IS BLEEDING $0.75 EVERY 3 SECONDS

### DO THIS NOW:

1. **STOP THE BOT** (Ctrl+C or kill the process)

2. **The problem:** Old positions with tight TP/SL (0.2% - 3%) are closing instantly

3. **Why it's losing:**
   - TP hits at basically the same price
   - Each round trip costs $0.75 in fees
   - No price movement = pure fee loss
   - 26 trades × $0.75 = ~$20 lost to fees alone

4. **Clear the state:**
   ```bash
   # Delete any saved position state
   rm -f paper_trader_state.json
   rm -f bot_state.json
   ```

5. **Restart the bot** - New positions will have:
   - 50% TP (won't hit unless massive gain)
   - 10% SL (safety net)
   - ML-driven exits (confidence < 35%)
   - Cooldown preventing ping-pong

## ALTERNATIVE: Disable TP/SL Entirely

If you want PURE ML control with NO TP/SL interference, I can:
1. Remove TP/SL completely from position metadata
2. Let ONLY the ML decide when to exit

Let me know which approach you prefer.
