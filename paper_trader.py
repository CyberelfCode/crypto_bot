import logging
from datetime import datetime
from typing import Optional, List, Dict
from colors import Colors
import math # Import math for rounding/precision

logger = logging.getLogger(__name__)

class PaperTrader:
    """Simulated trading environment for paper trading"""
    
    # CRITICAL FIX: Define standard trading fee (0.1% per leg is common)
    TRADING_FEE = 0.001 

    def __init__(self, initial_balance: float, symbol: str):
        self.initial_balance = initial_balance
        self.usdt_balance = initial_balance
        self.btc_balance = 0.0
        self.symbol = symbol
        self.asset_symbol = self._derive_asset_symbol(symbol)
        self.trades = []
        self.positions: List[Dict] = []
        self.position_counter = 0
        self.total_trades = 0
        self.winning_trades = 0
        self.losing_trades = 0

    def get_portfolio_value(self, current_price: float) -> float:
        """Calculate total portfolio value in USDT"""
        return self.usdt_balance + (self.btc_balance * current_price)

    def can_buy(self, price: float, amount_usdt: float) -> bool:
        """Check if we have enough USDT to buy"""
        # Check if balance covers amount + fee
        fee = amount_usdt * self.TRADING_FEE
        return self.usdt_balance >= (amount_usdt + fee)

    def can_sell(self, amount_btc: float) -> bool:
        """Check if we have enough BTC to sell"""
        return self.btc_balance >= amount_btc

    def buy(self, price: float, amount_usdt: float, metadata: Optional[dict] = None) -> Optional[dict]:
        """Execute a buy order"""
        
        fee = amount_usdt * self.TRADING_FEE
        total_cost = amount_usdt + fee

        if not self.can_buy(price, amount_usdt):
            logger.warning(f"Insufficient USDT balance. Have: {self.usdt_balance:.2f}, Need: {total_cost:.2f}")
            return None

        btc_amount = amount_usdt / price
        self.usdt_balance -= total_cost # Deduct fee here
        self.btc_balance += btc_amount
        self.total_trades += 1

        trade = {
            'timestamp': datetime.now(),
            'type': 'BUY',
            'price': price,
            'amount_btc': btc_amount,
            'amount_usdt': amount_usdt,
            'fee_usdt': fee, # Track fee
            'balance_usdt': self.usdt_balance,
            'balance_btc': self.btc_balance
        }

        self.trades.append(trade)
        position = {
            'id': self.position_counter,
            'entry_price': price,
            'amount': btc_amount,
            'entry_time': datetime.now(),
            'meta': metadata or {}
        }
        self.positions.append(position)
        self.position_counter += 1

        logger.info(
            Colors.green(
                f"BUY: {btc_amount:.6f} {self.asset_symbol} @ ${price:.2f} = ${amount_usdt:.2f}"
            )
        )
        return trade

    def sell(self, price: float, amount_btc: Optional[float] = None, position: Optional[dict] = None) -> Optional[dict]:
        """Execute a sell order, optionally targeting a specific position"""
        if not self.positions:
            logger.warning("No open positions to sell")
            return None

        target_positions: List[Dict]
        if position:
            if position not in self.positions:
                logger.warning("Specified position not found or already closed")
                return None
            target_positions = [position]
        else:
            target_positions = list(self.positions)

        available_btc = sum(pos['amount'] for pos in target_positions)
        if available_btc <= 1e-9:
             logger.warning("Positions have no size to close")
             return None

        if amount_btc is None:
            amount_btc = available_btc

        amount_btc = min(amount_btc, available_btc)
        if amount_btc <= 1e-9:
            logger.warning("Requested sell amount too small")
            return None

        return self._close_positions(price, amount_btc, target_positions)

    def _close_positions(self, price: float, target_amount: float, positions_subset: List[Dict]) -> Optional[dict]:
        """Internal helper to drain BTC from one or more positions"""
        remaining = target_amount
        closed_amount = 0.0
        total_gross_profit = 0.0
        weighted_entry = 0.0
        closed_position_ids = []
        
        closed_positions_details = [] 

        for pos in list(positions_subset):
            if remaining <= 1e-9:
                break

            close_amount = min(pos['amount'], remaining)
            if close_amount <= 1e-9:
                continue

            # 1. Calculate Gross Profit
            gross_profit = (price - pos.get('entry_price', price)) * close_amount
            total_gross_profit += gross_profit
            
            # Weighted entry for logging/stats
            weighted_entry += pos['entry_price'] * close_amount
            closed_position_ids.append(pos['id'])

            # 2. Update position size and remaining amount
            pos['amount'] -= close_amount
            remaining -= close_amount
            closed_amount += close_amount
            
            # 3. Track closed position details
            closed_positions_details.append({
                'id': pos['id'],
                'entry_price': pos['entry_price'],
                'amount': close_amount,
                'meta': pos['meta']
            })

            # Remove fully closed position
            if pos['amount'] <= 1e-9 and pos in self.positions:
                 self.positions.remove(pos)

        if closed_amount <= 1e-9:
            logger.warning("No position size was closed during sell")
            return None

        # 4. Calculate Net USDT and Fees
        amount_usdt_received = closed_amount * price
        fee = amount_usdt_received * self.TRADING_FEE # Fee in USDT
        net_usdt = amount_usdt_received - fee
        
        # 5. Calculate Net Profit (Gross Profit - Total Fees)
        # We only deduct the SELL fee here. The BUY fee was deducted in buy().
        total_net_profit = total_gross_profit - fee 
        
        self.btc_balance -= closed_amount
        self.usdt_balance += net_usdt # Add net USDT back
        self.total_trades += 1

        avg_entry = weighted_entry / closed_amount if closed_amount > 0 else price
        profit_percent = ((price - avg_entry) / avg_entry) * 100 if avg_entry > 0 else 0.0
        
        trade = {
            'timestamp': datetime.now(),
            'type': 'SELL',
            'price': price,
            'amount_btc': closed_amount,
            'amount_usdt': net_usdt, # Log net USDT received
            'fee_usdt': fee,
            'balance_usdt': self.usdt_balance,
            'balance_btc': self.btc_balance,
            'position_ids': closed_position_ids,
            'profit': total_net_profit, # Log net profit
            'profit_percent': profit_percent,
            'closed_positions': closed_positions_details
        }

        if total_net_profit > 0:
            self.winning_trades += 1
        else:
            self.losing_trades += 1

        profit_color = Colors.green if total_net_profit > 0 else Colors.red if total_net_profit < 0 else Colors.yellow
        logger.info(
            Colors.red(
                f"SELL: {closed_amount:.6f} {self.asset_symbol} @ ${price:.2f} = ${amount_usdt_received:.2f}"
            )
            + f" | Positions closed: {len(closed_position_ids)}"
            + f" | Profit: {profit_color(f'${total_net_profit:.2f} ({profit_percent:.2f}%)')}"
            + f" | Fee: ${fee:.2f}"
        )

        self.trades.append(trade)
        return trade
# ... (rest of the class methods remain the same)
    def get_stats(self, current_price: float) -> dict:
        """Get trading statistics"""
        portfolio_value = self.get_portfolio_value(current_price)
        total_pnl = portfolio_value - self.initial_balance
        total_pnl_percent = (total_pnl / self.initial_balance) * 100

        win_rate = (self.winning_trades / self.total_trades * 100) if self.total_trades > 0 else 0

        return {
            'initial_balance': self.initial_balance,
            'current_usdt': self.usdt_balance,
            'current_btc': self.btc_balance,
            'asset_symbol': self.asset_symbol,
            'portfolio_value': portfolio_value,
            'total_pnl': total_pnl,
            'total_pnl_percent': total_pnl_percent,
            'total_trades': self.total_trades,
            'winning_trades': self.winning_trades,
            'losing_trades': self.losing_trades,
            'win_rate': win_rate,
            'positions': [pos.copy() for pos in self.positions],
            'current_position': self.get_combined_position()
        }

    def print_stats(self, current_price: float):
        """Print trading statistics"""
        stats = self.get_stats(current_price)
        print("\n" + "="*60)
        print("PAPER TRADING STATISTICS")
        print("="*60)
        print(f"Initial Balance:     ${stats['initial_balance']:,.2f}")
        print(f"Current USDT:        ${stats['current_usdt']:,.2f}")
        print(
            f"Current {self.asset_symbol}:         {stats['current_btc']:.6f} "
            f"(${stats['current_btc'] * current_price:,.2f})"
        )
        print(f"Portfolio Value:     ${stats['portfolio_value']:,.2f}")
        
        pnl_color = Colors.green if stats['total_pnl'] > 0 else Colors.red if stats['total_pnl'] < 0 else Colors.yellow
        pnl_text = pnl_color(f"${stats['total_pnl']:,.2f} ({stats['total_pnl_percent']:.2f}%)")
        print(f"Total P&L:           {pnl_text}")

        print(f"Total Trades:        {stats['total_trades']}")
        print(f"Winning Trades:      {stats['winning_trades']}")
        print(f"Losing Trades:       {stats['losing_trades']}")
        print(f"Win Rate:            {stats['win_rate']:.2f}%")
        if stats['positions']:
            print("Open Positions:")
            for pos in stats['positions']:
                pos_unrealized = (current_price - pos['entry_price']) * pos['amount']
                pos_unrealized_pct = ((current_price - pos['entry_price']) / pos['entry_price']) * 100 if pos['entry_price'] > 0 else 0
                
                pos_color = Colors.green if pos_unrealized > 0 else Colors.red if pos_unrealized < 0 else Colors.yellow
                
                print(
                    f"  ID {pos['id']}: {pos['amount']:.6f} {self.asset_symbol} "
                    f"@ ${pos['entry_price']:.2f} | Unrealized: {pos_color(f'${pos_unrealized:.2f} ({pos_unrealized_pct:.2f}%)')}"
                )
        print("="*60 + "\n")

    def get_combined_position(self) -> Optional[dict]:
        """Return aggregated view of all open positions"""
        if not self.positions:
            return None

        total_amount = sum(pos['amount'] for pos in self.positions)
        if total_amount <= 1e-9:
            return None

        weighted_entry = sum(pos['entry_price'] * pos['amount'] for pos in self.positions) / total_amount
        return {
            'entry_price': weighted_entry,
            'amount': total_amount,
            'entry_time': self.positions[0]['entry_time'],
            'meta': {'position_count': len(self.positions)}
        }

    @property
    def current_position(self) -> Optional[dict]:
        """Backward-compatible aggregated position accessor"""
        return self.get_combined_position()

    def _derive_asset_symbol(self, symbol: str) -> str:
        known_quotes = ['USDT', 'BUSD', 'USDC', 'BTC', 'ETH', 'BNB']
        for quote in known_quotes:
            if symbol.endswith(quote):
                base = symbol[:-len(quote)]
                return base or symbol
        return symbol