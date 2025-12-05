import os
from dotenv import load_dotenv
from typing import Dict, Any

load_dotenv()

# Centralized profile definitions
_PROFILES: Dict[str, Dict[str, Any]] = {
    "STANDARD": {
        "TRADE_AMOUNT_PERCENT": 10.0,
        "CHECK_INTERVAL": 5,
        "MIN_BUY_SCORE": 2.0,
        "MIN_SELL_SCORE": 2.0,
        "RSI_PERIOD": 14,
        "RSI_OVERBOUGHT": 70,
        "RSI_OVERSOLD": 30,
        "EMA_SHORT": 9,
        "EMA_LONG": 21,
        "STOP_LOSS_PERCENT": 1.5,
        "TAKE_PROFIT_PERCENT": 3.5,
        "ATR_PERIOD": 14,
        "ATR_MULTIPLIER_TP": 2.5,
        "EMA_TREND_THRESHOLD": 0.05,
        "MAX_CONCURRENT_POSITIONS": 2,
        "PRICE_SANITY_MAX_DEVIATION_PERCENT": 0.8,
        "ALLOW_HIGH_VOLATILITY": False,
    },
    "FAST": {
        "TRADE_AMOUNT_PERCENT": 7.5,
        "CHECK_INTERVAL": 3,
        "MIN_BUY_SCORE": 1.0,
        "MIN_SELL_SCORE": 1.0,
        "RSI_PERIOD": 7,
        "RSI_OVERBOUGHT": 75,
        "RSI_OVERSOLD": 25,
        "EMA_SHORT": 5,
        "EMA_LONG": 9,
        "STOP_LOSS_PERCENT": 2.0,      # Changed from 0.2 to 2.0 - more reasonable for crypto
        "TAKE_PROFIT_PERCENT": 8.0,    # Changed from 0.2 to 8.0 - let winners run
        "ATR_PERIOD": 7,
        "ATR_MULTIPLIER_TP": 1.0,
        "EMA_TREND_THRESHOLD": 0.0,
        "MAX_CONCURRENT_POSITIONS": 3,
        "PRICE_SANITY_MAX_DEVIATION_PERCENT": 0.5,
        "ALLOW_HIGH_VOLATILITY": True,
    },
}

class Config:
    def __init__(self):
        # --- Core Settings ---
        self.BINANCE_API_KEY: str = os.getenv('BINANCE_API_KEY', '')
        self.BINANCE_API_SECRET: str = os.getenv('BINANCE_API_SECRET', '')
        self.USE_TESTNET: bool = self._to_bool(os.getenv('USE_TESTNET', 'True'))
        self.SYMBOL: str = os.getenv('SYMBOL', 'ETHUSDT')
        self.STRATEGY_TYPE: str = os.getenv('STRATEGY_TYPE', 'rule_based').lower()
        self.INITIAL_BALANCE: float = float(os.getenv('INITIAL_BALANCE', 10000.0))
        self.PROFIT_GOAL: float = float(os.getenv('PROFIT_GOAL', 0.0))  # 0 = run indefinitely
        self.GOAL_MODE: str = os.getenv('GOAL_MODE', 'amount').lower()  # 'amount' or 'percent'

        # --- Profile Selection ---
        default_profile = "FAST"
        self.VOLATILITY_PROFILE: str = os.getenv('VOLATILITY_PROFILE', default_profile).upper()
        if self.VOLATILITY_PROFILE not in _PROFILES:
            raise ValueError(f"Invalid VOLATILITY_PROFILE: '{self.VOLATILITY_PROFILE}'. Must be one of {list(_PROFILES.keys())}")
        
        profile = _PROFILES[self.VOLATILITY_PROFILE]

        # --- Profile-dependent & Overridable Settings ---
        self.TRADE_AMOUNT_PERCENT: float = self._get_env('TRADE_AMOUNT_PERCENT', profile, float)
        self.CHECK_INTERVAL: int = self._get_env('CHECK_INTERVAL', profile, int)
        self.MIN_BUY_SCORE: float = self._get_env('MIN_BUY_SCORE', profile, float)
        self.MIN_SELL_SCORE: float = self._get_env('MIN_SELL_SCORE', profile, float)
        self.RSI_PERIOD: int = self._get_env('RSI_PERIOD', profile, int)
        self.RSI_OVERBOUGHT: float = self._get_env('RSI_OVERBOUGHT', profile, float)
        self.RSI_OVERSOLD: float = self._get_env('RSI_OVERSOLD', profile, float)
        self.EMA_SHORT: int = self._get_env('EMA_SHORT', profile, int)
        self.EMA_LONG: int = self._get_env('EMA_LONG', profile, int)
        self.STOP_LOSS_PERCENT: float = self._get_env('STOP_LOSS_PERCENT', profile, float)
        self.TAKE_PROFIT_PERCENT: float = self._get_env('TAKE_PROFIT_PERCENT', profile, float)
        self.ATR_PERIOD: int = self._get_env('ATR_PERIOD', profile, int)
        self.ATR_MULTIPLIER_TP: float = self._get_env('ATR_MULTIPLIER_TP', profile, float)
        self.EMA_TREND_THRESHOLD: float = self._get_env('EMA_TREND_THRESHOLD', profile, float)
        self.MAX_CONCURRENT_POSITIONS: int = self._get_env('MAX_CONCURRENT_POSITIONS', profile, int)
        self.PRICE_SANITY_MAX_DEVIATION_PERCENT: float = self._get_env('PRICE_SANITY_MAX_DEVIATION_PERCENT', profile, float)
        self.ALLOW_HIGH_VOLATILITY: bool = self._get_env('ALLOW_HIGH_VOLATILITY', profile, self._to_bool)
        
        # --- Global Technical & Risk Settings (Not profile-dependent but can be overridden) ---
        self.MACD_FAST: int = int(os.getenv('MACD_FAST', 12))
        self.MACD_SLOW: int = int(os.getenv('MACD_SLOW', 26))
        self.MACD_SIGNAL: int = int(os.getenv('MACD_SIGNAL', 9))
        self.STOCH_K_PERIOD: int = int(os.getenv('STOCH_K_PERIOD', 5))
        self.STOCH_D_PERIOD: int = int(os.getenv('STOCH_D_PERIOD', 3))
        self.STOCH_SMOOTHING: int = int(os.getenv('STOCH_SMOOTHING', 3))
        self.STOCH_OVERBOUGHT: float = float(os.getenv('STOCH_OVERBOUGHT', 80))
        self.STOCH_OVERSOLD: float = float(os.getenv('STOCH_OVERSOLD', 20))
        self.MAX_POSITION_SIZE_PERCENT: float = float(os.getenv('MAX_POSITION_SIZE_PERCENT', 50.0))
        self.ATR_MULTIPLIER_SL: float = float(os.getenv('ATR_MULTIPLIER_SL', 1.5))
        self.MIN_ATR_PERCENT: float = float(os.getenv('MIN_ATR_PERCENT', 0.0))
        self.ENABLE_VOLATILITY_FILTER: bool = self._to_bool(os.getenv('ENABLE_VOLATILITY_FILTER', 'True'))
        self.ORDERBOOK_SPREAD_WARN: float = float(os.getenv('ORDERBOOK_SPREAD_WARN', 0.15))
        self.ORDERBOOK_IMBALANCE_WEIGHT: float = float(os.getenv('ORDERBOOK_IMBALANCE_WEIGHT', 0.3))
        self.ORDERBOOK_IMBALANCE_THRESHOLD: float = float(os.getenv('ORDERBOOK_IMBALANCE_THRESHOLD', 0.2))
        self.RSI_FORCE_TREND_OVERSOLD: float = float(os.getenv('RSI_FORCE_TREND_OVERSOLD', 30))
        self.RSI_FORCE_TREND_OVERBOUGHT: float = float(os.getenv('RSI_FORCE_TREND_OVERBOUGHT', 70))
        self.MAX_ATR_PERCENT: float = float(os.getenv('MAX_ATR_PERCENT', 2.5))
        self.MAX_POSITION_RISK_PERCENT: float = float(os.getenv('MAX_POSITION_RISK_PERCENT', 2.0))
        self.ENABLE_TRAILING_STOP: bool = self._to_bool(os.getenv('ENABLE_TRAILING_STOP', 'True'))
        self.TRAILING_ACTIVATION_PERCENT: float = float(os.getenv('TRAILING_ACTIVATION_PERCENT', 0.05))
        self.TRAILING_DISTANCE_PERCENT: float = float(os.getenv('TRAILING_DISTANCE_PERCENT', 0.1))

        # --- Production Safety Settings ---
        self.MAX_CONSECUTIVE_LOSSES: int = int(os.getenv('MAX_CONSECUTIVE_LOSSES', 5))
        self.DAILY_LOSS_LIMIT_PERCENT: float = float(os.getenv('DAILY_LOSS_LIMIT_PERCENT', 10.0))
        self.MAX_DRAWDOWN_PERCENT: float = float(os.getenv('MAX_DRAWDOWN_PERCENT', 20.0))
        self.MAX_TRADES_PER_DAY: int = int(os.getenv('MAX_TRADES_PER_DAY', 999999))  # Effectively unlimited by default

        # --- Auto-Optimization Settings ---
        self.ANALYSIS_INTERVAL: int = int(os.getenv('ANALYSIS_INTERVAL', 25))  # Iterations between analysis/optimization runs

        # --- News/Sentiment Settings ---
        self.NEWSAPI_KEY: str = os.getenv('NEWSAPI_KEY', '').strip()
        self.NEWSAPI_ENABLED: bool = self._to_bool(os.getenv('NEWSAPI_ENABLED', 'False')) and bool(self.NEWSAPI_KEY)
        self.NEWSAPI_QUERY: str = os.getenv('NEWSAPI_QUERY', 'bitcoin OR crypto').strip()
        self.NEWSAPI_LANGUAGE: str = os.getenv('NEWSAPI_LANGUAGE', 'en').strip()
        self.NEWSAPI_REFRESH_MINUTES: int = int(os.getenv('NEWSAPI_REFRESH_MINUTES', 10))
        self.NEWSAPI_MAX_ARTICLES: int = int(os.getenv('NEWSAPI_MAX_ARTICLES', 20))
        self.NEWSAPI_NEGATIVE_THRESHOLD: float = float(os.getenv('NEWSAPI_NEGATIVE_THRESHOLD', -0.2))
        self.NEWSAPI_POSITIVE_THRESHOLD: float = float(os.getenv('NEWSAPI_POSITIVE_THRESHOLD', 0.2))
        self.NEWSAPI_BLOCK_BUYS: bool = self._to_bool(os.getenv('NEWSAPI_BLOCK_BUYS', 'True'))

    def _get_env(self, key: str, profile: Dict[str, Any], type_converter):
        """Helper to get config from env, falling back to profile, with type conversion."""
        return type_converter(os.getenv(key, profile[key]))

    def _to_bool(self, value: Any) -> bool:
        """Helper to convert string to boolean."""
        return str(value).lower() in ('true', '1', 't')
