import pandas as pd

def prepare_data_for_backtest(df):
    """
    PREVENT LOOK-AHEAD BIAS
    
    This function shifts the indicators by 1 bar. This ensures that any trading
    decision made on the current bar (time t) uses only completed information 
    from the previous bar (time t-1).
    
    If we used unshifted data, the strategy would conceptually be using today's 
    closing price to make a decision at today's open, which is impossible in reality.
    
    All strategy entrance/exit rules MUST use 'signal_*' columns, never the raw columns.
    """
    backtest_df = df.copy()
    
    if 'rsi' in backtest_df.columns:
        # Shift RSI by 1 bar to prevent look-ahead bias
        backtest_df['signal_rsi'] = backtest_df['rsi'].shift(1)
        
    return backtest_df

class Backtester:
    def __init__(self, data, initial_capital=10000.0, rsi_buy_threshold=70.0, rsi_sell_threshold=30.0, 
                 maker_fee=0.0002, taker_fee=0.0005, slippage=0.001, funding_rate=0.0003):
        self.data = data.copy()
        self.initial_capital = initial_capital
        self.rsi_buy_threshold = rsi_buy_threshold
        self.rsi_sell_threshold = rsi_sell_threshold
        
        # Cost parameters
        self.maker_fee = maker_fee
        self.taker_fee = taker_fee
        self.slippage = slippage
        self.funding_rate = funding_rate
        
        # Tracking states
        self.trades = []
        self.equity_curve = []
        
    def run_strategy(self):
        """
        Runs the long-only RSI trading strategy explicitly modeling all costs.
        """
        in_position = False
        current_capital = self.initial_capital
        btc_amount = 0.0
        
        # Trade state tracking for accurate PnL
        entry_price_raw = 0.0
        entry_date = None
        entry_capital = 0.0
        trade_entry_fee = 0.0
        trade_entry_slippage = 0.0
        accumulated_funding = 0.0
        
        for index, row in self.data.iterrows():
            current_date = row['open_time']
            current_price = row['close']
            signal_rsi = row['signal_rsi']
            
            # 1. Accrue daily costs (funding) if in position
            if in_position:
                # Apply funding cost proportional to the notional value each day
                daily_funding = (btc_amount * current_price) * self.funding_rate
                accumulated_funding += daily_funding
            
            # 2. Record daily equity (mark-to-market)
            if in_position:
                # Current market value minus the funding we owe
                equity = (btc_amount * current_price) - accumulated_funding
            else:
                equity = current_capital
                
            self.equity_curve.append({
                'date': current_date,
                'equity': equity,
                'close': current_price,
                'in_position': in_position
            })
            
            # Skip if indicator is not ready
            if pd.isna(signal_rsi):
                continue
                
            # 3. Strategy Entry Rules
            if not in_position and signal_rsi > self.rsi_buy_threshold:
                # Enter Long (Defaulting to taking liquidity -> Taker Fee)
                in_position = True
                entry_date = current_date
                entry_price_raw = current_price
                entry_capital = current_capital
                
                # Explicit Cost Calculation: Entry
                trade_entry_fee = entry_capital * self.taker_fee
                usable_capital = entry_capital - trade_entry_fee
                
                # Slippage makes our entry price worse (higher)
                entry_price_with_slippage = entry_price_raw * (1 + self.slippage)
                
                # Execute trade
                btc_amount = usable_capital / entry_price_with_slippage
                
                # Slippage cost in dollars
                trade_entry_slippage = (entry_price_with_slippage - entry_price_raw) * btc_amount
                
                # Reset states
                current_capital = 0.0
                accumulated_funding = 0.0
                
            # 4. Strategy Exit Rules
            elif in_position and signal_rsi < self.rsi_sell_threshold:
                # Exit Long
                exit_date = current_date
                exit_price_raw = current_price
                
                # Slippage makes our exit price worse (lower)
                exit_price_with_slippage = exit_price_raw * (1 - self.slippage)
                gross_exit_value = btc_amount * exit_price_with_slippage
                
                # Slippage cost in dollars
                trade_exit_slippage = (exit_price_raw - exit_price_with_slippage) * btc_amount
                
                # Explicit Cost Calculation: Exit
                trade_exit_fee = gross_exit_value * self.taker_fee
                
                # Net returns after all costs
                net_exit_value = gross_exit_value - trade_exit_fee - accumulated_funding
                
                current_capital = net_exit_value
                
                # Calculate metrics
                holding_days = (exit_date - entry_date).days
                gross_return = (exit_price_raw - entry_price_raw) / entry_price_raw
                net_return = (net_exit_value - entry_capital) / entry_capital
                
                total_fees = trade_entry_fee + trade_exit_fee
                total_slippage_cost = trade_entry_slippage + trade_exit_slippage
                
                self.trades.append({
                    'entry_date': entry_date,
                    'exit_date': exit_date,
                    'holding_days': holding_days,
                    'entry_price': entry_price_raw,
                    'exit_price': exit_price_raw,
                    'gross_return': gross_return * 100,
                    'total_fees': total_fees,
                    'total_slippage_cost': total_slippage_cost,
                    'funding_cost': accumulated_funding,
                    'net_return': net_return * 100
                })
                
                # Reset states
                in_position = False
                btc_amount = 0.0
                
        # 5. Handle open position at end of backtest (Mark to Market)
        if in_position:
            last_date = self.data.iloc[-1]['open_time']
            last_price = self.data.iloc[-1]['close']
            
            exit_price_with_slippage = last_price * (1 - self.slippage)
            gross_exit_value = btc_amount * exit_price_with_slippage
            trade_exit_slippage = (last_price - exit_price_with_slippage) * btc_amount
            trade_exit_fee = gross_exit_value * self.taker_fee
            
            net_exit_value = gross_exit_value - trade_exit_fee - accumulated_funding
            
            holding_days = (last_date - entry_date).days
            gross_return = (last_price - entry_price_raw) / entry_price_raw
            net_return = (net_exit_value - entry_capital) / entry_capital
            
            total_fees = trade_entry_fee + trade_exit_fee
            total_slippage_cost = trade_entry_slippage + trade_exit_slippage
            
            self.trades.append({
                'entry_date': entry_date,
                'exit_date': last_date,
                'holding_days': holding_days,
                'entry_price': entry_price_raw,
                'exit_price': last_price,
                'gross_return': gross_return * 100,
                'total_fees': total_fees,
                'total_slippage_cost': total_slippage_cost,
                'funding_cost': accumulated_funding,
                'net_return': net_return * 100
            })
            
        print(f"Strategy run complete. Total trades executed: {len(self.trades)}")
    
    def get_results(self):
        """
        Returns the trade log and equity curve DataFrames.
        """
        if not self.trades and not self.equity_curve:
            print("Warning: Strategy hasn't been run or generated no data.")
            
        trades_df = pd.DataFrame(self.trades)
        equity_df = pd.DataFrame(self.equity_curve)
        
        return trades_df, equity_df
