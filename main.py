"""
Simple Crypto Backtesting Framework
-----------------------------------

This script is the entry point for backtesting a Bitcoin trading strategy.
Currently, it only fetches and caches historical data from Binance.

Usage:
  python main.py

Requirements:
  pip install pandas requests

Project Structure:
  - main.py: Entry point
  - data_loader.py: Handles downloading and caching CSV data from Binance
  - indicators.py: (Pending) Will contain technical indicators like RSI
  - backtest.py: (Pending) Will contain the backtesting engine
  - plots.py: (Pending) Will contain visualization logic
  - data/: Directory where CSV files are cached
"""

import pandas as pd
import sys
from data_loader import load_data
from indicators import calculate_rsi
from backtest import prepare_data_for_backtest, Backtester

import numpy as np

def compute_metrics(trades_df, equity_df, initial_capital):
    # Calculate daily returns for equity curve
    equity_df['daily_return'] = equity_df['equity'].pct_change()
    
    # 1. Total Return
    final_equity = equity_df.iloc[-1]['equity']
    total_return = (final_equity - initial_capital) / initial_capital
    
    # Calculate days in backtest
    start_date = equity_df.iloc[0]['date']
    end_date = equity_df.iloc[-1]['date']
    days_in_backtest = max((end_date - start_date).days, 1)
    
    # 2. Annualized Return
    annualized_return = (1 + total_return) ** (365 / days_in_backtest) - 1
    
    # 3. Annualized Volatility
    daily_vol = equity_df['daily_return'].std()
    annualized_vol = daily_vol * np.sqrt(365)
    
    # 4. Sharpe Ratio (assumes 0% risk-free rate)
    sharpe_ratio = annualized_return / annualized_vol if annualized_vol > 0 else 0
    
    # 5. Max Drawdown
    equity_df['peak'] = equity_df['equity'].cummax()
    equity_df['drawdown'] = (equity_df['equity'] - equity_df['peak']) / equity_df['peak']
    max_drawdown = equity_df['drawdown'].min()
    
    # Trade specific metrics
    if not trades_df.empty:
        num_trades = len(trades_df)
        winning_trades = len(trades_df[trades_df['net_return'] > 0])
        win_rate = winning_trades / num_trades
        avg_trade_return = trades_df['net_return'].mean() / 100  # Stored as percentage
        avg_holding_period = trades_df['holding_days'].mean()
        
        gross_profits = trades_df[trades_df['net_return'] > 0]['net_return'].sum()
        gross_losses = abs(trades_df[trades_df['net_return'] <= 0]['net_return'].sum())
        profit_factor = gross_profits / gross_losses if gross_losses > 0 else float('inf')
        
        total_fees = trades_df['total_fees'].sum()
        total_funding_paid = trades_df['funding_cost'].sum()
        total_slippage = trades_df['total_slippage_cost'].sum()
    else:
        num_trades = 0
        win_rate = 0
        avg_trade_return = 0
        avg_holding_period = 0
        profit_factor = 0
        total_fees = 0
        total_funding_paid = 0
        total_slippage = 0
        
    print(f"\n=============================================")
    print(f"         BACKTEST PERFORMANCE METRICS        ")
    print(f"=============================================")
    print(f"Dates                  : {start_date.date()} to {end_date.date()} ({days_in_backtest} days)")
    print(f"Initial Capital        : ${initial_capital:,.2f}")
    print(f"Final Equity           : ${final_equity:,.2f}")
    print(f"---------------------------------------------")
    print(f"Total Return           : {total_return * 100:.2f}%")
    print(f"Annualized Return      : {annualized_return * 100:.2f}%")
    print(f"Annualized Volatility  : {annualized_vol * 100:.2f}%")
    print(f"Sharpe Ratio           : {sharpe_ratio:.2f}")
    print(f"Max Drawdown           : {max_drawdown * 100:.2f}%")
    print(f"---------------------------------------------")
    print(f"Number of Trades       : {num_trades}")
    print(f"Win Rate               : {win_rate * 100:.2f}%")
    print(f"Average Trade Return   : {avg_trade_return * 100:.2f}%")
    print(f"Average Holding Period : {avg_holding_period:.1f} days")
    print(f"Profit Factor          : {profit_factor:.2f}")
    print(f"---------------------------------------------")
    print(f"Total Fees Paid        : ${total_fees:,.2f}")
    print(f"Total Slippage Cost    : ${total_slippage:,.2f}")
    print(f"Total Funding Paid     : ${total_funding_paid:,.2f}")
    print(f"=============================================\n")

def main():
    print("==================================================")
    print("   Simple Crypto Backtesting Framework")
    print("==================================================\n")
    
    # ---------------------------------------------------------
    # CONFIGURATION
    # ---------------------------------------------------------
    symbol = "BTCUSDT"
    interval = "1d"
    years_back = 5
    refresh_data = False  # If True, forces re-download from Binance
    
    # Strategy parameters
    initial_capital = 10000.0
    rsi_period = 14
    rsi_buy_threshold = 70.0
    rsi_sell_threshold = 30.0
    
    # Realistic Cost parameters
    # The cost model explicitly charges taker_fee on entry and exit notionals,
    # applies slippage making effective prices worse, and accrues daily 
    # funding_rate holding costs on open positions.
    maker_fee = 0.0002     # 0.02%
    taker_fee = 0.0005     # 0.05%
    slippage = 0.001       # 0.10%
    funding_rate = 0.0003  # 0.03% daily
    # ---------------------------------------------------------
    
    try:
        # Step 1 & 2: Load Data
        print(f"[*] Step 1 & 2: Loading {years_back} years of {interval} data for {symbol}...")
        df = load_data(symbol=symbol, interval=interval, years=years_back, force_refresh=refresh_data)
        print(f"    -> Data ready. Total rows: {len(df)}")
        
        # Step 3: Calculate Indicators
        print(f"\n[*] Step 3: Calculating RSI (period={rsi_period})...")
        df = calculate_rsi(df, period=rsi_period)
        
        # Step 4: Apply Look-Ahead Bias Prevention
        # By shifting 'rsi' to 'signal_rsi' by 1 bar, we guarantee that trading 
        # decisions on day T only use information completed by the close of day T-1.
        print("[*] Step 4: Applying shifted signals for Look-Ahead Bias Prevention...")
        df = prepare_data_for_backtest(df)
        
        # Step 5: Run Backtest
        print("\n[*] Step 5: Initializing Backtester and running strategy...")
        print("    -> Modeling strict costs: taker fees, slippage, and daily funding.")
        backtester = Backtester(
            data=df,
            initial_capital=initial_capital,
            rsi_buy_threshold=rsi_buy_threshold,
            rsi_sell_threshold=rsi_sell_threshold,
            maker_fee=maker_fee,
            taker_fee=taker_fee,
            slippage=slippage,
            funding_rate=funding_rate
        )
        
        backtester.run_strategy()
        trades_df, equity_df = backtester.get_results()
        
        if not trades_df.empty:
            # Step 6: Print Metrics
            print("\n[*] Step 6: Computing Performance Metrics...")
            compute_metrics(trades_df, equity_df, initial_capital)
            
            # Step 7: Export and Visualize
            print("[*] Step 7: Exporting CSVs and Generating Charts...")
            trades_df.to_csv("data/trades_log.csv", index=False)
            equity_df.to_csv("data/equity_curve.csv", index=False)
            print("    -> Successfully saved 'data/trades_log.csv' and 'data/equity_curve.csv'")
            
            from plots import plot_results
            plot_results(df, trades_df, equity_df, initial_capital, rsi_buy_threshold, rsi_sell_threshold)
            print("\n    -> Charts generated and saved successfully!")
            
        else:
            print("\n    -> No trades were taken during the backtest period.")
            
    except Exception as e:
        print(f"Error executing backtest: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()
