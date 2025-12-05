import pandas as pd
import numpy as np
import ta
import joblib

class MLStrategyProduction:
    def __init__(self, model_path='models/production_model.pkl', scaler_path='models/preprocessor.pkl'):
        print(f"Loading Holy Grail (STATIONARY) Model from {model_path}...")
        try:
            self.model = joblib.load(model_path)
            self.scaler = joblib.load(scaler_path)
        except Exception as e:
            print(f"CRITICAL ERROR LOADING MODEL: {e}")
            raise e

        # Confidence thresholds with a neutral band to avoid whipsaws
        self.buy_confidence_threshold = 0.62
        self.sell_confidence_threshold = 0.38
        # Backwards compatible field (bot.py logs this value)
        self.min_confidence = self.buy_confidence_threshold

        # Dynamic risk settings derived from volatility
        self.stop_loss_atr_multiplier = 0.8   # ~0.8 * ATR below price
        self.take_profit_atr_multiplier = 1.6 # aim for 1.6 * ATR above price
        self.min_stop_loss_pct = 0.003        # 0.30%
        self.min_take_profit_pct = 0.005      # 0.50%
        self.target_profit = None
        self.stop_loss = None

        # Momentum guardrails to prevent buying tops / selling bottoms
        self.exhaustion_log_return = 0.0075   # 0.75% candle
        self.exhaustion_penalty = 0.08        # reduce buy confidence by 8%
        self.overbought_rsi = 74
        self.oversold_rsi = 30
        self.ema_distance_limit = 0.02        # 2% above/below EMA

    def calculate_indicators(self, df):
        """
        Calculates the stationary technical indicators.
        Also maps indicator names for UI display compatibility.
        """
        try:
            if df is None or len(df) == 0:
                return None
            
            # Need at least some data for indicators
            if len(df) < 20:
                return None
            
            # Ensure required columns exist
            required_cols = ['open', 'high', 'low', 'close', 'volume']
            missing_cols = [col for col in required_cols if col not in df.columns]
            if missing_cols:
                print(f"[MLStrategyProduction WARNING] Missing columns: {missing_cols}")
                return None
            
            df = df.copy()
            
            cols = ['close', 'high', 'low', 'volume']
            for c in cols:
                df[c] = pd.to_numeric(df[c], errors='coerce')
            
            # 1. Price Movement
            df['feat_log_return'] = np.log(df['close'] / df['close'].shift(1))
            
            # 2. Volatility (ATR as % of Price)
            atr = ta.volatility.AverageTrueRange(df['high'], df['low'], df['close'], window=14)
            df['feat_atr_pct'] = atr.average_true_range() / df['close']
            
            # 3. Relative MACD
            macd = ta.trend.MACD(df['close'])
            df['feat_macd_norm'] = macd.macd() / df['close']
            df['feat_macd_signal_norm'] = macd.macd_signal() / df['close']
            df['feat_macd_hist_norm'] = macd.macd_diff() / df['close']
            
            # 4. RSI & Stoch
            df['feat_rsi'] = ta.momentum.rsi(df['close'], window=14)
            stoch = ta.momentum.StochasticOscillator(df['high'], df['low'], df['close'])
            df['feat_stoch_k'] = stoch.stoch()
            
            # 5. EMA Distances
            ema_short = ta.trend.ema_indicator(df['close'], window=9)
            ema_long = ta.trend.ema_indicator(df['close'], window=21)
            df['feat_dist_ema_short'] = (df['close'] - ema_short) / ema_short
            df['feat_dist_ema_long'] = (df['close'] - ema_long) / ema_long
            
            # 6. Volume Change
            df['feat_vol_change'] = df['volume'].pct_change()

            df = df.replace([np.inf, -np.inf], np.nan).fillna(0)
            
            # Map indicator names to match what the UI expects
            # The UI expects: rsi, macd, macd_signal, ema_short, ema_long, atr, atr_percent
            if 'feat_rsi' in df.columns:
                df['rsi'] = df['feat_rsi']
            if 'feat_macd_norm' in df.columns:
                # Convert normalized MACD back to absolute values for display
                df['macd'] = df['feat_macd_norm'] * df['close']
            if 'feat_macd_signal_norm' in df.columns:
                df['macd_signal'] = df['feat_macd_signal_norm'] * df['close']
            if 'feat_dist_ema_short' in df.columns:
                # Convert EMA distance back to EMA value for display
                df['ema_short'] = df['close'] / (1 + df['feat_dist_ema_short'])
            if 'feat_dist_ema_long' in df.columns:
                df['ema_long'] = df['close'] / (1 + df['feat_dist_ema_long'])
            if 'feat_atr_pct' in df.columns:
                # Convert ATR % back to absolute ATR for display
                df['atr'] = df['feat_atr_pct'] * df['close']
                df['atr_percent'] = df['feat_atr_pct'] * 100
            
            return df
        except Exception as e:
            import traceback
            print(f"[MLStrategyProduction ERROR] Error in calculate_indicators: {e}")
            print(f"[MLStrategyProduction ERROR] Traceback: {traceback.format_exc()}")
            # Return None to let API handle fallback
            return None

    def extract_features(self, df):
        return self.calculate_indicators(df)

    def get_signal(self, market_data):
        if len(market_data) < 205:  # Need enough for 200 EMA buffer
            self.last_diagnostics = None
            return 'HOLD'
            
        df = self.calculate_indicators(market_data)
        if df is None:
            self.last_diagnostics = None
            return 'HOLD'
        
        feature_cols = [
            'feat_log_return', 'feat_atr_pct', 'feat_macd_norm', 
            'feat_macd_signal_norm', 'feat_macd_hist_norm', 'feat_rsi', 
            'feat_stoch_k', 'feat_dist_ema_short', 'feat_dist_ema_long', 
            'feat_vol_change'
        ]
        
        last_row = df.iloc[[-1]][feature_cols]
        
        try:
            scaled_row = self.scaler.transform(last_row)
        except Exception as e:
            self.last_diagnostics = None
            return 'HOLD'
        
        probas = self.model.predict_proba(scaled_row)[0]
        classes = getattr(self.model, 'classes_', [0, 1])
        if len(classes) != 2:
            # Unexpected classifier configuration, stay flat
            self.last_diagnostics = None
            return 'HOLD'
        class_prob_map = dict(zip(classes, probas))
        # Assume class "1" represents a profitable BUY outcome
        prob_buy = class_prob_map.get(1, class_prob_map.get('BUY', probas.max()))
        prob_sell = class_prob_map.get(0, class_prob_map.get('SELL', 1 - prob_buy))
        raw_prob_buy = prob_buy
        raw_prob_sell = prob_sell

        # Momentum filters to avoid buying the top or panic-selling lows
        rsi = float(last_row['feat_rsi'].values[0])
        log_return = float(last_row['feat_log_return'].values[0])
        ema_distance = float(last_row['feat_dist_ema_short'].values[0])
        penalty = 0.0
        bonus = 0.0

        if log_return > self.exhaustion_log_return:
            penalty += self.exhaustion_penalty
        if abs(ema_distance) > self.ema_distance_limit and ema_distance > 0:
            penalty += 0.05  # getting extended above EMA
        if rsi >= self.overbought_rsi:
            penalty += 0.05

        if rsi <= self.oversold_rsi and log_return < -self.exhaustion_log_return:
            bonus += 0.08  # oversold bounce potential
        elif rsi <= self.oversold_rsi:
            bonus += 0.04

        prob_buy = min(1.0, max(0.0, prob_buy - penalty + bonus))
        prob_sell = 1.0 - prob_buy  # keep probabilities complementary
        
        # Build dynamic risk targets using ATR
        risk = self._build_dynamic_risk(df)

        # Store diagnostics for API/UI access
        from datetime import datetime
        self.last_diagnostics = {
            'status': None,
            'confidence': prob_buy,
            'confidence_percent': prob_buy * 100,
            'raw_confidence': raw_prob_buy,
            'raw_confidence_percent': raw_prob_buy * 100,
            'required_confidence': self.buy_confidence_threshold,
            'required_confidence_percent': self.buy_confidence_threshold * 100,
            'sell_confidence': prob_sell,
            'sell_threshold': self.sell_confidence_threshold,
            'rsi': rsi,
            'stoch': float(last_row['feat_stoch_k'].values[0]),
            'macd': float(last_row['feat_macd_norm'].values[0] * df.iloc[-1]['close']),  # Convert back for display
            'log_return': log_return,
            'log_return_percent': log_return * 100,
            'ema_distance_percent': ema_distance * 100,
            'risk': risk,
            'insight': None,
            'timestamp': datetime.now().isoformat()
        }

        status = "⏸️ HOLDING - Neutral"
        signal = 'HOLD'
        if prob_buy >= self.buy_confidence_threshold:
            signal = 'BUY'
            status = "🟢 BUY NOW"
        elif prob_buy <= self.sell_confidence_threshold:
            signal = 'SELL'
            status = f"🔴 SELL - Confidence {prob_buy:.1%}"
        else:
            status = f"⏸️ HOLDING - Neutral ({prob_buy:.1%})"

        self.last_diagnostics['status'] = status

        if signal == 'BUY' and risk:
            self.target_profit = risk.get('take_profit')
            self.stop_loss = risk.get('stop_loss')

        print(f"\n{'='*60}")
        print(f"🧠 ML BRAIN DIAGNOSTICS (PURE ML MODE)")
        print(f"{'='*60}")
        print(f"DECISION:    {status}")
        print(f"Confidence:  {prob_buy:.2%} (raw {raw_prob_buy:.2%})")
        print(f"Thresholds:  BUY ≥ {self.buy_confidence_threshold:.0%} | SELL ≤ {self.sell_confidence_threshold:.0%}")
        if risk:
            print(f"Risk Mgmt:   TP @ {risk['take_profit']:.2f} | SL @ {risk['stop_loss']:.2f}")
        else:
            print(f"Risk Mgmt:   ATR data unavailable - TP/SL skipped")
        print(f"Market Data: RSI={rsi:.1f} | Return={log_return*100:.3f}% | EMA Δ={ema_distance*100:.2f}%")
        print(f"{'='*60}\n")

        return signal
    
    def get_diagnostics(self):
        """Get the last diagnostic information from get_signal()"""
        return getattr(self, 'last_diagnostics', None)

    def get_trade_params(self):
        return {
            'take_profit': self.target_profit,
            'stop_loss': self.stop_loss
        }

    def _build_dynamic_risk(self, df):
        """Derive TP/SL targets from ATR so we don't wait for ML signals to exit."""
        try:
            last = df.iloc[-1]
        except Exception:
            self.target_profit = None
            self.stop_loss = None
            return {}

        price = float(last.get('close', 0))
        atr_pct = float(last.get('feat_atr_pct', 0))
        if price <= 0 or atr_pct <= 0:
            self.target_profit = None
            self.stop_loss = None
            return {}

        atr_value = atr_pct * price
        stop_distance = max(
            atr_value * self.stop_loss_atr_multiplier,
            price * self.min_stop_loss_pct
        )
        take_profit_distance = max(
            atr_value * self.take_profit_atr_multiplier,
            price * self.min_take_profit_pct
        )

        self.stop_loss = round(price - stop_distance, 2)
        self.target_profit = round(price + take_profit_distance, 2)

        return {
            'atr': round(atr_value, 4),
            'atr_percent': round(atr_pct * 100, 3),
            'stop_loss': self.stop_loss,
            'take_profit': self.target_profit,
            'trail_multiplier': self.stop_loss_atr_multiplier
        }

    def check_stop_loss(self, entry_price, current_price):
        """Compatibility helper if parent logic queries for a fallback SL."""
        if self.stop_loss is None:
            return False
        return current_price <= self.stop_loss
