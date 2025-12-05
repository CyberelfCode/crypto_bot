import json
import logging
import threading
from datetime import datetime, timedelta
from typing import List, Dict

import pandas as pd
import numpy as np

logger = logging.getLogger(__name__)

class TradeAnalytics:
    """Analyze trading performance and learn from past trades"""

    def __init__(self):
        self.trade_history = []
        self.performance_log = []
        self._lock = threading.RLock()

    def add_trade(self, trade: dict):
        """Add a trade to the history"""
        with self._lock:
            self.trade_history.append(trade)

    def analyze_trades(self) -> Dict:
        """Comprehensive trade analysis"""
        with self._lock:
            trades = list(self.trade_history)

        if not trades:
            return {'message': 'No trades yet'}

        df = pd.DataFrame(trades)
        
        # Ensure profit columns exist and are properly initialized
        if 'profit' not in df.columns:
            df['profit'] = 0.0
        else:
            # Convert profit to numeric, replacing None/NaN with 0
            df['profit'] = pd.to_numeric(df['profit'], errors='coerce').fillna(0.0)
        
        if 'profit_percent' not in df.columns:
            df['profit_percent'] = 0.0
        else:
            # Convert profit_percent to numeric, replacing None/NaN with 0
            df['profit_percent'] = pd.to_numeric(df['profit_percent'], errors='coerce').fillna(0.0)

        # Separate buy and sell trades
        buys = df[df['type'] == 'BUY'].copy()
        sells = df[df['type'] == 'SELL'].copy()
        
        # Count total trades (including BUY trades)
        total_all_trades = len(trades)
        total_buy_trades = len(buys)
        total_sell_trades = len(sells)

        if len(sells) == 0:
            # Return basic info even if no completed trades
            return {
                'message': 'No completed trades to analyze',
                'total_trades': 0,
                'total_all_trades': total_all_trades,
                'total_buy_trades': total_buy_trades,
                'total_sell_trades': total_sell_trades,
                'profitable_trades': 0,
                'losing_trades': 0,
                'win_rate': 0,
                'average_profit': 0,
                'average_profit_percent': 0,
                'max_profit': 0,
                'max_loss': 0,
                'total_profit': 0,
                'profit_factor': None,
                'avg_winner': 0,
                'avg_loser': 0
            }

        # Filter sells that have profit information (ensure profit is not None and is numeric)
        # First, ensure profit column exists and is numeric
        sells['profit'] = pd.to_numeric(sells['profit'], errors='coerce')
        # Filter out any rows where profit is None or NaN
        completed_trades = sells[sells['profit'].notna()].copy()
        
        # Additional safety: ensure profit column is numeric and replace any remaining NaN/None with 0
        if len(completed_trades) > 0:
            completed_trades['profit'] = pd.to_numeric(completed_trades['profit'], errors='coerce')
            # Fill any remaining NaN with 0 (shouldn't happen after notna() filter, but just in case)
            completed_trades['profit'] = completed_trades['profit'].fillna(0)
            # Remove any rows that still have invalid values
            completed_trades = completed_trades[completed_trades['profit'].notna()]

        if len(completed_trades) == 0:
            # Return basic info even if no completed trades with profit
            return {
                'message': 'No completed trades with profit data',
                'total_trades': 0,
                'total_all_trades': total_all_trades,
                'total_buy_trades': total_buy_trades,
                'total_sell_trades': total_sell_trades,
                'profitable_trades': 0,
                'losing_trades': 0,
                'win_rate': 0,
                'average_profit': 0,
                'average_profit_percent': 0,
                'max_profit': 0,
                'max_loss': 0,
                'total_profit': 0,
                'profit_factor': None,
                'avg_winner': 0,
                'avg_loser': 0
            }

        # Ensure profit_percent is also numeric
        if len(completed_trades) > 0:
            completed_trades['profit_percent'] = pd.to_numeric(completed_trades['profit_percent'], errors='coerce')
            completed_trades['profit_percent'] = completed_trades['profit_percent'].fillna(0)
        
        # Filter profitable and losing trades safely - use explicit filtering to avoid None comparison issues
        if len(completed_trades) > 0:
            # Ensure profit is numeric and replace any None/NaN with 0
            completed_trades['profit'] = pd.to_numeric(completed_trades['profit'], errors='coerce')
            completed_trades['profit'] = completed_trades['profit'].fillna(0)
            
            # Use explicit boolean indexing to avoid comparison issues
            # Convert to numpy array for safe comparison
            profit_values = completed_trades['profit'].values
            profitable_mask = (profit_values > 0) & (~pd.isna(profit_values))
            losing_mask = (profit_values < 0) & (~pd.isna(profit_values))
            
            profitable = completed_trades[profitable_mask].copy()
            losing = completed_trades[losing_mask].copy()
        else:
            profitable = pd.DataFrame()
            losing = pd.DataFrame()

        analysis = {
            'total_trades': len(completed_trades),
            'total_all_trades': total_all_trades,
            'total_buy_trades': total_buy_trades,
            'total_sell_trades': total_sell_trades,
            'profitable_trades': len(profitable),
            'losing_trades': len(losing),
            'win_rate': (len(profitable) / len(completed_trades) * 100) if len(completed_trades) > 0 else 0,
            'average_profit': float(completed_trades['profit'].mean()) if len(completed_trades) > 0 else 0,
            'average_profit_percent': float(completed_trades['profit_percent'].mean()) if len(completed_trades) > 0 else 0,
            'max_profit': float(completed_trades['profit'].max()) if len(completed_trades) > 0 else 0,
            'max_loss': float(completed_trades['profit'].min()) if len(completed_trades) > 0 else 0,
            'total_profit': float(completed_trades['profit'].sum()) if len(completed_trades) > 0 else 0,
            'profit_factor': self._calculate_profit_factor(completed_trades),
            'avg_winner': float(profitable['profit'].mean()) if len(profitable) > 0 and profitable['profit'].notna().any() else 0,
            'avg_loser': float(losing['profit'].mean()) if len(losing) > 0 and losing['profit'].notna().any() else 0,
        }

        return analysis

    def _calculate_profit_factor(self, trades_df):
        """Calculate profit factor (gross profit / gross loss)"""
        if len(trades_df) == 0:
            return None
        
        # Ensure profit is numeric and filter out None/NaN
        trades_df = trades_df.copy()
        trades_df['profit'] = pd.to_numeric(trades_df['profit'], errors='coerce')
        trades_df = trades_df[trades_df['profit'].notna()]
        trades_df['profit'] = trades_df['profit'].fillna(0)
        
        if len(trades_df) == 0:
            return None
        
        # Use explicit boolean indexing to avoid comparison issues
        profit_values = trades_df['profit'].values
        profitable_mask = (profit_values > 0) & (~pd.isna(profit_values))
        losing_mask = (profit_values < 0) & (~pd.isna(profit_values))
        
        profitable = trades_df[profitable_mask]
        losing = trades_df[losing_mask]
        
        gross_profit = float(profitable['profit'].sum()) if len(profitable) > 0 else 0
        gross_loss = abs(float(losing['profit'].sum())) if len(losing) > 0 else 0

        if gross_loss == 0:
            return float('inf') if gross_profit > 0 else 0

        return gross_profit / gross_loss

    def identify_patterns(self) -> Dict:
        """Identify patterns in winning vs losing trades"""
        with self._lock:
            trades = list(self.trade_history)

        if not trades:
            return {}

        df = pd.DataFrame(trades)
        
        # Ensure profit columns exist and are properly initialized
        if 'profit' not in df.columns:
            df['profit'] = 0.0
        else:
            # Convert profit to numeric, replacing None/NaN with 0
            df['profit'] = pd.to_numeric(df['profit'], errors='coerce').fillna(0.0)
        
        if 'profit_percent' not in df.columns:
            df['profit_percent'] = 0.0
        else:
            # Convert profit_percent to numeric, replacing None/NaN with 0
            df['profit_percent'] = pd.to_numeric(df['profit_percent'], errors='coerce').fillna(0.0)
        
        sells = df[df['type'] == 'SELL'].copy()
        
        # Filter out trades with zero profit (no actual completed trades)
        completed = sells[sells['profit'] != 0].copy()

        if len(completed) == 0:
            return {}

        # Use explicit boolean indexing to avoid comparison issues
        profit_values = completed['profit'].values
        winners_mask = (profit_values > 0) & (~pd.isna(profit_values))
        losers_mask = (profit_values < 0) & (~pd.isna(profit_values))
        
        winners = completed[winners_mask].copy()
        losers = completed[losers_mask].copy()
        
        # Ensure profit_percent is numeric
        if len(winners) > 0:
            winners['profit_percent'] = pd.to_numeric(winners['profit_percent'], errors='coerce')
        if len(losers) > 0:
            losers['profit_percent'] = pd.to_numeric(losers['profit_percent'], errors='coerce')

        patterns = {
            'winning_trades': {
                'count': len(winners),
                'avg_profit_percent': float(winners['profit_percent'].mean()) if len(winners) > 0 else 0,
                'avg_price': float(winners['price'].mean()) if len(winners) > 0 else 0,
            },
            'losing_trades': {
                'count': len(losers),
                'avg_loss_percent': float(losers['profit_percent'].mean()) if len(losers) > 0 else 0,
                'avg_price': float(losers['price'].mean()) if len(losers) > 0 else 0,
            }
        }

        return patterns

    def get_recommendations(self, analysis: Dict, patterns: Dict) -> List[str]:
        """Generate recommendations based on trade analysis"""
        recommendations = []

        if not analysis or 'win_rate' not in analysis:
            return ["Insufficient trade data for recommendations"]

        # Safely get values, ensuring they're numeric
        win_rate = analysis.get('win_rate')
        if win_rate is None:
            win_rate = 0
        else:
            try:
                win_rate = float(win_rate)
            except (TypeError, ValueError):
                win_rate = 0
        
        profit_factor = analysis.get('profit_factor')
        if profit_factor is not None:
            try:
                profit_factor = float(profit_factor)
            except (TypeError, ValueError):
                profit_factor = None
        
        avg_winner = analysis.get('avg_winner')
        if avg_winner is None:
            avg_winner = 0
        else:
            try:
                avg_winner = float(avg_winner)
            except (TypeError, ValueError):
                avg_winner = 0
        
        avg_loser = analysis.get('avg_loser')
        if avg_loser is None:
            avg_loser = 0
        else:
            try:
                avg_loser = float(avg_loser)
            except (TypeError, ValueError):
                avg_loser = 0

        # Win rate analysis
        if win_rate < 40:
            recommendations.append("LOW WIN RATE: Consider tightening entry criteria. May need stronger confirmation signals.")
        elif win_rate > 65:
            recommendations.append("HIGH WIN RATE: Good signal quality. Could consider increasing position sizes.")

        # Profit factor analysis (only if profit_factor is not None)
        if profit_factor is not None:
            if profit_factor < 1.0:
                recommendations.append("NEGATIVE PROFIT FACTOR: Strategy is losing money. Review exit strategy and risk management.")
            elif profit_factor < 1.5:
                recommendations.append("LOW PROFIT FACTOR: Strategy barely profitable. Improve risk/reward ratio.")
            elif profit_factor > 2.0:
                recommendations.append("STRONG PROFIT FACTOR: Strategy performing well. Consider scaling up.")

        # Risk/reward analysis
        if avg_loser is not None and avg_loser != 0 and avg_winner is not None and avg_winner != 0:
            risk_reward = abs(avg_winner / avg_loser)
            if risk_reward < 1.5:
                recommendations.append(f"POOR RISK/REWARD ({risk_reward:.2f}): Losses too large relative to wins. Tighten stop losses or widen take profits.")
            elif risk_reward > 2.5:
                recommendations.append(f"EXCELLENT RISK/REWARD ({risk_reward:.2f}): Maintaining strong ratio of wins to losses.")

        # Trade frequency analysis
        total_trades = analysis.get('total_trades', 0)
        if total_trades < 10:
            recommendations.append("LOW TRADE COUNT: Need more data for reliable analysis. Continue monitoring.")
        elif total_trades > 100:
            recommendations.append("SUFFICIENT DATA: Analysis is statistically significant.")

        return recommendations

    def suggest_parameter_adjustments(self, analysis: Dict) -> Dict:
        """Suggest parameter adjustments based on performance"""
        adjustments = {}

        if not analysis or 'win_rate' not in analysis:
            return adjustments

        # Safely get values, ensuring they're numeric
        win_rate = analysis.get('win_rate')
        if win_rate is None:
            win_rate = 0
        else:
            try:
                win_rate = float(win_rate)
            except (TypeError, ValueError):
                win_rate = 0
        
        profit_factor = analysis.get('profit_factor')
        if profit_factor is not None:
            try:
                profit_factor = float(profit_factor)
            except (TypeError, ValueError):
                profit_factor = None

        # Adjust RSI thresholds
        if win_rate < 40:
            adjustments['rsi_oversold'] = 'Decrease to 25 (more conservative entries)'
            adjustments['rsi_overbought'] = 'Increase to 75 (more conservative exits)'

        # Adjust signal confirmation requirements (only if profit_factor is not None)
        if profit_factor is not None and profit_factor < 1.2:
            adjustments['signal_confirmation'] = 'Require 3 confirming indicators instead of 2'

        # Adjust position sizing (only if profit_factor is not None)
        if profit_factor is not None:
            if profit_factor > 2.0 and win_rate > 55:
                adjustments['position_size'] = 'Consider increasing to 15% (from 10%)'
            elif profit_factor < 1.0:
                adjustments['position_size'] = 'Decrease to 5% (from 10%) to reduce risk'

        # Adjust stop loss/take profit
        avg_profit_pct = analysis.get('average_profit_percent')
        if avg_profit_pct is not None:
            try:
                avg_profit_pct = float(avg_profit_pct)
                if avg_profit_pct < 1.5:
                    adjustments['take_profit'] = 'Decrease to 2% (current targets may be too ambitious)'
            except (TypeError, ValueError):
                pass
        
        avg_loser = analysis.get('avg_loser')
        if avg_loser is not None:
            try:
                avg_loser = float(avg_loser)
                if avg_loser < -100:
                    adjustments['stop_loss'] = 'Tighten to 1.5% (losses too large)'
            except (TypeError, ValueError):
                pass

        return adjustments

    def print_analysis_report(self):
        """Print comprehensive analysis report"""
        analysis = self.analyze_trades()
        patterns = self.identify_patterns()
        recommendations = self.get_recommendations(analysis, patterns)
        adjustments = self.suggest_parameter_adjustments(analysis)

        print("\n" + "="*70)
        print("TRADE ANALYSIS & LEARNING REPORT")
        print("="*70)

        if 'message' in analysis:
            print(f"\n{analysis['message']}\n")
            return

        print(f"\nPERFORMANCE METRICS:")
        print(f"  Total Trades:         {analysis['total_trades']}")
        print(f"  Profitable Trades:    {analysis['profitable_trades']}")
        print(f"  Losing Trades:        {analysis['losing_trades']}")
        print(f"  Win Rate:             {analysis['win_rate']:.2f}%")
        print(f"  Profit Factor:        {analysis['profit_factor']:.2f}")
        print(f"  Total Profit:         ${analysis['total_profit']:.2f}")
        print(f"  Average Profit:       ${analysis['average_profit']:.2f} ({analysis['average_profit_percent']:.2f}%)")
        print(f"  Average Winner:       ${analysis['avg_winner']:.2f}")
        print(f"  Average Loser:        ${analysis['avg_loser']:.2f}")
        print(f"  Max Profit:           ${analysis['max_profit']:.2f}")
        print(f"  Max Loss:             ${analysis['max_loss']:.2f}")

        if patterns:
            print(f"\nPATTERN ANALYSIS:")
            if patterns['winning_trades']['count'] > 0:
                print(f"  Winning Trades:")
                print(f"    Count:              {patterns['winning_trades']['count']}")
                print(f"    Avg Profit:         {patterns['winning_trades']['avg_profit_percent']:.2f}%")
                print(f"    Avg Price:          ${patterns['winning_trades']['avg_price']:.2f}")

            if patterns['losing_trades']['count'] > 0:
                print(f"  Losing Trades:")
                print(f"    Count:              {patterns['losing_trades']['count']}")
                print(f"    Avg Loss:           {patterns['losing_trades']['avg_loss_percent']:.2f}%")
                print(f"    Avg Price:          ${patterns['losing_trades']['avg_price']:.2f}")

        if recommendations:
            print(f"\nRECOMMENDATIONS:")
            for i, rec in enumerate(recommendations, 1):
                print(f"  {i}. {rec}")

        if adjustments:
            print(f"\nSUGGESTED PARAMETER ADJUSTMENTS:")
            for param, suggestion in adjustments.items():
                print(f"  {param}: {suggestion}")

        print("="*70 + "\n")

    def save_analysis(self, filename='trade_analysis.json'):
        """Save analysis to file"""
        analysis = {
            'timestamp': datetime.now().isoformat(),
            'metrics': self.analyze_trades(),
            'patterns': self.identify_patterns(),
            'recommendations': self.get_recommendations(self.analyze_trades(), self.identify_patterns()),
            'adjustments': self.suggest_parameter_adjustments(self.analyze_trades()),
            'trade_history': self._snapshot_trade_history()
        }

        with open(filename, 'w') as f:
            json.dump(analysis, f, indent=2, default=str)

        logger.info(f"Analysis saved to {filename}")

        # Auto-log insights to a dedicated insights log file
        self._auto_log_insights(analysis)

    def _snapshot_trade_history(self):
        with self._lock:
            return list(self.trade_history)

    def _auto_log_insights(self, analysis: Dict):
        """Automatically log trading insights to a dedicated file"""
        from pathlib import Path

        insights_file = Path('logs') / 'trading_insights.log'
        insights_file.parent.mkdir(parents=True, exist_ok=True)

        # Skip if no meaningful data
        if 'message' in analysis.get('metrics', {}):
            return

        metrics = analysis.get('metrics', {})
        patterns = analysis.get('patterns', {})
        recommendations = analysis.get('recommendations', [])

        timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')

        with open(insights_file, 'a') as f:
            f.write(f"\n{'='*70}\n")
            f.write(f"AUTONOMOUS INSIGHTS - {timestamp}\n")
            f.write(f"{'='*70}\n\n")

            # Performance Summary
            if metrics:
                f.write(f"PERFORMANCE SUMMARY:\n")
                f.write(f"  Win Rate: {metrics.get('win_rate', 0):.2f}% ({metrics.get('profitable_trades', 0)}/{metrics.get('total_trades', 0)} trades)\n")
                f.write(f"  Profit Factor: {metrics.get('profit_factor', 0):.2f}\n")
                f.write(f"  Total P&L: ${metrics.get('total_profit', 0):.2f}\n")
                f.write(f"  Avg Winner: ${metrics.get('avg_winner', 0):.2f} | Avg Loser: ${metrics.get('avg_loser', 0):.2f}\n\n")

            # Pattern Insights
            if patterns:
                f.write(f"PATTERN INSIGHTS:\n")
                winners = patterns.get('winning_trades', {})
                losers = patterns.get('losing_trades', {})

                if winners.get('count', 0) > 0:
                    f.write(f"  ✓ Winners: {winners['count']} trades @ avg {winners.get('avg_profit_percent', 0):.2f}% profit\n")
                    f.write(f"    Avg entry price: ${winners.get('avg_price', 0):.2f}\n")

                if losers.get('count', 0) > 0:
                    f.write(f"  ✗ Losers: {losers['count']} trades @ avg {losers.get('avg_loss_percent', 0):.2f}% loss\n")
                    f.write(f"    Avg entry price: ${losers.get('avg_price', 0):.2f}\n")

                # Calculate risk/reward ratio
                if metrics.get('avg_loser', 0) != 0 and metrics.get('avg_winner'):
                    rr_ratio = abs(metrics['avg_winner'] / metrics['avg_loser'])
                    f.write(f"  Risk/Reward Ratio: {rr_ratio:.2f}\n")

                f.write("\n")

            # Actionable Recommendations
            if recommendations:
                f.write(f"ACTIONABLE RECOMMENDATIONS:\n")
                for i, rec in enumerate(recommendations, 1):
                    f.write(f"  {i}. {rec}\n")
                f.write("\n")

            # Auto-optimization actions taken
            adjustments = analysis.get('adjustments', {})
            if adjustments:
                f.write(f"SUGGESTED ADJUSTMENTS:\n")
                for param, suggestion in adjustments.items():
                    f.write(f"  • {param}: {suggestion}\n")
                f.write("\n")

        logger.info(f"Trading insights auto-logged to {insights_file}")
