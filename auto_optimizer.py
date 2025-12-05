"""Auto-optimization module for self-evolving trading strategy"""

import logging
from typing import Dict

logger = logging.getLogger(__name__)

class AutoOptimizer:
    """Automatically adjust strategy parameters based on performance"""

    def __init__(self, config):
        self.config = config
        self.optimization_history = []
        self.min_trades_before_optimization = 20

    def should_optimize(self, total_trades: int) -> bool:
        """Check if we have enough data to optimize"""
        return total_trades >= self.min_trades_before_optimization

    def optimize_parameters(self, analysis: Dict) -> Dict:
        """
        Automatically adjust parameters based on performance
        Returns: dict of parameter changes made
        """
        if 'message' in analysis:
            return {}

        changes = {}
        total_trades = analysis.get('total_trades', 0)
        win_rate = analysis.get('win_rate', 0)
        profit_factor = analysis.get('profit_factor', 0)
        avg_winner = analysis.get('avg_winner', 0)
        avg_loser = analysis.get('avg_loser', 0)

        current_risk_reward = abs(avg_winner / avg_loser) if avg_loser != 0 else float('inf')

        logger.info("="*60)
        logger.info("AUTO-OPTIMIZATION ANALYSIS")
        logger.info("="*60)

        # Rule 1: Low win rate → Be more selective
        if win_rate < 40 and total_trades >= 20:
            # Tighten RSI thresholds
            new_oversold = max(20, self.config.RSI_OVERSOLD - 5)
            new_overbought = min(80, self.config.RSI_OVERBOUGHT + 5)

            if new_oversold != self.config.RSI_OVERSOLD:
                changes['RSI_OVERSOLD'] = {
                    'old': self.config.RSI_OVERSOLD,
                    'new': new_oversold,
                    'reason': f'Low win rate ({win_rate:.1f}%) - being more selective'
                }
                self.config.RSI_OVERSOLD = new_oversold

            if new_overbought != self.config.RSI_OVERBOUGHT:
                changes['RSI_OVERBOUGHT'] = {
                    'old': self.config.RSI_OVERBOUGHT,
                    'new': new_overbought,
                    'reason': f'Low win rate ({win_rate:.1f}%) - being more selective'
                }
                self.config.RSI_OVERBOUGHT = new_overbought

        # Rule 2: High win rate → Can be more aggressive
        elif win_rate > 65 and total_trades >= 30:
            # Relax thresholds slightly
            new_oversold = min(35, self.config.RSI_OVERSOLD + 2)
            new_overbought = max(65, self.config.RSI_OVERBOUGHT - 2)

            if new_oversold != self.config.RSI_OVERSOLD:
                changes['RSI_OVERSOLD'] = {
                    'old': self.config.RSI_OVERSOLD,
                    'new': new_oversold,
                    'reason': f'High win rate ({win_rate:.1f}%) - can trade more'
                }
                self.config.RSI_OVERSOLD = new_oversold

            if new_overbought != self.config.RSI_OVERBOUGHT:
                changes['RSI_OVERBOUGHT'] = {
                    'old': self.config.RSI_OVERBOUGHT,
                    'new': new_overbought,
                    'reason': f'High win rate ({win_rate:.1f}%) - can trade more'
                }
                self.config.RSI_OVERBOUGHT = new_overbought

            # Rule 3: Adjust ATR multipliers for risk/reward optimization
            if (profit_factor < 1.05 and total_trades >= 20) or (current_risk_reward < 1.0 and total_trades >= 20):
                # If risk/reward or profit factor is poor, try to improve it by adjusting ATR multipliers
                new_atr_multiplier_tp = min(5.0, self.config.ATR_MULTIPLIER_TP + 0.1) # Increase TP to aim for larger wins
                new_atr_multiplier_sl = max(1.0, self.config.ATR_MULTIPLIER_SL - 0.1) # Decrease SL to cut losses

                if new_atr_multiplier_tp != self.config.ATR_MULTIPLIER_TP:
                    changes['ATR_MULTIPLIER_TP'] = {
                        'old': self.config.ATR_MULTIPLIER_TP,
                        'new': new_atr_multiplier_tp,
                        'reason': f'Poor profit factor ({profit_factor:.2f}) or R/R ({current_risk_reward:.2f}) - increasing take profit target'
                    }
                    self.config.ATR_MULTIPLIER_TP = new_atr_multiplier_tp

                if new_atr_multiplier_sl != self.config.ATR_MULTIPLIER_SL:
                    changes['ATR_MULTIPLIER_SL'] = {
                        'old': self.config.ATR_MULTIPLIER_SL,
                        'new': new_atr_multiplier_sl,
                        'reason': f'Poor profit factor ({profit_factor:.2f}) or R/R ({current_risk_reward:.2f}) - tightening stop loss'
                    }
                    self.config.ATR_MULTIPLIER_SL = new_atr_multiplier_sl
            elif profit_factor > 1.8 and win_rate > 55 and current_risk_reward > 1.2 and total_trades >= 30:
                # If performance is strong, subtly refine parameters
                new_atr_multiplier_tp = max(1.0, self.config.ATR_MULTIPLIER_TP - 0.05) # Slightly reduce TP
                new_atr_multiplier_sl = min(3.0, self.config.ATR_MULTIPLIER_SL + 0.05) # Slightly widen SL

                if new_atr_multiplier_tp != self.config.ATR_MULTIPLIER_TP:
                    changes['ATR_MULTIPLIER_TP'] = {
                        'old': self.config.ATR_MULTIPLIER_TP,
                        'new': new_atr_multiplier_tp,
                        'reason': f'Strong performance (PF:{profit_factor:.2f}, R/R:{current_risk_reward:.2f}) - subtle TP refinement'
                    }
                    self.config.ATR_MULTIPLIER_TP = new_atr_multiplier_tp

                if new_atr_multiplier_sl != self.config.ATR_MULTIPLIER_SL:
                    changes['ATR_MULTIPLIER_SL'] = {
                        'old': self.config.ATR_MULTIPLIER_SL,
                        'new': new_atr_multiplier_sl,
                        'reason': f'Strong performance (PF:{profit_factor:.2f}, R/R:{current_risk_reward:.2f}) - subtle SL refinement'
                    }
                    self.config.ATR_MULTIPLIER_SL = new_atr_multiplier_sl

        # Rule 4: Poor profit factor → Tighten risk management
        if profit_factor < 1.0 and total_trades >= 20:
            # Reduce position size
            new_trade_amount = max(5.0, self.config.TRADE_AMOUNT_PERCENT - 2.0)
            if new_trade_amount != self.config.TRADE_AMOUNT_PERCENT:
                changes['TRADE_AMOUNT_PERCENT'] = {
                    'old': self.config.TRADE_AMOUNT_PERCENT,
                    'new': new_trade_amount,
                    'reason': f'Poor profit factor ({profit_factor:.2f}) - reducing risk'
                }
                self.config.TRADE_AMOUNT_PERCENT = new_trade_amount

        # Rule 5: Losses too large → Tighter stop loss
        if avg_loser < -150 and total_trades >= 15:
            new_stop_loss = max(1.0, self.config.STOP_LOSS_PERCENT - 0.5)
            if new_stop_loss != self.config.STOP_LOSS_PERCENT:
                changes['STOP_LOSS_PERCENT'] = {
                    'old': self.config.STOP_LOSS_PERCENT,
                    'new': new_stop_loss,
                    'reason': f'Average loss too large (${avg_loser:.2f}) - tighter stops'
                }
                self.config.STOP_LOSS_PERCENT = new_stop_loss

        # Rule 6: Strong performance → Increase position size and refine ATR multipliers
        if profit_factor > 2.0 and win_rate > 60 and total_trades >= 30:
            new_trade_amount = min(20.0, self.config.TRADE_AMOUNT_PERCENT + 2.0)
            if new_trade_amount != self.config.TRADE_AMOUNT_PERCENT:
                changes['TRADE_AMOUNT_PERCENT'] = {
                    'old': self.config.TRADE_AMOUNT_PERCENT,
                    'new': new_trade_amount,
                    'reason': f'Strong performance (PF:{profit_factor:.2f}, WR:{win_rate:.1f}%) - scaling up'
                }
                self.config.TRADE_AMOUNT_PERCENT = new_trade_amount

            new_atr_multiplier_tp = max(1.0, self.config.ATR_MULTIPLIER_TP - 0.05) # Slightly reduce TP
            new_atr_multiplier_sl = min(3.0, self.config.ATR_MULTIPLIER_SL + 0.05) # Slightly widen SL

            if new_atr_multiplier_tp != self.config.ATR_MULTIPLIER_TP:
                changes['ATR_MULTIPLIER_TP'] = {
                    'old': self.config.ATR_MULTIPLIER_TP,
                    'new': new_atr_multiplier_tp,
                    'reason': f'Strong performance (PF:{profit_factor:.2f}, WR:{win_rate:.1f}%) - subtle TP refinement'
                }
                self.config.ATR_MULTIPLIER_TP = new_atr_multiplier_tp

            if new_atr_multiplier_sl != self.config.ATR_MULTIPLIER_SL:
                changes['ATR_MULTIPLIER_SL'] = {
                    'old': self.config.ATR_MULTIPLIER_SL,
                    'new': new_atr_multiplier_sl,
                    'reason': f'Strong performance (PF:{profit_factor:.2f}, WR:{win_rate:.1f}%) - subtle SL refinement'
                }
                self.config.ATR_MULTIPLIER_SL = new_atr_multiplier_sl

        # Log changes
        if changes:
            logger.info(f"🔄 AUTO-OPTIMIZATION: Making {len(changes)} parameter adjustments")
            for param, change in changes.items():
                logger.info(f"  {param}: {change['old']} → {change['new']}")
                logger.info(f"    Reason: {change['reason']}")

            self.optimization_history.append({
                'total_trades': total_trades,
                'changes': changes,
                'performance': {
                    'win_rate': win_rate,
                    'profit_factor': profit_factor
                }
            })
        else:
            logger.info("✓ Current parameters performing well - no changes needed")

        logger.info("="*60)

        return changes
