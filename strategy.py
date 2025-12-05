import pandas as pd
from ta.momentum import RSIIndicator, StochasticOscillator
from ta.trend import MACD, EMAIndicator
import logging

logger = logging.getLogger(__name__)

class TradingStrategy:
    """Technical indicator-based trading strategy"""

    def __init__(self, config):
        self.config = config
        self.cached_indicators = None
        self.last_kline_timestamp = None

    def calculate_indicators(self, df):
        """
        Calculate technical indicators on price data.
        Utilizes a cache to avoid re-calculating on every tick if the underlying k-line data has not changed.
        """
        if df is None or len(df) < 50:
            logger.warning("Insufficient data for indicator calculation")
            return None

        # Check if the latest k-line is new
        latest_kline_time = df.index[-1]
        if self.last_kline_timestamp and latest_kline_time == self.last_kline_timestamp and self.cached_indicators is not None:
            logger.debug("Using cached indicators as k-line data is unchanged.")
            # Return a copy to ensure the cache is not accidentally modified downstream
            return self.cached_indicators.copy()

        logger.info(f"New k-line data detected at {latest_kline_time}. Recalculating indicators.")
        
        # --- Start of new calculation ---

        # RSI
        rsi = RSIIndicator(close=df['close'], window=self.config.RSI_PERIOD)
        df['rsi'] = rsi.rsi()

        # MACD
        macd = MACD(
            close=df['close'],
            window_slow=self.config.MACD_SLOW,
            window_fast=self.config.MACD_FAST,
            window_sign=self.config.MACD_SIGNAL
        )
        df['macd'] = macd.macd()
        df['macd_signal'] = macd.macd_signal()
        df['macd_diff'] = macd.macd_diff()

        # EMA
        ema_short = EMAIndicator(close=df['close'], window=self.config.EMA_SHORT)
        ema_long = EMAIndicator(close=df['close'], window=self.config.EMA_LONG)
        df['ema_short'] = ema_short.ema_indicator()
        df['ema_long'] = ema_long.ema_indicator()

        # Stochastic oscillator (fast settings)
        try:
            stoch = StochasticOscillator(
                high=df['high'],
                low=df['low'],
                close=df['close'],
                window=self.config.STOCH_K_PERIOD,
                smooth_window=self.config.STOCH_SMOOTHING
            )
            df['stoch_k'] = stoch.stoch()
            df['stoch_d'] = df['stoch_k'].rolling(self.config.STOCH_D_PERIOD).mean()
        except Exception as exc:
            logger.warning(f"Failed to calculate stochastic oscillator: {exc}")
            df['stoch_k'] = pd.NA
            df['stoch_d'] = pd.NA

        # ATR-based volatility metrics (EMA style)
        prev_close = df['close'].shift(1)
        high_low = df['high'] - df['low']
        high_close = (df['high'] - prev_close).abs()
        low_close = (df['low'] - prev_close).abs()
        true_range = pd.concat([high_low, high_close, low_close], axis=1).max(axis=1)
        df['atr'] = true_range.ewm(span=self.config.ATR_PERIOD, adjust=False).mean()
        df['atr_percent'] = (df['atr'] / df['close']) * 100

        # Update cache
        self.cached_indicators = df.copy()
        self.last_kline_timestamp = df.index[-1]
        
        logger.debug(f"Indicator cache updated for timestamp {self.last_kline_timestamp}.")

        return df

    def generate_signal(self, df, orderbook=None):
        """
        Generate trading signal based on weighted technical indicators.
        Returns tuple of (signal, context)
        """
        if df is None or len(df) < 2:
            return 'HOLD', self._empty_signal_context()

        required_columns = {'rsi', 'macd', 'macd_signal', 'ema_short', 'ema_long'}
        if not required_columns.issubset(df.columns):
            df = self.calculate_indicators(df)
            if df is None:
                return 'HOLD', self._empty_signal_context()

        current = df.iloc[-1]
        previous = df.iloc[-2]

        context = self._empty_signal_context()
        context['atr'] = float(current.get('atr', 0)) if pd.notna(current.get('atr')) else None
        context['atr_percent'] = float(current.get('atr_percent', 0)) if pd.notna(current.get('atr_percent')) else None
        if orderbook:
            context['orderbook'] = orderbook

        volatility_ok, volatility_reason = self._volatility_ok(current)
        context['volatility_ok'] = volatility_ok
        context['volatility_reason'] = volatility_reason
        if self.config.ENABLE_VOLATILITY_FILTER and not volatility_ok:
            context['selected_signal'] = 'HOLD'
            return 'HOLD', context

        trend_gap_pct = self._trend_gap_percent(current)
        context['trend_gap_pct'] = trend_gap_pct

        def add_signal(side, weight, reason):
            score_key = f"{side}_score"
            reason_key = f"{side}_reasons"
            context[score_key] += weight
            context[reason_key].append((reason, weight))

        # RSI contributions
        if pd.notna(current['rsi']):
            if current['rsi'] < self.config.RSI_OVERSOLD:
                add_signal('buy', 2.0, f"RSI oversold ({current['rsi']:.2f})")
                logger.debug(f"RSI oversold: {current['rsi']:.2f}")
            elif current['rsi'] <= self.config.RSI_OVERSOLD + 5:
                add_signal('buy', 1.0, f"RSI near oversold ({current['rsi']:.2f})")
            elif current['rsi'] > self.config.RSI_OVERBOUGHT:
                add_signal('sell', 2.0, f"RSI overbought ({current['rsi']:.2f})")
                logger.debug(f"RSI overbought: {current['rsi']:.2f}")
            elif current['rsi'] >= self.config.RSI_OVERBOUGHT - 5:
                add_signal('sell', 1.0, f"RSI near overbought ({current['rsi']:.2f})")

        # MACD contributions
        if pd.notna(current['macd']) and pd.notna(current['macd_signal']):
            current_diff = current['macd'] - current['macd_signal']
            prev_diff = None
            if pd.notna(previous['macd']) and pd.notna(previous['macd_signal']):
                prev_diff = previous['macd'] - previous['macd_signal']

            if prev_diff is not None:
                if prev_diff <= 0 and current_diff > 0:
                    add_signal('buy', 1.5, "MACD bullish crossover")
                    logger.debug("MACD bullish crossover")
                elif prev_diff >= 0 and current_diff < 0:
                    add_signal('sell', 1.5, "MACD bearish crossover")
                    logger.debug("MACD bearish crossover")

            if current_diff > 0:
                add_signal('buy', 0.5, "MACD above signal line")
            elif current_diff < 0:
                add_signal('sell', 0.5, "MACD below signal line")

        # EMA contributions
        if pd.notna(current['ema_short']) and pd.notna(current['ema_long']):
            if pd.notna(previous['ema_short']) and pd.notna(previous['ema_long']):
                if previous['ema_short'] <= previous['ema_long'] and current['ema_short'] > current['ema_long']:
                    add_signal('buy', 1.5, "EMA golden cross")
                    logger.debug("EMA golden cross")
                elif previous['ema_short'] >= previous['ema_long'] and current['ema_short'] < current['ema_long']:
                    add_signal('sell', 1.5, "EMA death cross")
                    logger.debug("EMA death cross")

            if current['ema_short'] > current['ema_long']:
                add_signal('buy', 0.5, "Short EMA above long EMA")
            elif current['ema_short'] < current['ema_long']:
                add_signal('sell', 0.5, "Short EMA below long EMA")

        # Stochastic oscillator contributions
        stoch_k = current.get('stoch_k')
        stoch_d = current.get('stoch_d')
        if pd.notna(stoch_k):
            if stoch_k < self.config.STOCH_OVERSOLD:
                add_signal('buy', 1.5, f"Stochastic oversold (%K={stoch_k:.2f})")
            elif stoch_k > self.config.STOCH_OVERBOUGHT:
                add_signal('sell', 1.5, f"Stochastic overbought (%K={stoch_k:.2f})")

            if pd.notna(stoch_d):
                if stoch_k > stoch_d:
                    add_signal('buy', 0.5, "Stochastic %K above %D")
                elif stoch_k < stoch_d:
                    add_signal('sell', 0.5, "Stochastic %K below %D")

        # Order book imbalance contribution
        if orderbook:
            imbalance = orderbook.get('imbalance')
            context['orderbook_imbalance'] = imbalance
            if imbalance is not None:
                if imbalance >= self.config.ORDERBOOK_IMBALANCE_THRESHOLD:
                    add_signal('buy', self.config.ORDERBOOK_IMBALANCE_WEIGHT,
                               f"Bid-heavy order book ({imbalance*100:.1f}%)")
                elif imbalance <= -self.config.ORDERBOOK_IMBALANCE_THRESHOLD:
                    add_signal('sell', self.config.ORDERBOOK_IMBALANCE_WEIGHT,
                               f"Ask-heavy order book ({abs(imbalance)*100:.1f}%)")

        buy_score = context['buy_score']
        sell_score = context['sell_score']

        signal = 'HOLD'
        if buy_score >= self.config.MIN_BUY_SCORE and buy_score >= sell_score:
            trend_ok = self._trend_confirms_trade(trend_gap_pct, direction='buy')
            if trend_ok or self._trend_override_allowed(current.get('rsi'), 'buy'):
                logger.info(f"BUY signal generated (score={buy_score:.2f})")
                signal = 'BUY'
            else:
                context['trend_filter'] = 'Bullish score rejected: EMA gap too weak'
        elif sell_score >= self.config.MIN_SELL_SCORE and sell_score > buy_score:
            trend_ok = self._trend_confirms_trade(trend_gap_pct, direction='sell')
            if trend_ok or self._trend_override_allowed(current.get('rsi'), 'sell'):
                logger.info(f"SELL signal generated (score={sell_score:.2f})")
                signal = 'SELL'
            else:
                context['trend_filter'] = 'Bearish score rejected: EMA gap too weak'

        if signal == 'BUY':
            risk = self._build_risk_model(current)
            if risk:
                context['risk'] = risk
            else:
                context['risk'] = {}

        context['selected_signal'] = signal
        return signal, context

    def _empty_signal_context(self):
        return {
            'buy_score': 0.0,
            'sell_score': 0.0,
            'buy_reasons': [],
            'sell_reasons': [],
            'selected_signal': 'HOLD',
            'risk': {},
            'volatility_ok': True,
            'volatility_reason': '',
            'atr': None,
            'atr_percent': None,
            'trend_gap_pct': None,
            'trend_filter': '',
            'orderbook': None,
            'orderbook_imbalance': None
        }

    def _volatility_ok(self, current):
        atr_pct = current.get('atr_percent')
        if pd.isna(atr_pct):
            return False, 'ATR unavailable'
        if atr_pct < self.config.MIN_ATR_PERCENT:
            return False, f'Volatility too low ({atr_pct:.2f}% < {self.config.MIN_ATR_PERCENT}%)'
        if not self.config.ALLOW_HIGH_VOLATILITY and atr_pct > self.config.MAX_ATR_PERCENT:
            return False, f'Volatility too high ({atr_pct:.2f}% > {self.config.MAX_ATR_PERCENT}%)'
        return True, ''

    def _trend_gap_percent(self, current):
        ema_short = current.get('ema_short')
        ema_long = current.get('ema_long')
        if pd.isna(ema_short) or pd.isna(ema_long) or ema_long == 0:
            return 0.0
        return ((ema_short - ema_long) / ema_long) * 100.0

    def _trend_confirms_trade(self, gap_pct, direction='buy'):
        threshold = self.config.EMA_TREND_THRESHOLD
        if threshold <= 0:
            return True
        if direction == 'buy':
            return gap_pct >= threshold
        return gap_pct <= -threshold

    def _trend_override_allowed(self, rsi_value, direction='buy'):
        if rsi_value is None or pd.isna(rsi_value):
            return False
        if direction == 'buy':
            return rsi_value <= self.config.RSI_FORCE_TREND_OVERSOLD
        return rsi_value >= self.config.RSI_FORCE_TREND_OVERBOUGHT

    def _build_risk_model(self, current):
        atr = current.get('atr')
        price = current.get('close')
        if pd.isna(atr) or atr <= 0 or pd.isna(price):
            return {}

        stop_loss = price - (atr * self.config.ATR_MULTIPLIER_SL)
        take_profit = price + (atr * self.config.ATR_MULTIPLIER_TP)
        return {
            'atr': float(atr),
            'atr_percent': float(current.get('atr_percent', 0)) if pd.notna(current.get('atr_percent')) else None,
            'stop_loss': float(stop_loss),
            'take_profit': float(take_profit),
            'trail_multiplier': self.config.ATR_MULTIPLIER_SL
        }

    def check_stop_loss(self, entry_price, current_price):
        """Check if stop loss is triggered"""
        loss_percent = ((current_price - entry_price) / entry_price) * 100
        if loss_percent <= -self.config.STOP_LOSS_PERCENT:
            logger.warning(f"Stop loss triggered! Loss: {loss_percent:.2f}%")
            return True
        return False

    def check_take_profit(self, entry_price, current_price):
        """Check if take profit is triggered"""
        profit_percent = ((current_price - entry_price) / entry_price) * 100
        if profit_percent >= self.config.TAKE_PROFIT_PERCENT:
            logger.info(f"Take profit triggered! Profit: {profit_percent:.2f}%")
            return True
        return False

    def get_trade_amount(self, balance, current_price):
        """Calculate trade amount based on available balance"""
        max_amount = balance * (self.config.TRADE_AMOUNT_PERCENT / 100.0)
        return min(max_amount, balance * (self.config.MAX_POSITION_SIZE_PERCENT / 100.0))
