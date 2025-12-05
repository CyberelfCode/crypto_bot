"""
Goal-based trading tracker.
Monitors progress toward profit goals and triggers completion when goal is reached.
"""

import logging
from datetime import datetime
from pathlib import Path
from typing import Dict, Optional
import json

logger = logging.getLogger(__name__)


class GoalTracker:
    """
    Tracks progress toward a profit goal and determines when trading should stop.

    Supports two modes:
    - 'amount': Profit goal in absolute dollars (e.g., $5000)
    - 'percent': Profit goal as percentage of initial balance (e.g., 50% = $5000 profit on $10k)
    """

    def __init__(self, config):
        self.config = config
        self.initial_balance = config.INITIAL_BALANCE
        self.profit_goal = config.PROFIT_GOAL
        self.goal_mode = config.GOAL_MODE
        self.goal_reached = False
        self.goal_reached_time = None
        self.peak_profit = 0.0
        self.peak_balance = self.initial_balance

        # Calculate target balance based on goal mode
        if self.profit_goal > 0:
            if self.goal_mode == 'percent':
                self.target_profit = self.initial_balance * (self.profit_goal / 100.0)
                self.target_balance = self.initial_balance + self.target_profit
            else:  # amount
                self.target_profit = self.profit_goal
                self.target_balance = self.initial_balance + self.profit_goal

            self.goal_enabled = True
            logger.info(f"Goal tracking enabled:")
            logger.info(f"  Initial balance: ${self.initial_balance:,.2f}")
            logger.info(f"  Target profit: ${self.target_profit:,.2f}")
            logger.info(f"  Target balance: ${self.target_balance:,.2f}")
            logger.info(f"  Goal mode: {self.goal_mode}")
        else:
            self.goal_enabled = False
            self.target_profit = 0.0
            self.target_balance = 0.0
            logger.info("Goal tracking disabled - bot will run indefinitely")

        # Log file for goal achievements
        self.goal_log_file = Path('logs') / 'goal_achievements.log'
        self.goal_log_file.parent.mkdir(parents=True, exist_ok=True)

    def check_goal_progress(self, current_balance: float, current_price: float = None) -> Dict:
        """
        Check current progress toward goal.
        Returns dict with progress information.
        """
        if not self.goal_enabled:
            return {
                'goal_enabled': False,
                'goal_reached': False
            }

        current_profit = current_balance - self.initial_balance
        profit_percent = (current_profit / self.initial_balance) * 100

        # Update peak profit tracking
        if current_profit > self.peak_profit:
            self.peak_profit = current_profit
            self.peak_balance = current_balance

        # Calculate progress
        progress_amount = current_profit
        progress_percent = (progress_amount / self.target_profit) * 100 if self.target_profit > 0 else 0
        remaining_profit = self.target_profit - current_profit

        return {
            'goal_enabled': True,
            'goal_reached': self.goal_reached,
            'current_balance': current_balance,
            'current_profit': current_profit,
            'current_profit_percent': profit_percent,
            'target_profit': self.target_profit,
            'target_balance': self.target_balance,
            'progress_percent': progress_percent,
            'remaining_profit': remaining_profit,
            'peak_profit': self.peak_profit,
            'peak_balance': self.peak_balance
        }

    def check_goal_completion(self, current_balance: float, current_price: float = None) -> bool:
        """
        Check if goal has been reached.
        Returns True if goal is reached and trading should stop.
        """
        if not self.goal_enabled or self.goal_reached:
            return self.goal_reached

        current_profit = current_balance - self.initial_balance

        # Check if we've reached the goal
        if current_balance >= self.target_balance:
            self.goal_reached = True
            self.goal_reached_time = datetime.now()
            self._log_goal_achievement(current_balance, current_profit)
            return True

        # Log progress milestones (every 10% of goal)
        progress_percent = (current_profit / self.target_profit) * 100 if self.target_profit > 0 else 0
        milestone = int(progress_percent / 10) * 10

        if milestone > 0 and milestone % 10 == 0 and hasattr(self, 'last_milestone'):
            if milestone > self.last_milestone:
                logger.info(f"📊 Goal Progress: {milestone}% complete (${current_profit:,.2f}/${self.target_profit:,.2f})")
                self.last_milestone = milestone
        elif not hasattr(self, 'last_milestone'):
            self.last_milestone = 0

        return False

    def _log_goal_achievement(self, final_balance: float, final_profit: float):
        """Log goal achievement to file and console"""
        duration = datetime.now() - (self.goal_reached_time or datetime.now())
        profit_percent = (final_profit / self.initial_balance) * 100

        # Console celebration
        logger.critical("\n" + "="*70)
        logger.critical("🎉 🎉 🎉  GOAL ACHIEVED!  🎉 🎉 🎉")
        logger.critical("="*70)
        logger.critical(f"Initial Balance:  ${self.initial_balance:,.2f}")
        logger.critical(f"Final Balance:    ${final_balance:,.2f}")
        logger.critical(f"Total Profit:     ${final_profit:,.2f} ({profit_percent:.2f}%)")
        logger.critical(f"Target Profit:    ${self.target_profit:,.2f}")
        logger.critical(f"Peak Profit:      ${self.peak_profit:,.2f}")
        logger.critical("")
        logger.critical("Bot will now stop trading automatically.")
        logger.critical("="*70 + "\n")

        # Log to file
        achievement_data = {
            'timestamp': self.goal_reached_time.isoformat() if self.goal_reached_time else datetime.now().isoformat(),
            'initial_balance': self.initial_balance,
            'final_balance': final_balance,
            'total_profit': final_profit,
            'profit_percent': profit_percent,
            'target_profit': self.target_profit,
            'peak_profit': self.peak_profit,
            'peak_balance': self.peak_balance,
            'goal_mode': self.goal_mode,
            'goal_value': self.profit_goal
        }

        with open(self.goal_log_file, 'a') as f:
            f.write("\n" + "="*70 + "\n")
            f.write(f"GOAL ACHIEVED - {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
            f.write("="*70 + "\n")
            f.write(json.dumps(achievement_data, indent=2))
            f.write("\n" + "="*70 + "\n\n")

        logger.info(f"Goal achievement logged to {self.goal_log_file}")

    def get_status_message(self, current_balance: float) -> str:
        """Get a human-readable status message for display"""
        if not self.goal_enabled:
            return "No goal set - running indefinitely"

        if self.goal_reached:
            return "✅ GOAL REACHED - Trading complete!"

        progress = self.check_goal_progress(current_balance)
        return (
            f"Goal: ${progress['current_profit']:,.2f} / ${progress['target_profit']:,.2f} "
            f"({progress['progress_percent']:.1f}% complete) | "
            f"Remaining: ${progress['remaining_profit']:,.2f}"
        )

    def should_continue_trading(self, current_balance: float) -> tuple[bool, Optional[str]]:
        """
        Determine if trading should continue.
        Returns (should_continue: bool, reason: Optional[str])
        """
        if not self.goal_enabled:
            return True, None

        if self.goal_reached:
            return False, f"Goal achieved: ${self.target_profit:,.2f} profit target reached"

        if self.check_goal_completion(current_balance):
            return False, f"Goal achieved: ${self.target_profit:,.2f} profit target reached"

        return True, None

    def get_summary(self) -> Dict:
        """Get complete goal tracking summary"""
        return {
            'goal_enabled': self.goal_enabled,
            'goal_reached': self.goal_reached,
            'goal_reached_time': self.goal_reached_time.isoformat() if self.goal_reached_time else None,
            'initial_balance': self.initial_balance,
            'target_profit': self.target_profit,
            'target_balance': self.target_balance,
            'peak_profit': self.peak_profit,
            'peak_balance': self.peak_balance,
            'goal_mode': self.goal_mode,
            'goal_value': self.profit_goal
        }
