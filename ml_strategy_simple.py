"""
ML-based trading strategy using simple feature extraction.
Compatible with simple_model trained on 16 raw features.
"""
import pandas as pd
import joblib
import json
from pathlib import Path
from strategy import TradingStrategy
import logging

logger = logging.getLogger(__name__)

class MLTradingStrategySimple(TradingStrategy):
    """
    A trading strategy that uses a trained ML model with simple feature extraction.
    """
    def __init__(self, config, model_path=None, scaler_path=None):
        super().__init__(config)

        # Default paths
        if model_path is None:
            model_path = Path('models/production_model.pkl')
        if scaler_path is None:
            scaler_path = Path('models/production_scaler.pkl')

        self.model = self.load_model(model_path)
        self.scaler = self.load_scaler(scaler_path)
        if self.scaler:
            try:
                self.feature_names = self.scaler.get_feature_names_out()
            except Exception as e:
                logger.error(f"Could not get feature names from scaler: {e}")
                self.feature_names = None
        else:
            self.feature_names = None

    def load_model(self, model_path):
        """Loads the trained model from a file."""
        if not model_path.exists():
            logger.error(f"Model not found at {model_path}. ML strategy will not work.")
            return None
        logger.info(f"Loading ML model from {model_path}")
        return joblib.load(model_path)

    def load_scaler(self, scaler_path):
        """Loads the fitted scaler from a file."""
        if not scaler_path.exists():
            logger.error(f"Scaler not found at {scaler_path}. ML strategy will not work.")
            return None
        logger.info(f"Loading scaler from {scaler_path}")
        return joblib.load(scaler_path)

    def extract_features_for_prediction(self, df, orderbook, context):
        """
        Extract the same 16 features used during training.
        Must match exactly: ind_rsi, ind_macd, ind_macd_signal, ind_stoch_k, ind_stoch_d,
        ind_atr, ind_atr_percent, ind_ema_short, ind_ema_long, price,
        macd_hist, volume, volatility, spread, bid_volume, ask_volume
        """
        # Get latest values from dataframe
        latest = df.iloc[-1]

        features = {
            'ind_rsi': latest.get('rsi', 50.0),
            'ind_macd': latest.get('macd', 0.0),
            'ind_macd_signal': latest.get('macd_signal', 0.0),
            'ind_stoch_k': latest.get('stoch_k', 50.0),
            'ind_stoch_d': latest.get('stoch_d', 50.0),
            'ind_atr': latest.get('atr', 0.0),
            'ind_atr_percent': latest.get('atr', 0.0) / latest.get('close', 1.0) * 100 if latest.get('close', 1.0) > 0 else 0.0,
            'ind_ema_short': latest.get('ema_short', 0.0),
            'ind_ema_long': latest.get('ema_long', 0.0),
            'price': latest.get('close', 0.0),
            'macd_hist': latest.get('macd', 0.0) - latest.get('macd_signal', 0.0),
            'volume': latest.get('volume', 0.0),
            'volatility': context.get('volatility', 0.0),
            'spread': orderbook.get('spread', 0.0) if orderbook else 0.0,
            'bid_volume': orderbook.get('bid_volume', 0.0) if orderbook else 0.0,
            'ask_volume': orderbook.get('ask_volume', 0.0) if orderbook else 0.0,
        }

        df = pd.DataFrame([features])
        if self.feature_names is not None:
            # Reorder DataFrame to match the training column order
            return df[self.feature_names]
        return df

    def generate_signal(self, df, orderbook=None):
        """
        Generate a trading signal using the loaded ML model.
        """
        if self.model is None or self.scaler is None:
            logger.warning("Model or scaler not loaded, falling back to HOLD")
            return 'HOLD', self._empty_signal_context()

        # Calculate technical indicators
        df_with_indicators = self.calculate_indicators(df)
        if df_with_indicators is None or len(df_with_indicators) < 2:
            return 'HOLD', self._empty_signal_context()

        # Get context from parent strategy calculation (for volatility, etc.)
        # We'll calculate the rule-based context just to get supporting data
        parent_signal, parent_context = super().generate_signal(df_with_indicators, orderbook)

        try:
            # Extract features matching training format
            features_df = self.extract_features_for_prediction(
                df_with_indicators,
                orderbook,
                parent_context
            )

            # Scale features
            features_scaled_np = self.scaler.transform(features_df)
            
            # Reconstruct DataFrame with feature names to avoid sklearn warning
            features_scaled = pd.DataFrame(features_scaled_np, columns=self.feature_names)

            # Make prediction
            ml_signal = self.model.predict(features_scaled)[0]
            ml_proba = self.model.predict_proba(features_scaled)[0]

            # Get probabilities for each class
            buy_prob = ml_proba[0] if self.model.classes_[0] == 'BUY' else ml_proba[1]
            sell_prob = ml_proba[1] if self.model.classes_[1] == 'SELL' else ml_proba[0]
            confidence = max(buy_prob, sell_prob)

            # Convert probabilities to scores (0-5 scale like rule-based)
            buy_score = buy_prob * 5.0
            sell_score = sell_prob * 5.0

            # Create context similar to rule-based
            context = {
                'signal': ml_signal,
                'buy_score': buy_score,
                'sell_score': sell_score,
                'confidence': confidence,
                'buy_probability': buy_prob,
                'sell_probability': sell_prob,
                'model_type': 'ml_simple',

                # Include key indicators for logging
                'rsi': df_with_indicators.iloc[-1].get('rsi', 0),
                'macd': df_with_indicators.iloc[-1].get('macd', 0),
                'macd_signal': df_with_indicators.iloc[-1].get('macd_signal', 0),
                'stoch_k': df_with_indicators.iloc[-1].get('stoch_k', 0),
                'stoch_d': df_with_indicators.iloc[-1].get('stoch_d', 0),
                'ema_short': df_with_indicators.iloc[-1].get('ema_short', 0),
                'ema_long': df_with_indicators.iloc[-1].get('ema_long', 0),
                'atr': df_with_indicators.iloc[-1].get('atr', 0),

                # Add buy/sell reasons for API compatibility (must be list of tuples: (reason, weight))
                'buy_reasons': [('ML prediction', buy_score)] if ml_signal == 'BUY' else [],
                'sell_reasons': [('ML prediction', sell_score)] if ml_signal == 'SELL' else [],
            }

            # Apply minimum score threshold (same as rule-based)
            if ml_signal == 'BUY' and buy_score < self.config.MIN_BUY_SCORE:
                logger.info(f"ML BUY signal below threshold ({buy_score:.2f} < {self.config.MIN_BUY_SCORE}), converting to HOLD")
                return 'HOLD', context
            elif ml_signal == 'SELL' and sell_score < self.config.MIN_SELL_SCORE:
                logger.info(f"ML SELL signal below threshold ({sell_score:.2f} < {self.config.MIN_SELL_SCORE}), converting to HOLD")
                return 'HOLD', context

            logger.info(f"ML Signal: {ml_signal} (confidence: {confidence:.2%}, BUY: {buy_score:.2f}, SELL: {sell_score:.2f})")
            return ml_signal, context

        except Exception as e:
            logger.error(f"Error generating ML signal: {e}", exc_info=True)
            return 'HOLD', self._empty_signal_context()

    def _empty_signal_context(self):
        """Return empty context on error."""
        return {
            'buy_score': 0,
            'sell_score': 0,
            'confidence': 0,
            'model_type': 'ml_simple_error',
            'buy_reasons': [],
            'sell_reasons': []
        }
