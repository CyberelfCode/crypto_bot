"""
ML-based Trading Strategy V2 - Profitability Prediction

This version uses a model trained to predict market outcomes (profitability)
rather than mimicking rule-based signals.

Key changes:
- Model predicts: P(future price increase > threshold)
- BUY signal generated when P(profitable) > confidence threshold
- SELL logic based on position management (not model prediction)
"""

import pandas as pd
import numpy as np
import joblib
from pathlib import Path
from strategy import TradingStrategy
import logging

logger = logging.getLogger(__name__)


class MLTradingStrategyV2(TradingStrategy):
    """
    A trading strategy that uses ML to predict market profitability.

    The model predicts whether entering a position NOW will be profitable
    in the next N periods (e.g., 1 hour).
    """

    def __init__(self, config, model_path: Path, preprocessor_path: Path):
        super().__init__(config)
        self.model = self.load_model(model_path)
        self.preprocessor = self.load_preprocessor(preprocessor_path)

        # Confidence threshold for trading
        # Only trade when P(profitable) > this threshold
        self.profit_confidence_threshold = getattr(config, 'ML_PROFIT_CONFIDENCE_THRESHOLD', 0.6)

        logger.info(f"ML Strategy V2 initialized with profit confidence threshold: {self.profit_confidence_threshold}")

    def load_model(self, model_path: Path):
        """Loads the trained model from a file."""
        if not model_path.exists():
            logger.error(f"Model not found at {model_path}. ML strategy will not work.")
            return None
        logger.info(f"Loading ML model from {model_path}")
        return joblib.load(model_path)

    def load_preprocessor(self, preprocessor_path: Path):
        """Loads the fitted preprocessor from a file."""
        if not preprocessor_path.exists():
            logger.error(f"Preprocessor not found at {preprocessor_path}. ML strategy will not work.")
            return None
        logger.info(f"Loading preprocessor from {preprocessor_path}")
        return joblib.load(preprocessor_path)

    def generate_signal(self, df, orderbook=None):
        """
        Generate a trading signal using the loaded ML model.

        The model predicts: "Will entering a position now be profitable?"
        - If P(profitable) > threshold: BUY
        - Otherwise: HOLD
        """
        if self.model is None or self.preprocessor is None:
            return 'HOLD', self._empty_signal_context()

        # Calculate technical indicators
        df_with_indicators = self.calculate_indicators(df)
        if df_with_indicators is None or len(df_with_indicators) < 2:
            return 'HOLD', self._empty_signal_context()

        # Get the feature names the preprocessor was trained on
        training_cols = self.preprocessor.feature_names_in_

        # Create a feature vector from the latest market data
        live_features_df = pd.DataFrame(np.nan, index=[0], columns=training_cols)

        latest_data = df_with_indicators.iloc[-1]

        # Map calculated indicators to feature names
        # Note: The V2 preprocessor expects features WITHOUT buy_score/sell_score
        for col in latest_data.index:
            if col == 'timestamp':
                continue

            # Map indicator names to feature names expected by the model
            # The preprocessor was trained on features like 'ind_rsi', 'ind_macd', etc.
            feature_col = col if col in training_cols else f'ind_{col}'

            if feature_col in live_features_df.columns:
                try:
                    value = pd.to_numeric(latest_data[col])
                    live_features_df.loc[0, feature_col] = value
                except (ValueError, TypeError):
                    pass

        # Add context features from orderbook if available
        if orderbook:
            if 'mid_price' in orderbook and 'context_orderbook_mid_price' in live_features_df.columns:
                live_features_df.loc[0, 'context_orderbook_mid_price'] = orderbook['mid_price']
            if 'spread_percent' in orderbook and 'context_orderbook_spread_percent' in live_features_df.columns:
                live_features_df.loc[0, 'context_orderbook_spread_percent'] = orderbook['spread_percent']
            if 'imbalance' in orderbook and 'context_orderbook_imbalance' in live_features_df.columns:
                live_features_df.loc[0, 'context_orderbook_imbalance'] = orderbook['imbalance']

        # Preprocess features
        try:
            preprocessed_features = self.preprocessor.transform(live_features_df)
        except Exception as e:
            logger.error(f"Error during preprocessing: {e}")
            return 'HOLD', self._empty_signal_context()

        # Predict profitability
        try:
            if hasattr(self.model, 'predict_proba'):
                # Get probability of being profitable (class 1)
                probabilities = self.model.predict_proba(preprocessed_features)[0]
                classes = self.model.classes_

                # Find probability of profitable class
                if 1 in classes:
                    profit_prob_idx = list(classes).index(1)
                    profit_probability = probabilities[profit_prob_idx]
                else:
                    logger.error("Model does not have class '1' (profitable). Check training.")
                    return 'HOLD', self._empty_signal_context()

                logger.info(f"ML V2 prediction - P(profitable): {profit_probability:.1%}")
            else:
                logger.error("Model doesn't support predict_proba")
                return 'HOLD', self._empty_signal_context()

        except Exception as e:
            logger.error(f"Error during model prediction: {e}")
            return 'HOLD', self._empty_signal_context()

        # Build context
        context = self._empty_signal_context()
        context['profit_probability'] = float(profit_probability)
        context['confidence_threshold'] = float(self.profit_confidence_threshold)

        # Populate ATR data from the latest row
        latest = df_with_indicators.iloc[-1]
        context['atr'] = float(latest.get('atr', 0)) if pd.notna(latest.get('atr')) else None
        context['atr_percent'] = float(latest.get('atr_percent', 0)) if pd.notna(latest.get('atr_percent')) else None

        # Populate orderbook data if available
        if orderbook:
            context['orderbook'] = orderbook
            context['orderbook_imbalance'] = orderbook.get('imbalance')

        # Generate signal based on profit probability
        if profit_probability >= self.profit_confidence_threshold:
            # Model is confident this will be profitable
            signal = 'BUY'
            # Convert probability to a score (0-10 scale) for compatibility
            buy_score = profit_probability * 10.0
            context['buy_score'] = buy_score
            context['sell_score'] = 0.0
            context['reason'] = f"ML V2: High profit probability ({profit_probability:.1%} >= {self.profit_confidence_threshold:.1%})"
            logger.info(f"✓ BUY signal - P(profitable): {profit_probability:.1%} (score: {buy_score:.2f})")
        else:
            # Not confident enough
            signal = 'HOLD'
            # Still populate scores for logging
            context['buy_score'] = profit_probability * 10.0
            context['sell_score'] = 0.0
            context['reason'] = f"ML V2: Profit probability too low ({profit_probability:.1%} < {self.profit_confidence_threshold:.1%})"
            logger.info(f"○ HOLD - P(profitable): {profit_probability:.1%} below threshold")

        return signal, context

    def _empty_signal_context(self):
        """Return an empty signal context dictionary."""
        return {
            'buy_score': 0.0,
            'sell_score': 0.0,
            'selected_signal': 'HOLD',
            'reason': '',
            'volatility_ok': True,
            'atr': None,
            'atr_percent': None,
            'orderbook': None
        }
