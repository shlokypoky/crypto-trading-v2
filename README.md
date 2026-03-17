# Simple Crypto Backtesting Framework

A clean, clear, and Pythonic framework for backtesting cryptocurrency trading strategies. 

This project aims to be highly readable and avoids hidden abstractions or look-ahead biases that frequently plague quantitative trading backtests. It executes a long-only RSI strategy on Bitcoin as a baseline reference.

## Features
- **Strict Look-Ahead Bias Prevention**: Explicitly lags signals by 1 bar. Trading decisions at the open/close of the current day are strictly based on the *previous* day's completed data.
- **Realistic Cost Modeling**: Applies maker/taker fees, models execution slippage, and accrues daily funding rates to simulate real-world perpetual futures costs.
- **Automated Data Retrieval**: Downloads and safely caches Binance historical candle data locally to prevent unnecessary API rate limiting.
- **Comprehensive Visualizations**: Generates equity curves, price charts, RSI oscillator views, and drawdown charts using Matplotlib.
- **Detailed Metrics Base**: Calculates total/annualized returns, Sharpe ratio, max drawdown, win rate, and itemized cost logs on the net-of-costs equity curve.

## Installation

Ensure you have Python 3 installed. Install the required dependencies:
```bash
pip install pandas numpy requests matplotlib
```

## Running the Backtester

The primary entry point is `main.py`. 

To run the baseline 5-year Bitcoin strategy:
```bash
python main.py
```

### Configuration
All strategy parameters, symbol configurations, and cost assumptions can be customized at the top of the `main()` function in `main.py`.

```python
# --- CONFIGURATION ---
symbol = "BTCUSDT"
interval = "1d"
rsi_period = 14
years_back = 5
refresh_data = False  # Set to True to re-download fresh Binance data

rsi_buy_threshold = 70.0
rsi_sell_threshold = 30.0

# Realistic Cost Inputs
maker_fee = 0.0002     # 0.02%
taker_fee = 0.0005     # 0.05%
slippage = 0.001       # 0.10%
funding_rate = 0.0003  # 0.03% daily
```

## Outputs
Outputs are saved to the `data/` directory:
- `trades_log.csv`: A complete list of all executed trades and their individual cost breakdowns.
- `equity_curve.csv`: The daily mark-to-market net equity curve alongside the Buy & Hold reference. 
- `chart_*.png`: Matplotlib rendered visualizations of the strategy performance.
