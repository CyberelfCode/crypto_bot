"""
Flask API server for BiBoBot UI
Exposes bot data via REST API endpoints
"""
import json
import os
import glob
import logging
from datetime import datetime
from flask import Flask, jsonify, send_from_directory, request
from flask_cors import CORS
from typing import Optional, Dict, Any
import threading
import time
import pandas as pd

logger = logging.getLogger(__name__)

app = Flask(__name__, static_folder='ui', static_url_path='')
CORS(app)

# Setup logging for API server
logging.basicConfig(level=logging.WARNING)
api_logger = logging.getLogger(__name__)

# Global bot instance (will be set by main)
bot_instance: Optional[Any] = None

def set_bot_instance(bot):
    """Set the bot instance for API access"""
    global bot_instance
    bot_instance = bot

@app.route('/')
def index():
    """Serve the main UI"""
    return send_from_directory('ui', 'index.html')

@app.route('/api/status')
def get_status():
    """Get bot status and basic info"""
    # Always get strategy_type first, regardless of bot_instance state
    import os
    from dotenv import load_dotenv
    load_dotenv()
    env_strategy_type = os.getenv('STRATEGY_TYPE', 'rule_based').lower().strip()
    
    if bot_instance is None:
        return jsonify({
            'running': False,
            'error': 'Bot instance not available',
            'strategy_type': env_strategy_type
        }), 503
    
    try:
        current_price = bot_instance.data_fetcher.get_current_price(bot_instance.config.SYMBOL)
        portfolio_value = bot_instance.paper_trader.get_portfolio_value(current_price) if current_price else 0
        pnl = portfolio_value - bot_instance.config.INITIAL_BALANCE if current_price else 0
        
        # Get asset symbols
        base_asset = getattr(bot_instance, 'base_asset', 'BTC')
        quote_asset = getattr(bot_instance, 'quote_asset', 'USDT')
        
        open_positions = bot_instance.paper_trader.positions
        # Ensure strategy_type is always a valid value - try multiple sources
        strategy_type = None
        try:
            strategy_type = getattr(bot_instance.config, 'STRATEGY_TYPE', None)
            if strategy_type:
                strategy_type = str(strategy_type).lower().strip()
        except:
            pass
        
        # Fallback to environment variable if config doesn't have it
        if not strategy_type or strategy_type == 'none':
            strategy_type = env_strategy_type
        
        # Final fallback
        if not strategy_type:
            strategy_type = 'rule_based'
        
        # Debug: print to stdout to ensure it's being set (will show in server logs)
        print(f"[API DEBUG] strategy_type value: {strategy_type}, type: {type(strategy_type)}")
        
        # Get goal information
        goal_info = {}
        if hasattr(bot_instance, 'goal_tracker') and bot_instance.goal_tracker:
            goal_progress = bot_instance.goal_tracker.check_goal_progress(portfolio_value)
            goal_info = {
                'goal_enabled': goal_progress.get('goal_enabled', False),
                'goal_reached': goal_progress.get('goal_reached', False),
                'target_profit': goal_progress.get('target_profit', 0),
                'target_balance': goal_progress.get('target_balance', 0),
                'current_profit': goal_progress.get('current_profit', 0),
                'progress_percent': goal_progress.get('progress_percent', 0),
                'remaining_profit': goal_progress.get('remaining_profit', 0),
                'goal_mode': bot_instance.goal_tracker.goal_mode,
                'goal_value': bot_instance.goal_tracker.profit_goal,
                'initial_balance': bot_instance.goal_tracker.initial_balance
            }
            
            # Calculate estimated time to reach goal
            if goal_info['goal_enabled'] and not goal_info['goal_reached'] and bot_instance.iteration > 0:
                # Calculate profit per iteration
                profit_per_iteration = goal_info['current_profit'] / bot_instance.iteration if bot_instance.iteration > 0 else 0
                
                if profit_per_iteration > 0:
                    remaining_iterations = goal_info['remaining_profit'] / profit_per_iteration
                    # Estimate time based on CHECK_INTERVAL
                    check_interval = bot_instance.config.CHECK_INTERVAL
                    estimated_seconds = remaining_iterations * check_interval
                    
                    # Format time estimate
                    if estimated_seconds < 60:
                        estimated_time = f"{int(estimated_seconds)}s"
                    elif estimated_seconds < 3600:
                        estimated_time = f"{int(estimated_seconds / 60)}m"
                    elif estimated_seconds < 86400:
                        estimated_time = f"{int(estimated_seconds / 3600)}h {int((estimated_seconds % 3600) / 60)}m"
                    else:
                        days = int(estimated_seconds / 86400)
                        hours = int((estimated_seconds % 86400) / 3600)
                        estimated_time = f"{days}d {hours}h"
                    
                    goal_info['estimated_time_to_goal'] = estimated_time
                    goal_info['estimated_iterations_to_goal'] = int(remaining_iterations)
                else:
                    goal_info['estimated_time_to_goal'] = "Calculating..."
                    goal_info['estimated_iterations_to_goal'] = None
            else:
                goal_info['estimated_time_to_goal'] = None
                goal_info['estimated_iterations_to_goal'] = None
        
        response_data = {
            'running': bot_instance.running,
            'iteration': bot_instance.iteration,
            'symbol': bot_instance.config.SYMBOL,
            'base_asset': base_asset,
            'quote_asset': quote_asset,
            'current_price': current_price,
            'initial_balance': bot_instance.config.INITIAL_BALANCE,
            'portfolio_value': portfolio_value,
            'pnl': pnl,
            'pnl_percent': (pnl / bot_instance.config.INITIAL_BALANCE * 100) if bot_instance.config.INITIAL_BALANCE > 0 else 0,
            'usdt_balance': bot_instance.paper_trader.usdt_balance,
            'btc_balance': bot_instance.paper_trader.btc_balance,
            'has_position': bool(open_positions),
            'open_positions': len(open_positions),
            'testnet': bot_instance.config.USE_TESTNET,
            'strategy_type': strategy_type,
            'goal': goal_info
        }
        
        if hasattr(bot_instance, 'news_monitor') and bot_instance.news_monitor:
            response_data['news'] = bot_instance.news_monitor.get_latest_sentiment()
        else:
            response_data['news'] = {'enabled': False}
        
        print(f"[API DEBUG] Response data keys: {list(response_data.keys())}")
        print(f"[API DEBUG] strategy_type in response: {'strategy_type' in response_data}")
        print(f"[API DEBUG] strategy_type value in dict: {response_data.get('strategy_type', 'MISSING')}")
        
        # Ensure strategy_type is definitely in the response
        if 'strategy_type' not in response_data:
            print("[API ERROR] strategy_type missing from response_data! Adding it now...")
            response_data['strategy_type'] = strategy_type
        
        try:
            response = jsonify(response_data)
            print(f"[API DEBUG] jsonify successful, response type: {type(response)}")
            return response
        except Exception as jsonify_error:
            print(f"[API ERROR] jsonify failed: {jsonify_error}")
            # Fallback: return with strategy_type explicitly
            response_data['strategy_type'] = strategy_type
            return jsonify(response_data)
    except Exception as e:
        # Try to get strategy_type even on error
        try:
            strategy_type_fallback = getattr(bot_instance.config, 'STRATEGY_TYPE', 'rule_based') if bot_instance else 'rule_based'
            if isinstance(strategy_type_fallback, str):
                strategy_type_fallback = strategy_type_fallback.lower().strip()
        except:
            strategy_type_fallback = 'rule_based'
        return jsonify({
            'error': str(e),
            'strategy_type': strategy_type_fallback
        }), 500

@app.route('/api/position')
def get_position():
    """Get current position details"""
    if bot_instance is None:
        return jsonify({'error': 'Bot instance not available'}), 503
    
    try:
        current_price = bot_instance.data_fetcher.get_current_price(bot_instance.config.SYMBOL)
        positions = bot_instance.paper_trader.positions
        if not positions:
            return jsonify({'has_position': False})

        combined = bot_instance.paper_trader.get_combined_position()
        entry_price = combined['entry_price'] if combined else 0
        amount = combined['amount'] if combined else 0
        entry_time = combined['entry_time'] if combined else None
        meta = combined.get('meta', {}) if combined else {}

        unrealized_pnl = (current_price - entry_price) * amount if current_price else 0
        unrealized_pnl_percent = ((current_price - entry_price) / entry_price * 100) if current_price and entry_price > 0 else 0

        per_position = []
        for pos in positions:
            pos_entry = pos['entry_price']
            pos_unrealized = (current_price - pos_entry) * pos['amount'] if current_price else 0
            pos_unrealized_pct = ((current_price - pos_entry) / pos_entry * 100) if current_price and pos_entry > 0 else 0
            per_position.append({
                'id': pos['id'],
                'entry_price': pos_entry,
                'amount': pos['amount'],
                'entry_time': pos['entry_time'].isoformat() if hasattr(pos['entry_time'], 'isoformat') else str(pos['entry_time']),
                'stop_loss': pos.get('meta', {}).get('stop_loss'),
                'take_profit': pos.get('meta', {}).get('take_profit'),
                'trailing_enabled': pos.get('meta', {}).get('trailing_enabled', False),
                'highest_price': pos.get('meta', {}).get('highest_price', pos_entry),
                'unrealized_pnl': pos_unrealized,
                'unrealized_pnl_percent': pos_unrealized_pct
            })

        return jsonify({
            'has_position': True,
            'entry_price': entry_price,
            'amount': amount,
            'entry_time': entry_time.isoformat() if hasattr(entry_time, 'isoformat') else str(entry_time),
            'current_price': current_price,
            'unrealized_pnl': unrealized_pnl,
            'unrealized_pnl_percent': unrealized_pnl_percent,
            'stop_loss': meta.get('stop_loss'),
            'take_profit': meta.get('take_profit'),
            'trailing_enabled': meta.get('trailing_enabled', False),
            'highest_price': meta.get('highest_price', entry_price),
            'positions': per_position
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/indicators')
def get_indicators():
    """Get current technical indicators"""
    if bot_instance is None:
        return jsonify({'error': 'Bot instance not available'}), 503
    
    try:
        # Fetch enough data for ml_production strategy (needs 205 rows)
        limit = 250 if bot_instance.config.STRATEGY_TYPE == 'ml_production' else 100
        df = bot_instance.data_fetcher.get_historical_klines(
            bot_instance.config.SYMBOL,
            interval='1m',
            limit=limit
        )
        if df is None or len(df) == 0:
            return jsonify({'error': 'Failed to fetch data'}), 500

        # Keep a pristine copy of OHLC data so indicator calculations can't mutate it
        price_columns = ['open', 'high', 'low', 'close', 'volume']
        price_source_df = df[price_columns].copy()
        
        try:
            # Check if calculate_indicators method exists
            if not hasattr(bot_instance.strategy, 'calculate_indicators'):
                print(f"[API WARNING] Strategy {type(bot_instance.strategy).__name__} does not have calculate_indicators method")
                # Try to use extract_features if available (for ml_production)
                if hasattr(bot_instance.strategy, 'extract_features'):
                    df_with_indicators = bot_instance.strategy.extract_features(df)
                    # Map indicator names
                    if 'ind_rsi' in df_with_indicators.columns:
                        df_with_indicators['rsi'] = df_with_indicators['ind_rsi']
                    if 'ind_macd' in df_with_indicators.columns:
                        df_with_indicators['macd'] = df_with_indicators['ind_macd']
                    if 'ind_macd_signal' in df_with_indicators.columns:
                        df_with_indicators['macd_signal'] = df_with_indicators['ind_macd_signal']
                    if 'ind_ema_short' in df_with_indicators.columns:
                        df_with_indicators['ema_short'] = df_with_indicators['ind_ema_short']
                    if 'ind_ema_long' in df_with_indicators.columns:
                        df_with_indicators['ema_long'] = df_with_indicators['ind_ema_long']
                    if 'ind_atr' in df_with_indicators.columns:
                        df_with_indicators['atr'] = df_with_indicators['ind_atr']
                    if 'ind_atr_percent' in df_with_indicators.columns:
                        df_with_indicators['atr_percent'] = df_with_indicators['ind_atr_percent']
                else:
                    return jsonify({'error': 'Strategy does not support indicator calculation. Please restart the bot.'}), 500
            else:
                df_with_indicators = bot_instance.strategy.calculate_indicators(df)
        except Exception as calc_error:
            import traceback
            print(f"[API ERROR] Error calculating indicators: {calc_error}")
            print(f"[API ERROR] Traceback: {traceback.format_exc()}")
            return jsonify({'error': f'Failed to calculate indicators: {str(calc_error)}'}), 500
        
        if df_with_indicators is None or len(df_with_indicators) < 1:
            return jsonify({'error': 'Failed to calculate indicators - returned None or empty'}), 500
        
        current = df_with_indicators.iloc[-1]
        current_price = bot_instance.data_fetcher.get_current_price(bot_instance.config.SYMBOL)
        
        # Generate signal - handle ml_production differently
        try:
            if bot_instance.config.STRATEGY_TYPE == 'ml_production':
                # Call get_signal with fresh data - this will update last_diagnostics
                signal = bot_instance.strategy.get_signal(df)
                signal_context = bot_instance.strategy.get_trade_params()
                # Get ML diagnostics immediately after calling get_signal
                ml_diagnostics = bot_instance.strategy.get_diagnostics() if hasattr(bot_instance.strategy, 'get_diagnostics') else None
                if ml_diagnostics:
                    signal_context['ml_diagnostics'] = ml_diagnostics
                    # Debug: log that diagnostics are being included
                    print(f"[API DEBUG] ML Diagnostics included: Status={ml_diagnostics.get('status')}, Conf={ml_diagnostics.get('confidence_percent', 0):.2f}%")
            else:
                signal, signal_context = bot_instance.strategy.generate_signal(df_with_indicators)
        except Exception as signal_error:
            import traceback
            print(f"[API ERROR] Error generating signal: {signal_error}")
            print(f"[API ERROR] Traceback: {traceback.format_exc()}")
            signal = 'HOLD'
            signal_context = {}
        
        # Get orderbook data
        orderbook_snapshot = None
        orderbook_error_msg = None
        try:
            order_book = bot_instance.data_fetcher.get_orderbook_depth(bot_instance.config.SYMBOL, limit=5)
            if order_book is None:
                orderbook_error_msg = f"Orderbook fetch returned None for {bot_instance.config.SYMBOL}"
                api_logger.warning(orderbook_error_msg)
            else:
                bids_list = order_book.get('bids', [])
                asks_list = order_book.get('asks', [])
                # Check if we have valid bids and asks
                if not bids_list or len(bids_list) == 0 or not asks_list or len(asks_list) == 0:
                    orderbook_error_msg = f"Orderbook has empty bids/asks: bids={len(bids_list)} items, asks={len(asks_list)} items"
                    api_logger.warning(orderbook_error_msg)
                else:
                    # Use bot's method if available, otherwise build directly
                    if hasattr(bot_instance, '_build_orderbook_snapshot'):
                        orderbook_snapshot = bot_instance._build_orderbook_snapshot(order_book, current_price)
                    else:
                        # Fallback: build orderbook snapshot directly in API
                        best_bid = bids_list[0][0] if bids_list else None
                        best_ask = asks_list[0][0] if asks_list else None
                        spread = None
                        spread_pct = None
                        if best_bid and best_ask:
                            spread = best_ask - best_bid
                            spread_pct = (spread / best_ask) * 100 if best_ask > 0 else None
                        orderbook_snapshot = {
                            'best_bid': best_bid,
                            'best_ask': best_ask,
                            'spread': spread,
                            'spread_percent': spread_pct,
                            'mid_price': (best_bid + best_ask) / 2 if best_bid and best_ask else current_price
                        }
                    if orderbook_snapshot is None:
                        api_logger.debug("_build_orderbook_snapshot returned None")
        except Exception as e:
            import traceback
            orderbook_error_msg = f"Exception fetching orderbook: {str(e)}"
            api_logger.warning(f"Failed to fetch orderbook data: {e}")
            api_logger.debug(traceback.format_exc())
            orderbook_snapshot = None
        
        indicators = {
            'price': current_price,
            'rsi': float(current.get('rsi', 0)) if hasattr(current, 'rsi') and pd.notna(current.get('rsi')) else None,
            'macd': float(current.get('macd', 0)) if hasattr(current, 'macd') and pd.notna(current.get('macd')) else None,
            'macd_signal': float(current.get('macd_signal', 0)) if hasattr(current, 'macd_signal') and pd.notna(current.get('macd_signal')) else None,
            'macd_diff': float(current.get('macd_diff', 0)) if hasattr(current, 'macd_diff') and pd.notna(current.get('macd_diff')) else None,
            'ema_short': float(current.get('ema_short', 0)) if hasattr(current, 'ema_short') and pd.notna(current.get('ema_short')) else None,
            'ema_long': float(current.get('ema_long', 0)) if hasattr(current, 'ema_long') and pd.notna(current.get('ema_long')) else None,
            'atr': float(current.get('atr', 0)) if hasattr(current, 'atr') and pd.notna(current.get('atr')) else None,
            'atr_percent': float(current.get('atr_percent', 0)) if hasattr(current, 'atr_percent') and pd.notna(current.get('atr_percent')) else None,
            'signal': signal,
            'buy_score': signal_context.get('buy_score', 0),
            'sell_score': signal_context.get('sell_score', 0),
            'buy_reasons': signal_context.get('buy_reasons', []),
            'sell_reasons': signal_context.get('sell_reasons', []),
            'volatility_ok': signal_context.get('volatility_ok', True),
            'volatility_reason': signal_context.get('volatility_reason', ''),
            'trend_gap_pct': signal_context.get('trend_gap_pct'),
            'trend_filter': signal_context.get('trend_filter', ''),
            'ml_diagnostics': signal_context.get('ml_diagnostics'),  # ML Brain Diagnostics for ml_production
            'orderbook': orderbook_snapshot,  # Will be None if fetch failed
            'spread_warning': orderbook_snapshot and orderbook_snapshot.get('spread_percent') and orderbook_snapshot['spread_percent'] > bot_instance.config.ORDERBOOK_SPREAD_WARN,
            'orderbook_error': orderbook_snapshot is None,  # Flag to indicate if orderbook failed
            'orderbook_error_msg': orderbook_error_msg  # Error message if fetch failed
        }
        
        return jsonify(indicators)
    except Exception as e:
        import traceback
        return jsonify({'error': str(e), 'traceback': traceback.format_exc()}), 500

@app.route('/api/trades')
def get_trades():
    """Get trade history with position information and potential profit"""
    if bot_instance is None:
        return jsonify({'error': 'Bot instance not available'}), 503
    
    try:
        current_price = bot_instance.data_fetcher.get_current_price(bot_instance.config.SYMBOL)
        
        # Build a map of trade indices to positions
        # For each BUY trade, find the best matching position
        # This ensures all positions can potentially be matched
        position_to_trade_idx = {}
        
        # Track which positions have been matched to avoid duplicates in initial pass
        matched_position_ids = set()
        
        # First pass: match positions to trades with strict criteria
        for pos_idx, pos in enumerate(bot_instance.paper_trader.positions):
            if pos['id'] in matched_position_ids:
                continue
                
            best_match_idx = None
            best_match_score = float('inf')
            
            for trade_idx, trade in enumerate(bot_instance.paper_trader.trades):
                if trade['type'] == 'BUY':
                    time_diff = abs((trade['timestamp'] - pos['entry_time']).total_seconds())
                    price_diff = abs(trade['price'] - pos['entry_price'])
                    
                    # Strict matching: 30 seconds, 1% price tolerance
                    if time_diff < 30 and price_diff < (pos['entry_price'] * 0.01):
                        match_score = time_diff + (price_diff * 100)
                        if match_score < best_match_score:
                            best_match_score = match_score
                            best_match_idx = trade_idx
            
            if best_match_idx is not None:
                if best_match_idx not in position_to_trade_idx:
                    position_to_trade_idx[best_match_idx] = []
                position_to_trade_idx[best_match_idx].append(pos)
                matched_position_ids.add(pos['id'])
        
        # Post-process: ensure every open position gets matched to at least one BUY trade
        # Find unmatched positions and match them to the best available BUY trade
        all_matched_pos_ids = set()
        for trade_idx in position_to_trade_idx:
            for p in position_to_trade_idx[trade_idx]:
                all_matched_pos_ids.add(p['id'])
        
        unmatched_positions = [p for p in bot_instance.paper_trader.positions if p['id'] not in all_matched_pos_ids]
        
        # Debug: log unmatched positions
        if unmatched_positions:
            api_logger.debug(f"Found {len(unmatched_positions)} unmatched positions: {[p['id'] for p in unmatched_positions]}")
        
        for pos in unmatched_positions:
            best_match_idx = None
            best_match_score = float('inf')
            
            for trade_idx, trade in enumerate(bot_instance.paper_trader.trades):
                if trade['type'] == 'BUY':
                    time_diff = abs((trade['timestamp'] - pos['entry_time']).total_seconds())
                    price_diff = abs(trade['price'] - pos['entry_price'])
                    
                    # Very lenient matching for unmatched positions: 10 min, 10% tolerance
                    if time_diff < 600 and price_diff < (pos['entry_price'] * 0.10):
                        match_score = time_diff + (price_diff * 100)
                        if match_score < best_match_score:
                            best_match_score = match_score
                            best_match_idx = trade_idx
            
            if best_match_idx is not None:
                if best_match_idx not in position_to_trade_idx:
                    position_to_trade_idx[best_match_idx] = []
                position_to_trade_idx[best_match_idx].append(pos)
                api_logger.debug(f"Post-process: Matched position {pos['id']} to trade {best_match_idx}")
            else:
                api_logger.debug(f"Post-process: Could not match position {pos['id']} to any trade")
        
        trades = []
        for idx, trade in enumerate(bot_instance.paper_trader.trades):
            # Ensure timestamp is UTC-aware for proper timezone conversion
            timestamp = trade['timestamp']
            if hasattr(timestamp, 'isoformat'):
                # If naive datetime, it's in server's local timezone (CET/CEST)
                # We need to convert it to UTC for proper timezone handling
                if timestamp.tzinfo is None:
                    from datetime import timezone, timedelta
                    # Calculate actual current timezone offset by comparing now() with UTC
                    # This is more reliable than using time.daylight
                    now_local = datetime.now()
                    now_utc = datetime.now(timezone.utc)
                    # Calculate offset in seconds, round to nearest hour
                    offset_seconds = round((now_local - now_utc.replace(tzinfo=None)).total_seconds() / 3600) * 3600
                    local_tz = timezone(timedelta(seconds=offset_seconds))
                    timestamp_local = timestamp.replace(tzinfo=local_tz)
                    timestamp = timestamp_local.astimezone(timezone.utc)
                timestamp_str = timestamp.isoformat()
            else:
                timestamp_str = str(timestamp)
            
            trade_dict = {
                'timestamp': timestamp_str,
                'type': trade['type'],
                'price': trade['price'],
                'amount_btc': trade['amount_btc'],
                'amount_usdt': trade.get('amount_usdt', trade['price'] * trade['amount_btc']),
                'balance_usdt': trade.get('balance_usdt', 0),
                'balance_btc': trade.get('balance_btc', 0)
            }
            
            # Add profit info for completed trades
            if 'profit' in trade:
                trade_dict['profit'] = trade['profit']
                trade_dict['profit_percent'] = trade.get('profit_percent', 0)
            
            # For BUY trades, check if there's an open position and calculate potential profit
            if trade['type'] == 'BUY' and current_price:
                matched_pos = None
                
                # First, try to use the pre-matched positions
                if idx in position_to_trade_idx:
                    current_position_ids = {pos['id'] for pos in bot_instance.paper_trader.positions}
                    matching_positions = [p for p in position_to_trade_idx[idx] 
                                        if p['id'] in current_position_ids]
                    if matching_positions:
                        # Use the first matching position
                        matched_pos = matching_positions[0]
                        # If there are multiple matches, prefer unmatched positions
                        if len(matching_positions) > 1:
                            all_matched_in_other_trades = set()
                            for other_idx in position_to_trade_idx:
                                if other_idx != idx:
                                    for p in position_to_trade_idx[other_idx]:
                                        all_matched_in_other_trades.add(p['id'])
                            
                            # Find unmatched position in this trade's matches
                            for p in matching_positions:
                                if p['id'] not in all_matched_in_other_trades:
                                    matched_pos = p
                                    break
                
                # Fallback: if no match found, try to find ANY position that matches
                # Prioritize unmatched positions to ensure all 6 positions get buttons
                if not matched_pos:
                    # Get positions that haven't been matched to any trade yet
                    all_matched_pos_ids = set()
                    for trade_idx in position_to_trade_idx:
                        for p in position_to_trade_idx[trade_idx]:
                            all_matched_pos_ids.add(p['id'])
                    
                    # First, try to match to an unmatched position
                    unmatched_positions = [p for p in bot_instance.paper_trader.positions if p['id'] not in all_matched_pos_ids]
                    matched_positions = [p for p in bot_instance.paper_trader.positions if p['id'] in all_matched_pos_ids]
                    
                    best_match_pos = None
                    best_match_score = float('inf')
                    
                    # Try unmatched positions first
                    for pos in unmatched_positions:
                        time_diff = abs((trade['timestamp'] - pos['entry_time']).total_seconds())
                        price_diff = abs(trade['price'] - pos['entry_price'])
                        
                        # Very lenient matching: 300 seconds (5 min) time window, 5% price tolerance
                        if time_diff < 300 and price_diff < (pos['entry_price'] * 0.05):
                            match_score = time_diff + (price_diff * 100)
                            if match_score < best_match_score:
                                best_match_score = match_score
                                best_match_pos = pos
                    
                    # If no unmatched position found, try matched positions (allow multiple trades per position)
                    if not best_match_pos:
                        for pos in matched_positions:
                            time_diff = abs((trade['timestamp'] - pos['entry_time']).total_seconds())
                            price_diff = abs(trade['price'] - pos['entry_price'])
                            
                            if time_diff < 300 and price_diff < (pos['entry_price'] * 0.05):
                                match_score = time_diff + (price_diff * 100)
                                if match_score < best_match_score:
                                    best_match_score = match_score
                                    best_match_pos = pos
                    
                    if best_match_pos:
                        matched_pos = best_match_pos
                
                if matched_pos:
                    # Get the actual position from the current positions list to ensure we have latest data
                    actual_pos = next((p for p in bot_instance.paper_trader.positions if p['id'] == matched_pos['id']), None)
                    if actual_pos:
                        entry_price = actual_pos['entry_price']
                        amount = actual_pos['amount']
                        
                        # Calculate potential profit accounting for BOTH buy and sell fees
                        # Buy fee: 0.1% (already paid when entering position) - TRADING_FEE = 0.001
                        # Sell fee: 0.1% (will be paid when selling) - TRADING_FEE = 0.001
                        # Total round-trip fees: 0.2% (0.1% + 0.1%)
                        buy_cost = entry_price * amount
                        buy_fee = buy_cost * 0.001  # 0.1% buy fee (already paid)
                        total_entry_cost = buy_cost + buy_fee
                        
                        sell_value = current_price * amount
                        sell_fee = sell_value * 0.001  # 0.1% sell fee (will be paid)
                        net_proceeds = sell_value - sell_fee
                        
                        net_profit = net_proceeds - total_entry_cost
                        net_profit_percent = (net_profit / total_entry_cost) * 100 if total_entry_cost > 0 else 0
                        
                        trade_dict['position_id'] = actual_pos['id']
                        trade_dict['is_open'] = True
                        trade_dict['potential_profit'] = net_profit
                        trade_dict['potential_profit_percent'] = net_profit_percent
                        trade_dict['current_price'] = current_price
                        trade_dict['entry_price'] = entry_price
                        trade_dict['position_amount'] = amount
                    else:
                        trade_dict['is_open'] = False
                else:
                    trade_dict['is_open'] = False
            else:
                trade_dict['is_open'] = False
            
            trades.append(trade_dict)
        
        return jsonify({'trades': trades, 'total': len(trades), 'current_price': current_price})
    except Exception as e:
        import traceback
        api_logger.error(f"Error in get_trades: {e}")
        api_logger.debug(traceback.format_exc())
        return jsonify({'error': str(e)}), 500

@app.route('/api/manual-trade', methods=['POST'])
def manual_trade():
    """Execute manual $100 trades from the UI"""
    if bot_instance is None:
        return jsonify({'error': 'Bot instance not available'}), 503

    data = request.get_json(silent=True) or {}
    action = (data.get('action') or '').lower()
    amount_usdt = float(data.get('amount_usdt', 100))
    if amount_usdt <= 0:
        return jsonify({'error': 'amount_usdt must be positive'}), 400

    current_price = bot_instance.data_fetcher.get_current_price(bot_instance.config.SYMBOL)
    if not current_price:
        return jsonify({'error': 'Failed to fetch current price'}), 500

    try:
        if action == 'buy':
            if len(bot_instance.paper_trader.positions) >= bot_instance.config.MAX_CONCURRENT_POSITIONS:
                return jsonify({'error': 'Reached max concurrent positions'}), 400

            spend = min(amount_usdt, bot_instance.paper_trader.usdt_balance)
            if spend <= 0:
                return jsonify({'error': 'Insufficient USDT balance'}), 400

            trade = bot_instance.paper_trader.buy(
                current_price,
                spend,
                metadata={'manual': True, 'source': 'ui'}
            )
            if not trade:
                return jsonify({'error': 'Buy failed'}), 500

            bot_instance.analytics.add_trade(trade)
            bot_instance.trading_logger.log_trade(
                'BUY',
                current_price,
                trade['amount_btc'],
                trade['balance_usdt'],
                'Manual buy via UI'
            )
            return jsonify({'success': True, 'message': f'Bought ${spend:.2f} manually'})

        elif action == 'sell':
            total_btc = sum(pos['amount'] for pos in bot_instance.paper_trader.positions)
            if total_btc <= 0:
                return jsonify({'error': 'No position to sell'}), 400

            max_usdt = total_btc * current_price
            sell_usdt = min(amount_usdt, max_usdt)
            if sell_usdt <= 0:
                return jsonify({'error': 'Position size too small to sell'}), 400

            amount_btc = sell_usdt / current_price
            trade = bot_instance.paper_trader.sell(current_price, amount_btc)
            if not trade:
                return jsonify({'error': 'Sell failed'}), 500

            bot_instance.analytics.add_trade(trade)
            bot_instance.trading_logger.log_trade(
                'SELL',
                current_price,
                trade['amount_btc'],
                trade['balance_usdt'],
                'Manual sell via UI'
            )
            return jsonify({'success': True, 'message': f'Sold ${sell_usdt:.2f} manually'})

        else:
            return jsonify({'error': 'Invalid action; must be "buy" or "sell"'}), 400

    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/close-position/<int:position_id>', methods=['POST'])
def close_position(position_id):
    """Close a specific position by ID"""
    if bot_instance is None:
        return jsonify({'error': 'Bot instance not available'}), 503
    
    try:
        # Find the position
        position = next((p for p in bot_instance.paper_trader.positions if p['id'] == position_id), None)
        if not position:
            return jsonify({'error': f'Position {position_id} not found'}), 404
        
        current_price = bot_instance.data_fetcher.get_current_price(bot_instance.config.SYMBOL)
        if not current_price:
            return jsonify({'error': 'Failed to fetch current price'}), 500
        
        # Close the specific position
        trade = bot_instance.paper_trader.sell(current_price, position=position)
        if not trade:
            return jsonify({'error': 'Failed to close position'}), 500
        
        # Record the trade
        bot_instance.analytics.add_trade(trade)
        bot_instance.trading_logger.log_trade(
            'SELL',
            current_price,
            trade['amount_btc'],
            trade['balance_usdt'],
            f'Manual close position {position_id} via UI'
        )
        
        profit = trade.get('profit', 0)
        profit_pct = trade.get('profit_percent', 0)
        return jsonify({
            'success': True,
            'message': f'Position {position_id} closed',
            'profit': profit,
            'profit_percent': profit_pct
        })
    except Exception as e:
        import traceback
        api_logger.error(f"Error closing position {position_id}: {e}")
        api_logger.debug(traceback.format_exc())
        return jsonify({'error': str(e)}), 500

def sanitize_for_json(obj):
    """Convert Infinity and NaN to JSON-safe values"""
    if isinstance(obj, dict):
        return {k: sanitize_for_json(v) for k, v in obj.items()}
    elif isinstance(obj, list):
        return [sanitize_for_json(item) for item in obj]
    elif isinstance(obj, float):
        if obj == float('inf') or obj == float('-inf'):
            return None  # Convert Infinity to None (null in JSON)
        elif obj != obj:  # Check for NaN
            return None
    return obj

@app.route('/api/analytics')
def get_analytics():
    """Get trade analytics"""
    if bot_instance is None:
        return jsonify({'error': 'Bot instance not available'}), 503
    
    try:
        # Debug: Check trade history
        with bot_instance.analytics._lock:
            trade_count = len(bot_instance.analytics.trade_history)
            sell_count = len([t for t in bot_instance.analytics.trade_history if t.get('type') == 'SELL'])
            buy_count = len([t for t in bot_instance.analytics.trade_history if t.get('type') == 'BUY'])
            print(f"[ANALYTICS DEBUG] Total trades in history: {trade_count} (BUY: {buy_count}, SELL: {sell_count})")
            if sell_count > 0:
                sells_with_profit = [t for t in bot_instance.analytics.trade_history if t.get('type') == 'SELL' and t.get('profit') is not None]
                print(f"[ANALYTICS DEBUG] SELL trades with profit data: {len(sells_with_profit)}")
                if len(sells_with_profit) > 0:
                    print(f"[ANALYTICS DEBUG] Sample SELL trade: {sells_with_profit[0]}")
        
        try:
            analysis = bot_instance.analytics.analyze_trades()
        except Exception as e:
            import traceback
            error_tb = traceback.format_exc()
            print(f"[API ERROR] Exception in analyze_trades: {e}")
            print(f"[API ERROR] Full traceback:\n{error_tb}")
            api_logger.error(f"Exception in analyze_trades: {e}\n{error_tb}")
            # Return error with traceback for debugging
            return jsonify({'error': str(e), 'traceback': error_tb}), 500
        
        try:
            patterns = bot_instance.analytics.identify_patterns()
        except Exception as e:
            import traceback
            print(f"[API ERROR] Exception in identify_patterns: {e}")
            print(f"[API ERROR] Traceback: {traceback.format_exc()}")
            patterns = {}
        
        # Wrap each call in try-except to identify which one fails
        try:
            recommendations = bot_instance.analytics.get_recommendations(analysis, patterns)
        except Exception as e:
            import traceback
            print(f"[API ERROR] Exception in get_recommendations: {e}")
            print(f"[API ERROR] Traceback: {traceback.format_exc()}")
            recommendations = ["Error generating recommendations"]
        
        try:
            adjustments = bot_instance.analytics.suggest_parameter_adjustments(analysis)
        except Exception as e:
            import traceback
            print(f"[API ERROR] Exception in suggest_parameter_adjustments: {e}")
            print(f"[API ERROR] Traceback: {traceback.format_exc()}")
            adjustments = {}
        
        # Sanitize Infinity values before JSON serialization
        analysis = sanitize_for_json(analysis)
        patterns = sanitize_for_json(patterns)
        
        return jsonify({
            'analysis': analysis,
            'patterns': patterns,
            'recommendations': recommendations,
            'adjustments': adjustments
        })
    except Exception as e:
        import traceback
        print(f"[API ERROR] Exception in get_analytics: {e}")
        print(f"[API ERROR] Traceback: {traceback.format_exc()}")
        api_logger.error(f"Exception in get_analytics: {e}")
        api_logger.debug(traceback.format_exc())
        return jsonify({'error': str(e), 'traceback': traceback.format_exc()}), 500

@app.route('/api/chart-data')
def get_chart_data():
    """Get historical price data for charting"""
    if bot_instance is None:
        return jsonify({'error': 'Bot instance not available'}), 503
    
    try:
        # Fetch enough data for ml_production strategy (needs 205 rows)
        limit = 250 if bot_instance.config.STRATEGY_TYPE == 'ml_production' else 100
        raw_price_df = bot_instance.data_fetcher.get_historical_klines(
            bot_instance.config.SYMBOL,
            interval='1m',
            limit=limit
        )
        
        if raw_price_df is None or len(raw_price_df) == 0:
            return jsonify({'error': 'Failed to fetch data'}), 500
        df = raw_price_df.copy()
        try:
            indicator_source = df.copy()
            # Check if calculate_indicators method exists
            if not hasattr(bot_instance.strategy, 'calculate_indicators'):
                print(f"[API WARNING] Strategy {type(bot_instance.strategy).__name__} does not have calculate_indicators method in chart-data")
                # Try to use extract_features if available (for ml_production)
                if hasattr(bot_instance.strategy, 'extract_features'):
                    df_with_indicators = bot_instance.strategy.extract_features(indicator_source)
                    # Map indicator names for chart
                    if 'ind_rsi' in df_with_indicators.columns:
                        df_with_indicators['rsi'] = df_with_indicators['ind_rsi']
                    if 'ind_macd' in df_with_indicators.columns:
                        df_with_indicators['macd'] = df_with_indicators['ind_macd']
                    if 'ind_macd_signal' in df_with_indicators.columns:
                        df_with_indicators['macd_signal'] = df_with_indicators['ind_macd_signal']
                    if 'ind_ema_short' in df_with_indicators.columns:
                        df_with_indicators['ema_short'] = df_with_indicators['ind_ema_short']
                    if 'ind_ema_long' in df_with_indicators.columns:
                        df_with_indicators['ema_long'] = df_with_indicators['ind_ema_long']
                else:
                    # Fallback to raw data without indicators
                    df_with_indicators = df
            else:
                df_with_indicators = bot_instance.strategy.calculate_indicators(indicator_source)
        except Exception as calc_error:
            import traceback
            print(f"[API ERROR] Error calculating indicators in chart-data: {calc_error}")
            print(f"[API ERROR] Traceback: {traceback.format_exc()}")
            # Fallback to raw data without indicators
            df_with_indicators = df
        
        if df_with_indicators is None:
            df_with_indicators = df

        # Debug: log DataFrame structure
        api_logger.debug(f"DataFrame index type: {type(df_with_indicators.index)}, columns: {list(df_with_indicators.columns)}")
        
        chart_data = []
        debug_samples = []
        try:
            for idx, raw_row in raw_price_df.iterrows():
                timestamp = idx
                try:
                    time_str = timestamp.isoformat() if hasattr(timestamp, 'isoformat') else str(timestamp)
                except Exception as ts_err:
                    time_str = str(timestamp) if timestamp else ''
                    api_logger.warning(f"Error formatting timestamp: {ts_err}")
                
                try:
                    open_price = float(raw_row['open'])
                    high_price = float(raw_row['high'])
                    low_price = float(raw_row['low'])
                    close_price = float(raw_row['close'])
                    volume = float(raw_row['volume'])
                except (TypeError, ValueError, KeyError):
                    api_logger.debug(f"Skipping candle at {time_str} due to invalid OHLC data")
                    continue

                indicator_row = df_with_indicators.loc[idx] if idx in df_with_indicators.index else df_with_indicators.iloc[-1]

                candle = {
                    'time': time_str,
                    'open': open_price,
                    'high': high_price,
                    'low': low_price,
                    'close': close_price,
                    'volume': volume,
                    'rsi': float(indicator_row.get('rsi', 0)) if pd.notna(indicator_row.get('rsi')) else None,
                    'macd': float(indicator_row.get('macd', 0)) if pd.notna(indicator_row.get('macd')) else None,
                    'macd_signal': float(indicator_row.get('macd_signal', 0)) if pd.notna(indicator_row.get('macd_signal')) else None,
                    'ema_short': float(indicator_row.get('ema_short', 0)) if pd.notna(indicator_row.get('ema_short')) else None,
                    'ema_long': float(indicator_row.get('ema_long', 0)) if pd.notna(indicator_row.get('ema_long')) else None,
                }
                chart_data.append(candle)
                if len(debug_samples) < 5:
                    debug_samples.append(candle)
        except Exception as loop_err:
            api_logger.error(f"Error processing chart data: {loop_err}")
            import traceback
            api_logger.error(traceback.format_exc())
            return jsonify({'error': f'Error processing chart data: {str(loop_err)}'}), 500
        
        api_logger.debug(f"Candle samples: {debug_samples}")
        return jsonify({'data': chart_data})
    except Exception as e:
        import traceback
        return jsonify({'error': str(e), 'traceback': traceback.format_exc()}), 500

@app.route('/api/logs')
def get_logs():
    """Get recent log entries"""
    try:
        log_dir = 'logs'
        if not os.path.exists(log_dir):
            return jsonify({'logs': []})
        
        # Get most recent log files
        main_logs = sorted(glob.glob(os.path.join(log_dir, 'bot_*.log')), reverse=True)
        trade_logs = sorted(glob.glob(os.path.join(log_dir, 'trades_*.log')), reverse=True)
        
        logs = []
        
        # Read last 50 lines from main log
        if main_logs:
            with open(main_logs[0], 'r') as f:
                lines = f.readlines()
                for line in lines[-50:]:
                    logs.append({'type': 'main', 'message': line.strip()})
        
        # Read last 20 lines from trade log
        if trade_logs:
            with open(trade_logs[0], 'r') as f:
                lines = f.readlines()
                for line in lines[-20:]:
                    logs.append({'type': 'trade', 'message': line.strip()})
        
        return jsonify({'logs': logs[-70:]})  # Return last 70 entries
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/config')
def get_config():
    """Get bot configuration"""
    if bot_instance is None:
        return jsonify({'error': 'Bot instance not available'}), 503
    
    try:
        config = {
            'symbol': bot_instance.config.SYMBOL,
            'initial_balance': bot_instance.config.INITIAL_BALANCE,
            'check_interval': bot_instance.config.CHECK_INTERVAL,
            'rsi_period': bot_instance.config.RSI_PERIOD,
            'rsi_overbought': bot_instance.config.RSI_OVERBOUGHT,
            'rsi_oversold': bot_instance.config.RSI_OVERSOLD,
            'macd_fast': bot_instance.config.MACD_FAST,
            'macd_slow': bot_instance.config.MACD_SLOW,
            'macd_signal': bot_instance.config.MACD_SIGNAL,
            'ema_short': bot_instance.config.EMA_SHORT,
            'ema_long': bot_instance.config.EMA_LONG,
            'stop_loss_percent': bot_instance.config.STOP_LOSS_PERCENT,
            'take_profit_percent': bot_instance.config.TAKE_PROFIT_PERCENT,
            'trade_amount_percent': bot_instance.config.TRADE_AMOUNT_PERCENT,
            'max_position_size_percent': bot_instance.config.MAX_POSITION_SIZE_PERCENT,
            'atr_period': bot_instance.config.ATR_PERIOD,
            'atr_multiplier_sl': bot_instance.config.ATR_MULTIPLIER_SL,
            'atr_multiplier_tp': bot_instance.config.ATR_MULTIPLIER_TP,
            'min_atr_percent': bot_instance.config.MIN_ATR_PERCENT,
            'max_atr_percent': bot_instance.config.MAX_ATR_PERCENT,
            'enable_trailing_stop': bot_instance.config.ENABLE_TRAILING_STOP,
            'use_testnet': bot_instance.config.USE_TESTNET
        }
        return jsonify(config)
    except Exception as e:
        return jsonify({'error': str(e)}), 500

def get_server_ip():
    """Get the server's public IP address"""
    try:
        import socket
        # Connect to a remote address to determine local IP
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except Exception:
        return "your-server-ip"

if __name__ == '__main__':
    import os
    port = int(os.getenv('UI_PORT', 5000))
    print("API Server starting...")
    print("Note: Bot instance must be set using set_bot_instance()")
    print(f"Server will be accessible at: http://{get_server_ip()}:{port}")
    app.run(host='0.0.0.0', port=port, debug=False)
