import sys
import time
import logging
from datetime import datetime
import signal
import threading
import queue
from typing import Optional
import uuid
from pathlib import Path

import pandas as pd

from config import Config
from data_fetcher import DataFetcher
from paper_trader import PaperTrader
from strategy import TradingStrategy

# --- STRATEGY IMPORTS ---
from ml_strategy_simple import MLTradingStrategySimple
from ml_strategy_v2 import MLTradingStrategyV2
from ml_strategy_historical import MLTradingStrategyHistorical
# NEW: The True Alpha Production Strategy
try:
    from ml_strategy_production import MLStrategyProduction
except ImportError:
    print("Warning: ml_strategy_production.py not found. ML Production mode will not work.")

from logger_setup import TradingLogger
from analytics import TradeAnalytics
from auto_optimizer import AutoOptimizer
from ml_monitor import ModelMonitor 
from safety_monitor import SafetyMonitor 
from goal_tracker import GoalTracker 
from news_monitor import NewsSentimentMonitor


logger = logging.getLogger(__name__)

class TradingBot:
    """Autonomous Bitcoin trading bot"""

    def __init__(
        self,
        config: Optional[Config] = None,
        data_fetcher: Optional[DataFetcher] = None,
        paper_trader: Optional[PaperTrader] = None,
        strategy: Optional[TradingStrategy] = None,
        analytics: Optional[TradeAnalytics] = None,
        auto_optimizer: Optional[AutoOptimizer] = None,
        trading_logger: Optional[TradingLogger] = None,
        analysis_interval: Optional[int] = None,
        max_backoff_seconds: Optional[int] = None,
    ):
        self.config = config or Config()
        self.running = False
        self.iteration = 0
        self.position_closed_this_iteration = False  # Track if we closed a position

        # Determine base/quote assets
        self.base_asset, self.quote_asset = self._parse_symbol_assets(self.config.SYMBOL)

        # Initialize enhanced logging
        self.trading_logger = trading_logger or TradingLogger(config=self.config)
        log_summary = self.trading_logger.get_log_summary()

        self.trading_logger.log_system_event('STARTUP', 'Initializing Trading Bot')
        self.trading_logger.log_system_event('CONFIG', f"Symbol: {self.config.SYMBOL}")
        self.trading_logger.log_system_event('CONFIG', f"Initial Balance: ${self.config.INITIAL_BALANCE}")
        self.trading_logger.log_system_event('CONFIG', f"Strategy Type: {self.config.STRATEGY_TYPE}")

        # Initialize components
        self.data_fetcher = data_fetcher or DataFetcher(
            self.config.BINANCE_API_KEY,
            self.config.BINANCE_API_SECRET,
            self.config.USE_TESTNET
        )

        self._log_exchange_balances()

        self.paper_trader = paper_trader or PaperTrader(
            self.config.INITIAL_BALANCE,
            self.config.SYMBOL
        )

        # --- STRATEGY SELECTION ---
        if self.config.STRATEGY_TYPE == 'ml_production':
            # 1. THE NEW "TRUE ALPHA" STRATEGY
            model_path = Path('models') / 'production_model.pkl'
            scaler_path = Path('models') / 'preprocessor.pkl'
            try:
                self.strategy = MLStrategyProduction(model_path=str(model_path), scaler_path=str(scaler_path))
                self.trading_logger.log_system_event('STRATEGY', '>> ACTIVATED: True Alpha ML Strategy (Production)')
                self.trading_logger.log_system_event('INFO', f'Confidence Threshold: {self.strategy.min_confidence}')
                self.model_monitor = ModelMonitor(baseline_accuracy=0.60)
            except Exception as e:
                self.trading_logger.log_error(f"Failed to load ML Production Strategy: {e}")
                sys.exit(1)

        elif self.config.STRATEGY_TYPE == 'ml':
            model_path = Path('models') / 'production_model.pkl'
            scaler_path = Path('models') / 'production_scaler.pkl'
            self.strategy = MLTradingStrategySimple(self.config, model_path, scaler_path)
            self.trading_logger.log_system_event('STRATEGY', 'Using Legacy ML Strategy.')
            self.model_monitor = ModelMonitor(baseline_accuracy=0.97)

        elif self.config.STRATEGY_TYPE == 'ml_v2':
            model_path = Path('models') / 'production_model_v2.pkl'
            preprocessor_path = Path('models') / 'preprocessor_v2.pkl'
            self.strategy = MLTradingStrategyV2(self.config, model_path, preprocessor_path)
            self.model_monitor = ModelMonitor(baseline_accuracy=0.60)

        elif self.config.STRATEGY_TYPE == 'ml_alpha':
            model_path = Path('models') / 'production_model_v2_historical.pkl'
            scaler_path = Path('models') / 'preprocessor_v2_historical.pkl'
            self.strategy = MLTradingStrategyHistorical(self.config, model_path, scaler_path)
            self.model_monitor = ModelMonitor(baseline_accuracy=0.75)

        else:
            self.strategy = TradingStrategy(self.config)
            self.trading_logger.log_system_event('STRATEGY', 'Using Rule-Based Strategy.')
            self.model_monitor = None
        
        # Initialize analytics
        self.analytics = analytics or TradeAnalytics()
        
        # Initialize auto-optimizer (Only use for Rule-Based strategies)
        if 'ml' not in self.config.STRATEGY_TYPE:
            self.auto_optimizer = auto_optimizer or AutoOptimizer(self.config)
        else:
            self.auto_optimizer = None

        # Initialize monitors
        self.safety_monitor = SafetyMonitor(self.config)
        self.goal_tracker = GoalTracker(self.config)
        self.news_monitor = NewsSentimentMonitor(self.config) if self.config.NEWSAPI_ENABLED else None
        
        # Background analysis thread
        self.last_analysis_iteration = 0
        self.analysis_interval = analysis_interval or self.config.ANALYSIS_INTERVAL
        self.max_backoff_seconds = max_backoff_seconds or (self.config.CHECK_INTERVAL * 8)
        self._max_backoff_multiplier = max(2, int(self.max_backoff_seconds / max(self.config.CHECK_INTERVAL, 1)))
        self._analysis_queue = queue.Queue()
        self._analysis_thread = threading.Thread(target=self._analysis_worker, daemon=True)
        self._analysis_thread.start()

        # Shutdown handlers
        signal.signal(signal.SIGINT, self.signal_handler)
        signal.signal(signal.SIGTERM, self.signal_handler)

    def signal_handler(self, signum, frame):
        print("\nCtrl+C detected. Shutting down...")
        self.trading_logger.log_system_event('SHUTDOWN', 'Shutdown signal received.')
        sys.exit(0)

    def execute_trade(self, signal, current_price, reason='', signal_context=None, position=None, prediction_id=None):
        """Execute a trade based on the signal"""
        
        # Safety Monitor Check
        allowed, safety_reason = self.safety_monitor.should_allow_trade(signal)
        if not allowed:
            self.trading_logger.main_logger.warning(f"Trade blocked by safety monitor: {safety_reason}")
            return

        # --- BUY LOGIC (OPEN POSITION) ---
        if signal == 'BUY':
            if len(self.paper_trader.positions) >= self.config.MAX_CONCURRENT_POSITIONS:
                return

            if hasattr(self.strategy, 'get_trade_params'):
                trade_amount = self.paper_trader.usdt_balance * (self.config.TRADE_AMOUNT_PERCENT / 100.0)
            else:
                trade_amount = self.strategy.get_trade_amount(self.paper_trader.usdt_balance, current_price)

            if trade_amount <= 0:
                return

            # Prepare Metadata
            position_meta = {}
            if signal_context and 'risk' in signal_context:
                position_meta.update(signal_context['risk'])

            if prediction_id:
                position_meta['prediction_id'] = prediction_id

            # Store entry confidence for smarter exits (if available)
            if hasattr(self.strategy, 'last_diagnostics') and self.strategy.last_diagnostics:
                position_meta['entry_confidence'] = self.strategy.last_diagnostics.get('confidence')

            trade = self.paper_trader.buy(current_price, trade_amount, metadata=position_meta)
            
            if trade:
                self.analytics.add_trade(trade)
                self.safety_monitor.record_trade(trade)
                self.trading_logger.log_trade('BUY', current_price, trade['amount_btc'], trade['balance_usdt'], reason)

        # --- SELL LOGIC (CLOSE POSITION) ---
        elif signal == 'SELL' and self.paper_trader.positions:
            trade = self.paper_trader.sell(current_price, position=position)

            if trade:
                self.analytics.add_trade(trade)
                self.safety_monitor.record_trade(trade)
                profit_txt = f"Profit: ${trade.get('profit', 0):.2f}"
                self.trading_logger.log_trade('SELL', current_price, trade['amount_btc'], trade['balance_usdt'], f"{reason} | {profit_txt}")

                # Mark that we closed a position (for cooldown)
                self.position_closed_this_iteration = True

                if self.model_monitor and 'closed_positions' in trade:
                    for pos in trade['closed_positions']:
                        if 'prediction_id' in pos.get('meta', {}):
                            pid = pos['meta']['prediction_id']
                            is_profitable = trade.get('profit', 0) > 0
                            self.model_monitor.record_outcome(pid, is_profitable)

    def check_position_management(self, current_price, price_context=None):
        """Check TP/SL for open positions"""
        if not self.paper_trader.positions:
            return

        safe_price = self._resolve_safe_price(current_price, price_context)
        if safe_price is None:
            return

        for position in list(self.paper_trader.positions):
            self._manage_position(position, safe_price)

    def run_iteration(self):
        """Run one trading tick"""
        try:
            # Reset flag at start of iteration
            self.position_closed_this_iteration = False

            # 1. Fetch data
            market_data = self._fetch_market_data()
            if not market_data:
                return False

            # 2. Generate Signals
            signal_data = self._process_data_and_generate_signal(market_data)
            if not signal_data:
                return False

            # 3. Manage Existing Positions (TP/SL)
            self._manage_existing_positions(market_data['current_price'], signal_data.get('price_context'))

            # 4. Execute New Trades (If Signal)
            # Skip if we just closed a position to avoid immediate re-entry
            if not self.position_closed_this_iteration:
                self._execute_new_trade(signal_data, market_data['current_price'])
            else:
                self.trading_logger.main_logger.info("⏸️ Skipping new trade - position just closed (cooldown)")

            # 5. Housekeeping
            self._perform_periodic_tasks(market_data['current_price'])

            return True

        except Exception as e:
            self.trading_logger.log_error(f"Error in trading iteration: {e}", exception=e)
            return False

    def _fetch_market_data(self):
        current_price = self.data_fetcher.get_current_price(self.config.SYMBOL)
        if current_price is None:
            return None

        df = self.data_fetcher.get_historical_klines(self.config.SYMBOL, interval='1m', limit=240)
        order_book = self.data_fetcher.get_orderbook_depth(self.config.SYMBOL, limit=5)

        if df is None or len(df) == 0:
            return None
        
        return {"current_price": current_price, "order_book": order_book, "df": df}

    def _process_data_and_generate_signal(self, market_data):
        """Unified signal generation"""
        
        signal = 'HOLD'
        signal_context = {}
        prediction_id = None
        
        if self.config.STRATEGY_TYPE == 'ml_production':
            # True Alpha Strategy
            try:
                signal = self.strategy.get_signal(market_data['df'])
                params = self.strategy.get_trade_params()
                signal_context = {'risk': params}
                
                if self.model_monitor:
                    prediction_id = f"pred_{uuid.uuid4()}"
                    self.model_monitor.record_prediction(prediction_id, signal, signal_context)
            except Exception as e:
                self.trading_logger.log_error(f"ML Strategy Error: {e}")
                return None

        else:
            # Legacy Strategies
            df_with_indicators = self.strategy.calculate_indicators(market_data['df'])
            if df_with_indicators is None:
                return None
            
            orderbook_snapshot = self._build_orderbook_snapshot(market_data['order_book'], market_data['current_price'])
            signal, signal_context = self.strategy.generate_signal(df_with_indicators, orderbook_snapshot)
            
            if self.model_monitor:
                prediction_id = f"pred_{uuid.uuid4()}"
                self.model_monitor.record_prediction(prediction_id, signal, signal_context)

        # Integrate news sentiment gating/context
        if self.news_monitor:
            news_snapshot = self.news_monitor.get_latest_sentiment()
            if news_snapshot:
                signal_context = signal_context or {}
                signal_context['news'] = news_snapshot
                if signal == 'BUY':
                    blocked, reason = self.news_monitor.should_block_buy()
                    if blocked:
                        self.trading_logger.main_logger.warning(f"Buy blocked by news sentiment: {reason}")
                        signal = 'HOLD'
                if news_snapshot.get('block_signal'):
                    signal_context['news']['action'] = 'blocked_buy'

        # Logging
        orderbook_snapshot = self._build_orderbook_snapshot(market_data['order_book'], market_data['current_price'])
        current_price = market_data['current_price']
        price_context = {
            'orderbook_mid': orderbook_snapshot.get('mid_price') if orderbook_snapshot else None,
            'last_close': current_price
        }

        reasoning = f"Signal: {signal}"
        if signal == 'BUY':
            reasoning += " | High Confidence Setup Detected"

        self.trading_logger.log_decision(signal, current_price, {'price': current_price}, reasoning, signal_context)

        return {
            "signal": signal,
            "signal_context": signal_context,
            "reasoning": reasoning,
            "prediction_id": prediction_id,
            "price_context": price_context
        }

    def _manage_existing_positions(self, current_price, price_context):
        self.check_position_management(current_price, price_context)

    def _execute_new_trade(self, signal_data, current_price):
        self.execute_trade(
            signal_data['signal'],
            current_price,
            signal_data['reasoning'],
            signal_data['signal_context'],
            prediction_id=signal_data['prediction_id']
        )

    def _manage_position(self, position, current_price):
        entry_price = position.get('entry_price')
        meta = position.get('meta', {})
        sl_price = meta.get('stop_loss')
        tp_price = meta.get('take_profit')

        if sl_price and current_price <= sl_price:
            self.trading_logger.main_logger.warning(f"⛔ Stop Loss hit at ${current_price:.2f}")
            self.execute_trade('SELL', current_price, 'Stop Loss', position=position)
            self.position_closed_this_iteration = True
            return True

        if tp_price and current_price >= tp_price:
            self.trading_logger.main_logger.info(f"✅ Take Profit hit at ${current_price:.2f}")
            self.execute_trade('SELL', current_price, 'Take Profit', position=position)
            self.position_closed_this_iteration = True
            return True

        # Fallback
        if not sl_price and self.strategy.check_stop_loss(entry_price, current_price):
            self.execute_trade('SELL', current_price, 'Fallback Stop Loss', position=position)
            self.position_closed_this_iteration = True
            return True

        return False

    def _perform_periodic_tasks(self, current_price):
        if self.iteration % 10 == 0:
            portfolio_val = self.paper_trader.get_portfolio_value(current_price)
            pnl = portfolio_val - self.config.INITIAL_BALANCE
            
            self.trading_logger.log_portfolio_snapshot(
                current_price,
                self.paper_trader.usdt_balance,
                self.paper_trader.btc_balance,
                portfolio_val,
                pnl,
                self.paper_trader.current_position,
                self.paper_trader.asset_symbol
            )

            self.safety_monitor.check_portfolio_safety(portfolio_val, current_price)
            
            if self.goal_tracker.goal_enabled:
                cont, reason = self.goal_tracker.should_continue_trading(portfolio_val)
                if not cont:
                    self.trading_logger.main_logger.critical(f"GOAL REACHED: {reason}")
                    self.running = False
                else:
                    msg = self.goal_tracker.get_status_message(portfolio_val)
                    self.trading_logger.main_logger.info(f"GOAL STATUS: {msg}")

        if self.model_monitor and self.iteration % 50 == 0:
            self.model_monitor.check_performance()

    # --- HELPER METHODS ---
    def _parse_symbol_assets(self, symbol):
        known_quotes = ['USDT', 'BUSD', 'USDC', 'BTC', 'ETH', 'BNB']
        for quote in known_quotes:
            if symbol.endswith(quote):
                base = symbol[:-len(quote)] or symbol
                return base, quote
        return symbol, 'USDT'

    def _log_exchange_balances(self):
        if not self.data_fetcher: return
        try:
            q_bal = self.data_fetcher.get_account_balance(self.quote_asset)
            b_bal = self.data_fetcher.get_account_balance(self.base_asset)
            self.trading_logger.log_system_event('BALANCE', f"{self.quote_asset}: {q_bal:.4f}, {self.base_asset}: {b_bal:.6f}")
        except Exception: pass

    def _build_orderbook_snapshot(self, order_book, current_price):
        if not order_book: return None
        bids, asks = order_book.get('bids', []), order_book.get('asks', [])
        best_bid = bids[0][0] if bids else None
        best_ask = asks[0][0] if asks else None
        return {
            'mid_price': (best_bid + best_ask) / 2 if best_bid and best_ask else current_price,
            'spread': (best_ask - best_bid) if best_bid and best_ask else 0
        }

    def _resolve_safe_price(self, market_price, price_context=None):
        return market_price

    def _calculate_sleep_duration(self, iteration_start, success, failure_streak):
        elapsed = time.perf_counter() - iteration_start
        base = self.config.CHECK_INTERVAL
        if not success:
            multiplier = min(2 ** (failure_streak - 1), 8)
            return max(0, (base * multiplier) - elapsed)
        return max(0, base - elapsed)

    def _enqueue_analysis(self, final=False, wait=False):
        if self._analysis_thread:
            self._analysis_queue.put((final, None))

    def _analysis_worker(self):
        while True:
            task = self._analysis_queue.get()
            if task is None: break
            self._perform_analysis(final=task[0])
            self._analysis_queue.task_done()

    def _perform_analysis(self, final=False):
        if self.auto_optimizer and self.config.STRATEGY_TYPE != 'ml_production':
            analysis = self.analytics.analyze_trades()
            if self.auto_optimizer.should_optimize(analysis.get('total_trades', 0)):
                self.auto_optimizer.optimize_parameters(analysis)

    def _stop_analysis_worker(self):
        if self._analysis_thread:
            self._analysis_queue.put(None)
            self._analysis_thread.join(timeout=5)

    def run(self):
        """Main bot loop"""
        self.trading_logger.log_system_event('STARTUP', 'Starting Autonomous Trading Bot')

        self.running = True
        start_time = datetime.now()
        failure_streak = 0

        try:
            while self.running:
                iteration_start = time.perf_counter()
                self.iteration += 1

                success = self.run_iteration()
                if success:
                    failure_streak = 0
                else:
                    failure_streak += 1

                sleep_duration = self._calculate_sleep_duration(iteration_start, success, failure_streak)
                if not success and sleep_duration > 0:
                    self.trading_logger.log_system_event(
                        'BACKOFF',
                        f"Iteration failed (streak={failure_streak}). Backing off for {sleep_duration:.2f}s"
                    )

                if sleep_duration > 0:
                    time.sleep(sleep_duration)

        except Exception as e:
            self.trading_logger.log_error(f"Fatal error: {e}", exception=e)

        finally:
            self.trading_logger.log_system_event('SHUTDOWN', 'Generating final reports')

            current_price = self.data_fetcher.get_current_price(self.config.SYMBOL)
            if current_price:
                self.paper_trader.print_stats(current_price)

            self._enqueue_analysis(final=True, wait=True)
            self._stop_analysis_worker()

            runtime = datetime.now() - start_time
            self.trading_logger.log_system_event('SHUTDOWN', f"Total runtime: {runtime}")
            self.trading_logger.log_system_event('SHUTDOWN', 'Bot shutdown complete')
            
            print("\nFinal log files:")
            for log_type, log_path in self.trading_logger.get_log_summary().items():
                print(f"  {log_type}: {log_path}")

def main():
    bot = TradingBot()
    bot.run()

if __name__ == '__main__':
    main()
