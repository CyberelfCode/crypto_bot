import logging
import os
from datetime import datetime
import json
from colors import Colors

class TradingLogger:
    """Comprehensive logging system for the trading bot"""

    def __init__(self, config, name='TradingBot', log_dir='logs'):
        self.config = config
        self.name = name
        self.log_dir = log_dir

        # Create logs directory if it doesn't exist
        if not os.path.exists(log_dir):
            os.makedirs(log_dir)

        # Generate timestamped log files
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        self.main_log_file = os.path.join(log_dir, f'bot_{timestamp}.log')
        self.trade_log_file = os.path.join(log_dir, f'trades_{timestamp}.log')
        self.decision_log_file = os.path.join(log_dir, f'decisions_{timestamp}.log')
        self.error_log_file = os.path.join(log_dir, f'errors_{timestamp}.log')

        # Setup different loggers
        self.setup_main_logger()
        self.setup_trade_logger()
        self.setup_decision_logger()
        self.setup_error_logger()

    def setup_main_logger(self):
        """Setup main bot logger"""
        self.main_logger = logging.getLogger(self.name)
        self.main_logger.setLevel(logging.DEBUG)

        # Console handler (INFO level)
        console_handler = logging.StreamHandler()
        console_handler.setLevel(logging.INFO)
        console_format = logging.Formatter(
            '%(asctime)s [%(levelname)s] %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S'
        )
        console_handler.setFormatter(console_format)

        # File handler (DEBUG level)
        file_handler = logging.FileHandler(self.main_log_file)
        file_handler.setLevel(logging.DEBUG)
        file_format = logging.Formatter(
            '%(asctime)s [%(levelname)s] [%(filename)s:%(lineno)d] %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S'
        )
        file_handler.setFormatter(file_format)

        self.main_logger.addHandler(console_handler)
        self.main_logger.addHandler(file_handler)

    def setup_trade_logger(self):
        """Setup dedicated trade logger"""
        self.trade_logger = logging.getLogger(f'{self.name}.trades')
        self.trade_logger.setLevel(logging.INFO)
        self.trade_logger.propagate = False

        handler = logging.FileHandler(self.trade_log_file)
        handler.setLevel(logging.INFO)
        formatter = logging.Formatter('%(asctime)s - %(message)s', datefmt='%Y-%m-%d %H:%M:%S')
        handler.setFormatter(formatter)

        self.trade_logger.addHandler(handler)

    def setup_decision_logger(self):
        """Setup dedicated decision logger"""
        self.decision_logger = logging.getLogger(f'{self.name}.decisions')
        self.decision_logger.setLevel(logging.DEBUG)
        self.decision_logger.propagate = False

        handler = logging.FileHandler(self.decision_log_file)
        handler.setLevel(logging.DEBUG)
        formatter = logging.Formatter('%(asctime)s - %(message)s', datefmt='%Y-%m-%d %H:%M:%S')
        handler.setFormatter(formatter)

        self.decision_logger.addHandler(handler)

    def setup_error_logger(self):
        """Setup dedicated error logger"""
        self.error_logger = logging.getLogger(f'{self.name}.errors')
        self.error_logger.setLevel(logging.ERROR)
        self.error_logger.propagate = False

        handler = logging.FileHandler(self.error_log_file)
        handler.setLevel(logging.ERROR)
        formatter = logging.Formatter(
            '%(asctime)s [%(levelname)s] [%(filename)s:%(lineno)d] %(message)s\n%(exc_info)s',
            datefmt='%Y-%m-%d %H:%M:%S'
        )
        handler.setFormatter(formatter)

        self.error_logger.addHandler(handler)

    def log_trade(self, trade_type, price, amount, balance, reason=''):
        """Log a trade execution"""
        log_entry = {
            'timestamp': datetime.now().isoformat(),
            'type': trade_type,
            'price': price,
            'amount': amount,
            'balance': balance,
            'reason': reason
        }

        # Color code the trade type
        if trade_type == 'BUY':
            trade_str = Colors.green(f"{trade_type}: {amount:.6f} {self.config.SYMBOL} @ ${price:.2f}")
        elif trade_type == 'SELL':
            trade_str = Colors.red(f"{trade_type}: {amount:.6f} {self.config.SYMBOL} @ ${price:.2f}")
        else:
            trade_str = f"{trade_type}: {amount:.6f} {self.config.SYMBOL} @ ${price:.2f}"

        log_message = f"{trade_str} | Balance: ${balance:.2f}"
        if reason:
            log_message += f" | Reason: {reason}"

        self.trade_logger.info(log_message)
        self.main_logger.info(log_message)

        return log_entry

    def log_decision(self, signal, price, indicators, reasoning, context=None):
        """Log a trading decision with full context"""
        log_entry = {
            'timestamp': datetime.now().isoformat(),
            'signal': signal,
            'price': price,
            'indicators': indicators,
            'reasoning': reasoning,
            'context': context or {}
        }

        log_message = f"DECISION: {signal} @ ${price:.2f}\n"
        log_message += f"  Indicators: {json.dumps(indicators, indent=4)}\n"
        if context:
            log_message += f"  Context: {json.dumps(context, default=str, indent=4)}\n"
        log_message += f"  Reasoning: {reasoning}"

        self.decision_logger.info(log_message)
        self.main_logger.debug(log_message)

        return log_entry

    def log_portfolio_snapshot(self, price, usdt_balance, btc_balance, portfolio_value, pnl, position, asset_symbol='BTC'):
        """Log current portfolio state"""
        log_entry = {
            'timestamp': datetime.now().isoformat(),
            'price': price,
            'usdt_balance': usdt_balance,
            'btc_balance': btc_balance,
            'portfolio_value': portfolio_value,
            'pnl': pnl,
            'position': position
        }

        # Color P&L based on profit/loss
        pnl_color = Colors.green if pnl > 0 else Colors.red if pnl < 0 else Colors.yellow
        pnl_str = pnl_color(f"${pnl:,.2f}")

        log_message = (
            f"PORTFOLIO: ${portfolio_value:,.2f} | USDT: ${usdt_balance:,.2f} | "
            f"{asset_symbol}: {btc_balance:.6f} | P&L: {pnl_str}"
        )
        if position:
            log_message += Colors.cyan(f" | Position: LONG @ ${position['entry_price']:.2f}")

        self.main_logger.info(log_message)

        return log_entry

    def log_error(self, error_msg, exception=None):
        """Log an error with optional exception info"""
        self.error_logger.error(error_msg, exc_info=exception)
        self.main_logger.error(error_msg)

    def log_system_event(self, event_type, message):
        """Log system events (startup, shutdown, etc.)"""
        log_message = f"SYSTEM [{event_type}]: {message}"
        self.main_logger.info(log_message)

    def get_log_summary(self):
        """Get summary of log files"""
        summary = {
            'main_log': self.main_log_file,
            'trade_log': self.trade_log_file,
            'decision_log': self.decision_log_file,
            'error_log': self.error_log_file
        }
        return summary
