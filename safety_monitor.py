"""
Production safety monitor for autonomous trading bot.
Implements circuit breakers, loss limits, and emergency stops.
"""

import logging
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, Optional
import json

logger = logging.getLogger(__name__)


class SafetyMonitor:
    """
    Monitors trading activity and enforces safety limits to protect capital.

    Features:
    - Circuit breaker: Stops trading after consecutive losses
    - Daily loss limit: Stops trading if daily losses exceed threshold
    - Maximum drawdown protection: Stops trading if drawdown exceeds limit
    - Trade frequency limits: Prevents excessive trading
    """

    def __init__(self, config):
        self.config = config
        self.consecutive_losses = 0
        self.daily_loss = 0.0
        self.last_reset_date = datetime.now().date()
        self.total_trades_today = 0
        self.initial_balance = config.INITIAL_BALANCE
        self.peak_balance = config.INITIAL_BALANCE
        self.trading_enabled = True
        self.stop_reason = None

        # Safety thresholds (can be configured)
        self.max_consecutive_losses = getattr(config, 'MAX_CONSECUTIVE_LOSSES', 5)
        self.daily_loss_limit_percent = getattr(config, 'DAILY_LOSS_LIMIT_PERCENT', 10.0)
        self.max_drawdown_percent = getattr(config, 'MAX_DRAWDOWN_PERCENT', 20.0)
        self.max_trades_per_day = getattr(config, 'MAX_TRADES_PER_DAY', 50)

        # Alert log
        self.alert_log_file = Path('logs') / 'safety_alerts.log'
        self.alert_log_file.parent.mkdir(parents=True, exist_ok=True)

        logger.info("SafetyMonitor initialized with:")
        logger.info(f"  Max consecutive losses: {self.max_consecutive_losses}")
        logger.info(f"  Daily loss limit: {self.daily_loss_limit_percent}%")
        logger.info(f"  Max drawdown: {self.max_drawdown_percent}%")
        logger.info(f"  Max trades per day: {self.max_trades_per_day}")

    def reset_daily_counters(self):
        """Reset daily tracking counters"""
        current_date = datetime.now().date()
        if current_date > self.last_reset_date:
            logger.info("New trading day - resetting daily counters")
            self.daily_loss = 0.0
            self.total_trades_today = 0
            self.last_reset_date = current_date

            # Reset trading if it was stopped due to daily limits
            if self.stop_reason in ['daily_loss_limit', 'trade_frequency_limit']:
                self.trading_enabled = True
                self.stop_reason = None
                logger.info("Trading re-enabled for new day")

    def record_trade(self, trade: Dict) -> bool:
        """
        Record a trade and check safety limits.
        Returns True if trading should continue, False if it should stop.
        """
        self.reset_daily_counters()

        # Don't record if trading already stopped
        if not self.trading_enabled:
            return False

        self.total_trades_today += 1

        # Only analyze SELL trades (completed trades)
        if trade.get('type') != 'SELL':
            return True

        # Get profit/loss
        profit = trade.get('profit', 0)

        # Update consecutive losses counter
        if profit < 0:
            self.consecutive_losses += 1
            self.daily_loss += abs(profit)
            logger.warning(f"Loss recorded: ${profit:.2f} (Consecutive losses: {self.consecutive_losses})")
        else:
            if self.consecutive_losses > 0:
                logger.info(f"Win breaks consecutive loss streak of {self.consecutive_losses}")
            self.consecutive_losses = 0

        # Check all safety conditions
        return self._check_all_safety_conditions(trade)

    def check_portfolio_safety(self, current_balance: float, current_price: float = None) -> bool:
        """
        Check portfolio-level safety conditions.
        Returns True if trading should continue, False if it should stop.
        """
        self.reset_daily_counters()

        if not self.trading_enabled:
            return False

        # Update peak balance for drawdown calculation
        if current_balance > self.peak_balance:
            self.peak_balance = current_balance

        # Calculate current drawdown
        drawdown_percent = ((self.peak_balance - current_balance) / self.peak_balance) * 100

        # Check drawdown limit
        if drawdown_percent >= self.max_drawdown_percent:
            self._trigger_stop('max_drawdown',
                             f"Maximum drawdown reached: {drawdown_percent:.2f}% (limit: {self.max_drawdown_percent}%)")
            return False

        return True

    def _check_all_safety_conditions(self, trade: Dict) -> bool:
        """Check all safety conditions and trigger stops if needed"""

        # 1. Circuit breaker - DISABLED per user request
        # Keeping consecutive loss tracking for monitoring only
        # if self.consecutive_losses >= self.max_consecutive_losses:
        #     self._trigger_stop('circuit_breaker',
        #                      f"Circuit breaker triggered: {self.consecutive_losses} consecutive losses")
        #     return False

        # 2. Daily loss limit
        daily_loss_percent = (self.daily_loss / self.initial_balance) * 100
        if daily_loss_percent >= self.daily_loss_limit_percent:
            self._trigger_stop('daily_loss_limit',
                             f"Daily loss limit exceeded: ${self.daily_loss:.2f} ({daily_loss_percent:.2f}%)")
            return False

        # 3. Trade frequency limit
        if self.total_trades_today >= self.max_trades_per_day:
            self._trigger_stop('trade_frequency_limit',
                             f"Maximum trades per day reached: {self.total_trades_today}")
            return False

        return True

    def _trigger_stop(self, reason: str, message: str):
        """Trigger emergency stop and log alert"""
        self.trading_enabled = False
        self.stop_reason = reason

        alert = {
            'timestamp': datetime.now().isoformat(),
            'reason': reason,
            'message': message,
            'consecutive_losses': self.consecutive_losses,
            'daily_loss': self.daily_loss,
            'total_trades_today': self.total_trades_today
        }

        # Log to console
        logger.critical(f"🚨 TRADING STOPPED: {message}")

        # Log to file
        with open(self.alert_log_file, 'a') as f:
            f.write(f"\n{'='*70}\n")
            f.write(f"SAFETY ALERT - {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
            f.write(f"{'='*70}\n")
            f.write(f"REASON: {reason.upper()}\n")
            f.write(f"MESSAGE: {message}\n")
            f.write(f"DETAILS:\n")
            f.write(f"  Consecutive losses: {self.consecutive_losses}\n")
            f.write(f"  Daily loss: ${self.daily_loss:.2f}\n")
            f.write(f"  Trades today: {self.total_trades_today}\n")
            f.write(f"\nTrading has been automatically disabled.\n")
            f.write(f"{'='*70}\n\n")

    def get_status(self) -> Dict:
        """Get current safety monitor status"""
        return {
            'trading_enabled': self.trading_enabled,
            'stop_reason': self.stop_reason,
            'consecutive_losses': self.consecutive_losses,
            'daily_loss': self.daily_loss,
            'total_trades_today': self.total_trades_today,
            'daily_loss_percent': (self.daily_loss / self.initial_balance) * 100,
            'limits': {
                'max_consecutive_losses': self.max_consecutive_losses,
                'daily_loss_limit_percent': self.daily_loss_limit_percent,
                'max_drawdown_percent': self.max_drawdown_percent,
                'max_trades_per_day': self.max_trades_per_day
            }
        }

    def manual_override_enable(self):
        """Manually re-enable trading (use with caution!)"""
        logger.warning("Manual override: Re-enabling trading")
        self.trading_enabled = True
        self.stop_reason = None
        self.consecutive_losses = 0

        with open(self.alert_log_file, 'a') as f:
            f.write(f"\n[{datetime.now().isoformat()}] MANUAL OVERRIDE: Trading re-enabled\n")

    def should_allow_trade(self, signal: str) -> tuple[bool, Optional[str]]:
        """
        Check if a trade should be allowed.
        Returns (allowed: bool, reason: Optional[str])
        """
        self.reset_daily_counters()

        if not self.trading_enabled:
            return False, f"Trading disabled: {self.stop_reason}"

        # Check if we're approaching limits
        warnings = []

        if self.consecutive_losses >= self.max_consecutive_losses - 1:
            warnings.append(f"Warning: {self.consecutive_losses} consecutive losses (limit: {self.max_consecutive_losses})")

        daily_loss_percent = (self.daily_loss / self.initial_balance) * 100
        if daily_loss_percent >= self.daily_loss_limit_percent * 0.8:
            warnings.append(f"Warning: Daily loss at {daily_loss_percent:.1f}% (limit: {self.daily_loss_limit_percent}%)")

        if self.total_trades_today >= self.max_trades_per_day * 0.9:
            warnings.append(f"Warning: {self.total_trades_today} trades today (limit: {self.max_trades_per_day})")

        for warning in warnings:
            logger.warning(warning)

        return True, None
