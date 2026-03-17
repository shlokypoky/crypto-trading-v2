import numpy as np

def calculate_rsi(df, period=14):
    """
    Calculate RSI using Wilder's Smoothing Method.
    Adds the 'rsi' column to the DataFrame.
    """
    # 1. Price change from close-to-close
    delta = df['close'].diff()
    
    # 2. Split gains and losses
    gains = delta.copy()
    losses = delta.copy()
    gains[gains < 0] = 0
    losses[losses > 0] = 0
    losses = abs(losses)
    
    # Need numpy arrays for iteration
    gains = gains.values
    losses = losses.values
    
    # Initialize arrays for smoothed gains and losses
    avg_gains = np.full_like(gains, np.nan)
    avg_losses = np.full_like(losses, np.nan)
    
    if len(df) <= period:
        df['rsi'] = np.nan
        return df
        
    # 3. Initialize average gain and average loss using the first RSI window
    # The first calculation is a simple moving average
    avg_gains[period] = np.mean(gains[1:period+1])
    avg_losses[period] = np.mean(losses[1:period+1])
    
    # 4. Use Wilder smoothing
    for i in range(period + 1, len(df)):
        avg_gains[i] = ((avg_gains[i - 1] * (period - 1)) + gains[i]) / period
        avg_losses[i] = ((avg_losses[i - 1] * (period - 1)) + losses[i]) / period
        
    # 5. Compute RS and RSI
    rsi = np.full_like(gains, np.nan)
    
    for i in range(period, len(df)):
        if avg_losses[i] == 0:
            rsi[i] = 100 if avg_gains[i] > 0 else 50
        else:
            rs = avg_gains[i] / avg_losses[i]
            rsi[i] = 100 - (100 / (1 + rs))
            
    df['rsi'] = rsi
    return df

def calculate_sma(df, period=20):
    """
    Placeholder for Simple Moving Average.
    """
    pass
