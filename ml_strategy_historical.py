"""
ML-based Trading Strategy - Historical Triple Barrier Model

This strategy uses a model trained on historical market data labeled using
the Triple Barrier Method. It predicts profitable trading opportunities.

Key features:
- Model predicts: P(price will hit +1.5% before -0.75% or 4 hours)
- BUY signal when P(profitable) > confidence threshold
- Uses technical indicators directly (RSI, MACD, EMA, Bollinger, ATR, etc.)
"""

import pandas as pd
import numpy as np
import joblib
from pathlib import Path
from strategy import TradingStrategy
import logging

logger = logging.getLogger(__name__)


class MLTradingStrategyHistorical(TradingStrategy):
    """
    A trading strategy using the Triple Barrier trained model.

    The model predicts whether entering a position NOW will hit the profit
    target (+1.5%) before hitting the stop loss (-0.75%) or time expiring (4 hours).
    """

    def __init__(self, config, model_path: Path, scaler_path: Path):
        super().__init__(config)
        self.model = self.load_model(model_path)
        self.scaler = self.load_scaler(scaler_path)

        # Confidence threshold for trading
        self.profit_confidence_threshold = getattr(config, 'ML_PROFIT_CONFIDENCE_THRESHOLD', 0.60)

        # Feature columns (must match training)
        self.feature_cols = [
            # RSI
            'rsi', 'rsi_7',
            # MACD
            'macd', 'macd_signal', 'macd_diff',
            # EMA
            'ema_9', 'ema_21', 'ema_50',
            # Bollinger Bands
            'bb_high', 'bb_low', 'bb_mid', 'bb_width',
            # ATR
            'atr', 'atr_percent',
            # Stochastic
            'stoch_k', 'stoch_d',
            # Volume
            'volume_sma', 'volume_ratio',
            # Price momentum
            'price_change_1', 'price_change_5', 'price_change_15'
        ]

        logger.info(f"ML Strategy Historical initialized with confidence threshold: {self.profit_confidence_threshold}")

    def load_model(self, model_path: Path):
        """Loads the trained model from a file."""
        if not model_path.exists():
            logger.error(f"Model not found at {model_path}. ML strategy will not work.")
            return None
        logger.info(f"Loading ML model from {model_path}")
        return joblib.load(model_path)

    def load_scaler(self, scaler_path: Path):
        """Loads the fitted scaler from a file."""
        if not scaler_path.exists():
            logger.error(f"Scaler not found at {scaler_path}. ML strategy will not work.")
            return None
        logger.info(f"Loading scaler from {scaler_path}")
        return joblib.load(scaler_path)

    def generate_signal(self, df, orderbook=None):
        """
        Generate a trading signal using the loaded ML model.

        The model predicts: "Will entering a position now be profitable?"
        - If P(profitable) > threshold: BUY
        - Otherwise: HOLD
        """
        if self.model is None or self.scaler is None:
            return 'HOLD', self._empty_signal_context()

        # Calculate technical indicators
        df_with_indicators = self.calculate_indicators(df)
        if df_with_indicators is None or len(df_with_indicators) < 2:
            return 'HOLD', self._empty_signal_context()

        latest_data = df_with_indicators.iloc[-1]

        # Extract features in the correct order
        try:
            feature_values = []
            missing_features = []

            for feature_name in self.feature_cols:
                if feature_name in latest_data.index:
                    value = latest_data[feature_name]
                    if pd.isna(value):
                        # Use 0 for missing values (scaler will handle it)
                        feature_values.append(0.0)
                        missing_features.append(feature_name)
                    else:
                        feature_values.append(float(value))
                else:
                    feature_values.append(0.0)
                    missing_features.append(feature_name)

            if missing_features:
                logger.warning(f"Missing or NaN features: {missing_features}")

            # Create feature array and scale
            feature_array = np.array(feature_values).reshape(1, -1)
            scaled_features = self.scaler.transform(feature_array)

            # Predict probability
            profit_probability = self.model.predict_proba(scaled_features)[0][1]  # P(profitable)

            # Generate signal
            if profit_probability >= self.profit_confidence_threshold:
                signal = 'BUY'
            else:
                signal = 'HOLD'

            # Build context
            context = {
                'signal': signal,
                'ml_profit_probability': float(profit_probability),
                'ml_confidence_threshold': self.profit_confidence_threshold,
                'model_version': 'historical_triple_barrier',
                # Include key indicators for logging
                'price': float(latest_data['close']),
                'rsi': float(latest_data['rsi']) if 'rsi' in latest_data.index else None,
                'macd': float(latest_data['macd']) if 'macd' in latest_data.index else None,
                'ema_9': float(latest_data['ema_9']) if 'ema_9' in latest_data.index else None,
                'ema_21': float(latest_data['ema_21']) if 'ema_21' in latest_data.index else None,
                'atr_percent': float(latest_data['atr_percent']) if 'atr_percent' in latest_data.index else None,
            }

            logger.info(f"ML Signal: {signal} (P(profitable)={profit_probability:.3f})")

            return signal, context

        except Exception as e:
            logger.error(f"Error generating ML signal: {e}", exc_info=True)
            return 'HOLD', self._empty_signal_context()

    def _empty_signal_context(self):
        """Returns an empty context dict."""
        return {
            'signal': 'HOLD',
            'ml_profit_probability': 0.0,
            'ml_confidence_threshold': self.profit_confidence_threshold,
            'model_version': 'historical_triple_barrier',
            'error': 'Model or scaler not loaded'
        }
