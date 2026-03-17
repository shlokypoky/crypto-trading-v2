import os
import time
import requests
import pandas as pd
from datetime import datetime, timedelta

def fetch_klines(symbol, interval, start_time, end_time, limit=1000):
    url = "https://api.binance.us/api/v3/klines"
    params = {
        "symbol": symbol,
        "interval": interval,
        "startTime": start_time,
        "endTime": end_time,
        "limit": limit
    }
    response = requests.get(url, params=params)
    response.raise_for_status()
    return response.json()

def download_binance_data(symbol="BTCUSDT", interval="1d", years=5):
    """
    Downloads historical klines from Binance API for the given number of years.
    Returns a pandas DataFrame.
    """
    # Calculate timestamps in milliseconds
    end_time_dt = datetime.utcnow()
    start_time_dt = end_time_dt - timedelta(days=years * 365)
    
    start_time = int(start_time_dt.timestamp() * 1000)
    end_time = int(end_time_dt.timestamp() * 1000)
    
    all_klines = []
    current_start = start_time
    
    limit = 1000
    print(f"Downloading {symbol} data from Binance. Interval: {interval}, Years: {years}...")
    
    while True:
        try:
            klines = fetch_klines(symbol, interval, current_start, end_time, limit)
            if not klines:
                break
            
            all_klines.extend(klines)
            
            # The close time is at index 6 in the kline list
            # We add 1 ms to the last close time to get the new start time
            last_close_time = klines[-1][6]
            current_start = last_close_time + 1
            
            if len(klines) < limit:
                break
                
            # Sleep slightly to avoid hitting rate limits
            time.sleep(0.1)
        except Exception as e:
            print(f"Error downloading data: {e}")
            break
            
    print(f"Downloaded {len(all_klines)} candles.")
    
    # Create DataFrame
    columns = [
        'open_time', 'open', 'high', 'low', 'close', 'volume',
        'close_time', 'quote_asset_volume', 'number_of_trades',
        'taker_buy_base_asset_volume', 'taker_buy_quote_asset_volume', 'ignore'
    ]
    
    df = pd.DataFrame(all_klines, columns=columns)
    
    # We only need specific columns
    df = df[['open_time', 'open', 'high', 'low', 'close', 'volume']]
    
    # Convert string values to numeric
    numeric_cols = ['open', 'high', 'low', 'close', 'volume']
    for col in numeric_cols:
        df[col] = pd.to_numeric(df[col], errors='coerce')
        
    # Convert timestamp to datetime
    df['open_time'] = pd.to_datetime(df['open_time'], unit='ms')
    
    return df

def load_data(symbol="BTCUSDT", interval="1d", years=5, force_refresh=False, data_dir="data"):
    """
    Loads historical data. Uses cached CSV if available and force_refresh is False.
    Otherwise fetches from Binance API and caches the result.
    """
    if not os.path.exists(data_dir):
        os.makedirs(data_dir)
        
    filename = f"{symbol.lower()}_{interval}.csv"
    filepath = os.path.join(data_dir, filename)
    
    if os.path.exists(filepath) and not force_refresh:
        print(f"Loading data from cache: {filepath}")
        df = pd.read_csv(filepath)
        # Convert open_time back to datetime, as CSV loads it as string usually
        df['open_time'] = pd.to_datetime(df['open_time'])
    else:
        df = download_binance_data(symbol, interval, years)
        print(f"Caching data to: {filepath}")
        df.to_csv(filepath, index=False)
        
    return df
