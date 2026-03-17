import matplotlib.pyplot as plt
import os
import pandas as pd

def plot_results(data, trades_df, equity_df, initial_capital, rsi_buy_threshold=70.0, rsi_sell_threshold=30.0, output_dir="data"):
    """
    Generate charts for the backtest and save them.
    1. Price Chart with entry/exits
    2. RSI Chart with thresholds
    3. Equity Curve (Strategy vs Buy & Hold)
    4. Drawdown Chart
    """
    if not os.path.exists(output_dir):
        os.makedirs(output_dir)

    # Convert dates to datetime if they aren't already
    data['open_time'] = pd.to_datetime(data['open_time'])
    
    # Extract trade entry and exit details
    entry_dates = trades_df['entry_date'].tolist() if not trades_df.empty else []
    entry_prices = trades_df['entry_price'].tolist() if not trades_df.empty else []
    
    exit_dates = trades_df['exit_date'].tolist() if not trades_df.empty else []
    exit_prices = trades_df['exit_price'].tolist() if not trades_df.empty else []

    # -------------------------------------------------------------
    # Chart 1: Price Chart with Trades
    # -------------------------------------------------------------
    plt.figure(figsize=(12, 6))
    plt.plot(data['open_time'], data['close'], label='BTCUSDT Close', color='black', alpha=0.6)
    
    # Plot entries
    if entry_dates:
        plt.scatter(entry_dates, entry_prices, marker='^', color='green', s=100, label='Long Entry', zorder=5)
    
    # Plot exits
    if exit_dates:
        plt.scatter(exit_dates, exit_prices, marker='v', color='red', s=100, label='Exit', zorder=5)
        
    plt.title('BTC Price with Strategy Trades')
    plt.xlabel('Date')
    plt.ylabel('Price (USDT)')
    plt.legend()
    plt.grid(True, alpha=0.3)
    plt.tight_layout()
    plt.savefig(os.path.join(output_dir, 'chart_1_price_trades.png'))
    plt.show()

    # -------------------------------------------------------------
    # Chart 2: RSI Chart
    # -------------------------------------------------------------
    plt.figure(figsize=(12, 6))
    plt.plot(data['open_time'], data['rsi'], label='Raw RSI', color='gray', alpha=0.5)
    
    if 'signal_rsi' in data.columns:
        plt.plot(data['open_time'], data['signal_rsi'], label='Signal RSI (Shifted by 1 bar)', color='purple')
        
    # Oversold / Overbought lines
    plt.axhline(y=rsi_buy_threshold, color='red', linestyle='--', alpha=0.7, label=f'Buy Threshold ({rsi_buy_threshold})')
    plt.axhline(y=rsi_sell_threshold, color='green', linestyle='--', alpha=0.7, label=f'Sell Threshold ({rsi_sell_threshold})')
    
    plt.title('RSI Indicator (Wilder Smoothing)')
    plt.xlabel('Date')
    plt.ylabel('RSI Value')
    plt.ylim(0, 100)
    plt.legend()
    plt.grid(True, alpha=0.3)
    plt.tight_layout()
    plt.savefig(os.path.join(output_dir, 'chart_2_rsi.png'))
    plt.show()

    # -------------------------------------------------------------
    # Chart 3: Equity Curve vs Buy & Hold
    # -------------------------------------------------------------
    plt.figure(figsize=(12, 6))
    
    # Calculate Buy & Hold Equity 
    # Starts at initial_capital and tracks proportional price changes
    first_price = equity_df.iloc[0]['close']
    equity_df['buy_hold_equity'] = initial_capital * (equity_df['close'] / first_price)
    
    plt.plot(equity_df['date'], equity_df['equity'], label='Strategy Net Equity', color='blue')
    plt.plot(equity_df['date'], equity_df['buy_hold_equity'], label='Buy & Hold BTC', color='orange', alpha=0.7)
    
    # Horizontal line for starting capital
    plt.axhline(y=initial_capital, color='black', linestyle='--', alpha=0.5, label='Initial Capital')

    plt.title('Strategy Equity Curve vs Buy & Hold')
    plt.xlabel('Date')
    plt.ylabel('Equity (USD)')
    plt.legend()
    plt.grid(True, alpha=0.3)
    plt.tight_layout()
    plt.savefig(os.path.join(output_dir, 'chart_3_equity_curve.png'))
    plt.show()

    # -------------------------------------------------------------
    # Chart 4: Strategy Drawdown
    # -------------------------------------------------------------
    plt.figure(figsize=(12, 4))
    
    # Drawdown calculated in metrics
    if 'drawdown' in equity_df.columns:
        # Convert to percentage
        drawdown_pct = equity_df['drawdown'] * 100
        
        plt.fill_between(equity_df['date'], drawdown_pct, 0, color='red', alpha=0.3)
        plt.plot(equity_df['date'], drawdown_pct, color='red', linewidth=1)
    
    plt.title('Strategy Drawdown (%)')
    plt.xlabel('Date')
    plt.ylabel('Drawdown (%)')
    plt.grid(True, alpha=0.3)
    plt.tight_layout()
    plt.savefig(os.path.join(output_dir, 'chart_4_drawdown.png'))
    plt.show()
