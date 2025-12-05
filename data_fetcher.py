import time
import pandas as pd
from binance.client import Client
from binance.exceptions import BinanceAPIException, BinanceRequestException
from datetime import datetime
import logging
from functools import wraps

logger = logging.getLogger(__name__)

def _api_request_handler(func):
    """
    A decorator to handle Binance API requests with retries and exponential backoff.
    It catches API exceptions, handles rate limits, and retries on transient errors.
    """
    @wraps(func)
    def wrapper(self, *args, **kwargs):
        retries = 3
        backoff_factor = 0.5
        for i in range(retries):
            try:
                return func(self, *args, **kwargs)
            except (BinanceAPIException, BinanceRequestException) as e:
                logger.warning(f"API Error on call to {func.__name__}: {e}")
                
                # Handle rate limiting (HTTP 429 or 418)
                if e.status_code in [429, 418]:
                    logger.warning("Rate limit hit. Backing off...")
                    # Binance often sends a 'retry-after' header, but python-binance doesn't expose it easily.
                    # We'll use exponential backoff instead.
                    sleep_time = backoff_factor * (2 ** i)
                    logger.warning(f"Sleeping for {sleep_time:.2f} seconds.")
                    time.sleep(sleep_time)
                # Handle server-side errors (5XX)
                elif e.status_code >= 500:
                    logger.warning("Server error. Retrying...")
                    sleep_time = backoff_factor * (2 ** i)
                    time.sleep(sleep_time)
                # Non-retriable client-side errors (4XX)
                else:
                    logger.error(f"Non-retriable client error in {func.__name__}: {e.message}")
                    return None # Stop retrying for errors like 'Invalid symbol'
            except Exception as e:
                logger.error(f"An unexpected error occurred in {func.__name__}: {e}", exc_info=True)
                return None # Do not retry on unknown errors

        logger.error(f"Failed to execute {func.__name__} after {retries} retries.")
        return None
    return wrapper

class DataFetcher:
    def __init__(self, api_key, api_secret, use_testnet=False):
        # Note: The 'requests_params' is important for timeouts.
        self.client = Client(api_key, api_secret, testnet=use_testnet, requests_params={"timeout": 10})
        logger.info(f"Connected to {'Binance Testnet' if use_testnet else 'Binance Production'}")

    @_api_request_handler
    def get_current_price(self, symbol):
        """Get current price for a symbol"""
        ticker = self.client.get_symbol_ticker(symbol=symbol)
        return float(ticker['price'])

    @_api_request_handler
    def get_historical_klines(self, symbol, interval='1m', limit=100):
        """Get historical klines/candlestick data"""
        klines = self.client.get_klines(symbol=symbol, interval=interval, limit=limit)
        df = pd.DataFrame(klines, columns=[
            'timestamp', 'open', 'high', 'low', 'close', 'volume',
            'close_time', 'quote_volume', 'trades',
            'taker_buy_base', 'taker_buy_quote', 'ignore'
        ])
        df['timestamp'] = pd.to_datetime(df['timestamp'], unit='ms')
        df.set_index('timestamp', inplace=True)
        # Convert columns to numeric, coercing errors to NaN
        for col in ['open', 'high', 'low', 'close', 'volume']:
            df[col] = pd.to_numeric(df[col], errors='coerce')
        return df

    @_api_request_handler
    def get_account_balance(self, asset='USDT'):
        """Get account balance for an asset"""
        balance = self.client.get_asset_balance(asset=asset)
        return float(balance['free']) if balance else 0.0

    @_api_request_handler
    def get_orderbook_depth(self, symbol, limit=5):
        """Get order book depth"""
        depth = self.client.get_order_book(symbol=symbol, limit=limit)
        if depth and 'bids' in depth and 'asks' in depth and depth['bids'] and depth['asks']:
            return {
                'bids': [(float(price), float(qty)) for price, qty in depth['bids']],
                'asks': [(float(price), float(qty)) for price, qty in depth['asks']]
            }
        logger.warning(f"Orderbook data is incomplete for {symbol}. Fallback may be needed.")
        # Fallback for testnet or empty order books
        ticker = self.client.get_orderbook_ticker(symbol=symbol)
        if ticker and 'bidPrice' in ticker and 'askPrice' in ticker:
            return {
                'bids': [(float(ticker['bidPrice']), 0.0)],
                'asks': [(float(ticker['askPrice']), 0.0)]
            }
        return None